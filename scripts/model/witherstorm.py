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
    kind: str = "flesh"          # flesh | head | eye | mouth | tooth | tail | tentacle | debris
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

    rng = random.Random(7)  # fixed seed: the same bumps every time

    # --- Body: a lumpy mass of blocks, covered in rough bumps ---------------
    body = [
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
    ]
    rough = [b for c in body[:7] for b in bumps(rng, c, 5, "flesh")]
    part("body", None, (0, -62, 0), cubes=body + rough)

    # --- Tail: a thick, ragged tornado down to the ground -------------------
    tail = [(20, 10), (17, 10), (15, 10), (13, 9), (11, 9), (9, 8), (7, 8), (5, 7)]
    parent, y = "body", 17
    for i, (s, length) in enumerate(tail):
        name = f"tail_{i}"
        main = Cube(-s / 2, 0, -s / 2, s, length, s, "tail")
        part(name, parent, (0, y, 0), cubes=[main, *bumps(rng, main, 3, "tail", faces=("west", "east", "north", "south"))])
        parent, y = name, length

    # --- Heads (children of body, pivot at the neck) ------------------------
    # Wide, flat heads across the front of the body: centre one low, side ones high and tilted.
    head(part, rng, "center_head", "body", (0, 2, -14), (0, 0, 0), 24, 17, 14, neck_d=4)
    for side, sx, hy in (("left", 1, -18), ("right", -1, -10)):
        head(part, rng, f"{side}_head", "body", (26 * sx, hy, -10), (0.1, -0.3 * sx, 0.22 * sx), 22, 15, 13, neck_d=6)

    # --- Tentacles: chains that curl outward --------------------------------
    for i, t in enumerate(TENTACLES):
        parent = "body"
        pivot = t["pivot"]
        rot = t["rot"]
        for j, (thick, length) in enumerate(TENTACLE_SEGMENTS):
            name = f"tentacle_{i}_{j}"
            seg = Cube(-thick / 2, -length, -thick / 2, thick, length, thick, "tentacle")
            extra = bumps(rng, seg, 1, "tentacle", faces=("west", "east", "north", "south")) if j < 3 else []
            part(name, parent, pivot, rot, cubes=[seg, *extra])
            parent, pivot = name, (0, -length, 0)
            # Each further segment curls a bit more, in the tentacle's direction.
            rot = (t["curl_x"], 0, t["curl"])

    # --- Orbiting debris (the orbit itself is a wave in animations()) -------
    for i, (r, y, a, s) in enumerate(DEBRIS):
        part(f"debris_{i}", "body", (0, y, 0), cubes=[
            Cube(-s / 2, -s / 2, -s / 2, s, s, s, "debris")
        ])
    return parts


def bumps(rng, cube, n, kind, faces=("up", "west", "east", "north", "south")):
    """Small blocks stuck half-way into a cube's surface. They make the skin look rough."""
    out = []
    for _ in range(n):
        size = rng.choice((2, 3, 3, 4))
        face = rng.choice(faces)
        # a random spot on that face...
        x = rng.uniform(cube.x, cube.x + cube.w)
        y = rng.uniform(cube.y, cube.y + cube.h)
        z = rng.uniform(cube.z, cube.z + cube.d)
        # ...pushed onto the surface
        if face == "up":
            y = cube.y
        elif face == "west":
            x = cube.x
        elif face == "east":
            x = cube.x + cube.w
        elif face == "north":
            z = cube.z
        elif face == "south":
            z = cube.z + cube.d
        h = size / 2
        out.append(Cube(round(x - h), round(y - h), round(z - h), size, size, size, kind))
    return out


def head(part, rng, name, parent, pivot, rot, W, H, D, neck_d):
    """A head with a real 3D mouth.

    skull: the top half of the head, with a heavy brow ridge and rough bumps
    eye:   a glowing pink block in the middle of the face, under the brow
    mouth: a black block set back inside the head, so the mouth looks deep
    jaw:   a separate part hinged at the back, so it can open and close
    teeth: chunky 2x2 glowing blocks. The outer teeth climb up the face at the corners,
           so the grin curves up like a crescent.
    """
    top = -H / 2
    skull_h = round(H * 0.55)
    gap = 4                                   # space between skull and jaw
    mouth_y = top + skull_h                   # bottom edge of the skull
    hw = W // 2
    skull = Cube(-hw, top, -D, W, skull_h, D, "head")
    upper_teeth = [Cube(x, mouth_y, -D - 1, 2, 2, 1, "tooth") for x in range(-hw + 2, hw - 3, 3)]
    corners = [Cube(-hw, mouth_y - 3, -D - 1, 2, 2, 1, "tooth"), Cube(hw - 2, mouth_y - 3, -D - 1, 2, 2, 1, "tooth")]
    part(name, parent, pivot, rot, cubes=[
        skull,
        Cube(-hw + 1, top - 1, -D - 2, W - 2, 3, 3),                     # brow ridge, sticks out over the eye
        Cube(-1.5, top + 2.5, -D - 1, 3, 3, 1, "eye"),                   # eye, in the middle
        Cube(-hw + 1, mouth_y, -D + 3, W - 2, gap + 1, D - 4, "mouth"),   # 3 blocks deep
        Cube(-5, -5, -1, 10, 10, neck_d),                                # neck
        *upper_teeth,
        *corners,
        *bumps(rng, skull, 4, "flesh", faces=("up", "west", "east", "south")),
    ])
    jaw_h = H - skull_h - gap
    lower_teeth = [Cube(x, -2, -D, 2, 2, 1, "tooth") for x in range(-hw + 3, hw - 3, 3)]
    part(f"{name}_jaw", name, (0, mouth_y + gap, -2), rot=(0.12, 0, 0), cubes=[
        Cube(-hw + 1, 0, -(D - 1), W - 2, jaw_h, D - 2),                 # sticks out 1 past the skull
        *lower_teeth,
    ])


TENTACLE_SEGMENTS = [(7, 12), (6, 12), (5, 11), (5, 10), (4, 10), (4, 9), (3, 8), (2, 7)]

# pivot on the body, base rotation (x, y, z), and per-segment curl.
# +zRot swings a tentacle's tip toward +X; -xRot leans it back (+Z).
TENTACLES = [
    dict(pivot=(-7, -30, 2), rot=(-0.15, 0, -0.3), curl=-0.16, curl_x=-0.04),    # top right
    dict(pivot=(6, -28, 0), rot=(-0.1, 0, 0.25), curl=0.18, curl_x=0.03),        # top left
    dict(pivot=(0, -28, 9), rot=(-0.6, 0, 0.05), curl=0.08, curl_x=-0.12),       # tall one at the back
    dict(pivot=(-24, -4, 0), rot=(-0.1, 0, -1.35), curl=-0.2, curl_x=0.04),      # side right, droops
    dict(pivot=(14, 10, -2), rot=(0.15, 0, 2.05), curl=-0.16, curl_x=0.0),       # low left
]

# radius, height (relative to body pivot), start angle, size
DEBRIS = [
    (34 + (i * 7) % 18, -30 + (i * 13) % 56, i * 0.83, 2 + (i % 3 == 0))
    for i in range(22)
]


def animations():
    """Waves: each one moves a group of parts back and forth along a sine curve.

    For the i-th part that matches `parts` (a name with * wildcards):
        channel += (amplitude + i * amplitude_step) * sin(age * speed + phase + i * phase_step)
    `age` is in ticks (20 per second). Channels: x, y, z (model units) and xRot, yRot, zRot (radians).
    The game, the browser viewer and preview.py all use this same rule.
    """
    waves = [
        # The whole body bobs up and down and turns a little.
        dict(parts="body", channel="y", amplitude=2.0, speed=0.05),
        dict(parts="body", channel="yRot", amplitude=0.05, speed=0.03),
        # Tail: each segment swings a bit later and a bit more than the one above it,
        # so a wave travels down the tail like a whip / tornado.
        dict(parts="tail_*", channel="zRot", amplitude=0.04, amplitude_step=0.025, speed=0.09, phase_step=-0.7),
        dict(parts="tail_*", channel="xRot", amplitude=0.03, amplitude_step=0.02, speed=0.07, phase=1.3, phase_step=-0.6),
        # Side heads sway on their own.
        dict(parts="left_head", channel="xRot", amplitude=0.08, speed=0.06, phase=0.5),
        dict(parts="right_head", channel="xRot", amplitude=0.08, speed=0.055, phase=2.0),
        dict(parts="left_head", channel="zRot", amplitude=0.06, speed=0.04),
        dict(parts="right_head", channel="zRot", amplitude=0.06, speed=0.045, phase=1.0),
        # Jaws open and close, each one at a different time.
        dict(parts="*_jaw", channel="xRot", amplitude=0.1, speed=0.09, phase_step=2.1),
    ]
    # Tentacles: segments curl and uncurl, with a wave travelling out to the tip.
    for i, t in enumerate(TENTACLES):
        side = 1 if t["curl"] >= 0 else -1
        waves.append(dict(parts=f"tentacle_{i}_*", channel="zRot", amplitude=0.05 * side,
                          amplitude_step=0.015 * side, speed=0.07 + 0.006 * i, phase=i * 1.7, phase_step=0.55))
        waves.append(dict(parts=f"tentacle_{i}_*", channel="xRot", amplitude=0.04, speed=0.05 + 0.004 * i,
                          phase=i * 0.9, phase_step=0.5))
    # Debris orbits the body: x = r*cos, z = r*sin, plus a small bob.
    for i, (r, y, a, s) in enumerate(DEBRIS):
        speed = 0.02 + 0.004 * (i % 4)
        waves.append(dict(parts=f"debris_{i}", channel="x", amplitude=r, speed=speed, phase=a + math.pi / 2))
        waves.append(dict(parts=f"debris_{i}", channel="z", amplitude=r, speed=speed, phase=a))
        waves.append(dict(parts=f"debris_{i}", channel="y", amplitude=2, speed=0.06, phase=i))
        waves.append(dict(parts=f"debris_{i}", channel="xRot", amplitude=1.0, speed=0.03, phase=i))
    return waves


# Which parts turn to follow the player. yaw/pitch are multipliers on where the entity is looking.
LOOK = [
    dict(part="center_head", yaw=1.0, pitch=1.0),
    dict(part="left_head", yaw=0.5, pitch=0.5),
    dict(part="right_head", yaw=0.5, pitch=0.5),
]


def matches(pattern, name):
    import fnmatch
    return fnmatch.fnmatchcase(name, pattern)


def posed(parts, age=0.0, look_yaw=0.0, look_pitch=0.0):
    """Return copies of parts with the waves and look applied at time `age` (ticks).
    look_yaw / look_pitch are in degrees, like the game's head rotation."""
    import copy
    out = copy.deepcopy(parts)
    names = [p.name for p in out]
    state = {p.name: [*p.pivot, *p.rot] for p in out}
    channels = {"x": 0, "y": 1, "z": 2, "xRot": 3, "yRot": 4, "zRot": 5}
    for w in animations():
        hits = [n for n in names if matches(w["parts"], n)]
        for i, n in enumerate(hits):
            amp = w.get("amplitude", 0) + i * w.get("amplitude_step", 0)
            state[n][channels[w["channel"]]] += amp * math.sin(
                age * w.get("speed", 0) + w.get("phase", 0) + i * w.get("phase_step", 0))
    for look in LOOK:
        if look["part"] in state:
            state[look["part"]][4] += math.radians(look_yaw) * look["yaw"]
            state[look["part"]][3] += math.radians(look_pitch) * look["pitch"]
    for p in out:
        v = state[p.name]
        p.pivot, p.rot = tuple(v[:3]), tuple(v[3:])
    return out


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

FLESH = [(8, 8, 14), (12, 11, 19), (16, 14, 24), (6, 6, 10), (20, 18, 30), (10, 9, 16)]
TAIL = [(12, 11, 19), (16, 15, 26), (20, 18, 30), (10, 9, 16), (24, 22, 36)]
DEBRIS_COLORS = [(16, 15, 24), (22, 20, 32), (12, 11, 18)]
SPECK = (120, 50, 170)
EYE = (255, 60, 220)
EYE_CORE = (255, 190, 245)
TOOTH = (190, 255, 235)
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
            if c.kind in ("mouth", "tooth", "eye"):
                col = {"mouth": MOUTH, "tooth": TOOTH, "eye": EYE}[c.kind]
                for name, fu, fv, fw, fh in faces(c):
                    for yy in range(fh):
                        for xx in range(fw):
                            base.set(fu + xx, fv + yy, col + (255,))
                            if c.kind != "mouth":
                                glow.set(fu + xx, fv + yy, col + (255,))
                continue
            palette = {"tail": TAIL, "debris": DEBRIS_COLORS}.get(c.kind, FLESH)
            for name, fu, fv, fw, fh in faces(c):
                # 2x2-pixel "blocks" so it reads as made of absorbed blocks.
                for by in range(0, fh, 2):
                    for bx in range(0, fw, 2):
                        col = rng.choice(palette)
                        for yy in range(by, min(by + 2, fh)):
                            for xx in range(bx, min(bx + 2, fw)):
                                jitter = rng.randint(-3, 3)
                                r = rng.random()
                                if r < 0.18:      # dark pit
                                    shade = 0.45
                                elif r > 0.93:    # light fleck
                                    shade = 1.8
                                else:
                                    shade = 1.0
                                base.set(fu + xx, fv + yy, [col[0] * shade + jitter, col[1] * shade + jitter, col[2] * shade + jitter, 255])
                        # rare glowing purple specks
                        if c.kind in ("flesh", "tail") and rng.random() < 0.012:
                            sx, sy = fu + bx, fv + by
                            base.set(sx, sy, SPECK + (255,))
                            glow.set(sx, sy, SPECK + (255,))
    return base, glow


def paint_face(base, glow, fu, fv, fw, fh):
    """Purple eye in the upper outer corner. (The mouth is real 3D blocks now.)"""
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
