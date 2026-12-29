#!/usr/bin/env python3
"""렌더 직후 게이트를 부르는 훅. 영상 쪽 계약(2026-12-29 확정)에 맞춘다.

영상 쪽 계약
  1) 렌더: cd /workspace/longform/shorts && python3 render_short.py <key> build/<key>_timing.json <out.mp4> "<brand>" "<title>" --job-id <job_id>
  2) 게이트: python3 gate_short.py <out.mp4> <out_자막.srt> --standard --render-json build/<key>_render.json --expect-brand "<brand>" --job-id <job_id>
  3) 게이트가 PASS일 때만 <job_id>.mp4 를 data/episodes/<job_id>/ 로 옮긴다. 게이트는 복사하지 않고 경로만 기록한다.
  4) FAIL이면 종료코드 1.
  게이트는 끝나면 data/episodes/<job_id>/gate_report.json 에
  job_id·generated_at·status·errors·checks·source_mp4·source_sha256·receipt_mp4·gate 를 남긴다.

이 파일이 하는 일은 2)를 정확한 인자로 부르는 것뿐이다. 영상은 건드리지 않는다.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEFAULT_GATE = "/workspace/longform/shorts/gate_short.py"


def srt_for(video: str) -> str | None:
    """영상 파일명 규칙으로 자막 경로를 찾는다. 없으면 None."""
    base = os.path.basename(video)
    d = os.path.dirname(os.path.abspath(video))
    cands = []
    if "_세로_1080x1920.mp4" in base:
        cands.append(os.path.join(d, base.replace("_세로_1080x1920.mp4", "_자막.srt")))
    cands.append(os.path.splitext(os.path.abspath(video))[0] + ".srt")
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def gate_command(video: str, key: str, job_id: str, brand: str, gate_script: str,
                 render_json: str | None = None, srt: str | None = None,
                 standard: bool = True) -> list[str]:
    srt = srt or srt_for(video)
    cmd = [sys.executable, gate_script, video]
    if srt:
        cmd.append(srt)
    if standard:
        cmd.append("--standard")
    cmd += ["--render-json", render_json or f"build/{key}_render.json"]
    if brand:
        cmd += ["--expect-brand", brand]
    cmd += ["--job-id", job_id]
    return cmd


def after_render(video_path: str, key: str, job_id: str, brand: str = "",
                 gate_script: str | None = None, render_json: str | None = None,
                 standard: bool = True, dry_run: bool = False) -> int:
    """게이트를 돌린다. 0=PASS, 1=FAIL, 2=실행 오류."""
    if not os.path.exists(video_path):
        print(f"[hook] 영상이 없습니다: {video_path}")
        return 2
    gs = gate_script or DEFAULT_GATE
    if not os.path.exists(gs):
        print(f"[hook] 게이트 스크립트가 없습니다: {gs}")
        print("[hook] 영상 쪽 작업 폴더에서 실행하거나 --gate-script 로 경로를 주세요.")
        return 2
    cmd = gate_command(video_path, key, job_id, brand, gs, render_json, standard=standard)
    print("[hook] 게이트 실행:", " ".join(cmd))
    if dry_run:
        return 0
    return subprocess.call(cmd)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--job-id", required=True)
    ap.add_argument("--brand", default="")
    ap.add_argument("--gate-script", default=None)
    ap.add_argument("--render-json", default=None)
    ap.add_argument("--no-standard", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="명령만 보여 주고 실행하지 않는다")
    a = ap.parse_args()
    return after_render(a.video, a.key, a.job_id, a.brand, a.gate_script, a.render_json,
                        standard=not a.no_standard, dry_run=a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
