"""Find map points near a coordinate without measuring the distance to every point.

The campus graph has well over a thousand points, and questions such as "which
path point is closest to this GPS reading?" come up on every location-based
request. SpatialIndex sorts points into a grid of square cells (about 50 m on a
side) so a lookup only measures points in the cells around the coordinate.
"""

import math
from collections import defaultdict

from .geo import haversine_meters

METERS_PER_DEGREE_LAT = 111_320.0


class SpatialIndex:
    def __init__(self, points, cell_m=50.0):
        """`points` is an iterable of (id, lat, lng)."""
        self.points = {point_id: (lat, lng) for point_id, lat, lng in points}
        self.cell_m = cell_m
        mean_lat = (
            sum(lat for lat, _ in self.points.values()) / len(self.points) if self.points else 0.0
        )
        # Degrees of latitude and longitude that span one cell near this map.
        self.cell_lat = cell_m / METERS_PER_DEGREE_LAT
        self.cell_lng = cell_m / (
            METERS_PER_DEGREE_LAT * max(math.cos(math.radians(mean_lat)), 0.01)
        )
        self.cells = defaultdict(list)
        for point_id, (lat, lng) in self.points.items():
            self.cells[self._cell(lat, lng)].append(point_id)
        rows = [row for row, _ in self.cells] or [0]
        cols = [col for _, col in self.cells] or [0]
        self.bounds = (min(rows), max(rows), min(cols), max(cols))

    def __len__(self):
        return len(self.points)

    def _cell(self, lat, lng):
        return math.floor(lat / self.cell_lat), math.floor(lng / self.cell_lng)

    def _ring(self, center, radius):
        """Cells exactly `radius` steps from the center cell (a square outline)."""
        row, col = center
        if radius == 0:
            yield center
            return
        for offset in range(-radius, radius + 1):
            yield row - radius, col + offset
            yield row + radius, col + offset
        for offset in range(-radius + 1, radius):
            yield row + offset, col - radius
            yield row + offset, col + radius

    def _rings_to_cover_all(self, center):
        """Ring radius at which every occupied cell has been visited."""
        min_row, max_row, min_col, max_col = self.bounds
        return max(
            abs(center[0] - min_row),
            abs(center[0] - max_row),
            abs(center[1] - min_col),
            abs(center[1] - max_col),
        )

    def nearest(self, lat, lng, max_m=None, accept=None):
        """Return (id, meters) of the closest accepted point, or (None, None).

        `accept` optionally filters candidates by id; `max_m` limits the search.
        """
        if not self.points:
            return None, None
        center = self._cell(lat, lng)
        last_ring = self._rings_to_cover_all(center)
        best_id, best_m = None, math.inf
        radius = 0
        while True:
            for cell in self._ring(center, radius):
                for point_id in self.cells.get(cell, ()):
                    if accept is not None and not accept(point_id):
                        continue
                    point_lat, point_lng = self.points[point_id]
                    meters = haversine_meters(lat, lng, point_lat, point_lng)
                    if meters < best_m:
                        best_id, best_m = point_id, meters
            # Any point in a cell outside this ring is at least `radius` cells away.
            reached = radius * self.cell_m
            if best_m <= reached or (max_m is not None and reached > max_m):
                break
            if radius >= last_ring:
                break  # Every occupied cell has been searched.
            radius += 1
        if best_id is None or (max_m is not None and best_m > max_m):
            return None, None
        return best_id, best_m

    def within(self, lat, lng, radius_m):
        """All (id, meters) within `radius_m` of the coordinate, closest first."""
        center = self._cell(lat, lng)
        steps = math.ceil(radius_m / self.cell_m) + 1
        found = []
        for radius in range(steps + 1):
            for cell in self._ring(center, radius):
                for point_id in self.cells.get(cell, ()):
                    meters = haversine_meters(lat, lng, *self.points[point_id])
                    if meters <= radius_m:
                        found.append((point_id, meters))
        return sorted(found, key=lambda item: item[1])
