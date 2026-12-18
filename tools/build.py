"""
Builds every theme folder under ../themes from scratch.

    python tools/build.py --kenney path/to/kenney --owner your-github-name

--kenney is a folder with Kenney's audio packs unzipped in it (any layout, the
script finds the .ogg files by name). All the pictures are drawn here with
numpy, nothing is downloaded. Run it again after changing anything; it wipes
and rewrites themes/<slug>/.
"""
import argparse
import json
import math
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "themes"
SR = 44100
RNG = np.random.default_rng(2007)

# ----------------------------------------------------------------- helpers


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def save_png(arr, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    mode = "RGBA" if arr.shape[2] == 4 else "RGB"
    extra = {"quality": 88} if path.suffix == ".jpg" else {}
    Image.fromarray(arr, mode).save(path, optimize=True, **extra)


def lerp(a, b, t):
    return a + (b - a) * t


def vgrad(w, h, top, bottom):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(hexrgb(top), float)[None, None]
    b = np.array(hexrgb(bottom), float)[None, None]
    return np.repeat(lerp(a, b, t), w, axis=1)


def blob(w, h, cx, cy, r):
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return np.clip(1 - d, 0, 1) ** 2


# ------------------------------------------------------------------- art

def art_rain(path, frames=8, cols=4, fw=640, fh=400):
    """Thin slanted streaks falling, as a looping sprite sheet. Every streak
    moves a whole number of frame-heights per loop, so frame 8 meets frame 1."""
    rows = math.ceil(frames / cols)
    sheet = np.zeros((fh * rows, fw * cols, 4))
    drops = [(RNG.uniform(0, fw), RNG.uniform(0, fh), RNG.uniform(16, 52), RNG.uniform(70, 200),
              int(RNG.integers(1, 3)), RNG.random() < 0.35) for _ in range(90)]
    for f in range(frames):
        img = np.zeros((fh, fw, 4))
        for x0, y0, length, alpha, laps, pink in drops:
            col = (255, 120, 190) if pink else (235, 228, 240)
            shift = laps * fh * f / frames
            for i in range(int(length)):
                y = int(y0 + shift + i) % fh
                x = int(x0 - (y0 + shift + i) * 0.12) % fw
                a = alpha * (i / length)
                if a > img[y, x, 3]:
                    img[y, x, :3] = col
                    img[y, x, 3] = a
        r0, c0 = divmod(f, cols)
        sheet[r0 * fh:(r0 + 1) * fh, c0 * fw:(c0 + 1) * fw] = img
    save_png(sheet, path)


def art_smear(path, w=900, h=1400):
    """Dark ground with a soft hot-pink smudge at the foot, like eyeliner on a sleeve."""
    base = vgrad(w, h, "#0d0c10", "#141016")
    glow = np.zeros((h, w))
    for _ in range(9):
        glow += blob(w, h, RNG.uniform(0.1, 0.9) * w, RNG.uniform(0.72, 1.0) * h,
                     RNG.uniform(160, 380)) * RNG.uniform(0.25, 0.6)
    glow = np.clip(glow, 0, 1)[..., None]
    pink = np.array(hexrgb("#ff2e88"), float)
    img = base * (1 - glow * 0.55) + pink * glow * 0.55
    noise = RNG.normal(0, 5, (h, w, 1))
    save_png(img + noise, path)


def art_caustics_sheet(path, frames=12, cols=4, fw=480, fh=270):
    """Light caught in water: interfering sine ripples, looped over `frames`."""
    rows = math.ceil(frames / cols)
    sheet = np.zeros((fh * rows, fw * cols, 3))
    y, x = np.mgrid[0:fh, 0:fw] / 60.0
    waves = [(RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(0.7, 1.6)) for _ in range(6)]
    top, bottom = np.array(hexrgb("#eafaff"), float), np.array(hexrgb("#c6eefa"), float)
    shade = lerp(top, bottom, np.linspace(0, 1, fh)[:, None, None])
    for f in range(frames):
        ph = 2 * math.pi * f / frames
        v = np.zeros((fh, fw))
        for kx, ky, k in waves:
            v += np.sin((x * kx + y * ky) * k * 2.2 + ph * round(k * 2))
        v = np.abs(v) / len(waves)
        lit = np.clip(1 - v * 3.2, 0, 1) ** 3
        frame = shade + lit[..., None] * np.array([255 - 200, 255 - 235, 255 - 245]) * 0.9
        r0, c0 = divmod(f, cols)
        sheet[r0 * fh:(r0 + 1) * fh, c0 * fw:(c0 + 1) * fw] = frame
    save_png(sheet, path)


def art_checker(path, a="#111111", b="#1d1d1d", cell=24):
    w = cell * 2
    img = np.zeros((w, w, 3))
    img[:] = hexrgb(a)
    img[:cell, :cell] = hexrgb(b)
    img[cell:, cell:] = hexrgb(b)
    save_png(img, path)


def art_aero(path, w=1400, h=900, top="#d8ecff", bottom="#ffffff", swirl="#7fb8f2"):
    """A glossy light gradient with a couple of soft ribbon swirls."""
    base = vgrad(w, h, top, bottom)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    col = np.array(hexrgb(swirl), float)
    for k, (amp, off, th) in enumerate([(120, 0.62, 70), (90, 0.70, 40), (60, 0.78, 26)]):
        curve = h * off + amp * np.sin(x / w * 2.4 * math.pi + k)
        d = np.abs(y - curve)
        a = np.clip(1 - d / th, 0, 1) ** 1.6 * (0.28 - k * 0.06)
        base = base * (1 - a[..., None]) + col * a[..., None]
    gloss = np.clip(1 - y / (h * 0.45), 0, 1) ** 3 * 0.35
    base = base * (1 - gloss[..., None]) + 255 * gloss[..., None]
    save_png(base, path)


def art_titlebar(path, w=1200, h=48, a="#000080", b="#1084d0"):
    t = np.linspace(0, 1, w)[None, :, None]
    img = lerp(np.array(hexrgb(a), float), np.array(hexrgb(b), float), t)
    save_png(np.repeat(img, h, axis=0), path)


def art_facets(path, w=800, h=500, colours=("#06122e", "#0d3a8a", "#2780e6", "#7cc4ff"), cells=60, seed=11):
    """Low-poly crystal facets in blues, drawn at half size and scaled up."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, 1, (cells, 2)) * [w, h]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    best = np.full((h, w), np.inf, np.float32)
    idx = np.zeros((h, w), np.int32)
    for i, (px, py) in enumerate(pts):
        dd = (x - px) ** 2 + (y - py) ** 2
        m = dd < best
        best[m] = dd[m]
        idx[m] = i
    stops = np.array([hexrgb(c) for c in colours], float)
    t = np.clip(pts[:, 0] / w * 0.6 + (1 - pts[:, 1] / h) * 0.4 + rng.normal(0, 0.08, cells), 0, 0.999)
    seg = t * (len(stops) - 1)
    k = seg.astype(int)
    f = (seg - k)[:, None]
    cell = (stops[k] * (1 - f) + stops[k + 1] * f) * rng.uniform(0.82, 1.12, (cells, 1))
    img = cell[idx]
    edge = (np.diff(idx, axis=1, prepend=idx[:, :1]) != 0) | (np.diff(idx, axis=0, prepend=idx[:1]) != 0)
    img[edge] = img[edge] * 0.65 + 255 * 0.12
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w * 2, h * 2), Image.BICUBIC)
    save_png(np.asarray(out.filter(ImageFilter.GaussianBlur(1.2))).astype(float), path)


def art_glow(path, w=1600, h=1000, base="#0d1014", glows=(), blur=60, grain=5, seed=3):
    """Big blurred colour glows on a dark ground, with a little film grain."""
    hw, hh = w // 2, h // 2
    img = np.zeros((hh, hw, 3)) + np.array(hexrgb(base), float)
    for cx, cy, r, colour, a in glows:
        b = blob(hw, hh, cx * hw, cy * hh, r * hw)[..., None] * a
        img = img * (1 - b) + np.array(hexrgb(colour), float) * b
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur // 2))
    arr = np.asarray(im.resize((w, h), Image.BICUBIC)).astype(float)
    arr += np.random.default_rng(seed).normal(0, grain, (h, w, 1))
    save_png(arr, path)


def art_dunes(path, w=1600, h=1000, sky=("#f7c9a9", "#c7b8f0"),
              layers=("#f39a8c", "#d9799e", "#9a6fc4", "#5a5bb5", "#2f3f8f")):
    """Sunset sand dunes in soft layered curves."""
    img = vgrad(w, h, *sky)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    for i, colour in enumerate(layers):
        amp = 70 - 8 * i
        curve = (h * (0.38 + 0.13 * i) + amp * np.sin(x / w * math.pi * (1.3 + 0.35 * i) + i * 1.7)
                 + 0.4 * amp * np.sin(x / w * math.pi * 4.1 + i))
        m = np.clip((y - curve) / 3.0, 0, 1)[..., None]
        shade = np.clip((y - curve) / (h * 0.35), 0, 1)[..., None]
        img = img * (1 - m) + np.array(hexrgb(colour), float) * (1 - 0.25 * shade) * m
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    save_png(np.asarray(im).astype(float), path)


def art_bokeh_sheet(path, frames=16, cols=4, fw=480, fh=270, a="#673ab7", b="#3f51b5", n=18, seed=5):
    """Purple-to-blue blur with out-of-focus lights circling slowly; loops."""
    rng = np.random.default_rng(seed)
    rows = math.ceil(frames / cols)
    sheet = np.zeros((fh * rows, fw * cols, 3))
    y, x = np.mgrid[0:fh, 0:fw].astype(float)
    t = np.clip(x / fw * 0.7 + (1 - y / fh) * 0.3, 0, 1)[..., None]
    base = lerp(np.array(hexrgb(a), float), np.array(hexrgb(b), float), t)
    lights = [(rng.uniform(0, fw), rng.uniform(0, fh), rng.uniform(14, 46), rng.uniform(6, 14),
               rng.uniform(0, 2 * math.pi), rng.uniform(0.08, 0.22),
               ["#ff339f", "#8ec5ff", "#ffffff", "#b388ff"][rng.integers(4)]) for _ in range(n)]
    for f in range(frames):
        ph = 2 * math.pi * f / frames
        img = base.copy()
        for cx, cy, r, orb, p0, al, colour in lights:
            px, py = cx + orb * math.cos(ph + p0), cy + orb * math.sin(ph + p0)
            dist = np.sqrt((x - px) ** 2 + (y - py) ** 2)
            disk = (np.clip((r - dist) / 2.5, 0, 1) * (0.7 + 0.3 * np.clip(dist / r, 0, 1)))[..., None] * al
            img = img * (1 - disk) + np.array(hexrgb(colour), float) * disk
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
        r_, c_ = divmod(f, cols)
        sheet[r_ * fh:(r_ + 1) * fh, c_ * fw:(c_ + 1) * fw] = np.asarray(im)
    save_png(sheet, path)


def art_mesh_sheet(path, frames=16, cols=4, fw=480, fh=270, base="#0e0b1f",
                   blobs=(("#7c5cff", .25, .3, .55), ("#ff4fd8", .75, .35, .5),
                          ("#21d4fd", .5, .85, .5), ("#3a1c71", .15, .85, .45))):
    """A gradient mesh whose colour spots wander in small loops."""
    rows = math.ceil(frames / cols)
    sheet = np.zeros((fh * rows, fw * cols, 3))
    for f in range(frames):
        ph = 2 * math.pi * f / frames
        img = np.zeros((fh, fw, 3)) + np.array(hexrgb(base), float)
        for i, (colour, cx, cy, r) in enumerate(blobs):
            px = (cx + 0.12 * math.cos(ph + i * 1.6)) * fw
            py = (cy + 0.10 * math.sin(ph + i * 2.1)) * fh
            bl = (blob(fw, fh, px, py, r * fw) ** 0.7)[..., None] * 0.8
            img = img + (np.array(hexrgb(colour), float) - img) * bl
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))
        r_, c_ = divmod(f, cols)
        sheet[r_ * fh:(r_ + 1) * fh, c_ * fw:(c_ + 1) * fw] = np.asarray(im)
    save_png(sheet, path)


def art_spectrum_sheet(path, frames=8, cols=4, fw=640, fh=140, bars=32):
    """LED spectrum-analyser bars, green to yellow to red, on transparency."""
    rows = math.ceil(frames / cols)
    sheet = np.zeros((fh * rows, fw * cols, 4))
    yy = np.arange(fh)
    lo, mid, hi = (np.array(hexrgb(c), float) for c in ("#3fdc2b", "#e8e83a", "#ff4b2b"))
    up = 1 - yy / fh
    grad = np.where(up[:, None] < 0.55, lerp(lo, mid, (up / 0.55)[:, None]),
                    lerp(mid, hi, np.clip((up - 0.55) / 0.45, 0, 1)[:, None]))
    bw = fw / bars
    for f in range(frames):
        ph = 2 * math.pi * f / frames
        r_, c_ = divmod(f, cols)
        oy, ox = r_ * fh, c_ * fw
        for b in range(bars):
            level = (0.18 + 0.5 * abs(math.sin(b * 0.37 + ph)) * (1 - b / bars * 0.5)
                     + 0.2 * abs(math.sin(b * 1.3 - 2 * ph)))
            top = fh - int(min(level, 0.95) * fh)
            lit = (yy >= top) & ((fh - yy) % 6 < 4)
            x0, x1 = int(b * bw) + 2, int((b + 1) * bw) - 2
            sheet[oy + yy[lit], ox + x0:ox + x1, :3] = grad[lit][:, None]
            sheet[oy + yy[lit], ox + x0:ox + x1, 3] = 230
    save_png(sheet, path)


def art_skyline(path, w=1600, h=1000, seed=21):
    """A city at dusk: purple sky, a few stars, layered blocks with lit windows."""
    rng = np.random.default_rng(seed)
    img = vgrad(w, h, "#140b2e", "#e0567a")
    sky = np.clip(np.linspace(0, 1, h) ** 2.2, 0, 1)[:, None, None]
    img = img * (1 - sky * 0.35) + np.array(hexrgb("#ffb36b"), float) * sky * 0.35
    for _ in range(140):
        x, y = rng.integers(0, w), rng.integers(0, int(h * 0.45))
        img[y:y + 2, x:x + 2] = 255 * rng.uniform(0.5, 1)
    for layer, (col, lo, hi, lit) in enumerate([("#2a1846", 0.45, 0.7, 0.05), ("#1b1030", 0.55, 0.8, 0.12),
                                                 ("#0d0818", 0.68, 0.92, 0.2)]):
        x = 0
        while x < w:
            bw = int(rng.uniform(40, 130))
            top = int(h * rng.uniform(lo, hi))
            img[top:, x:x + bw] = hexrgb(col)
            for wy in range(top + 10, h - 6, 14):
                for wx in range(x + 6, x + bw - 6, 11):
                    if rng.random() < lit:
                        img[wy:wy + 5, wx:wx + 4] = hexrgb(["#ffd27a", "#ff8fb8", "#8fe3ff"][rng.integers(3)])
            x += bw + int(rng.uniform(0, 8))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    save_png(np.asarray(im).astype(float), path)


def art_grid_sheet(path, frames=12, cols=4, fw=480, fh=270):
    """Synthwave sunset: striped sun, magenta grid rolling towards you; loops."""
    rows = math.ceil(frames / cols)
    sheet = np.zeros((fh * rows, fw * cols, 3))
    horizon = int(fh * 0.55)
    y, x = np.mgrid[0:fh, 0:fw].astype(float)
    sky = vgrad(fw, fh, "#120428", "#ff3d8b")
    sun = blob(fw, fh, fw / 2, horizon - 10, 70) > 0
    stripes = ((horizon - y) % 12 < 4) & (y > horizon - 50)
    sun_col = lerp(np.array(hexrgb("#ffe066"), float), np.array(hexrgb("#ff3d8b"), float),
                   np.clip((y - (horizon - 80)) / 80, 0, 1)[..., None])
    base = np.where((sun & ~stripes)[..., None], sun_col, sky)
    ground = y >= horizon
    base[ground] = hexrgb("#0b0218")
    depth = np.maximum(y - horizon, 1)
    for f in range(frames):
        img = base.copy()
        z = 400 / depth + f / frames * 1.0
        hline = (np.abs(z - np.round(z)) < 0.04 * (depth / 30 + 0.4)) & ground
        vx = (x - fw / 2) / depth * 18
        vline = (np.abs(vx - np.round(vx)) < 0.05 + 0.25 / depth) & ground
        glow = (hline | vline)[..., None]
        img = np.where(glow, np.array(hexrgb("#ff4fd8"), float), img)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
        r_, c_ = divmod(f, cols)
        sheet[r_ * fh:(r_ + 1) * fh, c_ * fw:(c_ + 1) * fw] = np.asarray(im)
    save_png(sheet, path)


# Icons are drawn here as plain strokes on a 24 grid; YapFast tints them.
ICON_PATHS = {
    "hash": "M5 9h14M4.5 15H19M10 4l-1.6 16M15.6 4 14 20",
    "send-horizontal": "M3.5 4.5 20.5 12 3.5 19.5 6.5 12z M6.5 12H13",
    "settings": "M12 8.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7z M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3"
                "M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1",
    "mic": "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0z M5.5 11a6.5 6.5 0 0 0 13 0 M12 17.5V21 M8.5 21h7",
    "mic-off": "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0z M5.5 11a6.5 6.5 0 0 0 13 0 M12 17.5V21 M8.5 21h7 M4 4l16 16",
    "headphones": "M4 15v-3a8 8 0 0 1 16 0v3 M4 15h3v5H5a1 1 0 0 1-1-1z M20 15h-3v5h2a1 1 0 0 0 1-1z",
    "plus": "M12 5v14M5 12h14",
    "search": "M10.5 4a6.5 6.5 0 1 0 0 13a6.5 6.5 0 1 0 0-13z M15.5 15.5 20 20",
    "bell": "M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z M10 20.5a2 2 0 0 0 4 0",
    "pin": "M9 4h6l-1 6 3 3H7l3-3z M12 13v7",
    "play": "M7 4.5v15l12-7.5z",
    "pause": "M8 5v14M16 5v14",
    "music": "M9 18V6l11-2v12 M9 18a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0z M20 16a2.5 2.5 0 1 1-5 0a2.5 2.5 0 1 1 5 0z",
    "inbox": "M3.5 13.5 6 5h12l2.5 8.5v5h-17z M3.5 13.5H9l1 2h4l1-2h5.5",
    "video": "M3.5 7h11v10h-11z M14.5 10.5 20.5 7v10l-6-3.5",
    "reply": "M10 6 4 12l6 6 M4 12h10a6 6 0 0 1 6 6",
    "x": "M6 6l12 12M18 6 6 18",
    "check": "M5 12.5l4.5 4.5L19 7",
    "lock": "M6 11h12v9H6z M8.5 11V8a3.5 3.5 0 0 1 7 0v3",
    "link": "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1 M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
    "image": "M4 5h16v14H4z M4 16l5-5 4 4 2-2 5 5",
    "folder": "M3.5 6.5h6l2 2h9v10.5h-17z",
    "download": "M12 4v11 M7 10.5l5 5 5-5 M5 20h14",
    "rules": "M6 4h12v16H6z M9 8h6M9 12h6M9 16h4",
}
ICON_FILLED = {"play"}
ICON_STYLES = {"round": (2.2, "round", "round"), "bold": (2.8, "round", "round"),
               "thin": (1.6, "round", "round"), "square": (2.4, "square", "miter")}


def write_icons(folder, style):
    width, cap, join = ICON_STYLES[style]
    (folder / "icons").mkdir()
    out = {}
    for name, d in ICON_PATHS.items():
        fill = "#000" if name in ICON_FILLED else "none"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
               f'<path fill="{fill}" stroke="#000" stroke-width="{width}" stroke-linecap="{cap}" '
               f'stroke-linejoin="{join}" d="{d}"/></svg>\n')
        (folder / "icons" / f"{name}.svg").write_text(svg, encoding="utf-8")
        out[name] = f"icons/{name}.svg"
    return out


def art_brushed(path, w=256, h=256, base="#2c2f33", seed=9):
    """Brushed metal that tiles both ways."""
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h, w))
    k = np.zeros(w)
    k[:31] = 1 / 31
    smooth = np.real(np.fft.ifft(np.fft.fft(n, axis=1) * np.fft.fft(k)[None, :], axis=1))
    v = (smooth * 3 + rng.normal(0, 0.6, (h, 1))) * 7
    save_png(np.zeros((h, w, 3)) + np.array(hexrgb(base), float) + v[..., None], path)


# ----------------------------------------------------------------- sound

class Sounds:
    def __init__(self, kenney: Path):
        self.files = {p.stem: p for p in kenney.rglob("*.ogg") if p.stem != "Preview"}

    def load(self, name):
        data, sr = sf.read(self.files[name], always_2d=True)
        mono = data.mean(axis=1)
        if sr != SR:
            mono = np.interp(np.linspace(0, len(mono), int(len(mono) * SR / sr), endpoint=False),
                             np.arange(len(mono)), mono)
        return mono


def resample(x, factor):
    """Pitch by `factor` (2 is an octave up, shorter)."""
    n = int(len(x) / factor)
    return np.interp(np.arange(n) * factor, np.arange(len(x)), x)


def env(n, attack=0.004, release=0.08):
    e = np.ones(n)
    a, r = int(attack * SR), int(release * SR)
    if a:
        e[:a] = np.linspace(0, 1, a)
    if r and r < n:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def note(freq, dur, wave="sine", decay=6.0, harm=(1.0,), vol=0.5):
    t = np.arange(int(dur * SR)) / SR
    if callable(freq):
        phase = 2 * math.pi * np.cumsum(freq(t)) / SR
    else:
        phase = 2 * math.pi * freq * t
    out = np.zeros_like(t)
    for i, h in enumerate(harm):
        p = phase * (i + 1)
        if wave == "sine":
            out += h * np.sin(p)
        elif wave == "square":
            out += h * np.sign(np.sin(p)) * 0.5
        elif wave == "tri":
            out += h * (2 / math.pi) * np.arcsin(np.sin(p))
        elif wave == "saw":
            out += h * (2 * ((p / (2 * math.pi)) % 1) - 1) * 0.5
    return out * np.exp(-decay * t) * env(len(t)) * vol


def seq(parts, gap=0.0):
    """parts: list of (array, start_seconds)."""
    end = max(int(s * SR) + len(a) for a, s in parts)
    out = np.zeros(end + int(gap * SR))
    for a, s in parts:
        i = int(s * SR)
        out[i:i + len(a)] += a
    return out


def lowpass(x, cutoff):
    rc = 1 / (2 * math.pi * cutoff)
    alpha = (1 / SR) / (rc + 1 / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        y[i] = acc
    return y


def mtof(m):
    return 440 * 2 ** ((m - 69) / 12)


SYNTH = {}


def synth(fn):
    SYNTH[fn.__name__] = fn
    return fn


@synth
def ring_minor():
    # A minor arpeggio on a detuned saw, darkened, played twice.
    parts = []
    for rep in range(2):
        for i, m in enumerate([57, 60, 64, 69, 64, 60]):
            a = note(mtof(m), 0.32, "saw", 5, (1, 0.3)) + note(mtof(m) * 1.006, 0.32, "saw", 5, (1,))
            parts.append((a * 0.5, rep * 2.4 + i * 0.17))
    return lowpass(seq(parts, 0.3), 2600)


@synth
def ring_poly():
    # A cheap polyphonic-phone ringtone, square lead plus a bass blip.
    mel = [76, 79, 83, 81, 79, 76, 74, 76, None, 76, 79, 83, 86, 84, 83]
    parts = []
    for i, m in enumerate(mel):
        if m is None:
            continue
        parts.append((note(mtof(m), 0.14, "square", 9, (1,), 0.28), i * 0.16))
        if i % 4 == 0:
            parts.append((note(mtof(m - 24), 0.12, "tri", 12, (1,), 0.35), i * 0.16))
    return seq(parts, 0.5)


@synth
def ring_aqua():
    # Glassy major-seventh bells.
    parts = []
    for rep in range(2):
        for i, m in enumerate([72, 76, 79, 83, 84]):
            parts.append((note(mtof(m), 0.9, "sine", 4, (1, 0.25, 0.1), 0.35), rep * 2.2 + i * 0.12))
    return seq(parts, 0.2)


@synth
def ring_scene():
    # Palm-muted power-chord stabs.
    parts = []
    for i, root in enumerate([40, 40, 43, 45, 40, 40, 47, 45]):
        for m in (root, root + 7, root + 12):
            parts.append((note(mtof(m), 0.2, "saw", 16, (1, 0.5), 0.22), i * 0.27))
    return lowpass(seq(parts, 0.6), 1800) * 2.0


@synth
def ring_blurple():
    parts = []
    for rep in range(2):
        for i, m in enumerate([67, 71, 74, 79]):
            parts.append((note(mtof(m), 0.5, "tri", 5, (1, 0.2), 0.35), rep * 1.6 + i * 0.11))
    return seq(parts, 0.4)


@synth
def msg_nudge():
    return seq([(note(mtof(79), 0.6, "sine", 7, (1, 0.3, 0.08), 0.5), 0),
                (note(mtof(86), 0.8, "sine", 6, (1, 0.3, 0.08), 0.5), 0.11)])


@synth
def pop_drop():
    return note(lambda t: 300 + 1300 * np.exp(-t * 40), 0.18, "sine", 18, (1,), 0.7)


@synth
def applied_sparkle():
    parts = [(note(mtof(m), 0.6, "sine", 6, (1, 0.2), 0.3), i * 0.06) for i, m in enumerate([84, 88, 91, 96])]
    return seq(parts)


@synth
def ring_glass():
    # Slow glass bells, a wide interval each time.
    parts = []
    for rep in range(2):
        for i, m in enumerate([76, 83, 88, 83, 79, 86]):
            parts.append((note(mtof(m), 0.8, "sine", 5, (1, 0.35, 0.12), 0.3), rep * 2.3 + i * 0.15))
    return seq(parts, 0.3)


@synth
def beep_tui():
    return note(1568, 0.05, "square", 4, (1,), 0.25)


@synth
def ring_tui():
    # PC-speaker double beeps.
    parts = []
    for g in range(4):
        for i, f in enumerate((1046.5, 1318.5)):
            parts.append((note(f, 0.08, "square", 2, (1,), 0.18), g * 1.0 + i * 0.12))
    return seq(parts, 0.3)


@synth
def ring_mono():
    # A plain two-tone desk bell.
    parts = []
    for rep in range(3):
        parts.append((note(mtof(69), 0.6, "sine", 5, (1, 0.5, 0.25, 0.12), 0.4), rep * 1.6))
        parts.append((note(mtof(64), 0.8, "sine", 4, (1, 0.5, 0.25, 0.12), 0.4), rep * 1.6 + 0.3))
    return seq(parts, 0.3)


@synth
def ring_mac():
    # Soft marimba chords stepping up.
    parts = []
    for rep in range(2):
        for i, chord in enumerate([(60, 64, 67, 71), (62, 65, 69, 72), (60, 64, 67, 74)]):
            for m in chord:
                parts.append((note(mtof(m + 12), 0.7, "sine", 7, (1, 0, 0.3, 0, 0.1), 0.18), rep * 2.2 + i * 0.42))
    return seq(parts, 0.3)


@synth
def pop_soft():
    return note(lambda t: 520 + 500 * np.exp(-t * 55), 0.14, "sine", 22, (1, 0.15), 0.6)


@synth
def fresh_msg():
    return seq([(note(lambda t: mtof(81) * (1 + 0.03 * np.exp(-t * 30)), 0.28, "sine", 10, (1, 0.2), 0.5), 0),
                (note(mtof(88), 0.36, "sine", 9, (1, 0.2), 0.45), 0.08)])


@synth
def ring_fresh():
    parts = []
    for rep in range(2):
        for i, m in enumerate([69, 76, 81, 85, 88, 85]):
            parts.append((note(mtof(m), 0.4, "tri", 8, (1, 0.3), 0.3), rep * 2.0 + i * 0.11))
        parts.append((note(mtof(45), 0.6, "sine", 5, (1,), 0.5), rep * 2.0))
    return lowpass(seq(parts, 0.3), 5000)


@synth
def ring_amp():
    # Square-wave arpeggio over a little kick drum.
    parts = []
    for rep in range(2):
        for i, m in enumerate([64, 67, 71, 76, 74, 71, 67, 71]):
            parts.append((note(mtof(m), 0.12, "square", 10, (1,), 0.2), rep * 1.6 + i * 0.18))
            if i % 2 == 0:
                parts.append((note(lambda t: 120 * np.exp(-t * 25) + 45, 0.16, "sine", 14, (1,), 0.8), rep * 1.6 + i * 0.18))
    return seq(parts, 0.4)


def finish(x, longest, gain=1.0):
    x = np.asarray(x, float)
    # trim silence
    thr = 0.002 * max(1e-9, np.abs(x).max())
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx):
        x = x[max(0, idx[0] - 50): idx[-1] + 200]
    cap = int(longest * SR) - 64
    if len(x) > cap:
        x = x[:cap]
        f = min(len(x), int(0.12 * SR))
        x[-f:] *= np.linspace(1, 0, f)
    peak = np.abs(x).max() or 1
    return x / peak * 0.89 * gain


LONGEST = {"ring": 6.0, "ringback": 6.0}
APP = {"join", "leave", "mute", "unmute", "deafen", "undeafen", "message", "mention", "viewer-join",
       "viewer-leave", "stream-start", "stream-stop", "ptt-activate", "ptt-deactivate"}


def render_sound(lib, spec, slot):
    """spec: "kenney_name", or dict(src=..., pitch=, gain=, reverse=, trim=, mix=[...]) or "synth:name"."""
    if isinstance(spec, str):
        spec = {"src": spec}
    src = spec["src"]
    if src.startswith("synth:"):
        x = SYNTH[src[6:]]()
    else:
        x = lib.load(src)
    if spec.get("reverse"):
        x = x[::-1].copy()
    if spec.get("pitch", 1.0) != 1.0:
        x = resample(x, spec["pitch"])
    if spec.get("trim"):
        x = x[: int(spec["trim"] * SR)]
    for extra in spec.get("mix", []):
        y = render_sound(lib, extra, slot)
        start = int(extra.get("at", 0) * SR) if isinstance(extra, dict) else 0
        out = np.zeros(max(len(x), start + len(y)))
        out[: len(x)] += x
        out[start:start + len(y)] += y * (extra.get("level", 1.0) if isinstance(extra, dict) else 1.0)
        x = out
    longest = LONGEST.get(slot, 4.0 if slot in APP else 1.5)
    return finish(x, longest, spec.get("gain", 1.0))


# ----------------------------------------------------------------- palettes

def palette(dark, **c):
    """Fills in every colour a theme can set from a handful of anchors, so no
    base colour leaks through from the stock theme underneath."""
    ov = "#ffffff" if dark else "#000000"
    p = dict(
        hover=ov + ("14" if dark else "0f"),
        **{"row-hover": ov + ("0d" if dark else "0a")},
        active=ov + ("1f" if dark else "17"),
        shimmer=ov + ("10" if dark else "0c"),
        overlay=ov,
    )
    p.update(c)
    p.setdefault("outline", p["line"])
    p.setdefault("outline-chat", p["line"])
    p.setdefault("outline-field", p["line"])
    p.setdefault("sunken", p["rail"] if not p["rail"].startswith("linear") else p["panel"])
    p.setdefault("edge", p["sunken"])
    p.setdefault("stage", p["chat"] if not p["chat"].startswith("linear") else p["panel"])
    p.setdefault("composer", p["field"])
    p.setdefault("menu", p["raised"])
    p.setdefault("actions", p["raised"])
    p.setdefault("account", p["panel"])
    p.setdefault("code", p["sunken"])
    p.setdefault("embed", p["panel"])
    p.setdefault("tooltip", p["sunken"])
    p.setdefault("button-default", p["field"])
    p.setdefault("button-default-hover", p["raised"])
    p.setdefault("reply-spine", p["faint"])
    p.setdefault("avatar", p["faint"])
    p.setdefault("accent-text", p["link"])
    p.setdefault("selection", p["accent-solid"] + "55")
    p.setdefault("accent-soft", p["accent-solid"] + "26")
    p.setdefault("mentioned", p["loud"] + "14")
    p.setdefault("mentioned-hover", p["loud"] + "1f")
    p.setdefault("mention-chip", p["accent-text"])
    p.setdefault("focus-ring", p["accent-solid"])
    solid = lambda k: p[k] if not p[k].startswith("linear") else p["panel"]
    p.setdefault("row-selected", solid("raised") if dark else p["sunken"])
    p.setdefault("row-selected-text", p["text"])
    p.pop("accent-solid")
    return p


# ----------------------------------------------------------------- themes

def base_manifest(t, owner):
    return {
        "theme_api": 1,
        "id": f"io.github.{owner.lower()}.{t['slug']}",
        "name": t["name"],
        "version": "1.0.0",
        "description": t["description"],
        "authors": [owner],
        "license": "MIT AND CC0-1.0",
        "source": f"https://github.com/{owner}/dialup-hearts/tree/main/themes/{t['slug']}",
        "preview": ["preview.png"],
    }


def themes():
    T = []

    # 1 ── Mascara Rain ───────────────────────────────────────────────────
    T.append(dict(
        slug="mascara-rain", name="Mascara Rain",
        description="Black eyeliner, pink rain sliding down the chat, scanlines and broken-glass notification sounds. For 3am playlists.",
        art=[("art/rain.png", art_rain), ("art/smear.png", art_smear)],
        json={
            "shape": {
                "button": {"radius": 2}, "field": {"radius": 2}, "composer": {"radius": 2},
                "card": {"radius": 4, "shadow": {"blur": 30, "y": 10, "colour": "#ff2e8822"}},
                "menu": {"radius": 3}, "dialog": {"radius": 4}, "chip": {"radius": 2},
                "avatar": {"radius": 50}, "row": {"radius": 2, "inset": [6, 1]},
                "toast": {"radius": 3}, "popout": {"radius": 3}, "picker": {"radius": 4},
                "scrollbar": {"radius": 0, "width": 2, "hover_width": 6},
                "outline_width": 1,
                "borders": {"divider": {"style": "dashed", "gap": 5}},
            },
            "type": {"headings": {"weight": 800, "letter_spacing": 0.6},
                     "labels": {"letter_spacing": 1.4}},
            "motion": {"quick": 120, "popup": 170, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "effects": {"channel.name": {"effect": "decrypt", "duration": 420}},
            "art": {
                "surfaces": {
                    "chat": [{"image": "art/rain.png", "fit": "cover", "opacity": 0.5, "frames": {"count": 8, "columns": 4, "period": 720}}],
                    "sidebar": [{"image": "art/smear.png", "fit": "cover", "position": "bottom", "opacity": 0.9}],
                    "rail": {"texture": "grain", "colour": "#ff2e88", "opacity": 0.05},
                    "account": {"texture": "noise", "colour": "#000000", "opacity": 0.3},
                },
                "overlays": [
                    {"kind": "vignette", "opacity": 0.45},
                    {"kind": "scanlines", "size": 3, "opacity": 0.05, "on": "chat"},
                ],
                "text": {
                    "names": {"glow": {"colour": "#ff2e8866", "size": 2}},
                    "headings": {"shadow": {"blur": 0, "x": 1, "y": 1, "colour": "#ff2e8899"}},
                },
                "particles": [
                    {"preset": "scraps", "on": "message.sent", "colours": ["#ff2e88", "#111111", "#f2eef0"],
                     "count": 12, "from": "send-button", "z": "over"},
                    {"preset": "dust", "on": "ambient", "colours": ["#ff2e8855", "#ffffff33"],
                     "count": 6, "from": "window", "z": "under"},
                ],
                "events": {"click": "ripple", "hover": "none",
                           "select": {"effect": "highlighter", "colour": "#ff2e88"}, "reaction": "stamp"},
                "transition": {"kind": "dissolve", "duration": 240},
            },
            "layout": {"messages": "flat", "members": "right",
                       "channel_rows": {"selected": {"underline": {"colour": "#ff2e88", "width": 2, "offset": 2}},
                                        "headers": {"case": "upper"}}},
            "chrome": {"labels": {"composer": "Message #{channel}", "typing": "{name} is typing… brace yourself"},
                       "prefix": {"channel": ""}, "time": "HH:MM"},
            "content": {"names": {"colours": "clamp"}, "avatars": {"ring": {"colour": "#ff2e88", "width": 2}}},
            "variants": {"dark": {"base": "yap", "content": {"names": {"palette": ["#ff2e88", "#ff7ab6", "#c9c0c6", "#b18cff"]}},
                                  "colours": palette(True,
                rail="#09080b", sidebar="#111014", chat="#16151a", panel="#0e0d11", raised="#1e1c23",
                field="#211f27", line="#2a2730", text="#f4eef2", secondary="#cfc4cc", muted="#a69aa4",
                faint="#73697a", link="#ff8cc0", accent="#ff2e88", **{"accent-solid": "#ff2e88",
                "accent-hover": "#ff5aa2", "on-accent": "#16040d"}, live="#5ef0b0", loud="#ff2e88")}},
        },
        sounds={
            "message": {"src": "impactGlass_light_002", "pitch": 0.85, "gain": 0.8},
            "mention": {"src": "glitch_002", "mix": [{"src": "impactGlass_medium_001", "at": 0.05, "level": 0.6}]},
            "join": {"src": "phaserUp3", "pitch": 0.8},
            "leave": {"src": "phaserDown2", "pitch": 0.8},
            "mute": {"src": "switch_004", "pitch": 0.8}, "unmute": {"src": "switch_005", "pitch": 0.9},
            "deafen": {"src": "lowDown", "pitch": 0.9}, "undeafen": {"src": "highUp", "pitch": 0.9},
            "ring": "synth:ring_minor", "ringback": {"src": "synth:ring_minor", "gain": 0.6},
            "hover": {"src": "tick_002", "gain": 0.35}, "press": {"src": "click_003", "pitch": 0.9},
            "menu-open": "open_002", "menu-close": "close_002",
            "popup-open": {"src": "glass_002", "pitch": 0.9}, "popup-close": {"src": "glass_002", "reverse": True},
            "toggle-on": "toggle_001", "toggle-off": "toggle_002",
            "send": {"src": "scratch_002", "gain": 0.7}, "reaction-add": {"src": "drop_002"},
            "theme-applied": {"src": "impactGlass_heavy_000", "pitch": 0.8, "trim": 1.4},
        },
    ))

    # 2 ── Glitter Pager ──────────────────────────────────────────────────
    T.append(dict(
        slug="glitter-pager", version="1.1.0", name="Glitter Pager",
        description="Bubblegum chrome from a 2003 sticker book. Foil cards, gradient bubbles, sparkles when you send and a polyphonic ringtone.",
        art=[],
        json={
            "shape": {
                "button": {"radius": 999}, "field": {"radius": 14}, "composer": {"radius": 22},
                "card": {"radius": 20, "shadow": {"blur": 28, "y": 8, "colour": "#ff6ad544"}},
                "menu": {"radius": 16}, "dialog": {"radius": 22}, "chip": {"radius": 999},
                "toggle": {"radius": 999}, "avatar": {"radius": 50}, "row": {"radius": 12, "inset": [8, 1]},
                "toast": {"radius": 18}, "popout": {"radius": 18}, "picker": {"radius": 18},
                "actions": {"radius": 14}, "scrollbar": {"radius": 999, "width": 4, "hover_width": 8},
                "outline_width": 1,
            },
            "type": {"headings": {"weight": 800}, "names": {"weight": 700}},
            "spacing": {"message_group_gap": 16},
            "motion": {"quick": 150, "popup": 200, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {
                    "rail": {"texture": "halftone", "colour": "#ff6ad5", "opacity": 0.12},
                    "sidebar": {"texture": "grain", "colour": "#ffffff", "opacity": 0.04},
                },
                "glass": {"surfaces": ["menu", "popout", "picker"], "blur": 18, "opacity": 0.82,
                          "highlight": "#ffffff30", "rim": {"colour": "#ff6ad566", "width": 1}},
                "text": {"names": {"glow": {"colour": "#ff6ad555", "size": 2}},
                         "headings": {"glow": {"colour": "#9ee9ff44", "size": 2}}},
                "particles": [
                    {"preset": "sparkles", "on": "message.sent", "colours": ["#ff6ad5", "#9ee9ff", "#ffffff"],
                     "count": 16, "from": "send-button", "z": "over"},
                    {"preset": "sparkles", "on": "reaction.added", "colours": ["#ffd36a", "#ff6ad5"],
                     "count": 8, "from": "pointer", "z": "over"},
                    {"preset": "sparkles", "on": "theme.applied", "colours": ["#ff6ad5", "#9ee9ff", "#d4b8ff"],
                     "count": 30, "from": "apply-button", "z": "over"},
                ],
                "events": {"click": "ripple", "hover": "gloss",
                           "select": {"effect": "highlighter", "colour": "#ff6ad5"}, "reaction": "stamp"},
                "foil": {"surfaces": ["card"], "opacity": 0.14},
                "transition": {"kind": "fade", "duration": 220},
            },
            "layout": {"messages": "bubbles",
                       "bubbles": {"max_width": 70, "radius": 20,
                                   "own": {"ground": "linear(135deg, #c2189a, #6a2bd9)"}, "own_text": "#ffffff"},
                       "rail_tiles": {"shape": "square", "radius": 16, "hover": "lift", "hover_amount": 3, "pill": True}},
            "chrome": {"labels": {"composer": "txt #{channel} ♡", "typing": "{name} is typing ✧"}},
            "content": {"avatars": {"ring": {"colour": "#ff6ad5", "width": 2}}},
            "variants": {"dark": {"base": "yap", "content": {"names": {"palette": ["#ff6ad5", "#9ee9ff", "#ffd36a", "#c3a6ff"]}},
                                  "colours": palette(True,
                rail="linear(180deg, #2a0f3d, #12061c)", sidebar="#1b0f2b", chat="#1f1131", panel="#170c25",
                raised="#2c1945", field="#2e1b47", line="#3b2557", text="#fdf2ff", secondary="#e2cdf0",
                faint="#8a74a0", muted="#bba3cf", link="#8eeaff", accent="linear(90deg, #ff6ad5, #b36bff)",
                **{"accent-solid": "#ff6ad5", "accent-hover": "#ff8fe0", "on-accent": "#1c0628",
                   "sunken": "#12061c"}, live="#7dffc4", loud="#ffd36a")}},
        },
        sounds={
            "message": {"src": "pepSound3", "gain": 0.8}, "mention": {"src": "powerUp7"},
            "join": "powerUp2", "leave": {"src": "powerUp2", "reverse": True},
            "mute": "twoTone1", "unmute": "twoTone2", "deafen": "lowDown", "undeafen": "highUp",
            "viewer-join": "pepSound1", "viewer-leave": "pepSound2",
            "ring": "synth:ring_poly", "ringback": {"src": "synth:ring_poly", "gain": 0.55},
            "hover": {"src": "chip-lay-1", "gain": 0.3, "pitch": 1.4}, "press": {"src": "chips-collide-1", "pitch": 1.3, "gain": 0.6},
            "menu-open": {"src": "maximize_004", "pitch": 1.2}, "menu-close": {"src": "minimize_004", "pitch": 1.2},
            "popup-open": "maximize_007", "popup-close": "minimize_007",
            "toggle-on": {"src": "pluck_001", "pitch": 1.2}, "toggle-off": {"src": "pluck_002", "pitch": 1.1},
            "send": {"src": "phaseJump1", "gain": 0.6}, "reaction-add": "pepSound4",
            "theme-applied": "synth:applied_sparkle",
        },
    ))

    # 4 ── Aqua Disc ──────────────────────────────────────────────────────
    T.append(dict(
        slug="aqua-disc", name="Aqua Disc",
        description="The glossy aqua of a 2005 desktop. Light moves through water behind the chat, bubbles drift up, menus are frosted glass. A light theme.",
        art=[("art/caustics.jpg", None), ("art/sky.png", lambda p: art_aero(p, top="#7fd6f2", bottom="#e9fbff", swirl="#ffffff"))],
        json={
            "shape": {"button": {"radius": 999}, "field": {"radius": 12}, "composer": {"radius": 18},
                      "card": {"radius": 18, "shadow": {"blur": 24, "y": 8, "colour": "#0a7a9933"}},
                      "menu": {"radius": 14}, "dialog": {"radius": 18}, "chip": {"radius": 999},
                      "avatar": {"radius": 50}, "row": {"radius": 10, "inset": [8, 1]},
                      "toast": {"radius": 16}, "popout": {"radius": 16}, "picker": {"radius": 16},
                      "scrollbar": {"radius": 999, "width": 4, "hover_width": 8}, "outline_width": 1},
            "motion": {"quick": 160, "popup": 220, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {
                    "chat": [{"image": "art/caustics.jpg", "fit": "cover", "opacity": 0.9,
                              "frames": {"count": 12, "columns": 4, "period": 4200}}],
                    "rail": [{"image": "art/sky.png", "fit": "cover", "opacity": 1}],
                    "sidebar": {"texture": "paper", "colour": "#ffffff", "opacity": 0.25, "blend": "screen"},
                },
                "glass": {"surfaces": ["menu", "dialog", "popout", "picker"], "blur": 20, "opacity": 0.78,
                          "highlight": "#ffffff66", "rim": {"colour": "#ffffffaa", "width": 1}},
                "text": {"headings": {"shadow": {"blur": 0, "x": 0, "y": 1, "colour": "#ffffffcc"}}},
                "particles": [
                    {"preset": "bubbles", "on": "ambient", "colours": ["#ffffffaa", "#bdf0ff99"], "count": 16,
                     "from": "window", "z": "under"},
                    {"preset": "bubbles", "on": "message.sent", "colours": ["#ffffff", "#7fe3ff"], "count": 12,
                     "from": "send-button", "z": "over"},
                ],
                "events": {"click": "ripple", "hover": "gloss",
                           "select": {"effect": "highlighter", "colour": "#2bb3e0"}, "reaction": "stamp"},
                "transition": {"kind": "fade", "duration": 260},
            },
            "layout": {"messages": "bubbles",
                       "bubbles": {"max_width": 72, "radius": 18,
                                   "own": {"ground": "linear(180deg, #9cecff, #3fc0e8)"}, "own_text": "#032b38"}},
            "variants": {"light": {"base": "one-light", "colours": palette(False,
                rail="linear(180deg, #6fd0ef, #1c8fbd)", sidebar="linear(180deg, #f1fcff, #cdeff9)",
                chat="#eefaff", panel="#e3f6fc", raised="#ffffff", field="#ffffff", line="#b5dfec",
                text="#0c2b36", secondary="#1f4b5a", muted="#3d6573", faint="#6f939f", link="#0067a0",
                accent="#0a7a99", **{"accent-solid": "#0a7a99", "accent-hover": "#0b8bb0", "on-accent": "#ffffff",
                "sunken": "#d4eff8", "tooltip": "#0c2b36", "on-tooltip": "#ffffff"}, live="#1a9e5a", loud="#d9822b")}},
        },
        sounds={
            "message": {"src": "synth:pop_drop", "mix": [{"src": "glass_001", "at": 0.03, "level": 0.4}]},
            "mention": "glass_004", "join": "drop_003", "leave": {"src": "drop_003", "reverse": True},
            "mute": {"src": "drop_001", "pitch": 0.8}, "unmute": {"src": "drop_001", "pitch": 1.2},
            "deafen": {"src": "drop_004", "pitch": 0.8}, "undeafen": {"src": "drop_004", "pitch": 1.2},
            "ring": "synth:ring_aqua", "ringback": {"src": "synth:ring_aqua", "gain": 0.55},
            "hover": {"src": "synth:pop_drop", "pitch": 1.8, "gain": 0.25}, "press": {"src": "drop_002", "pitch": 1.2, "gain": 0.6},
            "menu-open": "glass_005", "menu-close": {"src": "glass_005", "pitch": 0.85},
            "popup-open": "glass_006", "popup-close": {"src": "glass_006", "pitch": 0.85},
            "toggle-on": {"src": "synth:pop_drop", "pitch": 1.2}, "toggle-off": {"src": "synth:pop_drop", "pitch": 0.8},
            "send": {"src": "synth:pop_drop", "pitch": 1.4, "gain": 0.7}, "reaction-add": "glass_003",
            "theme-applied": "synth:ring_aqua",
        },
    ))

    # 5 ── Scene Kid Checkers ─────────────────────────────────────────────
    T.append(dict(
        slug="scene-kid-checkers", version="1.1.0", name="Scene Kid Checkers",
        description="Checkerboard slip-ons behind the channel list, names cut out of magazines, scraps flying when you send, everything lime and fuchsia on black.",
        art=[("art/checker.png", art_checker)],
        json={
            "shape": {"button": {"radius": 4}, "field": {"radius": 4}, "composer": {"radius": 4},
                      "card": {"radius": 2, "shadow": {"blur": 0, "x": 4, "y": 4, "colour": "#39ff1455"}},
                      "menu": {"radius": 2}, "dialog": {"radius": 2}, "chip": {"radius": 2},
                      "avatar": {"radius": 18}, "row": {"radius": 2, "inset": [6, 1]},
                      "scrollbar": {"radius": 0, "width": 4, "hover_width": 8}, "outline_width": 2,
                      "borders": {"composer": "dashed", "divider": {"style": "dashed", "gap": 4}}},
            "type": {"headings": {"weight": 900, "letter_spacing": 0.5},
                     "names": {"weight": 700, "style": "ransom",
                               "papers": [["#39ff14", "#050505"], ["#ff3fb4", "#050505"], ["#f4f4f4", "#050505"], ["#050505", "#f4f4f4"]]}},
            "motion": {"quick": 110, "popup": 150, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {
                    "sidebar": [{"image": "art/checker.png", "fit": "tile", "opacity": 0.6, "drift": [10, 10]}],
                },
                "overlays": [{"kind": "grain", "opacity": 0.05}],
                "particles": [{"preset": "scraps", "on": "message.sent", "colours": ["#39ff14", "#ff3fb4", "#f4f4f4"],
                               "count": 14, "from": "send-button", "z": "over"}],
                "events": {"click": "ripple", "hover": "none",
                           "select": {"effect": "highlighter", "colour": "#39ff14"}, "reaction": "stamp"},
            },
            "layout": {"messages": "flat",
                       "channel_rows": {"selected": {"underline": {"colour": "#39ff14", "width": 2, "offset": 2}}}},
            "chrome": {"labels": {"composer": "scream into #{channel}", "typing": "{name} is typing xD"}},
            "variants": {"dark": {"base": "yap", "content": {"names": {"palette": ["#39ff14", "#ff3fb4", "#4de8ff", "#fff04d"]}},
                                  "colours": palette(True,
                rail="#000000", sidebar="#0a0a0a", chat="#101010", panel="#080808", raised="#1a1a1a",
                field="#1c1c1c", line="#2c2c2c", text="#f6f6f6", secondary="#d2d2d2", muted="#a8a8a8",
                faint="#6e6e6e", link="#ff5cc0", accent="#39ff14", **{"accent-solid": "#39ff14",
                "accent-hover": "#6bff4d", "on-accent": "#021a00"}, live="#39ff14", loud="#ff3fb4")}},
        },
        sounds={
            "message": {"src": "impactPunch_medium_001", "pitch": 1.4, "gain": 0.8},
            "mention": {"src": "scratch_004", "mix": [{"src": "impactMetal_light_002", "at": 0.08, "level": 0.6}]},
            "join": {"src": "impactBell_heavy_001", "pitch": 1.3, "trim": 1.2}, "leave": {"src": "impactBell_heavy_002", "pitch": 0.9, "trim": 1.2},
            "mute": "switch3", "unmute": "switch4", "deafen": "impactSoft_heavy_002", "undeafen": "impactSoft_medium_002",
            "ring": "synth:ring_scene", "ringback": {"src": "synth:ring_scene", "gain": 0.55},
            "hover": {"src": "rollover2", "gain": 0.3}, "press": {"src": "impactPunch_medium_000", "pitch": 1.6, "gain": 0.5},
            "menu-open": "scratch_001", "menu-close": "scratch_003",
            "popup-open": "impactPlate_light_001", "popup-close": "impactPlate_light_002",
            "toggle-on": "switch12", "toggle-off": "switch13",
            "send": {"src": "scratch_005", "gain": 0.7}, "reaction-add": "impactTin_medium_002",
            "theme-applied": {"src": "jingles_HIT03", "trim": 1.45},
        },
    ))

    # 6 ── Old Blurple ────────────────────────────────────────────────────
    T.append(dict(
        slug="old-blurple", version="1.1.0", name="Old Blurple '16",
        description="The 2016 chat client look, after DTM-16 by 11pixels: the #1e2124 server bar, #2e3136 channels, #36393e chat, thin old icons, circle servers and the light mode from back then too.",
        art=[], icons="thin",
        json={
            "shape": {"button": {"radius": 3}, "field": {"radius": 3}, "composer": {"radius": 5},
                      "card": {"radius": 5, "shadow": {"blur": 16, "y": 4, "colour": "#0000005c"}},
                      "menu": {"radius": 4}, "dialog": {"radius": 5}, "chip": {"radius": 3},
                      "avatar": {"radius": 50}, "row": {"radius": 3, "inset": [8, 1]},
                      "toast": {"radius": 5}, "popout": {"radius": 5}, "picker": {"radius": 5},
                      "label": {"case": "upper"},
                      "scrollbar": {"radius": 4, "width": 8, "hover_width": 8}, "outline_width": 1},
            "type": {"labels": {"letter_spacing": 0.8}, "headings": {"weight": 600}},
            "motion": {"quick": 100, "popup": 120, "curve": "ease-out", "hover": "none", "press": "none",
                       "open": "fade", "close": "reverse"},
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "circle", "width": 50, "height": 50, "gap": 10, "pill": True},
                       "channel_rows": {"headers": {"case": "upper"}}},
            "chrome": {"labels": {"composer": "Chat in #{channel}..."}},
            "variants": {
                "dark": {"base": "graphite", "colours": palette(True,
                    rail="#1e2124", sidebar="#2e3136", chat="#36393e", panel="#2e3136", raised="#1e2124",
                    field="#424549", line="#282b30", text="#ffffff", secondary="#c7c9cb", muted="#b9bbbe",
                    faint="#737f8d", link="#5ccfff", accent="#5b6eae", **{"accent-solid": "#7289da",
                    "accent-hover": "#677bc4", "on-accent": "#ffffff", "account": "#282b30", "sunken": "#1e2124",
                    "hover": "#ffffff0d", "active": "#ffffff1a", "row-hover": "#36393e", "composer": "#424549",
                    "tooltip": "#000000", "accent-text": "#8ea1e1", "mention-chip": "#8ea1e1",
                    "mentioned": "#faa61a0d", "mentioned-hover": "#faa61a14", "row-selected": "#42464d"},
                    live="#43b581", loud="#faa61a")},
                "light": {"base": "one-light", "colours": palette(False,
                    rail="#1e2124", sidebar="#f3f3f3", chat="#ffffff", panel="#f3f3f3", raised="#ffffff",
                    field="#ffffff", line="#e3e5e8", text="#2e3338", secondary="#4f545c", muted="#5d6269",
                    faint="#87909c", link="#0067e0", accent="#5b6eae", **{"accent-solid": "#5b6eae",
                    "accent-hover": "#4e5d94", "on-accent": "#ffffff", "account": "#ebebeb", "sunken": "#ebebeb",
                    "tooltip": "#000000", "on-tooltip": "#ffffff", "row-selected": "#e1e3e5",
                    "outline-field": "#cdcdcd", "mentioned": "#faa61a1a", "mentioned-hover": "#faa61a26"},
                    live="#2f8a5e", loud="#c27a0e")},
            },
        },
        sounds={
            "message": {"src": "synth:ring_blurple", "trim": 0.35, "gain": 0.7},
            "mention": {"src": "confirmation_001"},
            "join": {"src": "maximize_001"}, "leave": {"src": "minimize_001"},
            "mute": "switch_001", "unmute": "switch_002", "deafen": "back_001", "undeafen": "select_001",
            "ring": "synth:ring_blurple", "ringback": {"src": "synth:ring_blurple", "gain": 0.55},
            "hover": {"src": "tick_001", "gain": 0.25}, "press": {"src": "click_004", "gain": 0.6},
            "menu-open": "open_001", "menu-close": "close_001",
            "popup-open": "maximize_002", "popup-close": "minimize_002",
            "toggle-on": "toggle_003", "toggle-off": "toggle_004",
            "send": {"src": "select_003", "gain": 0.5}, "reaction-add": "select_004",
            "theme-applied": "confirmation_002",
        },
    ))

    T.extend(ports())
    T.extend(originals())
    return T


def corners(r, composer=None, card=None, avatar=50, row=None, shadow=None, scroll=(999, 4, 8)):
    """The same corner radius on every surface, with a few overrides."""
    s = {k: {"radius": r} for k in ("button", "field", "menu", "dialog", "chip", "toast", "popout", "picker")}
    s["composer"] = {"radius": r if composer is None else composer}
    s["card"] = {"radius": r if card is None else card}
    if shadow:
        s["card"]["shadow"] = shadow
    s["avatar"] = {"radius": avatar}
    s["row"] = {"radius": r if row is None else row, "inset": [8, 1]}
    s["scrollbar"] = {"radius": scroll[0], "width": scroll[1], "hover_width": scroll[2]}
    s["outline_width"] = 1
    return s


def fonts(body, heading_font=None, label_font=None, heading_weight=700, **extra):
    """Font files for body, headings and labels, plus any other type settings."""
    t = {"body": {"font": f"fonts/{body}"},
         "headings": {"font": f"fonts/{heading_font or body}", "weight": heading_weight},
         "labels": {"font": f"fonts/{label_font or body}"}}
    for k, v in extra.items():
        t.setdefault(k, {}).update(v)
    return t


def ports():
    """Popular BetterDiscord themes whose licences allow it, rebuilt for YapFast.
    Only colours and the general look are taken over; the pictures are drawn
    here, nothing from the originals is copied in."""
    T = []

    T.append(dict(
        slug="clearvision", name="ClearVision Yap",
        description="ClearVision by NyxIsBad, rebuilt for YapFast: see-through panels over a blue crystal wallpaper, solid blue selected channels and glass menus. Dark and light.",
        upstream=dict(name="ClearVision", author="NyxIsBad and the ClearVision contributors",
                      url="https://github.com/ClearVision/ClearVision-v7", file="clearvision", spdx="Apache-2.0"),
        art=[("art/sapphire.jpg", art_facets)],
        pv=[("art/sapphire.jpg", "window", {})],
        icons="round",
        json={
            "shape": corners(4, composer=8, card=8, row=4, shadow={"blur": 20, "y": 6, "colour": "#00000055"}),
            "motion": {"quick": 140, "popup": 180, "curve": "ease-out", "hover": "none", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "art": {
                "surfaces": {"window": [{"image": "art/sapphire.jpg", "fit": "cover"}]},
                "glass": {"surfaces": ["menu", "popout", "picker", "dialog"], "blur": 16, "opacity": 0.8,
                          "highlight": "#ffffff22", "rim": {"colour": "#2780e655", "width": 1}},
                "events": {"click": "ripple", "hover": "none", "select": {"effect": "highlighter", "colour": "#2780e6"}},
                "transition": {"kind": "fade", "duration": 200},
            },
            "layout": {"messages": "flat"},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "variants": {
                "dark": {"base": "yap", "colours": palette(True,
                    rail="#00000099", sidebar="#00000080", chat="#00000066", panel="#00000080", raised="#0d1526f2",
                    field="#141c2e", line="#ffffff1f", text="#fbfbfb", secondary="#dcdcde", muted="#b4b4bb",
                    faint="#86868e", link="#6fb2ff", accent="#1f6fcf", **{"accent-solid": "#1f6fcf",
                    "accent-hover": "#1e63b3", "on-accent": "#ffffff", "sunken": "#00000099",
                    "row-selected": "#1f6fcf", "row-selected-text": "#ffffff", "menu": "#0d1526f2",
                    "tooltip": "#05080f", "on-tooltip": "#fbfbfb"}, live="#43b581", loud="#e24b4b")},
                "light": {"base": "one-light", "colours": palette(False,
                    rail="#fcfcfcb3", sidebar="#fcfcfcc7", chat="#fcfcfcd9", panel="#fcfcfcc7", raised="#ffffff",
                    field="#ffffff", line="#00000014", text="#26262b", secondary="#36363c", muted="#5d5d66",
                    faint="#75757e", link="#1e63b3", accent="#1f6fcf", **{"accent-solid": "#1f6fcf",
                    "accent-hover": "#1e63b3", "on-accent": "#ffffff", "sunken": "#eef2f8",
                    "row-selected": "#1f6fcf", "row-selected-text": "#ffffff", "tooltip": "#26262b",
                    "on-tooltip": "#ffffff"}, live="#2e8b57", loud="#b52a2a")},
            },
        },
        sounds={
            "message": {"src": "glass_001", "gain": 0.8}, "mention": "glass_004",
            "join": "maximize_004", "leave": "minimize_004", "mute": "switch_001", "unmute": "switch_002",
            "deafen": "lowDown", "undeafen": "highUp",
            "ring": "synth:ring_glass", "ringback": {"src": "synth:ring_glass", "gain": 0.55},
            "hover": {"src": "tick_001", "gain": 0.25}, "press": {"src": "click_003", "gain": 0.6},
            "menu-open": "open_001", "menu-close": "close_001",
            "popup-open": "glass_005", "popup-close": {"src": "glass_005", "pitch": 0.85},
            "toggle-on": "toggle_001", "toggle-off": "toggle_002",
            "send": {"src": "drop_002", "pitch": 1.3, "gain": 0.6}, "reaction-add": "glass_003",
            "theme-applied": {"src": "synth:ring_glass", "trim": 1.3},
        },
    ))

    T.append(dict(
        slug="system24", name="System24 Yap",
        description="system24 by refact0r, rebuilt for YapFast: a terminal-style client in grey monospace, square panels, thick borders, a lilac accent and PC-speaker beeps.",
        upstream=dict(name="system24", author="refact0r", url="https://github.com/refact0r/system24",
                      file="system24", spdx="MIT"),
        fonts=["DMMono-Regular.ttf", "DMMono-Medium.ttf"],
        art=[], pv=[], pv_round=0,
        icons="square",
        json={
            "shape": {**corners(0, avatar=0, scroll=(0, 4, 6)), "outline_width": 2},
            "type": fonts("DMMono-Regular.ttf", "DMMono-Medium.ttf", heading_weight=500,
                          labels={"letter_spacing": 0.5}, names={"weight": 500}),
            "spacing": {"density": "compact"},
            "motion": {"quick": 80, "popup": 100, "curve": "linear", "hover": "none", "press": "none",
                       "open": "fade", "close": "reverse"},
            "art": {"overlays": [{"kind": "scanlines", "size": 2, "opacity": 0.03, "on": "chat"}],
                    "events": {"click": "none", "hover": "none", "select": {"effect": "highlighter", "colour": "#ba9cef"}}},
            "layout": {"messages": "flat", "rail_tiles": {"shape": "square", "radius": 0, "hover": "none"}},
            "chrome": {"labels": {"composer": "> message #{channel}", "typing": "[{name}] typing..."},
                       "status": {"text": "[ {channel} ] {typing}", "position": "below"}, "time": "HH:MM"},
            "content": {"avatars": {"shape": {"rounded": 0}}},
            "variants": {"dark": {"base": "graphite",
                                  "content": {"names": {"palette": ["#caacff", "#8cc3fc", "#73c385", "#da7d9b"]}},
                                  "colours": palette(True,
                rail="#141414", sidebar="#141414", chat="#141414", panel="#1d1d1d", raised="#262626",
                field="#1d1d1d", line="#303030", text="#eeeeee", secondary="#cecece", muted="#aeaeae",
                faint="#808080", link="#caacff", accent="#ba9cef", **{"accent-solid": "#ba9cef",
                "accent-hover": "#caacff", "on-accent": "#141414", "sunken": "#0f0f0f", "outline": "#484848",
                "outline-chat": "#484848", "row-selected": "#303030"}, live="#73c385", loud="#da7d9b")}},
        },
        sounds={
            "message": {"src": "synth:beep_tui", "mix": [{"src": "synth:beep_tui", "at": 0.09, "level": 0.8}]},
            "mention": {"src": "synth:ring_tui", "trim": 0.35},
            "join": {"src": "computerNoise_000", "trim": 0.3}, "leave": {"src": "computerNoise_001", "trim": 0.3},
            "mute": "switch_006", "unmute": "switch_007", "deafen": "switch3", "undeafen": "switch4",
            "ring": "synth:ring_tui", "ringback": {"src": "synth:ring_tui", "gain": 0.5},
            "hover": {"src": "synth:beep_tui", "gain": 0.2}, "press": {"src": "synth:beep_tui", "pitch": 0.8, "gain": 0.4},
            "menu-open": {"src": "synth:beep_tui", "pitch": 1.2, "gain": 0.3},
            "menu-close": {"src": "synth:beep_tui", "pitch": 0.9, "gain": 0.3},
            "popup-open": {"src": "computerNoise_002", "trim": 0.12, "gain": 0.5},
            "popup-close": {"src": "computerNoise_002", "trim": 0.1, "gain": 0.4, "reverse": True},
            "toggle-on": "switch12", "toggle-off": "switch13",
            "send": {"src": "synth:beep_tui", "pitch": 1.5, "gain": 0.4},
            "reaction-add": {"src": "synth:beep_tui", "pitch": 2.0, "gain": 0.4},
            "theme-applied": {"src": "synth:ring_tui", "trim": 1.2},
        },
    ))

    T.append(dict(
        slug="midnight", name="Midnight Yap",
        description="midnight by refact0r, rebuilt for YapFast: deep blue-grey night colours, soft rounded panels, a cold blue accent and a faint moonlight glow in the corner.",
        upstream=dict(name="midnight", author="refact0r", url="https://github.com/refact0r/midnight-discord",
                      file="midnight", spdx="MIT"),
        fonts=["Figtree.ttf"],
        art=[], pv=[],
        icons="round",
        json={
            "shape": corners(8, composer=10, card=10, row=6),
            "type": fonts("Figtree.ttf"),
            "motion": {"quick": 160, "popup": 200, "curve": "ease-out", "hover": "none", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "art": {"overlays": [{"kind": "flare", "colour": "#7cb3eb", "opacity": 0.12, "size": 150,
                                  "at": [0.97, 0.04], "period": 6000}],
                    "events": {"click": "ripple", "hover": "none", "select": {"effect": "highlighter", "colour": "#7cb3eb"}},
                    "transition": {"kind": "fade", "duration": 200}},
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "square", "radius": 14, "hover": "lift", "hover_amount": 2, "pill": True}},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "variants": {"dark": {"base": "yap", "colours": palette(True,
                rail="#16181d", sidebar="#1c1f26", chat="#1c1f26", panel="#16181d", raised="#23272f",
                field="#23272f", line="#2b303b", text="#edf0f8", secondary="#c3cbdc", muted="#9facc6",
                faint="#6b768d", link="#8cc3fc", accent="#7cb3eb", **{"accent-solid": "#7cb3eb",
                "accent-hover": "#8cc3fc", "on-accent": "#16181d", "sunken": "#121418", "row-selected": "#2b303b"},
                live="#73c385", loud="#da7d9b")}},
        },
        sounds={
            "message": {"src": "synth:pop_soft", "mix": [{"src": "glass_002", "at": 0.02, "level": 0.3}]},
            "mention": {"src": "glass_004", "pitch": 0.8},
            "join": {"src": "maximize_006", "pitch": 0.85}, "leave": {"src": "minimize_006", "pitch": 0.85},
            "mute": {"src": "toggle_003", "pitch": 0.8}, "unmute": {"src": "toggle_004", "pitch": 0.9},
            "deafen": {"src": "drop_004", "pitch": 0.7}, "undeafen": "drop_004",
            "ring": {"src": "synth:ring_mac", "pitch": 0.8}, "ringback": {"src": "synth:ring_mac", "pitch": 0.8, "gain": 0.5},
            "hover": {"src": "synth:pop_soft", "pitch": 1.6, "gain": 0.2}, "press": {"src": "synth:pop_soft", "pitch": 1.2, "gain": 0.5},
            "menu-open": {"src": "open_002", "pitch": 0.9}, "menu-close": {"src": "close_002", "pitch": 0.9},
            "popup-open": {"src": "glass_006", "pitch": 0.8}, "popup-close": {"src": "glass_006", "pitch": 0.7},
            "toggle-on": {"src": "synth:pop_soft", "pitch": 1.3}, "toggle-off": {"src": "synth:pop_soft", "pitch": 0.9},
            "send": {"src": "synth:pop_soft", "pitch": 1.4, "gain": 0.6}, "reaction-add": {"src": "glass_003", "pitch": 0.9},
            "theme-applied": {"src": "synth:ring_mac", "pitch": 0.8, "trim": 1.3},
        },
    ))

    T.append(dict(
        slug="amoled-cord", name="AMOLED Yap",
        description="AMOLED-Cord by LuckFire, rebuilt for YapFast: true black everywhere so OLED pixels switch off, thin grey lines, nothing extra. Lights out.",
        upstream=dict(name="AMOLED-Cord", author="LuckFire", url="https://github.com/LuckFire/amoled-cord",
                      file="amoled-cord", spdx="MIT"),
        art=[], pv=[],
        json={
            "shape": corners(8, row=4),
            "motion": {"quick": 100, "popup": 140, "curve": "ease-out", "hover": "none", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "art": {"events": {"click": "ripple", "hover": "none", "select": {"effect": "highlighter", "colour": "#5865f2"}}},
            "layout": {"messages": "flat"},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "variants": {"dark": {"base": "yap", "colours": palette(True,
                rail="#000000", sidebar="#000000", chat="#000000", panel="#000000", raised="#111111",
                field="#0c0c0c", line="#1c1c1c", text="#ffffff", secondary="#d9d9d9", muted="#a6a6a6",
                faint="#6e6e6e", link="#5fa8ff", accent="#5865f2", **{"accent-solid": "#5865f2",
                "accent-hover": "#6d78f5", "on-accent": "#ffffff", "sunken": "#000000", "row-selected": "#1a1a1a",
                "tooltip": "#111111", "menu": "#0a0a0a"}, live="#3ba55d", loud="#ed4245")}},
        },
        sounds={
            "message": {"src": "tick_002", "pitch": 0.7, "mix": [{"src": "drop_001", "at": 0.01, "level": 0.5}]},
            "mention": {"src": "confirmation_001", "pitch": 0.9},
            "join": {"src": "maximize_001", "pitch": 0.8}, "leave": {"src": "minimize_001", "pitch": 0.8},
            "mute": "switch_004", "unmute": "switch_005", "deafen": "back_001", "undeafen": "select_001",
            "ring": {"src": "synth:ring_blurple", "pitch": 0.8}, "ringback": {"src": "synth:ring_blurple", "pitch": 0.8, "gain": 0.5},
            "hover": {"src": "tick_001", "gain": 0.2}, "press": {"src": "click_004", "pitch": 0.8, "gain": 0.5},
            "menu-open": {"src": "open_001", "pitch": 0.8}, "menu-close": {"src": "close_001", "pitch": 0.8},
            "popup-open": {"src": "maximize_002", "pitch": 0.8}, "popup-close": {"src": "minimize_002", "pitch": 0.8},
            "toggle-on": "toggle_003", "toggle-off": "toggle_004",
            "send": {"src": "select_003", "pitch": 0.8, "gain": 0.5}, "reaction-add": {"src": "select_004", "pitch": 0.8},
            "theme-applied": {"src": "confirmation_002", "pitch": 0.8},
        },
    ))

    T.append(dict(
        slug="softx", name="SoftX Yap",
        description="SoftX by Gibbu (DiscordStyles), rebuilt for YapFast: soft and comfy, a mint glow, see-through panels over a blurred abstract wallpaper and big friendly avatars.",
        upstream=dict(name="SoftX", author="Gibbu (DiscordStyles)", url="https://github.com/DiscordStyles/SoftX",
                      file="softx", spdx="MIT"),
        fonts=["Figtree.ttf"],
        art=[("art/soft.jpg", lambda p: art_glow(p, base="#0c1013", glows=[
            (0.2, 0.25, 0.45, "#00e6a8", 0.55), (0.8, 0.3, 0.5, "#5b4bff", 0.5),
            (0.55, 0.9, 0.5, "#ff5fa2", 0.35), (0.95, 0.85, 0.35, "#00b3ff", 0.4)]))],
        pv=[("art/soft.jpg", "window", {})],
        json={
            "shape": corners(12, composer=14, card=14, row=10, shadow={"blur": 24, "y": 6, "colour": "#00e6a833"}),
            "type": fonts("Figtree.ttf", names={"weight": 600}),
            "spacing": {"avatar_size": 40, "message_group_gap": 14},
            "motion": {"quick": 150, "popup": 200, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {"window": [{"image": "art/soft.jpg", "fit": "cover"}]},
                "glass": {"surfaces": ["menu", "popout", "picker", "dialog"], "blur": 20, "opacity": 0.8,
                          "highlight": "#ffffff22", "rim": {"colour": "#00e6a844", "width": 1}},
                "text": {"names": {"glow": {"colour": "#00e6a844", "size": 3}}},
                "particles": [{"preset": "dust", "on": "message.sent", "colours": ["#00e6a8", "#ffffff"],
                               "count": 10, "from": "send-button", "z": "over"}],
                "events": {"click": "ripple", "hover": "gloss", "select": {"effect": "highlighter", "colour": "#00e6a8"}},
                "transition": {"kind": "fade", "duration": 220},
            },
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "square", "radius": 16, "hover": "lift", "hover_amount": 2, "pill": True}},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "content": {"avatars": {"ring": {"colour": "#00e6a8", "width": 2}}},
            "variants": {"dark": {"base": "yap", "colours": palette(True,
                rail="#0b0e11d9", sidebar="#0e1215d9", chat="#101519cc", panel="#0e1215d9", raised="#182026f2",
                field="#182026", line="#ffffff1a", text="#f1f6f5", secondary="#cfdcd9", muted="#a7b7b4",
                faint="#71827f", link="#4dffd0", accent="#00e6a8", **{"accent-solid": "#00e6a8",
                "accent-hover": "#33ffc4", "on-accent": "#00140e", "sunken": "#090c0ee6", "row-selected": "#1c2a2a",
                "menu": "#141a1ef2", "tooltip": "#0b0e11", "on-tooltip": "#f1f6f5"}, live="#43b581", loud="#ffb547")}},
        },
        sounds={
            "message": {"src": "synth:pop_soft", "pitch": 1.1, "mix": [{"src": "synth:pop_soft", "at": 0.08, "level": 0.6}]},
            "mention": {"src": "synth:applied_sparkle", "pitch": 0.8},
            "join": {"src": "pluck_001", "pitch": 0.9}, "leave": {"src": "pluck_002", "pitch": 0.8},
            "mute": {"src": "synth:pop_soft", "pitch": 0.7}, "unmute": {"src": "synth:pop_soft", "pitch": 1.3},
            "deafen": {"src": "drop_003", "pitch": 0.7}, "undeafen": {"src": "drop_003", "pitch": 1.1},
            "ring": {"src": "synth:ring_aqua", "pitch": 0.85}, "ringback": {"src": "synth:ring_aqua", "pitch": 0.85, "gain": 0.5},
            "hover": {"src": "synth:pop_soft", "pitch": 2.0, "gain": 0.15}, "press": {"src": "synth:pop_soft", "pitch": 1.5, "gain": 0.45},
            "menu-open": {"src": "maximize_007", "pitch": 0.9}, "menu-close": {"src": "minimize_007", "pitch": 0.9},
            "popup-open": "maximize_003", "popup-close": "minimize_003",
            "toggle-on": {"src": "pluck_001", "pitch": 1.3}, "toggle-off": {"src": "pluck_002", "pitch": 1.2},
            "send": {"src": "synth:pop_soft", "pitch": 1.6, "gain": 0.6}, "reaction-add": {"src": "pepSound4", "pitch": 0.9},
            "theme-applied": {"src": "synth:applied_sparkle", "pitch": 0.9},
        },
    ))

    T.append(dict(
        slug="frosted-glass", name="Frosted Glass Yap",
        description="Frosted Glass by Gibbu (DiscordStyles), rebuilt for YapFast: the client floats on a slowly moving purple-to-blue blur with drifting bokeh lights, panels dimmed like frosted windows.",
        upstream=dict(name="Frosted Glass", author="Gibbu (DiscordStyles)",
                      url="https://github.com/DiscordStyles/FrostedGlass", file="frostedglass", spdx="MIT"),
        art=[("art/bokeh.jpg", art_bokeh_sheet)],
        pv=[("art/bokeh.jpg", "window", {"crop": (4, 4)})],
        json={
            "shape": corners(10, composer=12, card=12, row=8, shadow={"blur": 30, "y": 10, "colour": "#00000055"}),
            "motion": {"quick": 160, "popup": 220, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {"window": [{"image": "art/bokeh.jpg", "fit": "cover", "blur": 6,
                                         "frames": {"count": 16, "columns": 4, "period": 9600}}]},
                "glass": {"surfaces": ["menu", "dialog", "popout", "picker"], "blur": 24, "opacity": 0.7,
                          "highlight": "#ffffff30", "rim": {"colour": "#ffffff40", "width": 1}},
                "text": {"headings": {"shadow": {"blur": 6, "x": 0, "y": 1, "colour": "#00000088"}}},
                "particles": [{"preset": "bubbles", "on": "message.sent", "colours": ["#ff339f", "#8ec5ff", "#ffffff"],
                               "count": 10, "from": "send-button", "z": "over"}],
                "events": {"click": "ripple", "hover": "gloss", "select": {"effect": "highlighter", "colour": "#ff339f"}},
                "transition": {"kind": "dissolve", "duration": 240},
            },
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "square", "radius": 14, "hover": "lift", "hover_amount": 2, "pill": True}},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "variants": {"dark": {"base": "yap", "colours": palette(True,
                rail="#000000cc", sidebar="#000000cc", chat="#00000099", panel="#000000b3", raised="#14102af2",
                field="#1a1430", line="#ffffff1f", text="#ffffff", secondary="#e6e1f5", muted="#c1b9d9",
                faint="#8f86ab", link="#00b0f4", accent="#673ab7", **{"accent-solid": "#673ab7",
                "accent-hover": "#7b4fd1", "on-accent": "#ffffff", "sunken": "#000000cc", "menu": "#140f26f2",
                "tooltip": "#0d0a1a", "on-tooltip": "#ffffff", "row-selected": "#2a2140"},
                live="#43b581", loud="#ff339f")}},
        },
        sounds={
            "message": {"src": "glass_001", "pitch": 1.1, "mix": [{"src": "synth:pop_soft", "level": 0.5}]},
            "mention": {"src": "glass_004", "pitch": 1.1},
            "join": {"src": "synth:ring_glass", "trim": 0.6}, "leave": {"src": "synth:ring_glass", "trim": 0.6, "reverse": True},
            "mute": {"src": "glass_002", "pitch": 0.8}, "unmute": {"src": "glass_002", "pitch": 1.1},
            "deafen": {"src": "glass_005", "pitch": 0.7}, "undeafen": "glass_005",
            "ring": "synth:ring_glass", "ringback": {"src": "synth:ring_glass", "gain": 0.5},
            "hover": {"src": "glass_003", "pitch": 1.8, "gain": 0.15}, "press": {"src": "glass_003", "pitch": 1.4, "gain": 0.4},
            "menu-open": {"src": "glass_006", "pitch": 1.1}, "menu-close": {"src": "glass_006", "pitch": 0.9},
            "popup-open": "maximize_006", "popup-close": "minimize_006",
            "toggle-on": {"src": "glass_002", "pitch": 1.3}, "toggle-off": {"src": "glass_002", "pitch": 0.9},
            "send": {"src": "synth:pop_soft", "pitch": 1.3, "gain": 0.6}, "reaction-add": {"src": "glass_003", "pitch": 1.2},
            "theme-applied": {"src": "synth:ring_glass", "trim": 1.4},
        },
    ))

    T.append(dict(
        slug="t1", name="T1 Yap",
        description="T1 by Eight_P, rebuilt for YapFast: the server bar moves to the top, the whole window sits on a picture (a city at dusk here) and the panels are dimmed glass over it.",
        upstream=dict(name="T1", author="Eight_P", url="https://github.com/Eight-P/BD.8P", file="t1", spdx="MIT"),
        art=[("art/city.jpg", art_skyline), ("art/bar.png", lambda p: art_titlebar(p, w=1600, h=72, a="#1b1032", b="#5a2350"))],
        pv=[("art/city.jpg", "window", {})], icons="round",
        json={
            "shape": corners(8, composer=10, card=10, row=6, shadow={"blur": 20, "y": 6, "colour": "#00000066"}),
            "motion": {"quick": 140, "popup": 180, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "art": {
                "surfaces": {"window": [{"image": "art/city.jpg", "fit": "cover", "dim": 0.2}],
                             "rail": [{"image": "art/bar.png", "fit": "stretch", "opacity": 0.85}]},
                "glass": {"surfaces": ["menu", "popout", "picker", "dialog"], "blur": 18, "opacity": 0.8,
                          "highlight": "#ffffff22", "rim": {"colour": "#ff8fb855", "width": 1}},
                "events": {"click": "ripple", "hover": "none", "select": {"effect": "highlighter", "colour": "#ff8fb8"}},
                "transition": {"kind": "fade", "duration": 200},
            },
            "layout": {"rail": "top", "messages": "flat",
                       "rail_tiles": {"shape": "square", "radius": 12, "hover": "lift", "hover_amount": 2, "pill": True}},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "variants": {"dark": {"base": "yap", "colours": palette(True,
                rail="#0d081880", sidebar="#0d0818b3", chat="#0d081899", panel="#0d0818b3", raised="#1c1330f2",
                field="#1c1330", line="#ffffff1f", text="#fbf6ff", secondary="#e4d9f0", muted="#c0b3d1",
                faint="#8e809f", link="#8fe3ff", accent="#c23a74", **{"accent-solid": "#c23a74",
                "accent-hover": "#d44d88", "on-accent": "#ffffff", "sunken": "#0d0818cc", "menu": "#1c1330f2",
                "tooltip": "#0d0818", "on-tooltip": "#fbf6ff", "row-selected": "#2c1f42"},
                live="#5ee6a0", loud="#ffd27a")}},
        },
        sounds={
            "message": {"src": "pluck_001", "pitch": 1.1, "mix": [{"src": "synth:pop_soft", "level": 0.4}]},
            "mention": {"src": "synth:applied_sparkle", "pitch": 0.9},
            "join": {"src": "maximize_005", "pitch": 0.9}, "leave": {"src": "minimize_005", "pitch": 0.9},
            "mute": {"src": "switch_001", "pitch": 0.9}, "unmute": {"src": "switch_002", "pitch": 1.1},
            "deafen": {"src": "lowDown", "pitch": 1.1}, "undeafen": {"src": "highUp", "pitch": 1.1},
            "ring": {"src": "synth:ring_poly", "pitch": 0.9}, "ringback": {"src": "synth:ring_poly", "pitch": 0.9, "gain": 0.5},
            "hover": {"src": "tick_002", "gain": 0.2, "pitch": 1.2}, "press": {"src": "click_003", "pitch": 1.1, "gain": 0.5},
            "menu-open": {"src": "open_002", "pitch": 1.1}, "menu-close": {"src": "close_002", "pitch": 1.1},
            "popup-open": {"src": "maximize_003", "pitch": 1.1}, "popup-close": {"src": "minimize_003", "pitch": 1.1},
            "toggle-on": "toggle_001", "toggle-off": "toggle_002",
            "send": {"src": "phaseJump1", "pitch": 1.3, "gain": 0.45}, "reaction-add": {"src": "pepSound1", "pitch": 1.1},
            "theme-applied": {"src": "synth:applied_sparkle"},
        },
    ))

    T.append(dict(
        slug="tokyo-night", name="Tokyo Night Yap",
        description="The Tokyo Night colours by Enkia (the theme Ashtrath ported to BetterDiscord), rebuilt for YapFast: storm blue night, neon blue, magenta and green, code-editor calm.",
        upstream=dict(name="Tokyo Night", author="Enkia", url="https://github.com/tokyo-night/tokyo-night-vscode-theme",
                      file="tokyo-night", spdx="MIT"),
        fonts=["DMMono-Regular.ttf", "Figtree.ttf"],
        art=[], pv=[], icons="round",
        json={
            "shape": corners(6, composer=8, card=8, row=4),
            "type": fonts("Figtree.ttf", label_font="DMMono-Regular.ttf", labels={"letter_spacing": 0.6}),
            "motion": {"quick": 120, "popup": 160, "curve": "ease-out", "hover": "none", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "art": {"events": {"click": "ripple", "hover": "none", "select": {"effect": "highlighter", "colour": "#7aa2f7"}},
                    "transition": {"kind": "fade", "duration": 180}},
            "layout": {"messages": "flat",
                       "channel_rows": {"selected": {"underline": {"colour": "#7aa2f7", "width": 2, "offset": 2}}}},
            "chrome": {"labels": {"composer": "Message #{channel}"}, "time": "HH:MM"},
            "variants": {"dark": {"base": "yap",
                                  "content": {"names": {"palette": ["#7aa2f7", "#bb9af7", "#7dcfff", "#9ece6a", "#ff9e64"]}},
                                  "colours": palette(True,
                rail="#16161e", sidebar="#16161e", chat="#1a1b26", panel="#16161e", raised="#24283b",
                field="#1f2335", line="#292e42", text="#c0caf5", secondary="#a9b1d6", muted="#9099c0",
                faint="#565f89", link="#7dcfff", accent="#7aa2f7", **{"accent-solid": "#7aa2f7",
                "accent-hover": "#89b4fa", "on-accent": "#16161e", "sunken": "#13131a", "row-selected": "#283457",
                "selection": "#28345799", "tooltip": "#16161e", "on-tooltip": "#c0caf5"},
                live="#9ece6a", loud="#ff9e64")}},
        },
        sounds={
            "message": {"src": "synth:pop_soft", "pitch": 0.9, "mix": [{"src": "tick_002", "level": 0.4}]},
            "mention": {"src": "synth:fresh_msg", "pitch": 0.9},
            "join": {"src": "maximize_002", "pitch": 1.1}, "leave": {"src": "minimize_002", "pitch": 1.1},
            "mute": "switch_004", "unmute": "switch_005",
            "deafen": {"src": "drop_004", "pitch": 0.8}, "undeafen": {"src": "drop_004", "pitch": 1.1},
            "ring": {"src": "synth:ring_fresh", "pitch": 0.85}, "ringback": {"src": "synth:ring_fresh", "pitch": 0.85, "gain": 0.5},
            "hover": {"src": "tick_001", "gain": 0.18}, "press": {"src": "click_004", "pitch": 1.1, "gain": 0.45},
            "menu-open": {"src": "open_001", "pitch": 1.1}, "menu-close": {"src": "close_001", "pitch": 1.1},
            "popup-open": "maximize_004", "popup-close": "minimize_004",
            "toggle-on": {"src": "toggle_003", "pitch": 1.1}, "toggle-off": {"src": "toggle_004", "pitch": 1.1},
            "send": {"src": "synth:pop_soft", "pitch": 1.5, "gain": 0.5}, "reaction-add": {"src": "select_004", "pitch": 1.2},
            "theme-applied": {"src": "synth:ring_fresh", "pitch": 0.85, "trim": 1.3},
        },
    ))
    return T


def originals():
    T = []

    T.append(dict(
        slug="mono-press", name="Mono Press",
        description="Black ink on white paper and nothing else. Heavy newspaper headings, typewriter labels, hard rules and typewriter clacks for sounds. Light and dark.",
        fonts=["DMMono-Medium.ttf", "Figtree.ttf"],
        art=[], pv=[], pv_round=0,
        icons="square",
        json={
            "shape": {**corners(0, avatar=0, scroll=(0, 4, 6),
                                shadow={"blur": 0, "x": 3, "y": 3, "colour": "#80808080"}),
                      "outline_width": 2, "borders": {"divider": {"style": "dashed", "gap": 3}}},
            "type": fonts("Figtree.ttf", label_font="DMMono-Medium.ttf", heading_weight=900,
                          headings={"letter_spacing": -0.2}, labels={"letter_spacing": 1.5}, names={"weight": 800}),
            "motion": {"quick": 60, "popup": 80, "curve": "linear", "hover": "none", "press": "none",
                       "open": "fade", "close": "reverse"},
            "art": {"surfaces": {"chat": {"texture": "paper", "colour": "#808080", "opacity": 0.08},
                                 "sidebar": {"texture": "halftone", "colour": "#808080", "opacity": 0.08}},
                    "events": {"click": "none", "hover": "none", "select": {"effect": "highlighter", "colour": "#7f7f7f"}}},
            "layout": {"messages": "flat",
                       "channel_rows": {"selected": {"underline": {"colour": "#7f7f7f", "width": 2, "offset": 2}},
                                        "headers": {"case": "upper"}},
                       "rail_tiles": {"shape": "square", "radius": 0, "hover": "none"}},
            "chrome": {"labels": {"composer": "Write to #{channel}", "typing": "{name} is writing…"}, "time": "HH:MM"},
            "content": {"avatars": {"shape": {"rounded": 0}}},
            "variants": {
                "light": {"base": "one-light", "content": {"names": {"palette": ["#000000", "#333333", "#555555"]}},
                          "colours": palette(False,
                    rail="#ffffff", sidebar="#ffffff", chat="#ffffff", panel="#f2f2f2", raised="#ffffff",
                    field="#ffffff", line="#000000", text="#000000", secondary="#1a1a1a", muted="#404040",
                    faint="#6b6b6b", link="#000000", accent="#000000", **{"accent-solid": "#000000",
                    "accent-hover": "#262626", "on-accent": "#ffffff", "sunken": "#f2f2f2", "row-selected": "#000000",
                    "row-selected-text": "#ffffff", "selection": "#00000033", "tooltip": "#000000",
                    "on-tooltip": "#ffffff", "outline": "#000000", "outline-field": "#000000",
                    "button-default": "#ffffff", "button-default-hover": "#f2f2f2"}, live="#2b2b2b", loud="#000000")},
                "dark": {"base": "yap", "content": {"names": {"palette": ["#ffffff", "#cccccc", "#aaaaaa"]}},
                         "colours": palette(True,
                    rail="#000000", sidebar="#000000", chat="#000000", panel="#0d0d0d", raised="#000000",
                    field="#000000", line="#ffffff", text="#ffffff", secondary="#e6e6e6", muted="#bfbfbf",
                    faint="#949494", link="#ffffff", accent="#ffffff", **{"accent-solid": "#ffffff",
                    "accent-hover": "#d9d9d9", "on-accent": "#000000", "sunken": "#0d0d0d", "row-selected": "#ffffff",
                    "row-selected-text": "#000000", "selection": "#ffffff40", "tooltip": "#ffffff",
                    "on-tooltip": "#000000", "outline": "#ffffff", "outline-field": "#ffffff",
                    "button-default": "#000000", "button-default-hover": "#1a1a1a"}, live="#d9d9d9", loud="#ffffff")},
            },
        },
        sounds={
            "message": {"src": "click1", "mix": [{"src": "click2", "at": 0.06, "level": 0.7}]},
            "mention": {"src": "bookClose", "pitch": 1.1}, "join": {"src": "bookOpen", "pitch": 1.1},
            "leave": {"src": "bookClose", "pitch": 0.9},
            "mute": {"src": "metalClick", "pitch": 0.9}, "unmute": {"src": "metalLatch", "pitch": 0.9},
            "deafen": {"src": "bookFlip1", "pitch": 0.8}, "undeafen": {"src": "bookFlip2", "pitch": 1.1},
            "ring": "synth:ring_mono", "ringback": {"src": "synth:ring_mono", "gain": 0.5},
            "hover": {"src": "click3", "gain": 0.2}, "press": {"src": "click4", "gain": 0.5},
            "menu-open": {"src": "bookFlip1", "pitch": 1.2}, "menu-close": {"src": "bookFlip2", "pitch": 1.2},
            "popup-open": {"src": "click5", "pitch": 0.9}, "popup-close": {"src": "click5", "pitch": 0.7},
            "toggle-on": {"src": "switch20", "pitch": 0.9}, "toggle-off": {"src": "switch21", "pitch": 0.9},
            "send": {"src": "metalLatch", "pitch": 1.2, "gain": 0.6}, "reaction-add": {"src": "click1", "pitch": 1.3},
            "theme-applied": {"src": "synth:ring_mono", "trim": 1.4},
        },
    ))

    T.append(dict(
        slug="soft-aluminium", name="Soft Aluminium",
        description="A tidy desktop look: frosted panels over a sunset-dune wallpaper, blue message bubbles, soft shadows, springy motion and gentle marimba chimes. Light and dark.",
        fonts=["Figtree.ttf"],
        art=[("art/dunes.jpg", art_dunes)],
        pv=[("art/dunes.jpg", "window", {})],
        icons="thin",
        json={
            "shape": {**corners(7, composer=18, card=12, row=6, shadow={"blur": 30, "y": 10, "colour": "#00000026"}),
                      "toggle": {"radius": 999}, "actions": {"radius": 8}, "tooltip": {"radius": 6}},
            "type": fonts("Figtree.ttf", labels={"letter_spacing": 0.2}),
            "spacing": {"message_group_gap": 10},
            "motion": {"quick": 180, "popup": 240, "curve": "spring", "hover": "none", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {"window": [{"image": "art/dunes.jpg", "fit": "cover"}]},
                "glass": {"surfaces": ["menu", "dialog", "popout", "picker"], "blur": 30, "opacity": 0.75,
                          "highlight": "#ffffff55", "rim": {"colour": "#ffffff66", "width": 1}},
                "events": {"click": "none", "hover": "none", "select": {"effect": "highlighter", "colour": "#0a63d6"}},
                "transition": {"kind": "fade", "duration": 240},
            },
            "layout": {"messages": "bubbles",
                       "bubbles": {"max_width": 68, "radius": 18,
                                   "own": {"ground": "linear(180deg, #0b6fe0, #0056c2)"}, "own_text": "#ffffff"},
                       "rail_tiles": {"shape": "square", "radius": 12, "hover": "lift", "hover_amount": 2}},
            "chrome": {"labels": {"composer": "Message #{channel}", "typing": "{name} is typing…"}},
            "variants": {
                "light": {"base": "one-light", "colours": palette(False,
                    rail="#f5f5f7b3", sidebar="#f5f5f7c7", chat="#ffffffeb", panel="#f5f5f7c7", raised="#ffffff",
                    field="#ffffff", line="#0000001a", text="#1d1d1f", secondary="#3a3a3c", muted="#5e5e63",
                    faint="#8e8e93", link="#0060c7", accent="#0a63d6", **{"accent-solid": "#0a63d6",
                    "accent-hover": "#1a73e8", "on-accent": "#ffffff", "sunken": "#ececee", "row-selected": "#0a63d6",
                    "row-selected-text": "#ffffff", "tooltip": "#1d1d1f", "on-tooltip": "#ffffff"},
                    live="#28a745", loud="#e08600")},
                "dark": {"base": "yap", "colours": palette(True,
                    rail="#1c1c1eb3", sidebar="#1c1c1ec7", chat="#1c1c1eeb", panel="#2c2c2ec7", raised="#2c2c2e",
                    field="#2c2c2e", line="#ffffff1a", text="#f5f5f7", secondary="#d1d1d6", muted="#aeaeb2",
                    faint="#7c7c80", link="#5eaaff", accent="#0a63d6", **{"accent-solid": "#0a63d6",
                    "accent-hover": "#1a73e8", "on-accent": "#ffffff", "sunken": "#161618", "row-selected": "#0a63d6",
                    "row-selected-text": "#ffffff", "tooltip": "#3a3a3c", "on-tooltip": "#f5f5f7"},
                    live="#32d74b", loud="#ff9f0a")},
            },
        },
        sounds={
            "message": {"src": "synth:ring_mac", "trim": 0.45, "gain": 0.7},
            "mention": {"src": "synth:msg_nudge", "pitch": 1.1},
            "join": {"src": "synth:pop_soft", "mix": [{"src": "synth:pop_soft", "at": 0.07, "level": 0.8}]},
            "leave": {"src": "synth:pop_soft", "pitch": 0.8, "reverse": True},
            "mute": {"src": "toggle_001", "pitch": 0.9}, "unmute": {"src": "toggle_002", "pitch": 1.1},
            "deafen": {"src": "synth:pop_soft", "pitch": 0.6}, "undeafen": {"src": "synth:pop_soft", "pitch": 1.4},
            "ring": "synth:ring_mac", "ringback": {"src": "synth:ring_mac", "gain": 0.5},
            "hover": {"src": "synth:pop_soft", "pitch": 2.2, "gain": 0.12}, "press": {"src": "synth:pop_soft", "pitch": 1.7, "gain": 0.4},
            "menu-open": {"src": "synth:pop_soft", "pitch": 1.5, "gain": 0.5}, "menu-close": {"src": "synth:pop_soft", "pitch": 1.1, "gain": 0.5},
            "popup-open": {"src": "maximize_007", "pitch": 1.1}, "popup-close": {"src": "minimize_007", "pitch": 1.1},
            "toggle-on": {"src": "synth:pop_soft", "pitch": 1.4}, "toggle-off": "synth:pop_soft",
            "send": {"src": "synth:pop_soft", "pitch": 1.8, "gain": 0.6},
            "reaction-add": {"src": "synth:msg_nudge", "pitch": 1.5, "trim": 0.4},
            "theme-applied": {"src": "synth:ring_mac", "trim": 1.4},
        },
    ))

    T.append(dict(
        slug="fresh-yap", name="Fresh Yap",
        description="Clean, modern and dark, with a slowly shifting violet, pink and cyan gradient behind the chat, rounded everything, glass menus and soft synth blips.",
        fonts=["Figtree.ttf"],
        art=[("art/mesh.jpg", art_mesh_sheet)],
        pv=[("art/mesh.jpg", "chat", {"crop": (4, 4), "alpha": 0.4})],
        icons="round",
        json={
            "shape": {**corners(10, composer=16, card=14, shadow={"blur": 28, "y": 8, "colour": "#6f4cff33"}),
                      "toggle": {"radius": 999}, "actions": {"radius": 12}},
            "type": fonts("Figtree.ttf", heading_weight=800, labels={"letter_spacing": 0.4}, names={"weight": 700}),
            "motion": {"quick": 160, "popup": 210, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {"chat": [{"image": "art/mesh.jpg", "fit": "cover", "opacity": 0.35,
                                       "frames": {"count": 16, "columns": 4, "period": 16000}}],
                             "rail": {"texture": "noise", "colour": "#6f4cff", "opacity": 0.05}},
                "glass": {"surfaces": ["menu", "popout", "picker", "dialog"], "blur": 22, "opacity": 0.8,
                          "highlight": "#ffffff22", "rim": {"colour": "#6f4cff55", "width": 1}},
                "text": {"headings": {"glow": {"colour": "#6f4cff44", "size": 2}}},
                "particles": [
                    {"preset": "sparkles", "on": "message.sent", "colours": ["#8f73ff", "#ff4fd8", "#21d4fd"],
                     "count": 12, "from": "send-button", "z": "over"},
                    {"preset": "sparkles", "on": "theme.applied", "colours": ["#8f73ff", "#ff4fd8", "#21d4fd"],
                     "count": 26, "from": "apply-button", "z": "over"},
                ],
                "events": {"click": "ripple", "hover": "gloss",
                           "select": {"effect": "highlighter", "colour": "#8f73ff"}, "reaction": "stamp"},
                "transition": {"kind": "fade", "duration": 220},
            },
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "square", "radius": 14, "hover": "lift", "hover_amount": 3, "pill": True}},
            "chrome": {"labels": {"composer": "Say something in #{channel}", "typing": "{name} is typing…"}},
            "content": {"avatars": {"ring": {"colour": "#8f73ff", "width": 2}}},
            "variants": {"dark": {"base": "yap",
                                  "content": {"names": {"palette": ["#a993ff", "#ff7fe2", "#5fe3ff", "#ffd36a"]}},
                                  "colours": palette(True,
                rail="#0b0a14", sidebar="#100e1c", chat="#121020", panel="#0e0c19", raised="#1b1830",
                field="#1d1a33", line="#2a2645", text="#f4f2ff", secondary="#d4cfee", muted="#a9a3c9",
                faint="#6f6a92", link="#8fd8ff", accent="linear(90deg, #6440f0, #b02a98)",
                **{"accent-solid": "#6440f0", "accent-hover": "#7254f5", "on-accent": "#ffffff", "sunken": "#0a0912"},
                live="#4ef0a8", loud="#ffd36a")}},
        },
        sounds={
            "message": "synth:fresh_msg",
            "mention": {"src": "synth:fresh_msg", "pitch": 1.25, "mix": [{"src": "synth:fresh_msg", "at": 0.18, "level": 0.8}]},
            "join": {"src": "synth:ring_fresh", "trim": 0.5}, "leave": {"src": "synth:ring_fresh", "trim": 0.5, "reverse": True},
            "mute": {"src": "synth:pop_soft", "pitch": 0.75}, "unmute": {"src": "synth:pop_soft", "pitch": 1.25},
            "deafen": {"src": "phaserDown2", "pitch": 1.2, "gain": 0.6}, "undeafen": {"src": "phaserUp3", "pitch": 1.2, "gain": 0.6},
            "stream-start": "phaserUp6", "stream-stop": "phaserDown3",
            "ring": "synth:ring_fresh", "ringback": {"src": "synth:ring_fresh", "gain": 0.5},
            "hover": {"src": "synth:pop_soft", "pitch": 2.4, "gain": 0.12}, "press": {"src": "synth:pop_soft", "pitch": 1.8, "gain": 0.4},
            "menu-open": {"src": "synth:fresh_msg", "pitch": 1.5, "trim": 0.15, "gain": 0.5},
            "menu-close": {"src": "synth:fresh_msg", "pitch": 1.2, "trim": 0.15, "gain": 0.5},
            "popup-open": {"src": "maximize_004", "pitch": 1.2}, "popup-close": {"src": "minimize_004", "pitch": 1.2},
            "toggle-on": {"src": "pluck_001", "pitch": 1.5}, "toggle-off": {"src": "pluck_002", "pitch": 1.3},
            "send": {"src": "phaseJump1", "pitch": 1.2, "gain": 0.5}, "reaction-add": {"src": "pepSound3", "pitch": 1.2},
            "theme-applied": {"src": "synth:ring_fresh", "trim": 1.4},
        },
    ))

    T.append(dict(
        slug="skin-deck", name="Skin Deck",
        description="A 2001 media-player skin as a chat client: brushed-metal panels, green LCD text, a bouncing spectrum analyser under the chat and a chiptune ring with a kick drum.",
        fonts=["DMMono-Regular.ttf", "DMMono-Medium.ttf"],
        art=[("art/brushed.png", art_brushed), ("art/spectrum.png", art_spectrum_sheet)],
        pv=[("art/brushed.png", "rail", {"tile": True}), ("art/brushed.png", "sidebar", {"tile": True, "alpha": 0.55}),
            ("art/spectrum.png", "chat-bottom", {"crop": (4, 2), "alpha": 0.5})],
        pv_round=2,
        icons="square",
        json={
            "shape": {**corners(2, card=3, avatar=4, row=2, scroll=(0, 6, 8),
                                shadow={"blur": 0, "x": 2, "y": 2, "colour": "#000000"}),
                      "button": {"radius": 2, "border": 1, "border_colour": "#5c6168"}},
            "type": fonts("DMMono-Regular.ttf", "DMMono-Medium.ttf", heading_weight=500,
                          headings={"letter_spacing": 1.5}, labels={"letter_spacing": 1.5}),
            "spacing": {"density": "compact"},
            "motion": {"quick": 70, "popup": 100, "curve": "linear", "hover": "none", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "art": {
                "surfaces": {
                    "rail": [{"image": "art/brushed.png", "fit": "tile", "opacity": 1}],
                    "sidebar": [{"image": "art/brushed.png", "fit": "tile", "opacity": 0.55}],
                    "chat": [{"image": "art/spectrum.png", "fit": "contain", "position": "bottom", "opacity": 0.5,
                              "size": [640, 140], "frames": {"count": 8, "columns": 4, "period": 900}}],
                },
                "overlays": [{"kind": "lcd", "opacity": 0.05, "on": "chat"}],
                "text": {"names": {"glow": {"colour": "#7dff6a44", "size": 2}},
                         "headings": {"glow": {"colour": "#7dff6a55", "size": 3}}},
                "events": {"click": "none", "hover": "none", "select": {"effect": "highlighter", "colour": "#3fdc2b"}},
                "transition": {"kind": "dissolve", "duration": 120},
            },
            "layout": {"messages": "flat", "rail_tiles": {"shape": "square", "radius": 2, "hover": "none"}},
            "chrome": {"labels": {"composer": "▶ #{channel}", "typing": "{name} ··· buffering"},
                       "status": {"text": "♪ {channel} · 128kbps · 44kHz · stereo · {typing}", "position": "below"},
                       "time": "HH:MM"},
            "content": {"avatars": {"shape": {"rounded": 4}}},
            "variants": {"dark": {"base": "graphite",
                                  "content": {"names": {"palette": ["#7dff6a", "#e8e83a", "#5fd7ff", "#ff9e4a"]}},
                                  "colours": palette(True,
                rail="#1c1e21", sidebar="#202327", chat="#0a0d0a", panel="#16181b", raised="#2a2e33",
                field="#0f130f", line="#3a3f45", text="#c8f7bf", secondary="#a8d9a0", muted="#86b07f",
                faint="#5b7356", link="#9dff5c", accent="#3fdc2b", **{"accent-solid": "#3fdc2b",
                "accent-hover": "#62f04f", "on-accent": "#041a00", "sunken": "#121416", "row-selected": "#2a2e33",
                "tooltip": "#0a0d0a", "on-tooltip": "#7dff6a", "outline-field": "#4a5058"},
                live="#3fdc2b", loud="#ff9e4a")}},
        },
        sounds={
            "message": {"src": "tone1", "pitch": 1.2, "mix": [{"src": "switch_006", "level": 0.5}]},
            "mention": {"src": "zapThreeToneUp", "pitch": 1.1},
            "join": {"src": "powerUp2", "pitch": 0.9}, "leave": {"src": "powerUp2", "pitch": 0.9, "reverse": True},
            "mute": "switch3", "unmute": "switch4",
            "deafen": {"src": "laserRetro_000", "pitch": 0.6, "gain": 0.5}, "undeafen": {"src": "laserRetro_001", "pitch": 0.9, "gain": 0.5},
            "stream-start": "phaserUp6", "stream-stop": "phaserDown3",
            "ring": "synth:ring_amp", "ringback": {"src": "synth:ring_amp", "gain": 0.5},
            "hover": {"src": "switch_007", "gain": 0.15, "pitch": 1.4}, "press": {"src": "switch_006", "gain": 0.5},
            "menu-open": "switch7", "menu-close": "switch8",
            "popup-open": {"src": "maximize_001", "pitch": 0.9}, "popup-close": {"src": "minimize_001", "pitch": 0.9},
            "toggle-on": "switch12", "toggle-off": "switch13",
            "send": {"src": "laserSmall_002", "pitch": 1.1, "gain": 0.45}, "reaction-add": "zap1",
            "theme-applied": {"src": "synth:ring_amp", "trim": 1.4},
        },
    ))

    T.append(dict(
        slug="green-room", name="Green Room",
        description="A music-app look for chat, in the spirit of CapnKitten's Spotify Discord: black and near-black cards, a bright green accent, pill buttons, a round message bar and its own bold icons.",
        fonts=["Figtree.ttf"],
        art=[], pv=[], icons="bold",
        json={
            "shape": {**corners(8, composer=27, card=8, row=6, shadow={"blur": 24, "y": 8, "colour": "#00000080"}),
                      "button": {"radius": 18}, "chip": {"radius": 999}, "toggle": {"radius": 999},
                      "menu": {"radius": 6}, "popout": {"radius": 10}},
            "type": fonts("Figtree.ttf", heading_weight=800, names={"weight": 700}),
            "spacing": {"message_group_gap": 14},
            "motion": {"quick": 140, "popup": 180, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {"events": {"click": "ripple", "hover": "none", "select": {"effect": "highlighter", "colour": "#1db954"}},
                    "transition": {"kind": "fade", "duration": 200}},
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "square", "radius": 8, "hover": "lift", "hover_amount": 2, "pill": True},
                       "channel_rows": {"selected": {"underline": {"colour": "#1db954", "width": 2, "offset": 2}}}},
            "chrome": {"labels": {"composer": "Message #{channel}", "typing": "{name} is typing…"},
                       "status": {"text": "♫ {channel} · {typing}", "position": "below"}},
            "variants": {"dark": {"base": "yap",
                                  "content": {"names": {"palette": ["#1ed760", "#ffffff", "#b3b3b3", "#f59b23"]}},
                                  "colours": palette(True,
                rail="#000000", sidebar="#121212", chat="#121212", panel="#000000", raised="#282828",
                field="#242424", line="#2a2a2a", text="#ffffff", secondary="#e0e0e0", muted="#b3b3b3",
                faint="#7a7a7a", link="#1ed760", accent="#1db954", **{"accent-solid": "#1db954",
                "accent-hover": "#1ed760", "on-accent": "#000000", "sunken": "#0a0a0a", "row-selected": "#2a2a2a",
                "menu": "#282828", "tooltip": "#282828", "on-tooltip": "#ffffff"}, live="#1ed760", loud="#f59b23")}},
        },
        sounds={
            "message": {"src": "pluck_002", "pitch": 1.2, "mix": [{"src": "synth:pop_soft", "at": 0.02, "level": 0.5}]},
            "mention": {"src": "synth:ring_fresh", "trim": 0.45},
            "join": {"src": "pluck_001", "mix": [{"src": "pluck_001", "at": 0.09, "level": 0.8}]},
            "leave": {"src": "pluck_002", "pitch": 0.8},
            "mute": {"src": "toggle_001", "pitch": 0.8}, "unmute": {"src": "toggle_002", "pitch": 1.0},
            "deafen": {"src": "synth:pop_soft", "pitch": 0.6}, "undeafen": {"src": "synth:pop_soft", "pitch": 1.3},
            "ring": {"src": "synth:ring_fresh", "pitch": 1.1}, "ringback": {"src": "synth:ring_fresh", "pitch": 1.1, "gain": 0.5},
            "hover": {"src": "synth:pop_soft", "pitch": 2.2, "gain": 0.12}, "press": {"src": "synth:pop_soft", "pitch": 1.6, "gain": 0.45},
            "menu-open": {"src": "pluck_001", "pitch": 1.5, "gain": 0.5}, "menu-close": {"src": "pluck_002", "pitch": 1.4, "gain": 0.5},
            "popup-open": "maximize_007", "popup-close": "minimize_007",
            "toggle-on": {"src": "pluck_001", "pitch": 1.7}, "toggle-off": {"src": "pluck_002", "pitch": 1.4},
            "send": {"src": "synth:pop_soft", "pitch": 1.7, "gain": 0.55}, "reaction-add": {"src": "pepSound2", "pitch": 1.1},
            "theme-applied": {"src": "synth:ring_fresh", "pitch": 1.1, "trim": 1.4},
        },
    ))

    T.append(dict(
        slug="neon-drive", name="Neon Drive",
        description="Synthwave at 2am: a striped sun sinks behind a magenta grid that keeps rolling towards you under the chat, chrome-pink headings and an arpeggiated ring.",
        fonts=["Figtree.ttf"],
        art=[("art/grid.jpg", art_grid_sheet)],
        pv=[("art/grid.jpg", "chat", {"crop": (4, 3), "alpha": 0.45})], icons="round",
        json={
            "shape": corners(6, composer=10, card=8, row=4, shadow={"blur": 24, "y": 0, "colour": "#ff4fd833"}),
            "type": fonts("Figtree.ttf", heading_weight=900, headings={"letter_spacing": 1.2}, labels={"letter_spacing": 1.5}),
            "motion": {"quick": 120, "popup": 170, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {"chat": [{"image": "art/grid.jpg", "fit": "cover", "position": "bottom", "opacity": 0.4,
                                       "frames": {"count": 12, "columns": 4, "period": 2400}}]},
                "overlays": [{"kind": "scanlines", "size": 3, "opacity": 0.04, "on": "chat"}],
                "text": {"headings": {"glow": {"colour": "#ff4fd866", "size": 3}},
                         "names": {"glow": {"colour": "#4fe3ff44", "size": 2}}},
                "particles": [{"preset": "sparkles", "on": "message.sent", "colours": ["#ff4fd8", "#4fe3ff", "#ffe066"],
                               "count": 12, "from": "send-button", "z": "over"}],
                "events": {"click": "ripple", "hover": "gloss", "select": {"effect": "highlighter", "colour": "#ff4fd8"}},
                "transition": {"kind": "dissolve", "duration": 200},
            },
            "layout": {"messages": "flat",
                       "channel_rows": {"selected": {"underline": {"colour": "#ff4fd8", "width": 2, "offset": 2}},
                                        "headers": {"case": "upper"}}},
            "chrome": {"labels": {"composer": "Transmit to #{channel}", "typing": "{name} is typing…"}},
            "variants": {"dark": {"base": "yap",
                                  "content": {"names": {"palette": ["#ff4fd8", "#4fe3ff", "#ffe066", "#b18cff"]}},
                                  "colours": palette(True,
                rail="#0b0218", sidebar="#120428", chat="#140630", panel="#0e0320", raised="#22093f",
                field="#1e0838", line="#33105a", text="#fdf0ff", secondary="#e8cdf5", muted="#c4a3d9",
                faint="#8a6aa3", link="#4fe3ff", accent="linear(90deg, #c2189a, #6a2bd9)",
                **{"accent-solid": "#c2189a", "accent-hover": "#d62aae", "on-accent": "#ffffff", "sunken": "#08010f",
                   "row-selected": "#2c0d52"}, live="#4fffb0", loud="#ffe066")}},
        },
        sounds={
            "message": {"src": "synth:fresh_msg", "pitch": 0.8, "mix": [{"src": "laserSmall_002", "at": 0.0, "level": 0.25}]},
            "mention": {"src": "zapThreeToneUp"},
            "join": "phaserUp3", "leave": "phaserDown2",
            "mute": {"src": "laserRetro_000", "pitch": 1.1, "gain": 0.5}, "unmute": {"src": "laserRetro_001", "pitch": 1.2, "gain": 0.5},
            "deafen": "lowDown", "undeafen": "highUp",
            "stream-start": "phaserUp6", "stream-stop": "phaserDown3",
            "ring": {"src": "synth:ring_amp", "pitch": 0.9}, "ringback": {"src": "synth:ring_amp", "pitch": 0.9, "gain": 0.5},
            "hover": {"src": "synth:beep_tui", "pitch": 0.7, "gain": 0.12}, "press": {"src": "laserSmall_002", "pitch": 1.5, "gain": 0.35},
            "menu-open": {"src": "phaserUp3", "pitch": 1.6, "gain": 0.4}, "menu-close": {"src": "phaserDown2", "pitch": 1.6, "gain": 0.4},
            "popup-open": "zapTwoTone", "popup-close": "zapTwoTone2",
            "toggle-on": {"src": "laserRetro_001", "pitch": 1.5, "gain": 0.4}, "toggle-off": {"src": "laserRetro_000", "pitch": 1.3, "gain": 0.4},
            "send": {"src": "phaseJump1", "gain": 0.5}, "reaction-add": "zap1",
            "theme-applied": {"src": "synth:ring_amp", "pitch": 0.9, "trim": 1.4},
        },
    ))
    return T


# ----------------------------------------------------------------- preview

def preview(folder: Path, t: dict, variant: dict):
    """A little illustration of the window in the theme's colours (not a screenshot)."""
    c = variant["colours"]

    def col(name, fallback="#808080"):
        v = c.get(name, fallback)
        if v.startswith("linear"):
            v = v.split(",")[1].strip()
        return hexrgb(v[:7])

    W, H = 1280, 720
    img = Image.new("RGB", (W, H), col("chat"))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 72, H], fill=col("rail"))
    d.rectangle([72, 0, 312, H], fill=col("sidebar"))
    d.rectangle([1040, 0, W, H], fill=col("members", c.get("chat")))
    # backgrounds from the theme's own art, if any
    arts = {Path(a).name: folder / a for a, _ in t["art"]}
    for name, box in (("smear.png", (72, 0, 312, H)), ("checker.png", (72, 0, 312, H)),
                      ("zebra.png", (0, 0, 72, H)), ("sky.png", (0, 0, 72, H)), ("aero.png", (72, 0, 312, H))):
        if name in arts and arts[name].exists():
            pic = Image.open(arts[name]).convert("RGBA")
            w, h = box[2] - box[0], box[3] - box[1]
            if name in ("checker.png", "zebra.png"):
                tile = Image.new("RGBA", (w, h))
                for yy in range(0, h, pic.height):
                    for xx in range(0, w, pic.width):
                        tile.paste(pic, (xx, yy))
                pic = tile
            else:
                pic = pic.resize((w, h))
            img.paste(pic, box[:2], pic)
    for name, box in (("caustics.jpg", (312, 0, 1040, H)), ("sky.png", (312, 0, 1040, H)), ("sparkles.png", (312, 0, 1040, H)),
                      ("rain.png", (312, 0, 1040, H)), ("vhs.png", (312, 0, 1040, H)), ("clouds.png", (312, 0, 1040, H))):
        if name in arts and arts[name].exists() and not (name == "sky.png" and t["slug"] == "aqua-disc"):
            pic = Image.open(arts[name]).convert("RGBA")
            if name in ("caustics.jpg", "sparkles.png", "rain.png", "vhs.png"):
                pic = pic.crop((0, 0, pic.width // 4, pic.height // 3 if name == "caustics.jpg" else pic.height // 2))
            w, h = box[2] - box[0], box[3] - box[1]
            if name == "clouds.png":
                tile = Image.new("RGBA", (w, h))
                for yy in range(0, h, pic.height):
                    for xx in range(0, w, pic.width):
                        tile.paste(pic, (xx, yy))
                pic = tile
            else:
                pic = pic.resize((w, h))
            img.paste(pic, box[:2], pic)
    if (folder / "art/header.png").exists() or (folder / "art/titlebar.png").exists():
        p = folder / ("art/header.png" if (folder / "art/header.png").exists() else "art/titlebar.png")
        hb = Image.open(p).convert("RGB").resize((1040 - 312, 48))
        img.paste(hb, (312, 0))
    # rail tiles
    for i in range(7):
        y = 16 + i * 62
        d.rounded_rectangle([12, y, 60, y + 48], 24 if t["slug"] in ("old-blurple", "glitter-pager", "cloud-call", "aqua-disc") else 6,
                            fill=col("accent") if i == 0 else col("raised"))
    # channels
    for i in range(12):
        y = 64 + i * 36
        if i == 2:
            d.rounded_rectangle([84, y - 6, 300, y + 22], 6, fill=col("raised"))
        d.rounded_rectangle([100, y + 4, 100 + 60 + (i * 37) % 110, y + 14], 5,
                            fill=col("text") if i == 2 else col("muted"))
    # messages
    y = 90
    for i in range(6):
        d.ellipse([340, y, 380, y + 40], fill=col("avatar", c.get("faint")))
        d.rounded_rectangle([396, y + 2, 396 + 90 + (i * 23) % 60, y + 14], 5, fill=col("accent") if i % 2 else col("link"))
        for k in range(1 + i % 3):
            d.rounded_rectangle([396, y + 24 + k * 20, 396 + 240 + ((i + k) * 97) % 330, y + 34 + k * 20], 5,
                                fill=col("text"))
        y += 60 + (i % 3) * 20
    d.rounded_rectangle([336, H - 76, 1016, H - 24], 12, fill=col("composer", c.get("field")))
    d.rounded_rectangle([356, H - 56, 600, H - 44], 5, fill=col("muted"))
    for i in range(10):
        yy = 40 + i * 44
        d.ellipse([1056, yy, 1088, yy + 32], fill=col("faint"))
        d.rounded_rectangle([1100, yy + 10, 1100 + 60 + (i * 31) % 70, yy + 22], 5, fill=col("secondary"))
    img.save(folder / "preview.png", optimize=True)


def preview2(folder: Path, t: dict, variant: dict):
    """Same idea as preview(), but understands see-through colours and the
    theme's own list of pictures (t["pv"]: path, region, options)."""
    c = variant["colours"]

    def col(name, fallback=None):
        v = c.get(name) or fallback or "#808080"
        if v.startswith("linear"):
            v = v.split(",")[1].strip()
        return hexrgb(v[:7]) + ((int(v[7:9], 16),) if len(v) >= 9 else (255,))

    W, H = 1280, 720
    top = t["json"].get("layout", {}).get("rail") == "top"
    if top:
        regions = {"window": (0, 0, W, H), "rail": (0, 0, W, 64), "sidebar": (0, 64, 240, H),
                   "chat": (240, 64, 1040, H), "members": (1040, 64, W, H)}
    else:
        regions = {"window": (0, 0, W, H), "rail": (0, 0, 72, H), "sidebar": (72, 0, 312, H),
                   "chat": (312, 0, 1040, H), "members": (1040, 0, W, H)}
    cx0, cy0, cx1, _ = regions["chat"]
    regions["chat-bottom"] = (cx0, H - 200, cx1, H - 90)
    img = Image.new("RGBA", (W, H), col("chat")[:3] + (255,))

    def art(rel, region, opt):
        pic = Image.open(folder / rel).convert("RGBA")
        if "crop" in opt:
            pic = pic.crop((0, 0, pic.width // opt["crop"][0], pic.height // opt["crop"][1]))
        x0, y0, x1, y1 = regions[region]
        w, h = x1 - x0, y1 - y0
        if opt.get("tile"):
            tile = Image.new("RGBA", (w, h))
            for yy in range(0, h, pic.height):
                for xx in range(0, w, pic.width):
                    tile.paste(pic, (xx, yy))
            pic = tile
        else:
            pic = pic.resize((w, h))
        if "alpha" in opt:
            pic.putalpha(pic.getchannel("A").point(lambda v: int(v * opt["alpha"])))
        img.alpha_composite(pic, (x0, y0))

    for rel, region, opt in t["pv"]:
        if region == "window":
            art(rel, region, opt)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for name in ("rail", "sidebar", "chat"):
        d.rectangle(regions[name], fill=col(name))
    d.rectangle(regions["members"], fill=col("members", c.get("panel")))
    img.alpha_composite(lay)
    for rel, region, opt in t["pv"]:
        if region != "window":
            art(rel, region, opt)

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    r = t.get("pv_round", 12)
    rx0, ry0, _, _ = regions["rail"]
    for i in range(7):
        if top:
            x, y = 16 + i * 62, 8
        else:
            x, y = 12, 16 + i * 62
        d.rounded_rectangle([x, y, x + 48, y + 48], min(r, 24), fill=col("accent") if i == 0 else col("raised"))
    sx0, sy0, sx1, _ = regions["sidebar"]
    for i in range(12):
        y = sy0 + 24 + i * 36
        if i == 2:
            d.rounded_rectangle([sx0 + 12, y - 6, sx1 - 12, y + 22], min(r, 8), fill=col("row-selected", c.get("raised")))
        d.rounded_rectangle([sx0 + 28, y + 4, sx0 + 88 + (i * 37) % 110, y + 14], 5,
                            fill=col("row-selected-text", c.get("text")) if i == 2 else col("muted"))
    y = cy0 + 40
    for i in range(6):
        d.ellipse([cx0 + 28, y, cx0 + 68, y + 40], fill=col("avatar", c.get("faint")))
        d.rounded_rectangle([cx0 + 84, y + 2, cx0 + 174 + (i * 23) % 60, y + 14], 5,
                            fill=col("accent-text", c.get("link")) if i % 2 else col("link"))
        for k in range(1 + i % 3):
            d.rounded_rectangle([cx0 + 84, y + 24 + k * 20, cx0 + 324 + ((i + k) * 97) % 330, y + 34 + k * 20], 5,
                                fill=col("text"))
        y += 60 + (i % 3) * 20
    d.rounded_rectangle([cx0 + 24, H - 76, cx1 - 24, H - 24], min(r * 2, 26), fill=col("composer", c.get("field")))
    d.rounded_rectangle([cx0 + 44, H - 56, cx0 + 288, H - 44], 5, fill=col("muted"))
    mx0, my0, _, _ = regions["members"]
    for i in range(10):
        yy = my0 + 40 + i * 44
        d.ellipse([mx0 + 16, yy, mx0 + 48, yy + 32], fill=col("faint"))
        d.rounded_rectangle([mx0 + 60, yy + 10, mx0 + 120 + (i * 31) % 70, yy + 22], 5, fill=col("secondary"))
    img.alpha_composite(lay)
    img.convert("RGB").save(folder / "preview.png", optimize=True)


# ----------------------------------------------------------------- main

TOOLS = Path(__file__).resolve().parent
LICENSE_THEME = """The theme files in this folder (theme.json, the pictures in art/ and the
icons in icons/) are under the MIT licence, see LICENSE in the repository root.

Sounds in sounds/ are either made by tools/build.py (synthesised, MIT) or
edited from Kenney's audio packs (www.kenney.nl), which are CC0 1.0:
https://creativecommons.org/publicdomain/zero/1.0/
"""
FONT_LICENCES = {"DMMono": "DMMono-OFL.txt", "Figtree": "Figtree-OFL.txt"}


def theme_license(t):
    parts = []
    up = t.get("upstream")
    if up:
        parts.append(f"This theme rebuilds {up['name']} by {up['author']}\n({up['url']})\n"
                     "for YapFast. Its colours and general look were carried over by hand into\n"
                     "YapFast's theme format; no code, pictures or icons from the original are\n"
                     f"included. The original's licence ({up['spdx']}) is reproduced at the end.\n")
    parts.append(LICENSE_THEME)
    families = sorted({f.split("-")[0].split(".")[0] for f in t.get("fonts", [])})
    for fam in families:
        parts.append(f"The {fam} font files in fonts/ are under the SIL Open Font License 1.1:\n\n"
                     + (TOOLS / "fonts" / FONT_LICENCES[fam]).read_text(encoding="utf-8"))
    if up:
        parts.append("-" * 72 + f"\n{up['name']} licence:\n\n"
                     + (TOOLS / "upstream" / f"{up['file']}.LICENSE.txt").read_text(encoding="utf-8"))
    return "\n".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kenney", required=True, type=Path)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--only", help="comma-separated slugs")
    args = ap.parse_args()
    only = set(args.only.split(",")) if args.only else None
    lib = Sounds(args.kenney)
    for t in themes():
        if only and t["slug"] not in only:
            continue
        folder = OUT / t["slug"]
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        for rel, fn in t["art"]:
            if rel.endswith("caustics.jpg"):
                png = folder / "art/caustics.png"
                art_caustics_sheet(png)
                Image.open(png).convert("RGB").save(folder / rel, quality=88)
                png.unlink()
            else:
                fn(folder / rel)
        manifest = base_manifest(t, args.owner)
        manifest["version"] = t.get("version", "1.0.0")
        if t.get("upstream"):
            manifest["authors"] = [args.owner, t["upstream"]["author"]]
        if t.get("fonts"):
            manifest["license"] += " AND OFL-1.1"
            (folder / "fonts").mkdir()
            for f in t["fonts"]:
                shutil.copy(TOOLS / "fonts" / f, folder / "fonts" / f)
        manifest.update(t["json"])
        if t.get("icons"):
            manifest["icons"] = write_icons(folder, t["icons"])
        sounds = {}
        (folder / "sounds").mkdir()
        for slot, spec in t["sounds"].items():
            x = render_sound(lib, spec, slot)
            name = f"sounds/{slot}.ogg"
            sf.write(folder / name, x.astype(np.float32), SR, format="OGG", subtype="VORBIS")
            interface = slot not in APP and slot not in ("ring", "ringback")
            sounds[slot] = {"file": name, "volume": 0.6} if slot == "hover" else name
        manifest["sounds"] = sounds
        # keep the manifest in a stable, readable order
        order = ["theme_api", "id", "name", "version", "description", "authors", "license", "source", "preview",
                 "shape", "type", "spacing", "motion", "animations", "effects", "art", "sounds", "icons", "layout",
                 "content", "chrome", "variants"]
        manifest = {k: manifest[k] for k in order if k in manifest}
        (folder / "theme.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (folder / "LICENSE").write_text(theme_license(t), encoding="utf-8")
        variant = next(iter(manifest["variants"].values()))
        (preview2 if "pv" in t else preview)(folder, t, variant)
        print("built", t["slug"])


if __name__ == "__main__":
    main()
