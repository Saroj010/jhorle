# Draws the drifting clouds (day and night versions) that float between the painted sky and the village.
#   python3 source/tools/make-clouds.py <media folder>
# Each cloud is a pile of round puffs roughened with noise, then lit from the upper left like the painted scene.
# Needs numpy, opencv-python-headless, pillow.
import sys
import cv2
import numpy as np
from PIL import Image

OUT = sys.argv[1]
W, H = 1000, 420


def noise(rng, first=5, octaves=6):
    total = np.zeros((H, W), np.float32)
    for o in range(octaves):
        n = first * 2 ** o
        grid = rng.random((max(2, n * H // W + 2), n + 2)).astype(np.float32)
        total += cv2.resize(grid, (W, H), interpolation=cv2.INTER_CUBIC) * 0.55 ** o
    return (total - total.min()) / (total.max() - total.min())


def cloud(seed, puffs):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    n, warp = noise(rng), noise(rng, 3, 4) - 0.5
    x2, y2 = x + warp * 90, y + (n - 0.5) * 70
    height = np.zeros((H, W), np.float32)
    for cx, cy, r in puffs:
        d = 1 - ((x2 - cx * W) ** 2 + ((y2 - cy * H) * 1.12) ** 2) / (r * H) ** 2
        height = np.maximum(height, np.sqrt(np.clip(d, 0, 1)) * r)
    height = cv2.GaussianBlur(height, (0, 0), 5) + (n - 0.5) * 0.16 * (height > 0.02)
    base = np.clip((0.80 * H - y + (n - 0.5) * 90) / 95, 0, 1)
    alpha = np.clip((height - 0.05) / 0.2, 0, 1) ** 1.25 * base
    edge = np.minimum(np.clip(np.minimum(x, W - x) / 60, 0, 1), np.clip(np.minimum(y, H - y) / 30, 0, 1))
    alpha = cv2.GaussianBlur(alpha * edge, (0, 0), 2.2)
    gy, gx = np.gradient(cv2.GaussianBlur(height, (0, 0), 7) * 260)
    light = np.clip(0.60 + (gx * 0.55 + gy * 0.85) * 0.42 + (0.52 - y / H) * 0.7, 0, 1)
    return alpha, cv2.GaussianBlur(light, (0, 0), 2)


SHAPES = {
    'a': (11, [(.20, .62, .24), (.34, .48, .34), (.50, .40, .40), (.66, .50, .33), (.80, .62, .22), (.45, .62, .30)]),
    'b': (23, [(.16, .64, .18), (.30, .58, .25), (.44, .46, .33), (.57, .56, .28), (.72, .60, .22), (.86, .66, .13)]),
    'c': (52, [(.18, .62, .20), (.32, .55, .27), (.45, .60, .27), (.58, .50, .33), (.72, .58, .26), (.84, .64, .16)]),
}
TONES = {  # shadow, middle, highlight, strongest opacity
    'light': ((186, 164, 176), (244, 222, 210), (255, 250, 240), .97),
    'dark': ((24, 37, 60), (62, 82, 112), (138, 160, 190), .9),
}
for name, (seed, puffs) in SHAPES.items():
    alpha, light = cloud(seed, puffs)
    for tone, (lo, mid, hi, top) in TONES.items():
        lo, mid, hi = (np.array(c, np.float32) for c in (lo, mid, hi))
        t = light[..., None]
        rgb = np.where(t < .5, lo + (mid - lo) * t * 2, mid + (hi - mid) * (t * 2 - 1))
        img = np.dstack([rgb, alpha * 255 * top]).clip(0, 255).astype(np.uint8)
        Image.fromarray(img, 'RGBA').resize((720, 302), Image.LANCZOS).save(f'{OUT}/v-cloud-{name}-{tone}.webp', quality=78, method=6)
