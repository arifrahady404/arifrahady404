"""3D data landscape, statistics panel, tech-stack cards, roadmap and quote."""
import io
import re
import sys
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from PIL import Image

from theme import ASSETS, BG, BG2, BLUE, CYAN, GREEN, LINE, MUTED, TEXT, VIOLET, save_gif

for f in (ASSETS / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))
plt.rcParams.update({
    "font.family": "Space Grotesk", "text.color": TEXT, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": LINE,
    "figure.facecolor": BG, "axes.facecolor": BG2,
})
CMAP = LinearSegmentedColormap.from_list("nocturne", [BG2, BLUE, VIOLET, CYAN])


def to_image(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=100)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def surface(x, y):
    return (1.3 * np.exp(-((x - 1) ** 2 + (y - 1) ** 2) / 1.6)
            - 1.1 * np.exp(-((x + 1) ** 2 + (y + .6) ** 2) / 1.4) + .06 * (x ** 2 + y ** 2))


def landscape():
    g = np.linspace(-3, 3, 46)
    X, Y = np.meshgrid(g, g)
    Z = surface(X, Y)
    # Real gradient descent on the surface above.
    p, path = np.array([1.0, -.1]), []
    for _ in range(60):
        path.append((*p, surface(*p) + .08))
        e = 1e-4
        grad = np.array([(surface(p[0] + e, p[1]) - surface(p[0] - e, p[1])) / (2 * e),
                         (surface(p[0], p[1] + e) - surface(p[0], p[1] - e)) / (2 * e)])
        p = p - .22 * grad
    path = np.array(path)
    rng = np.random.default_rng(42)
    pts = rng.uniform(-3, 3, (70, 2))
    pz = surface(*pts.T) + rng.normal(0, .18, 70)

    frames, n = [], 52
    for i in range(n):
        t = i / n
        fig = plt.figure(figsize=(9.6, 6.2))
        ax = fig.add_axes([0, -.04, 1, 1.02], projection="3d", computed_zorder=False)
        ax.set_facecolor(BG)
        ax.plot_surface(X, Y, Z, cmap=CMAP, rstride=2, cstride=2, linewidth=.25, edgecolor="#1f2a44",
                        antialiased=True, zorder=1)
        ax.scatter(*pts.T, pz, s=12, c=TEXT, depthshade=False, alpha=.55, zorder=2)
        k = 2 + int(min(t / .8, 1) * (len(path) - 2))
        ax.plot(*path[:k].T, color=GREEN, lw=3, zorder=3)
        ax.scatter(*path[k - 1], s=90, c=GREEN, edgecolors=TEXT, depthshade=False, zorder=4)
        ax.view_init(elev=32, azim=-62 + 16 * np.sin(2 * np.pi * t))
        ax.set_box_aspect((1, 1, .55), zoom=1.12)
        for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis.set_pane_color((0, 0, 0, 0))
            axis._axinfo["grid"].update(color=LINE, linewidth=.7)
            axis.set_ticklabels([])
        fig.text(.035, .935, "Descending a loss landscape", fontsize=24, weight="bold")
        fig.text(.035, .885, "xₖ₊₁ = xₖ − η∇f(xₖ)", fontsize=18, color=CYAN, family="DejaVu Sans")
        fig.text(.035, .035, "Synthetic surface and points, generated with NumPy", fontsize=16, color=MUTED)
        frames.append(to_image(fig))
        plt.close(fig)
    save_gif(frames, ASSETS / "visualizations" / "data_landscape.gif", duration=95, colors=112)


def statistics():
    rng = np.random.default_rng(2026)
    means = rng.exponential(1, (6000, 30)).mean(axis=1)
    pts = np.vstack([rng.normal(c, .55, (55, 2)) for c in ((0, 0), (3, 2.6), (.2, 3.4))])
    centres = [np.array([[1.0, 1.2], [1.6, 1.4], [1.2, 2.0]])]
    for _ in range(7):
        c = centres[-1]
        lab = ((pts[:, None] - c[None]) ** 2).sum(2).argmin(1)
        centres.append(np.array([pts[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(3)]))
    x = np.linspace(0, 10, 70)
    y = 1.4 * x + 2 + rng.normal(0, 1.8, x.size)
    slope, icpt = np.polyfit(x, y, 1)
    a = rng.normal(size=400)
    table = np.array([a, a * .8 + rng.normal(0, .6, 400), -a * .5 + rng.normal(0, .9, 400),
                      rng.normal(size=400)])
    corr = np.corrcoef(table)

    frames, n = [], 36
    for i in range(n + 8):  # the last frames hold the finished result
        s = .18 + .82 * min(i / (n - 1), 1)
        fig, axs = plt.subplots(2, 2, figsize=(9.6, 8.4))
        fig.subplots_adjust(left=.07, right=.97, top=.84, bottom=.08, hspace=.34, wspace=.22)
        fig.text(.07, .945, "Statistical patterns", fontsize=30, weight="bold")
        fig.text(.07, .9, "Synthetic data, real computation", fontsize=19, color=MUTED)
        for axx in axs.flat:
            axx.tick_params(labelsize=14, length=0)
        h, c, l, m = axs.flat

        count = int(60 + s ** 2 * (means.size - 60))
        h.hist(means[:count], bins=np.linspace(.4, 1.8, 30), color=BLUE, edgecolor=BG)
        h.axvline(means[:count].mean(), color=CYAN, lw=2)
        h.set_title(f"Distribution of means, n={count}", fontsize=18)

        step = min(int(s * 7.99), 7)
        cen = centres[step]
        lab = ((pts[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        c.scatter(*pts.T, c=np.array([CYAN, VIOLET, GREEN])[lab], s=16)
        c.scatter(*cen.T, marker="X", s=190, c=TEXT, edgecolors=BG)
        c.set_title(f"k-means clustering, step {step + 1}", fontsize=18)

        k = max(2, int(s * x.size))
        l.scatter(x[:k], y[:k], s=18, c=VIOLET)
        l.plot(x, slope * x + icpt, color=CYAN, lw=2.5, alpha=s)
        l.set_xlim(-.4, 10.4)
        l.set_ylim(-2, 20)
        l.set_title(f"Linear trend: y = {slope:.2f}x + {icpt:.2f}", fontsize=18)

        m.imshow(corr, cmap=CMAP, vmin=-1, vmax=1, aspect="auto")
        for r in range(4):
            for q in range(4):
                m.text(q, r, f"{corr[r, q]:.2f}", ha="center", va="center", fontsize=17,
                       color=BG if corr[r, q] > .7 else TEXT)
        m.set_xticks(range(4), ["a", "b", "c", "d"])
        m.set_yticks(range(4), ["a", "b", "c", "d"])
        m.set_title("Correlation matrix", fontsize=18)
        frames.append(to_image(fig))
        plt.close(fig)
    save_gif(frames, ASSETS / "charts" / "statistics.gif", duration=[120] * (n + 7) + [2500], colors=128)


FONT = "font-family=\"'Space Grotesk','Segoe UI',Helvetica,Arial,sans-serif\""


MOTION = (".float{animation:float 4s ease-in-out infinite}"
          "@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}"
          ".pulse{animation:pulse 3s ease-in-out infinite}@keyframes pulse{50%{opacity:.55}}"
          ".flow{animation:flow 1.6s linear infinite}@keyframes flow{to{stroke-dashoffset:-24}}"
          ".sweep{animation:sweep 6s linear infinite}@keyframes sweep{to{stroke-dashoffset:-1000}}"
          ".ink{animation:ink 7s linear infinite}@keyframes ink{from{transform:translateY(-100%)}to{transform:translateY(100%)}}"
          ".blink{animation:blink 5s ease-in-out infinite;transform-origin:480px 12px}"
          "@keyframes blink{0%,90%,100%{transform:scaleY(1)}95%{transform:scaleY(.12)}}"
          "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")


def svg(w, h, body, label, frame=True):
    edge = ""
    if frame:
        c = 26
        shape = f"M{c} .5H{w - .5}V{h - c}L{w - c} {h - .5}H.5V{c}Z"
        streaks = "".join(
            f'<rect class="ink" style="animation-delay:-{i * .9:.1f}s" x="{8 + i * 5 % 16 if i % 2 else w - 10 - i * 7 % 16}" '
            f'y="{h * (i * 29 % 70) // 100}" width="1.5" height="{22 + i * 13 % 36}" fill="#64748B" opacity=".55"/>'
            for i in range(10))
        edge = (f'<clipPath id="card"><path d="{shape}"/></clipPath><path d="{shape}" fill="{BG}" stroke="{LINE}"/>'
                f'<g clip-path="url(#card)">{streaks}</g>'
                f'<path d="M.5 {c}L{c} .5M{w - .5} {h - c}L{w - c} {h - .5}" stroke="#E5E7EB" stroke-width="2.5"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}"><style>{MOTION}</style>{edge}{body}</svg>')


def beam(d, colour, delay=0):
    """A short light that travels along a path, over and over."""
    return (f'<path class="sweep" d="{d}" pathLength="1000" fill="none" stroke="{colour}" stroke-width="2.5" '
            f'stroke-linecap="round" stroke-dasharray="90 910" style="animation-delay:-{delay}s"/>')


def text(x, y, s, size=24, fill=TEXT, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(s)}</text>')


def icon(name, x, y, size):
    src = (ASSETS / "icons" / "src" / f"{name}.svg").read_text()
    box = re.search(r'viewBox="([^"]+)"', src).group(1)
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")]
    # Prefix ids so gradients from different logos never collide.
    inner = re.sub(r'id="([^"]+)"', rf'id="{name}-\1"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', rf'url(#{name}-\1)', inner)
    inner = re.sub(r'href="#([^"]+)"', rf'href="#{name}-\1"', inner)
    fill = f' fill="{TEXT}"' if name.startswith("github") else ""
    if name.startswith("github"):
        inner = re.sub(r'fill="#[0-9a-fA-F]+"', f'fill="{TEXT}"', inner)
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{box}"{fill} '
            f'xmlns:xlink="http://www.w3.org/1999/xlink">{inner}</svg>')


def stack_cards():
    groups = {
        "stack_languages": ("Programming languages", CYAN, [("python-original", "Python"), ("c-original", "C"),
                                                            ("cplusplus-original", "C++")]),
        "stack_data": ("Data and numerical computing", VIOLET, [("numpy-original", "NumPy"),
                                                                ("pandas-original", "pandas"),
                                                                ("matplotlib-original", "Matplotlib")]),
        "stack_tools": ("Environment and tools", BLUE, [("git-original", "Git"), ("github-original", "GitHub"),
                                                        ("vscode-original", "VS Code")]),
    }
    for fname, (title, accent, items) in groups.items():
        body = f'<rect x="28" y="26" width="6" height="28" rx="3" fill="{accent}"/>' + text(48, 49, title, 28, weight=700)
        body += beam("M14 .5H946", accent, list(groups).index(fname) * 2)
        for i, (ic, label) in enumerate(items):
            x = 28 + i * 304
            body += f'<rect x="{x}" y="76" width="296" height="150" rx="12" fill="{BG2}" stroke="{LINE}"/>'
            # NumPy and pandas logos are dark blue, so they sit on a light tile.
            body += f'<g class="float" style="animation-delay:-{i * 1.3:.1f}s">'
            body += f'<rect x="{x + 108}" y="92" width="80" height="80" rx="16" fill="{TEXT if "github" not in ic else BG}"/>'
            body += icon(ic, x + 120, 104, 56) + '</g>' + text(x + 148, 208, label, 25, anchor="middle")
        label = f"{title}: " + ", ".join(n for _, n in items)
        (ASSETS / "icons" / f"{fname}.svg").write_text(svg(960, 252, body, label))


def roadmap():
    stages = [
        ("Current focus", "In use now", GREEN, ["Python programming", "NumPy", "pandas", "Matplotlib",
                                               "Data analysis fundamentals", "Computational thinking"]),
        ("Next exploration", "Not yet claimed as skills", CYAN, ["Statistics and probability", "Exploratory data analysis",
                                                                 "SQL", "Jupyter Notebook", "Seaborn", "Plotly",
                                                                 "SciPy", "scikit-learn", "Machine learning basics"]),
        ("Long-term direction", "Where this is heading", VIOLET, ["Machine learning", "Artificial intelligence",
                                                                  "Advanced data visualization", "Statistical modeling",
                                                                  "Computational intelligence"]),
    ]
    y, body, dots = 36, "", []
    for title, note, colour, items in stages:
        dots.append((y + 10, colour))
        body += text(92, y + 20, title, 31, weight=700) + text(924, y + 20, note, 21, MUTED, anchor="end")
        y += 44
        for i, item in enumerate(items):
            col, row = i % 2, i // 2
            x, yy = 92 + col * 420, y + row * 56
            dash = "" if colour == GREEN else ' stroke-dasharray="6 5"'
            body += (f'<rect x="{x}" y="{yy}" width="408" height="46" rx="9" fill="{BG2}" '
                     f'stroke="{colour}" stroke-opacity=".65"{dash}/>') + text(x + 18, yy + 31, item, 24)
        y += ((len(items) + 1) // 2) * 56 + 34
    line = f'<path d="M48 {dots[0][0]}V{dots[-1][0]}" stroke="{CYAN}" stroke-opacity=".6" stroke-width="3" stroke-dasharray="4 8" class="flow"/>'
    line += "".join(f'<circle cx="48" cy="{cy}" r="13" fill="{BG}" stroke="{c}" stroke-width="5" class="pulse"/>' for cy, c in dots)
    (ASSETS / "visualizations" / "roadmap.svg").write_text(
        svg(960, y + 4, line + body, "Learning roadmap: current focus, next exploration, long-term direction"))


def button():
    """Two matching contact tiles with a slow light running around the edge."""
    github = icon("github-original", 58, 20, 36)
    mail = (f'<g fill="none" stroke="{CYAN}" stroke-width="3" stroke-linejoin="round">'
            '<rect x="70" y="24" width="36" height="28" rx="4"/><path d="M72 28L88 41L104 28"/></g>')
    for name, mark, x, label, width, delay in (("github", github, 112, "GITHUB", 132, 0),
                                               ("email", mail, 124, "EMAIL", 112, 3)):
        body = (f'<rect x="1" y="1" width="298" height="74" rx="12" fill="#12132B" stroke="{LINE}"/>' + mark
                + f'<text x="{x}" y="46" {FONT} font-size="21" font-weight="700" fill="{TEXT}" '
                  f'textLength="{width}" lengthAdjust="spacing">{label}</text>'
                + beam("M13 1H287Q299 1 299 13V63Q299 75 287 75H13Q1 75 1 63V13Q1 1 13 1Z", CYAN, delay))
        (ASSETS / "icons" / f"{name}_button.svg").write_text(svg(300, 76, body, name.title(), frame=False))


def typing():
    """Typing line as an SMIL-animated SVG: transparent, sharp and tiny."""
    roles = ["Python Developer", "Data Science Explorer", "Computational Thinker",
             "Scientific Computing Enthusiast", "Data Visualization Enthusiast"]
    cw, size, slot = 19, 31, 3.6
    total = slot * len(roles)
    body = ""
    for i, role in enumerate(roles):
        n, width = len(role), len(role) * cw
        x = (960 - width) / 2
        steps = [(0, 0)]
        steps += [(i * slot + .07 * k, k * cw) for k in range(1, n + 1)]
        steps += [(i * slot + slot - .5 + .4 * (n - k) / n, k * cw) for k in range(n - 1, -1, -1)]
        times = ";".join(f"{t / total:.5f}" for t, _ in steps)

        def anim(attr, values):
            return (f'<animate attributeName="{attr}" dur="{total}s" repeatCount="indefinite" '
                    f'calcMode="discrete" keyTimes="{times}" values="{";".join(values)}"/>')

        first = width if i == 0 else 0  # still readable if animation is unavailable
        on = ";".join(["1" if j == i else "0" for j in range(len(roles))])
        keys = ";".join(f"{j / len(roles):.5f}" for j in range(len(roles)))
        body += (f'<clipPath id="c{i}"><rect x="{x}" y="0" height="64" width="{first}">'
                 f'{anim("width", [str(w) for _, w in steps])}</rect></clipPath>'
                 f'<text x="{x}" y="43" clip-path="url(#c{i})" font-family="ui-monospace,Menlo,Consolas,monospace" '
                 f'font-size="{size}" font-weight="700" fill="#1593C9" textLength="{width}" '
                 f'lengthAdjust="spacingAndGlyphs">{role}</text>'
                 f'<rect y="14" width="4" height="36" fill="{VIOLET}" x="{x + first + 4}" opacity="{int(i == 0)}">'
                 f'{anim("x", [str(x + w + 4) for _, w in steps])}'
                 f'<animate attributeName="opacity" dur="{total}s" repeatCount="indefinite" calcMode="discrete" '
                 f'keyTimes="{keys}" values="{on}"/></rect>')
    (ASSETS / "banners" / "typing.svg").write_text(svg(960, 64, body, ", ".join(roles), frame=False))


def divider():
    eyes = "M461 8L473 10.5L478 16L467 14.5ZM499 8L487 10.5L482 16L493 14.5Z"
    body = (f'<path d="M0 12H436M524 12H960" stroke="#64748B" stroke-opacity=".35" stroke-width="2"/>'
            + beam("M0 12H436", CYAN) + beam("M524 12H960", VIOLET, 3)
            + '<path d="M448 1H512L524 12L512 23H448L436 12Z" fill="#05070B" stroke="#64748B"/>'
            + f'<g class="blink"><path d="{eyes}" fill="#FFFFFF" stroke="#FFFFFF" stroke-opacity=".3" '
              f'stroke-width="3" stroke-linejoin="round" class="pulse"/></g>')
    (ASSETS / "backgrounds" / "divider.svg").write_text(svg(960, 24, body, "Section divider", frame=False))


def headings():
    """One line-icon family for section titles, readable on light and dark themes."""
    node = lambda x, y, r=3: f'<circle cx="{x}" cy="{y}" r="{r}"/>'
    icons = {
        "about": '<rect x="3" y="5" width="26" height="22" rx="4"/><path d="M8 12l5 4-5 4"/><path class="pulse" d="M16 21h8"/>',
        "stack": '<path d="M16 4l12 6-12 6-12-6z"/><path d="M4 16l12 6 12-6"/><path d="M4 22l12 6 12-6"/>',
        "lab": '<path d="M4 4v24h24"/><path d="M7 23Q13 21 16 14T28 6"/>' + node(11, 19, 2) + node(19, 17, 2) + node(23, 8, 2),
        "metrics": '<path d="M4 28h24"/><path class="pulse" d="M8 23v-7"/><path class="pulse" style="animation-delay:-1s" '
                   'd="M16 23V6"/><path class="pulse" style="animation-delay:-2s" d="M24 23V11"/>',
        "projects": node(8, 7) + node(8, 25) + node(24, 9) + '<path d="M8 10v12"/><path d="M24 12c0 8-9 7-16 10"/>',
        "roadmap": node(7, 25) + node(25, 7) + '<path class="flow" stroke-dasharray="4 4" d="M10 25h9a4.500 4.500 0 000-9h-6a4.500 4.500 0 010-9h9"/>',
    }
    for name, marks in icons.items():
        body = (f'<g fill="none" stroke="#0EA5E9" stroke-width="2.5" stroke-linecap="round" '
                f'stroke-linejoin="round">{marks}</g>')
        (ASSETS / "icons" / f"title_{name}.svg").write_text(svg(32, 32, body, name, frame=False))


if __name__ == "__main__":
    jobs = {"landscape": landscape, "statistics": statistics, "stack": stack_cards,
            "roadmap": roadmap, "button": button, "typing": typing, "divider": divider, "headings": headings}
    for name in sys.argv[1:] or jobs:
        jobs[name]()
