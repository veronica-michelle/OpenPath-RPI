"""Connectivity checks should describe the routes available to users."""

import copy
import json
import tempfile
from pathlib import Path
from unittest import TestCase

from .graph import load_graph
from .validate_graph import components, validate


def point(node_id, longitude, mock=False):
    return {
        "id": node_id,
        "type": "path",
        "lat": 42.0,
        "lng": longitude,
        "mock": mock,
    }


def edge(a, b, kind="path"):
    return {"id": f"{a}-{b}", "a": a, "b": b, "type": kind, "dist": 10.0}


class ConnectivityTests(TestCase):
    def setUp(self):
        self.graph = {
            "nodes": [
                point("N001", -73.0),
                point("N002", -73.0001),
                point("N003", -73.0002),
                point("N004", -73.0003),
            ],
            "edges": [
                edge("N001", "N002"),
                edge("N002", "N003"),
                edge("N003", "N004", "construction"),
            ],
        }

    def test_closed_bridge_creates_an_unreachable_area(self):
        errors, notes = validate(self.graph)
        self.assertTrue(
            any("unreachable from campus" in item and "N004" in item for item in errors)
        )
        self.assertTrue(any("connected areas: 2" in item for item in notes))

    def test_open_bridge_restores_traversable_connectivity(self):
        self.graph["edges"][-1]["type"] = "path"
        errors, notes = validate(self.graph)
        self.assertFalse(any("unreachable" in item for item in errors))
        self.assertTrue(any("connected areas: 1" in item for item in notes))

    def test_alternate_open_path_keeps_an_area_reachable(self):
        self.graph["edges"].append(edge("N001", "N004"))
        errors, notes = validate(self.graph)
        self.assertFalse(any("unreachable" in item for item in errors))
        self.assertTrue(any("connected areas: 1" in item for item in notes))

    def test_mock_island_remains_a_note_not_an_error(self):
        self.graph["nodes"][-1]["mock"] = True
        errors, notes = validate(self.graph)
        self.assertFalse(any("unreachable" in item for item in errors))
        self.assertTrue(any("intentional disconnected area (mock): N004" in item for item in notes))

    def test_stairs_remain_a_connection_for_non_accessible_routes(self):
        self.graph["edges"][-1]["type"] = "stairs"
        errors, notes = validate(self.graph)
        self.assertFalse(any("unreachable" in item for item in errors))
        self.assertTrue(any("connected areas: 1" in item for item in notes))

    def test_components_can_exclude_multiple_unusable_edge_types(self):
        self.graph["edges"][1]["type"] = "stairs"
        groups = components(self.graph, skip_edge_types={"stairs", "construction"})
        self.assertEqual(groups[0], {"N001", "N002"})
        self.assertEqual(len(groups), 3)

    def test_source_closed_flag_becomes_a_construction_gap(self):
        locations = {
            node["id"]: {
                "id": node["id"],
                "coordinates": [node["lat"], node["lng"]],
                "elevation": 10.0,
            }
            for node in self.graph["nodes"]
        }
        paths = {}
        for index, item in enumerate(self.graph["edges"], start=1):
            paths[f"E{index:04d}"] = {
                "from": item["a"],
                "to": item["b"],
                "distance": item["dist"],
                "features": {
                    "closed": item["type"] == "construction",
                    "stairs": False,
                    "paved": True,
                    "ramp": False,
                    "gradient": 0.0,
                },
            }
        with tempfile.TemporaryDirectory() as folder:
            location_path = Path(folder) / "locations.json"
            path_path = Path(folder) / "paths.json"
            location_path.write_text(json.dumps(locations), encoding="utf-8")
            path_path.write_text(json.dumps(paths), encoding="utf-8")
            loaded = load_graph(location_path, path_path)
        self.assertEqual(loaded["edges"][-1]["type"], "construction")
        errors, _ = validate(loaded)
        self.assertTrue(any("N004" in item and "unreachable" in item for item in errors))

    def test_validation_does_not_mutate_the_source_graph(self):
        before = copy.deepcopy(self.graph)
        validate(self.graph)
        self.assertEqual(self.graph, before)
