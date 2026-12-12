"""Routes that start from a raw coordinate (the phone's GPS fix) instead of a building."""

from unittest.mock import patch

from . import graph
from .tests import ControlledGraphAPITestCase

# A little south of path point N001 (42.0, -72.9995) in the shared test graph.
NEAR_N001 = {"start_lat": 41.9999, "start_lng": -72.9995}


class RouteFromPointTests(ControlledGraphAPITestCase):
    def setUp(self):
        super().setUp()
        graph._snap_index_cache.clear()

    def route(self, **body):
        return self.client.post("/api/route/", {"destination_id": "L02", **body}, format="json")

    def test_snaps_to_nearest_path_point_and_walks_from_the_fix(self):
        response = self.route(**NEAR_N001)
        self.assertEqual(response.status_code, 200)
        route = response.data
        self.assertEqual(route["nodeIds"], ["N001", "L02A"])
        self.assertEqual(route["points"][0], {"lat": 41.9999, "lng": -72.9995})
        self.assertEqual(route["startSnap"]["nodeId"], "N001")
        self.assertAlmostEqual(route["startSnap"]["distanceM"], 11.1, delta=0.2)
        self.assertEqual(len(route["segmentDistancesFt"]), len(route["points"]) - 1)
        self.assertAlmostEqual(route["distanceFt"], sum(route["segmentDistancesFt"]))

    def test_building_routes_do_not_report_a_snap(self):
        response = self.client.post(
            "/api/route/", {"start_id": "L01", "destination_id": "L02"}, format="json"
        )
        self.assertIsNone(response.data["startSnap"])

    def test_far_away_fix_is_reported_as_off_map(self):
        response = self.route(start_lat=42.1, start_lng=-72.9995)
        self.assertEqual(response.status_code, 404)
        self.assertIn("from any mapped campus path", response.data["detail"])

    def test_points_without_open_edges_are_never_snap_targets(self):
        for edge in self.graph["edges"]:
            if "N001" in (edge["a"], edge["b"]):
                edge["type"] = "construction"
        self.assertEqual(graph.nearest_routing_point(41.9999, -72.9995), (None, None))

    def test_unreachable_destination_from_a_fix(self):
        response = self.route(**NEAR_N001, destination_id="L04")
        self.assertEqual(response.status_code, 404)
        self.assertIn("your location", response.data["detail"])

    def test_requires_both_coordinates(self):
        self.assertEqual(self.route(start_lat=41.9999).status_code, 400)

    def test_rejects_both_a_start_building_and_a_fix(self):
        self.assertEqual(self.route(start_id="L01", **NEAR_N001).status_code, 400)

    def test_requires_some_start(self):
        self.assertEqual(self.route().status_code, 400)

    def test_snap_index_is_reused_for_the_same_graph(self):
        with patch("locations.graph.SpatialIndex", wraps=graph.SpatialIndex) as built:
            graph.nearest_routing_point(41.9999, -72.9995)
            graph.nearest_routing_point(41.9999, -72.9995)
        self.assertEqual(built.call_count, 1)
