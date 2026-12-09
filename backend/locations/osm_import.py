import argparse
import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .geo import haversine_meters

OSM_MAP_URL = "https://api.openstreetmap.org/api/0.6/map.json?bbox={}"
USER_AGENT = "OpenPath-RPI campus graph importer"
KML_NS = {"kml": "http://www.opengis.net/kml/2.2"}

WALKWAYS = {"footway", "path", "pedestrian", "steps", "track", "living_street"}
FOOT_ALLOWED = {"yes", "designated", "permissive"}
PAVED = {
    "asphalt",
    "concrete",
    "concrete:plates",
    "concrete:lanes",
    "paved",
    "paving_stones",
    "sett",
    "bricks",
    "brick",
    "metal",
    "wood",
    "rubber",
    "tartan",
}


def read_areas(kml_path):
    """Return {area name: [(lat, lng), ...]} for every polygon in the KML."""
    root = ET.parse(kml_path).getroot()
    areas = {}
    for placemark in root.iterfind(".//kml:Placemark", KML_NS):
        ring = placemark.find(".//kml:Polygon//kml:coordinates", KML_NS)
        if ring is None:
            continue
        name = " ".join(placemark.findtext("kml:name", "", KML_NS).split())
        points = []
        for triple in ring.text.split():
            lng, lat = (float(value) for value in triple.split(",")[:2])
            points.append((lat, lng))
        areas[name] = points
    return areas


def inside(point, polygon):
    """Ray-casting point-in-polygon test on (lat, lng) pairs."""
    lat, lng = point
    result = False
    for (lat1, lng1), (lat2, lng2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (lat1 > lat) != (lat2 > lat):
            crossing = lng1 + (lat - lat1) * (lng2 - lng1) / (lat2 - lat1)
            if lng < crossing:
                result = not result
    return result


def bounding_box(areas, padding=0.0005):
    lats = [lat for polygon in areas.values() for lat, _ in polygon]
    lngs = [lng for polygon in areas.values() for _, lng in polygon]
    return min(lngs) - padding, min(lats) - padding, max(lngs) + padding, max(lats) + padding


def _get_json(url, attempts=4):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response)
        except OSError:
            if attempt == attempts - 1:
                raise
            time.sleep(2**attempt)


def fetch_osm(areas):
    bbox = ",".join(f"{value:.7f}" for value in bounding_box(areas))
    return _get_json(OSM_MAP_URL.format(bbox))


def is_walkway(tags):
    """True for ways a pedestrian may use, excluding indoor corridors."""
    if tags.get("indoor") == "yes" or tags.get("highway") == "corridor":
        return False
    if tags.get("foot") == "no":
        return False
    if tags.get("access") in {"no", "private"} and tags.get("foot") not in FOOT_ALLOWED:
        return False
    if tags.get("highway") == "construction":
        return tags.get("construction") in WALKWAYS
    return tags.get("highway") in WALKWAYS or (
        "highway" in tags and tags.get("foot") == "designated"
    )


def edge_features(tags):
    return {
        "paved": tags.get("surface") in PAVED,
        "stairs": tags.get("highway") == "steps",
        "ramp": tags.get("ramp") == "yes" or tags.get("ramp:wheelchair") == "yes",
        "closed": tags.get("highway") == "construction",
        "gradient": 0.0,
    }


def build_network(osm, areas):
    """Keep individual walkway segments with an endpoint inside an area."""
    coords = {
        element["id"]: (element["lat"], element["lon"])
        for element in osm["elements"]
        if element["type"] == "node"
    }
    polygons = list(areas.values())
    in_area = {
        node_id: any(inside(point, polygon) for polygon in polygons)
        for node_id, point in coords.items()
    }
    edges, seen = [], set()
    for way in osm["elements"]:
        if way["type"] != "way" or not is_walkway(way.get("tags", {})):
            continue
        nodes = way["nodes"]
        for a, b in zip(nodes, nodes[1:]):
            if a not in coords or b not in coords:
                continue
            if not (in_area[a] or in_area[b]):
                continue
            key = frozenset((a, b))
            if a == b or key in seen:
                continue
            seen.add(key)
            edges.append({
                "from": a, "to": b,
                "distance": haversine_meters(*coords[a], *coords[b]),
                "features": edge_features(way["tags"]),
            })
    used = []
    for edge in edges:
        for end in (edge["from"], edge["to"]):
            if end not in used:
                used.append(end)
    return [(node_id, coords[node_id]) for node_id in used], edges


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("kml", type=Path)
    parser.add_argument("--osm-file", type=Path, help="saved OpenStreetMap map.json download")
    args = parser.parse_args(argv[1:])

    areas = read_areas(args.kml)
    if not areas:
        print(f"No polygons found in {args.kml}")
        return 1
    if args.osm_file:
        osm = json.loads(args.osm_file.read_text(encoding="utf-8"))
    else:
        osm = fetch_osm(areas)
    network_nodes, network_edges = build_network(osm, areas)
    print(f"Areas: {', '.join(areas)}")
    print(f"Found {len(network_nodes)} path points and {len(network_edges)} edges.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
