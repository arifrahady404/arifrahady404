"""Data panels built only from data/metrics.json: statistics report, 3D observatory, data collector."""
import datetime as dt
import math

import pandas as pd
from PIL import ImageDraw

from generate_visualizations import beam, svg, text
from theme import (ASSETS, BG, BG2, BLUE, CYAN, GREEN, LINE, MUTED, TEXT, VIOLET,
                   canvas, font, mix, save_gif)


def hexa(c):
    return "#%02x%02x%02x" % c


def show(v):
    return "pending" if v is None else f"{v:,}"


def grid(days):
    """(week, weekday, count) with weeks starting on Sunday, like GitHub."""
    pad = (dt.date.fromisoformat(days[0]["date"]).weekday() + 1) % 7
    return [((i + pad) // 7, (i + pad) % 7, d["count"]) for i, d in enumerate(days)]


def tile(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{BG2}" stroke="{LINE}"/>'


def report(m):
    s = pd.Series([d["count"] for d in m["days"]], index=pd.to_datetime([d["date"] for d in m["days"]]))
    body = text(30, 50, "Activity analysis", 32, weight=700)
    body += text(930, 50, f"data as of {m['updated']}", 19, MUTED, anchor="end")
    kpis = [("Contributions", m["total"], CYAN), ("Active days", m["active"], GREEN),
            ("Current streak", m["current"], VIOLET), ("Longest streak", m["longest"], BLUE)]
    for i, (name, value, colour) in enumerate(kpis):
        x = 30 + i * 228
        body += tile(x, 72, 216, 112) + text(x + 18, 132, show(value), 48, colour, 700) + text(x + 18, 168, name, 23)

    stats = [("Mean per day (x̄)", f"{s.mean():.3f}"), ("Median per day", f"{s.median():g}"),
             ("Standard deviation (σ)", f"{s.std(ddof=0):.3f}"), ("Highest in one day", f"{int(s.max()):,}"),
             ("Active-day rate", f"{100 * (s > 0).mean():.1f}%")]
    account = [("Public projects", None if m.get("repos") is None else len(m["repos"])),
               ("Stars on projects", m.get("stars")), ("Forks of projects", m.get("forks")),
               ("Followers", m.get("followers")), ("Following", m.get("following"))]
    for x, title, rows in ((30, "Descriptive statistics", stats),
                           (486, "Profile", [(k, show(v)) for k, v in account])):
        body += tile(x, 200, 444, 270) + text(x + 20, 236, title, 24, weight=700)
        for i, (k, v) in enumerate(rows):
            y = 282 + i * 42
            body += text(x + 20, y, k, 23, MUTED) + text(x + 424, y, v, 25, TEXT, 700, "end")

    week = s.groupby(s.index.dayofweek).sum().reindex(range(7), fill_value=0)
    month = s.resample("MS").sum().tail(12)
    charts = ((30, "By weekday", ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"], list(week), VIOLET),
              (486, "By month", [d.strftime("%b")[0] for d in month.index], list(month), CYAN))
    for x, title, labels, values, colour in charts:
        body += tile(x, 486, 444, 210) + text(x + 20, 522, title, 24, weight=700)
        step = 404 / len(values)
        peak = max(max(values), 1)
        for i, (label, v) in enumerate(zip(labels, values)):
            bx = x + 20 + i * step
            h = 90 * v / peak
            body += (f'<rect class="pulse" style="animation-delay:-{i * .25:.2f}s" x="{bx + 4:.1f}" y="{658 - h - 3:.1f}" width="{step - 8:.1f}" height="{h + 3:.1f}" '
                     f'rx="3" fill="{colour if v else LINE}"/>')
            if v:
                body += text(round(bx + step / 2), round(658 - h - 11), str(int(v)), 20, anchor="middle")
            body += text(round(bx + step / 2), 682, label, 20, MUTED, anchor="middle")
    body += beam("M14 .5H946", CYAN) + beam("M14 715.5H946", VIOLET, 3)
    (ASSETS / "charts" / "metrics.svg").write_text(
        svg(960, 716, body, f"Activity analysis: {m['total']} contributions in the last 12 months"))


def observatory(m):
    """Isometric calendar, activity radar (log scale) and language donut."""
    w, h, n = 960, 660, 36
    cells = grid(m["days"])
    weeks = cells[-1][0] + 1
    peak = max(max(c for *_, c in cells), 1)

    def pos(wk, dy):
        return 135 + 15 * wk - 15 * dy, 140 + 7.6 * wk + 7.6 * dy

    def shade(wk):
        u = wk / weeks
        return hexa(mix(CYAN, BLUE, u * 2) if u < .5 else mix(BLUE, VIOLET, u * 2 - 1))

    keys = [("commits", "Commit"), ("issues", "Issue"), ("pulls", "Pull req"), ("reviews", "Review"),
            ("new_repos", "Repo")]
    values = [(m.get("activity") or {}).get(k) for k, _ in keys]
    top = math.log10(1 + max([10] + [v for v in values if v]))
    cx, cy, radius = 770, 188, 92
    angles = [-math.pi / 2 + i * 2 * math.pi / 5 for i in range(5)]

    def point(i, r):
        return cx + r * math.cos(angles[i]), cy + r * math.sin(angles[i])

    langs = sorted((m.get("languages") or {}).items(), key=lambda kv: -kv[1])
    if len(langs) > 4:
        langs = langs[:4] + [("Other", sum(v for _, v in langs[4:]))]
    lang_total = sum(v for _, v in langs)
    palette = [CYAN, VIOLET, GREEN, BLUE, MUTED]

    frames = []
    for f_i in range(n):
        t = f_i / n
        img = canvas(w, h)
        d = ImageDraw.Draw(img)
        d.text((30, 24), "3D contribution observatory", font=font(30, True), fill=TEXT)
        d.text((30, 64), f"{m['days'][0]['date']} to {m['days'][-1]['date']}", font=font(19), fill=MUTED)
        scan = t * (weeks + 10) - 5
        for wk, dy, count in sorted(cells, key=lambda c: c[0] + c[1]):
            lit = max(0.0, 1 - abs(wk - scan) / 4)
            p = [pos(wk, dy), pos(wk + .88, dy), pos(wk + .88, dy + .88), pos(wk, dy + .88)]
            height = 18 + 56 * count / peak if count else 3
            colour = hexa(mix(GREEN, CYAN, lit)) if count else hexa(mix(BG, shade(wk), .28 + .5 * lit))
            roof = [(x, y - height) for x, y in p]
            d.polygon([p[3], p[2], roof[2], roof[3]], fill=mix(BG, colour, .6))
            d.polygon([p[2], p[1], roof[1], roof[2]], fill=mix(BG, colour, .4))
            d.polygon(roof, fill=colour)

        for level in (.25, .5, .75, 1):
            d.polygon([point(i, radius * level) for i in range(5)], outline=LINE)
        for i, (_, label) in enumerate(keys):
            d.line([(cx, cy), point(i, radius)], fill=LINE)
            d.text(point(i, radius + 26), label, font=font(17), fill=TEXT, anchor="mm")
        if all(v is not None for v in values):
            grow = .92 + .08 * math.sin(2 * math.pi * t)
            shape = [point(i, radius * grow * math.log10(1 + v) / top) for i, v in enumerate(values)]
            d.polygon(shape, outline=CYAN, width=3)
            for q in shape:
                d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=CYAN)
        else:
            d.text((cx, cy), "after first run", font=font(17), fill=MUTED, anchor="mm")

        box = [58, 428, 222, 592]
        if lang_total:
            start = -90
            for (name, size), colour in zip(langs, palette):
                sweep = 360 * size / lang_total
                d.arc(box, start, start + sweep, fill=colour, width=28)
                start += sweep
            for i, ((name, size), colour) in enumerate(zip(langs, palette)):
                y = 446 + i * 30
                d.rectangle([242, y, 256, y + 14], fill=colour)
                d.text((264, y + 7), f"{name} {100 * size / lang_total:.0f}%", font=font(18), fill=TEXT, anchor="lm")
        else:
            d.arc(box, 0, 360, fill=LINE, width=28)
            d.arc(box, t * 360 - 90, t * 360 - 45, fill=VIOLET, width=28)
            d.text((140, 510), "no code\nyet", font=font(18), fill=MUTED, anchor="mm", align="center")
        foot = [(f"{m['total']:,}", "contributions", CYAN), (show(m.get("stars")), "stars", TEXT),
                (show(m.get("forks")), "forks", TEXT)]
        x = 420
        for value, label, colour in foot:
            d.text((x, 622), value, font=font(30, True), fill=colour, anchor="ls")
            x += d.textlength(value, font=font(30, True)) + 8
            d.text((x, 622), label, font=font(19), fill=MUTED, anchor="ls")
            x += d.textlength(label, font=font(19)) + 36
        frames.append(img)
    save_gif(frames, ASSETS / "animations" / "observatory.gif", duration=110, colors=96)


def collector(m):
    """A collector walks the calendar column by column and gathers the real contributions."""
    w, h, step, size, per_frame = 960, 220, 17, 14, 3
    cells = grid(m["days"])
    lookup = {(wk, dy): c for wk, dy, c in cells}
    order = sorted(lookup, key=lambda k: (k[0], k[1] if k[0] % 2 == 0 else -k[1]))
    total = m["total"]
    x0 = (w - (cells[-1][0] + 1) * step) // 2
    frames = []
    for head in list(range(0, len(order), per_frame)) + [len(order) - 1] * 8:
        img = canvas(w, h)
        d = ImageDraw.Draw(img)
        seen = set(order[: head + 1])
        got = sum(lookup[k] for k in seen)
        for (wk, dy), count in lookup.items():
            x, y = x0 + wk * step, 42 + dy * step
            if count:
                colour = hexa(mix(BG, GREEN, .35)) if (wk, dy) in seen else GREEN
            else:
                colour = "#141E30" if (wk, dy) in seen else "#22304A"
            d.rounded_rectangle([x, y, x + size, y + size], 3, fill=colour)
        for age, k in enumerate(reversed(order[max(0, head - 9): head + 1])):
            x, y = x0 + k[0] * step, 42 + k[1] * step
            d.rounded_rectangle([x, y, x + size, y + size], 3, fill=mix(VIOLET, BG, age / 12))
        hx, hy = x0 + order[head][0] * step + 7, 42 + order[head][1] * step + 6
        d.polygon([(hx, hy - 24), (hx + 15, hy - 9), (hx + 17, hy + 13), (hx - 17, hy + 13), (hx - 15, hy - 9)],
                  fill="#05070B", outline=TEXT, width=2)
        d.polygon([(hx - 10, hy - 4), (hx - 3, hy - 1), (hx - 5, hy + 2)], fill="#FFFFFF")
        d.polygon([(hx + 10, hy - 4), (hx + 3, hy - 1), (hx + 5, hy + 2)], fill="#FFFFFF")
        d.text((x0, 192), f"Data collector: {got} of {total} signals gathered", font=font(19), fill=TEXT, anchor="lm")
        d.rounded_rectangle([580, 186, w - x0, 198], 6, fill="#22304A")
        d.rounded_rectangle([580, 186, 592 + (w - x0 - 592) * head / (len(order) - 1), 198], 6, fill=CYAN)
        frames.append(img)
    save_gif(frames, ASSETS / "animations" / "collector.gif", duration=90, colors=64)


def build(m):
    report(m)
    observatory(m)
    collector(m)
