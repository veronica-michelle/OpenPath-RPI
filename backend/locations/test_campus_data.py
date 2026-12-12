"""Checks on the committed campus data files, run in CI on every pull request.

The other suites use small hand-made graphs. These read data/locations.json and
data/paths.json themselves, so a data change that breaks routing (a dangling
edge, an orphaned point, a malformed id) fails the build before it is merged.
"""

import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from . import graph
from .osm_import import read_areas
from .prune_orphans import orphan_ids
from .validate_graph import components, validate

KML = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
  <Placemark><name>  Central
     Campus </name><Polygon><outerBoundaryIs><LinearRing><coordinates>
    -73.0,42.0,0 -73.0,42.1,0 -72.9,42.1,0 -73.0,42.0,0
  </coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
  <Placemark><name>Just a pin</name><Point><coordinates>-73,42,0</coordinates></Point></Placemark>
</Document></kml>
"""


class CampusDataTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.campus = graph.load_graph(graph.LOCATIONS_PATH, graph.PATHS_PATH)

    def test_campus_data_has_no_validation_errors(self):
        errors, _ = validate(self.campus)
        self.assertEqual(errors, [])

    def test_every_path_point_is_used_by_an_edge(self):
        locations = graph._load_json(graph.LOCATIONS_PATH)
        paths = graph._load_json(graph.PATHS_PATH)
        self.assertEqual(orphan_ids(locations, paths), [])

    def test_every_entrance_can_reach_every_other_entrance(self):
        entrances = {
            entrance["id"]
            for node in self.campus["nodes"]
            for entrance in node.get("entrances", [])
        }
        campus = components(self.campus)[0]
        self.assertEqual(entrances - campus, set())

    def test_buildings_route_to_each_other_on_the_real_map(self):
        buildings = [node["id"] for node in self.campus["nodes"] if node["type"] == "location"]
        with patch("locations.graph.get_graph", return_value=graph.get_graph()):
            for destination in buildings[1:]:
                with self.subTest(destination=destination):
                    self.assertIsNotNone(graph.find_route(buildings[0], destination))


class ReadAreasTests(TestCase):
    """read_areas used to fail with NameError because of a misspelled import alias."""

    def test_reads_named_polygons_and_skips_other_placemarks(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "areas.kml"
            path.write_text(KML, encoding="utf-8")
            areas = read_areas(path)
        self.assertEqual(list(areas), ["Central Campus"])
        self.assertEqual(areas["Central Campus"][:2], [(42.0, -73.0), (42.1, -73.0)])
