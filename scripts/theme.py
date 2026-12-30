"""Shared design tokens and drawing helpers for Nocturne Data Lab."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

BG, BG2 = "#0D1117", "#101827"
CYAN, BLUE, VIOLET, GREEN = "#00D9FF", "#367BF5", "#A78BFA", "#22C55E"
TEXT, MUTED, LINE = "#F3F4F6", "#9CA3AF", "#263247"


def rgb(h, a=None):
    c = tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))
    return c if a is None else c + (a,)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def font(size, bold=False, mono=False):
    family = "jetbrains-mono" if mono else "space-grotesk"
    weight = (700 if bold else 400) if mono else (700 if bold else 500)
    return ImageFont.truetype(str(ASSETS / "fonts" / f"{family}-latin-{weight}-normal.ttf"), size)


def canvas(w, h, grid=40):
    """Charcoal-to-navy panel with a faint coordinate grid and a hairline border."""
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=mix(BG, BG2, y / h))
    for x in range(grid, w, grid):
        d.line([(x, 0), (x, h)], fill="#141C2B")
    for y in range(grid, h, grid):
        d.line([(0, y), (w, y)], fill="#141C2B")
    for i in range(14):  # ink streaks, as in the avatar background
        x = 7 + (i * 11) % 19 if i % 2 else w - 8 - (i * 7) % 19
        y = 30 + (i * 97) % max(1, h - 90)
        d.line([(x, y), (x, min(h - 8, y + 18 + (i * 13) % 34))], fill="#4B5568", width=1 + (i % 3 == 0))
    c = 26
    edge = [(c, 0), (w - 1, 0), (w - 1, h - 1 - c), (w - 1 - c, h - 1), (0, h - 1), (0, c)]
    d.polygon(edge, outline=LINE)
    d.line([(0, c), (c, 0)], fill="#E5E7EB", width=2)
    d.line([(w - 1, h - 1 - c), (w - 1 - c, h - 1)], fill="#E5E7EB", width=2)
    return img


def save_gif(frames, path, duration=80, colors=128):
    """One shared palette and no dithering: small files and no flicker."""
    picks = frames[:: max(1, len(frames) // 8)][:8]
    w, h = frames[0].size
    sheet = Image.new("RGB", (w, h * len(picks)))
    for i, f in enumerate(picks):
        sheet.paste(f, (0, h * i))
    pal = sheet.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    path.parent.mkdir(parents=True, exist_ok=True)
    out[0].save(path, save_all=True, append_images=out[1:], duration=duration, loop=0,
                optimize=True, disposal=1)
    print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1e6:.2f} MB, {len(out)} frames")
