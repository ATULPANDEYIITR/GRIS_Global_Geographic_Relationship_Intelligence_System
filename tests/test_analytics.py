import unittest

from gris.analytics import haversine_km, insights, shortest_path


LOCATIONS = [
    {"id": "a", "name": "A", "kind": "city", "latitude": 0.0, "longitude": 0.0},
    {"id": "b", "name": "B", "kind": "city", "latitude": 0.0, "longitude": 1.0},
    {"id": "c", "name": "C", "kind": "city", "latitude": 0.0, "longitude": 2.0},
    {"id": "d", "name": "D", "kind": "city", "latitude": 0.0, "longitude": 3.0},
]
RELATIONSHIPS = [
    {"id": "ab", "source_id": "a", "target_id": "b", "directed": False, "kind": "trade", "strength": 3},
    {"id": "bc", "source_id": "b", "target_id": "c", "directed": True, "kind": "transport", "strength": 2},
]


class AnalyticsTests(unittest.TestCase):
    def test_haversine_known_equatorial_distance(self):
        self.assertAlmostEqual(haversine_km(0, 0, 0, 1), 111.195, delta=0.2)

    def test_haversine_dateline_short_arc(self):
        self.assertLess(haversine_km(0, 179, 0, -179), 225)

    def test_shortest_path_respects_direction(self):
        self.assertEqual(shortest_path(LOCATIONS, RELATIONSHIPS, "a", "c"), ["a", "b", "c"])
        self.assertIsNone(shortest_path(LOCATIONS, RELATIONSHIPS, "c", "a"))

    def test_insights_counts_components_and_isolates(self):
        result = insights(LOCATIONS, RELATIONSHIPS)
        self.assertEqual(result["location_count"], 4)
        self.assertEqual(result["relationship_count"], 2)
        self.assertEqual(result["connected_components"], 2)
        self.assertEqual(result["isolated_locations"], ["D"])
        self.assertEqual(result["top_connected"][0]["degree"], 2)

    def test_missing_path_endpoints(self):
        self.assertIsNone(shortest_path(LOCATIONS, RELATIONSHIPS, "x", "a"))


if __name__ == "__main__":
    unittest.main()
