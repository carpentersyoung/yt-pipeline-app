#!/usr/bin/env python3
"""매일 04:00 KST 자동 실행: YouTube Data API v3 기반 4채널 바이럴 후보 버퍼 (~100건).
수집 지표: thumbnail, viewCount, likeCount, commentCount, comment_to_view_ratio, viral_score, 상위 댓글 질문 1~2개.
대상 채널의 최신 업로드는 후보에서 제외하고, 채널별 상위 3건을 선택한 뒤 12칸을 유지합니다.
(@조선야사실록tv는 조선사 + 세계사 제한 없이 점수 상위 순번대로 수집; @따라하며배우는AI는 PAUSE.)
"""
import datetime as dt
import json
import os
import pathlib
import re
import urllib.parse
import urllib.request

QUERIES = {
    "@돈이닿는곳": [
        "한국은행 금리 환율",
        "주식 부동산 폭락 전망",
        "연금 세금 월급 부자",
    ],
    "@세상돌아가는꼴tv": [
        "한국 뉴스 논란",
        "재판 실화 사건",
        "사회 이슈 충격",
    ],
    "@justagewell": [
        "50대 60대 건강 습관",
        "나이들면 인간관계 후회",
        "냉장고 음식 살림 정리",
    ],
    "@조선야사실록tv": [
        "한국사 조선왕조실록",
        "세계사 전쟁 충격 실화",
        "미제사건 역사 미스터리",
    ],
}

LOOKBACK_DAYS = {
    "@돈이닿는곳": 7,
    "@세상돌아가는꼴tv": 7,
    "@justagewell": 14,
    "@조선야사실록tv": 14,
}

YT_BASE = "https://www.googleapis.com/youtube/v3"


def yt_get(path: str, params: dict) -> dict:
    url = f"{YT_BASE}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "yt-daily-viral-scout/2.1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def top_questions(api_key: str, video_id: str, limit: int = 2) -> list[str]:
    try:
        d = yt_get("commentThreads", {
            "part": "snippet",
            "videoId": video_id,
            "order": "relevance",
            "maxResults": 10,
            "textFormat": "plainText",
            "key": api_key,
        })
    except Exception:
        return []
    qs, fallback = [], []
    for it in d.get("items", []):
        txt = ((it.get("snippet", {}).get("topLevelComment", {}).get("snippet", {}) or {}).get("textDisplay") or "").strip()
        txt = " ".join(txt.split())[:140]
        if not txt:
            continue
        if "?" in txt or any(k in txt for k in ("왜", "어떻게", "진짜", "언제", "얼마", "누구")):
            qs.append(txt)
        else:
            fallback.append(txt)
        if len(qs) >= limit:
            break
    return (qs + fallback)[:limit]


TOPIC_STOPWORDS = {
    "오늘", "이슈", "뉴스", "영상", "논란", "진짜", "이유", "한국", "대한민국",
    "단독", "속보", "방송", "채널", "유튜브", "shorts", "쇼츠", "하는", "되는",
}
KOREAN_PARTICLE_SUFFIXES = tuple(sorted((
    "에서", "으로", "에게", "부터", "까지", "보다", "에게서", "은", "는", "이", "가",
    "을", "를", "과", "와", "도", "의", "로", "에", "만", "랑", "하고",
), key=len, reverse=True))
SUSPICIOUS_CLAIM_PATTERNS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    r"부정\s*선거",
    r"선거\s*(?:조작|부정|사기)",
    r"(?:투표|개표)\s*(?:조작|부정)",
    r"선관위.{0,12}(?:조작|부정|개입)",
    r"\b(?:election|vote|voter)\s+fraud\b",
    r"\b(?:rigged|stolen)\s+election\b",
))


def uploaded_video_data(api_key: str, now_dt: dt.datetime | None = None) -> tuple[set[str], dict[str, list[str]]]:
    """Return recent upload IDs plus same-channel titles from the last seven days."""
    now_utc = (now_dt or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    topic_cutoff = now_utc - dt.timedelta(days=7)
    ids: set[str] = set()
    recent_titles = {handle: [] for handle in QUERIES}
    for handle in QUERIES:
        result = yt_get("channels", {
            "part": "contentDetails",
            "forHandle": handle.lstrip("@"),
            "key": api_key,
        })
        items = result.get("items") or []
        if not items:
            raise RuntimeError(f"Could not resolve destination channel {handle}")
        uploads = (((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads"))
        if not uploads:
            raise RuntimeError(f"Could not read uploads playlist for {handle}")
        id_cutoff = now_utc - dt.timedelta(days=LOOKBACK_DAYS.get(handle, 14))
        scan_cutoff = min(id_cutoff, topic_cutoff)
        page_token = None
        reached_cutoff = False
        for _ in range(4):
            params = {
                "part": "snippet,contentDetails",
                "playlistId": uploads,
                "maxResults": 50,
                "key": api_key,
            }
            if page_token:
                params["pageToken"] = page_token
            page = yt_get("playlistItems", params)
            for item in page.get("items", []):
                video_id = (item.get("contentDetails") or {}).get("videoId")
                snippet = item.get("snippet") or {}
                published_at = snippet.get("publishedAt")
                title = (snippet.get("title") or "").strip()
                if not video_id:
                    continue
                if not published_at:
                    ids.add(video_id)
                    if title:
                        recent_titles[handle].append(title)
                    continue
                try:
                    published = dt.datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                except ValueError:
                    ids.add(video_id)
                    if title:
                        recent_titles[handle].append(title)
                    continue
                if published >= id_cutoff:
                    ids.add(video_id)
                if published >= topic_cutoff and title:
                    recent_titles[handle].append(title)
                if published < scan_cutoff:
                    reached_cutoff = True
                    break
            if reached_cutoff:
                break
            page_token = page.get("nextPageToken")
            if not page_token:
                break
        if page_token and not reached_cutoff:
            raise RuntimeError(f"Could not scan the complete recent upload window for {handle}")
    return ids, recent_titles


def topic_keywords(text: str) -> set[str]:
    """Small title-keyword normalizer, not a semantic classifier."""
    keywords = set()
    for raw in re.findall(r"[a-z0-9가-힣]+", str(text or "").casefold()):
        token = raw
        for suffix in KOREAN_PARTICLE_SUFFIXES:
            if token.endswith(suffix) and len(token) - len(suffix) >= 2:
                token = token[:-len(suffix)]
                break
        if len(token) >= 2 and token not in TOPIC_STOPWORDS and not token.isdigit():
            keywords.add(token)
    return keywords


def topic_overlaps_recent_upload(title: str, recent_titles: list[str]) -> bool:
    """Match a same-channel recent topic by two keywords or one distinctive long keyword."""
    current = topic_keywords(title)
    if not current:
        return False
    for recent_title in recent_titles:
        shared = current & topic_keywords(recent_title)
        if len(shared) >= 2 or any(len(word) >= 4 for word in shared):
            return True
    return False


def load_claim_suspicion_overrides(path: str | pathlib.Path = "data/claim_suspicion_overrides.json") -> set[str]:
    """Load manually flagged IDs; these are eligibility warnings, not fact findings."""
    source = pathlib.Path(path)
    if not source.exists():
        return set()
    data = json.loads(source.read_text(encoding="utf-8"))
    values = data.get("video_ids")
    if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
        raise RuntimeError("Invalid claim-suspicion override file")
    return set(values)


def claim_suspicion_reason(row: dict, extra_text: str = "", manual_ids: set[str] | None = None) -> str | None:
    """Flag a candidate for review by phrase only; this never verifies a claim."""
    if row.get("video_id") in (manual_ids or set()):
        return "manual_suspicion"
    text = " ".join(str(row.get(field) or "") for field in (
        "title", "description", "transcript", "transcript_text", "caption_text", "summary"
    )) + " " + str(extra_text or "")
    if any(pattern.search(text) for pattern in SUSPICIOUS_CLAIM_PATTERNS):
        return "keyword_suspicion"
    return None


def filter_candidate_rows(
    rows: list[dict], recent_titles: list[str], manual_ids: set[str] | None = None,
    descriptions: dict[str, str] | None = None,
) -> tuple[list[dict], dict[str, int]]:
    """Exclude same-channel recent topics and suspected unsupported-claim signals."""
    counts = {"recent_topic_overlap": 0, "suspected_unverified_claim": 0}
    keep = []
    descriptions = descriptions or {}
    manual_ids = manual_ids or set()
    for row in rows:
        duplicate = topic_overlaps_recent_upload(row.get("title", ""), recent_titles)
        suspect = claim_suspicion_reason(row, descriptions.get(row.get("video_id", ""), ""), manual_ids)
        if duplicate:
            counts["recent_topic_overlap"] += 1
        if suspect:
            counts["suspected_unverified_claim"] += 1
        if not duplicate and not suspect:
            keep.append(row)
    return keep, counts


def top12_buffer(channels: dict, all_ranked: list[dict]) -> list[dict]:
    """Pick three unique candidates per destination channel, then backfill.

    Re-ranking happens after uploaded videos have been removed, so the next
    candidate in that channel fills any slot freed by a published upload.
    Global rank is the fallback if a channel has fewer than three candidates.
    """
    selected, seen = [], set()
    for handle in QUERIES:
        count = 0
        for row in channels.get(handle, []):
            video_id = row.get("video_id")
            if not video_id or video_id in seen:
                continue
            selected.append(row)
            seen.add(video_id)
            count += 1
            if count == 3:
                break
    if len(selected) < 12:
        for row in all_ranked:
            video_id = row.get("video_id")
            if not video_id or video_id in seen:
                continue
            selected.append(row)
            seen.add(video_id)
            if len(selected) == 12:
                break
    if len(selected) < 12:
        raise RuntimeError(f"Only {len(selected)} unique candidates available; refusing to replace the 12-item buffer")
    return [dict(row, buffer_rank=i, buffer_status="queued") for i, row in enumerate(selected[:12], 1)]


def score_video(views: int, likes: int, comments: int, published_at_iso: str, now_dt: dt.datetime) -> tuple[float, float]:
    if views <= 0:
        return 0.0, 1.0
    age_days = 1.0
    try:
        pub = dt.datetime.fromisoformat(published_at_iso.replace("Z", "+00:00"))
        age_days = max((now_dt.astimezone(dt.timezone.utc) - pub).total_seconds() / 86400.0, 0.5)
    except Exception:
        age_days = 1.0
    velocity = views / (max(age_days, 1.0) ** 0.7)
    comment_ratio = comments / views
    like_ratio = likes / views
    return round(velocity * (1.0 + like_ratio * 10.0 + comment_ratio * 40.0), 1), round(age_days, 1)


def main() -> int:
    api_key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing YOUTUBE_API_KEY environment variable")

    kst = dt.timezone(dt.timedelta(hours=9))
    now_dt = dt.datetime.now(kst)
    now = now_dt.isoformat(timespec="seconds")
    channels = {}
    all_ranked = []
    published_ids, recent_titles_by_handle = uploaded_video_data(api_key, now_dt.astimezone(dt.timezone.utc))
    manual_suspicion_ids = load_claim_suspicion_overrides()
    excluded_candidates = {"recent_topic_overlap": 0, "suspected_unverified_claim": 0}
    for handle, qs in QUERIES.items():
        days = LOOKBACK_DAYS.get(handle, 14)
        published_after = (now_dt - dt.timedelta(days=days)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        video_ids, seen = [], set()
        for q in qs:
            res = yt_get("search", {
                "part": "snippet",
                "q": q,
                "type": "video",
                "order": "viewCount",
                "publishedAfter": published_after,
                "regionCode": "KR",
                "relevanceLanguage": "ko",
                "maxResults": 12,
                "key": api_key,
            })
            for it in res.get("items", []):
                vid = (it.get("id") or {}).get("videoId")
                if vid and vid not in seen:
                    seen.add(vid)
                    video_ids.append(vid)

        if not video_ids:
            channels[handle] = []
            continue

        stats = yt_get("videos", {
            "part": "snippet,statistics,contentDetails",
            "id": ",".join(video_ids[:30]),
            "key": api_key,
        })
        rows = []
        descriptions = {}
        for it in stats.get("items", []):
            vid = it["id"]
            if vid in published_ids:
                continue
            sn = it.get("snippet") or {}
            st = it.get("statistics") or {}
            thumbs = sn.get("thumbnails") or {}
            thumb_url = (thumbs.get("medium") or thumbs.get("high") or thumbs.get("default") or {}).get("url") or f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
            views = int(st.get("viewCount") or 0)
            likes = int(st.get("likeCount") or 0)
            comments = int(st.get("commentCount") or 0)
            c_ratio = round(comments / views, 5) if views > 0 else 0.0
            pub_iso = sn.get("publishedAt") or ""
            v_score, age_days = score_video(views, likes, comments, pub_iso, now_dt)
            rows.append({
                "handle": handle,
                "video_id": vid,
                "url": f"https://youtu.be/{vid}",
                "thumbnail": thumb_url,
                "title": sn.get("title", ""),
                "channel_title": sn.get("channelTitle", ""),
                "published_at": pub_iso[:10],
                "age_days": age_days,
                "duration": (it.get("contentDetails") or {}).get("duration", ""),
                "views": views,
                "likes": likes,
                "comments": comments,
                "comment_to_view_ratio": c_ratio,
                "viral_score": v_score,
            })
            descriptions[vid] = sn.get("description") or ""

        rows, filtered_counts = filter_candidate_rows(
            rows, recent_titles_by_handle.get(handle, []), manual_suspicion_ids, descriptions
        )
        for key, value in filtered_counts.items():
            excluded_candidates[key] += value
        rows.sort(key=lambda x: x["viral_score"], reverse=True)
        top_rows = rows[:25]
        for rank, row in enumerate(top_rows, 1):
            row["channel_rank"] = rank
            if rank <= 3:
                row["top_comment_questions"] = top_questions(api_key, row["video_id"], limit=2)
                row["status"] = "TOP_3_SELECTED"
            else:
                row["status"] = "RANKED"
            all_ranked.append(row)
        channels[handle] = top_rows

    all_ranked.sort(key=lambda x: x["viral_score"], reverse=True)
    for g_rank, row in enumerate(all_ranked, 1):
        row["global_rank"] = g_rank

    payload = {
        "updated_at": now,
        "source": "YouTube Data API v3 (views + likes + comments + top comment questions · Joseon+World history enabled)",
        "ranking_formula": "(views / max(age_days, 1)^0.7) * (1 + 10*like_ratio + 40*comment_ratio)",
        "note": "saveCount is private in YouTube Data API v3; commentCount/viewCount ratio + top comment questions used.",
        "total_candidates": len(all_ranked),
        "rolling_buffer": {
            "capacity": 12,
            "daily_publish_batch": 4,
            "excluded_uploaded_video_count": len(published_ids),
            "excluded_recent_topic_count": excluded_candidates["recent_topic_overlap"],
            "excluded_suspected_unverified_claim_count": excluded_candidates["suspected_unverified_claim"],
            "selection": "Three highest-ranked remaining candidates per destination channel; unique global-rank backfill to 12.",
            "topic_match_rule": "Same-channel uploads within seven days: two shared non-generic title keywords or one distinctive keyword of four or more characters.",
            "claim_suspicion_rule": "Keyword and manual-ID suspicion flags exclude candidates from the buffer; this is not fact verification.",
        },
        "top12": top12_buffer(channels, all_ranked),
        "channels": channels,
    }
    out = pathlib.Path("data/viral_candidates_latest.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK: wrote {len(all_ranked)} ranked YouTube candidates (TOP 12 selected) to {out} at {now}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
