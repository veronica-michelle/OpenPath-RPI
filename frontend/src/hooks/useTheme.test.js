// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import useTheme from './useTheme.js';

function mockSystemDark(matches) {
  window.matchMedia = vi.fn().mockReturnValue({ matches });
}

beforeEach(() => {
  localStorage.clear();
  delete document.documentElement.dataset.theme;
  mockSystemDark(false);
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('useTheme initial theme', () => {
  it('follows a light system setting when nothing is saved', () => {
    const { result } = renderHook(() => useTheme());
    expect(result.current.theme).toBe('light');
  });

  it('follows a dark system setting when nothing is saved', () => {
    mockSystemDark(true);
    const { result } = renderHook(() => useTheme());
    expect(result.current.theme).toBe('dark');
  });

  it('prefers the saved choice over the system setting', () => {
    mockSystemDark(true);
    localStorage.setItem('openpath-theme', 'light');
    const { result } = renderHook(() => useTheme());
    expect(result.current.theme).toBe('light');
  });

  it('ignores a saved value that is not light or dark', () => {
    mockSystemDark(true);
    localStorage.setItem('openpath-theme', 'blue');
    const { result } = renderHook(() => useTheme());
    expect(result.current.theme).toBe('dark');
  });

  it('falls back to light when matchMedia is unavailable', () => {
    window.matchMedia = undefined;
    const { result } = renderHook(() => useTheme());
    expect(result.current.theme).toBe('light');
  });

  it('sets data-theme on the html element on mount', () => {
    mockSystemDark(true);
    renderHook(() => useTheme());
    expect(document.documentElement.dataset.theme).toBe('dark');
  });
});

describe('useTheme toggle', () => {
  it('switches from light to dark and updates the html element', () => {
    const { result } = renderHook(() => useTheme());
    act(() => result.current.toggle());
    expect(result.current.theme).toBe('dark');
    expect(document.documentElement.dataset.theme).toBe('dark');
  });

  it('saves the choice so it survives a reload', () => {
    const { result } = renderHook(() => useTheme());
    act(() => result.current.toggle());
    expect(localStorage.getItem('openpath-theme')).toBe('dark');
  });

  it('switches back on a second toggle', () => {
    const { result } = renderHook(() => useTheme());
    act(() => result.current.toggle());
    act(() => result.current.toggle());
    expect(result.current.theme).toBe('light');
    expect(localStorage.getItem('openpath-theme')).toBe('light');
  });

  it('does not save anything until the user toggles', () => {
    renderHook(() => useTheme());
    expect(localStorage.getItem('openpath-theme')).toBeNull();
  });
});

describe('useTheme when storage is blocked', () => {
  it('still picks a theme from the system setting', () => {
    mockSystemDark(true);
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    const { result } = renderHook(() => useTheme());
    expect(result.current.theme).toBe('dark');
  });

  it('still toggles when saving fails', () => {
    vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    const { result } = renderHook(() => useTheme());
    act(() => result.current.toggle());
    expect(result.current.theme).toBe('dark');
  });
});