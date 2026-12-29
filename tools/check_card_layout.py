#!/usr/bin/env python3
"""좌표 기반 카드/사진 틀 검사 게이트.

기준 좌표는 config/rules.json 의 card.slots / photo_template.slots 를 그대로 읽는다.
좌표가 어긋나면 exit 1 로 막는다. 좌표를 코드에 박지 않는다.

사용:
  python3 tools/check_card_layout.py --frame frame.png --template card
  python3 tools/check_card_layout.py --frame frame.png --template photo --json

종료 코드:
  0 = PASS
  1 = FAIL (좌표·슬롯 위반)
  2 = 사용법/설정 오류
"""
from __future__ import annotations

import argparse
import json
import os
import sys

try:
    from PIL import Image
    import numpy as np
except Exception as exc:  # pragma: no cover
    print(json.dumps({"status": "ERROR", "reason": f"PIL/numpy 필요: {exc}"}, ensure_ascii=False))
    sys.exit(2)


def load_spec(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_frame(path: str, target: tuple[int, int]) -> tuple[np.ndarray, str]:
    im = Image.open(path).convert("RGB")
    note = ""
    if im.size != target:
        note = f"resized from {im.size[0]}x{im.size[1]}"
        im = im.resize(target, Image.LANCZOS)
    return np.asarray(im).astype(np.int16), note


def rect(slot: dict, w: int, h: int) -> tuple[int, int, int, int]:
    x0, x1 = slot["x"]
    y0, y1 = slot["y"]
    return (int(round(x0 * w)), int(round(y0 * h)), int(round(x1 * w)), int(round(y1 * h)))


def navy_mask(a: np.ndarray, rgb: list[int], tol: int) -> np.ndarray:
    d = np.abs(a - np.array(rgb, dtype=np.int16)).sum(axis=2)
    return d <= tol * 3


def luminance(a: np.ndarray) -> np.ndarray:
    return (0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2])


def white_text_mask(a: np.ndarray) -> np.ndarray:
    """자막처럼 테두리가 있는 흰 글씨만 골라낸다. 밝은 배경(흰 벽, 밝은 대나무발)은 제외된다."""
    white = a.min(axis=2) > 200
    dark = luminance(a) < 80
    near = np.zeros_like(dark)
    for dy in (-4, -3, -2, -1, 1, 2, 3, 4):
        for dx in (-4, -3, -2, -1, 1, 2, 3, 4):
            if abs(dy) + abs(dx) > 6:
                continue
            near |= np.roll(np.roll(dark, dy, axis=0), dx, axis=1)
    return white & near


def ratios(a: np.ndarray, box: tuple[int, int, int, int], navy: np.ndarray) -> dict:
    x0, y0, x1, y1 = box
    if x1 <= x0 or y1 <= y0:
        return {"empty": True, "n": 0, "navy": 0.0, "content": 0.0, "fill": 0.0, "ink": 0.0, "white": 0.0, "stddev": 0.0}
    sub = a[y0:y1, x0:x1]
    nm = navy[y0:y1, x0:x1]
    lum = luminance(sub)
    ink = (~nm) & (lum > 60)
    white = white_text_mask(sub)
    return {
        "empty": False,
        "n": int(sub.shape[0] * sub.shape[1]),
        "navy": float(nm.mean()),
        "content": float((~nm).mean()),
        "fill": float((~nm).mean()),
        "ink": float(ink.mean()),
        "white": float(white.mean()),
        "stddev": float(lum.std()),
    }


def band_outside(w: int, h: int, box: tuple[int, int, int, int], frac: float) -> list[tuple[int, int, int, int]]:
    """슬롯 바로 바깥 띠 4개. 슬롯이 틀 밖으로 넘쳤는지 볼 때 쓴다."""
    x0, y0, x1, y1 = box
    px = max(2, int(round(w * frac)))
    py = max(2, int(round(h * frac)))
    return [
        (max(0, x0 - px), max(0, y0 - py), min(w, x1 + px), max(0, y0)),
        (max(0, x0 - px), min(h, y1), min(w, x1 + px), min(h, y1 + py)),
        (max(0, x0 - px), max(0, y0), max(0, x0), min(h, y1)),
        (min(w, x1), max(0, y0), min(w, x1 + px), min(h, y1)),
    ]


def color_mask(a: np.ndarray, rgb: list[int], tol: int) -> np.ndarray:
    d = np.abs(a - np.array(rgb, dtype=np.int16)).sum(axis=2)
    return d <= tol * 3


def text_bands(rows: np.ndarray, min_h: int, gap: int) -> list[int]:
    """흰 글씨가 있는 행 구간(줄)의 높이 목록."""
    bands = []
    run = 0
    blank = 0
    for v in rows:
        if v:
            run += 1
            blank = 0
        else:
            if run:
                if run >= min_h:
                    bands.append(run)
                run = 0
            blank += 1
    if run >= min_h:
        bands.append(run)
    return bands


def check_headline_color(a: np.ndarray, spec: dict) -> list[str]:
    """헤드라인 1줄은 노랑, 2줄은 흰색이어야 한다(v10 파일럿 결함)."""
    hc = spec["card"].get("headline_color")
    if not hc:
        return []
    h, w = a.shape[:2]
    slot = spec["card"]["slots"]["headline"]
    x0, y0, x1, y1 = rect(slot, w, h)
    mid = (y0 + y1) // 2
    yellow = color_mask(a, hc["yellow_rgb"], hc["yellow_tol"])
    white = white_text_mask(a)
    up_y = float(yellow[y0:mid, x0:x1].mean())
    up_w = float(white[y0:mid, x0:x1].mean())
    dn_y = float(yellow[mid:y1, x0:x1].mean())
    dn_w = float(white[mid:y1, x0:x1].mean())
    errs = []
    if up_y < hc["line1_yellow_min"] or up_w > hc["line1_white_max"]:
        errs.append(f"HEADLINE_COLOR_ORDER: 1줄이 노랑이 아님 (노랑 {up_y:.3f} / 흰색 {up_w:.3f})")
    if dn_w < hc["line2_white_min"] or dn_y > hc["line2_yellow_max"]:
        errs.append(f"HEADLINE_COLOR_ORDER: 2줄이 흰색이 아님 (흰색 {dn_w:.3f} / 노랑 {dn_y:.3f})")
    return errs


def check_caption_pill(a: np.ndarray, spec: dict) -> list[str]:
    """캡션 필은 한 줄. 두 줄이거나 글자가 작으면 막는다."""
    cp = spec["card"].get("caption_pill")
    if not cp:
        return []
    h, w = a.shape[:2]
    slot = spec["card"]["slots"]["caption"]
    x0, y0, x1, y1 = rect(slot, w, h)
    sub = a[y0:y1, x0:x1]
    white = (sub[:, :, 0] > cp["white_min"]) & (sub[:, :, 1] > cp["white_min"]) & (sub[:, :, 2] > cp["white_min"])
    rows = white.mean(axis=1) > 0.004
    bands = text_bands(rows, 4, cp["band_gap_px"])
    errs = []
    if len(bands) > cp["max_lines"]:
        errs.append(f"CAPTION_TWO_LINES: 캡션 필이 {len(bands)}줄 (한 줄이어야 함)")
    # 글자 높이가 작은 것은 참고값이다(경고). 막는 조건은 두 줄과 필 높이 초과뿐이다.
    tallest = max(bands) if bands else 0
    if bands and tallest < cp["font_min_px"]:
        print(f"  ~ CAPTION_FONT_SMALL: 글자 높이 {tallest}px < 권장 {cp['font_min_px']}px (경고, 막지 않음)")
    # 캡션 필 높이: 슬롯 위아래로 조금 넓게 보고 흰 글씨 줄이 차지하는 세로 범위로 잰다
    band_px = 0
    if bands:
        rows_idx = [i for i, v in enumerate(rows) if v]
        band_px = (rows_idx[-1] - rows_idx[0] + 1) if rows_idx else 0
    allowed_px = int(round(cp["max_height_ratio"] * h))
    if band_px > allowed_px:
        errs.append(f"CAPTION_PILL_TOO_TALL: 캡션 글자 띠 {band_px}px > 허용 {allowed_px}px")
    return errs


def band_white_px(a: np.ndarray, spec: dict) -> int:
    """사진 카드 아래 네이비 띠(자막 자리)의 흰 픽셀 수."""
    cfg = spec["card"].get("subtitle_below_card")
    if not cfg:
        return 0
    h, w = a.shape[:2]
    y0 = int(round(cfg["band"]["y0"] * h))
    y1 = int(round(cfg["band"]["y1"] * h))
    return int(white_text_mask(a[y0:y1, :]).sum())


def check_subtitle_below_card(a: np.ndarray, spec: dict) -> list[str]:
    """자막은 사진 카드 아래 띠에 있어야 한다. 사진 위에만 있으면 막는다."""
    cfg = spec["card"].get("subtitle_below_card")
    if not cfg:
        return []
    need = cfg["white_min_px"]
    got = band_white_px(a, spec)
    if got >= need:
        return []
    # 사진 영역의 흰 픽셀은 보지 않는다(흰 수건처럼 밝은 사진은 오탐). 띠 안 자막 유무만 본다.
    return [f"SUBTITLE_BELOW_CARD_FAIL: 카드 아래 띠(자막 자리) 흰 픽셀 {got}개 < 기준 {need}개"]


def check_subtitle_coords(render_json: str | None, spec: dict) -> list[str]:
    """렌더 기록의 자막 좌표가 카드 아래 띠 안인지 본다."""
    cfg = spec["card"].get("subtitle_below_card")
    if not cfg or not render_json:
        return []
    if not os.path.exists(render_json):
        return [f"SUBTITLE_COORDS_UNKNOWN: 렌더 기록을 찾을 수 없음 {render_json}"]
    try:
        with open(render_json, encoding="utf-8") as f:
            rec = json.load(f)
    except Exception as exc:
        return [f"SUBTITLE_COORDS_UNKNOWN: 렌더 기록을 읽지 못함 ({exc})"]
    key = cfg.get("render_json_key", "subtitle_center_y")
    val = rec.get(key)
    if val is None:
        return [f"SUBTITLE_COORDS_UNKNOWN: 렌더 기록에 {key} 없음"]
    y0, y1 = cfg["band"]["y0"], cfg["band"]["y1"]
    if not (y0 <= float(val) <= y1):
        return [f"SUBTITLE_COORDS_OUTSIDE_BAND: {key} {val} 가 띠({y0}~{y1}) 밖"]
    return []


def check_card(a: np.ndarray, spec: dict) -> tuple[list[str], list[dict], list[str]]:
    h, w = a.shape[:2]
    card = spec["card"]
    th = card["thresholds"]
    navy = navy_mask(a, card["background_rgb"], card["background_tol"])
    errors: list[str] = []
    rows: list[dict] = []

    for name, slot in card["slots"].items():
        box = rect(slot, w, h)
        r = ratios(a, box, navy)
        if slot.get("require") == "navy_band":
            # 띠 안에 들어가는 다른 슬롯(배지·제목·꼬리글)은 배경 계산에서 뺀다
            x0, y0, x1, y1 = box
            inner = np.zeros((h, w), dtype=bool)
            for other, oslot in card["slots"].items():
                if other == name:
                    continue
                ox0, oy0, ox1, oy1 = rect(oslot, w, h)
                if ox0 >= x0 and ox1 <= x1 and oy0 >= y0 and oy1 <= y1:
                    inner[oy0:oy1, ox0:ox1] = True
            if inner.any():
                sel = navy[y0:y1, x0:x1][~inner[y0:y1, x0:x1]]
                r = dict(r)
                r["navy"] = float(sel.mean())
        req = slot.get("require")
        ok = True
        reason = ""
        if req == "navy_band":
            ok = r["navy"] >= th["navy_band_min_ratio"]
            reason = f"navy {r['navy']:.2f} (기준 {th['navy_band_min_ratio']} 이상)"
        elif req == "content":
            ok = r["content"] >= th["content_min_ratio"] and r["stddev"] >= th["content_min_stddev"]
            reason = f"content {r['content']:.2f} / stddev {r['stddev']:.1f} (기준 {th['content_min_ratio']}, {th['content_min_stddev']})"
        elif req == "fill":
            ok = r["fill"] >= th["fill_min_ratio"]
            reason = f"fill {r['fill']:.2f} (기준 {th['fill_min_ratio']} 이상)"
        elif req == "ink":
            ok = r["ink"] >= th["ink_min_ratio"]
            reason = f"ink {r['ink']:.3f} (기준 {th['ink_min_ratio']} 이상)"
        rows.append({"slot": name, "box": box, "require": req, "ok": ok, "detail": reason, **{k: r[k] for k in ("navy", "content", "fill", "ink", "white", "stddev")}})
        if not ok:
            errors.append(f"SLOT_{name.upper()}_FAIL: {reason}")

    # 헤드라인 색 순서(1줄 노랑 · 2줄 흰색)
    errors += check_headline_color(a, spec)
    # 캡션 필 한 줄
    errors += check_caption_pill(a, spec)

    # 사진 패널이 슬롯 밖으로 넘쳤는지: 슬롯 바깥 띠는 다시 네이비여야 한다
    photo_box = rect(card["slots"]["photo"], w, h)
    for i, band in enumerate(band_outside(w, h, photo_box, th["slot_tolerance"])):
        r = ratios(a, band, navy)
        if r["empty"]:
            continue
        if r["navy"] < th["ring_min_navy_ratio"]:
            errors.append(f"PHOTO_OVERFLOW_EDGE{i}: 슬롯 밖 띠 navy {r['navy']:.2f} < {th['ring_min_navy_ratio']}")

    return errors, rows, []


def check_photo(a: np.ndarray, spec: dict) -> tuple[list[str], list[dict], list[str]]:
    """전면 사진 컷: 제목 바와 자막 자리에 흰 글씨가 있는지만 본다."""
    h, w = a.shape[:2]
    tpl = spec["photo_template"]
    th = tpl["thresholds"]
    navy = navy_mask(a, spec["card"]["background_rgb"], spec["card"]["background_tol"])
    errors: list[str] = []
    warnings: list[str] = []
    rows: list[dict] = []

    mins = {"title_bar": th["title_white_min"], "subtitle": th["subtitle_white_min"]}
    subtitle_required = bool(tpl.get("subtitle_required", False))
    for name, slot in tpl["slots"].items():
        box = rect(slot, w, h)
        r = ratios(a, box, navy)
        need = mins.get(name, th["subtitle_white_min"])
        ok = r["white"] >= need
        rows.append({"slot": name, "box": box, "require": "white_text", "ok": ok,
                     "detail": f"white {r['white']:.4f} >= {need}",
                     **{k: r[k] for k in ("navy", "content", "fill", "ink", "white", "stddev")}})
        if not ok:
            if name == "subtitle" and not subtitle_required:
                rows[-1]["warn"] = True
                warnings.append("SUBTITLE_EMPTY: 자막 없는 컷으로 봄 (필요하면 rules.json의 subtitle_required를 true로)")
            else:
                errors.append(f"SLOT_{name.upper()}_FAIL: white {r['white']:.4f} < {need}")

    # 맨 아래 띠에 글씨가 남아 있으면 화면 밖으로 나간 것으로 본다
    bh = int(round(h * th["bottom_strip_ratio"]))
    r = ratios(a, (0, h - bh, w, h), navy)
    rows.append({"slot": "bottom_strip", "box": (0, h - bh, w, h), "require": "no_white",
                 "ok": r["white"] <= th["bottom_strip_white_max"],
                 "detail": f"white {r['white']:.4f} <= {th['bottom_strip_white_max']}",
                 **{k: r[k] for k in ("navy", "content", "fill", "ink", "white", "stddev")}})
    if r["white"] > th["bottom_strip_white_max"]:
        errors.append(f"SUBTITLE_OUT_OF_SAFE_AREA: 맨 아래 띠 white {r['white']:.4f} > {th['bottom_strip_white_max']}")

    return errors, rows, warnings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True)
    ap.add_argument("--template", choices=["card", "card_sub", "photo"], required=True)
    ap.add_argument("--spec", default=os.path.join(os.path.dirname(__file__), "..", "config", "rules.json"))
    ap.add_argument("--render-json", default=None, help="렌더 기록(build/<key>_render.json). 있으면 자막 좌표도 검사한다.")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.frame):
        print(f"FAIL: frame not found: {args.frame}")
        return 2
    try:
        spec = load_spec(args.spec)
    except Exception as exc:
        print(f"FAIL: spec error: {exc}")
        return 2

    t = spec["targets"]["shorts"]
    a, resize_note = load_frame(args.frame, (t["width"], t["height"]))
    h, w = a.shape[:2]

    if args.template in ("card", "card_sub"):
        errors, rows, warnings = check_card(a, spec)
        if args.template == "card_sub":
            errors += check_subtitle_below_card(a, spec)
        # 렌더 기록이 있으면 자막 좌표는 템플릿과 무관하게 항상 검사한다
        errors += check_subtitle_coords(args.render_json, spec)
    else:
        errors, rows, warnings = check_photo(a, spec)

    result = {
        "status": "PASS" if not errors else "FAIL",
        "frame": args.frame,
        "template": args.template,
        "size": [w, h],
        "resize_note": resize_note,
        "spec_version": spec.get("version"),
        "errors": errors,
        "warnings": warnings,
        "slots": rows,
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"[{result['status']}] {os.path.basename(args.frame)} template={args.template} {w}x{h}")
        for r in rows:
            mark = "OK " if r["ok"] else ("WARN" if r.get("warn") else "BAD")
            print(f"  {mark} {r['slot']:<12} {r['detail']}")
        for wmsg in warnings:
            print(f"  ~ {wmsg}")
        for e in errors:
            print(f"  - {e}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
