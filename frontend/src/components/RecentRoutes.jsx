// One-tap shortcuts for trips the user has taken before. Shown only while
// both fields are empty, so it never competes with a route in progress.
// Entries whose buildings are no longer in the map data are skipped rather
// than shown with a missing name.
export default function RecentRoutes({ recent, buildings, onPick, onRemove, onClear }) {
  const byId = new Map(buildings.map((building) => [building.id, building]));
  const trips = recent
    .map((entry) => ({ entry, start: byId.get(entry.startId), end: byId.get(entry.endId) }))
    .filter((trip) => trip.start && trip.end);
  if (!trips.length) return null;

  return (
    <section className="recent-routes" aria-labelledby="recent-routes-title">
      <div className="recent-routes-header">
        <h2 className="recent-routes-title" id="recent-routes-title">Recent routes</h2>
        {onClear && (
          <button type="button" className="recent-routes-clear" onClick={onClear} data-no-pan>
            Clear
          </button>
        )}
      </div>
      <ul className="recent-routes-list">
        {trips.map(({ entry, start, end }) => (
          <li key={`${entry.startId}->${entry.endId}`} className="recent-routes-item">
            <button
              type="button"
              className="recent-route"
              onClick={() => onPick(entry)}
              aria-label={`Route from ${start.name} to ${end.name}`}
              data-no-pan
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="2" />
                <path d="M12 7v5l3 2" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <span className="recent-route-text">
                <span className="recent-route-name">{start.name}</span>
                <svg className="recent-route-arrow" width="12" height="12" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 12h14m0 0-6-6m6 6-6 6" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <span className="recent-route-name">{end.name}</span>
              </span>
            </button>
            {onRemove && (
              <button
                type="button"
                className="recent-route-remove"
                onClick={() => onRemove(entry)}
                aria-label={`Remove route from ${start.name} to ${end.name}`}
                data-no-pan
              >
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
                </svg>
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
