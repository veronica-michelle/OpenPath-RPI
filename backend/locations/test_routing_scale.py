"""Shortest-path behavior on larger and less tidy campus graphs."""

import copy
from unittest import TestCase
from unittest.mock import patch

from .graph import _find_node_path, find_route


def node(node_id, offset):
    return {
        "id": node_id,
        "type": "path",
        "lat": 42.0 + offset / 100000,
        "lng": -73.0,
        "elevation": 0.0,
    }


def edge(edge_id, a, b, distance=1.0, kind="path"):
    return {
        "id": edge_id,
        "a": a,
        "b": b,
        "dist": distance,
        "type": kind,
        "features": {"stairs": kind == "stairs"},
    }


class RoutingScaleTests(TestCase):
    def test_long_connected_chain_returns_every_recorded_point(self):
        count = 800
        graph = {
            "nodes": [node(f"N{index:04d}", index) for index in range(count)],
            "edges": [
                edge(f"E{index:04d}", f"N{index:04d}", f"N{index + 1:04d}")
                for index in range(count - 1)
            ],
        }
        with patch("locations.graph.get_graph", return_value=graph):
            route = find_route("N0000", f"N{count - 1:04d}")
        self.assertEqual(len(route["nodeIds"]), count)
        self.assertEqual(route["nodeIds"][0], "N0000")
        self.assertEqual(route["nodeIds"][-1], f"N{count - 1:04d}")
        self.assertEqual(route["total_distance_m"], count - 1)
        self.assertEqual(len(route["segmentDistancesFt"]), count - 1)

    def test_disconnected_large_component_does_not_produce_a_route(self):
        count = 600
        graph = {
            "nodes": [node(f"N{index:04d}", index) for index in range(count)],
            "edges": [
                edge(f"E{index:04d}", f"N{index:04d}", f"N{index + 1:04d}")
                for index in range(count - 2)
            ],
        }
        with patch("locations.graph.get_graph", return_value=graph):
            self.assertIsNone(find_route("N0000", f"N{count - 1:04d}"))

    def test_lower_measured_cost_wins_over_shorter_hop_count(self):
        graph = {
            "nodes": [node(name, index) for index, name in enumerate(("A", "B", "C", "D"))],
            "edges": [
                edge("direct", "A", "D", 20),
                edge("ab", "A", "B", 2),
                edge("bc", "B", "C", 2),
                edge("cd", "C", "D", 2),
            ],
        }
        with patch("locations.graph.get_graph", return_value=graph):
            route = find_route("A", "D")
        self.assertEqual(route["nodeIds"], ["A", "B", "C", "D"])
        self.assertEqual(route["total_distance_m"], 6)

    def test_equal_cost_routes_choose_a_stable_sequence(self):
        graph = {
            "nodes": [node(name, index) for index, name in enumerate(("A", "B", "C", "D"))],
            "edges": [
                edge("ac", "A", "C"),
                edge("cd", "C", "D"),
                edge("ab", "A", "B"),
                edge("bd", "B", "D"),
            ],
        }
        with patch("locations.graph.get_graph", return_value=graph):
            first = find_route("A", "D")["nodeIds"]
            graph["edges"].reverse()
            second = find_route("A", "D")["nodeIds"]
        self.assertEqual(first, ["A", "B", "D"])
        self.assertEqual(second, first)

    def test_zero_length_cycle_does_not_prevent_arrival(self):
        graph = {
            "nodes": [node("A", 0), node("B", 1), node("C", 2)],
            "edges": [edge("ab", "A", "B", 0), edge("bc", "B", "C", 1), edge("ac", "A", "C", 5)],
        }
        with patch("locations.graph.get_graph", return_value=graph):
            route = find_route("A", "C")
        self.assertEqual(route["nodeIds"], ["A", "B", "C"])
        self.assertEqual(route["total_distance_m"], 1)

    def test_construction_and_stairs_are_still_honored(self):
        graph = {
            "nodes": [node(name, index) for index, name in enumerate(("A", "B", "C", "D"))],
            "edges": [
                edge("ab", "A", "B", 1, "construction"),
                edge("bd", "B", "D", 1),
                edge("ac", "A", "C", 2, "stairs"),
                edge("cd", "C", "D", 2),
            ],
        }
        before = copy.deepcopy(graph)
        with patch("locations.graph.get_graph", return_value=graph):
            normal = _find_node_path("A", "D", False)
            no_stairs = _find_node_path("A", "D", True)
            through_closure = _find_node_path("A", "D", False, include_construction=True)
        self.assertEqual(normal[0], ["A", "C", "D"])
        self.assertIsNone(no_stairs)
        self.assertEqual(through_closure[0], ["A", "B", "D"])
        self.assertEqual(graph, before)
