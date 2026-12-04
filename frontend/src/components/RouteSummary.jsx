import { formatDistance } from '../utils/metrics.js';

// Says plainly whether the route has stairs on it. The backend reports
// usedStairs for every route; if it is missing we say nothing rather than
// imply the route is step-free.
function StairsBadge({ usedStairs }) {
  if (typeof usedStairs !== 'boolean') return null;
  return (
    <div className={`route-summary-badge ${usedStairs ? 'has-stairs' : 'is-step-free'}`}>
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        {usedStairs ? (
          <path d="M5 18v-3h4v-3h4V9h4V6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        ) : (
          <path d="m5 12 5 5 9-10" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
        )}
      </svg>
      {usedStairs ? 'Includes stairs' : 'Step-free route'}
    </div>
  );
}

export default function RouteSummary({
  route,
  startName,
  destinationName,
  navigating,
  liveTracking,
  locationStatus,
  onStart,
  onStartLive,
  onEnd,
}) {
  if (!route) return null;

  const minutes = route.minutes;
  const active = navigating || liveTracking;
  const maneuvers = route.maneuvers ?? [];
  const directions = maneuvers.length
    ? [
        `Start at ${startName ?? 'the selected entrance'}.`,
        ...maneuvers.map((step) => step.type === 'arrive'
          ? `After ${formatDistance(step.atDistance)}, arrive at ${destinationName ?? 'the destination'}.`
          : `After ${formatDistance(step.atDistance)}, turn ${step.magnitude ? `${step.magnitude} ` : ''}${step.direction}.`),
      ]
    : route.directions ?? [];

  return (
    <section className="route-summary" aria-label="Route summary" data-no-pan>
      {active ? (
        <div className="route-summary-time">
          {liveTracking ? 'Tracking to' : 'Navigating to'} {destinationName}
        </div>
      ) : (
        <div className="route-summary-time">Estimated Time: {minutes} mins</div>
      )}
      <div className="route-summary-row">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path d="M12 2v20M2 12h20" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" transform="rotate(45 12 12)" />
        </svg>
        Distance: {formatDistance(route.distanceFt)}
      </div>
      {Number.isFinite(route.elevationGainFt) && (
        <div className="route-summary-row">
          Elevation: {Math.round(route.elevationGainFt)} ft{route.steepness ? ` (${route.steepness})` : ''}
        </div>
      )}
      <StairsBadge usedStairs={route.usedStairs} />
      {directions.length > 0 && (
        <details className="route-directions">
          <summary>Written directions</summary>
          <ol>{directions.map((step, index) => <li key={index}>{step}</li>)}</ol>
        </details>
      )}
      {(route.accessibility_notes ?? []).map((note, index) => (
        <p className="route-provisional" key={index}>{note}</p>
      ))}

      {active ? (
        <button type="button" className="route-summary-btn route-summary-btn-end" onClick={onEnd} data-no-pan>
          End
        </button>
      ) : (
        <div className="route-summary-btn-row">
          <button type="button" className="route-summary-btn route-summary-btn-start" onClick={onStart} data-no-pan>
            Preview
          </button>
          <button type="button" className="route-summary-btn route-summary-btn-live" onClick={onStartLive} disabled={locationStatus === 'locating'} data-no-pan>
            {locationStatus === 'locating' ? 'Finding your location…' : 'Start'}
          </button>
        </div>
      )}
    </section>
  );
}
