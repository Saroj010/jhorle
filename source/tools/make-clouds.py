# Renders the drifting clouds, the valley fog, the rain and the flickering lamplight for the site background.
#   python3 source/tools/make-clouds.py <media folder>
# Each cloud is a small 3D volume of fractal noise. Light from a low sun (or the moon) is followed through the volume, so thick parts
# are shaded and thin edges glow, the way real cumulus looks. Needs numpy, scipy, opencv-python-headless, pillow.
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, zoom

OUT = sys.argv[1]
W, H, D = 400, 168, 120  # volume size: across, up, deep


def fractal(rng, shape, first, octaves, gain=.5, billow=False):
    total, amp, norm = np.zeros(shape, np.float32), 1., 0.
    for o in range(octaves):
        cells = [max(2, int(np.ceil(s / first * 2 ** o))) + 3 for s in shape]
        grid = rng.random(cells).astype(np.float32)
        axes = np.meshgrid(*[np.arange(s, dtype=np.float32) / first * 2 ** o + 1 for s in shape], indexing='ij', sparse=True)
        layer = map_coordinates(grid, np.broadcast_arrays(*axes), order=1 if o > 2 else 3, mode='nearest')
        total += amp * (np.abs(layer * 2 - 1) if billow else layer)
        norm += amp
        amp *= gain
    return total / norm


def cumulus(seed, puffs, flat=.76):
    """density volume [y, x, z]; puffs are (x, y, radius) in parts of the picture height"""
    rng = np.random.default_rng(seed)
    y, x, z = np.meshgrid(np.arange(H, dtype=np.float32), np.arange(W, dtype=np.float32), np.arange(D, dtype=np.float32), indexing='ij', sparse=True)
    body = np.full((H, W, D), -1, np.float32)
    for px, py, r in puffs:
        zc = D / 2 + rng.uniform(-.12, .12) * D
        d = 1 - np.sqrt((x - px * W) ** 2 + ((y - py * H) * 1.1) ** 2 + ((z - zc) * 1.05) ** 2) / (r * H)
        body = np.maximum(body, d)
    big = fractal(rng, (H, W, D), 44, 3)
    lumps = 1 - fractal(rng, (H, W, D), 26, 5, .56, True)
    d = body * 1.3 + (big - .5) * 1.0 + (lumps - .60) * 1.05
    base = np.clip((flat * H - y + (big - .5) * 34) / 13, 0, 1)
    edge = np.clip(np.minimum(x, W - 1 - x) / 26, 0, 1) * np.clip(np.minimum(y, H - 1 - y) / 12, 0, 1)
    return np.clip(d * 3.2, 0, 1) * base * edge


def light(vol, sun=(.62, -.66, -.42), k=.085):
    """how much light reaches every point: march towards the sun on a half-size copy"""
    s = vol[::2, ::2, ::2]
    pos = [a.astype(np.float32) for a in np.meshgrid(*[np.arange(n) for n in s.shape], indexing='ij')]
    sun = np.array(sun) / np.linalg.norm(sun)
    dx, dy, dz = sun
    depth = np.zeros_like(s)
    step = 2.2
    for i in range(1, 17):
        t = step * i * (1 + i * .05)
        depth += map_coordinates(s, [pos[0] + dy * t, pos[1] + dx * t, pos[2] + dz * t], order=1, mode='constant') * step * (1 + i * .1)
    out = .66 * np.exp(-depth * k * 1.7) + .34 * np.exp(-depth * k * .38)  # direct light, then light scattered inside
    return zoom(out, [a / b for a, b in zip(vol.shape, out.shape)], order=1)


def render(vol, k=.12):
    lit = light(vol)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    through, glow, sky = np.ones((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for z in range(D):
        a = 1 - np.exp(-vol[:, :, z] * k)
        powder = 1 - .45 * np.exp(-vol[:, :, z] * 3)
        glow += through * a * lit[:, :, z] * powder
        sky += through * a
        through *= 1 - a
    alpha = 1 - through
    lum = glow / np.maximum(sky, 1e-4)
    lum = lum * .8 + cv2.GaussianBlur(lum, (0, 0), 5) * .2
    rim = np.clip(1 - alpha, 0, 1) * .22  # thin edges let the light through
    return alpha, np.clip(lum * 1.18 + rim + (.35 - y) * .10, 0, 1)


def paint(alpha, lum, tones, top, size=(800, 336)):
    stops = np.linspace(0, 1, len(tones))
    rgb = np.stack([np.interp(lum, stops, [t[c] for t in tones]) for c in range(3)], -1)
    img = np.dstack([rgb, np.clip(alpha * 1.04, 0, 1) * 255 * top]).clip(0, 255).astype(np.float32)
    # enlarge with colour weighted by opacity, so edges do not get a dark fringe
    a = cv2.resize(img[..., 3], size, interpolation=cv2.INTER_CUBIC).clip(0, 255)
    c = cv2.resize(img[..., :3], size, interpolation=cv2.INTER_CUBIC).clip(0, 255)
    return Image.fromarray(np.dstack([c, a]).astype(np.uint8), 'RGBA')


SHAPES = {
    'a': (11, [(.18, .66, .22), (.31, .58, .32), (.45, .50, .41), (.59, .56, .36), (.73, .63, .27), (.85, .68, .15), (.50, .64, .32)]),
    'b': (29, [(.18, .64, .22), (.32, .58, .32), (.45, .48, .40), (.58, .56, .34), (.72, .62, .25), (.84, .66, .16)]),
    'c': (71, [(.24, .62, .24), (.38, .56, .32), (.52, .60, .28), (.66, .54, .34), (.80, .64, .20)]),
}
TONES = {
    'light': ([(152, 146, 164), (186, 173, 183), (222, 205, 202), (247, 230, 213), (255, 249, 238)], .95),
    'dark': ([(14, 22, 38), (26, 37, 58), (48, 63, 90), (88, 106, 138), (150, 168, 196)], .92),
}


def cloud(name):
    seed, puffs = SHAPES[name]
    alpha, lum = render(cumulus(seed, puffs))
    for tone, (tones, top) in TONES.items():
        paint(alpha, lum, tones, top).save(f'{OUT}/v-sky-{name}-{tone}.webp', quality=80, method=6)


def fog(tone, colour, seed=5, w=1400, h=260):
    """a strip of thin valley fog whose left and right ends meet, so it can drift for ever"""
    rng = np.random.default_rng(seed)
    n, amp = np.zeros((h, w), np.float32), 1.
    for o in range(6):
        cx, cy = 4 * 2 ** o, max(2, 2 ** o)
        g = rng.random((cy + 1, cx)).astype(np.float32)
        g = np.concatenate([g[:, -2:], g, g[:, :2]], 1)
        big = cv2.resize(g, (round(w * (cx + 4) / cx), h), interpolation=cv2.INTER_CUBIC)
        off = round(w * 2 / cx)
        n += amp * big[:, off:off + w]
        amp *= .52
    n = (n - n.min()) / (n.max() - n.min())
    y = np.linspace(0, 1, h)[:, None]
    a = np.clip((n - .34) * 2.0, 0, 1) ** 1.3 * np.sin(np.pi * y) ** 1.4
    img = np.dstack([np.full((h, w, 3), colour, np.float32), a * 235]).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(f'{OUT}/v-fog-{tone}.webp', quality=60, method=6)


def rain(w=720, h=900, count=190, seed=8):
    """one tile of falling drops: far ones thin and faint, near ones longer and out of focus; top and bottom meet"""
    rng = np.random.default_rng(seed)
    total = np.zeros((h, w), np.float32)
    for i in range(count):
        near = rng.random() ** 2.6
        length, slant = 16 + near * 95 + rng.random() * 14, .085
        x0, y0 = rng.random() * w, rng.random() * h
        layer = np.zeros((h, w), np.float32)
        ys = np.arange(int(length))
        t = ys / length
        shine = np.sin(np.pi * t ** .8) * (.16 + near * .34 + rng.random() * .10)
        width = .45 + near * 1.1
        for dx in range(-3, 4):
            px = x0 - slant * ys
            xi = np.floor(px).astype(int) + dx
            fall = np.exp(-((xi - px) / width) ** 2)
            np.maximum.at(layer, ((y0 + ys).astype(int) % h, xi % w), shine * fall)
        total = np.maximum(total, layer)
    img = np.dstack([np.full((h, w, 3), (226, 236, 246), np.float32), total.clip(0, 1) * 255]).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(f'{OUT}/v-rain.webp', quality=70, method=6)


def lamps(suffix):
    """only the lamplight of the night village, so it can flicker over the still picture"""
    im = np.asarray(Image.open(f'{OUT}/v-village-dark{suffix}.webp').convert('RGBA')).astype(np.float32)
    im = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    r, g, b, a = (im[..., i] for i in range(4))
    warm = np.clip((r - b - 45) / 70, 0, 1) * np.clip((r - 95) / 80, 0, 1) * np.clip((g - b) / 25, 0, 1) * a / 255
    glow = np.maximum(warm * .8, cv2.GaussianBlur(warm, (0, 0), 9) * 1.5).clip(0, 1)
    img = np.dstack([np.full(warm.shape + (3,), (255, 176, 78), np.float32), glow * 150]).astype(np.uint8)
    Image.fromarray(img, 'RGBA').save(f'{OUT}/v-lamps{suffix}.webp', quality=60, method=6)


if __name__ == '__main__':
    fog('light', (250, 240, 228))
    fog('dark', (92, 112, 142))
    rain()
    for suffix in ('', '-sm'):
        lamps(suffix)  # needs the pictures of make-scene.py in the same folder
    with Pool(3) as pool:
        pool.map(cloud, SHAPES)
