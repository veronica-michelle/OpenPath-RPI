// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App.jsx';
import { fetchMap, fetchRoute } from './api/client.js';

vi.mock('./api/client.js', () => ({ fetchMap: vi.fn(), fetchRoute: vi.fn() }));
vi.mock('./hooks/useGeolocation.js', () => ({
  default: () => ({ position: null, status: 'idle', start: vi.fn() }),
}));
vi.mock('./hooks/useTheme.js', () => ({
  default: () => ({ theme: 'light', toggle: vi.fn() }),
}));
vi.mock('./components/BoardMap.jsx', () => ({ default: () => null }));
vi.mock('./components/CompassIndicator.jsx', () => ({ default: () => null }));
vi.mock('./components/ThemeToggle.jsx', () => ({ default: () => null }));
vi.mock('./components/RouteSummary.jsx', () => ({
  default: ({ destinationName }) => <div>Route to {destinationName}</div>,
}));
vi.mock('./components/ControlPanel.jsx', () => ({
  default: ({ buildings, onStartChange, onEndChange, routeLoading,
    noRouteWarning, noRouteMessage }) => (
    <div>
      <button onClick={() => onStartChange(buildings[0])}>Set start</button>
      <button onClick={() => onEndChange(buildings[1])}>Set end B</button>
      <button onClick={() => onEndChange(buildings[2])}>Set end C</button>
      {routeLoading && <p>Loading route</p>}
      {noRouteWarning && <p>{noRouteMessage}</p>}
    </div>
  ),
}));

const buildings = [
  { id: 'A', name: 'A', type: 'location', entrances: [{ id: 'A1' }] },
  { id: 'B', name: 'B', type: 'location', entrances: [{ id: 'B1' }] },
  { id: 'C', name: 'C', type: 'location', entrances: [{ id: 'C1' }] },
];

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

async function selectTwoDestinations(first, second) {
  fetchRoute.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
  render(<App />);
  fireEvent.click(await screen.findByRole('button', { name: 'Set start' }));
  fireEvent.click(screen.getByRole('button', { name: 'Set end B' }));
  await waitFor(() => expect(fetchRoute).toHaveBeenCalledTimes(1));
  fireEvent.click(screen.getByRole('button', { name: 'Set end C' }));
  await waitFor(() => expect(fetchRoute).toHaveBeenCalledTimes(2));
  expect(fetchRoute.mock.calls[0][0].destinationId).toBe('B');
  expect(fetchRoute.mock.calls[1][0].destinationId).toBe('C');
  expect(fetchRoute.mock.calls[0][1].aborted).toBe(true);
}

beforeEach(() => {
  vi.clearAllMocks();
  fetchMap.mockResolvedValue({ nodes: buildings, edges: [] });
});

afterEach(() => cleanup());

describe('route responses after a selection change', () => {
  it('keeps the current route failure when an older request later succeeds', async () => {
    const first = deferred();
    const second = deferred();
    await selectTwoDestinations(first, second);
    const noRoute = new Error('No available route connects these locations.');
    noRoute.status = 404;
    await act(async () => second.reject(noRoute));
    expect(screen.getByText(/No available route connects these locations/)).toBeTruthy();
    await act(async () => first.resolve({ distanceFt: 100 }));
    expect(screen.getByText(/No available route connects these locations/)).toBeTruthy();
    expect(screen.queryByText('Loading route')).toBeNull();
  });

  it('keeps the current route when an older request later succeeds', async () => {
    const first = deferred();
    const second = deferred();
    await selectTwoDestinations(first, second);
    await act(async () => second.resolve({ distanceFt: 200 }));
    expect(screen.getByText('Route to C')).toBeTruthy();
    await act(async () => first.resolve({ distanceFt: 100 }));
    expect(screen.getByText('Route to C')).toBeTruthy();
  });

  it('ignores an older network error after the current request succeeds', async () => {
    const first = deferred();
    const second = deferred();
    await selectTwoDestinations(first, second);
    await act(async () => second.resolve({ distanceFt: 200 }));
    await act(async () => first.reject(new Error('Old request failed')));
    expect(screen.getByText('Route to C')).toBeTruthy();
    expect(screen.queryByText(/Old request failed/)).toBeNull();
  });

  it('aborts the active route request when the app unmounts', async () => {
    const pending = deferred();
    fetchRoute.mockReturnValue(pending.promise);
    const { unmount } = render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: 'Set start' }));
    fireEvent.click(screen.getByRole('button', { name: 'Set end B' }));
    await waitFor(() => expect(fetchRoute).toHaveBeenCalledTimes(1));
    const signal = fetchRoute.mock.calls[0][1];
    unmount();
    expect(signal.aborted).toBe(true);
    await act(async () => pending.resolve({ distanceFt: 100 }));
  });
});
