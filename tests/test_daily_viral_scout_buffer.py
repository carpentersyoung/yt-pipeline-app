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

    def test_uploaded_video_ids_uses_channel_uploads_playlists(self):
        responses = []
        for i, handle in enumerate(scout.QUERIES):
            responses.extend([
                {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": f"uploads-{i}"}}}]},
                {"items": [{"contentDetails": {"videoId": f"published-{i}"}}]},
            ])
        with patch.object(scout, "yt_get", side_effect=responses) as api:
            result = scout.uploaded_video_ids("fake-test-key")
        self.assertEqual(result, {f"published-{i}" for i in range(4)})
        self.assertEqual(api.call_count, 8)


if __name__ == "__main__":
    unittest.main()
