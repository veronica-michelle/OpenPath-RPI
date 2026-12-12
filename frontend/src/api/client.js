function errorDetail(payload) {
  if (!payload || typeof payload !== 'object') return null;
  if (typeof payload.detail === 'string' && payload.detail.trim()) return payload.detail;
  const fields = Object.entries(payload)
    .filter(([name]) => name !== 'detail')
    .map(([name, messages]) => {
      const values = Array.isArray(messages) ? messages : [messages];
      const text = values.filter((value) => typeof value === 'string' && value.trim()).join(' ');
      return text ? `${name}: ${text}` : null;
    })
    .filter(Boolean);
  return fields.length ? fields.join(' ') : null;
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(path, {
      headers: { Accept: 'application/json', ...(options?.body ? { 'Content-Type': 'application/json' } : {}) },
      ...options,
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Could not reach the campus API. Start Django on port 8000 or run Docker Compose from the repository root.');
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    if (response.ok) throw new Error('The campus API returned an invalid JSON response.');
    payload = null;
  }
  if (!response.ok) {
    const message = response.status === 502 || response.status === 503
      ? 'The campus API is not running. Start Django on port 8000 or run Docker Compose from the repository root.'
      : errorDetail(payload) ?? `The server returned ${response.status}.`;
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return payload;
}

export function fetchMap(signal) {
  return request('/api/map/', { signal });
}

function validPoint(point) {
  return point && typeof point === 'object'
    && Number.isFinite(point.lat) && Math.abs(point.lat) <= 90
    && Number.isFinite(point.lng) && Math.abs(point.lng) <= 180;
}

function validRoute(route) {
  return route && typeof route === 'object'
    && Array.isArray(route.nodeIds) && route.nodeIds.length >= 2
    && route.nodeIds.every((id) => typeof id === 'string' && id)
    && Array.isArray(route.points) && route.points.length === route.nodeIds.length
    && route.points.every(validPoint)
    && Array.isArray(route.segmentDistancesFt)
    && route.segmentDistancesFt.length === route.points.length - 1
    && route.segmentDistancesFt.every((distance) => Number.isFinite(distance) && distance >= 0)
    && Number.isFinite(route.distanceFt) && route.distanceFt >= 0
    && Number.isInteger(route.minutes) && route.minutes >= 0
    && (route.maneuvers == null || Array.isArray(route.maneuvers))
    && (route.directions == null || Array.isArray(route.directions));
}

export async function fetchRoute({ startId, destinationId, startEntranceId, destinationEntranceId, avoidStairs }, signal) {
  const route = await request('/api/route/', {
    method: 'POST',
    signal,
    body: JSON.stringify({
      start_id: startId,
      destination_id: destinationId,
      start_entrance_id: startEntranceId ?? '',
      destination_entrance_id: destinationEntranceId ?? '',
      avoid_stairs: avoidStairs,
    }),
  });
  if (!validRoute(route)) throw new Error('The campus API returned incomplete route data.');
  return route;
}
