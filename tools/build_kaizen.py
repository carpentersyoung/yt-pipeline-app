#!/usr/bin/env python3
"""data/kaizen.json → data/kaizen.js (화면이 바로 읽는 형태)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(ROOT, "data", "kaizen.json")
out = os.path.join(ROOT, "app", "data", "kaizen.js")
d = json.load(open(src, encoding="utf-8"))
with open(out, "w", encoding="utf-8") as f:
    f.write("/* 자동 생성 — data/kaizen.json 을 고치고 tools/build_kaizen.py 를 돌린다. */\n")
    f.write("window.APP_KAIZEN = ")
    json.dump(d, f, ensure_ascii=False, indent=1)
    f.write(";\n")
print("wrote app/data/kaizen.js")
