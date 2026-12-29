#!/usr/bin/env python3
"""개인정보 차단 게이트.

차단 목록은 코드에 두지 않는다. config/privacy.private.json 을 읽는다.
그 파일이 없으면 통과시키지 않는다(exit 2). 목록이 없는데 통과하면 규칙이 없는 것과 같기 때문이다.

사용:
  python3 tools/check_privacy.py <file> [file ...]
  python3 tools/check_privacy.py --text "검사할 문장"

종료 코드:
  0 = 위반 0건
  1 = 위반 있음
  2 = 비공개 설정 없음 / 사용법 오류
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = os.path.join(ROOT, "config", "privacy.private.json")
EXAMPLE = os.path.join(ROOT, "config", "privacy.example.json")


def load_patterns(path: str) -> list[tuple[str, re.Pattern]]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for item in data.get("patterns", []):
        name = item.get("name") or "unnamed"
        pat = item.get("pattern")
        if not pat:
            continue
        out.append((name, re.compile(pat, re.IGNORECASE)))
    return out


def scan_text(label: str, text: str, pats: list[tuple[str, re.Pattern]]) -> list[str]:
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, rx in pats:
            if rx.search(line):
                # 값은 출력하지 않는다. 어떤 항목이 걸렸는지만 남긴다.
                hits.append(f"{label}:{lineno} [{name}]")
    return hits


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--text", default=None)
    ap.add_argument("--private", default=PRIVATE, help="차단 목록 경로 (기본 config/privacy.private.json). 테스트용으로만 바꾼다.")
    args = ap.parse_args()

    if not os.path.exists(args.private):
        print(f"BLOCKED: {os.path.relpath(args.private, ROOT)} 이 없습니다.")
        print(f"  예시 파일: {os.path.relpath(EXAMPLE, ROOT)}")
        print("  비공개 목록은 공개 저장소에 올리지 말고 team_inbox로만 주고받습니다.")
        return 2
    pats = load_patterns(args.private)
    if not pats:
        print("BLOCKED: 비공개 목록이 비어 있습니다. 빈 목록으로 통과시키지 않습니다.")
        return 2

    hits: list[str] = []
    if args.text is not None:
        hits += scan_text("<text>", args.text, pats)
    for path in args.files:
        if not os.path.exists(path):
            print(f"BLOCKED: 파일 없음 {path}")
            return 2
        with open(path, encoding="utf-8", errors="ignore") as f:
            hits += scan_text(os.path.basename(path), f.read(), pats)

    if hits:
        print(f"FAIL: 개인정보 의심 {len(hits)}건")
        for h in hits[:30]:
            print("  -", h)
        return 1
    print(f"PASS: 위반 0건 ({len(args.files)}개 파일)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
