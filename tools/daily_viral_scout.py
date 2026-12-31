#!/usr/bin/env python3
"""매일 04:00 KST 자동 실행: 5채널 바이럴(똑똑한 2등) 주제 후보 수집기 (API 키 0개 · 한도 0%)."""
import datetime as dt, json, pathlib, re, urllib.parse, urllib.request, xml.etree.ElementTree as ET

QUERIES = {
    "@돈이닿는곳": [
        "테슬라 주가 일론머스크",
        "엔비디아 AI 반도체 투자",
        "환율 금리 미국주식",
        "지원금 연금 세금 개정 100만원",
    ],
    "@세상돌아가는꼴tv": [
        "논란 화제 반전 미담",
        "기업 기부 총회 이슈",
    ],
    "@justagewell": [
        "정리 수납 미니멀리즘 습관",
    ],
    "@조선야사실록tv": [
        "조선왕조실록 야사 인물",
    ],
    "@따라하며배우는AI": [
        "AI 에이전트 자동화 활용",
    ],
}

def fetch_rss(query: str, limit: int = 3):
    url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(query)
        + "&hl=ko&gl=KR&ceid=KR:ko"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            xml_data = r.read()
        root = ET.fromstring(xml_data)
    except Exception as e:
        return []
    out = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        title = re.sub(r"\s*-\s*[^-]+$", "", title).strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        if title:
            out.append({"query": query, "title": title, "url": link, "published": pub})
    return out

def main():
    kst = dt.timezone(dt.timedelta(hours=9))
    now = dt.datetime.now(kst).isoformat(timespec="seconds")
    channels = {}
    total = 0
    for handle, qs in QUERIES.items():
        items = []
        seen = set()
        for q in qs:
            for row in fetch_rss(q, limit=3):
                if row["title"] not in seen:
                    seen.add(row["title"])
                    items.append(row)
        channels[handle] = items[:8]
        total += len(channels[handle])
    payload = {
        "updated_at": now,
        "source": "Google News KR RSS (GitHub Actions daily cron 04:00 KST)",
        "total_candidates": total,
        "channels": channels,
    }
    out = pathlib.Path("data/viral_candidates_latest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: wrote {total} candidates to {out} at {now}")

if __name__ == "__main__":
    main()
