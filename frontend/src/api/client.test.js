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

describe('campus API client', () => {
  it('loads the map with a caller-provided abort signal', async () => {
    const map = { nodes: [{ id: 'L01' }], edges: [] };
    const fetch = mockFetch(response(200, map));
    const signal = new AbortController().signal;
    await expect(fetchMap(signal)).resolves.toEqual(map);
    expect(fetch).toHaveBeenCalledWith('/api/map/', {
      signal,
      headers: { Accept: 'application/json' },
    });
  });

  it('sends selected entrances and stair preference to the route endpoint', async () => {
    const route = { nodeIds: ['L01A', 'N001', 'L02B'] };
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
    const fetch = mockFetch(response(200, {}));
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
