"""Procedural meshes for Qt Quick 3D, which scenes get from the `mesh` object.

QML asks for finished meshes, rather than declaring them as types, because
PyQt 6.12 crashes when QML itself creates a Python geometry.
"""

import numpy as np
from PyQt6.QtCore import QByteArray, QObject, pyqtSlot
from PyQt6.QtGui import QVector3D
from PyQt6.QtQml import QQmlEngine
from PyQt6.QtQuick3D import QQuick3DGeometry

Semantic = QQuick3DGeometry.Attribute.Semantic
Component = QQuick3DGeometry.Attribute.ComponentType


def grid_indices(rows, cols):
    """Two triangles for every cell of a rows x cols grid of vertices."""
    i = (np.arange(rows - 1)[:, None] * cols + np.arange(cols - 1)).ravel()
    return np.stack([i, i + cols, i + 1, i + 1, i + cols, i + cols + 1], -1).ravel()


def surface(grid, uv=None, loop=False, uv_scale=1.0):
    """Mesh for a rows x cols grid of points. Faces towards (along cols) x (along rows)."""
    du, dv = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
    if loop:                                              # columns join up smoothly
        du[:, [0, -1]] = grid[:, [1]] - grid[:, [-2]]
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    pos = grid.reshape(-1, 3)
    uv = pos[:, :2] * uv_scale if uv is None else uv
    return pos, n.reshape(-1, 3), uv, None, grid_indices(*grid.shape[:2])[::-1]


def merge(parts):
    """Join (pos, normal, uv, colour, index) meshes into one."""
    starts = np.cumsum([0] + [len(p[0]) for p in parts[:-1]])
    colour = None if parts[0][3] is None else np.concatenate([p[3] for p in parts])
    return (*(np.concatenate([p[k] for p in parts]) for k in range(3)), colour,
            np.concatenate([p[4] + s for p, s in zip(parts, starts)]))


def cells(x, y, size, rng, wrap=None):
    """Cracked-mud pattern: distance to the nearest cell centre and the gap to
    the next nearest, both in cells. `wrap` is the length y repeats over."""
    rows = max(round(wrap / size), 3) if wrap else None
    u = (x - x.min()) / size + 2
    v = y / wrap * rows if wrap else (y - y.min()) / size + 2
    shape = (rows or int(v.max()) + 4, int(u.max()) + 4)
    jitter = rng.uniform(0.1, 0.9, (2, *shape))
    col, row = np.floor(u).astype(int), np.floor(v).astype(int)
    distances = []
    for dr in (-1, 0, 1):                                 # only neighbours can be nearest
        for dc in (-1, 0, 1):
            r, c = row + dr, col + dc
            at = (r % shape[0], c)
            distances.append(np.hypot(c + jitter[0][at] - u, r + jitter[1][at] - v))
    nearest = np.partition(distances, 1, axis=0)
    return nearest[0], nearest[1] - nearest[0]


class Mesh(QQuick3DGeometry):
    """A mesh made from numpy arrays."""

    def __init__(self, pos, normal, uv, colour, index):
        super().__init__()
        if colour is None:
            colour = np.ones((len(pos), 4))
        data = np.hstack([pos, normal, uv, colour]).astype(np.float32)
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        self.setStride(12 * 4)
        self.setVertexData(QByteArray(data.tobytes()))
        self.setIndexData(QByteArray(index.astype(np.uint32).tobytes()))
        self.addAttribute(Semantic.PositionSemantic, 0, Component.F32Type)
        self.addAttribute(Semantic.NormalSemantic, 12, Component.F32Type)
        self.addAttribute(Semantic.TexCoord0Semantic, 24, Component.F32Type)
        self.addAttribute(Semantic.ColorSemantic, 32, Component.F32Type)
        self.addAttribute(Semantic.IndexSemantic, 0, Component.U32Type)
        self.setBounds(QVector3D(*map(float, pos.min(0))), QVector3D(*map(float, pos.max(0))))


def revolve(profile, segments, sweep):
    """Spin an (r, y) outline around the Y axis. Its right-hand side faces out."""
    profile = np.asarray(profile)
    d = np.diff(profile, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    # Give each edge its own vertices, so that turned mouldings stay crisp,
    # except where the outline bends gently, which is shaded smooth.
    n = np.stack([d[:, 1], -d[:, 0]], -1)
    n0, n1 = n.copy(), n.copy()
    smooth = (n[:-1] * n[1:]).sum(1) > 0.7
    mean = n[:-1] + n[1:]
    mean /= np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-9)
    n1[:-1][smooth] = mean[smooth]
    n0[1:][smooth] = mean[smooth]
    if np.allclose(profile[0], profile[-1]):
        n0[0] = n1[-1] = (n[0] + n[-1]) / np.linalg.norm(n[0] + n[-1])

    a = np.linspace(0, np.radians(sweep), segments + 1)
    ca, sa = np.cos(a), np.sin(a)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))])
    radius = np.abs(profile[:, 0]).max()
    pos, nor, uv, idx = [], [], [], []
    for e in range(len(d)):
        for k, m in ((e, n0[e]), (e + 1, n1[e])):
            r, y = profile[k]
            pos.append(np.stack([r * ca, np.full_like(a, y), r * sa], -1))
            nor.append(np.stack([m[0] * ca, np.full_like(a, m[1]), m[0] * sa], -1))
            uv.append(np.stack([a * radius, np.full_like(a, along[k])], -1))
        idx.append(grid_indices(2, segments + 1) + e * 2 * (segments + 1))
    return np.vstack(pos), np.vstack(nor), np.vstack(uv), None, np.concatenate(idx)


def torus(radius, width, height, segments, sweep):
    t = np.linspace(0, 2 * np.pi, 17)
    profile = np.stack([radius + np.cos(t) * width / 2, np.sin(t) * height / 2], -1)
    profile[-1] = profile[0]
    return revolve(profile, segments, sweep)


def arcade_bay(width, r, height, depth):
    half, d = width / 2, depth / 2
    a = np.linspace(np.pi, 0, 41)
    x = np.concatenate([[-half], r * np.cos(a), [half]])
    low = np.concatenate([[0], r * np.sin(a), [0]])
    c = len(x)
    pos, nor, idx = [], [], []
    for z, s in ((d, 1), (-d, -1)):
        for y in (low, np.full(c, height)):
            pos.append(np.stack([x, y, np.full(c, z)], -1))
            nor.append(np.tile([0.0, 0.0, s], (c, 1)))
        idx.append(grid_indices(2, c)[::-s] + 2 * c * len(idx))
    n = np.stack([-x / r, -low / r, np.zeros(c)], -1)      # underside of the arch
    n[[0, -1]] = [0, -1, 0]
    for z in (d, -d):
        pos.append(np.stack([x, low, np.full(c, z)], -1))
        nor.append(n)
    idx.append(grid_indices(2, c) + 4 * c)
    pos = np.vstack(pos)
    uv = np.stack([pos[:, 0] + pos[:, 2], pos[:, 1]], -1)
    return pos, np.vstack(nor), uv, None, np.concatenate(idx)


CUBE_FACES = []
for axis in range(3):
    for sign in (-1, 1):
        face = np.zeros((4, 3))
        face[:, axis] = sign
        face[:, (axis + 1) % 3] = [-1, 1, 1, -1]
        face[:, (axis + 2) % 3] = [-1, -1, 1, 1]
        CUBE_FACES.append((face[::sign] * 0.5, np.eye(3)[axis] * sign))


def boxes(centre, size, colour):
    """Merge many axis-aligned boxes into one mesh."""
    centre, size, colour = (np.asarray(v, float) for v in (centre, size, colour))
    pos, nor, col = [], [], []
    for corners, normal in CUBE_FACES:
        pos.append(centre[:, None] + corners[None] * size[:, None])
        nor.append(np.broadcast_to(normal, pos[-1].shape))
        col.append(np.repeat(colour[:, None], 4, 1))
    pos, nor, col = (np.concatenate(v).reshape(-1, 3) for v in (pos, nor, col))
    quads = np.arange(len(pos) // 4)[:, None] * 4
    idx = (quads + [0, 1, 2, 0, 2, 3]).ravel()
    return pos, nor, pos[:, :2] * 0.2, np.hstack([col, np.ones((len(col), 1))]), idx


COVERS = np.array([[.30, .05, .04], [.05, .14, .10], [.05, .08, .20], [.28, .16, .06],
                   [.36, .27, .14], [.16, .05, .14], [.10, .06, .04]])


def bookcase(width, height, shelves, seed):
    rng = np.random.default_rng(seed)
    w, h, gap = width, height, height / shelves
    wood = [0.10, 0.045, 0.02]
    c, s, k = [], [], []

    def add(centre, size, colour):
        c.append(centre)
        s.append(size)
        k.append(colour)

    add([0, h / 2, -2.4], [w, h, 0.4], wood)
    for side in (-1, 1):
        add([side * w / 2, h / 2, 0], [0.9, h + 1, 5.4], wood)
    for i in range(shelves + 1):
        add([0, i * gap, 0], [w, 0.5, 5], wood)
    for i in range(shelves):
        x = -w / 2 + 0.6
        while x < w / 2 - 1.6:
            if rng.random() < 0.06:          # leave the odd gap
                x += rng.uniform(0.8, 2.5)
                continue
            thick = rng.uniform(0.5, 1.15)
            tall = gap * rng.uniform(0.58, 0.86)
            deep = rng.uniform(3.2, 4.2)
            y, z = i * gap + 0.25 + tall / 2, deep / 2 - 2.0
            cover = COVERS[rng.integers(len(COVERS))] * rng.uniform(0.7, 1.5)
            add([x + thick / 2, y, z], [thick * 0.94, tall, deep], cover)
            if rng.random() < 0.6:           # gilt bands on the spine
                for f in (-0.32, 0.30):
                    add([x + thick / 2, y + f * tall, z + 0.03],
                        [thick * 0.96, 0.16, deep], [0.75, 0.50, 0.16])
            x += thick
    return boxes(c, s, k)


NEON = np.array([[1, .16, .55], [.10, .85, 1], [1, .55, .12], [.62, .25, 1]])


def towers(seed):
    """Blocks making up the city: lists of (centre, size, is top tier, faces street)."""
    rng = np.random.default_rng(seed)
    ground, blocks = -130, []

    def tower(x, z, w, d, top, side):
        """Stack one to three tiers, each narrower than the one below."""
        low, tiers = ground, rng.integers(1, 4) if top > 20 else 1
        for t in range(tiers):
            high = top if t == tiers - 1 else low + (top - low) * rng.uniform(0.55, 0.8)
            blocks.append(([x, (low + high) / 2, z], [w, high - low, d], t == tiers - 1, side))
            low = high
            w, d = w * rng.uniform(0.6, 0.85), d * rng.uniform(0.6, 0.85)

    for side in (-1, 1):
        z = 40.0
        while z > -700:
            d = rng.uniform(28, 52)
            if not -235 < z - d / 2 < -165:               # leave a side street
                w = rng.uniform(34, 50)
                top = rng.uniform(35, 120) if z > -120 else rng.uniform(-15, 150)
                tower(side * (37 + rng.uniform(0, 6) + w / 2), z - d / 2, w, d, top, -side)
            z -= d + rng.uniform(2, 6)
        for z in np.arange(-60, -760, -75):               # taller row behind
            tower(side * rng.uniform(115, 150), z, 50, 48, rng.uniform(90, 260), -side)
    for x in np.arange(-200, 201, 50):                    # and the far end
        tower(x, -860 + rng.uniform(-40, 40), 42, 42, rng.uniform(60, 230), 0)
    return blocks


def facades(seed):
    """Tower walls, with UVs that tile a 16 x 16 window texture."""
    rng = np.random.default_rng(seed + 1)
    blocks = towers(seed)
    centre, size = (np.array([b[i] for b in blocks], float) for i in (0, 1))
    tint = rng.uniform(0.5, 1.2, (len(blocks), 1)) * rng.uniform(0.8, 1.1, (len(blocks), 3))
    pos, nor, _, colour, idx = boxes(centre, size, tint)

    # Corners come out face by face, then block by block, so match that order
    per_corner = np.tile(np.repeat(np.arange(len(blocks)), 4), 6)
    floor_height = rng.uniform(4.2, 6.0, len(blocks))[per_corner]
    shift = rng.integers(0, 16, (len(blocks), 2))[per_corner]
    across = np.where(np.abs(nor[:, 0]) > 0.5, pos[:, 2], pos[:, 0])
    uv = np.stack([across / floor_height, pos[:, 1] / floor_height], -1)
    uv = (uv + shift) / 16
    uv[np.abs(nor[:, 1]) > 0.5] = 0.001                   # plain roofs
    return pos, nor, uv, colour, idx


def neon_trim(seed):
    """Glowing strips on the towers. Colours above 1 are what makes them bloom."""
    rng = np.random.default_rng(seed + 2)
    c, s, k = [], [], []
    for (x, y, z), (w, h, d), top, side in towers(seed):
        colour = NEON[rng.integers(len(NEON))] * rng.uniform(1.2, 2.4)
        roof = y + h / 2
        if top and rng.random() < 0.6:                    # outline the roof
            for sx in (-1, 1):
                c.append([x + sx * w / 2, roof, z]), s.append([0.5, 0.5, d + 0.5]), k.append(colour)
                c.append([x, roof, z + sx * d / 2]), s.append([w + 0.5, 0.5, 0.5]), k.append(colour)
        if side and rng.random() < 0.45:                  # corners facing the street
            for sz in (-1, 1):
                c.append([x + side * w / 2, y, z + sz * d / 2]), s.append([0.45, h, 0.45]), k.append(colour)
        if side and rng.random() < 0.4:                   # bands between floors
            for level in np.arange(roof - 6, max(roof - h, -90), -rng.uniform(18, 40)):
                c.append([x + side * w / 2, level, z]), s.append([0.5, 0.4, d]), k.append(colour * 0.8)
        if top and rng.random() < 0.5:                    # aircraft warning light
            c.append([x, roof + 9, z]), s.append([0.9, 0.9, 0.9]), k.append(np.array([3, .15, .1]))
    return boxes(c, s, k)


def masts(seed):
    """Rooftop clutter: a mast over every tower, some plant rooms and tanks."""
    rng = np.random.default_rng(seed + 3)
    c, s = [], []
    for (x, y, z), (w, h, d), top, _ in towers(seed):
        if top:
            roof = y + h / 2
            c.append([x, roof + 4.5, z]), s.append([0.4, 9, 0.4])
            for _ in range(rng.integers(1, 4)):
                size = rng.uniform([4, 2, 4], [w * 0.4, 6, d * 0.4])
                c.append([x + rng.uniform(-.28, .28) * w, roof + size[1] / 2, z + rng.uniform(-.28, .28) * d])
                s.append(size)
    return boxes(c, s, np.full((len(c), 3), 0.12))


def car_body():
    """A flying car, nose towards +z, about 9 units long and 4 wide."""
    # Outline of the hull from tail to nose, as (z, bottom, top, half width)
    hull = np.array([(-4.5, -.1, .5, 1.3), (-4.2, -.5, .75, 1.75), (-1.5, -.7, .85, 2.0),
                     (1.6, -.7, .75, 2.0), (3.6, -.5, .35, 1.7), (4.5, -.2, .05, 1.1)])
    cabin = np.array([(-3.4, .6, .8, 1.2), (-1.8, .6, 1.65, 1.15), (.2, .6, 1.7, 1.1), (2.3, .5, .72, 1.2)])
    pos, nor, col, idx, start = [], [], [], [], 0
    for shape, colour in ((hull, [1, 1, 1]), (cabin, [.03, .04, .06])):
        t = np.linspace(0, 2 * np.pi, 25)
        rounded = [np.sign(f(t)) * np.abs(f(t)) ** 0.6 for f in (np.cos, np.sin)]
        z, low, high, half = shape.T[:, :, None]
        grid = np.stack([half * rounded[0], (low + high) / 2 + (high - low) / 2 * rounded[1],
                         np.broadcast_to(z, (len(shape), 25))], -1)
        p, n, _, _, i = surface(grid, loop=True)
        pos.append(p)
        nor.append(n)
        col.append(np.tile([*colour, 1.0], (len(p), 1)))
        idx.append(i + start)
        start += len(p)
    pos = np.vstack(pos)
    return pos, np.vstack(nor), pos[:, :2], np.vstack(col), np.concatenate(idx)


def car_lights():
    c, s, k = [], [], []
    for side in (-1, 1):
        c.append([side * 1.05, -.02, 4.25]), s.append([.75, .16, .3]), k.append([3.2, 3.4, 4.0])
        c.append([side * 1.0, .28, -4.42]), s.append([.9, .16, .25]), k.append([2.6, .04, .03])
        c.append([side * 1.15, -.78, 0]), s.append([.22, .12, 5.5]), k.append([.15, 1.3, 2.0])
    return boxes(c, s, k)


def crack_uv(crack, heat):
    """How cracked and how hot each point is, passed to embers.frag as its UVs."""
    return np.stack([crack, heat], -1).reshape(-1, 2)


def burnt_log(radius, length, seed):
    """A charred log lying along x, its bark split into blocks by the heat."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-length / 2, length / 2, 150)
    a = np.linspace(0, 2 * np.pi, 97)
    a, x = np.meshgrid(a, x)
    _, gap = cells(x * 0.75, a * radius, radius * 0.42, rng, wrap=2 * np.pi * radius)
    crack = np.clip(1 - gap / 0.26, 0, 1)
    lumps = sum(np.sin(x * rng.uniform(.1, .5) + k * a + rng.uniform(0, 6)) for k in (1, 2, 3, 5)) / 4
    r = radius * (1 + 0.07 * lumps - 0.10 * crack**1.5)
    bend = 0.35 * np.sin(x * 0.13 + rng.uniform(0, 6))
    ends = np.clip((length / 2 - np.abs(x)) / 0.5, 0, 1)
    grid = np.stack([x, r * np.cos(a) * (0.86 + 0.14 * ends) + bend, r * np.sin(a) * (0.86 + 0.14 * ends)], -1)
    grid[:, -1] = grid[:, 0]
    crack[:, -1] = crack[:, 0]
    # Burning hardest underneath, and in patches along its length
    heat = 0.62 - 0.38 * np.cos(a) + 0.25 * np.sin(x * 0.31 + rng.uniform(0, 6))

    def cap(ring, flip):
        """Close off an end, with growth rings and splits glowing from inside."""
        middle = ring.mean(0)
        s = np.linspace(0, 1, 14)[:, None, None]
        disc = middle + (ring - middle) * (s if flip else 1 - s)
        theta = np.linspace(0, 2 * np.pi, 97)
        out = np.linspace(0, 1, 14)[:, None] if flip else np.linspace(1, 0, 14)[:, None]
        c = np.zeros((14, 97))
        for at, wide in zip(rng.uniform(0, 2 * np.pi, 5), rng.uniform(0.05, 0.16, 5)):
            c += np.exp(-((np.sin((theta - at) / 2) * 2 / wide) ** 2)) * np.clip(out * 2.5 - 0.3, 0, 1)
        c = np.clip(c * 0.7 + 0.25 * np.exp(-(((out * 4) % 1 - 0.5) / 0.15) ** 2), 0, 1)
        return surface(disc, crack_uv(c, np.full_like(c, 0.75)), loop=True)

    parts = [surface(grid, crack_uv(crack, heat), loop=True), cap(grid[0], True), cap(grid[-1], False)]
    return merge(parts)


def ember_bed(width, depth, seed):
    """A heap of glowing coals and ash, highest in the middle."""
    rng = np.random.default_rng(seed)
    x, z = np.meshgrid(np.linspace(-width / 2, width / 2, 300), np.linspace(depth / 2, -depth / 2, 150))
    near, gap = cells(x, z, 2.1, rng)
    small, small_gap = cells(x, z, 0.8, rng)
    rx, rz = x / width * 2, z / depth * 2
    heap = np.clip(1 - rx**2 * 0.9 - rz**2 * 0.6, 0, 1)
    y = heap * 2.6 + np.sqrt(np.clip(1 - near**2 * 1.3, 0, 1)) * 1.15 + (1 - small) * 0.25
    crack = np.maximum(np.clip(1 - gap / 0.34, 0, 1), 0.5 * np.clip(1 - small_gap / 0.25, 0, 1))
    return surface(np.stack([x, y, z], -1), crack_uv(crack, 0.12 + 1.05 * heap))


def fireback(width, height):
    """The cast plate at the back, facing +z, with a sunburst in relief."""
    x, y = np.meshgrid(np.linspace(-1, 1, 321) * width / 2, np.linspace(-1, 1, 221) * height / 2)

    def rise(d, soft=0.22):
        return np.clip(d / soft + 0.5, 0, 1)

    edge = np.minimum(width / 2 - np.abs(x), height / 2 - np.abs(y))
    relief = 0.9 * rise(1.5 - np.abs(edge - 1.5)) + 0.4 * rise(0.25 - np.abs(edge - 4.0))
    r, a = np.hypot(x, y), np.arctan2(y, x)
    for count, tip, wide, turn in ((12, 10.2, 1.5, 0), (12, 7.6, 1.2, np.pi / 12)):
        da = (a + turn + np.pi / count) % (2 * np.pi / count) - np.pi / count
        ray = (1 - (r - 4) / (tip - 4)) * wide / 2 - np.abs(np.sin(da)) * r
        ridge = np.clip(ray / 1.1, 0, 1) * (r > 3.5) * (np.cos(da) > 0)
        relief = np.maximum(relief, 0.95 * ridge)
    dome = np.sqrt(np.clip(1 - (r / 4.1) ** 2, 0, 1)) * 1.5
    face = (0.45 * np.exp(-(((np.abs(x) - 1.35) / 0.55) ** 2 + ((y - 0.75) / 0.28) ** 2))
            + 0.40 * np.exp(-((np.hypot(x, y - 0.3) - 2.0) / 0.2) ** 2) * (y < -0.75))
    nose = 0.45 * np.exp(-((x / 0.32) ** 2 + ((y + 0.1) / 0.75) ** 2))
    relief = np.maximum(relief, dome - face * (r < 3.6) + nose)
    return surface(np.stack([x, y, relief], -1), uv_scale=0.04)


def rods(ends, thickness, sides=8):
    """Round bars between pairs of points: ends is n x 2 x 3."""
    ends = np.asarray(ends, float)
    along = ends[:, 1] - ends[:, 0]
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    helper = np.where(np.abs(along[:, [1]]) < 0.9, [[0.0, 1, 0]], [[1.0, 0, 0]])
    u = np.cross(helper, along)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(along, u)
    a = np.linspace(0, 2 * np.pi, sides + 1)[:, None]
    normal = np.cos(a) * u[:, None] + np.sin(a) * v[:, None]              # n x sides x 3
    pos = ends[:, :, None] + normal[:, None] * thickness / 2              # n x 2 x sides x 3
    nor = np.broadcast_to(normal[:, None], pos.shape)
    one = grid_indices(2, sides + 1)[::-1]
    idx = (np.arange(len(ends))[:, None] * 2 * (sides + 1) + one).ravel()
    pos = pos.reshape(-1, 3)
    return pos, nor.reshape(-1, 3), pos[:, :2], None, idx


def wireframe(kind, radius, thickness):
    """The edges of a regular solid, with a ball at each corner to look at."""
    g = (1 + 5**0.5) / 2
    signs = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)

    def rolled(a, b):
        flat = [(0, p * a, q * b) for p in (-1, 1) for q in (-1, 1)]
        return np.array([np.roll(c, k) for c in flat for k in range(3)], float)

    points = {"tetrahedron": lambda: signs[signs.prod(1) > 0],
              "cube": lambda: signs,
              "octahedron": lambda: np.vstack([np.eye(3), -np.eye(3)]),
              "icosahedron": lambda: rolled(1, g),
              "dodecahedron": lambda: np.vstack([signs, rolled(1 / g, g)])}[kind]()
    points *= radius / np.linalg.norm(points[0])
    gaps = np.linalg.norm(points[:, None] - points, axis=-1)
    i, j = np.nonzero(np.triu(gaps < gaps[gaps > 1e-6].min() * 1.01, 1))
    parts = [rods(np.stack([points[i], points[j]], 1), thickness)]
    t = np.linspace(-np.pi / 2, np.pi / 2, 9)
    ball = np.stack([np.cos(t), np.sin(t)], -1) * thickness * 1.25
    for p in points:
        pos, *rest = revolve(ball, 12, 360)
        parts.append((pos + p, *rest))
    return merge(parts)


def grid_room(columns, rows, deep, step):
    """Lines ruled on the walls, floor, ceiling and back of a room behind z = 0."""
    w, h, d = columns * step / 2, rows * step / 2, deep * step
    lines = []
    for x in np.linspace(-w, w, columns + 1):
        lines += [[(x, y, 0), (x, y, -d)] for y in (-h, h)] + [[(x, -h, -d), (x, h, -d)]]
    for y in np.linspace(-h, h, rows + 1):
        lines += [[(x, y, 0), (x, y, -d)] for x in (-w, w)] + [[(-w, y, -d), (w, y, -d)]]
    for z in np.linspace(-step, -d, deep):
        lines += [[(-w, y, z), (w, y, z)] for y in (-h, h)] + [[(x, -h, z), (x, h, z)] for x in (-w, w)]
    return rods(lines, 0.22, 6)


def tube(path, radii, sides, flutes=0.0):
    """A tapering branch along a path, with bark UVs."""
    path, radii = np.asarray(path, float), np.asarray(radii, float)
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    helper = [1.0, 0, 0] if abs(along[0][0]) < 0.8 else [0, 0, 1.0]
    u = np.cross(helper, along)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(along, u)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    r = radii[:, None] * (1 + flutes * np.sin(a * 5 + 1) * (radii / radii[0])[:, None] ** 3)
    grid = path[:, None] + r[..., None] * (np.cos(a)[:, None] * u[:, None] + np.sin(a)[:, None] * v[:, None])
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    wraps = max(1, round(radii[0] * 0.6))
    uv = np.stack(np.broadcast_arrays(a / (2 * np.pi) * wraps, length[:, None] / 14), -1)
    return surface(grid, uv.reshape(-1, 2), loop=True)


def grow(rng, start, heading, length, radius, level, parts):
    """Add a branch, and the smaller ones that split from it."""
    steps = (18, 8, 6, 4)[level]
    heading = heading / np.linalg.norm(heading)
    path = [np.asarray(start, float)]
    for i in range(steps):
        wander = rng.normal(0, (0.035, 0.16, 0.22, 0.25)[level], 3)
        lift = (0.05, 0.05, 0.02, 0.0)[level]
        heading = heading + wander + [0, lift, 0]
        heading /= np.linalg.norm(heading)
        path.append(path[-1] + heading * length / steps)
    path = np.array(path)
    t = np.linspace(0, 1, steps + 1)
    radii = radius * (1 - 0.82 * t)
    if level == 0:
        radii += radius * 0.9 * np.exp(-t * 26)           # roots flare out
    parts.append(tube(path, radii, (14, 7, 5, 4)[level], flutes=0.12 if level == 0 else 0))
    if level == 3:
        return
    for at in np.linspace((0.22, 0.25, 0.2)[level], 0.97, (17, 6, 4)[level]) + rng.uniform(-0.03, 0.03):
        k = int(at * steps)
        origin = path[k] + (path[min(k + 1, steps)] - path[k]) * (at * steps - k)
        side = np.cross(path[min(k + 1, steps)] - path[max(k - 1, 0)], rng.standard_normal(3))
        side /= np.linalg.norm(side)
        ahead = (path[min(k + 1, steps)] - path[max(k - 1, 0)])
        ahead /= np.linalg.norm(ahead)
        child = length * (0.42, 0.45, 0.42)[level] * rng.uniform(0.5, 1.1) * (1.15 - 0.75 * at)
        grow(rng, origin, side + ahead * rng.uniform(0.15, 0.7), child,
             max(radius * (1 - 0.82 * at) * 0.42, 0.035), level + 1, parts)


def tree(seed):
    """A bare winter tree about 75 units tall, standing on y = 0."""
    rng = np.random.default_rng(seed)
    parts = []
    grow(rng, [0, -1.5, 0], np.array([0, 1.0, 0]), 75, 2.0, 0, parts)
    return merge(parts)


def bough(seed):
    """A branch curving from beside the path out through the glass."""
    rng = np.random.default_rng(seed)
    bend = np.array([(31.5, 10.5, -17), (18, 11, -4), (9, 4, 6), (3, 2, 13)], float)
    t = np.linspace(0, 1, 26)[:, None]
    path = ((1 - t) ** 3 * bend[0] + 3 * (1 - t) ** 2 * t * bend[1]
            + 3 * (1 - t) * t**2 * bend[2] + t**3 * bend[3])
    parts = [tube(path, 1.0 - 0.86 * t[:, 0], 12)]
    for at in (0.22, 0.35, 0.46, 0.57, 0.66, 0.82, 0.90):
        k = int(at * 25)
        heading = (path[k + 1] - path[k]) / np.linalg.norm(path[k + 1] - path[k])
        side = np.array([rng.uniform(-0.5, 0.5), rng.choice([-1, 1]) * rng.uniform(0.4, 1), rng.uniform(-0.3, 0.3)])
        grow(rng, path[k], heading * 0.8 + side, 10 * (1.15 - at), 0.34 * (1.2 - at), 2, parts)
    return merge(parts)


def path_centre(z):
    return 11 * np.sin(z / 62) * np.clip(-z / 60, 0, 1)


def ground_height(x, z):
    """Rolling ground, with a path worn into it."""
    off = np.abs(x - path_centre(z))
    bumps = 0.9 * np.sin(x * 0.11 + 1) * np.cos(z * 0.08) + 0.5 * np.sin(x * 0.23 + z * 0.19)
    banks = 3.0 * (1 - np.exp(-((off / 17) ** 2)))
    return -21 + banks + bumps * np.clip(off / 12, 0.15, 1) + 0.006 * np.clip(-z - 80, 0, None)


def forest_floor():
    x, z = np.meshgrid(np.linspace(-190, 190, 200), np.linspace(20, -360, 220))
    return surface(np.stack([x, ground_height(x, z), z], -1), np.stack([x, z], -1).reshape(-1, 2) / 26)


def forest_layout(seed):
    """Where each tree stands: kept off the path, and apart from one another."""
    rng = np.random.default_rng(seed)
    trees = [(31.0, -17.0), (-27.0, -13.0)]               # the first one holds the bough
    for _ in range(6000):
        z = -20 - 300 * rng.random() ** 1.2
        x = rng.uniform(-1, 1) * (45 - z * 0.62)
        if abs(x - path_centre(z)) > 12 and all(np.hypot(x - a, z - b) > 13 for a, b in trees):
            trees.append((x, z))
        if len(trees) == 78:
            break
    return [{"x": float(x), "y": float(ground_height(x, z)), "z": float(z), "kind": i % 6 + 1,
             "turn": float(rng.uniform(0, 360)), "lean": float(rng.normal(0, 2.0)) if i else 0.0,
             "size": float(rng.uniform(0.75, 1.25))} for i, (x, z) in enumerate(trees)]


def ferns(seed):
    """Clumps of fern along the banks of the path, as one mesh."""
    rng = np.random.default_rng(seed)
    corners, shades = [], []
    for _ in range(170):
        z = 4 - 150 * rng.random() ** 1.4
        x = path_centre(z) + rng.choice([-1, 1]) * (6.5 + 30 * rng.random() ** 1.5)
        root = np.array([x, ground_height(x, z) - 0.2, z])
        size = rng.uniform(0.65, 1.25)
        for turn in np.linspace(0, 2 * np.pi, 10, endpoint=False) + rng.uniform(0, 0.5, 10):
            out = np.array([np.cos(turn), 0, np.sin(turn)])
            across = np.array([-out[2], 0, out[0]])
            reach, lift = size * rng.uniform(3.6, 5.2), size * rng.uniform(3.0, 5.0)
            t = np.linspace(0.12, 1, 17)[:, None]
            rib = root + out * reach * t + np.array([0, 1, 0]) * lift * (t * 1.9 - t**2 * 1.45)
            wide = size * 1.05 * np.sin(np.pi * np.clip(t * 0.86 + 0.10, 0, 1)) + 0.03
            step = np.gradient(rib, axis=0)
            for s in (-1, 1):                             # leaflets, as pointed slivers
                tip = rib + s * across * wide + step * 0.9 - [0, 0.12, 0] * wide
                corners.append(np.stack([rib - step * 0.32, rib + step * 0.32, tip], 1))
                shades.append(np.repeat(rng.uniform(0.45, 1.0) * (0.45 + 0.55 * t), 3, 1))
    pos = np.concatenate(corners)
    normal = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
    normal *= np.where(normal[:, [1]] < 0, -1, 1)
    shade = np.concatenate(shades).ravel()
    pos = pos.reshape(-1, 3)
    return (pos, np.repeat(normal, 3, 0), pos[:, [0, 2]],
            np.stack([shade, shade, shade, np.ones_like(shade)], -1), np.arange(len(pos)))


def leaf():
    """A small curled leaf, pointed at both ends."""
    t, s = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 5))
    wide = 0.52 * np.cos(t * np.pi / 2) ** 0.8
    return surface(np.stack([t, 0.25 * t**2 + 0.22 * np.abs(s) * wide, -s * wide], -1))


class MeshFactory(QObject):
    """Makes meshes for QML, sharing one copy between identical requests."""

    def __init__(self):
        super().__init__()
        self._made = {}

    def _get(self, build, *args):
        key = (build, *args)
        if key not in self._made:
            made = Mesh(*build(*args))
            # Otherwise QML would delete it along with the scene that asked
            QQmlEngine.setObjectOwnership(made, QQmlEngine.ObjectOwnership.CppOwnership)
            self._made[key] = made
        return self._made[key]

    @pyqtSlot(str, int, result=QQuick3DGeometry)
    @pyqtSlot(str, int, float, result=QQuick3DGeometry)
    def lathe(self, profile, segments, sweep=360.0):
        """A turned shape, from an outline "r y, r y, ..." going upwards."""
        points = tuple(tuple(map(float, p.split())) for p in profile.split(","))
        return self._get(revolve, points, segments, sweep)

    @pyqtSlot(float, float, float, int, result=QQuick3DGeometry)
    @pyqtSlot(float, float, float, int, float, result=QQuick3DGeometry)
    def torus(self, radius, width, height, segments, sweep=360.0):
        """A ring, or an arch if sweep < 360, with an oval cross-section."""
        return self._get(torus, radius, width, height, segments, sweep)

    @pyqtSlot(float, float, float, float, result=QQuick3DGeometry)
    def arcadeBay(self, width, archRadius, height, depth):
        """A wall with an arched opening, springing from y = 0 at x = 0."""
        return self._get(arcade_bay, width, archRadius, height, depth)

    @pyqtSlot(str, float, float, result=QQuick3DGeometry)
    def wireframe(self, kind, radius, thickness):
        """A regular solid, such as "cube" or "icosahedron", made of rods."""
        return self._get(wireframe, kind, radius, thickness)

    @pyqtSlot(int, int, int, float, result=QQuick3DGeometry)
    def gridRoom(self, columns, rows, deep, step):
        return self._get(grid_room, columns, rows, deep, step)

    @pyqtSlot(int, result=QQuick3DGeometry)
    def tree(self, seed):
        return self._get(tree, seed)

    @pyqtSlot(int, result=QQuick3DGeometry)
    def bough(self, seed):
        return self._get(bough, seed)

    @pyqtSlot(int, result=QQuick3DGeometry)
    def ferns(self, seed):
        return self._get(ferns, seed)

    @pyqtSlot(result=QQuick3DGeometry)
    def forestFloor(self):
        return self._get(forest_floor)

    @pyqtSlot(result=QQuick3DGeometry)
    def leaf(self):
        return self._get(leaf)

    @pyqtSlot(int, result="QVariantList")
    def forestLayout(self, seed):
        """Position, turn, lean, size and kind of every tree."""
        return forest_layout(seed)

    @pyqtSlot(float, float, int, result=QQuick3DGeometry)
    def burntLog(self, radius, length, seed):
        return self._get(burnt_log, radius, length, seed)

    @pyqtSlot(float, float, int, result=QQuick3DGeometry)
    def emberBed(self, width, depth, seed):
        return self._get(ember_bed, width, depth, seed)

    @pyqtSlot(float, float, result=QQuick3DGeometry)
    def fireback(self, width, height):
        return self._get(fireback, width, height)

    @pyqtSlot(str, int, result=QQuick3DGeometry)
    def city(self, part, seed):
        """One layer of the city: "facades", "neon" or "masts"."""
        return self._get({"facades": facades, "neon": neon_trim, "masts": masts}[part], seed)

    @pyqtSlot(str, result=QQuick3DGeometry)
    def car(self, part):
        """A flying car's "body" or "lights"."""
        return self._get({"body": car_body, "lights": car_lights}[part])

    @pyqtSlot(float, float, int, int, result=QQuick3DGeometry)
    def bookcase(self, width, height, shelves, seed):
        """Shelves of random books, facing +z, standing on y = 0."""
        return self._get(bookcase, width, height, shelves, seed)
