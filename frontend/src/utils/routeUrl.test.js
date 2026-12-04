import { describe, expect, it } from 'vitest';
import { buildRouteSearch, parseRouteParams } from './routeUrl.js';

const buildings = [
  { id: 'lally', entrances: [{ id: 'lally-a' }, { id: 'lally-b' }] },
  { id: 'walker', entrances: [{ id: 'walker-a' }], nearestEntranceId: 'walker-a' },
];

describe('parseRouteParams', () => {
  it('reads buildings, doors and the stairs setting', () => {
    const parsed = parseRouteParams('?from=lally&fromDoor=lally-b&to=walker&avoidStairs=1', buildings);
    expect(parsed.start).toEqual({ id: 'lally', entranceId: 'lally-b' });
    expect(parsed.end).toEqual({ id: 'walker', entranceId: 'walker-a' });
    expect(parsed.avoidStairs).toBe(true);
  });

  it('ignores unknown buildings', () => {
    const parsed = parseRouteParams('?from=nowhere', buildings);
    expect(parsed.start).toEqual({ id: null, entranceId: null });
  });

  it('falls back to the first door when the linked door is not that building\'s', () => {
    const parsed = parseRouteParams('?from=lally&fromDoor=walker-a', buildings);
    expect(parsed.start.entranceId).toBe('lally-a');
  });

  it('never turns step-free routing off', () => {
    expect(parseRouteParams('?avoidStairs=0', buildings).avoidStairs).toBe(false);
  });
});

describe('buildRouteSearch', () => {
  it('writes only what is set', () => {
    expect(buildRouteSearch({ startId: 'lally', startEntranceId: 'lally-a' })).toBe('?from=lally&fromDoor=lally-a');
  });

  it('returns an empty string for an empty route', () => {
    expect(buildRouteSearch({})).toBe('');
  });

  it('keeps unrelated query params', () => {
    expect(buildRouteSearch({ endId: 'walker', avoidStairs: true }, '?debug=1&from=old'))
      .toBe('?debug=1&to=walker&avoidStairs=1');
  });

  it('round-trips through parseRouteParams', () => {
    const state = { startId: 'lally', startEntranceId: 'lally-b', endId: 'walker', endEntranceId: 'walker-a', avoidStairs: true };
    const parsed = parseRouteParams(buildRouteSearch(state), buildings);
    expect(parsed.start).toEqual({ id: 'lally', entranceId: 'lally-b' });
    expect(parsed.end).toEqual({ id: 'walker', entranceId: 'walker-a' });
    expect(parsed.avoidStairs).toBe(true);
  });
});
