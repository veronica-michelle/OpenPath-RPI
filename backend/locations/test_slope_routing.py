"""Slope-aware routing: grade measurement, the "gentlest" profile, and grade limits."""

from unittest import TestCase
from unittest.mock import patch

from . import graph
from .tests import ControlledGraphAPITestCase


def point(node_id, lat, lng, elevation_m):
    return {"id": node_id, "type": "path", "lat": lat, "lng": lng, "elevation_m": elevation_m}


def edge(a, b):
    return {"id": f"{a}-{b}", "a": a, "b": b, "dist": None, "type": "path"}


# A to C is about 82 m due east. The direct way climbs over H (about 15% each side);
# the detour through D is about 105 m long but flat.
HILL_GRAPH = {
    "nodes": [
        point("A", 42.0, -73.0, 0.0),
        point("H", 42.0, -72.9995, 6.0),
        point("C", 42.0, -72.999, 0.0),
        point("D", 42.0003, -72.9995, 0.0),
    ],
    "edges": [edge("A", "H"), edge("H", "C"), edge("A", "D"), edge("D", "C")],
}


class GradeAndCostTests(TestCase):
    def test_grade_is_rise_over_run_in_either_direction(self):
        low, high = {"elevation_m": 10.0}, {"elevation_m": 11.0}
        self.assertAlmostEqual(graph.edge_grade_percent(low, high, 20.0), 5.0)
        self.assertAlmostEqual(graph.edge_grade_percent(high, low, 20.0), 5.0)

    # unmeasured edges
    def test_short_or_unmeasured_edges_count_as_flat(self):
        self.assertEqual(graph.edge_grade_percent({"elevation_m": 0}, {"elevation_m": 2}, 1.0), 0)
        self.assertEqual(graph.edge_grade_percent({}, {}, 50.0), 0)
        self.assertEqual(graph.edge_grade_percent({"elevation_m": 1}, {"elevation_m": 2}, 0), 0)

    # shortest profile
    def test_shortest_profile_ignores_slope(self):
        self.assertEqual(graph.edge_cost(10.0, 30.0, "shortest"), 10.0)

    # gentlest profile
    def test_gentlest_profile_only_penalizes_slopes_above_the_threshold(self):
        self.assertEqual(graph.edge_cost(10.0, graph.GENTLE_GRADE_PERCENT, "gentlest"), 10.0)
        self.assertGreater(graph.edge_cost(10.0, 8.33, "gentlest"), 25.0)
        self.assertGreater(graph.edge_cost(10.0, 12.0, "gentlest"), 80.0)

    # cost never drops below distance
    def test_cost_never_drops_below_distance(self):
        for grade in range(0, 40):
            for profile in graph.ROUTE_PROFILES:
                self.assertGreaterEqual(graph.edge_cost(7.5, grade, profile), 7.5)


class SlopeRoutingTests(TestCase):
    def setUp(self):
        patcher = patch("locations.graph.get_graph", return_value=HILL_GRAPH)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_shortest_profile_climbs_over_the_hill(self):
        route = graph.find_route("A", "C")
        self.assertEqual(route["nodeIds"], ["A", "H", "C"])
        self.assertEqual(route["profile"], "shortest")
        self.assertGreater(route["maxGradePercent"], 14)
        self.assertEqual(route["steepSegments"], 2)

    def test_gentlest_profile_takes_the_flat_detour(self):
        route = graph.find_route("A", "C", profile="gentlest")
        self.assertEqual(route["nodeIds"], ["A", "D", "C"])
        self.assertEqual(route["maxGradePercent"], 0)
        self.assertEqual(route["steepSegments"], 0)

    def test_grade_limit_removes_steep_edges_entirely(self):
        route = graph.find_route("A", "C", max_grade_percent=graph.ADA_MAX_GRADE_PERCENT)
        self.assertEqual(route["nodeIds"], ["A", "D", "C"])
        self.assertIsNone(graph.find_route("A", "H", max_grade_percent=8.33))


class SlopeRouteAPITests(ControlledGraphAPITestCase):
    def route(self, **extra):
        body = {"start_id": "L01", "destination_id": "L02", "avoid_stairs": True, **extra}
        return self.client.post("/api/route/", body, format="json")

    def test_route_reports_profile_and_grade(self):
        response = self.route(profile="gentlest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["profile"], "gentlest")
        self.assertGreater(response.data["maxGradePercent"], 0)

    def test_unknown_profile_is_rejected(self):
        self.assertEqual(self.route(profile="fastest").status_code, 400)

    def test_grade_limit_that_blocks_every_route_explains_why(self):
        response = self.route(max_grade_percent=1)
        self.assertEqual(response.status_code, 404)
        self.assertIn("steeper than 1%", response.data["detail"])
