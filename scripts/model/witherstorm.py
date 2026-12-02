"""Witherstorm model: geometry, texture layout and texture painting.

This is the single source of truth for the model. `generate.py` turns it into Java + textures for
the mod, and `preview.py` renders it so it can be compared against reference art.

Coordinates are Minecraft model units (16 = one block at scale 1). Like vanilla models, +Y is DOWN
and the entity faces -Z. y=24 is the entity's feet. Rotations are radians.
"""
import math
import random
from dataclasses import dataclass, field

TEX_W, TEX_H = 256, 256


@dataclass
class Cube:
    x: float
    y: float
    z: float
    w: int
    h: int
    d: int
    kind: str = "flesh"          # flesh | head | tail | tentacle | debris
    u: int = 0                   # assigned by layout()
    v: int = 0


@dataclass
class Part:
    name: str
    parent: str | None
    pivot: tuple
    rot: tuple = (0.0, 0.0, 0.0)
    cubes: list = field(default_factory=list)


def build():
    parts = []

    def part(name, parent, pivot, rot=(0, 0, 0), cubes=()):
        p = Part(name, parent, pivot, rot, list(cubes))
        parts.append(p)
        return p

    # --- Body: a lumpy mass of blocks ---------------------------------------
    part("body", None, (0, -56, 0), cubes=[
        Cube(-14, -14, -11, 28, 26, 22),          # core
        Cube(-11, -26, -8, 22, 12, 17),           # upper hump
        Cube(-6, -32, -4, 12, 6, 10),             # crown
        Cube(-24, -12, -9, 10, 14, 16),           # right shoulder
        Cube(14, -12, -9, 10, 14, 16),            # left shoulder
        Cube(-9, -6, -15, 18, 14, 4),             # chest
        Cube(-10, -12, 11, 20, 18, 5),            # back
        Cube(-18, 4, -7, 6, 8, 12),               # lower right bulge
        Cube(12, 4, -7, 6, 8, 12),                # lower left bulge
        Cube(-11, 12, -9, 22, 5, 18),             # belly
    ])

    # --- Tail: tapering tornado down to the ground -------------------------
    tail = [(18, 10), (15, 10), (12, 10), (9, 9), (6, 9), (4, 8), (2, 6)]
    parent, y = "body", 17
    for i, (s, length) in enumerate(tail):
        name = f"tail_{i}"
        part(name, parent, (0, y, 0), cubes=[Cube(-s / 2, 0, -s / 2, s, length, s, "tail")])
        parent, y = name, length

    # --- Heads (children of body, pivot at the neck) ------------------------
    # Big heads across the front of the body: centre one low, side ones high and wide.
    part("center_head", "body", (0, 2, -14), cubes=[
        Cube(-10, -9, -16, 20, 18, 16, "head"),
        Cube(-5, -5, -1, 10, 10, 4),              # neck
    ])
    for side, sx, hy in (("left", 1, -18), ("right", -1, -10)):
        part(f"{side}_head", "body", (25 * sx, hy, -10), rot=(0.05, -0.22 * sx, 0.08 * sx), cubes=[
            Cube(-9, -8, -14, 18, 16, 14, "head"),
            Cube(-5, -5, -1, 10, 10, 6),          # neck
        ])

    # --- Tentacles: chains that curl outward --------------------------------
    for i, t in enumerate(TENTACLES):
        parent = "body"
        pivot = t["pivot"]
        rot = t["rot"]
        for j, (thick, length) in enumerate(TENTACLE_SEGMENTS):
            name = f"tentacle_{i}_{j}"
            part(name, parent, pivot, rot, cubes=[
                Cube(-thick / 2, -length, -thick / 2, thick, length, thick, "tentacle")
            ])
            parent, pivot = name, (0, -length, 0)
            # Each further segment curls a bit more, in the tentacle's direction.
            rot = (t["curl_x"], 0, t["curl"])

    # --- Orbiting debris (positions are animated in Java) -------------------
    for i, (r, y, a, s) in enumerate(DEBRIS):
        part(f"debris_{i}", "body", debris_pos(r, y, a), cubes=[
            Cube(-s / 2, -s / 2, -s / 2, s, s, s, "debris")
        ])
    return parts


TENTACLE_SEGMENTS = [(3, 10), (3, 10), (2, 9), (2, 9), (2, 8), (2, 7), (1, 6)]

# pivot on the body, base rotation (x, y, z), and per-segment curl.
# +zRot swings a tentacle's tip toward +X; -xRot leans it back (+Z).
TENTACLES = [
    dict(pivot=(-6, -30, 2), rot=(-0.15, 0, -0.25), curl=-0.16, curl_x=-0.04),   # top right
    dict(pivot=(6, -28, 0), rot=(-0.1, 0, 0.2), curl=0.2, curl_x=0.03),          # top left
    dict(pivot=(-3, -26, 8), rot=(-0.55, 0, -0.1), curl=-0.12, curl_x=-0.1),     # back right antenna
    dict(pivot=(4, -24, 9), rot=(-0.5, 0, 0.15), curl=0.1, curl_x=-0.12),        # back left antenna
    dict(pivot=(-24, -4, 0), rot=(-0.1, 0, -1.35), curl=-0.2, curl_x=0.04),      # side right, droops
    dict(pivot=(24, -6, 0), rot=(-0.1, 0, 1.3), curl=0.22, curl_x=-0.04),        # side left, droops
    dict(pivot=(-14, 10, -2), rot=(0.15, 0, -2.0), curl=0.14, curl_x=0.0),       # low right
    dict(pivot=(14, 10, -2), rot=(0.15, 0, 2.05), curl=-0.16, curl_x=0.0),       # low left
]

# radius, height (relative to body pivot), start angle, size
DEBRIS = [
    (34 + (i * 7) % 18, -30 + (i * 13) % 56, i * 0.83, 2 + (i % 3 == 0))
    for i in range(22)
]


def debris_pos(r, y, a):
    return (r * math.cos(a), y, r * math.sin(a))


# ---------------------------------------------------------------------------
# Texture layout (vanilla "box UV")
# ---------------------------------------------------------------------------

def box_uv_size(c):
    return 2 * (c.d + c.w), c.d + c.h


def layout(parts):
    """Shelf-pack every cube's box UV into the texture. Identical cubes share a slot."""
    cubes = [c for p in parts for c in p.cubes]
    slots = {}
    order = sorted(cubes, key=lambda c: (-box_uv_size(c)[1], -box_uv_size(c)[0]))
    x = y = shelf_h = 0
    for c in order:
        key = (c.w, c.h, c.d, c.kind)
        if key in slots:
            c.u, c.v = slots[key]
            continue
        w, h = box_uv_size(c)
        if x + w > TEX_W:
            x, y, shelf_h = 0, y + shelf_h, 0
        if y + h > TEX_H:
            raise ValueError("texture atlas overflow; raise TEX_W/TEX_H")
        c.u, c.v = x, y
        slots[key] = (x, y)
        x += w
        shelf_h = max(shelf_h, h)


def faces(c):
    """(name, u, v, width, height) for each face of a cube, matching vanilla ModelPart.Cube."""
    u, v, w, h, d = c.u, c.v, c.w, c.h, c.d
    return [
        ("down", u + d, v, w, d),
        ("up", u + d + w, v, w, d),
        ("west", u, v + d, d, h),
        ("north", u + d, v + d, w, h),
        ("east", u + d + w, v + d, d, h),
        ("south", u + 2 * d + w, v + d, w, h),
    ]


# ---------------------------------------------------------------------------
# Painting
# ---------------------------------------------------------------------------

FLESH = [(20, 15, 28), (27, 20, 38), (34, 25, 47), (16, 12, 22), (42, 30, 58), (24, 18, 33)]
TAIL = [(30, 22, 42), (38, 28, 54), (46, 34, 64), (26, 19, 36), (55, 40, 76)]
DEBRIS_COLORS = [(52, 40, 66), (64, 50, 80), (44, 34, 56)]
SPECK = (120, 50, 170)
EYE = (190, 80, 255)
EYE_CORE = (245, 215, 255)
TOOTH = (235, 240, 255)
MOUTH = (6, 4, 8)


def paint(parts):
    """Return (base, glow) textures as png.Image."""
    from png import Image

    base = Image(TEX_W, TEX_H)
    glow = Image(TEX_W, TEX_H)
    rng = random.Random(1337)
    painted = set()
    for p in parts:
        for c in p.cubes:
            key = (c.u, c.v)
            if key in painted:
                continue
            painted.add(key)
            palette = {"tail": TAIL, "debris": DEBRIS_COLORS}.get(c.kind, FLESH)
            for name, fu, fv, fw, fh in faces(c):
                # 2x2-pixel "blocks" so it reads as made of absorbed blocks.
                for by in range(0, fh, 2):
                    for bx in range(0, fw, 2):
                        col = rng.choice(palette)
                        for yy in range(by, min(by + 2, fh)):
                            for xx in range(bx, min(bx + 2, fw)):
                                jitter = rng.randint(-3, 3)
                                base.set(fu + xx, fv + yy, [col[0] + jitter, col[1] + jitter, col[2] + jitter, 255])
                        # rare glowing purple specks
                        if c.kind in ("flesh", "tail") and rng.random() < 0.012:
                            sx, sy = fu + bx, fv + by
                            base.set(sx, sy, SPECK + (255,))
                            glow.set(sx, sy, SPECK + (255,))
                if c.kind == "head" and name == "north":
                    paint_face(base, glow, fu, fv, fw, fh)
    return base, glow


def paint_face(base, glow, fu, fv, fw, fh):
    """Purple eye in the upper outer corner plus a wide dotted crescent grin."""
    def mark(x, y, col):
        if 0 <= x < fw and 0 <= y < fh:
            base.set(fu + x, fv + y, col + (255,))
            if col != MOUTH:
                glow.set(fu + x, fv + y, col + (255,))

    # eye: 2x2 with a bright corner
    ex, ey = 2, 2
    for yy in range(2):
        for xx in range(2):
            mark(ex + xx, ey + yy, EYE_CORE if (xx, yy) == (0, 0) else EYE)

    # grin: crescent from ~15% to ~85% of the width. The top edge is nearly flat, the bottom
    # edge sags; interior is black, and both edges are dotted teeth.
    cx = (fw - 1) / 2
    half = fw * 0.40
    top = round(fh * 0.50)
    sag = fh * 0.30
    for x in range(fw):
        t = (x - cx) / half
        if abs(t) > 1:
            continue
        k = 1 - t * t
        upper = round(top + 0.8 * k - 1.2 * (1 - k))
        lower = round(top + sag * k)
        for y in range(upper + 1, lower):
            mark(x, y, MOUTH)
        tooth = (x % 2 == 0)
        if tooth:
            mark(x, upper, TOOTH)
            if lower > upper + 1:
                mark(x, lower, TOOTH)
        # close the corners
        if abs(t) > 0.85:
            for y in range(upper, lower + 1):
                if y % 2 == 0:
                    mark(x, y, TOOTH)


def spawn_egg():
    """16x16 spawn egg: dark shell, purple spots, white grin flecks."""
    from png import Image

    img = Image(16, 16)
    shell = (30, 22, 42)
    dark = (12, 9, 16)
    light = (52, 40, 70)
    inside = []
    for y in range(16):
        for x in range(16):
            dy = (y - 8.6) / 7.0
            rx = 4.9 if dy > 0 else 4.9 * (1 + dy * 0.28)
            dx = (x - 7.5) / rx
            if dx * dx + dy * dy <= 1.0:
                inside.append((x, y))
    inside_set = set(inside)
    for x, y in inside:
        edge = any((x + ox, y + oy) not in inside_set for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            col = dark
        elif x <= 6 and y <= 6:
            col = light
        else:
            col = shell
        img.set(x, y, col + (255,))
    for x, y in [(9, 5), (10, 6), (5, 9), (6, 9), (10, 11), (8, 13), (11, 9)]:
        img.set(x, y, EYE + (255,))
    for x, y in [(6, 11), (8, 12), (10, 12)]:
        img.set(x, y, TOOTH + (255,))
    return img
