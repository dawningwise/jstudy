#!/usr/bin/env python3
"""data/figs/*.svg 를 밝은/어두운 색으로 칠해 PNG 한 장(밀착 인화지)으로 모아 본다. macOS 전용(qlmanage).

사용법: ~/.venvs/codex-tools/bin/python tools/preview_figs.py [출력폴더] [이름 접두어...]
  예) tools/preview_figs.py /tmp/figprev sci-      → sci- 로 시작하는 그림만
출력: 출력폴더/sheet-light.png, sheet-dark.png
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
FIGS = ROOT / "data" / "figs"

# style.css 의 .fig 규칙을 색을 풀어서 옮긴 것 (light-dark 값)
THEMES = {
    "light": dict(bg="#ffffff", ink="#1a1b1f", sub="#5b5f6b", line="#e2dfd5", pen="#2350d8",
                  soft="#e9eeff", red="#e0393e", hl="#ffe15a", warn="#fff6d6", paper="#ffffff"),
    "dark": dict(bg="#1c1f26", ink="#eceef3", sub="#a2a7b4", line="#2f333d", pen="#8fa9ff",
                 soft="#222a45", red="#ff6d71", hl="#5c4d00", warn="#29251a", paper="#1c1f26"),
}


def css(t):
    return f"""
svg{{color:{t['ink']};font-family:'Apple SD Gothic Neo',sans-serif;background:{t['bg']}}}
text{{fill:currentColor;font-size:15px}}
.tb{{font-weight:800}}.tl{{font-size:16.5px;font-weight:800}}.mut{{fill:{t['sub']}}}
.tp{{fill:{t['pen']};font-weight:700}}.tr{{fill:{t['red']};font-weight:700}}
line,.ln{{stroke:currentColor;stroke-width:1.5;fill:none}}
.thin{{stroke-width:1}}.dash{{stroke-dasharray:5 4}}.grid{{stroke:{t['line']};stroke-width:1}}
.f0{{fill:{t['paper']};stroke:currentColor;stroke-width:1.5}}
.f1{{fill:{t['soft']};stroke:{t['pen']};stroke-width:2}}
.f2{{fill:{t['hl']};stroke:{t['ink']};stroke-width:1.5}}
.f3{{fill:{t['warn']};stroke:{t['red']};stroke-width:2}}
.f4{{fill:{t['line']};stroke:{t['sub']};stroke-width:1.5}}
.s-pen{{stroke:{t['pen']};stroke-width:2.5;fill:none}}.s-red{{stroke:{t['red']};stroke-width:2.5;fill:none}}
.k-pen{{fill:{t['pen']}}}.k-red{{fill:{t['red']}}}.k-ink{{fill:currentColor}}.k-sub{{fill:{t['sub']}}}
.poly{{stroke:{t['red']};stroke-width:2.5;fill:none}}
"""


def themed(svg, t):
    # var(--x) 를 실제 색으로, 스타일 주입, 배경 사각형
    for k, v in t.items():
        svg = svg.replace(f"var(--{k})", v)
    vb = re.search(r'viewBox="([-\d.\s]+)"', svg)
    x, y, w, h = (float(n) for n in vb.group(1).split()) if vb else (0, 0, 320, 200)
    scale = min(2, 780 / max(w, h))  # qlmanage -s 800 안에 다 들어가게
    svg = re.sub(r"<svg\b", f'<svg width="{w*scale:.0f}" height="{h*scale:.0f}"', svg, count=1)
    svg = re.sub(r"(<svg[^>]*>)", rf'\1<style>{css(t)}</style><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{t["bg"]}"/>', svg, count=1)
    return svg


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="figprev-"))
    prefixes = sys.argv[2:]
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in FIGS.glob("*.svg") if not prefixes or p.stem.startswith(tuple(prefixes)))
    for name, t in THEMES.items():
        tmp = out / name
        tmp.mkdir(exist_ok=True)
        for p in files:
            (tmp / p.name).write_text(themed(p.read_text(), t))
        subprocess.run(["qlmanage", "-t", "-s", "800", "-o", str(tmp), *[str(tmp / p.name) for p in files]],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        tiles = []
        for p in files:
            png = tmp / (p.name + ".png")
            if png.exists():
                im = Image.open(png).convert("RGB")
                im.thumbnail((420, 420))
                tiles.append((p.stem, im))
            else:
                print("렌더 실패:", p.name)
        cols = 3
        cw, ch = 440, 460
        rows = (len(tiles) + cols - 1) // cols or 1
        sheet = Image.new("RGB", (cols * cw, rows * ch), "#888888")
        d = ImageDraw.Draw(sheet)
        for i, (stem, im) in enumerate(tiles):
            x, y = (i % cols) * cw + 10, (i // cols) * ch + 10
            sheet.paste(im, (x, y + 20))
            d.text((x, y), stem, fill="#000000")
        sheet.save(out / f"sheet-{name}.png")
        print(out / f"sheet-{name}.png", len(tiles), "개")


main()
