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

    @pyqtSlot(float, float, int, int, result=QQuick3DGeometry)
    def bookcase(self, width, height, shelves, seed):
        """Shelves of random books, facing +z, standing on y = 0."""
        return self._get(bookcase, width, height, shelves, seed)
