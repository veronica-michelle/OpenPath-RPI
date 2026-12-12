"""CLI-level checks that map import previews do not change campus data."""

import contextlib
import io
import json
import math
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from .osm_import import existing_coordinate_overlaps, main


class ImportCommandTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.kml = root / "campus.kml"
        self.osm = root / "map.json"
        self.locations = root / "locations.json"
        self.paths = root / "paths.json"
        self.kml.write_text(
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            "<Placemark><name>Campus</name><Polygon><outerBoundaryIs><LinearRing>"
            "<coordinates>-73.001,42 -72.999,42 -72.999,42.002 -73.001,42.002"
            "</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>"
            "</Document></kml>",
            encoding="utf-8",
        )
        self.osm.write_text(
            json.dumps(
                {
                    "elements": [
                        {"type": "node", "id": 10, "lat": 42.0005, "lon": -73.0005},
                        {"type": "node", "id": 11, "lat": 42.0005, "lon": -73.0002},
                        {
                            "type": "way",
                            "id": 20,
                            "nodes": [10, 11],
                            "tags": {"highway": "footway", "surface": "concrete"},
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        self.original_locations = '{"N001": {"id": "N001", "coordinates": [42, -73]}}\n'
        self.original_paths = "{}\n"
        self.locations.write_text(self.original_locations, encoding="utf-8")
        self.paths.write_text(self.original_paths, encoding="utf-8")

    def run_command(self, *options):
        output = io.StringIO()
        arguments = [
            "osm_import",
            str(self.kml),
            str(self.locations),
            str(self.paths),
            "--osm-file",
            str(self.osm),
            *options,
        ]
        with (
            patch("locations.osm_import.fetch_elevations", return_value=[10.0, 11.0]) as fetch,
            contextlib.redirect_stdout(output),
        ):
            result = main(arguments)
        fetch.assert_called_once_with([(42.0005, -73.0005), (42.0005, -73.0002)])
        return result, output.getvalue()

    def test_dry_run_reports_counts_without_changing_files(self):
        result, output = self.run_command("--dry-run")
        self.assertEqual(result, 0)
        self.assertIn("Would add 2 path points and 1 edges", output)
        self.assertIn("paved: 1 edge(s)", output)
        self.assertEqual(self.locations.read_text(encoding="utf-8"), self.original_locations)
        self.assertEqual(self.paths.read_text(encoding="utf-8"), self.original_paths)
        self.assertEqual(
            sorted(path.name for path in Path(self.folder.name).iterdir()),
            ["campus.kml", "locations.json", "map.json", "paths.json"],
        )

    def test_import_appends_points_and_edges_to_both_files(self):
        result, output = self.run_command()
        self.assertEqual(result, 0)
        self.assertIn("Added 2 path points and 1 edges", output)
        locations = json.loads(self.locations.read_text(encoding="utf-8"))
        paths = json.loads(self.paths.read_text(encoding="utf-8"))
        self.assertEqual(set(locations), {"N001", "N002", "N003"})
        self.assertEqual(list(paths), ["E0001"])
        self.assertEqual(paths["E0001"]["from"], "N002")
        self.assertEqual(paths["E0001"]["to"], "N003")
        self.assertTrue(paths["E0001"]["features"]["paved"])
        self.assertGreater(paths["E0001"]["distance"], 0)

    def test_preview_and_real_import_propose_the_same_ids(self):
        self.run_command("--dry-run")
        self.assertEqual(self.locations.read_text(encoding="utf-8"), self.original_locations)
        self.run_command()
        self.assertEqual(list(json.loads(self.paths.read_text(encoding="utf-8"))), ["E0001"])
        self.assertEqual(
            list(json.loads(self.locations.read_text(encoding="utf-8")))[-2:], ["N002", "N003"]
        )

    def test_no_polygon_exits_before_elevation_or_file_changes(self):
        self.kml.write_text(
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document/></kml>',
            encoding="utf-8",
        )
        output = io.StringIO()
        with (
            patch("locations.osm_import.fetch_elevations") as fetch,
            contextlib.redirect_stdout(output),
        ):
            result = main(
                [
                    "osm_import",
                    str(self.kml),
                    str(self.locations),
                    str(self.paths),
                    "--osm-file",
                    str(self.osm),
                    "--dry-run",
                ]
            )
        self.assertEqual(result, 1)
        self.assertIn("No polygons found", output.getvalue())
        fetch.assert_not_called()
        self.assertEqual(self.locations.read_text(encoding="utf-8"), self.original_locations)
        self.assertEqual(self.paths.read_text(encoding="utf-8"), self.original_paths)

    def test_malformed_osm_file_stops_before_elevation_or_file_changes(self):
        for contents in ("{broken", '{"elements": [{"type": "way", "nodes": [1]}]}'):
            with self.subTest(contents=contents):
                self.osm.write_text(contents, encoding="utf-8")
                errors = io.StringIO()
                with (
                    patch("locations.osm_import.fetch_elevations") as fetch,
                    contextlib.redirect_stderr(errors),
                ):
                    result = main(
                        [
                            "osm_import",
                            str(self.kml),
                            str(self.locations),
                            str(self.paths),
                            "--osm-file",
                            str(self.osm),
                        ]
                    )
                self.assertEqual(result, 1)
                self.assertIn("OpenStreetMap data", errors.getvalue())
                fetch.assert_not_called()
                self.assertEqual(
                    self.locations.read_text(encoding="utf-8"), self.original_locations
                )
                self.assertEqual(self.paths.read_text(encoding="utf-8"), self.original_paths)

    def test_malformed_kml_stops_before_fetching_osm_or_file_changes(self):
        self.kml.write_text("<kml>", encoding="utf-8")
        errors = io.StringIO()
        with (
            patch("locations.osm_import.fetch_osm") as fetch,
            contextlib.redirect_stderr(errors),
        ):
            result = main(["osm_import", str(self.kml), str(self.locations), str(self.paths)])
        self.assertEqual(result, 1)
        self.assertIn("Could not read campus KML", errors.getvalue())
        fetch.assert_not_called()
        self.assertEqual(self.locations.read_text(encoding="utf-8"), self.original_locations)
        self.assertEqual(self.paths.read_text(encoding="utf-8"), self.original_paths)

    def test_second_import_stops_before_fetching_or_writing(self):
        self.run_command()
        first_locations = self.locations.read_bytes()
        first_paths = self.paths.read_bytes()
        errors = io.StringIO()
        with (
            patch("locations.osm_import.fetch_elevations") as fetch,
            contextlib.redirect_stderr(errors),
        ):
            result = main(
                [
                    "osm_import",
                    str(self.kml),
                    str(self.locations),
                    str(self.paths),
                    "--osm-file",
                    str(self.osm),
                ]
            )
        self.assertEqual(result, 1)
        self.assertIn("2 imported points already exist", errors.getvalue())
        self.assertIn("OSM 10 = N002", errors.getvalue())
        fetch.assert_not_called()
        self.assertEqual(self.locations.read_bytes(), first_locations)
        self.assertEqual(self.paths.read_bytes(), first_paths)

    def test_explicit_override_allows_intentional_duplicate_coordinates(self):
        self.run_command()
        before = json.loads(self.locations.read_text(encoding="utf-8"))
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            result, output = self.run_command("--allow-existing-points")
        self.assertEqual(result, 0)
        self.assertIn("Added 2 path points and 1 edges", output)
        self.assertIn("already exist", errors.getvalue())
        after = json.loads(self.locations.read_text(encoding="utf-8"))
        self.assertEqual(len(after), len(before) + 2)
        self.assertEqual(after["N002"]["coordinates"], after["N004"]["coordinates"])

    def test_overlap_guard_also_applies_to_dry_run(self):
        self.run_command()
        before = (self.locations.read_bytes(), self.paths.read_bytes())
        errors = io.StringIO()
        with (
            patch("locations.osm_import.fetch_elevations") as fetch,
            contextlib.redirect_stderr(errors),
        ):
            result = main(
                [
                    "osm_import",
                    str(self.kml),
                    str(self.locations),
                    str(self.paths),
                    "--osm-file",
                    str(self.osm),
                    "--dry-run",
                ]
            )
        self.assertEqual(result, 1)
        self.assertIn("--allow-existing-points", errors.getvalue())
        fetch.assert_not_called()
        self.assertEqual((self.locations.read_bytes(), self.paths.read_bytes()), before)

    def test_overlap_guard_uses_saved_coordinate_precision(self):
        locations = {
            "N001": {"coordinates": [42.00000004, -73.0]},
            "N002": {"coordinates": [42.1, -73.0]},
            "L01": {"coordinates": [42.2, -73.0]},
        }
        incoming = [
            (10, (42.0, -73.0)),
            (11, (42.10000006, -73.0)),
            (12, (42.2, -73.0)),
        ]
        self.assertEqual(existing_coordinate_overlaps(locations, incoming), [(10, "N001")])

    def test_overlap_guard_ignores_invalid_existing_point_coordinates(self):
        locations = {
            "N001": {"coordinates": [math.nan, -73.0]},
            "N002": {"coordinates": [True, -73.0]},
            "N003": {"coordinates": "42,-73"},
            "N004": {},
        }
        self.assertEqual(existing_coordinate_overlaps(locations, [(1, (42.0, -73.0))]), [])
