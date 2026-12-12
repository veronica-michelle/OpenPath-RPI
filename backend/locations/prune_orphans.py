"""Remove path points that no edge uses from locations.json.

Run from backend/:  python -m locations.prune_orphans [--dry-run | --check] [files]

A path point (an N### id) only matters for routing when a path in paths.json
starts or ends at it. Points left behind by older hand-drawn data, or by an
import that later changed, show up as "unreachable" errors in validate_graph.
Buildings and entrances are never removed, even without edges, because the
location picker still lists them. The file is edited in place line by line so
the rest of locations.json keeps its formatting and the diff stays readable.
"""

import argparse
import json
import sys
from pathlib import Path

from .graph import LOCATIONS_PATH, PATHS_PATH


def orphan_ids(locations, paths):
    """Path point ids (entries without entrances) that no edge references."""
    used = set()
    for edge in paths.values():
        used.update((edge.get("from"), edge.get("to")))
    return sorted(
        node_id
        for node_id, node in locations.items()
        if "entrances" not in node and node_id not in used
    )


def remove_entries(text, keys):
    """Delete top-level `"key": {...}` blocks (indented 4 spaces) from a JSON object."""
    keys = set(keys)
    lines = text.split("\n")
    kept, skipping = [], False
    for line in lines:
        if not skipping and line.startswith('    "') and line.rstrip().endswith("{"):
            key = line.strip()[1:].split('": {')[0]
            if key in keys:
                skipping = True
                continue
        if skipping:
            if line.startswith("    }"):
                skipping = False
            continue
        kept.append(line)
    # A removed final entry leaves a trailing comma before the closing brace.
    for index in range(len(kept) - 1, 0, -1):
        if kept[index].strip() == "}":
            previous = kept[index - 1]
            if previous.rstrip().endswith(","):
                kept[index - 1] = previous.rstrip()[:-1]
            break
    return "\n".join(kept)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="*", type=Path, help="locations.json paths.json")
    parser.add_argument("--dry-run", action="store_true", help="list orphans without editing")
    parser.add_argument(
        "--check", action="store_true", help="like --dry-run, but exit 1 if any are found (CI)"
    )
    args = parser.parse_args(argv[1:])
    if len(args.files) not in (0, 2):
        parser.error("give both locations.json and paths.json, or neither")
    locations_path, paths_path = args.files or (LOCATIONS_PATH, PATHS_PATH)

    text = locations_path.read_text(encoding="utf-8")
    locations = json.loads(text)
    paths = json.loads(paths_path.read_text(encoding="utf-8"))
    orphans = orphan_ids(locations, paths)
    if not orphans:
        print("No orphaned path points.")
        return 0
    print(f"{len(orphans)} path point(s) with no edges: {', '.join(orphans)}")
    if args.check:
        return 1
    if args.dry_run:
        return 0
    
    updated = remove_entries(text, orphans)
    remaining = json.loads(updated)  # Refuse to write anything that is not valid JSON.
    if set(locations) - set(remaining) != set(orphans):
        print("Could not remove the entries cleanly; locations.json was not changed.")
        return 1
    locations_path.write_text(updated, encoding="utf-8", newline="")
    print(f"Removed them from {locations_path.name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
