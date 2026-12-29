#!/usr/bin/env python3
"""테스트용 합성 프레임 생성기.

실제 영상 없이도 좌표 게이트가 도는지 확인하려고 만든다.
- good_card.png            : 규칙대로 만든 네이비 3단 카드
- bad_card_no_photo.png    : 사진 슬롯이 비어 있음
- bad_card_shifted.png     : 사진 패널이 슬롯보다 아래로 밀림
- bad_card_headline_swapped.png   : 헤드라인 1줄 흰색·2줄 노랑(v10 결함 재현)
- bad_card_caption_two_lines.png  : 캡션 필에 작은 글씨 두 줄(v10 결함 재현)
- good_photo.png           : 전면 사진 + 위 제목 + 아래 자막
- bad_photo_subtitle_low.png : 자막이 안전 구역 밖(맨 아래)으로 내려감
"""
from __future__ import annotations

import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H = 1080, 1920


def spec() -> dict:
    with open(os.path.join(ROOT, "config", "rules.json"), encoding="utf-8") as f:
        return json.load(f)


def font(size: int):
    for path in (
        os.path.expanduser("~/.fonts/NotoSansKR-Regular.otf"),
        "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_font(draw, text: str, max_w: float, start: int, min_size: int = 18):
    """슬롯 폭에 맞춰 글자 크기를 줄인다."""
    size = start
    while size > min_size:
        f = font(size)
        try:
            w = draw.textlength(text, font=f)
        except Exception:
            w = size * len(text) * 0.6
        if w <= max_w:
            return f
        size -= 2
    return font(min_size)


def navy_canvas(s: dict) -> Image.Image:
    return Image.new("RGB", (W, H), tuple(s["card"]["background_rgb"]))


def draw_card(s: dict, photo: bool = True, photo_dy: int = 0, headline: bool = True,
              headline_order: str = "yw", caption_lines: int = 1,
              caption_font_ratio: float = 0.5) -> Image.Image:
    im = navy_canvas(s)
    d = ImageDraw.Draw(im)
    slots = s["card"]["slots"]

    def box(name, dx=0, dy=0):
        x0, x1 = slots[name]["x"]
        y0, y1 = slots[name]["y"]
        return (x0 * W, y0 * H + dy, x1 * W, y1 * H + dy)

    # 배지
    bx0, by0, bx1, by1 = box("badge")
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=int((by1 - by0) / 2), fill=(250, 211, 58))

    if headline:
        hx0, hy0, hx1, hy1 = box("headline")
        maxw = (hx1 - hx0) * 0.98
        yellow = (250, 211, 58)
        white = (255, 255, 255)
        colors = (yellow, white) if headline_order == "yw" else (white, yellow)
        for i, (txt, color) in enumerate((("물건을 못 버리는 진짜 이유", colors[0]),
                                          ("아까움이 아니라 보유 효과", colors[1]))):
            f = fit_font(d, txt, maxw, int((hy1 - hy0) * 0.42))
            d.text((hx0, hy0 + (hy1 - hy0) * (0.02 + 0.50 * i)), txt, font=f, fill=color)

    if photo:
        px0, py0, px1, py1 = box("photo", dy=photo_dy)
        rng = np.random.default_rng(7)
        noise = (rng.random((int(py1 - py0), int(px1 - px0), 3)) * 120 + 60).astype("uint8")
        im.paste(Image.fromarray(noise), (int(px0), int(py0)))
        d.rounded_rectangle([px0, py0, px1, py1], radius=18, outline=(60, 70, 90), width=3)

        cx0, cy0, cx1, cy1 = box("caption")
        d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=10, fill=(250, 211, 58))
        # 캡션 필 글씨: 기본은 한 줄. 두 줄 시험용은 작은 글씨로 두 줄을 넣는다.
        fh = int((cy1 - cy0) * caption_font_ratio)
        if caption_lines == 1:
            cf = fit_font(d, "자료 사진", (cx1 - cx0) * 0.9, fh)
            d.text((cx0 + 10, cy0 + (cy1 - cy0 - fh) * 0.45), "자료 사진", font=cf, fill=(255, 255, 255))
        else:
            cf = fit_font(d, "자료 사진 출처", (cx1 - cx0) * 0.9, max(12, int(fh * 0.55)))
            d.text((cx0 + 10, cy0 + 4), "자료 사진", font=cf, fill=(255, 255, 255))
            d.text((cx0 + 10, cy0 + 4 + int(fh * 0.55) + 6), "출처 표기", font=cf, fill=(255, 255, 255))
        sx0, sy0, sx1, sy1 = box("source")
        d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=8, fill=(35, 45, 65))
        d.text((sx0 + 8, sy0 + 4), "자료 사진", font=font(int((sy1 - sy0) * 0.7)), fill=(230, 230, 230))

    fx0, fy0, fx1, fy1 = box("footer_text")
    ftxt = "그냥 잘 늙어가자꾸나 · @justagewell"
    f = fit_font(d, ftxt, (fx1 - fx0) * 0.98, int((fy1 - fy0) * 0.9))
    d.text((fx0, fy0), ftxt, font=f, fill=(150, 160, 180))
    return im


def draw_card_sub(s: dict, subtitle_on_photo: bool = False) -> Image.Image:
    """v12식: 사진 카드 + 그 아래 네이비 띠 자막. subtitle_on_photo=True 면 사진 위에만 자막을 둔다(결함)."""
    im = draw_card(s)
    d = ImageDraw.Draw(im)
    text = "수건은 한 주에 한 번만 빨면 충분하다"
    cfg = s["card"]["subtitle_below_card"]
    y0 = cfg["band"]["y0"] * H
    y1 = cfg["band"]["y1"] * H
    f = fit_font(d, text, 0.86 * W, int((y1 - y0) * 0.42))
    if subtitle_on_photo:
        slots = s["card"]["slots"]
        py1 = slots["photo"]["y"][1] * H
        ty = py1 - (py1 - slots["photo"]["y"][0] * H) * 0.18
    else:
        ty = y0 + (y1 - y0) * 0.42
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3):
            d.text((0.07 * W + dx, ty + dy), text, font=f, fill=(0, 0, 0))
    d.text((0.07 * W, ty), text, font=f, fill=(255, 255, 255))
    return im


def draw_photo(s: dict, subtitle_low: bool = False) -> Image.Image:
    rng = np.random.default_rng(11)
    im = Image.fromarray((rng.random((H, W, 3)) * 90 + 90).astype("uint8"))
    d = ImageDraw.Draw(im)
    t = s["photo_template"]["slots"]
    x0, x1 = t["title_bar"]["x"]
    y0, y1 = t["title_bar"]["y"]
    tf = fit_font(d, "수건, 언제 버릴까", (x1 - x0) * W * 0.6, int((y1 - y0) * H * 0.8))
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3):
            d.text((x0 * W + dx, y0 * H + dy), "수건, 언제 버릴까", font=tf, fill=(0, 0, 0))
    d.text((x0 * W, y0 * H), "수건, 언제 버릴까", font=tf, fill=(255, 255, 255))

    if subtitle_low:
        ty = 0.975 * H
    else:
        ty = t["subtitle"]["y"][0] * H
    f = fit_font(d, "욕실 수건은 한 주에 한 번만", 0.84 * W, 58)
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3):
            d.text((0.08 * W + dx, ty + dy), "욕실 수건은 한 주에 한 번만", font=f, fill=(0, 0, 0))
            d.text((0.08 * W + dx, ty + 70 + dy), "빨면 충분하다고 생각했다.", font=f, fill=(0, 0, 0))
    d.text((0.08 * W, ty), "욕실 수건은 한 주에 한 번만", font=f, fill=(255, 255, 255))
    d.text((0.08 * W, ty + 70), "빨면 충분하다고 생각했다.", font=f, fill=(255, 255, 255))
    return im


def main() -> int:
    s = spec()
    out = os.path.join(ROOT, "tests", "frames")
    os.makedirs(out, exist_ok=True)
    files = {
        "good_card.png": draw_card(s),
        "bad_card_no_photo.png": draw_card(s, photo=False),
        "bad_card_shifted.png": draw_card(s, photo_dy=90),
        "bad_card_headline_swapped.png": draw_card(s, headline_order="wy"),
        "bad_card_caption_two_lines.png": draw_card(s, caption_lines=2, caption_font_ratio=0.35),
        "good_card_sub.png": draw_card_sub(s),
        "bad_card_sub_on_photo.png": draw_card_sub(s, subtitle_on_photo=True),
        "good_photo.png": draw_photo(s),
        "bad_photo_subtitle_low.png": draw_photo(s, subtitle_low=True),
    }
    for name, im in files.items():
        p = os.path.join(out, name)
        im.save(p)
        print("wrote", os.path.relpath(p, ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
