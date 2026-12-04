// A route lives in the page URL (?from=…&to=…), so it can be bookmarked or
// sent to someone. Entrance picks ride along because the door matters as
// much as the building for someone who cannot use stairs.

export function parseRouteParams(search, buildings) {
  const params = new URLSearchParams(search);
  const byId = new Map(buildings.map((building) => [building.id, building]));
  const pick = (idKey, doorKey) => {
    const building = byId.get(params.get(idKey));
    if (!building) return { id: null, entranceId: null };
    const door = params.get(doorKey);
    const entrances = building.entrances ?? [];
    const entranceId = entrances.some((entrance) => entrance.id === door)
      ? door
      : building.nearestEntranceId ?? entrances[0]?.id ?? null;
    return { id: building.id, entranceId };
  };
  return {
    start: pick('from', 'fromDoor'),
    end: pick('to', 'toDoor'),
    // A shared link can turn step-free routing on, never off: a sender's
    // settings must not quietly override a recipient who needs no stairs.
    avoidStairs: params.get('avoidStairs') === '1',
  };
}

export function buildRouteSearch({ startId, startEntranceId, endId, endEntranceId, avoidStairs }, currentSearch = '') {
  const params = new URLSearchParams(currentSearch);
  for (const key of ['from', 'fromDoor', 'to', 'toDoor', 'avoidStairs']) params.delete(key);
  if (startId) params.set('from', startId);
  if (startId && startEntranceId) params.set('fromDoor', startEntranceId);
  if (endId) params.set('to', endId);
  if (endId && endEntranceId) params.set('toDoor', endEntranceId);
  if (avoidStairs) params.set('avoidStairs', '1');
  const query = params.toString();
  return query ? `?${query}` : '';
}
