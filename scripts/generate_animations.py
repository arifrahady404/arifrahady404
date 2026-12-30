"""Hero banner, data-stream pipeline, footer and the contribution terrain (all GIF)."""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from theme import (ASSETS, BG, BLUE, CYAN, GREEN, LINE, MUTED, TEXT, VIOLET,
                   canvas, font, mix, rgb, save_gif)

TAGLINE = "Exploring Data. Understanding Patterns. Building Intelligence."


def waves(img, phase, base_y):
    """Three layered signal waves; whole cycles per loop keep the animation seamless."""
    d = ImageDraw.Draw(img)
    w, h = img.size
    for amp, cycles, speed, lift, colour in ((11, 2, 1, 0, mix(BG, VIOLET, .28)),
                                             (9, 3, 2, 10, mix(BG, BLUE, .36)),
                                             (7, 4, 1, 20, mix(BG, CYAN, .24))):
        pts = [(x, base_y + lift + amp * math.sin(2 * math.pi * (cycles * x / w + speed * phase)))
               for x in range(0, w + 8, 8)]
        d.polygon(pts + [(w, h), (0, h)], fill=colour)


EYES = [(.4218, .5031), (.6014, .5031)]  # eye centres as fractions of the artwork


def eye_glow(img, points, rx, ry, strength):
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for ex, ey in points:
        gd.ellipse([ex - rx, ey - ry, ex + rx, ey + ry], fill=rgb("#FFFFFF", int(strength)))
    return Image.alpha_composite(img.convert("RGBA"), glow.filter(ImageFilter.GaussianBlur(ry * 1.3))).convert("RGB")


def hero():
    w, h, n_frames, size = 960, 580, 72, 324
    base = canvas(w, h)
    ax, ay = (w - size) // 2, 20
    shape = [(.5, 0), (.91, .17), (1, .64), (.86, 1), (.14, 1), (0, .64), (.09, .17)]
    big = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(big).polygon([(x * size * 4, y * size * 4) for x, y in shape], fill=255)
    art = Image.open(ASSETS / "backgrounds" / "avatar.jpg").convert("RGB").resize((size, size), Image.LANCZOS)
    base.paste(art, (ax, ay), big.resize((size, size), Image.LANCZOS))
    outline = [(ax + x * size, ay + y * size) for x, y in shape]
    ImageDraw.Draw(base).line(outline + outline[:1], fill="#E5E7EB", width=2, joint="curve")

    d = ImageDraw.Draw(base)
    name = "ARIF RAHADY SYAFIQ SIREGAR"
    d.text((480, 390), name, font=font(52, True), fill=TEXT, anchor="mm")
    d.text((480, 440), "Computer Science Student  |  Indonesia", font=font(30), fill=CYAN, anchor="mm")
    d.text((480, 478), "Data Science & Computational Intelligence", font=font(26), fill=MUTED, anchor="mm")
    d.text((480, 517), TAGLINE, font=font(24), fill=TEXT, anchor="mm")
    lettering = Image.new("L", (w, h), 0)
    ImageDraw.Draw(lettering).text((480, 390), name, font=font(52, True), fill=255, anchor="mm")

    eyes = [(ax + x * size, ay + y * size) for x, y in EYES]
    rng = np.random.default_rng(404)
    ink = [(float(x), float(rng.uniform(0, 340)), int(rng.integers(18, 60)), int(rng.integers(1, 3)))
           for x in np.concatenate([rng.uniform(32, ax - 22, 22), rng.uniform(ax + size + 22, w - 32, 22)])]
    flow = []  # data points that travel from the edges into the eyes
    for i in range(34):
        side = i % 2
        start = (float(rng.uniform(30, 190) if not side else rng.uniform(770, 930)), float(rng.uniform(30, 330)))
        flow.append((start, eyes[side], float(rng.uniform()), float(rng.uniform(-60, 60))))

    def along(start, end, bend, u):
        e = u * u * (3 - 2 * u)
        return (start[0] + (end[0] - start[0]) * e,
                start[1] + (end[1] - start[1]) * e + bend * math.sin(math.pi * u))

    frames = []
    for i in range(n_frames):
        t = i / n_frames
        f = base.copy()
        fd = ImageDraw.Draw(f)
        for x, y0, length, speed in ink:
            y = (y0 + t * 340 * speed) % 340 + 6
            fd.line([(x, y), (x, min(y + length, 346))], fill=mix(BG, TEXT, .2 + .08 * speed), width=speed)
        for start, end, off, bend in flow:
            u = (t + off) % 1
            tail = [along(start, end, bend, max(0, u - k * .022)) for k in range(5)]
            colour = CYAN if start[0] < 480 else VIOLET
            for k in range(4):
                fd.line([tail[k], tail[k + 1]], fill=mix(BG, colour, (1 - k * .22) * min(1, u * 4)), width=3 if k < 2 else 2)
            x, y = tail[0]
            fd.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=mix(BG, colour, min(1, u * 4)))
        pulse = .5 + .5 * math.sin(2 * math.pi * 2 * t)
        f = eye_glow(f, eyes, 16, 5, 50 + 130 * pulse)
        # a slow glint across the name
        band = Image.new("L", (w, h), 0)
        gx = -200 + t * 1360
        ImageDraw.Draw(band).polygon([(gx, 355), (gx + 90, 355), (gx + 50, 425), (gx - 40, 425)], fill=255)
        glint = Image.composite(lettering, Image.new("L", (w, h), 0), band.filter(ImageFilter.GaussianBlur(12)))
        f.paste(Image.new("RGB", (w, h), rgb("#00D9FF")), (0, 0), glint)
        waves(f, t, 540)
        frames.append(f)
    save_gif(frames, ASSETS / "banners" / "hero.gif", duration=80, colors=128)


def data_stream():
    """Noisy raw points on the left settle into order as they pass each stage."""
    w, h, n_frames = 960, 260, 48
    base = canvas(w, h)
    d = ImageDraw.Draw(base)
    stages = [("collect", 100), ("clean", 290), ("analyze", 480), ("visualize", 670), ("insight", 860)]
    d.line([(100, 130), (860, 130)], fill=LINE, width=2)
    for name, x in stages:
        d.text((x, 228), name, font=font(24), fill=TEXT, anchor="mm")
    rng = np.random.default_rng(7)
    pts = [(rng.uniform(), rng.uniform(-1, 1), rng.uniform(0, 2 * math.pi)) for _ in range(150)]
    frames = []
    for i in range(n_frames):
        t = i / n_frames
        f = base.copy()
        fd = ImageDraw.Draw(f)
        for offset, noise, ph in pts:
            u = (offset + t) % 1
            x = 60 + u * 840
            calm = (1 - u) ** 1.6
            lane = round(noise * 1.4) * 14
            y = 122 + noise * 72 * calm + lane * (1 - calm) + 8 * math.sin(ph + t * 2 * math.pi) * calm
            col = mix(VIOLET, BLUE, u * 2) if u < 0.5 else mix(BLUE, CYAN, u * 2 - 1)
            fd.line([(x - 9, y), (x, y)], fill=mix(BG, "#%02x%02x%02x" % col, 0.45), width=2)
            fd.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)
        for j, (_, x) in enumerate(stages):
            r = 13 + 3 * math.sin(t * 2 * math.pi - j * 1.2)
            fd.ellipse([x - r, 130 - r, x + r, 130 + r], fill=BG, outline=CYAN if j < 4 else GREEN, width=3)
        frames.append(f)
    save_gif(frames, ASSETS / "animations" / "data_stream.gif", colors=96)


def footer():
    """The avatar's gaze, close up, closes the page."""
    w, h, n_frames, strip = 960, 390, 48, 216
    base = canvas(w, h)
    art = Image.open(ASSETS / "backgrounds" / "avatar.jpg").convert("RGB")
    side = art.width
    x0, x1, y0, y1 = .1377, .862, .4236, .5866
    band = art.crop((int(x0 * side), int(y0 * side), int(x1 * side), int(y1 * side))).resize((w - 40, strip), Image.LANCZOS)
    mask = np.ones((strip, w - 40))
    mask *= np.clip(np.minimum(np.arange(strip), np.arange(strip)[::-1]) / 45, 0, 1)[:, None]
    mask *= np.clip(np.minimum(np.arange(w - 40), np.arange(w - 40)[::-1]) / 150, 0, 1)[None, :]
    base.paste(band, (20, 8), Image.fromarray((mask * 255).astype("uint8")))
    d = ImageDraw.Draw(base)
    d.text((480, 250), "ARIF RAHADY SYAFIQ SIREGAR", font=font(36, True), fill=TEXT, anchor="mm")
    d.text((480, 296), "BUILDING. LEARNING. ANALYZING. EVOLVING.", font=font(24), fill=CYAN, anchor="mm")
    d.text((480, 334), "Every dataset has a story. I am learning to read it.", font=font(22), fill=MUTED,
           anchor="mm")
    eyes = [(20 + (x - x0) / (x1 - x0) * (w - 40), 8 + (y - y0) / (y1 - y0) * strip) for x, y in EYES]
    rng = np.random.default_rng(12)
    drops = [(float(x), float(rng.uniform(0, 350)), int(rng.integers(12, 44)))
             for x in np.concatenate([rng.uniform(32, 150, 14), rng.uniform(810, 928, 14)])]
    frames = []
    for i in range(n_frames):
        t = i / n_frames
        f = base.copy()
        fd = ImageDraw.Draw(f)
        for x, y_start, length in drops:
            y = (y_start + t * 350) % 350 + 6
            fd.line([(x, y), (x, min(y + length, 356))], fill=mix(BG, TEXT, .25), width=2)
        f = eye_glow(f, eyes, 46, 11, 30 + 90 * (.5 + .5 * math.sin(2 * math.pi * t)))
        waves(f, t, 362)
        frames.append(f)
    save_gif(frames, ASSETS / "banners" / "footer.gif", duration=90, colors=96)


if __name__ == "__main__":
    jobs = {"hero": hero, "stream": data_stream, "footer": footer}
    for name in sys.argv[1:] or jobs:
        jobs[name]()
