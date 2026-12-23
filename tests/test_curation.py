import unittest

from phototrips.curation import curate_representatives


class CurationTests(unittest.TestCase):
    def asset(self, asset_id, hour, **changes):
        value = {"id": asset_id, "filename": f"IMG_{asset_id}.jpg", "media_type": "image", "capture_time_normalized": f"2025-04-01T{hour:02}:00:00", "sha256": str(asset_id), "width": 4000, "height": 3000, "software": "Camera", "metadata_quality_score": .8, "gps_latitude": 45.5}
        value.update(changes)
        return value

    def test_balances_the_shortlist_across_time(self):
        assets = [self.asset(index, index) for index in range(20)]
        selected = curate_representatives(assets, 4)
        self.assertEqual(4, len(selected))
        self.assertTrue(selected[0] < selected[1] < selected[2] < selected[3])

    def test_suppresses_exact_duplicates_and_screenshots(self):
        assets = [self.asset(1, 1, sha256="same"), self.asset(2, 2, sha256="same"), self.asset(3, 3, filename="Screenshot_3.png"), self.asset(4, 4)]
        self.assertEqual([1, 3, 4], curate_representatives(assets, 10))
        chosen = curate_representatives(assets, 2)
        self.assertIn(4, chosen)
        self.assertNotIn(2, chosen)

    def test_ignores_video_and_is_deterministic(self):
        assets = [self.asset(1, 1), self.asset(2, 2, media_type="video")]
        self.assertEqual([1], curate_representatives(assets, 5))
        self.assertEqual(curate_representatives(assets, 5), curate_representatives(assets, 5))

    def test_favorites_win_their_time_bucket_and_hidden_photos_are_removed(self):
        assets = [self.asset(index, index) for index in range(8)]
        assets[2]["favorite"] = 1
        assets[6]["hidden_from_story"] = 1
        selected = curate_representatives(assets, 2)
        self.assertIn(2, selected)
        self.assertNotIn(6, selected)

    def test_near_identical_burst_frames_are_suppressed(self):
        first=self.asset(1,1,perceptual_hash="0000000000000000")
        second=self.asset(2,1,perceptual_hash="0000000000000001",capture_time_normalized="2025-04-01T01:01:00")
        third=self.asset(3,2,perceptual_hash="ffffffffffffffff")
        self.assertEqual([1,3],curate_representatives([first,second,third],10))


    def test_explicit_favorite_wins_visually_redundant_burst(self):
        first=self.asset(1,1,perceptual_hash="0000000000000000")
        favorite=self.asset(2,1,favorite=1,perceptual_hash="0000000000000001",capture_time_normalized="2025-04-01T01:01:00")
        self.assertEqual([2],curate_representatives([first,favorite],10))

    def test_distinct_favorites_are_not_erased_by_burst_deduplication(self):
        a=self.asset(1,1,favorite=1,perceptual_hash="0000000000000000")
        b=self.asset(2,1,favorite=1,perceptual_hash="0000000000000001",capture_time_normalized="2025-04-01T01:01:00")
        self.assertEqual([1,2],curate_representatives([a,b],10))

    def test_exact_duplicate_retains_favorited_instance(self):
        a=self.asset(1,1,sha256="same")
        b=self.asset(2,2,sha256="same",favorite=1)
        self.assertEqual([2],curate_representatives([a,b],10))

    def test_mixed_time_bases_do_not_crash_or_infer_burst(self):
        a=self.asset(1,1,perceptual_hash="0000000000000000")
        b=self.asset(2,1,perceptual_hash="0000000000000001",capture_time_normalized="2025-04-01T01:01:00+00:00")
        self.assertEqual([1,2],curate_representatives([a,b],10))

    def test_known_offsets_use_actual_instant_for_burst_comparison(self):
        a=self.asset(1,1,perceptual_hash="0000000000000000",capture_time_normalized="2025-04-01T01:00:00+00:00")
        b=self.asset(2,2,perceptual_hash="0000000000000001",capture_time_normalized="2025-04-01T02:01:00+01:00")
        self.assertEqual([1],curate_representatives([a,b],10))


if __name__ == "__main__":
    unittest.main()
