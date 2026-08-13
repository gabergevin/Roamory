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


if __name__ == "__main__":
    unittest.main()
