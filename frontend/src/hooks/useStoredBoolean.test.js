// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import useStoredBoolean from './useStoredBoolean.js';

const KEY = 'test-flag';

afterEach(() => localStorage.clear());

describe('useStoredBoolean', () => {
  it('uses the fallback when nothing is saved', () => {
    const { result } = renderHook(() => useStoredBoolean(KEY, false));
    expect(result.current[0]).toBe(false);
  });

  it('reads a saved value', () => {
    localStorage.setItem(KEY, 'true');
    const { result } = renderHook(() => useStoredBoolean(KEY, false));
    expect(result.current[0]).toBe(true);
  });

  it('ignores a malformed saved value', () => {
    localStorage.setItem(KEY, 'yes');
    const { result } = renderHook(() => useStoredBoolean(KEY, false));
    expect(result.current[0]).toBe(false);
  });

  it('saves updates so the next visit sees them', () => {
    const { result } = renderHook(() => useStoredBoolean(KEY, false));
    act(() => result.current[1](true));
    expect(result.current[0]).toBe(true);
    expect(localStorage.getItem(KEY)).toBe('true');
  });
});
