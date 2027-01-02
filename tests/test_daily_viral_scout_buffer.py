import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import daily_viral_scout as scout


class RollingBufferTests(unittest.TestCase):
    def test_top12_keeps_three_per_channel_and_unique_candidates(self):
        channels = {
            handle: [
                {"handle": handle, "video_id": f"{handle}-v{i}", "viral_score": 100 - i}
                for i in range(1, 6)
            ]
            for handle in scout.QUERIES
        }
        all_ranked = [row for rows in channels.values() for row in rows]

        result = scout.top12_buffer(channels, all_ranked)

        self.assertEqual(len(result), 12)
        self.assertEqual(len({row["video_id"] for row in result}), 12)
        self.assertEqual([row["buffer_rank"] for row in result], list(range(1, 13)))
        self.assertTrue(all(row["buffer_status"] == "queued" for row in result))
        for handle in scout.QUERIES:
            self.assertEqual(sum(row["handle"] == handle for row in result), 3)

    def test_global_rank_backfills_a_short_channel_and_duplicate(self):
        handles = list(scout.QUERIES)
        channels = {
            handles[0]: [{"handle": handles[0], "video_id": f"a{i}"} for i in range(1, 4)],
            handles[1]: [{"handle": handles[1], "video_id": f"b{i}"} for i in range(1, 4)],
            handles[2]: [{"handle": handles[2], "video_id": f"c{i}"} for i in range(1, 4)],
            handles[3]: [{"handle": handles[3], "video_id": "a1"}, {"handle": handles[3], "video_id": "d1"}],
        }
        all_ranked = [row for rows in channels.values() for row in rows]
        all_ranked.append({"handle": handles[0], "video_id": "next-best"})
        all_ranked.append({"handle": handles[1], "video_id": "next-best-2"})

        result = scout.top12_buffer(channels, all_ranked)

        self.assertEqual(len(result), 12)
        self.assertEqual(len({row["video_id"] for row in result}), 12)
        self.assertEqual(result[-1]["video_id"], "next-best-2")

    def test_refuses_to_emit_a_short_buffer(self):
        with self.assertRaises(RuntimeError):
            scout.top12_buffer({handle: [] for handle in scout.QUERIES}, [])

    def test_uploaded_video_data_collects_ids_and_only_seven_day_titles(self):
        now = scout.dt.datetime(2027, 1, 2, 12, tzinfo=scout.dt.timezone.utc)
        recent_at = (now - scout.dt.timedelta(days=6)).isoformat().replace("+00:00", "Z")
        older_at = (now - scout.dt.timedelta(days=10)).isoformat().replace("+00:00", "Z")
        responses = []
        for i, handle in enumerate(scout.QUERIES):
            responses.extend([
                {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": f"uploads-{i}"}}}]},
                {"items": [
                    {"contentDetails": {"videoId": f"recent-{i}"}, "snippet": {"publishedAt": recent_at, "title": f"최근 주제 {i}"}},
                    {"contentDetails": {"videoId": f"older-{i}"}, "snippet": {"publishedAt": older_at, "title": f"지난 주제 {i}"}},
                ]},
            ])
        with patch.object(scout, "yt_get", side_effect=responses) as api:
            ids, titles = scout.uploaded_video_data("fake-test-key", now)
        expected = {f"recent-{i}" for i in range(4)}
        expected.update(
            f"older-{i}" for i, handle in enumerate(scout.QUERIES)
            if scout.LOOKBACK_DAYS.get(handle, 14) > 7
        )
        self.assertEqual(ids, expected)
        self.assertEqual(titles, {handle: [f"최근 주제 {i}"] for i, handle in enumerate(scout.QUERIES)})
        self.assertEqual(api.call_count, 8)

    def test_topic_match_is_light_and_specific(self):
        self.assertTrue(scout.topic_overlaps_recent_upload("연금 세금 노후 준비", ["노후 준비 연금 세금"]))
        self.assertTrue(scout.topic_overlaps_recent_upload("한국은행이 금리를 바꾸면", ["한국은행 금리 전망"]))
        self.assertFalse(scout.topic_overlaps_recent_upload("오늘 뉴스 영상", ["오늘 뉴스 영상"]))
        self.assertFalse(scout.topic_overlaps_recent_upload("건강 관리 습관", ["세금 환율 투자"]))

    def test_candidate_filter_removes_recent_topics_and_claim_suspicion_only(self):
        manual_ids = scout.load_claim_suspicion_overrides()
        self.assertTrue(manual_ids)
        rows = [
            {"video_id": "topic", "title": "연금 세금 노후 준비"},
            {"video_id": "clean", "title": "국채 수익률 분석"},
            {"video_id": "phrase", "title": "학생 총회", "description": "선거 조작 의혹을 주장한다"},
            {"video_id": "transcript", "title": "정치 뉴스", "transcript_text": "stolen election claims"},
            {"video_id": next(iter(manual_ids)), "title": "일반 주제"},
        ]
        kept, counts = scout.filter_candidate_rows(
            rows,
            ["연금 세금 노후 준비"],
            manual_ids,
        )
        self.assertEqual([row["video_id"] for row in kept], ["clean"])
        self.assertEqual(counts["recent_topic_overlap"], 1)
        self.assertEqual(counts["suspected_unverified_claim"], 3)
        self.assertIsNone(scout.claim_suspicion_reason({"video_id": "clean", "title": "일반 주제"}))


if __name__ == "__main__":
    unittest.main()
