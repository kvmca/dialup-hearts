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
    Image.fromarray(arr, mode).save(path, optimize=True)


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


def art_sparkle_sheet(path, frames=8, cols=4, fw=400, fh=300):
    """Twinkling four-point stars; each star breathes on its own phase."""
    sheet = np.zeros((fh * math.ceil(frames / cols), fw * cols, 4))
    stars = [(RNG.uniform(0, fw), RNG.uniform(0, fh), RNG.uniform(2, 7),
              RNG.uniform(0, 2 * math.pi), RNG.choice(["#ffffff", "#ffb3ec", "#9ee9ff", "#d4b8ff"]))
             for _ in range(38)]
    y, x = np.mgrid[0:fh, 0:fw]
    for f in range(frames):
        frame = np.zeros((fh, fw, 4))
        for sx, sy, size, phase, col in stars:
            k = 0.5 + 0.5 * math.sin(phase + 2 * math.pi * f / frames)
            r = size * (0.45 + 0.75 * k)
            dx, dy = np.abs(x - sx), np.abs(y - sy)
            cross = np.clip(1 - (dx * dy) ** 0.5 / (r * 0.35), 0, 1) * np.clip(1 - np.maximum(dx, dy) / (r * 3), 0, 1)
            core = np.clip(1 - np.sqrt(dx ** 2 + dy ** 2) / r, 0, 1)
            a = np.clip(cross + core, 0, 1) * (0.35 + 0.65 * k)
            c = np.array(hexrgb(col), float)
            frame[..., :3] = np.where(a[..., None] > frame[..., 3:4] / 255, c, frame[..., :3])
            frame[..., 3] = np.maximum(frame[..., 3], a * 255)
        r0, c0 = divmod(f, cols)
        sheet[r0 * fh:(r0 + 1) * fh, c0 * fw:(c0 + 1) * fw] = frame
    save_png(sheet, path)


def art_vhs_tile(path, frames=8, cols=4, w=640, h=360):
    """Horizontal tracking noise rolling down, as a looping sprite sheet."""
    base = np.zeros((h, w, 4))
    for row in range(0, h, 2):
        if RNG.random() < 0.16:
            a = RNG.uniform(20, 90)
            seg = int(RNG.integers(40, w))
            start = int(RNG.integers(0, w))
            c = (np.arange(seg) + start) % w
            base[row:row + 2, c, :3] = (255, 80, 120) if RNG.random() < 0.4 else (220, 200, 255)
            base[row:row + 2, c, 3] = a * RNG.uniform(0.4, 1, seg)
    rows = math.ceil(frames / cols)
    sheet = np.zeros((h * rows, w * cols, 4))
    for f in range(frames):
        img = np.roll(base, int(h * f / frames), axis=0)
        jitter = int(RNG.integers(-6, 7))
        img = np.roll(img, jitter, axis=1)
        r0, c0 = divmod(f, cols)
        sheet[r0 * h:(r0 + 1) * h, c0 * w:(c0 + 1) * w] = img
    save_png(sheet, path)


def art_heart_ecg(path, w=1200, h=160):
    """A heartbeat trace for the foot of the sidebar."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = []
    for x in range(w):
        t = (x % 300) / 300
        if 0.42 < t < 0.46:
            yv = -0.2
        elif 0.46 < t < 0.5:
            yv = 0.9
        elif 0.5 < t < 0.55:
            yv = -0.55
        elif 0.6 < t < 0.7:
            yv = 0.18 * math.sin((t - 0.6) / 0.1 * math.pi)
        else:
            yv = 0
        pts.append((x, h / 2 - yv * h * 0.4))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).line(pts, fill=(255, 45, 85, 160), width=7)
    glow = glow.filter(ImageFilter.GaussianBlur(5))
    img = Image.alpha_composite(glow, img)
    ImageDraw.Draw(img).line(pts, fill=(255, 150, 170, 255), width=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)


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


def art_zebra(path, w=256, h=256):
    y, x = np.mgrid[0:h, 0:w].astype(float)
    wob = np.sin(y / 23.0) * 9 + np.sin(y / 7.0 + x / 40) * 3
    v = np.sin((x + wob) / 9.0)
    m = (v > 0.25).astype(float)
    img = np.zeros((h, w, 3)) + m[..., None] * 34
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


def art_clouds(path, w=512, h=256):
    """Puffy white clouds on transparency, tileable horizontally."""
    a = np.zeros((h, w))
    for _ in range(5):
        cx, cy = RNG.uniform(0, w), RNG.uniform(0.3, 0.7) * h
        for _ in range(7):
            ox, oy, r = RNG.normal(0, 40), RNG.normal(0, 12), RNG.uniform(22, 46)
            for wrap in (-w, 0, w):
                a = np.maximum(a, blob(w, h, cx + ox + wrap, cy + oy, r) ** 0.5)
    img = np.zeros((h, w, 4))
    img[..., :3] = 255
    img[..., 3] = np.clip(a, 0, 1) * 230
    save_png(img, path)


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
def ring_pulse():
    # Two heartbeats, then a sine sweep. For the VHS theme.
    parts = []
    for b in range(3):
        t0 = b * 1.3
        parts.append((note(55, 0.25, "sine", 14, (1, 0.4), 0.9), t0))
        parts.append((note(48, 0.25, "sine", 14, (1, 0.4), 0.7), t0 + 0.22))
        parts.append((note(lambda t: 600 + 900 * t, 0.5, "tri", 4, (1,), 0.18), t0 + 0.55))
    return seq(parts, 0.2)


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
def ring_nudge():
    # Bright marimba run, up and back.
    parts = []
    for rep in range(2):
        for i, m in enumerate([72, 76, 79, 84, 79, 84]):
            parts.append((note(mtof(m), 0.45, "sine", 9, (1, 0, 0.35, 0, 0.12), 0.4), rep * 1.9 + i * 0.13))
    return seq(parts, 0.3)


@synth
def msg_nudge():
    return seq([(note(mtof(79), 0.6, "sine", 7, (1, 0.3, 0.08), 0.5), 0),
                (note(mtof(86), 0.8, "sine", 6, (1, 0.3, 0.08), 0.5), 0.11)])


@synth
def nudge_shake():
    # A rattle for the attention-grabbing moments (mentions).
    parts = []
    for i in range(7):
        parts.append((note(lambda t: 180 + 60 * np.sin(t * 90), 0.06, "square", 30, (1,), 0.3), i * 0.055))
    parts.append((note(mtof(84), 0.5, "sine", 7, (1, 0.3), 0.4), 0.42))
    return seq(parts)


@synth
def ring_pager():
    # Pager-ish chirps, three groups.
    parts = []
    for g in range(3):
        for i in range(3):
            parts.append((note(lambda t: 1400 - 500 * t / 0.09, 0.09, "square", 3, (1,), 0.22), g * 1.2 + i * 0.13))
    return seq(parts, 0.4)


@synth
def msg_bwoop():
    # Two falling chirps, a little bit cartoon.
    a = note(lambda t: 950 - 2600 * t, 0.12, "tri", 6, (1, 0.25), 0.55)
    b = note(lambda t: 720 - 2200 * t, 0.16, "tri", 6, (1, 0.25), 0.55)
    return seq([(a, 0), (b, 0.17)])


@synth
def ring_cloud():
    # Bubbly rising pops then a soft chord.
    parts = []
    for rep in range(2):
        for i, m in enumerate([67, 71, 74, 78, 81]):
            parts.append((note(lambda t, f=mtof(m): f * (1 + 0.6 * np.exp(-t * 60)), 0.25, "sine", 12, (1, 0.2), 0.45),
                          rep * 2.0 + i * 0.1))
        for m in (74, 78, 81):
            parts.append((note(mtof(m), 0.9, "sine", 4, (1,), 0.15), rep * 2.0 + 0.55))
    return seq(parts, 0.2)


@synth
def pop_drop():
    return note(lambda t: 300 + 1300 * np.exp(-t * 40), 0.18, "sine", 18, (1,), 0.7)


@synth
def applied_sparkle():
    parts = [(note(mtof(m), 0.6, "sine", 6, (1, 0.2), 0.3), i * 0.06) for i, m in enumerate([84, 88, 91, 96])]
    return seq(parts)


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
        slug="glitter-pager", name="Glitter Pager",
        description="Bubblegum chrome from a 2003 sticker book. Twinkling stars behind the chat, foil cards, gradient bubbles and a polyphonic ringtone.",
        art=[("art/sparkles.png", art_sparkle_sheet)],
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
                    "chat": [{"image": "art/sparkles.png", "fit": "cover", "opacity": 0.55,
                              "frames": {"count": 8, "columns": 4, "period": 2400}}],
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

    # 3 ── Static Heartbeat ───────────────────────────────────────────────
    T.append(dict(
        slug="static-heartbeat", name="Static Heartbeat",
        description="A taped-over VHS of a breakup. Tracking noise rolls down the chat, an ECG ticks under the channels and the red light pulses like a pulse.",
        art=[("art/vhs.png", art_vhs_tile), ("art/ecg.png", art_heart_ecg)],
        json={
            "shape": {"button": {"radius": 0}, "field": {"radius": 0}, "composer": {"radius": 0},
                      "card": {"radius": 0}, "menu": {"radius": 0}, "dialog": {"radius": 0},
                      "chip": {"radius": 0}, "avatar": {"radius": 8}, "row": {"radius": 0},
                      "toast": {"radius": 0}, "popout": {"radius": 0}, "picker": {"radius": 0},
                      "scrollbar": {"radius": 0, "width": 3, "hover_width": 6}, "outline_width": 1,
                      "borders": {"panes": {"style": "dotted", "gap": 3}}},
            "type": {"headings": {"weight": 700, "letter_spacing": 2}, "labels": {"letter_spacing": 2}},
            "motion": {"quick": 90, "popup": 140, "curve": "linear", "hover": "none", "press": "scale",
                       "open": "fade", "close": "reverse"},
            "effects": {"channel.name": {"effect": "decrypt", "duration": 600}},
            "art": {
                "surfaces": {
                    "chat": [{"image": "art/vhs.png", "fit": "cover", "opacity": 0.6, "frames": {"count": 8, "columns": 4, "period": 1100}}],
                    "sidebar": [{"image": "art/ecg.png", "fit": "contain", "position": "bottom", "opacity": 0.8,
                                 "size": [600, 80], "drift": [-40, 0], "reserve": {"bottom": 20}}],
                },
                "overlays": [
                    {"kind": "lcd", "opacity": 0.04, "on": "chat"},
                    {"kind": "flare", "colour": "#ff2d55", "opacity": 0.2, "size": 150, "at": [0.98, 0.03], "period": 1000},
                    {"kind": "vignette", "opacity": 0.5},
                ],
                "text": {"names": {"glow": {"colour": "#ff2d5566", "size": 3}},
                         "headings": {"glow": {"colour": "#ff2d5555", "size": 3}}},
                "particles": [{"preset": "dust", "on": "message.sent", "colours": ["#ff2d55", "#ffffff"],
                               "count": 10, "from": "composer", "z": "under"}],
                "events": {"click": "none", "hover": "none", "name_hover": "decrypt",
                           "select": {"effect": "highlighter", "colour": "#ff2d55"}, "reaction": "stamp"},
                "transition": {"kind": "dissolve", "duration": 200},
            },
            "layout": {"messages": "flat"},
            "chrome": {"labels": {"composer": "REC ● #{channel}", "typing": "{name} … ▮▮"},
                       "status": {"text": "PLAY ▶ {channel} · {typing}", "position": "below"},
                       "time": "HH:MM"},
            "variants": {"dark": {"base": "yap", "content": {"names": {"palette": ["#ff2d55", "#ff8fa6", "#c6a7ff", "#ffe08a"]}},
                                  "colours": palette(True,
                rail="#060207", sidebar="#0d0510", chat="#110812", panel="#0a040c", raised="#1d0c1d",
                field="#200e20", line="#2f1630", text="#ffeef3", secondary="#e8c3cf", muted="#bb97a3",
                faint="#7d5866", link="#ff96ab", accent="#ff2d55", **{"accent-solid": "#ff2d55",
                "accent-hover": "#ff5878", "on-accent": "#1a0006"}, live="#66ffcc", loud="#ffcf5a")}},
        },
        sounds={
            "message": {"src": "computerNoise_000", "trim": 0.25, "mix": [{"src": "tone1", "at": 0.02, "level": 0.5}]},
            "mention": {"src": "zapThreeToneUp"},
            "join": "zapTwoTone", "leave": "zapTwoTone2",
            "mute": {"src": "laserRetro_000", "pitch": 0.7, "gain": 0.6}, "unmute": {"src": "laserRetro_001", "pitch": 1.2, "gain": 0.6},
            "deafen": {"src": "spaceTrash1"}, "undeafen": {"src": "spaceTrash2"},
            "stream-start": "phaserUp6", "stream-stop": "phaserDown3",
            "ring": "synth:ring_pulse", "ringback": {"src": "synth:ring_pulse", "gain": 0.6},
            "hover": {"src": "glitch_004", "gain": 0.2, "trim": 0.08}, "press": {"src": "glitch_001", "trim": 0.12, "gain": 0.6},
            "menu-open": {"src": "computerNoise_001", "trim": 0.15, "gain": 0.6}, "menu-close": {"src": "computerNoise_002", "trim": 0.12, "gain": 0.6},
            "popup-open": "glitch_003", "popup-close": {"src": "glitch_003", "reverse": True},
            "toggle-on": {"src": "switch_006"}, "toggle-off": {"src": "switch_007"},
            "send": {"src": "laserSmall_002", "pitch": 0.8, "gain": 0.5}, "reaction-add": "zap1",
            "theme-applied": {"src": "lowFrequency_explosion_000", "trim": 1.4, "gain": 0.7},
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
        slug="scene-kid-checkers", name="Scene Kid Checkers",
        description="Checkerboard slip-ons and a zebra belt. Messages are taped-up scraps, names are cut out of magazines, everything is lime and fuchsia on black.",
        art=[("art/checker.png", art_checker), ("art/zebra.png", art_zebra)],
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
                    "rail": [{"image": "art/zebra.png", "fit": "tile", "opacity": 0.9}],
                },
                "overlays": [{"kind": "grain", "opacity": 0.05}],
                "particles": [{"preset": "scraps", "on": "message.sent", "colours": ["#39ff14", "#ff3fb4", "#f4f4f4"],
                               "count": 14, "from": "send-button", "z": "over"}],
                "events": {"click": "ripple", "hover": "none",
                           "select": {"effect": "highlighter", "colour": "#39ff14"}, "reaction": "stamp"},
            },
            "layout": {"messages": "cards",
                       "cards": {"tilt": 1.2, "gap": 10, "padding": 12,
                                 "shadow": {"blur": 0, "x": 3, "y": 3, "colour": "#ff3fb466"}}},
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
        slug="old-blurple", name="Old Blurple",
        description="The grey-and-blurple chat client look from around 2017, before everything got darker. Soft blips instead of the new sounds, no effects, no fuss.",
        art=[],
        json={
            "shape": {"button": {"radius": 3}, "field": {"radius": 3}, "composer": {"radius": 8},
                      "card": {"radius": 5, "shadow": {"blur": 16, "y": 4, "colour": "#0000005c"}},
                      "menu": {"radius": 4}, "dialog": {"radius": 5}, "chip": {"radius": 3},
                      "avatar": {"radius": 50}, "row": {"radius": 3, "inset": [8, 1]},
                      "toast": {"radius": 5}, "popout": {"radius": 5}, "picker": {"radius": 5},
                      "label": {"case": "upper"},
                      "scrollbar": {"radius": 4, "width": 8, "hover_width": 8}, "outline_width": 1},
            "type": {"labels": {"letter_spacing": 0.5}},
            "motion": {"quick": 100, "popup": 120, "curve": "ease-out", "hover": "none", "press": "none",
                       "open": "fade", "close": "reverse"},
            "layout": {"messages": "flat",
                       "rail_tiles": {"shape": "circle", "width": 50, "height": 50, "gap": 10, "pill": True}},
            "chrome": {"labels": {"composer": "Message #{channel}"}},
            "variants": {"dark": {"base": "graphite", "colours": palette(True,
                rail="#202225", sidebar="#2f3136", chat="#36393f", panel="#2f3136", raised="#18191c",
                field="#40444b", line="#202225", text="#dcddde", secondary="#b9bbbe", muted="#b3b6ba",
                faint="#72767d", link="#4cc6ff", accent="#5b6eae", **{"accent-solid": "#7289da",
                "accent-hover": "#677bc4", "on-accent": "#ffffff", "account": "#292b2f", "sunken": "#202225",
                "hover": "#4f545c29", "active": "#4f545c52", "row-hover": "#32353b", "composer": "#40444b",
                "tooltip": "#18191c", "accent-text": "#8ea1e1", "mention-chip": "#8ea1e1",
                "mentioned": "#faa61a0d", "mentioned-hover": "#faa61a14"}, live="#43b581", loud="#faa61a")}},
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

    # 7 ── Nudge '07 ──────────────────────────────────────────────────────
    T.append(dict(
        slug="nudge-07", name="Nudge '07",
        description="After-school instant messaging: glossy blue gradients, \"says:\" after every name, a marimba ring and a rattle when someone mentions you.",
        art=[("art/aero.png", art_aero), ("art/header.png", lambda p: art_titlebar(p, a="#2f6fd0", b="#7db7f0"))],
        json={
            "shape": {"button": {"radius": 4}, "field": {"radius": 3}, "composer": {"radius": 4},
                      "card": {"radius": 6, "shadow": {"blur": 14, "y": 4, "colour": "#1d4f9a40"}},
                      "menu": {"radius": 3}, "dialog": {"radius": 7}, "avatar": {"radius": 12},
                      "row": {"radius": 3, "inset": [6, 1]}, "toast": {"radius": 6}, "popout": {"radius": 6},
                      "header": {"border": 1, "ground": "#5b97e3"}, "outline_width": 1},
            "type": {"names": {"weight": 400}},
            "spacing": {"message_group_gap": 12, "avatar_size": 36},
            "motion": {"quick": 120, "popup": 160, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {
                    "window": [{"image": "art/aero.png", "fit": "cover"}],
                    "sidebar": [{"image": "art/aero.png", "fit": "cover", "position": "bottom", "opacity": 0.85}],
                    "header": [{"image": "art/header.png", "fit": "stretch", "opacity": 0.95}],
                },
                "text": {"headings": {"shadow": {"blur": 0, "x": 0, "y": 1, "colour": "#00000055"}}},
                "events": {"click": "ripple", "hover": "gloss", "select": {"effect": "highlighter", "colour": "#1d6fd6"}},
            },
            "layout": {"messages": "flat", "chat_avatars": False},
            "chrome": {"labels": {"composer": "Type a message to #{channel}", "typing": "{name} is writing a message..."},
                       "suffix": {"author": " says:"}, "time": "HH:MM"},
            "variants": {"light": {"base": "lavender", "colours": palette(False,
                rail="linear(180deg, #3f86e0, #1b4f9e)", sidebar="#eaf3fd", chat="#ffffff", panel="#dfecfb",
                raised="#ffffff", field="#ffffff", line="#a9c6ea", text="#141a22", secondary="#2c3e55",
                muted="#4a5a6e", faint="#7d8da3", link="#0645ad", accent="#1d6fd6", **{"accent-solid": "#1d6fd6",
                "accent-hover": "#2b7fe8", "on-accent": "#ffffff", "sunken": "#d4e4f8",
                "tooltip": "#ffffe1", "on-tooltip": "#000000", "outline-field": "#7fa7d9"},
                live="#2aa52a", loud="#e07b00")}},
        },
        sounds={
            "message": "synth:msg_nudge", "mention": "synth:nudge_shake",
            "join": {"src": "synth:msg_nudge", "pitch": 0.84}, "leave": {"src": "synth:msg_nudge", "pitch": 0.75, "reverse": True},
            "mute": "click1", "unmute": "click2", "deafen": "click3", "undeafen": "click4",
            "ring": "synth:ring_nudge", "ringback": {"src": "synth:ring_nudge", "gain": 0.5},
            "hover": {"src": "rollover1", "gain": 0.25}, "press": {"src": "mouseclick1", "gain": 0.6},
            "menu-open": "switch1", "menu-close": "switch2", "popup-open": "maximize_003", "popup-close": "minimize_003",
            "toggle-on": "switch7", "toggle-off": "switch8",
            "send": {"src": "synth:msg_nudge", "pitch": 1.25, "gain": 0.5},
            "reaction-add": {"src": "synth:nudge_shake", "trim": 0.4, "gain": 0.6},
            "theme-applied": {"src": "synth:ring_nudge", "trim": 1.0},
        },
    ))

    # 8 ── Uh-Oh 98 ───────────────────────────────────────────────────────
    T.append(dict(
        slug="uh-oh-98", name="Uh-Oh 98",
        description="Dial-up pager vibes: grey bevelled windows on a teal desktop, a navy title bar, IRC-style lines and a cartoon two-note chirp for every message.",
        art=[],
        json={
            "shape": {"button": {"radius": 0, "border": 2, "border_colour": "#808080"}, "field": {"radius": 0},
                      "composer": {"radius": 0}, "card": {"radius": 0, "shadow": {"blur": 0, "x": 2, "y": 2, "colour": "#000000"}},
                      "menu": {"radius": 0}, "dialog": {"radius": 0}, "chip": {"radius": 0}, "toggle": {"radius": 0},
                      "avatar": {"radius": 0}, "row": {"radius": 0}, "toast": {"radius": 0}, "popout": {"radius": 0},
                      "picker": {"radius": 0}, "actions": {"radius": 0}, "tooltip": {"radius": 0},
                      "scrollbar": {"radius": 0, "width": 8, "hover_width": 8}, "header": {"ground": "#000080", "text": "#ffffff"}, "outline_width": 1,
                      "radii": {"small": 0, "medium": 0, "large": 0}},
            "type": {"body": {"size": 14}, "headings": {"weight": 700}},
            "spacing": {"density": "compact"},
            "motion": {"quick": 0, "popup": 0, "curve": "linear", "hover": "none", "press": "none",
                       "open": "none", "close": "none"},
            "art": {"text": {"headings": {"shadow": {"blur": 0, "x": 1, "y": 1, "colour": "#00000099"}}}},
            "layout": {"messages": "irc", "irc": {"time_width": 52, "nick_width": 120, "separator": ":", "rule": False},
                       "rail_tiles": {"shape": "square", "radius": 0, "hover": "none"}},
            "chrome": {"labels": {"composer": "Send message to #{channel}", "typing": "{name} is typing"},
                       "time": "HH:MM"},
            "content": {"avatars": {"shape": {"rounded": 0}}},
            "variants": {"light": {"base": "one-light", "content": {"names": {"palette": ["#c00000", "#006400", "#000080", "#800080"]}},
                                   "colours": palette(False,
                rail="#008080", sidebar="#c0c0c0", chat="#ffffff", panel="#c0c0c0", raised="#c0c0c0",
                field="#ffffff", line="#808080", text="#000000", secondary="#1a1a1a", muted="#3a3a3a",
                faint="#5a5a5a", link="#0000ee", accent="#000080", **{"accent-solid": "#000080",
                "accent-hover": "#1010a0", "on-accent": "#ffffff", "sunken": "#a8a8a8",
                "tooltip": "#ffffe1", "on-tooltip": "#000000", "hover": "#0000000f", "active": "#00008026",
                "row-selected": "#000080", "row-selected-text": "#ffffff", "selection": "#00008066",
                "outline": "#808080", "outline-field": "#404040", "button-default": "#c0c0c0",
                "button-default-hover": "#d4d0c8"}, live="#008000", loud="#c00000")}},
        },
        sounds={
            "message": "synth:msg_bwoop", "mention": {"src": "synth:msg_bwoop", "pitch": 1.25,
                                                       "mix": [{"src": "synth:msg_bwoop", "at": 0.36, "level": 0.8}]},
            "join": {"src": "doorOpen_1", "trim": 1.2, "gain": 0.8}, "leave": {"src": "doorClose_1", "gain": 0.8},
            "mute": "metalClick", "unmute": "metalLatch", "deafen": "bookClose", "undeafen": "bookOpen",
            "ring": "synth:ring_pager", "ringback": {"src": "synth:ring_pager", "gain": 0.5},
            "hover": {"src": "mouserelease1", "gain": 0.2}, "press": {"src": "mouseclick1"},
            "menu-open": {"src": "click5", "gain": 0.6}, "menu-close": {"src": "click5", "pitch": 0.8, "gain": 0.6},
            "popup-open": "bookFlip1", "popup-close": "bookFlip2",
            "toggle-on": "switch20", "toggle-off": "switch21",
            "send": {"src": "synth:msg_bwoop", "pitch": 1.5, "reverse": True, "gain": 0.6},
            "reaction-add": "metalClick", "theme-applied": {"src": "synth:ring_pager", "trim": 1.3},
        },
    ))

    # 9 ── Cloud Call ─────────────────────────────────────────────────────
    T.append(dict(
        slug="cloud-call", name="Cloud Call",
        description="Sky-blue video-call client circa 2010. Clouds drift slowly behind rounded chat bubbles, calls ring with bubbly pops. A light theme.",
        art=[("art/clouds.png", art_clouds), ("art/sky.png", lambda p: art_aero(p, top="#bfe8fb", bottom="#ffffff", swirl="#ffffff"))],
        json={
            "shape": {"button": {"radius": 999}, "field": {"radius": 999}, "composer": {"radius": 24},
                      "card": {"radius": 16, "shadow": {"blur": 22, "y": 6, "colour": "#0078c826"}},
                      "menu": {"radius": 12}, "dialog": {"radius": 16}, "chip": {"radius": 999},
                      "avatar": {"radius": 50}, "row": {"radius": 999, "inset": [8, 1]},
                      "toast": {"radius": 16}, "popout": {"radius": 14}, "picker": {"radius": 14},
                      "scrollbar": {"radius": 999, "width": 4, "hover_width": 8}, "outline_width": 1},
            "motion": {"quick": 150, "popup": 200, "curve": "ease-out", "hover": "lift", "press": "scale",
                       "open": "zoom", "close": "reverse"},
            "art": {
                "surfaces": {
                    "chat": [{"image": "art/sky.png", "fit": "cover"},
                             {"image": "art/clouds.png", "fit": "tile", "opacity": 0.8, "drift": [9, 0], "size": [1600, 220], "position": "top"}],
                },
                "particles": [{"preset": "bubbles", "on": "message.sent", "colours": ["#00aff0", "#bfe8fb"],
                               "count": 10, "from": "send-button", "z": "over"}],
                "events": {"click": "ripple", "hover": "gloss", "select": {"effect": "highlighter", "colour": "#00aff0"}},
                "transition": {"kind": "fade", "duration": 200},
            },
            "layout": {"messages": "bubbles",
                       "bubbles": {"max_width": 70, "radius": 16,
                                   "own": {"ground": "linear(180deg, #dff3fd, #c3e7fa)"}, "own_text": "#0e2c3c"}},
            "chrome": {"labels": {"composer": "Type a message in #{channel}", "typing": "{name} is typing"}},
            "variants": {"light": {"base": "one-light", "colours": palette(False,
                rail="linear(180deg, #00aff0, #0078c8)", sidebar="#eef8fd", chat="#ffffff", panel="#e2f3fb",
                raised="#ffffff", field="#ffffff", line="#c2e2f2", text="#14262f", secondary="#2c4552",
                muted="#4d6573", faint="#8299a5", link="#0067b8", accent="#0078c8", **{"accent-solid": "#0078c8",
                "accent-hover": "#008ade", "on-accent": "#ffffff", "sunken": "#d7eef9"},
                live="#7fba00", loud="#f4a100")}},
        },
        sounds={
            "message": {"src": "synth:pop_drop", "mix": [{"src": "synth:pop_drop", "at": 0.09, "level": 0.7}]},
            "mention": {"src": "synth:ring_cloud", "trim": 0.7},
            "join": {"src": "synth:ring_cloud", "trim": 0.55}, "leave": {"src": "synth:ring_cloud", "trim": 0.55, "reverse": True},
            "mute": {"src": "synth:pop_drop", "pitch": 0.7}, "unmute": {"src": "synth:pop_drop", "pitch": 1.3},
            "deafen": {"src": "synth:pop_drop", "pitch": 0.6}, "undeafen": {"src": "synth:pop_drop", "pitch": 1.5},
            "ring": "synth:ring_cloud", "ringback": {"src": "synth:ring_cloud", "gain": 0.5},
            "hover": {"src": "synth:pop_drop", "pitch": 2.0, "gain": 0.2}, "press": {"src": "synth:pop_drop", "pitch": 1.6, "gain": 0.5},
            "menu-open": "drop_001", "menu-close": {"src": "drop_001", "pitch": 0.8},
            "popup-open": "maximize_006", "popup-close": "minimize_006",
            "toggle-on": {"src": "synth:pop_drop", "pitch": 1.3}, "toggle-off": {"src": "synth:pop_drop", "pitch": 0.9},
            "send": {"src": "synth:pop_drop", "pitch": 1.2, "gain": 0.7}, "reaction-add": "drop_002",
            "theme-applied": {"src": "synth:ring_cloud", "trim": 1.2},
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


# ----------------------------------------------------------------- main

LICENSE_THEME = """The theme files in this folder (theme.json and the pictures in art/) are
under the MIT licence, see LICENSE in the repository root.

Sounds in sounds/ are either made by tools/build.py (synthesised, MIT) or
edited from Kenney's audio packs (www.kenney.nl), which are CC0 1.0:
https://creativecommons.org/publicdomain/zero/1.0/
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kenney", required=True, type=Path)
    ap.add_argument("--owner", required=True)
    ap.add_argument("--only")
    args = ap.parse_args()
    lib = Sounds(args.kenney)
    for t in themes():
        if args.only and t["slug"] != args.only:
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
        manifest.update(t["json"])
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
                 "shape", "type", "spacing", "motion", "animations", "effects", "art", "sounds", "layout",
                 "content", "chrome", "variants"]
        manifest = {k: manifest[k] for k in order if k in manifest}
        (folder / "theme.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (folder / "LICENSE").write_text(LICENSE_THEME, encoding="utf-8")
        variant = next(iter(manifest["variants"].values()))
        preview(folder, t, variant)
        print("built", t["slug"])


if __name__ == "__main__":
    main()
