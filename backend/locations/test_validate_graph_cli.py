"""Machine-readable map validation output for data review and automation."""

import contextlib
import io
import json
import tempfile
from pathlib import Path
from unittest import TestCase

from .validate_graph import main


class ValidateGraphCommandTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.locations = root / "locations.json"
        self.paths = root / "paths.json"
        self.locations.write_text(
            json.dumps(
                {
                    "N001": {"id": "N001", "coordinates": [42.0, -73.0], "elevation": 10.0},
                    "N002": {"id": "N002", "coordinates": [42.0001, -73.0], "elevation": 10.0},
                }
            ),
            encoding="utf-8",
        )
        self.paths.write_text(
            json.dumps(
                {
                    "E0001": {
                        "from": "N001",
                        "to": "N002",
                        "distance": 11.0,
                        "features": {
                            "closed": False,
                            "stairs": False,
                            "paved": True,
                            "ramp": False,
                            "gradient": 0.0,
                        },
                    },
                }
            ),
            encoding="utf-8",
        )

    def run_command(self, *options):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = main(["validate_graph", str(self.locations), str(self.paths), *options])
        return result, output.getvalue()

    def test_json_report_is_valid_for_a_connected_graph(self):
        result, output = self.run_command("--json")
        self.assertEqual(result, 0)
        report = json.loads(output)
        self.assertTrue(report["valid"])
        self.assertEqual(
            report["counts"],
            {
                "nodes": 2,
                "edges": 1,
                "entrances": 0,
                "scenarios": 0,
            },
        )
        self.assertEqual(
            report["files"],
            {
                "locations": str(self.locations),
                "paths": str(self.paths),
            },
        )
        self.assertEqual(report["errors"], [])
        self.assertTrue(any("connected areas: 1" in note for note in report["notes"]))

    def test_json_report_includes_closed_path_gap_and_failing_exit_status(self):
        data = json.loads(self.paths.read_text(encoding="utf-8"))
        data["E0001"]["features"]["closed"] = True
        self.paths.write_text(json.dumps(data), encoding="utf-8")
        result, output = self.run_command("--json")
        self.assertEqual(result, 1)
        report = json.loads(output)
        self.assertFalse(report["valid"])
        self.assertEqual(report["counts"]["edges"], 1)
        self.assertTrue(any("unreachable from campus" in item for item in report["errors"]))
        self.assertTrue(any("connected areas: 2" in item for item in report["notes"]))

    def test_json_load_error_is_still_parseable(self):
        self.paths.write_text("broken JSON", encoding="utf-8")
        result, output = self.run_command("--json")
        self.assertEqual(result, 1)
        report = json.loads(output)
        self.assertFalse(report["valid"])
        self.assertIsNone(report["counts"])
        self.assertEqual(report["notes"], [])
        self.assertIn("Could not load map data", report["errors"][0])

    def test_missing_file_produces_a_parseable_error(self):
        self.paths.unlink()
        result, output = self.run_command("--json")
        self.assertEqual(result, 1)
        report = json.loads(output)
        self.assertFalse(report["valid"])
        self.assertIn("Could not load map data", report["errors"][0])

    def test_plain_text_mode_retains_human_readable_report(self):
        result, output = self.run_command()
        self.assertEqual(result, 0)
        self.assertIn("Checked locations.json and paths.json", output)
        self.assertIn("2 nodes, 1 edges, 0 entrances, 0 scenarios", output)
        self.assertIn("No errors.", output)

    def test_plain_text_mode_reports_closed_path_gap(self):
        data = json.loads(self.paths.read_text(encoding="utf-8"))
        data["E0001"]["features"]["closed"] = True
        self.paths.write_text(json.dumps(data), encoding="utf-8")
        result, output = self.run_command()
        self.assertEqual(result, 1)
        self.assertIn("unreachable from campus", output)
        self.assertIn("error(s)", output)
