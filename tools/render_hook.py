#!/usr/bin/env python3
"""render_short.py 마지막에 붙이는 후처리 훅.

영상 쪽 규칙(2026-12-29 확정)에 맞춰 부른다.
  python3 render_short.py <key> <timing.json> <out.mp4> [brand] [title]   (cwd=/workspace/longform/shorts)
  - 영상 경로: argv[3] 그대로
  - 자막 SRT: 파일명에서 `_세로_1080x1920.mp4` -> `_자막.srt`, 없으면 확장자만 .srt 로
  - 작업ID: <YYYYMMDD>_<key>_v<N>  (예: 20261229_cartax_v10). 롱폼은 ep1_ 접두사
  - 영수증: data/episodes/<job_id>/gate_report.json

render_short.py 에 넣을 줄(렌더가 끝난 직후, 성공 보고 전):
    from tools.render_hook import after_render
    rc = after_render(video_path=out_mp4, key=key, job_id=job_id, agent="영상")
    if rc != 0:
        sys.exit(rc)   # 좌표 게이트에서 막히면 성공으로 보고하지 않는다
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GATE = os.path.join(HERE, "post_render_gate.py")


def srt_for(video: str) -> str | None:
    """영상 파일명 규칙으로 자막 경로를 찾는다. 없으면 None."""
    base = os.path.basename(video)
    d = os.path.dirname(os.path.abspath(video))
    cands = []
    if "_세로_1080x1920.mp4" in base:
        cands.append(os.path.join(d, base.replace("_세로_1080x1920.mp4", "_자막.srt")))
    cands.append(os.path.splitext(video)[0] + ".srt")
    for c in cands:
        if os.path.exists(c):
            return c
    return None


def after_render(video_path: str, key: str, job_id: str, agent: str = "영상",
                 template: str = "auto", out_dir: str | None = None) -> int:
    """렌더 직후 게이트를 돌린다. 반환값 0이면 통과, 1이면 막힘."""
    if not os.path.exists(video_path):
        print(f"[hook] 영상이 없습니다: {video_path}")
        return 2
    srt = srt_for(video_path)
    cmd = [sys.executable, GATE, "--video", video_path, "--template", template,
           "--job-id", job_id, "--agent", agent]
    if srt:
        cmd += ["--srt", srt]
    if out_dir:
        cmd += ["--out-dir", out_dir]
    print("[hook] 게이트 실행:", " ".join(cmd))
    return subprocess.call(cmd)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--job-id", required=True)
    ap.add_argument("--agent", default="영상")
    ap.add_argument("--template", default="auto", choices=["card", "photo", "auto"])
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    return after_render(a.video, a.key, a.job_id, a.agent, a.template, a.out_dir)


if __name__ == "__main__":
    sys.exit(main())
