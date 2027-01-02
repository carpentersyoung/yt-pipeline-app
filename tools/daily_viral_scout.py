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


def uploaded_video_ids(api_key: str) -> set[str]:
    """Return recent uploads from the four destination channels.

    The scout ranks searchable reference videos, so this prevents a published
    upload from re-entering the candidate buffer when YouTube search returns it.
    If any destination channel cannot be resolved, fail closed rather than
    refreshing a buffer that may contain an already-published upload.
    """
    ids: set[str] = set()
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
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=LOOKBACK_DAYS.get(handle, 14))
        page_token = None
        reached_cutoff = False
        for page_number in range(4):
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
                published_at = (item.get("snippet") or {}).get("publishedAt")
                if video_id:
                    if not published_at:
                        ids.add(video_id)
                    else:
                        try:
                            published = dt.datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                        except ValueError:
                            ids.add(video_id)
                        else:
                            if published >= cutoff:
                                ids.add(video_id)
                            else:
                                reached_cutoff = True
                                break
            if reached_cutoff:
                break
            page_token = page.get("nextPageToken")
            if not page_token:
                break
        if page_token and not reached_cutoff:
            raise RuntimeError(f"Could not scan the complete recent upload window for {handle}")
    return ids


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
    published_ids = uploaded_video_ids(api_key)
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
            "selection": "Three highest-ranked remaining candidates per destination channel; unique global-rank backfill to 12.",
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
