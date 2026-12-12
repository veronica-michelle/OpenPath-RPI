"""Regression checks for measuring saved path edges without damaging source data."""

import contextlib
import copy
import io
import json
import math
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from .edge_calculator import fill_paths, main

LOCATIONS = {
    "N001": {"id": "N001", "coordinates": [42.0, -73.0], "elevation": 10.0},
    "N002": {"id": "N002", "coordinates": [42.0001, -73.0], "elevation": 11.0},
    "N003": {"id": "N003", "coordinates": [42.0002, -73.0], "elevation": 11.0},
}
PATHS = {
    "E0001": {
        "from": "N001",
        "to": "N002",
        "distance": None,
        "features": {"paved": True, "stairs": False, "gradient": 0.0},
    },
    "E0002": {
        "from": "N002",
        "to": "N003",
        "distance": 123.0,
        "features": {"paved": False, "stairs": False, "gradient": 9.0},
    },
}


class EdgeCalculationTests(TestCase):
    def test_missing_distance_is_measured_without_replacing_surveyed_distance(self):
        paths = copy.deepcopy(PATHS)
        self.assertEqual(fill_paths(LOCATIONS, paths), {})
        self.assertGreater(paths["E0001"]["distance"], 0)
        self.assertGreater(paths["E0001"]["features"]["gradient"], 0)
        self.assertEqual(paths["E0002"]["distance"], 123.0)
        self.assertEqual(paths["E0002"]["features"]["gradient"], 0.0)
        self.assertTrue(paths["E0001"]["features"]["paved"])

    def test_invalid_saved_distances_are_reported_instead_of_overwritten(self):
        for invalid in (True, -1, math.nan, math.inf, "12 m"):
            with self.subTest(invalid=invalid):
                paths = copy.deepcopy(PATHS)
                paths["E0001"]["distance"] = invalid
                problems = fill_paths(LOCATIONS, paths)
                self.assertIn("distance must be", problems["E0001"])
                if isinstance(invalid, float) and math.isnan(invalid):
                    self.assertTrue(math.isnan(paths["E0001"]["distance"]))
                else:
                    self.assertEqual(paths["E0001"]["distance"], invalid)

    def test_unknown_endpoint_is_reported_without_modifying_edge(self):
        paths = copy.deepcopy(PATHS)
        paths["E0001"]["from"] = "missing"
        before = copy.deepcopy(paths["E0001"])
        problems = fill_paths(LOCATIONS, paths)
        self.assertIn("unknown node id", problems["E0001"])
        self.assertEqual(paths["E0001"], before)


class EdgeCalculatorCommandTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.locations = root / "locations.json"
        self.paths = root / "paths.json"
        self.locations.write_text(json.dumps(LOCATIONS), encoding="utf-8")
        self.paths.write_text(json.dumps(PATHS, indent=2) + "\n", encoding="utf-8")

    def run_command(self, *options):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = main(["edge_calculator", str(self.locations), str(self.paths), *options])
        return result, output.getvalue()

    def test_dry_run_reports_distances_without_editing_file(self):
        before = self.paths.read_bytes()
        result, output = self.run_command("--dry-run")
        self.assertEqual(result, 0)
        self.assertIn("Would measure 2 edge(s)", output)
        self.assertIn("E0001", output)
        self.assertEqual(self.paths.read_bytes(), before)

    def test_real_run_updates_complete_json_and_retains_surveyed_distance(self):
        result, output = self.run_command()
        self.assertEqual(result, 0)
        self.assertIn("Measured 2 edge(s)", output)
        paths = json.loads(self.paths.read_text(encoding="utf-8"))
        self.assertGreater(paths["E0001"]["distance"], 0)
        self.assertEqual(paths["E0002"]["distance"], 123.0)
        self.assertEqual(
            sorted(path.name for path in Path(self.folder.name).iterdir()),
            ["locations.json", "paths.json"],
        )

    def test_one_invalid_edge_prevents_all_file_changes(self):
        data = copy.deepcopy(PATHS)
        data["E0002"]["to"] = "missing"
        self.paths.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        before = self.paths.read_bytes()
        result, output = self.run_command()
        self.assertEqual(result, 1)
        self.assertIn("1 problem(s)", output)
        self.assertIn("unknown node id", output)
        self.assertEqual(self.paths.read_bytes(), before)

    def test_invalid_distance_prevents_file_changes(self):
        data = copy.deepcopy(PATHS)
        data["E0001"]["distance"] = -1
        self.paths.write_text(json.dumps(data), encoding="utf-8")
        before = self.paths.read_bytes()
        result, output = self.run_command()
        self.assertEqual(result, 1)
        self.assertIn("distance must be", output)
        self.assertEqual(self.paths.read_bytes(), before)

    def test_failed_replace_preserves_original_paths_file(self):
        before = self.paths.read_bytes()
        with patch("locations.edge_calculator.os.replace", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.run_command()
        self.assertEqual(self.paths.read_bytes(), before)
        self.assertEqual(
            sorted(path.name for path in Path(self.folder.name).iterdir()),
            ["locations.json", "paths.json"],
        )
