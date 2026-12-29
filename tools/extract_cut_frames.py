#!/usr/bin/env python3
"""mp4 한 편에서 컷 프레임을 뽑아 좌표 게이트를 컷마다 건다.

자막 파일(srt)이 있으면 자막 한 줄의 가운데 시각을 그 컷의 대표 시각으로 쓴다.
자막이 없으면 --times 또는 --every 로 시각을 정한다.

사용:
  python3 tools/extract_cut_frames.py --video a.mp4 --srt a.srt --template photo
  python3 tools/extract_cut_frames.py --video a.mp4 --every 2.0 --template photo
  python3 tools/extract_cut_frames.py --video a.mp4 --times 1.0,5.0 --template card --json

종료 코드:
  0 = 모든 컷 통과 (경고는 통과로 본다)
  1 = 어긋난 컷이 하나 이상
  2 = 사용법/설정/ffmpeg 오류
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import check_card_layout as gate  # noqa: E402

SRT_TIME = re.compile(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})")


def parse_srt(path: str) -> list[tuple[int, float, float, str]]:
    with open(path, encoding="utf-8-sig", errors="ignore") as f:
        text = f.read()
    blocks = re.split(r"\n\s*\n", text.strip())
    rows = []
    for b in blocks:
        lines = [l for l in b.splitlines() if l.strip()]
        if not lines:
            continue
        m = None
        idx = 0
        for i, l in enumerate(lines[:2]):
            m = SRT_TIME.search(l)
            if m:
                idx = i
                break
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        caption = " ".join(lines[idx + 1:]).strip()
        rows.append((len(rows) + 1, start, end, caption))
    return rows


def classify_template(a, spec: dict) -> str:
    """카드 컷인지 사진 컷인지 가른다.

    카드 컷은 위아래 띠가 네이비이고, 사진 패널 좌우에 네이비 여백이 남아 경계가 뚜렷하다.
    어두운 사진 컷은 위아래가 우연히 네이비 범위에 들어와도 경계가 없다(실측: 카드 225·252, 어두운 사진 0~8).
    """
    h, w = a.shape[:2]
    navy = gate.navy_mask(a, spec["card"]["background_rgb"], spec["card"]["background_tol"])
    top = gate.ratios(a, (0, 0, w, int(h * 0.10)), navy)["navy"]
    bottom = gate.ratios(a, (0, int(h * 0.85), w, h), navy)["navy"]
    if top < 0.75 or bottom < 0.75:
        return "photo"
    y0, y1 = int(h * 0.208) + 30, int(h * 0.753) - 30
    if y1 <= y0:
        return "photo"
    jumps = []
    for x_out, x_in in ((int(w * 0.009), int(w * 0.056)), (int(w * 0.991), int(w * 0.944))):
        mo = a[y0:y1, max(0, x_out - 8):x_out + 8].reshape(-1, 3).mean(0)
        mi = a[y0:y1, max(0, x_in - 8):x_in + 8].reshape(-1, 3).mean(0)
        jumps.append(float(abs(mo - mi).sum()))
    if min(jumps) < 60:
        return "photo"
    # 카드 아래 띠(또는 사진 아래쪽)에 자막이 있으면 v12식 card_sub 로 본다
    cfg = spec["card"].get("subtitle_below_card")
    if cfg:
        need = cfg["white_min_px"]
        if gate.band_white_px(a, spec) >= need:
            return "card_sub"

    return "card"


def grab(video: str, t: float, out: str) -> bool:
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--srt", default=None)
    ap.add_argument("--times", default=None, help="쉼표로 구분한 초")
    ap.add_argument("--every", type=float, default=None, help="초 간격으로 균등 추출")
    ap.add_argument("--template", choices=["card", "card_sub", "photo", "auto"], required=True,
                    help="auto: 위 10%% 띠와 아래 15%% 띠가 모두 네이비면 카드 컷, 아니면 사진 컷. 애매하면 --template card|photo 로 직접 지정")
    ap.add_argument("--spec", default=os.path.join(HERE, "..", "config", "rules.json"))
    ap.add_argument("--out", default=None, help="프레임 저장 폴더 (기본: 작업폴더/cut_frames)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.video):
        print(f"FAIL: video not found: {args.video}")
        return 2
    try:
        spec = gate.load_spec(args.spec)
    except Exception as exc:
        print(f"FAIL: spec error: {exc}")
        return 2

    targets: list[tuple[int, float, str]] = []
    if args.srt:
        if not os.path.exists(args.srt):
            print(f"FAIL: srt not found: {args.srt}")
            return 2
        for n, start, end, cap in parse_srt(args.srt):
            targets.append((n, round((start + end) / 2, 3), cap))
    elif args.times:
        for i, t in enumerate(args.times.split(","), 1):
            targets.append((i, float(t.strip()), ""))
    elif args.every:
        dur = float(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", args.video],
            capture_output=True, text=True).stdout.strip() or 0)
        if dur <= 0:
            print("FAIL: 길이를 읽지 못했습니다")
            return 2
        t = args.every / 2
        i = 1
        while t < dur:
            targets.append((i, round(t, 3), ""))
            i += 1
            t += args.every
    else:
        print("FAIL: --srt 또는 --times 또는 --every 중 하나가 필요합니다")
        return 2

    if not targets:
        print("FAIL: 검사할 시각이 없습니다")
        return 2

    out_dir = args.out or os.path.join(os.getcwd(), "cut_frames")
    os.makedirs(out_dir, exist_ok=True)

    tw, th = spec["targets"]["shorts"]["width"], spec["targets"]["shorts"]["height"]
    results = []
    failed = 0
    for n, t, cap in targets:
        frame = os.path.join(out_dir, f"cut_{n:03d}.png")
        if not grab(args.video, t, frame):
            results.append({"cut": n, "time": t, "frame": frame, "status": "ERROR", "errors": ["frame_grab_failed"], "warnings": []})
            failed += 1
            continue
        a, note = gate.load_frame(frame, (tw, th))
        tpl = args.template
        if tpl == "auto":
            tpl = classify_template(a, spec)
        if tpl in ("card", "card_sub"):
            errors, rows, warnings = gate.check_card(a, spec)
            if tpl == "card_sub":
                errors += gate.check_subtitle_below_card(a, spec)
        else:
            errors, rows, warnings = gate.check_photo(a, spec)
        if errors:
            failed += 1
        results.append({
            "cut": n, "time": t, "caption": cap, "frame": frame, "template": tpl,
            "status": "PASS" if not errors else "FAIL",
            "errors": errors, "warnings": warnings,
        })

    summary = {
        "video": args.video,
        "template": args.template,
        "cuts_checked": len(results),
        "failed": failed,
        "status": "PASS" if failed == 0 else "FAIL",
        "spec_version": spec.get("version"),
        "results": results,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    else:
        print(f"[{summary['status']}] {os.path.basename(args.video)} · 컷 {len(results)}개 · 어긋남 {failed}개")
        for r in results:
            mark = "OK  " if r["status"] == "PASS" else "FAIL"
            warn = (" 경고 " + str(len(r["warnings"]))) if r["warnings"] else ""
            print(f"  {mark} cut {r['cut']:>2} @{r['time']:>6.2f}s {r.get('template',''):<5}{warn}")
            for e in r["errors"][:3]:
                print(f"        - {e}")
        print(f"  프레임 폴더: {out_dir}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
