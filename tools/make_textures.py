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


NEON = [(1.0, 0.16, 0.55), (0.10, 0.85, 1.0), (1.0, 0.55, 0.12), (0.62, 0.25, 1.0),
        (0.25, 1.0, 0.60), (1.0, 0.25, 0.20)]


def windows():
    """Tower facade, 16 x 16 windows: wall colour, and the light from inside."""
    s, n = 2048, 16
    c = s // n
    wall = 0.10 + 0.10 * noise(s, s, 1.2)[..., None] * [0.9, 1.0, 1.15]
    glow = np.zeros((s, s, 3))
    y, x = np.mgrid[0:c, 0:c] / c
    pane = (x > 0.14) & (x < 0.86) & (y > 0.18) & (y < 0.80)
    frame = pane & ((np.abs(x - 0.5) < 0.015) | (np.abs(y - 0.36) < 0.012))
    for row in range(n):
        busy = rng.choice([0.12, 0.35, 0.65], p=[0.4, 0.4, 0.2])
        for col in range(n):
            at = np.s_[row * c:(row + 1) * c, col * c:(col + 1) * c]
            wall[at][pane] = [0.015, 0.02, 0.03]
            wall[at][y > 0.95] *= 0.5                     # line between floors
            if rng.random() > busy:
                continue
            tint = np.array([(1.0, 0.72, 0.38), (1.0, 0.86, 0.62), (0.62, 0.85, 1.0),
                             (1.0, 0.35, 0.60)][rng.choice(4, p=[0.5, 0.25, 0.17, 0.08])])
            room = 0.45 + 0.55 * np.exp(-((x - rng.uniform(0.3, 0.7)) ** 2 + (y - 0.2) ** 2) * 7)
            style = rng.random()
            if style < 0.3:                               # blinds
                room = room * np.where(y < rng.uniform(0.35, 0.8), 0.5 + 0.3 * (y * 26 % 1 > 0.4), 1)
            elif style < 0.5:                             # curtains
                room = room * np.where(np.abs(x - 0.5) > rng.uniform(0.12, 0.28), 0.45, 1)
            elif style < 0.68:                            # someone at home
                px = rng.uniform(0.3, 0.7)
                body = (np.abs(x - px) < 0.075) & (y > 0.52)
                room = np.where(body | (np.hypot(x - px, y - 0.46) < 0.045), 0.10, room)
            glow[at] = (room * pane * ~frame)[..., None] * tint * rng.uniform(0.35, 1.0)
    save("tower.jpg", wall)
    save("tower_glow.jpg", glow)


def signs():
    """Neon signs: bright tubes around a dark board."""
    font = cv2.FONT_HERSHEY_DUPLEX
    for i, text in enumerate(["NOODLES", "HOTEL", "ARCADE", "TEA", "MOON BAR", "RAMEN", "VINYL", "24H"]):
        colour, border = np.array(NEON[i % 6]), np.array(NEON[(i + 1) % 6])
        letters = text.replace(" ", "")
        w, h = 160, 60 + 104 * len(letters)
        tube, edge = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
        for k, ch in enumerate(letters):
            (tw, th), _ = cv2.getTextSize(ch, font, 3, 7)
            cv2.putText(tube, ch, ((w - tw) // 2, 82 + 104 * k + (th - 64) // 2 + 18), font, 3, 255, 7, cv2.LINE_AA)
        cv2.rectangle(edge, (12, 12), (w - 13, h - 13), 255, 5, cv2.LINE_AA)
        img = np.full((h, w, 3), 0.012)
        for shape, c in ((tube, colour), (edge, border)):
            shape = shape.astype(np.float32) / 255
            halo = cv2.GaussianBlur(shape, (0, 0), 11) * 0.9
            img = img + halo[..., None] * c + shape[..., None] * (0.72 * c + 0.28)
        save(f"sign_{i}.jpg", img)


def street():
    """The road far below: wet tarmac smeared with reflected neon."""
    h, w = 1024, 512
    img = np.zeros((h, w, 3), np.float32) + [0.010, 0.012, 0.022]
    for _ in range(260):
        bright = rng.uniform(0.1, 0.5)
        x = int(rng.choice([rng.uniform(0, 90), rng.uniform(w - 90, w), rng.uniform(0, w)]))
        cv2.ellipse(img, (x, int(rng.integers(0, h))), (int(rng.integers(3, 12)), int(rng.integers(40, 170))),
                    0, 0, 360, [float(v * bright) for v in NEON[rng.choice(4)]], -1)
    img = cv2.GaussianBlur(img, (0, 0), 13, borderType=cv2.BORDER_REFLECT)
    save("street.jpg", img * (0.45 + 1.1 * noise(h, w, 1.1)[..., None]))


def rain():
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    a = np.exp(-(x / 0.022) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** 1.5
    img = np.dstack([np.ones((128, 128, 3)), a])
    cv2.imwrite(str(OUT / "rain.png"), (img * 255).astype(np.uint8))


def hologram():
    s = 512
    y, x = np.mgrid[0:s, 0:s] / s
    lines = np.maximum(np.exp(-(((x * 16) % 1 - 0.5) / 0.05) ** 2), np.exp(-(((y * 10) % 1 - 0.5) / 0.04) ** 2))
    land = noise(s, s, 1.7) > 0.54
    img = (0.10 + 0.5 * land + 0.8 * lines) * (0.65 + 0.35 * ((y * 90) % 1 > 0.4))
    save("hologram.jpg", img[..., None] * [0.25, 0.9, 1.0])


def city_environment():
    """HDR panorama of the canyon, for wet metal to reflect."""
    h, w = 256, 512
    v, u = np.mgrid[0:h, 0:w]
    u, v = u / w, v / h
    img = ramp(v, (0, (0.02, 0.02, 0.06)), (0.5, (0.20, 0.07, 0.24)), (1, (0.02, 0.05, 0.08)))
    for _ in range(70):
        cu, cv_ = rng.random(), rng.uniform(0.25, 0.72)
        du = (u - cu + 0.5) % 1 - 0.5
        g = np.exp(-((du / rng.uniform(0.004, 0.012)) ** 2 + ((v - cv_) / rng.uniform(0.02, 0.07)) ** 2))
        img = img + g[..., None] * np.array(NEON[rng.integers(6)]) * rng.uniform(1, 5)
    cv2.imwrite(str(OUT / "city.hdr"), img[..., ::-1].astype(np.float32))


def fire_noise():
    """Random values for the flame shader. Green is red shifted by (37, 17)."""
    red = rng.integers(0, 256, (256, 256), dtype=np.uint8)
    green = np.roll(red, (-17, -37), (0, 1))
    cv2.imwrite(str(OUT / "fire_noise.png"), np.dstack([red * 0, green, red]))


def iron():
    s = 1024
    pits = noise(s, s, 0.9)
    broad = noise(s, s, 1.7)
    rust = np.clip((broad - 0.55) * 3, 0, 1)[..., None]
    grey = 0.17 + 0.09 * (pits - 0.5) + 0.07 * (broad - 0.5)
    save("iron.jpg", grey[..., None] * [1.0, 0.97, 0.95] * (1 - rust) + rust * [0.25, 0.15, 0.10])
    save("iron_normal.png", normals(cv2.GaussianBlur(pits.astype(np.float32), (0, 0), 1.2), 5))


def soot():
    """Smoke stains on the glass: thick in the corners, wiped clean in the middle."""
    h, w = 576, 1024
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    corner = (np.abs(x) ** 5 + np.abs(y) ** 5) ** 0.5
    top = np.clip(-y - 0.45, 0, 1) * 0.35
    cloud = noise(h, w, 1.5)
    a = np.clip((corner - 0.50) * 0.95 + top + (cloud - 0.5) * 0.7, 0, 0.93)
    a += 0.05 * np.clip((noise(h, w, 1.1, 0.15) - 0.55) * 5, 0, 1)      # smears
    cv2.imwrite(str(OUT / "soot.png"), (np.dstack([np.full((h, w, 3), [0.010, 0.014, 0.020]),
                                                   np.clip(a, 0, 1)]) * 255).astype(np.uint8))


def bark():
    s = 1024
    # Fissures run along the trunk, which is down the image
    height = np.clip(np.abs(noise(s, s, 1.35, 0.22) - 0.5) * 5, 0, 1)
    tone = 0.10 + 0.34 * height + 0.22 * (noise(s, s, 1.0) - 0.5)
    lichen = np.clip((noise(s, s, 1.5) - 0.62) * 5, 0, 1)
    save("bark.jpg", np.repeat((tone * (1 - lichen) + 0.55 * lichen)[..., None], 3, -1))
    save("bark_normal.png", normals(cv2.GaussianBlur(height.astype(np.float32), (0, 0), 1.5), 5))


def litter():
    """Fallen leaves. Plenty of small detail gives the eyes something to match."""
    s = 1024
    img = np.full((s, s), 40, np.uint8)
    for i in range(5200):
        x, y = rng.integers(0, s, 2)
        shade = int(np.clip(rng.normal(60 + 60 * i / 5200, 34), 12, 215))
        size = (int(rng.integers(8, 20)), int(rng.integers(3, 8)))
        angle = int(rng.integers(0, 180))
        for ox in (-s, 0, s):                             # wrap round, so that it tiles
            for oy in (-s, 0, s):
                if -24 < x + ox < s + 24 and -24 < y + oy < s + 24:
                    centre = (int(x + ox), int(y + oy))
                    cv2.ellipse(img, centre, size, angle, 0, 360, shade, -1, cv2.LINE_AA)
                    cv2.ellipse(img, centre, (size[0], 0), angle, 0, 360, shade // 2, 1, cv2.LINE_AA)
    save("litter.jpg", np.repeat(img[..., None] / 255, 3, -1))


def mist():
    h, w = 256, 1024
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    a = np.clip(1 - x**2, 0, 1) * np.clip(1 - y**2, 0, 1) ** 1.5 * np.clip((noise(h, w, 1.7) - 0.25) * 2, 0, 1)
    cv2.imwrite(str(OUT / "mist.png"), (np.dstack([np.ones((h, w, 3)), a]) * 255).astype(np.uint8))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for make in (floor, stone, planets, sky, dust, environment,
                 windows, signs, street, rain, hologram, city_environment,
                 fire_noise, iron, soot, bark, litter, mist):
        make()
