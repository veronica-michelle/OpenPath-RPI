"""Time route searches on the real campus graph.

Run from backend/:  python -m locations.benchmark_routing [pairs] [seed]

Picks random pairs of connected path points and reports how long find_route
takes for each profile, so changes to the search can be compared before merging.
"""

import random
import statistics
import sys
import time
from unittest.mock import patch

from . import graph
from .validate_graph import components


def sample_pairs(campus_graph, count, seed):
    """Return `count` (start, destination) pairs drawn from the largest connected area."""
    points = graph.routing_nodes(campus_graph)
    campus = sorted(
        node_id for node_id in components(campus_graph)[0] if points[node_id]["type"] == "path"
    )
    rng = random.Random(seed)
    return [tuple(rng.sample(campus, 2)) for _ in range(count)]


def time_routes(campus_graph, pairs, profile):
    """Return per-route timings in milliseconds; patching skips the file-date check."""
    timings = []
    with patch("locations.graph.get_graph", return_value=campus_graph):
        for start_id, destination_id in pairs:
            began = time.perf_counter()
            graph.find_route(start_id, destination_id, profile=profile)
            timings.append((time.perf_counter() - began) * 1000)
    return timings


def main(argv):
    count = int(argv[1]) if len(argv) > 1 else 50
    seed = int(argv[2]) if len(argv) > 2 else 2026
    campus_graph = graph.get_graph()
    pairs = sample_pairs(campus_graph, count, seed)
    print(
        f"{len(campus_graph['nodes'])} nodes, {len(campus_graph['edges'])} edges, "
        f"{len(pairs)} random routes (seed {seed})"
    )
    for profile in graph.ROUTE_PROFILES:
        timings = time_routes(campus_graph, pairs, profile)
        print(
            f"  {profile:<9} median {statistics.median(timings):7.2f} ms   "
            f"max {max(timings):7.2f} ms"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
