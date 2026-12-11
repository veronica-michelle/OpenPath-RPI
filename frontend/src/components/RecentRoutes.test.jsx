// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import RecentRoutes from './RecentRoutes.jsx';

afterEach(cleanup);

const buildings = [
  { id: 'L01', name: 'Carnegie Building' },
  { id: 'L08', name: 'Lally Hall' },
  { id: 'L09', name: 'Folsom Library' },
];
const trip = (startId, endId) => ({ startId, endId, startEntranceId: null, endEntranceId: null });

describe('RecentRoutes', () => {
  it('renders nothing with no history', () => {
    const { container } = render(<RecentRoutes recent={[]} buildings={buildings} onPick={vi.fn()} />);
    expect(container.firstChild).toBeNull();
  });

  it('lists each trip by building name, newest first', () => {
    render(<RecentRoutes recent={[trip('L01', 'L08'), trip('L09', 'L01')]} buildings={buildings} onPick={vi.fn()} />);
    const buttons = screen.getAllByRole('button', { name: /^Route from/ });
    expect(buttons.map((button) => button.getAttribute('aria-label'))).toEqual([
      'Route from Carnegie Building to Lally Hall',
      'Route from Folsom Library to Carnegie Building',
    ]);
    expect(screen.getByRole('region', { name: 'Recent routes' })).toBeTruthy();
  });

  it('hands the picked trip back', () => {
    const onPick = vi.fn();
    render(<RecentRoutes recent={[trip('L01', 'L08')]} buildings={buildings} onPick={onPick} />);
    fireEvent.click(screen.getByRole('button', { name: /Carnegie Building to Lally Hall/ }));
    expect(onPick).toHaveBeenCalledWith(trip('L01', 'L08'));
  });

  it('skips trips whose buildings are gone from the map', () => {
    render(<RecentRoutes recent={[trip('L01', 'GONE'), trip('L09', 'L08')]} buildings={buildings} onPick={vi.fn()} />);
    expect(screen.getAllByRole('button', { name: /^Route from/ })).toHaveLength(1);
  });

  it('renders nothing when every trip is stale', () => {
    const { container } = render(<RecentRoutes recent={[trip('X', 'Y')]} buildings={buildings} onPick={vi.fn()} />);
    expect(container.firstChild).toBeNull();
  });

  it('removes a single trip', () => {
    const onRemove = vi.fn();
    render(<RecentRoutes recent={[trip('L01', 'L08')]} buildings={buildings} onPick={vi.fn()} onRemove={onRemove} />);
    fireEvent.click(screen.getByRole('button', { name: 'Remove route from Carnegie Building to Lally Hall' }));
    expect(onRemove).toHaveBeenCalledWith(trip('L01', 'L08'));
  });

  it('clears all trips', () => {
    const onClear = vi.fn();
    render(<RecentRoutes recent={[trip('L01', 'L08')]} buildings={buildings} onPick={vi.fn()} onClear={onClear} />);
    fireEvent.click(screen.getByRole('button', { name: 'Clear' }));
    expect(onClear).toHaveBeenCalledTimes(1);
  });

  it('offers no remove or clear controls without handlers', () => {
    render(<RecentRoutes recent={[trip('L01', 'L08')]} buildings={buildings} onPick={vi.fn()} />);
    expect(screen.queryByRole('button', { name: /^Remove/ })).toBeNull();
    expect(screen.queryByRole('button', { name: 'Clear' })).toBeNull();
  });
});
