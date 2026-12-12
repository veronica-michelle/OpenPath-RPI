import { afterEach, describe, expect, it, vi } from 'vitest';
import { fetchMap } from './client.js';

const campusMap = {
  nodes: [
    { id: 'L01', name: 'Hall', type: 'location', lat: 42, lng: -73,
      entrances: [{ id: 'L01A', lat: 42, lng: -73 }] },
    { id: 'L02', name: 'Lab', type: 'location', lat: 42.001, lng: -73,
      entrances: [{ id: 'L02A', lat: 42.001, lng: -73 }] },
    { id: 'N001', type: 'path', lat: 42.0005, lng: -73 },
  ],
  edges: [
    { id: 'E0001', a: 'L01A', b: 'N001', type: 'path' },
    { id: 'E0002', a: 'N001', b: 'L02A', type: 'stairs' },
  ],
};

afterEach(() => vi.unstubAllGlobals());

function serverMap(value) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
    ok: true, status: 200, json: vi.fn().mockResolvedValue(value),
  }));
}

async function rejectsMap(value) {
  serverMap(value);
  await expect(fetchMap()).rejects.toThrow('The campus API returned incomplete map data.');
}

describe('campus map response validation', () => {
  it('accepts a connected graph with nested building entrances', async () => {
    serverMap(campusMap);
    await expect(fetchMap()).resolves.toBe(campusMap);
  });

  it('accepts a known construction edge type for closed-path display', async () => {
    const map = { ...campusMap, edges: [
      ...campusMap.edges, { id: 'E0003', a: 'L01A', b: 'L02A', type: 'construction' },
    ] };
    serverMap(map);
    await expect(fetchMap()).resolves.toBe(map);
  });

  it('rejects absent, empty, and malformed graph collections', async () => {
    await rejectsMap(null);
    await rejectsMap({});
    await rejectsMap({ nodes: [], edges: [] });
    await rejectsMap({ nodes: campusMap.nodes, edges: null });
  });

  it('rejects paths whose endpoint is missing from the returned graph', async () => {
    await rejectsMap({ ...campusMap, edges: [
      { id: 'E0001', a: 'L01A', b: 'N999', type: 'path' },
    ] });
  });

  it('rejects a path that uses a building ID instead of an entrance ID', async () => {
    // The backend treats buildings as labels, not walkable graph vertices.
    const map = { ...campusMap, edges: [
      { id: 'E0001', a: 'L01', b: 'N001', type: 'path' },
    ] };
    await rejectsMap(map);
  });

  it('rejects invalid coordinates before Leaflet tries to draw them', async () => {
    const badNode = { ...campusMap.nodes[2], lat: Number.NaN };
    await rejectsMap({ ...campusMap, nodes: [...campusMap.nodes.slice(0, 2), badNode] });
    const badDoor = { ...campusMap.nodes[0], entrances: [
      { id: 'L01A', lat: 42, lng: -181 },
    ] };
    await rejectsMap({ ...campusMap, nodes: [badDoor, ...campusMap.nodes.slice(1)] });
  });

  it('rejects buildings without selectable entrances', async () => {
    const building = { ...campusMap.nodes[0], entrances: [] };
    await rejectsMap({ ...campusMap, nodes: [building, ...campusMap.nodes.slice(1)] });
  });

  it('rejects duplicate physical IDs that could hide a map point', async () => {
    const duplicate = { ...campusMap.nodes[2], id: 'L01A' };
    await rejectsMap({ ...campusMap, nodes: [...campusMap.nodes.slice(0, 2), duplicate] });
  });

  it('rejects an unknown edge type that would be drawn as an open path', async () => {
    await rejectsMap({ ...campusMap, edges: [
      { id: 'E0001', a: 'L01A', b: 'N001', type: 'unknown' },
    ] });
  });

  it('rejects an unknown node type that the picker could silently ignore', async () => {
    const unknown = { ...campusMap.nodes[2], type: 'unknown' };
    await rejectsMap({ ...campusMap, nodes: [...campusMap.nodes.slice(0, 2), unknown] });
  });
});
