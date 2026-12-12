// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import useRecentRoutes, { MAX_RECENT } from './useRecentRoutes.js';

const KEY = 'openpath-recent-routes';
const trip = (startId, endId, extra = {}) => ({ startId, endId, startEntranceId: null, endEntranceId: null, ...extra });

afterEach(() => localStorage.clear());

describe('useRecentRoutes', () => {
  it('starts empty', () => {
    const { result } = renderHook(() => useRecentRoutes());
    expect(result.current.recent).toEqual([]);
  });

  it('reads saved routes and drops malformed ones', () => {
    localStorage.setItem(KEY, JSON.stringify([trip('L01', 'L02'), { startId: 5 }, null]));
    const { result } = renderHook(() => useRecentRoutes());
    expect(result.current.recent).toEqual([trip('L01', 'L02')]);
  });

  it('survives a corrupt saved value', () => {
    localStorage.setItem(KEY, '{not json');
    const { result } = renderHook(() => useRecentRoutes());
    expect(result.current.recent).toEqual([]);
  });

  it('puts the newest route first and saves it', () => {
    const { result } = renderHook(() => useRecentRoutes());
    act(() => result.current.add(trip('L01', 'L02')));
    act(() => result.current.add(trip('L03', 'L04')));
    expect(result.current.recent.map((item) => item.startId)).toEqual(['L03', 'L01']);
    expect(JSON.parse(localStorage.getItem(KEY))).toHaveLength(2);
  });

  it('moves a repeated trip to the top with its latest entrances', () => {
    const { result } = renderHook(() => useRecentRoutes());
    act(() => result.current.add(trip('L01', 'L02', { startEntranceId: 'L01A' })));
    act(() => result.current.add(trip('L03', 'L04')));
    act(() => result.current.add(trip('L01', 'L02', { startEntranceId: 'L01B' })));
    expect(result.current.recent).toHaveLength(2);
    expect(result.current.recent[0]).toEqual(trip('L01', 'L02', { startEntranceId: 'L01B' }));
  });

  it('treats the reverse trip as a different route', () => {
    const { result } = renderHook(() => useRecentRoutes());
    act(() => result.current.add(trip('L01', 'L02')));
    act(() => result.current.add(trip('L02', 'L01')));
    expect(result.current.recent).toHaveLength(2);
  });

  it(`keeps at most ${MAX_RECENT}`, () => {
    const { result } = renderHook(() => useRecentRoutes());
    for (let i = 0; i < MAX_RECENT + 2; i += 1) {
      act(() => result.current.add(trip(`S${i}`, `E${i}`)));
    }
    expect(result.current.recent).toHaveLength(MAX_RECENT);
    expect(result.current.recent[0].startId).toBe(`S${MAX_RECENT + 1}`);
  });

  it('ignores a trip to the same place', () => {
    const { result } = renderHook(() => useRecentRoutes());
    act(() => result.current.add(trip('L01', 'L01')));
    expect(result.current.recent).toEqual([]);
  });

  it('removes one trip and saves the change', () => {
    const { result } = renderHook(() => useRecentRoutes());
    act(() => result.current.add(trip('L01', 'L02')));
    act(() => result.current.add(trip('L03', 'L04')));
    act(() => result.current.remove(trip('L01', 'L02')));
    expect(result.current.recent.map((item) => item.startId)).toEqual(['L03']);
    expect(JSON.parse(localStorage.getItem(KEY))).toHaveLength(1);
  });

  it('clears every trip', () => {
    const { result } = renderHook(() => useRecentRoutes());
    act(() => result.current.add(trip('L01', 'L02')));
    act(() => result.current.clear());
    expect(result.current.recent).toEqual([]);
    expect(JSON.parse(localStorage.getItem(KEY))).toEqual([]);
  });
});
