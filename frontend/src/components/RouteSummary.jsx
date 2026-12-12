import { useEffect, useState } from 'react';
import { formatDistance } from '../utils/metrics.js';
import { describeSteps } from '../utils/navigation.js';

// Copies the page URL, which already carries the route (see routeUrl.js),
// so a route can be sent to a friend or saved for later.
function CopyLinkButton() {
  const [state, setState] = useState('idle');

  useEffect(() => {
    if (state === 'idle') return undefined;
    const timer = setTimeout(() => setState('idle'), 2200);
    return () => clearTimeout(timer);
  }, [state]);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setState('copied');
    } catch {
      setState('failed');
    }
  };

  const label = state === 'copied' ? 'Link copied' : state === 'failed' ? 'Could not copy' : 'Copy link';
  return (
    <button type="button" className={`route-share is-${state}`} onClick={copy} data-no-pan>
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        {state === 'copied' ? (
          <path d="m5 12 5 5 9-10" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
        ) : (
          <path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        )}
      </svg>
      <span aria-live="polite">{label}</span>
    </button>
  );
}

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
        ...describeSteps(maneuvers, destinationName)
          .map((step) => `After ${formatDistance(step.legFt)}, ${step.action}.`),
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
      <div className="route-summary-tags">
        <StairsBadge usedStairs={route.usedStairs} />
        {!active && <CopyLinkButton />}
      </div>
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
