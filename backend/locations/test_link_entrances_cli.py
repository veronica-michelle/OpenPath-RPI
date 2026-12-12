"""Command and planning checks for proposed door-to-walkway links."""

import contextlib
import copy
import io
import json
import tempfile
from pathlib import Path
from unittest import TestCase

from .graph import load_graph
from .link_entrances import main, plan_links
from .test_link_entrances import LOCATIONS, PATHS


class LinkCommandTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.locations = Path(self.folder.name) / "locations.json"
        self.paths = Path(self.folder.name) / "paths.json"
        self.locations.write_text(json.dumps(LOCATIONS, indent=2) + "\n", encoding="utf-8")
        self.paths.write_text(json.dumps(PATHS, indent=2) + "\n", encoding="utf-8")

    def run_command(self, *options):
        output = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            result = main(["link_entrances", str(self.locations), str(self.paths), *options])
        return result, output.getvalue(), errors.getvalue()

    def test_dry_run_lists_links_and_leaves_paths_untouched(self):
        before_locations = self.locations.read_bytes()
        before_paths = self.paths.read_bytes()
        result, output, errors = self.run_command("--dry-run")
        self.assertEqual(result, 0)
        self.assertEqual(errors, "")
        self.assertIn("Would link 2 entrance(s)", output)
        self.assertIn("L01A -> N001", output)
        self.assertIn("L01B -> N003", output)
        self.assertIn("L02A", output)
        self.assertEqual(self.locations.read_bytes(), before_locations)
        self.assertEqual(self.paths.read_bytes(), before_paths)

    def test_real_run_appends_only_the_proposed_links(self):
        self.run_command("--dry-run")
        result, output, _ = self.run_command()
        self.assertEqual(result, 0)
        self.assertIn("Linked 2 entrance(s)", output)
        paths = json.loads(self.paths.read_text(encoding="utf-8"))
        self.assertEqual(len(paths), len(PATHS) + 2)
        self.assertEqual(paths["E0004"]["from"], "L01A")
        self.assertEqual(paths["E0005"]["from"], "L01B")
        self.assertEqual(json.loads(self.locations.read_text(encoding="utf-8")), LOCATIONS)

    def test_linking_again_does_not_add_duplicate_door_edges(self):
        self.run_command()
        before = self.paths.read_bytes()
        result, output, _ = self.run_command()
        self.assertEqual(result, 0)
        self.assertIn("Linked 0 entrance(s)", output)
        self.assertEqual(self.paths.read_bytes(), before)

    def test_invalid_max_is_rejected_before_loading_or_writing(self):
        for value in ("0", "-1", "nan", "inf", "-inf"):
            with self.subTest(value=value):
                before = self.paths.read_bytes()
                result, output, errors = self.run_command(f"--max={value}")
                self.assertEqual(result, 1)
                self.assertEqual(output, "")
                self.assertIn("positive finite", errors)
                self.assertEqual(self.paths.read_bytes(), before)

    def test_custom_max_changes_reported_proposals(self):
        result, output, _ = self.run_command("--max", "0.5", "--dry-run")
        self.assertEqual(result, 0)
        self.assertIn("Would link 0 entrance(s)", output)
        self.assertIn("No walkway point within 0.5 m", output)


class LinkPlanningSafetyTests(TestCase):
    def test_closed_connection_does_not_make_a_point_eligible(self):
        locations = copy.deepcopy(LOCATIONS)
        paths = copy.deepcopy(PATHS)
        locations["N004"] = {
            "id": "N004",
            "coordinates": [42.00001, -73.00001],
            "elevation": 11.0,
        }
        paths["E0004"] = {
            **copy.deepcopy(PATHS["E0001"]),
            "from": "N002",
            "to": "N004",
            "features": {**PATHS["E0001"]["features"], "closed": True},
        }
        with tempfile.TemporaryDirectory() as folder:
            location_path = Path(folder) / "locations.json"
            path_path = Path(folder) / "paths.json"
            location_path.write_text(json.dumps(locations), encoding="utf-8")
            path_path.write_text(json.dumps(paths), encoding="utf-8")
            graph = load_graph(location_path, path_path)
        links, _ = plan_links(locations, paths, graph)
        by_door = {edge["from"]: edge["to"] for edge in links.values()}
        self.assertEqual(by_door["L01A"], "N001")
        self.assertNotIn("N004", by_door.values())

    def test_equal_distance_candidates_have_stable_id_order(self):
        locations = copy.deepcopy(LOCATIONS)
        locations["N002"]["coordinates"] = locations["N001"]["coordinates"]
        with tempfile.TemporaryDirectory() as folder:
            location_path = Path(folder) / "locations.json"
            path_path = Path(folder) / "paths.json"
            location_path.write_text(json.dumps(locations), encoding="utf-8")
            path_path.write_text(json.dumps(PATHS), encoding="utf-8")
            graph = load_graph(location_path, path_path)
        links, _ = plan_links(locations, PATHS, graph)
        by_door = {edge["from"]: edge["to"] for edge in links.values()}
        self.assertEqual(by_door["L01A"], "N001")
