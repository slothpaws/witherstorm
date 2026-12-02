"""Render the Witherstorm model to PNG, optionally next to a reference image.

Usage:
  python3 scripts/model/preview.py [--views front,low,side,threequarter] [--ref IMAGE]
                                   [--out DIR] [--size 640x360] [--open]

Writes one PNG per view to build/preview/, plus compare.png (reference | first view) when --ref
is given. This is a software rasterizer (no dependencies), so it's slow-ish but accurate: it uses
the same geometry, pivots, rotations and box-UV textures the game does.
"""
import argparse
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import png  # noqa: E402
import witherstorm as ws  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

# yaw (degrees, 0 = looking at the face), pitch (degrees, negative = camera below looking up), distance
VIEWS = {
    "front": (0, 0, 150),
    "low": (8, -18, 140),          # roughly the reference shots: from below, looking up
    "side": (90, 0, 150),
    "threequarter": (40, -8, 150),
    "back": (180, 0, 150),
    "top": (0, 70, 150),
}
BACKGROUND = (24, 32, 48)


# --- small linear algebra helpers --------------------------------------------

def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def translate(x, y, z):
    return [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]]


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return [[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]]


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]]


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    return [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def apply(m, p):
    x, y, z = p
    return tuple(m[i][0] * x + m[i][1] * y + m[i][2] * z + m[i][3] for i in range(3))


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


# --- geometry -> textured quads ----------------------------------------------

def world_matrices(parts):
    """Model space -> world space per part. Matches ModelPart.translateAndRotate (Z*Y*X order).

    World is Y-up with the entity facing +Z: (x, y, z)_model -> (x, 24 - y, -z)."""
    to_world = [[1, 0, 0, 0], [0, -1, 0, 24], [0, 0, -1, 0], [0, 0, 0, 1]]
    by_name = {p.name: p for p in parts}
    cache = {}

    def mat(p):
        if p.name in cache:
            return cache[p.name]
        parent = mat(by_name[p.parent]) if p.parent else to_world
        rx, ry, rz = p.rot
        m = matmul(parent, matmul(translate(*p.pivot), matmul(rot_z(rz), matmul(rot_y(ry), rot_x(rx)))))
        cache[p.name] = m
        return m

    return {p.name: mat(p) for p in parts}


def quads(parts):
    """Yield (corners[4], uv_rect) with corners ordered to match (u2,v1),(u1,v1),(u1,v2),(u2,v2)."""
    mats = world_matrices(parts)
    for p in parts:
        m = mats[p.name]
        for c in p.cubes:
            x0, y0, z0 = c.x, c.y, c.z
            x1, y1, z1 = x0 + c.w, y0 + c.h, z0 + c.d
            v = [
                (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
            ]
            u, vv, w, h, d = c.u, c.v, c.w, c.h, c.d
            polys = [
                ((5, 4, 0, 1), (u + d, vv, u + d + w, vv + d)),                      # min-Y face
                ((2, 3, 7, 6), (u + d + w, vv + d, u + d + 2 * w, vv)),              # max-Y face
                ((0, 4, 7, 3), (u, vv + d, u + d, vv + d + h)),                      # west
                ((1, 0, 3, 2), (u + d, vv + d, u + d + w, vv + d + h)),              # north (front)
                ((5, 1, 2, 6), (u + d + w, vv + d, u + 2 * d + w, vv + d + h)),      # east
                ((4, 5, 6, 7), (u + 2 * d + w, vv + d, u + 2 * d + 2 * w, vv + d + h)),  # south
            ]
            for idx, uv in polys:
                yield [apply(m, v[i]) for i in idx], uv


# --- rasterizer ----------------------------------------------------------------

def render(parts, base, glow, view, width, height):
    yaw, pitch, dist = VIEWS[view] if isinstance(view, str) else view
    target = (0.0, 52.0, 0.0)
    yr, pr = math.radians(yaw), math.radians(pitch)
    eye = (target[0] + dist * math.cos(pr) * math.sin(yr),
           target[1] + dist * math.sin(pr),
           target[2] + dist * math.cos(pr) * math.cos(yr))
    fwd = norm(sub(target, eye))
    right = norm(cross(fwd, (0, 1, 0)))
    up = cross(right, fwd)
    focal = (height / 2) / math.tan(math.radians(55) / 2)
    light = norm((0.4, 0.8, 0.6))

    img = png.Image(width, height, BACKGROUND + (255,))
    zbuf = [float("inf")] * (width * height)

    for corners, (u1, v1, u2, v2) in quads(parts):
        n = norm(cross(sub(corners[1], corners[0]), sub(corners[2], corners[1])))
        shade = 0.45 + 0.55 * max(0.0, dot(n, light))
        uvs = [(u2, v1), (u1, v1), (u1, v2), (u2, v2)]
        proj = []
        for p in corners:
            rel = sub(p, eye)
            z = dot(rel, fwd)
            if z <= 1:
                break
            proj.append((width / 2 + dot(rel, right) / z * focal, height / 2 - dot(rel, up) / z * focal, z))
        if len(proj) < 4:
            continue
        for tri in ((0, 1, 2), (0, 2, 3)):
            raster_tri(img, zbuf, base, glow, [proj[i] for i in tri], [uvs[i] for i in tri], shade)
    return img


def raster_tri(img, zbuf, base, glow, pts, uvs, shade):
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(area) < 1e-9:
        return
    w, h = img.width, img.height
    minx, maxx = max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1)
    miny, maxy = max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1)
    iz = (1 / z0, 1 / z1, 1 / z2)
    uz = [(uvs[i][0] * iz[i], uvs[i][1] * iz[i]) for i in range(3)]
    tw, th = base.width, base.height
    for py in range(miny, maxy + 1):
        cy = py + 0.5
        for px in range(minx, maxx + 1):
            cx = px + 0.5
            a = ((x1 - cx) * (y2 - cy) - (x2 - cx) * (y1 - cy)) / area
            b = ((x2 - cx) * (y0 - cy) - (x0 - cx) * (y2 - cy)) / area
            c = 1 - a - b
            if a < 0 or b < 0 or c < 0:
                continue
            inv = a * iz[0] + b * iz[1] + c * iz[2]
            z = 1 / inv
            i = py * w + px
            if z >= zbuf[i]:
                continue
            tu = (a * uz[0][0] + b * uz[1][0] + c * uz[2][0]) * z
            tv = (a * uz[0][1] + b * uz[1][1] + c * uz[2][1]) * z
            sx = min(tw - 1, max(0, int(tu)))
            sy = min(th - 1, max(0, int(tv)))
            texel = base.pixels[sy * tw + sx]
            if texel[3] < 128:
                continue
            zbuf[i] = z
            g = glow.pixels[sy * tw + sx]
            if g[3] > 0:
                img.pixels[i] = [g[0], g[1], g[2], 255]
            else:
                img.pixels[i] = [texel[0] * shade, texel[1] * shade, texel[2] * shade, 255]


def side_by_side(left, right, height):
    a = left.resized(max(1, left.width * height // left.height), height)
    b = right.resized(max(1, right.width * height // right.height), height)
    out = png.Image(a.width + b.width + 8, height, (255, 255, 255, 255))
    out.paste(a, 0, 0)
    out.paste(b, a.width + 8, 0)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", default="front,low,side,threequarter")
    ap.add_argument("--ref", help="reference image to put next to the first view")
    ap.add_argument("--out", default=os.path.join(ROOT, "build", "preview"))
    ap.add_argument("--size", default="640x360")
    ap.add_argument("--open", action="store_true", help="open the results in Preview (macOS)")
    ap.add_argument("--age", type=float, default=0.0, help="animation time in ticks (20 per second)")
    args = ap.parse_args()

    width, height = map(int, args.size.lower().split("x"))
    parts = ws.build()
    ws.layout(parts)
    base, glow = ws.paint(parts)
    os.makedirs(args.out, exist_ok=True)

    written = []
    views = [v.strip() for v in args.views.split(",") if v.strip()]
    first = None
    for v in views:
        img = render(ws.posed(parts, args.age), base, glow, v, width, height)
        first = first or img
        path = os.path.join(args.out, f"{v}.png")
        png.write(path, img)
        written.append(path)
    if args.ref:
        path = os.path.join(args.out, "compare.png")
        png.write(path, side_by_side(png.read(args.ref), first, height))
        written.append(path)
    for p in written:
        print(p)
    if args.open and sys.platform == "darwin":
        subprocess.run(["open", *written])


if __name__ == "__main__":
    main()
