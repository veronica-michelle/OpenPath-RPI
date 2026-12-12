"""SpatialIndex must agree with measuring the distance to every point."""

import random
from unittest import TestCase

from .geo import haversine_meters
from .spatial import SpatialIndex


def brute_force_nearest(points, lat, lng, accept=None):
    candidates = [
        (haversine_meters(lat, lng, point_lat, point_lng), point_id)
        for point_id, point_lat, point_lng in points
        if accept is None or accept(point_id)
    ]
    return min(candidates)[::-1] if candidates else (None, None)


class SpatialIndexTests(TestCase):
    @classmethod
    def setUpClass(cls):
        rng = random.Random(42)
        # About 1 km square around campus, similar to the imported OSM network.
        cls.points = [
            (f"N{number:04d}", 42.725 + rng.random() * 0.01, -73.69 + rng.random() * 0.013)
            for number in range(800)
        ]
        cls.index = SpatialIndex(cls.points)
        cls.queries = [
            (42.72 + rng.random() * 0.02, -73.695 + rng.random() * 0.023) for _ in range(200)
        ]

    def test_nearest_matches_brute_force(self):
        for lat, lng in self.queries:
            found_id, found_m = self.index.nearest(lat, lng)
            expected_id, expected_m = brute_force_nearest(self.points, lat, lng)
            self.assertEqual(found_id, expected_id)
            self.assertAlmostEqual(found_m, expected_m)

    def test_accept_filter_skips_rejected_points(self):
        even = lambda point_id: int(point_id[1:]) % 2 == 0  # noqa: E731
        for lat, lng in self.queries[:50]:
            found_id, _ = self.index.nearest(lat, lng, accept=even)
            self.assertEqual(found_id, brute_force_nearest(self.points, lat, lng, even)[0])

    def test_max_distance_returns_nothing_when_too_far(self):
        self.assertEqual(self.index.nearest(42.80, -73.69, max_m=100), (None, None))
        point_id, meters = self.index.nearest(42.80, -73.69)
        self.assertIsNotNone(point_id)
        self.assertGreater(meters, 7000)

    def test_filter_that_rejects_everything_terminates(self):
        self.assertEqual(self.index.nearest(42.73, -73.68, accept=lambda _: False), (None, None))

    def test_empty_index(self):
        empty = SpatialIndex([])
        self.assertEqual(len(empty), 0)
        self.assertEqual(empty.nearest(42.73, -73.68), (None, None))
        self.assertEqual(empty.within(42.73, -73.68, 500), [])

    def test_within_returns_every_point_in_radius_closest_first(self):
        lat, lng = self.queries[0]
        found = self.index.within(lat, lng, 120)
        expected = sorted(
            point_id
            for point_id, point_lat, point_lng in self.points
            if haversine_meters(lat, lng, point_lat, point_lng) <= 120
        )
        self.assertEqual(sorted(point_id for point_id, _ in found), expected)
        distances = [meters for _, meters in found]
        self.assertEqual(distances, sorted(distances))
