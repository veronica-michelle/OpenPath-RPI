"""Tests for turning OpenStreetMap walkways into path points and edges."""

import json
import math
import os
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from .osm_import import (
    _format_edge,
    _format_point,
    append_entries,
    append_entries_pair,
    build_network,
    edge_features,
    fetch_elevations,
    inside,
    is_walkable_road,
    is_walkway,
    main,
    new_entries,
    read_areas,
    simplify,
    validate_osm_payload,
)

SQUARE = [(0.0, 0.0), (0.0, 0.001), (0.001, 0.001), (0.001, 0.0)]


def kml_area(name, coordinates, inner_coordinates=None):
    inner = (
        f"<innerBoundaryIs><LinearRing><coordinates>{inner_coordinates}</coordinates>"
        "</LinearRing></innerBoundaryIs>"
        if inner_coordinates
        else ""
    )
    return (
        f"<Placemark><name>{name}</name><Polygon><outerBoundaryIs><LinearRing>"
        f"<coordinates>{coordinates}</coordinates></LinearRing></outerBoundaryIs>"
        f"{inner}</Polygon></Placemark>"
    )


def read_sample_kml(*placemarks):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "areas.kml"
        path.write_text(
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            + "".join(placemarks)
            + "</Document></kml>",
            encoding="utf-8",
        )
        return read_areas(path)


def osm(nodes, ways):
    elements = [
        {"type": "node", "id": i, "lat": lat, "lon": lng} for i, (lat, lng) in nodes.items()
    ]
    elements += [
        {"type": "way", "id": 100 + n, "nodes": ids, "tags": tags}
        for n, (ids, tags) in enumerate(ways)
    ]
    return {"elements": elements}


class GeometryTests(TestCase):
    def test_repository_kml_has_usable_campus_polygons(self):
        path = Path(__file__).resolve().parents[2] / "data" / "rpi_map.kml"
        areas = read_areas(path)
        self.assertGreaterEqual(len(areas), 6)
        self.assertIn("Old Academic Campus", areas)
        self.assertTrue(all(len(points) >= 3 for points in areas.values()))
        self.assertTrue(
            all(
                42.0 < lat < 43.0 and -74.0 < lng < -73.0
                for polygon in areas.values()
                for lat, lng in polygon
            )
        )

    def test_kml_uses_outer_boundary_and_ignores_non_polygons(self):
        areas = read_sample_kml(
            kml_area(
                "Campus",
                "-73,42,0 -72,42,0 -72,43,0 -73,42,0",
                "-72.9,42.1 -72.8,42.1 -72.8,42.2 -72.9,42.1",
            ),
            "<Placemark><name>Building</name><Point><coordinates>-73,42</coordinates>"
            "</Point></Placemark>",
        )
        self.assertEqual(areas, {"Campus": [(42.0, -73.0), (42.0, -72.0), (43.0, -72.0)]})

    def test_kml_keeps_same_named_polygons_separate(self):
        polygon = "-73,42 -72,42 -72,43"
        areas = read_sample_kml(kml_area("Campus", polygon), kml_area("Campus", polygon))
        self.assertEqual(list(areas), ["Campus", "Campus (2)"])

    def test_kml_normalizes_whitespace_in_area_names(self):
        areas = read_sample_kml(kml_area("North  Campus\n Area", "-73,42 -72,42 -72,43"))
        self.assertEqual(list(areas), ["North Campus Area"])

    def test_kml_requires_three_distinct_points(self):
        for coordinates in ("", "-73,42", "-73,42 -72,42 -73,42"):
            with self.subTest(coordinates=coordinates):
                with self.assertRaisesRegex(ValueError, "three distinct points"):
                    read_sample_kml(kml_area("Bad", coordinates))

    def test_kml_rejects_invalid_or_out_of_range_coordinates(self):
        for bad in ("nope", "-73,nope", "-73,91", "-181,42", "nan,42"):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, "KML area 'Bad'"):
                    read_sample_kml(kml_area("Bad", f"-73,42 -72,42 {bad}"))

    def test_inside(self):
        self.assertTrue(inside((0.0005, 0.0005), SQUARE))
        self.assertFalse(inside((0.002, 0.0005), SQUARE))

    def test_polygon_boundary_counts_as_inside(self):
        for point in ((0.0, 0.0), (0.0, 0.0005), (0.0005, 0.001)):
            with self.subTest(point=point):
                self.assertTrue(inside(point, SQUARE))

    def test_simplify_drops_points_on_a_straight_line_only(self):
        straight = [(0.0, 0.0), (0.0, 0.0001), (0.0, 0.0002)]
        self.assertEqual(simplify(straight), [0, 2])
        bent = [(0.0, 0.0), (0.0001, 0.0001), (0.0, 0.0002)]
        self.assertEqual(simplify(bent), [0, 1, 2])


class FeatureTests(TestCase):
    def test_tags_set_features_and_unknowns_default_to_false(self):
        steps = edge_features({"highway": "steps", "surface": "concrete"})
        self.assertTrue(steps["stairs"] and steps["paved"])
        plain = edge_features({"highway": "footway"})
        self.assertFalse(any(plain[key] for key in ("paved", "stairs", "ramp", "closed")))


class NetworkTests(TestCase):
    def test_openstreetmap_response_requires_an_elements_array(self):
        for invalid in (None, [], {}, {"elements": None}, {"elements": {}}):
            with self.subTest(invalid=invalid):
                with self.assertRaisesRegex(ValueError, "elements array"):
                    validate_osm_payload(invalid)

    def test_openstreetmap_nodes_require_distinct_ids_and_earth_coordinates(self):
        valid_node = {"type": "node", "id": 1, "lat": 42.0, "lon": -73.0}
        cases = [
            ({**valid_node, "id": True}, "invalid id"),
            ({**valid_node, "lat": None}, "invalid lat"),
            ({**valid_node, "lat": math.nan}, "invalid lat"),
            ({**valid_node, "lat": 91}, "invalid lat"),
            ({**valid_node, "lon": -181}, "invalid lon"),
        ]
        for node, message in cases:
            with self.subTest(node=node):
                with self.assertRaisesRegex(ValueError, message):
                    validate_osm_payload({"elements": [node]})
        with self.assertRaisesRegex(ValueError, "Duplicate OpenStreetMap node id 1"):
            validate_osm_payload({"elements": [valid_node, valid_node]})

    def test_openstreetmap_ways_require_nodes_and_object_tags(self):
        cases = [
            ({"type": "way", "nodes": None}, "node ids"),
            ({"type": "way", "nodes": [1]}, "node ids"),
            ({"type": "way", "nodes": [1, True]}, "node ids"),
            ({"type": "way", "nodes": [1, 2], "tags": []}, "invalid tags"),
        ]
        for way, message in cases:
            with self.subTest(way=way):
                with self.assertRaisesRegex(ValueError, message):
                    validate_osm_payload({"elements": [way]})

    def test_unsupported_relation_elements_are_ignored(self):
        payload = {"elements": [{"type": "relation", "id": 7}]}
        self.assertIsNone(validate_osm_payload(payload))
        self.assertEqual(build_network(payload, {"Area": SQUARE}), ([], []))

    def test_way_with_missing_middle_node_does_not_invent_an_edge(self):
        data = osm(
            {1: (0.0002, 0.0002), 3: (0.0002, 0.0008)},
            [([1, 2, 3], {"highway": "footway"})],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        self.assertEqual(points, [])
        self.assertEqual(edges, [])

    def test_missing_node_splits_a_way_without_discarding_valid_segments(self):
        data = osm(
            {
                1: (0.0002, 0.0001),
                2: (0.0002, 0.0003),
                4: (0.0002, 0.0007),
                5: (0.0002, 0.0009),
            },
            [([1, 2, 3, 4, 5], {"highway": "footway"})],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        self.assertEqual({point_id for point_id, _ in points}, {1, 2})
        self.assertEqual([(edge["from"], edge["to"]) for edge in edges], [(1, 2)])

    def test_way_crossing_area_with_both_nodes_outside_is_kept(self):
        data = osm(
            {1: (0.0005, -0.0002), 2: (0.0005, 0.0012)},
            [([1, 2], {"highway": "footway"})],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        self.assertEqual({point_id for point_id, _ in points}, {1, 2})
        self.assertEqual(len(edges), 1)

    def test_way_outside_area_stays_excluded(self):
        data = osm(
            {1: (0.002, -0.0002), 2: (0.002, 0.0012)},
            [([1, 2], {"highway": "footway"})],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        self.assertEqual((points, edges), ([], []))

    def test_diagonal_touching_polygon_corner_is_kept(self):
        data = osm(
            {1: (-0.001, 0.001), 2: (0.001, -0.001)},
            [([1, 2], {"highway": "footway"})],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        self.assertEqual(len(points), 2)
        self.assertEqual(len(edges), 1)

    def test_missing_road_node_cannot_connect_separate_walkways(self):
        data = osm(
            {
                1: (0.0002, 0.0002),
                2: (0.0002, 0.0003),
                4: (0.0002, 0.0007),
                5: (0.0002, 0.0008),
            },
            [
                ([1, 2], {"highway": "footway"}),
                ([4, 5], {"highway": "footway"}),
                ([2, 3, 4], {"highway": "service"}),
            ],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        self.assertEqual(len(edges), 1)
        self.assertEqual({point_id for point_id, _ in points}, {1, 2})

    def test_private_and_motor_only_ways_do_not_expand_network(self):
        self.assertFalse(is_walkway({"highway": "footway", "access": "private"}))
        self.assertFalse(is_walkable_road({"highway": "motorway"}))
        self.assertFalse(is_walkable_road({"highway": "service", "foot": "no"}))

    def test_keeps_walkways_in_areas_and_joins_pieces_by_road(self):
        nodes = {
            1: (0.0002, 0.0002),
            2: (0.0002, 0.0004),
            3: (0.0002, 0.0006),
            4: (0.0008, 0.0006),
            5: (0.0008, 0.0008),
            6: (0.01, 0.01),
            7: (0.01, 0.011),
        }
        data = osm(
            nodes,
            [
                ([1, 2, 3], {"highway": "footway"}),
                ([4, 5], {"highway": "steps"}),
                ([3, 4], {"highway": "service"}),  # street joining the two pieces
                ([6, 7], {"highway": "footway"}),  # outside every area
                ([1, 5], {"highway": "footway", "access": "private"}),
            ],
        )
        points, edges = build_network(data, {"Area": SQUARE})
        ids = {point_id for point_id, _ in points}
        self.assertEqual(ids, {1, 3, 4, 5})  # 2 lies on a straight line
        self.assertIn({"from": 1, "to": 3}, [{"from": e["from"], "to": e["to"]} for e in edges])
        self.assertEqual(sum(edge["features"]["stairs"] for edge in edges), 1)
        self.assertEqual(len(edges), 3)


class OutputTests(TestCase):
    def test_pair_append_updates_both_files_with_valid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            locations_path = Path(folder) / "locations.json"
            paths_path = Path(folder) / "paths.json"
            locations_path.write_text('{"N001": {"id": "N001"}}\n', encoding="utf-8")
            paths_path.write_text("{}\n", encoding="utf-8")
            append_entries_pair(
                locations_path,
                ['    "N002": {"id": "N002"}'],
                paths_path,
                ['    "E0001": {"from": "N001", "to": "N002"}'],
            )
            self.assertEqual(
                set(json.loads(locations_path.read_text(encoding="utf-8"))), {"N001", "N002"}
            )
            self.assertEqual(set(json.loads(paths_path.read_text(encoding="utf-8"))), {"E0001"})
            self.assertEqual(
                sorted(path.name for path in Path(folder).iterdir()),
                ["locations.json", "paths.json"],
            )

    def test_pair_append_preserves_both_files_if_generated_json_is_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            locations_path = Path(folder) / "locations.json"
            paths_path = Path(folder) / "paths.json"
            original_locations = '{"N001": {"id": "N001"}}\n'
            original_paths = "{}\n"
            locations_path.write_text(original_locations, encoding="utf-8")
            paths_path.write_text(original_paths, encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                append_entries_pair(
                    locations_path,
                    ['    "N002": {"id": "N002"}'],
                    paths_path,
                    ['    "E0001": {"from": }'],
                )
            self.assertEqual(locations_path.read_text(encoding="utf-8"), original_locations)
            self.assertEqual(paths_path.read_text(encoding="utf-8"), original_paths)
            self.assertEqual(
                sorted(path.name for path in Path(folder).iterdir()),
                ["locations.json", "paths.json"],
            )

    def test_pair_append_restores_locations_if_paths_replace_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            locations_path = Path(folder) / "locations.json"
            paths_path = Path(folder) / "paths.json"
            original_locations = '{"N001": {"id": "N001"}}\n'
            original_paths = "{}\n"
            locations_path.write_text(original_locations, encoding="utf-8")
            paths_path.write_text(original_paths, encoding="utf-8")
            replace = os.replace
            failed = False

            def fail_second_replace(source, target):
                nonlocal failed
                if target == paths_path and not failed:
                    failed = True
                    raise OSError("disk full")
                replace(source, target)

            with patch("locations.osm_import.os.replace", side_effect=fail_second_replace):
                with self.assertRaisesRegex(OSError, "disk full"):
                    append_entries_pair(
                        locations_path,
                        ['    "N002": {"id": "N002"}'],
                        paths_path,
                        ['    "E0001": {"from": "N001", "to": "N002"}'],
                    )
            self.assertTrue(failed)
            self.assertEqual(locations_path.read_text(encoding="utf-8"), original_locations)
            self.assertEqual(paths_path.read_text(encoding="utf-8"), original_paths)
            self.assertEqual(
                sorted(path.name for path in Path(folder).iterdir()),
                ["locations.json", "paths.json"],
            )

    def test_pair_append_with_no_entries_does_not_touch_files(self):
        with tempfile.TemporaryDirectory() as folder:
            locations_path = Path(folder) / "locations.json"
            paths_path = Path(folder) / "paths.json"
            locations_path.write_text("{}\n", encoding="utf-8")
            paths_path.write_text("{}\n", encoding="utf-8")
            with patch("locations.osm_import.os.replace") as replace:
                append_entries_pair(locations_path, [], paths_path, [])
            replace.assert_not_called()

    def test_pair_append_keeps_backup_if_rollback_itself_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            locations_path = Path(folder) / "locations.json"
            paths_path = Path(folder) / "paths.json"
            original = '{"N001": {"id": "N001"}}\n'
            locations_path.write_text(original, encoding="utf-8")
            paths_path.write_text("{}\n", encoding="utf-8")
            replace = os.replace
            calls = 0

            def fail_commit_and_restore(source, target):
                nonlocal calls
                calls += 1
                if calls >= 2:
                    raise OSError("replace failed")
                replace(source, target)

            with patch("locations.osm_import.os.replace", side_effect=fail_commit_and_restore):
                with self.assertRaisesRegex(OSError, "original saved at"):
                    append_entries_pair(
                        locations_path,
                        ['    "N002": {"id": "N002"}'],
                        paths_path,
                        ['    "E0001": {"from": "N001", "to": "N002"}'],
                    )
            backup_paths = [
                path for path in Path(folder).iterdir() if path.name.startswith(".locations.json.")
            ]
            self.assertEqual(len(backup_paths), 1)
            self.assertEqual(backup_paths[0].read_text(encoding="utf-8"), original)

    def test_elevation_batches_match_requested_points(self):
        points = [(42.0 + index / 10000, -73.0) for index in range(101)]
        responses = [
            {"results": [{"elevation": 10.0}] * 100},
            {"results": [{"elevation": 11.0}]},
        ]
        with patch("locations.osm_import._get_json", side_effect=responses) as request:
            with patch("locations.osm_import.time.sleep") as sleep:
                elevations = fetch_elevations(points)
        self.assertEqual(elevations, [10.0] * 100 + [11.0])
        self.assertEqual(request.call_count, 2)
        sleep.assert_called_once()

    def test_no_elevation_request_when_network_has_no_points(self):
        with patch("locations.osm_import._get_json") as request:
            self.assertEqual(fetch_elevations([]), [])
        request.assert_not_called()

    def test_elevation_response_must_match_batch_length(self):
        for payload in ({}, {"results": None}, {"results": []}, {"results": [1, 2]}):
            with self.subTest(payload=payload):
                with patch("locations.osm_import._get_json", return_value=payload):
                    with self.assertRaisesRegex(ValueError, "results for 1 points"):
                        fetch_elevations([(42.0, -73.0)])

    def test_elevation_response_rejects_missing_or_nonfinite_values(self):
        for value in (None, True, "10", math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                with patch(
                    "locations.osm_import._get_json",
                    return_value={"results": [{"elevation": value}]},
                ):
                    with self.assertRaisesRegex(ValueError, "Invalid elevation.*index 0"):
                        fetch_elevations([(42.0, -73.0)])

    def test_elevation_response_rejects_non_object_entries(self):
        with patch("locations.osm_import._get_json", return_value={"results": [None]}):
            with self.assertRaisesRegex(ValueError, "Invalid elevation"):
                fetch_elevations([(42.0, -73.0)])

    def test_new_entries_require_one_elevation_per_network_node(self):
        nodes = [(1, (42.0, -73.0)), (2, (42.0, -73.001))]
        with self.assertRaisesRegex(ValueError, "Expected 2 elevations, received 1"):
            new_entries({}, {}, nodes, [], [10.0])

    def test_new_entries_reject_edge_with_missing_network_endpoint(self):
        nodes = [(1, (42.0, -73.0))]
        edges = [{"from": 1, "to": 2, "distance": 10.0, "features": edge_features({})}]
        with self.assertRaisesRegex(ValueError, "unnumbered OSM node: 2"):
            new_entries({}, {}, nodes, edges, [10.0])

    def test_cli_keeps_both_data_files_when_elevation_fetch_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            locations_path = root / "locations.json"
            paths_path = root / "paths.json"
            osm_path = root / "osm.json"
            kml_path = root / "map.kml"
            original_locations = '{"N001": {"id": "N001"}}\n'
            original_paths = "{}\n"
            locations_path.write_text(original_locations, encoding="utf-8")
            paths_path.write_text(original_paths, encoding="utf-8")
            osm_path.write_text("{}", encoding="utf-8")
            kml_path.write_text("<kml/>", encoding="utf-8")
            with (
                patch("locations.osm_import.read_areas", return_value={"Campus": SQUARE}),
                patch(
                    "locations.osm_import.build_network",
                    return_value=([(1, (42.0, -73.0))], []),
                ),
                patch("locations.osm_import.fetch_elevations", side_effect=ValueError("missing")),
            ):
                self.assertEqual(
                    main(
                        [
                            "osm_import",
                            str(kml_path),
                            str(locations_path),
                            str(paths_path),
                            "--osm-file",
                            str(osm_path),
                        ]
                    ),
                    1,
                )
            self.assertEqual(locations_path.read_text(encoding="utf-8"), original_locations)
            self.assertEqual(paths_path.read_text(encoding="utf-8"), original_paths)

    def test_new_ids_follow_existing_ones_and_append_keeps_old_text(self):
        locations = {"N007?": {"id": "N007?", "coordinates": [0.0, 0.0], "elevation": 0.0}}
        paths = {"E0002": {}}
        new_points, new_paths = new_entries(
            locations,
            paths,
            [(1, (0.0, 0.0)), (2, (0.0, 0.001))],
            [{"from": 1, "to": 2, "distance": 81.5, "features": edge_features({})}],
            [10.0, 11.0],
        )
        self.assertEqual(list(new_points), ["N008", "N009"])
        self.assertEqual(new_paths["E0003"]["from"], "N008")
        self.assertGreater(new_paths["E0003"]["features"]["gradient"], 0)

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "locations.json"
            original = '{\n    "N007?": {"id": "N007?", "coordinates": [0, 0], "elevation": 0}\n}\n'
            path.write_text(original, encoding="utf-8")
            append_entries(path, [_format_point(point) for point in new_points.values()])
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith(original[:-3]))
            self.assertIn('"coordinates": [0.0000000, 0.0010000]', text)
            self.assertEqual(set(json.loads(text)), {"N007?", "N008", "N009"})

            edges_path = Path(folder) / "paths.json"
            edges_path.write_text("{}\n", encoding="utf-8")
            append_entries(edges_path, [_format_edge(k, v) for k, v in new_paths.items()])
            self.assertEqual(json.loads(edges_path.read_text(encoding="utf-8")), new_paths)
