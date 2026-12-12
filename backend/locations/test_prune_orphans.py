"""Orphaned path points: finding them, removing them, and how validation reports them."""

import copy
import json
from unittest import TestCase

from . import tests as shared_fixtures
from .prune_orphans import orphan_ids, remove_entries
from .validate_graph import validate

# Sample locations containing one building, one entrance,
# and three path points.
LOCATIONS_TEXT = """{
    "L01": {
        "id": "L01",
        "name": "Hall",
        "entrances": [
            {
                "id": "L01A"
            }
        ]
    },
    "N001": {
        "id": "N001",
        "coordinates": [42.0, -73.0]
    },
    "N002": {
        "id": "N002",
        "coordinates": [42.1, -73.0]
    },
    "N003": {
        "id": "N003",
        "coordinates": [42.2, -73.0]
    }
}
"""

# Connect the building entrance to N001, leaving N002 and N003 orphaned.
PATHS = {"E0001": {"from": "L01A", "to": "N001"}}


# Tests for identifying and removing orphaned path points.
class PruneOrphansTests(TestCase):
    def test_finds_path_points_without_edges_but_never_buildings(self):
        # Convert the sample JSON into a Python dictionary.
        locations = json.loads(LOCATIONS_TEXT)

        # Only path points without connecting edges should be orphaned.
        self.assertEqual(orphan_ids(locations, PATHS), ["N002", "N003"])

        # With no edges, all path points are orphaned,
        # but the building should still be excluded.
        self.assertEqual(orphan_ids(locations, {}), ["N001", "N002", "N003"])

    def test_removes_middle_and_final_entries_and_keeps_valid_json(self):
        # Remove entries from the middle and end of the JSON object.
        updated = remove_entries(LOCATIONS_TEXT, ["N002", "N003"])

        # Verify that the updated JSON is valid and only contains
        # the building and the connected path point.
        self.assertEqual(list(json.loads(updated)), ["L01", "N001"])

        # Check that the original formatting before N001 is preserved.
        self.assertTrue(LOCATIONS_TEXT.startswith(updated.split('    "N001"')[0]))

        # Verify that the remaining entry ends correctly without
        # an unnecessary trailing comma.
        self.assertIn('"coordinates": [42.0, -73.0]\n    }\n}', updated)

    def test_nested_keys_with_the_same_name_are_not_touched(self):
        # L01A is a nested entrance ID, not a top-level location key.
        # Attempting to remove it should leave the locations unchanged.
        updated = remove_entries(LOCATIONS_TEXT, ["L01A"])
        self.assertEqual(json.loads(updated), json.loads(LOCATIONS_TEXT))

    def test_no_keys_is_a_no_op(self):
        # An empty removal list should return the exact original text.
        self.assertEqual(remove_entries(LOCATIONS_TEXT, []), LOCATIONS_TEXT)


# Tests for how graph validation reports invalid IDs,
# orphaned path points, and unreachable nodes.
class ValidateCleanupTests(TestCase):
    def graph(self):
        # Create an independent copy of the shared graph fixture
        # so changes made by one test do not affect other tests.
        return copy.deepcopy(shared_fixtures.ValidateGraphTests.BASE)

    def test_rejects_ids_with_unusual_characters(self):
        graph = self.graph()

        # Replace a valid node ID with one containing an invalid character.
        graph["nodes"][2]["id"] = "p1?"

        # Update the corresponding edge references so they still
        # point to the renamed node.
        graph["edges"][0]["b"] = graph["edges"][1]["a"] = "p1?"

        # Run validation and ignore the second return value.
        errors, _ = validate(graph)

        # Verify that validation reports the invalid character.
        self.assertIn("id 'p1?' may only use letters, digits, '-' and '_'", errors)

    def test_edgeless_points_are_reported_together(self):
        graph = self.graph()

        # Add three path points without connecting them to any edges.
        for number in range(3):
            graph["nodes"].append({
                "id": "old{}".format(number),
                "lat": 42.0,
                "lng": -73.0,
                "type": "path"
            })

        # Validate the graph containing the orphaned points.
        errors, _ = validate(graph)

        # All orphaned points should appear in a single error message
        # that includes their IDs and the recommended cleanup command.
        self.assertEqual(
            errors,
            ["3 path point(s) have no edges (run locations.prune_orphans): old0, old1, old2"],
        )

    def test_connected_but_cut_off_points_are_still_listed_as_unreachable(self):
        graph = self.graph()

        # Add two path points that are disconnected from the main campus graph.
        graph["nodes"] += [
            {"id": "x1", "lat": 42.0, "lng": -73.0, "type": "path"},
            {"id": "x2", "lat": 42.0, "lng": -73.0, "type": "path"},
        ]

        # Connect the two new points to each other, but not to campus.
        # They are no longer edgeless, but they remain unreachable.
        graph["edges"].append({"a": "x1", "b": "x2", "type": "path"})

        errors, _ = validate(graph)

        # Verify that validation distinguishes unreachable points
        # from orphaned points and reports the disconnected component.
        self.assertEqual(errors, ["unreachable from campus (not marked mock): x1, x2"])