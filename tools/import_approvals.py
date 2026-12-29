#!/usr/bin/env python3
"""team_inbox에 쌓인 승인·반려 기록 JSON을 한 파일로 모은다.

승인 원본은 team_inbox 다. 이 도구는 원본을 만들지 않고, 화면이 읽을 사본만 만든다.
사본을 새로 만들려면 team_inbox에서 기록 파일을 내려받아 이 도구에 넘긴다.

사용:
  python3 tools/import_approvals.py --in <파일 또는 폴더> [--out data/approvals.json] [--dry-run]

종료 코드:
  0 = 정상
  1 = 형식이 틀린 기록이 있음
  2 = 사용법 오류
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

REQUIRED = ("episode", "episode_key", "cut", "action", "actor", "at")
ACTIONS = {"승인", "반려"}

# 파일 이름 규칙: approval_<편키>_<컷번호>_<승인|반려>_<YYYYMMDD-HHMM>.json
# 이름만 보고 편·컷·판정·시각을 알 수 있어야 나중에 원본을 찾을 수 있다.
NAME_RE = re.compile(r"^approval_(?P<ep>[a-z0-9][a-z0-9_-]*)_(?P<cut>\d+)_(?P<action>승인|반려)_(?P<ts>\d{8}-\d{4})\.json$")


def name_of(rec: dict) -> str:
    """기록 내용으로 규칙에 맞는 파일 이름을 만든다."""
    at = str(rec.get("at", ""))
    stamp = at[0:10].replace("-", "") + "-" + at[11:16].replace(":", "")
    return f"approval_{rec.get('episode_key','episode')}_{rec.get('cut','0')}_{rec.get('action','')}_{stamp}.json"


def read_records(path: str) -> list[tuple[dict, str]]:
    """(기록, 파일 이름) 목록. 이름 규칙 검사에 파일 이름이 필요하다."""
    if os.path.isdir(path):
        out = []
        for name in sorted(os.listdir(path)):
            if name.lower().endswith(".json"):
                out += read_records(os.path.join(path, name))
        return out
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    rows = data if isinstance(data, list) else [data]
    return [(r, os.path.basename(path)) for r in rows]


def validate(rec: dict, filename: str | None = None) -> list[str]:
    problems = []
    for key in REQUIRED:
        if key not in rec or rec[key] in (None, ""):
            problems.append(f"{key} 없음")
    if rec.get("action") and rec["action"] not in ACTIONS:
        problems.append(f"action 값이 {rec['action']} (승인 또는 반려여야 함)")
    try:
        if int(rec.get("cut", 0)) <= 0:
            problems.append("cut 은 1 이상")
    except Exception:
        problems.append("cut 이 숫자가 아님")
    if rec.get("action") == "반려" and not str(rec.get("memo", "")).strip():
        problems.append("반려인데 memo 없음")
    if rec.get("episode_key") and not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", str(rec["episode_key"])):
        problems.append("episode_key 는 영소문자·숫자·_·- 만 (예: towel_v9)")
    if filename and not problems:
        want = name_of(rec)
        if filename != want:
            problems.append(f"파일 이름이 규칙과 다름: 지금 {filename} → 규칙 {want}")
        m = NAME_RE.match(filename)
        if not m:
            problems.append(f"파일 이름 형식 위반: approval_<편키>_<컷번호>_<승인|반려>_<YYYYMMDD-HHMM>.json (지금 {filename})")
    return problems


def key_of(rec: dict) -> str:
    return "|".join(str(rec.get(k, "")) for k in ("episode", "cut", "action", "at"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "approvals.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.src):
        print(f"FAIL: 경로 없음 {args.src}")
        return 2
    try:
        incoming = read_records(args.src)
    except Exception as exc:
        print(f"FAIL: 읽기 실패 {exc}")
        return 2

    bad = []
    good = []
    for rec, fname in incoming:
        problems = validate(rec, fname)
        if problems:
            bad.append({"record": rec, "problems": problems})
        else:
            good.append(rec)

    existing = []
    if os.path.exists(args.out):
        try:
            with open(args.out, encoding="utf-8") as f:
                existing = json.load(f)
        except Exception:
            existing = []

    merged = {key_of(r): r for r in existing}
    for r in good:
        merged[key_of(r)] = r
    rows = sorted(merged.values(), key=lambda r: str(r.get("at", "")))

    print(f"새 기록 {len(good)}건, 형식 오류 {len(bad)}건, 합계 {len(rows)}건")
    for b in bad[:10]:
        print(f"  - {b['record'].get('episode','?')} {b['record'].get('cut','?')}번: {', '.join(b['problems'])}")

    if args.dry_run:
        print("(dry-run: 파일을 쓰지 않았습니다)")
        return 0 if not bad else 1

    if good:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print(f"썼습니다: {args.out}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
