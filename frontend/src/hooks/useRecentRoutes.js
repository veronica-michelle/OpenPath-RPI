import { useCallback, useState } from 'react';

const KEY = 'openpath-recent-routes';
export const MAX_RECENT = 4;

const sameTrip = (a, b) => a.startId === b.startId && a.endId === b.endId;

function isEntry(value) {
  return value && typeof value.startId === 'string' && typeof value.endId === 'string';
}

function read() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? '[]');
    return Array.isArray(saved) ? saved.filter(isEntry).slice(0, MAX_RECENT) : [];
  } catch {
    // blocked storage or a corrupt value: start with no history
    return [];
  }
}

function write(list) {
  try {
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    // ignore: history still works for this visit
  }
}

// The last few trips, newest first. Most people on campus repeat the same
// handful of routes every day (dorm to class, class to dining), so these
// save searching both fields again each time. One entry per start and
// destination pair: re-running a trip moves it to the top and keeps the
// latest entrance picks.
export default function useRecentRoutes() {
  const [recent, setRecent] = useState(read);

  const update = useCallback((change) => {
    setRecent((current) => {
      const next = change(current);
      write(next);
      return next;
    });
  }, []);

  const add = useCallback((entry) => {
    if (!isEntry(entry) || entry.startId === entry.endId) return;
    const clean = {
      startId: entry.startId,
      startEntranceId: entry.startEntranceId ?? null,
      endId: entry.endId,
      endEntranceId: entry.endEntranceId ?? null,
    };
    update((current) => [clean, ...current.filter((item) => !sameTrip(item, clean))].slice(0, MAX_RECENT));
  }, [update]);

  const remove = useCallback((entry) => {
    update((current) => current.filter((item) => !sameTrip(item, entry)));
  }, [update]);

  const clear = useCallback(() => update(() => []), [update]);

  return { recent, add, remove, clear };
}
