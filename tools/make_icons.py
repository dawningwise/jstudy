#!/usr/bin/env python3
"""홈 화면 아이콘(PNG)을 만든다. 파란 표지 위 흰 문제지 + 빨간 채점 동그라미.

사용법: ~/.venvs/codex-tools/bin/python tools/make_icons.py
출력: icons/icon-192.png, icon-512.png, maskable-512.png, apple-touch-icon.png(180), favicon-32.png
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "icons"
BLUE, PAPER, LINE, RED, YEL = "#2350d8", "#ffffff", "#c9d3f5", "#e0393e", "#ffe15a"
S = 1024  # 크게 그린 뒤 줄여서 가장자리를 부드럽게


def draw(full_bleed: bool, safe: float) -> Image.Image:
    """full_bleed: 배경을 꽉 채움(마스크·iOS용). safe: 그림이 들어갈 가운데 비율."""
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if full_bleed:
        d.rectangle([0, 0, S, S], fill=BLUE)
    else:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=BLUE)
    m = S * (1 - safe) / 2  # 여백
    w = S - 2 * m
    # 문제지 (살짝 오른쪽 아래로 그림자)
    px0, py0, px1, py1 = m + w * 0.16, m + w * 0.10, m + w * 0.80, m + w * 0.92
    d.rounded_rectangle([px0 + w * 0.03, py0 + w * 0.03, px1 + w * 0.03, py1 + w * 0.03], radius=int(w * 0.06), fill="#1a3aa3")
    d.rounded_rectangle([px0, py0, px1, py1], radius=int(w * 0.06), fill=PAPER)
    # 형광펜 제목 줄 + 문제 줄
    d.rounded_rectangle([px0 + w * 0.08, py0 + w * 0.11, px0 + w * 0.40, py0 + w * 0.17], radius=int(w * 0.02), fill=YEL)
    for i in range(4):
        y = py0 + w * (0.30 + i * 0.13)
        d.rounded_rectangle([px0 + w * 0.08, y, px1 - w * 0.08 - (w * 0.14 if i % 2 else 0), y + w * 0.045], radius=int(w * 0.02), fill=LINE)
    # 빨간 채점 동그라미
    cx, cy, r = px1 - w * 0.02, py0 + w * 0.20, w * 0.20
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=int(w * 0.06))
    return im


def save(im: Image.Image, size: int, name: str):
    im.resize((size, size), Image.LANCZOS).save(OUT / name)


OUT.mkdir(exist_ok=True)
rounded = draw(full_bleed=False, safe=0.86)
bleed = draw(full_bleed=True, safe=0.86)
mask = draw(full_bleed=True, safe=0.66)  # 안드로이드 마스크(원·물방울)에 잘리지 않게 가운데 66%
save(rounded, 192, "icon-192.png")
save(rounded, 512, "icon-512.png")
save(mask, 512, "maskable-512.png")
save(bleed.convert("RGB"), 180, "apple-touch-icon.png")  # iOS는 투명 배경을 검게 칠하므로 꽉 채움
save(rounded, 32, "favicon-32.png")
print("아이콘 저장:", ", ".join(sorted(p.name for p in OUT.glob("*.png"))))
