import { useEffect, useMemo, useState } from 'react';
import { fetchMap, fetchRoute } from './api/client.js';
import useGeolocation from './hooks/useGeolocation.js';
import useStoredBoolean from './hooks/useStoredBoolean.js';
import useRecentRoutes from './hooks/useRecentRoutes.js';
import { routeAnnouncement } from './utils/announce.js';
import { buildRouteSearch, parseRouteParams } from './utils/routeUrl.js';
import BoardMap from './components/BoardMap.jsx';
import CompassIndicator from './components/CompassIndicator.jsx';
import ControlPanel from './components/ControlPanel.jsx';
import RouteSummary from './components/RouteSummary.jsx';
import useTheme from './hooks/useTheme.js';
import ThemeToggle from './components/ThemeToggle.jsx';

export default function App() {
  const [mapData, setMapData] = useState(null);
  const [mapError, setMapError] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [startId, setStartId] = useState(null);
  const [endId, setEndId] = useState(null);
  const [startEntranceId, setStartEntranceId] = useState(null);
  const [endEntranceId, setEndEntranceId] = useState(null);
  const [avoidStairs, setAvoidStairs] = useStoredBoolean('openpath-avoid-stairs', false);
  const [routeResult, setRouteResult] = useState(null);
  const [routeFailure, setRouteFailure] = useState(null);
  const [navigating, setNavigating] = useState(false);
  const [liveTracking, setLiveTracking] = useState(false);
  const { position: userPosition, status: locationStatus, start: startLocation } = useGeolocation();
  const trackingActive = liveTracking && locationStatus === 'ready' && Boolean(userPosition);
  const { theme, toggle } = useTheme();
  const {
    recent: recentRoutes,
    add: addRecentRoute,
    remove: removeRecentRoute,
    clear: clearRecentRoutes,
  } = useRecentRoutes();

  useEffect(() => {
    const controller = new AbortController();
    fetchMap(controller.signal)
      .then((data) => {
        if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
          throw new Error('The map data response is incomplete.');
        }
        if (!data.nodes.length) throw new Error('No campus map locations are available yet.');
        // Restore a route from a shared link before the map first renders.
        const places = data.nodes.filter((node) => node.type === 'location' || node.type === 'entrance');
        const linked = parseRouteParams(window.location.search, places);
        if (linked.start.id) {
          setStartId(linked.start.id);
          setStartEntranceId(linked.start.entranceId);
        }
        if (linked.end.id) {
          setEndId(linked.end.id);
          setEndEntranceId(linked.end.entranceId);
        }
        if (linked.avoidStairs) setAvoidStairs(true);
        setMapData(data);
      })
      .catch((error) => {
        if (error.name !== 'AbortError') setMapError(error.message);
      });
    return () => controller.abort();
  }, [reloadKey, setAvoidStairs]);

  // Keep the address bar in step with the chosen route so it can be shared.
  // Waits for the map so an empty first render never wipes a linked route.
  useEffect(() => {
    if (!mapData) return;
    const search = buildRouteSearch(
      { startId, startEntranceId, endId, endEntranceId, avoidStairs },
      window.location.search,
    );
    if (search !== window.location.search) {
      window.history.replaceState(null, '', `${window.location.pathname}${search}${window.location.hash}`);
    }
  }, [mapData, startId, startEntranceId, endId, endEntranceId, avoidStairs]);

  const buildings = useMemo(
    () => (mapData?.nodes ?? []).filter((node) => node.type === 'location' || node.type === 'entrance'),
    [mapData],
  );
  const start = buildings.find((building) => building.id === startId) ?? null;
  const end = buildings.find((building) => building.id === endId) ?? null;
  const sameBuilding = Boolean(startId && endId && startId === endId);
  const routeKey = startId && endId && !sameBuilding && mapData
    ? JSON.stringify([startId, endId, startEntranceId, endEntranceId, avoidStairs])
    : null;
  const route = routeResult?.key === routeKey ? routeResult.value : null;
  const activeRouteFailure = routeFailure?.key === routeKey ? routeFailure : null;
  const routeLoading = Boolean(routeKey && routeResult?.key !== routeKey && !activeRouteFailure);
  const routeError = activeRouteFailure?.status === 'error' ? activeRouteFailure.message : null;
  const routeNotFound = activeRouteFailure?.status === 'not-found';

  const handleStartChange = (building) => {
    setNavigating(false);
    setLiveTracking(false);
    setStartId(building?.id ?? null);
    setStartEntranceId(building?.nearestEntranceId ?? building?.entrances?.[0]?.id ?? null);
  };
  const handleEndChange = (building) => {
    setNavigating(false);
    setLiveTracking(false);
    setEndId(building?.id ?? null);
    setEndEntranceId(building?.nearestEntranceId ?? building?.entrances?.[0]?.id ?? null);
  };

  // Swap only the start/end location values. Entrance picks are tied to the
  // physical door a building has selected, not to the start/end slot, so a
  // swap resets each side to its new building's first entrance — the same
  // as picking that building fresh via handleStartChange/handleEndChange —
  // rather than carrying the old entrance pick along with the location.
  const handleSwap = () => {
    if (!startId && !endId) return;
    setNavigating(false);
    setLiveTracking(false);
    const newStart = buildings.find((building) => building.id === endId) ?? null;
    const newEnd = buildings.find((building) => building.id === startId) ?? null;
    setStartId(newStart?.id ?? null);
    setStartEntranceId(newStart?.entrances?.[0]?.id ?? null);
    setEndId(newEnd?.id ?? null);
    setEndEntranceId(newEnd?.entrances?.[0]?.id ?? null);
  };

  // Restores a past trip, keeping its entrance picks when those doors still
  // exist; otherwise falls back the same way a fresh pick would.
  const handleRecentPick = (entry) => {
    const pickEntrance = (building, entranceId) => (
      building.entrances?.some((entrance) => entrance.id === entranceId)
        ? entranceId
        : building.nearestEntranceId ?? building.entrances?.[0]?.id ?? null
    );
    const newStart = buildings.find((building) => building.id === entry.startId);
    const newEnd = buildings.find((building) => building.id === entry.endId);
    if (!newStart || !newEnd) return;
    setNavigating(false);
    setLiveTracking(false);
    setStartId(newStart.id);
    setStartEntranceId(pickEntrance(newStart, entry.startEntranceId));
    setEndId(newEnd.id);
    setEndEntranceId(pickEntrance(newEnd, entry.endEntranceId));
  };

  // Clicking a pin on the map is a shortcut for the same two fields: first
  // click picks the start, the next click picks the end. Once both are set,
  // re-clicking whichever pin is already picked clears just that one field
  // (so you can swap it out) rather than discarding the other selection —
  // clicking the start pin was clearing the destination, which reads as
  // clearing the wrong field. Clicking any other, unpicked pin starts a
  // fresh pick rather than doing nothing.
  const handlePinClick = (building) => {
    if (navigating || trackingActive) return;
    if (!startId) {
      handleStartChange(building);
    } else if (!endId) {
      handleEndChange(building);
    } else if (building.id === startId) {
      handleStartChange(null);
    } else if (building.id === endId) {
      handleEndChange(null);
    } else {
      handleStartChange(building);
      handleEndChange(null);
    }
  };

  useEffect(() => {
    if (!startId || !endId || sameBuilding || !mapData) {
      return undefined;
    }

    const controller = new AbortController();
    fetchRoute({
      startId,
      destinationId: endId,
      startEntranceId,
      destinationEntranceId: endEntranceId,
      avoidStairs,
    }, controller.signal)
      .then((value) => {
        setRouteFailure(null);
        setRouteResult({ key: routeKey, value });
        // Only trips that actually produced a route are worth offering again.
        addRecentRoute({ startId, startEntranceId, endId, endEntranceId });
      })
      .catch((error) => {
        if (error.name === 'AbortError') return;
        setRouteFailure({
          key: routeKey,
          status: error.status === 404 ? 'not-found' : 'error',
          message: error.message,
        });
      });
    return () => controller.abort();
  }, [startId, endId, startEntranceId, endEntranceId, avoidStairs, sameBuilding, mapData, routeKey, addRecentRoute]);

  if (!mapData && !mapError) {
    return <div className="app-status" role="status">Loading campus map…</div>;
  }
  if (!mapData) {
    return (
      <div className="app-status" role="alert">
        <p>Campus map data could not be loaded: {mapError}</p>
        <button type="button" onClick={() => {
          setMapError(null);
          setReloadKey((key) => key + 1);
        }}>Try again</button>
      </div>
    );
  }

  const noRouteWarning = Boolean(startId && endId && !sameBuilding && routeNotFound);

  return (
    <div className="app-shell">
      <div className="visually-hidden" role="status" aria-live="polite" aria-atomic="true">
        {routeAnnouncement(route, start?.name, end?.name)}
      </div>
      <BoardMap
        route={route}
        buildings={buildings}
        graphNodes={mapData.nodes}
        graphEdges={mapData.edges}
        startId={startId}
        endId={endId}
        startEntranceId={startEntranceId}
        endEntranceId={endEntranceId}
        navigating={navigating}
        liveTracking={trackingActive}
        destinationName={end?.name}
        userPosition={userPosition}
        locationStatus={locationStatus}
        onRequestLocation={startLocation}
        onPinClick={handlePinClick}
      />
      <div className="app-overlay-layer">
        <CompassIndicator />
        <ThemeToggle theme={theme} onToggle={toggle} />
        {!routeLoading && route && (
          <RouteSummary
            route={route}
            startName={start?.name}
            destinationName={end?.name}
            navigating={navigating}
            liveTracking={trackingActive}
            locationStatus={locationStatus}
            onStart={() => setNavigating(true)}
            onStartLive={() => {
              startLocation();
              setLiveTracking(true);
            }}
            onEnd={() => {
              setNavigating(false);
              setLiveTracking(false);
            }}
          />
        )}
        {!navigating && !trackingActive && (
          <ControlPanel
            buildings={buildings}
            start={start}
            end={end}
            onStartChange={handleStartChange}
            onEndChange={handleEndChange}
            onSwap={handleSwap}
            startEntranceId={startEntranceId}
            onStartEntranceChange={setStartEntranceId}
            endEntranceId={endEntranceId}
            onEndEntranceChange={setEndEntranceId}
            avoidStairs={avoidStairs}
            onAvoidStairsChange={(value) => {
              setNavigating(false);
              setLiveTracking(false);
              setAvoidStairs(value);
            }}
            sameBuildingWarning={sameBuilding}
            noRouteWarning={noRouteWarning}
            noRouteMessage={noRouteWarning
              ? `${activeRouteFailure?.message ?? 'No route recorded.'} Campus connections are incomplete; an unavailable route is not evidence that no accessible path exists.`
              : null}
            routeLoading={routeLoading}
            routeError={routeError}
            userPosition={userPosition}
            locationStatus={locationStatus}
            onNeedLocation={startLocation}
            recentRoutes={recentRoutes}
            onRecentPick={handleRecentPick}
            onRecentRemove={removeRecentRoute}
            onRecentClear={clearRecentRoutes}
          />
        )}
      </div>
    </div>
  );
}
