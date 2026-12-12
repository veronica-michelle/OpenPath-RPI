"""Fill in each edge's distance and gradient from its endpoints in locations.json.

Run from backend/:  python -m locations.edge_calculator path/to/locations.json path/to/paths.json
Rewrites paths.json in place and prints each edge it measured.

Distance is the straight-line distance in meters and is only filled in when
it is missing, so a hand-measured distance for a curved path is kept.
Gradient is always recalculated: degrees of slope going from `from` to `to`
(positive is uphill). Endpoints must name an exact entrance or path point.
Building IDs are invalid because they do not specify a physical connection.
Everything else (paved, stairs, ramp, closed) is left for a person to set.
"""

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

from .geo import haversine_meters


def _endpoint(locations, node_id):
    """Resolve an exact door or path point without guessing a building's door."""
    if node_id in locations:
        node = locations[node_id]
        if "entrances" in node:
            raise KeyError(f"building id {node_id!r} is not a path endpoint; use an entrance id")
        return node
    for location in locations.values():
        for entrance in location.get("entrances", []):
            if entrance["id"] == node_id:
                return entrance
    raise KeyError(f"unknown node id {node_id!r}")


def measure_edge(locations, from_id, to_id):
    """Return (distance in meters, gradient in degrees) between two node ids."""
    start, end = _endpoint(locations, from_id), _endpoint(locations, to_id)
    distance = haversine_meters(*start["coordinates"], *end["coordinates"])
    rise = end["elevation"] - start["elevation"]
    gradient = math.degrees(math.atan2(rise, distance)) if distance else 0.0
    return distance, gradient


def fill_paths(locations, paths):
    """Fill in distance and gradient on every edge. Returns {edge_id: problem}."""
    problems = {}
    for edge_id, edge in paths.items():
        try:
            distance, gradient = measure_edge(locations, edge["from"], edge["to"])
        except (KeyError, TypeError, ValueError) as error:
            problems[edge_id] = error.args[0] if error.args else str(error)
            continue
        saved_distance = edge.get("distance")
        if saved_distance is not None and (
            isinstance(saved_distance, bool)
            or not isinstance(saved_distance, (int, float))
            or not math.isfinite(saved_distance)
            or saved_distance < 0
        ):
            problems[edge_id] = "distance must be a finite nonnegative number or null"
            continue
        if saved_distance is None:
            edge["distance"] = round(distance, 2)
        edge.setdefault("features", {})["gradient"] = round(gradient, 2)
    return problems


def _replace_json(path, data):
    """Write a complete JSON replacement next to its target before swapping it in."""
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    staged = Path(name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
            json.dump(data, output, indent=4, ensure_ascii=False, allow_nan=False)
            output.write("\n")
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("locations", type=Path)
    parser.add_argument("paths", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="measure without editing paths.json")
    args = parser.parse_args(argv[1:])
    locations_path, paths_path = args.locations, args.paths
    with locations_path.open(encoding="utf-8") as locations_file:
        locations = json.load(locations_file)
    with paths_path.open(encoding="utf-8") as paths_file:
        paths = json.load(paths_file)

    problems = fill_paths(locations, paths)

    for edge_id, edge in paths.items():
        if edge_id not in problems:
            print(
                f"  {edge_id}: {edge['from']} -> {edge['to']}  "
                f"{edge['distance']} m, {edge['features']['gradient']} deg"
            )
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for edge_id, problem in problems.items():
            print(f"  x {edge_id}: {problem}")
        return 1
    if not args.dry_run:
        _replace_json(paths_path, paths)
    verb = "Would measure" if args.dry_run else "Measured"
    print(f"\n{verb} {len(paths)} edge(s) in {paths_path.name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
