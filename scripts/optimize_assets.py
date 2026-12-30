"""Losslessly recompress PNGs, then check sizes, SVG validity and README paths."""
import re
import sys
import xml.dom.minidom

from PIL import Image

from theme import ASSETS, ROOT

LIMIT_MB = 4.0


def main():
    problems = []
    for p in ASSETS.rglob("*.png"):
        before = p.stat().st_size
        data = p.read_bytes()
        Image.open(p).save(p, optimize=True)
        if p.stat().st_size >= before:
            p.write_bytes(data)
    for p in ASSETS.rglob("*.svg"):
        try:
            xml.dom.minidom.parse(str(p))
        except Exception as exc:
            problems.append(f"invalid SVG {p.name}: {exc}")
    readme = (ROOT / "README.md").read_text()
    used = re.findall(r'src="(assets/[^"]+)"', readme)
    total = 0
    for path in used:
        f = ROOT / path
        if not f.exists():
            problems.append(f"missing file: {path}")
            continue
        mb = f.stat().st_size / 1e6
        total += mb
        print(f"{mb:6.2f} MB  {path}")
        if mb > LIMIT_MB:
            problems.append(f"over {LIMIT_MB} MB: {path}")
    print(f"{total:6.2f} MB  total loaded by the README")
    for p in problems:
        print("ERROR:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
