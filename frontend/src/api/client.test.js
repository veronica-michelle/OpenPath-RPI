import { afterEach, describe, expect, it, vi } from 'vitest';
import { fetchMap, fetchRoute } from './client.js';

afterEach(() => vi.unstubAllGlobals());

function response(status, payload, jsonError = null) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: jsonError ? vi.fn().mockRejectedValue(jsonError) : vi.fn().mockResolvedValue(payload),
  };
}

function mockFetch(value) {
  const fetch = vi.fn().mockResolvedValue(value);
  vi.stubGlobal('fetch', fetch);
  return fetch;
}

const validRoute = {
  nodeIds: ['L01A', 'N001', 'L02B'],
  points: [
    { lat: 42.0, lng: -73.0 },
    { lat: 42.0001, lng: -73.0 },
    { lat: 42.0002, lng: -73.0 },
  ],
  segmentDistancesFt: [36.5, 36.5],
  distanceFt: 73,
  minutes: 1,
  maneuvers: [{ type: 'arrive', atDistance: 73 }],
};

describe('campus API client', () => {
  it('loads the map with a caller-provided abort signal', async () => {
    const map = { nodes: [{ id: 'N001', type: 'path', lat: 42, lng: -73 }], edges: [] };
    const fetch = mockFetch(response(200, map));
    const signal = new AbortController().signal;
    await expect(fetchMap(signal)).resolves.toEqual(map);
    expect(fetch).toHaveBeenCalledWith('/api/map/', {
      signal,
      headers: { Accept: 'application/json' },
    });
  });

  it('sends selected entrances and stair preference to the route endpoint', async () => {
    const route = validRoute;
    const fetch = mockFetch(response(200, route));
    const signal = new AbortController().signal;
    await expect(fetchRoute({
      startId: 'L01', destinationId: 'L02', startEntranceId: 'L01A',
      destinationEntranceId: 'L02B', avoidStairs: true,
    }, signal)).resolves.toEqual(route);
    const [path, options] = fetch.mock.calls[0];
    expect(path).toBe('/api/route/');
    expect(options.method).toBe('POST');
    expect(options.signal).toBe(signal);
    expect(options.headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(options.body)).toEqual({
      start_id: 'L01', destination_id: 'L02', start_entrance_id: 'L01A',
      destination_entrance_id: 'L02B', avoid_stairs: true,
    });
  });

  it('defaults omitted entrance IDs to empty strings', async () => {
    const fetch = mockFetch(response(200, validRoute));
    await fetchRoute({ startId: 'L01', destinationId: 'L02', avoidStairs: false });
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toMatchObject({
      start_entrance_id: '', destination_entrance_id: '',
    });
  });

  it('uses a route error detail and preserves the HTTP status', async () => {
    mockFetch(response(404, { detail: 'No available route connects these locations.' }));
    await expect(fetchRoute({ startId: 'L01', destinationId: 'L02' }))
      .rejects.toMatchObject({ message: 'No available route connects these locations.', status: 404 });
  });

  it('formats backend field validation errors for the user', async () => {
    mockFetch(response(400, { start_id: ['This field is required.'],
      avoid_stairs: ['Must be a valid boolean.'] }));
    await expect(fetchMap()).rejects.toMatchObject({
      message: 'start_id: This field is required. avoid_stairs: Must be a valid boolean.',
      status: 400,
    });
  });

  it('falls back to an HTTP status for non-JSON errors', async () => {
    mockFetch(response(500, null, new SyntaxError('Unexpected token')));
    await expect(fetchMap()).rejects.toMatchObject({ message: 'The server returned 500.', status: 500 });
  });

  it('reports a successful response that is not JSON as malformed', async () => {
    mockFetch(response(200, null, new SyntaxError('Unexpected token')));
    await expect(fetchMap()).rejects.toThrow('The campus API returned an invalid JSON response.');
  });

  it('does not mistake a null error payload for an object with detail', async () => {
    mockFetch(response(404, null));
    await expect(fetchMap()).rejects.toMatchObject({ message: 'The server returned 404.', status: 404 });
  });

  it('uses the startup hint for a gateway error', async () => {
    mockFetch(response(502, { detail: 'bad gateway' }));
    await expect(fetchMap()).rejects.toMatchObject({
      message: expect.stringContaining('Start Django on port 8000'), status: 502,
    });
  });

  it('explains a network failure without exposing a browser exception', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')));
    await expect(fetchMap()).rejects.toThrow('Could not reach the campus API.');
  });

  it('preserves abort errors so stale route requests can be ignored', async () => {
    const aborted = new Error('aborted');
    aborted.name = 'AbortError';
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(aborted));
    await expect(fetchMap()).rejects.toBe(aborted);
  });
});

describe('route data validation', () => {
  async function expectMalformed(route) {
    mockFetch(response(200, route));
    await expect(fetchRoute({ startId: 'L01', destinationId: 'L02' }))
      .rejects.toThrow('The campus API returned incomplete route data.');
  }

  it('rejects missing and empty route payloads', async () => {
    await expectMalformed(null);
    await expectMalformed({});
    await expectMalformed([]);
  });

  it('rejects route point and node ID length mismatches', async () => {
    await expectMalformed({ ...validRoute, nodeIds: ['L01A'] });
    await expectMalformed({ ...validRoute, points: validRoute.points.slice(0, 2) });
    await expectMalformed({ ...validRoute, nodeIds: ['L01A', '', 'L02B'] });
  });

  it('rejects missing or invalid coordinates before the map uses them', async () => {
    await expectMalformed({ ...validRoute, points: [validRoute.points[0], null, validRoute.points[2]] });
    await expectMalformed({ ...validRoute, points: [
      validRoute.points[0], { lat: 91, lng: -73 }, validRoute.points[2],
    ] });
    await expectMalformed({ ...validRoute, points: [
      validRoute.points[0], { lat: 42, lng: Number.NaN }, validRoute.points[2],
    ] });
  });

  it('rejects invalid segment distances before navigation projects onto them', async () => {
    await expectMalformed({ ...validRoute, segmentDistancesFt: [36.5] });
    await expectMalformed({ ...validRoute, segmentDistancesFt: [36.5, -1] });
    await expectMalformed({ ...validRoute, segmentDistancesFt: [36.5, Infinity] });
  });

  it('rejects invalid summary fields before rendering a route', async () => {
    await expectMalformed({ ...validRoute, distanceFt: null });
    await expectMalformed({ ...validRoute, distanceFt: -1 });
    await expectMalformed({ ...validRoute, minutes: undefined });
    await expectMalformed({ ...validRoute, minutes: 1.5 });
  });

  it('rejects maneuver and direction values that would break the route UI', async () => {
    await expectMalformed({ ...validRoute, maneuvers: {} });
    await expectMalformed({ ...validRoute, directions: 'turn right' });
  });

  it('accepts a complete route and returns the original response object', async () => {
    mockFetch(response(200, validRoute));
    const route = await fetchRoute({ startId: 'L01', destinationId: 'L02' });
    expect(route).toBe(validRoute);
  });

  it('accepts optional text directions when supplied by Django', async () => {
    const route = { ...validRoute, directions: ['Head toward the library.'] };
    mockFetch(response(200, route));
    await expect(fetchRoute({ startId: 'L01', destinationId: 'L02' })).resolves.toBe(route);
  });
});
