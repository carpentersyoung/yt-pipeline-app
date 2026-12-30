#!/usr/bin/env python3
"""설정 JSON을 화면이 바로 읽을 수 있는 JS 파일로 바꾼다.

왜 이렇게 하나: 브라우저에서 file:// 로 열어도 fetch 없이 동작하게 하려고.
원본은 항상 config/*.json 이고, app/data/*.js 는 매번 여기서 다시 만든다(손으로 고치지 않는다).

사용: python3 tools/build_data.py
"""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ROOT, "config")
OUT = os.path.join(ROOT, "app", "data")


def read(name: str):
    with open(os.path.join(CFG, name), encoding="utf-8") as f:
        return json.load(f)


def write_js(name: str, var: str, data) -> None:
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("// 자동 생성 파일. 고치지 말고 config/*.json 을 고친 뒤 tools/build_data.py 를 다시 실행하세요.\n")
        f.write(f"window.{var} = ")
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write(";\n")
    print("wrote", os.path.relpath(path, ROOT))


def build_episodes() -> list[dict]:
    ep_dir = os.path.join(ROOT, "data", "episodes")
    renders = sorted(f for f in os.listdir(ep_dir) if f.startswith("render_"))
    out = []
    for rf in renders:
        key = rf[len("render_"):-len(".json")]
        with open(os.path.join(ep_dir, rf), encoding="utf-8") as f:
            r = json.load(f)
        gate_path = os.path.join(ep_dir, f"gate_{key}.json")
        gate = None
        if os.path.exists(gate_path):
            with open(gate_path, encoding="utf-8") as f:
                gate = json.load(f)
        cuts = []
        for i, p in enumerate(r.get("pictures", []), 1):
            is_video = str(p).startswith("vid:")
            cuts.append({
                "n": i,
                "asset": str(p)[4:] if is_video else os.path.basename(str(p)),
                "kind": "broll" if is_video else "photo",
            })
        g = (gate or {}).get("checks", {})
        out.append({
            "key": key,
            "brand": r.get("brand"),
            "title": r.get("title"),
            "duration": r.get("duration"),
            "broll_cuts": r.get("broll_cuts"),
            "unique": r.get("pictures_unique"),
            "status": (gate or {}).get("status", "NO_GATE"),
            "gate": {
                "lufs": g.get("loudness", {}).get("lufs"),
                "tp": g.get("loudness", {}).get("tp"),
                "tail_silence": g.get("tail", {}).get("tail_silence"),
                "dark_ratio": g.get("dark", {}).get("ratio"),
                "caption_rows": g.get("captions", {}).get("rows"),
                "pause_min": g.get("pauses", {}).get("min"),
                "formal_lines": len(g.get("register", {}).get("formal_lines", []) or []),
                "title_bar_px": g.get("title_bar", {}).get("bright_px"),
            },
            "cuts": cuts,
        })
    return out


def build_job_episodes() -> list[dict]:
    """data/episodes/<job_id>/gate_report.json 을 읽는다(렌더 훅이 남기는 형식)."""
    ep_dir = os.path.join(ROOT, "data", "episodes")
    out = []
    if not os.path.isdir(ep_dir):
        return out
    for name in sorted(os.listdir(ep_dir)):
        d = os.path.join(ep_dir, name)
        rep = os.path.join(d, "gate_report.json")
        if not os.path.isdir(d) or not os.path.exists(rep):
            continue
        with open(rep, encoding="utf-8") as f:
            r = json.load(f)
        src = {}
        sp = os.path.join(d, "source.json")
        if os.path.exists(sp):
            with open(sp, encoding="utf-8") as f:
                src = json.load(f)
        # 컷별 결과는 이 저장소 게이트 형식(results)에만 있다. 영상 쪽 gate_report 는 checks 로 요약한다.
        cuts = []
        for res in r.get("results", []):
            cuts.append({
                "n": res.get("cut"),
                "asset": os.path.basename(str(res.get("frame", ""))),
                "kind": res.get("template", ""),
                "status": res.get("status"),
                "at": res.get("at"),
            })
        errs = r.get("errors") or []
        out.append({
            "key": name,
            "brand": src.get("brand") or r.get("brand") or name,
            "title": src.get("title") or "",
            "duration": r.get("duration"),
            "status": r.get("status", "NO_GATE"),
            "source": "job_dir",
            "job_id": r.get("job_id") or name,
            "generated_at": r.get("generated_at"),
            "source_mp4": r.get("source_mp4") or (src.get("video") if src else None),
            "source_sha256": r.get("source_sha256"),
            "receipt_mp4": r.get("receipt_mp4"),
            "error_count": len(errs) if isinstance(errs, list) else (1 if errs else 0),
            "errors": errs if isinstance(errs, list) else [str(errs)],
            "gate": {},
            "cuts": cuts,
        })
    return out


def build_approvals():
    path = os.path.join(ROOT, "data", "approvals.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    write_js("config.js", "APP_CONFIG", {
        "rules": read("rules.json"),
        "stages": read("stages.json"),
        "roles": read("role_assignments.json"),
        "rulesTable": read("rules_table.json"),
    })
    write_js("episodes.js", "APP_EPISODES", build_episodes() + build_job_episodes())
    qpath = os.path.join(ROOT, "data", "queue.json")
    if os.path.exists(qpath):
        with open(qpath, encoding="utf-8") as f:
            write_js("queue.js", "APP_QUEUE", json.load(f))
    write_js("approvals.js", "APP_APPROVALS", build_approvals())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
