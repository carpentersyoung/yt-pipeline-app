#!/usr/bin/env python3
"""렌더 직후 자동으로 도는 게이트 묶음.

순서: 컷 프레임 추출 → 컷마다 좌표 게이트 → 결과 보고서 JSON + 영수증 JSON.
렌더 스크립트 마지막 줄에서 이걸 부르고, 종료 코드가 1이면 다음 단계(검수·게시)로 넘기지 않는다.

사용:
  python3 tools/post_render_gate.py --video out.mp4 --srt out.srt --template auto \
      --task-id SHORTS-TOWEL-V9 --agent 인스팅트

산출:
  <video 폴더>/gate_report_<이름>.json   컷별 결과
  <video 폴더>/receipt_<task_id>_STAGE4_POST_RENDER.json   영수증(SSOT v1.1 형식)

종료 코드:
  0 = 전 컷 통과
  1 = 어긋난 컷 있음
  2 = 실행 오류(파일 없음 등)
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--srt", default=None)
    ap.add_argument("--times", default=None)
    ap.add_argument("--every", type=float, default=None)
    ap.add_argument("--template", choices=["card", "card_sub", "photo", "auto"], default="auto")
    ap.add_argument("--task-id", default="UNSPECIFIED")
    ap.add_argument("--agent", default="인스팅트")
    ap.add_argument("--frames-dir", default=None)
    ap.add_argument("--job-id", default=None, help="<YYYYMMDD>_<key>_v<N> 형식. 주면 data/episodes/<job_id>/ 아래에 남긴다.")
    ap.add_argument("--out-dir", default=None, help="기본값: 이 저장소의 data/episodes")
    ap.add_argument("--copy-video", action="store_true", help="mp4도 <job_id>/<job_id>.mp4 로 복사한다")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.video):
        print(f"FAIL: video not found: {args.video}")
        return 2

    video_dir = os.path.dirname(os.path.abspath(args.video))
    base = os.path.splitext(os.path.basename(args.video))[0]
    frames_dir = args.frames_dir or os.path.join(video_dir, f"{base}_cutframes")

    cmd = [sys.executable, os.path.join(HERE, "extract_cut_frames.py"),
           "--video", args.video, "--template", args.template, "--out", frames_dir, "--json"]
    if args.srt:
        cmd += ["--srt", args.srt]
    elif args.times:
        cmd += ["--times", args.times]
    elif args.every:
        cmd += ["--every", str(args.every)]
    else:
        print("FAIL: --srt 또는 --times 또는 --every 중 하나가 필요합니다")
        return 2

    proc = subprocess.run(cmd, capture_output=True, text=True)
    try:
        result = json.loads(proc.stdout)
    except Exception:
        print("FAIL: 컷 게이트 결과를 읽지 못했습니다")
        print(proc.stdout[-800:])
        print(proc.stderr[-800:])
        return 2

    video_sha = sha256_file(args.video)
    now = datetime.datetime.now(KST).isoformat(timespec="seconds")
    report = {
        "stage": "STAGE4_POST_RENDER",
        "task_id": args.task_id,
        "video": os.path.basename(args.video),
        "video_sha256": video_sha,
        "srt": os.path.basename(args.srt) if args.srt else None,
        "template": args.template,
        "spec_version": result.get("spec_version"),
        "checked_at_kst": now,
        "status": result.get("status"),
        "cuts_checked": result.get("cuts_checked"),
        "failed": result.get("failed"),
        "results": result.get("results", []),
    }
    job_dir = None
    if args.job_id:
        out_root = args.out_dir or os.path.join(os.path.dirname(HERE), "data", "episodes")
        job_dir = os.path.join(out_root, args.job_id)
        os.makedirs(job_dir, exist_ok=True)
    report_path = os.path.join(job_dir or video_dir, "gate_report.json" if job_dir else f"gate_report_{base}.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)

    report["job_id"] = args.job_id
    report["video"] = os.path.abspath(args.video)
    if job_dir:
        with open(os.path.join(job_dir, "source.json"), "w", encoding="utf-8") as f:
            json.dump({
                "job_id": args.job_id,
                "video": os.path.abspath(args.video),
                "video_sha256": sha256_file(args.video),
                "srt": os.path.abspath(args.srt) if args.srt else None,
                "template": args.template,
                "agent": args.agent,
                "created_at": datetime.datetime.now(KST).isoformat(timespec="seconds"),
            }, f, ensure_ascii=False, indent=1)
        if args.copy_video:
            import shutil
            shutil.copy2(args.video, os.path.join(job_dir, f"{args.job_id}.mp4"))
    receipt = {
        "task_id": args.task_id,
        "stage": "STAGE4_POST_RENDER",
        "checker_agent": args.agent,
        "script_version": "post_render_gate.py@sha256:" + sha256_file(os.path.abspath(__file__))[:16],
        "input_file_sha256": video_sha,
        "result": "PASS" if result.get("status") == "PASS" else "FAIL",
        "timestamp_kst": now,
        "report_file": os.path.basename(report_path),
    }
    receipt_path = os.path.join(job_dir or video_dir, f"receipt_{args.job_id or args.task_id}_STAGE4_POST_RENDER.json")
    with open(receipt_path, "w", encoding="utf-8") as f:
        json.dump(receipt, f, ensure_ascii=False, indent=1)

    if args.json:
        print(json.dumps({"report": report_path, "receipt": receipt_path, "status": report["status"],
                          "cuts_checked": report["cuts_checked"], "failed": report["failed"]},
                         ensure_ascii=False, indent=1))
    else:
        print(f"[{report['status']}] {report['video']} · 컷 {report['cuts_checked']}개 · 어긋남 {report['failed']}개")
        for r in report["results"]:
            if r["status"] != "PASS":
                print(f"  FAIL cut {r['cut']} @{r['time']:.2f}s")
                for e in r["errors"][:3]:
                    print(f"        - {e}")
        print(f"  보고서: {report_path}")
        print(f"  영수증: {receipt_path}")

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
