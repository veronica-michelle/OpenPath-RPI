export default function MapLegend({ showRoute, hidden }) {
  if (hidden) return null;

  return (
    <aside className="map-legend" aria-label="Map line key" data-no-pan>
      <p className="map-legend-title">Map lines</p>
      <ul>
        {showRoute && (
          <li><span className="map-legend-line is-route" aria-hidden="true" />Selected route</li>
        )}
        <li><span className="map-legend-line is-path" aria-hidden="true" />Recorded path</li>
        <li><span className="map-legend-line is-stairs" aria-hidden="true" />Stairs</li>
        <li><span className="map-legend-line is-closed" aria-hidden="true" />Closed path</li>
      </ul>
      <p className="map-legend-note">Campus paths are provisional and unverified.</p>
    </aside>
  );
}
