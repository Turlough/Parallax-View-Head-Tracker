"""Generate the procedural textures in assets/. Run: uv run tools/make_textures.py"""

from pathlib import Path

import cv2
import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets"
rng = np.random.default_rng(7)


def noise(h, w, falloff=1.8, stretch=1.0):
    """Seamlessly tiling fractal noise, 0..1. A larger falloff is smoother."""
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.rfftfreq(w)[None, :] * w * stretch
    f = np.hypot(fy, fx)
    f[0, 0] = np.inf
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) / f**falloff, (h, w))
    n = (n - n.mean()) / n.std()
    return np.clip(n / 5 + 0.5, 0, 1)


def ramp(t, *stops):
    """Map 0..1 values through (position, (r, g, b)) colour stops."""
    pos = [s[0] for s in stops]
    return np.stack([np.interp(t, pos, [s[1][c] for s in stops]) for c in range(3)], -1)


def save(name, rgb):
    img = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    img = img[..., ::-1] if img.ndim == 3 else img
    options = [cv2.IMWRITE_JPEG_QUALITY, 92] if name.endswith(".jpg") else []
    cv2.imwrite(str(OUT / name), img, options)


def normals(height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(height)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def floor():
    s = 1024
    vein = np.abs(noise(s, s, 1.7) - 0.5) * 2
    vein = np.exp(-vein * 45)[..., None]
    cloud = noise(s, s, 1.5)[..., None]
    y, x = np.mgrid[0:s, 0:s] / s
    light = ((x < 0.5) ^ (y < 0.5))[..., None]
    dark_stone = np.array([0.035, 0.05, 0.085]) * (0.6 + cloud) + vein * [0.30, 0.24, 0.13]
    light_stone = np.array([0.42, 0.38, 0.33]) * (0.7 + 0.6 * cloud) - vein * 0.10
    rgb = np.where(light, light_stone, dark_stone)
    edge = np.minimum(np.abs((x * 2 + 0.5) % 1 - 0.5), np.abs((y * 2 + 0.5) % 1 - 0.5))
    grout = np.clip(edge / 0.008, 0, 1)
    save("floor.jpg", rgb * (0.35 + 0.65 * grout[..., None]))
    save("floor_normal.png", normals(grout * 0.6, 1.0))


def stone():
    s = 1024
    n = noise(s, s, 1.3)
    save("stone.jpg", ramp(n, (0.1, (0.40, 0.35, 0.29)), (0.5, (0.58, 0.52, 0.44)),
                           (0.9, (0.70, 0.64, 0.55))))
    save("stone_normal.png", normals(noise(s, s, 1.35), 9))


def planets():
    h, w = 512, 1024
    lat = np.linspace(-1, 1, h)[:, None]

    n = noise(h, w, 1.6)
    ocean = ramp(n, (0.0, (0.01, 0.05, 0.16)), (0.52, (0.03, 0.22, 0.38)),
                 (0.54, (0.55, 0.48, 0.28)), (0.60, (0.13, 0.32, 0.12)),
                 (0.85, (0.36, 0.30, 0.20)))
    cloud = np.clip((noise(h, w, 1.5, 0.6) - 0.52) * 6, 0, 1)
    ice = np.clip((np.abs(lat) + (n - 0.5) * 0.3 - 0.80) * 12, 0, 1)
    white = np.maximum(cloud * 0.85, ice)[..., None]
    save("planet_ocean.jpg", ocean * (1 - white) + white * 0.95)

    swirl = noise(h, w, 1.9, 2.0) - 0.5
    bands = 0.5 + 0.5 * np.sin(lat * 17 + 4 * np.sin(lat * 7) + swirl * 5)
    save("planet_gas.jpg", ramp(bands, (0, (0.42, 0.20, 0.10)), (0.35, (0.78, 0.50, 0.28)),
                                (0.7, (0.93, 0.80, 0.60)), (1, (0.98, 0.93, 0.82))))

    n = noise(h, w, 1.3)
    save("planet_rust.jpg", ramp(n, (0.1, (0.17, 0.05, 0.03)), (0.5, (0.58, 0.20, 0.08)),
                                 (0.9, (0.90, 0.50, 0.25))))

    n = noise(h, w, 1.8, 1.4)
    save("planet_ice.jpg", ramp(0.5 + 0.5 * np.sin(n * 24), (0, (0.10, 0.30, 0.48)),
                                (0.5, (0.35, 0.72, 0.82)), (1, (0.88, 0.97, 1.0))))

    # Moon: pale highlands, dark plains and a scatter of craters
    plains = np.clip((noise(h, w, 2.1) - 0.5) * 5, 0, 1)
    height = noise(h, w, 1.4) * 0.5
    lon, colat = np.meshgrid(np.linspace(0, 2 * np.pi, w), np.linspace(0, np.pi, h))
    point = np.stack([np.sin(colat) * np.cos(lon), np.cos(colat), np.sin(colat) * np.sin(lon)], -1)
    for _ in range(420):
        c = rng.standard_normal(3)
        c /= np.linalg.norm(c)
        size = 0.018 + 0.10 * rng.random() ** 6
        d = np.arccos(np.clip(point @ c, -1, 1)) / size
        height += 0.10 * np.exp(-((d - 1) / 0.16) ** 2) - 0.07 * (d < 0.9)
        if size > 0.075:                  # bright rays around the biggest
            height += 0.08 * np.exp(-d / 3)
    shade = 0.66 + 1.1 * (height - 0.25) - 0.36 * plains
    save("moon.jpg", shade[..., None] * [1.12, 1.10, 1.02])


def sky():
    h, w = 1024, 2048
    y = np.linspace(0, 1, h)[:, None]
    cloud = np.clip((noise(h, w, 1.7) - 0.42) * 2.4, 0, 1)
    hue = noise(h, w, 2.0)
    rgb = ramp(np.broadcast_to(y, (h, w)), (0, (0.006, 0.010, 0.035)),
               (0.55, (0.020, 0.045, 0.12)), (1, (0.09, 0.15, 0.26)))
    rgb = rgb + cloud[..., None] ** 1.5 * ramp(hue, (0.3, (0.05, 0.13, 0.28)),
                                               (0.7, (0.26, 0.08, 0.26)))
    for size, count in ((0.7, 2600), (1.1, 500), (1.9, 60)):
        layer = np.zeros((h, w), np.float32)
        layer[rng.integers(0, h, count), rng.integers(0, w, count)] = rng.uniform(0.3, 1, count)
        layer = cv2.GaussianBlur(layer, (0, 0), size) * size**2 * 7
        rgb = rgb + layer[..., None] * [0.9, 0.95, 1.0]
    save("sky.jpg", rgb)


def dust():
    y, x = np.mgrid[-1:1:64j, -1:1:64j]
    a = np.clip(1 - np.hypot(x, y), 0, 1) ** 2
    img = np.dstack([np.ones((64, 64, 3)), a])
    cv2.imwrite(str(OUT / "dust.png"), (img * 255).astype(np.uint8))


def environment():
    """Small HDR panorama of the hall, which the brass and marble reflect."""
    h, w = 256, 512
    v, u = np.mgrid[0:h, 0:w]
    u = u / w
    v = v / h
    img = ramp(v, (0, (0.05, 0.045, 0.05)), (0.5, (0.10, 0.075, 0.06)),
               (1, (0.015, 0.015, 0.025)))

    def blob(cu, cv_, su, sv, colour):
        du = (u - cu + 0.5) % 1 - 0.5
        g = np.exp(-((du / su) ** 2 + ((v - cv_) / sv) ** 2))
        return g[..., None] * np.array(colour)

    for i in range(10):                       # warm lanterns all the way round
        img = img + blob(i / 10 + 0.05, 0.44, 0.010, 0.035, (9, 4.6, 1.7))
    img = img + blob(0.5, 0.36, 0.07, 0.16, (0.8, 1.5, 3.2))   # moonlit archway
    img = img + blob(0.0, 0.22, 0.13, 0.07, (2.2, 1.9, 1.6))   # soft light by the viewer
    cv2.imwrite(str(OUT / "hall.hdr"), img[..., ::-1].astype(np.float32))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for make in (floor, stone, planets, sky, dust, environment):
        make()
