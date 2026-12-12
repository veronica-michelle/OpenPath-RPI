"""A* must find routes exactly as short as a reference shortest-path search."""

import math
from unittest import TestCase
from unittest.mock import patch

import networkx as nx

from . import graph
from .benchmark_routing import sample_pairs, time_routes


def reference_cost(campus_graph, start_id, destination_id, profile):
    """Cheapest route cost computed independently with networkx's Dijkstra."""
    points = graph.routing_nodes(campus_graph)
    network = nx.Graph()
    for edge in campus_graph["edges"]:
        if edge.get("type") == "construction":
            continue
        a, b = points[edge["a"]], points[edge["b"]]
        distance = edge.get("dist")
        if distance is None:
            distance = graph.haversine_meters(a["lat"], a["lng"], b["lat"], b["lng"])
        cost = graph.edge_cost(distance, graph.edge_grade_percent(a, b, distance), profile)
        if network.has_edge(a["id"], b["id"]):
            cost = min(cost, network[a["id"]][b["id"]]["weight"])
        network.add_edge(a["id"], b["id"], weight=cost)
    return nx.dijkstra_path_length(network, start_id, destination_id)


def route_cost(route, campus_graph, profile):
    points = graph.routing_nodes(campus_graph)
    total = 0.0
    for before, after, length_ft in zip(
        route["nodeIds"], route["nodeIds"][1:], route["segmentDistancesFt"]
    ):
        length_m = length_ft / graph.FEET_PER_METER
        grade = graph.edge_grade_percent(points[before], points[after], length_m)
        total += graph.edge_cost(length_m, grade, profile)
    return total


class AStarMatchesReferenceTests(TestCase):
    """Run against the real campus data, which has the size A* was written for."""

    @classmethod
    def setUpClass(cls):
        cls.campus = graph.get_graph()
        cls.pairs = sample_pairs(cls.campus, 25, seed=7)

    def test_route_costs_match_networkx_for_both_profiles(self):
        with patch("locations.graph.get_graph", return_value=self.campus):
            for profile in graph.ROUTE_PROFILES:
                for start_id, destination_id in self.pairs:
                    with self.subTest(profile=profile, start=start_id, end=destination_id):
                        route = graph.find_route(start_id, destination_id, profile=profile)
                        expected = reference_cost(self.campus, start_id, destination_id, profile)
                        self.assertTrue(
                            math.isclose(
                                route_cost(route, self.campus, profile), expected, rel_tol=1e-9
                            )
                        )

    def test_benchmark_helper_times_every_pair(self):
        timings = time_routes(self.campus, self.pairs[:3], "shortest")
        self.assertEqual(len(timings), 3)
        self.assertTrue(all(value >= 0 for value in timings))
