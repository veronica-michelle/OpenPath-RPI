// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import SearchField from './SearchField.jsx';

const places = [
  { id: 'hall', name: 'Hall', lat: 42, lng: -73 },
  { id: 'lab', name: 'Lab', lat: 42.001, lng: -73 },
  { id: 'library', name: 'Library', lat: 42.002, lng: -73 },
];

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

function field(value, onChange, onNeedLocation = vi.fn()) {
  return <SearchField label="Starting point" buildings={places} value={value}
    onChange={onChange} onNeedLocation={onNeedLocation} />;
}

describe('SearchField external selection changes', () => {
  it('shows a newly selected building on the next render', () => {
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    const input = screen.getByRole('combobox');
    expect(input.value).toBe('Hall');
    rerender(field(places[1], onChange));
    expect(input.value).toBe('Lab');
    expect(onChange).not.toHaveBeenCalled();
  });

  it('clears the display when the parent clears its selection', () => {
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    rerender(field(null, onChange));
    expect(screen.getByRole('combobox').value).toBe('');
    expect(screen.queryByRole('button', { name: 'Clear starting point' })).toBeNull();
  });

  it('shows an updated name for the same selected building ID', () => {
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    rerender(field({ ...places[0], name: 'Main Hall' }, onChange));
    expect(screen.getByRole('combobox').value).toBe('Main Hall');
  });

  it('keeps a draft query through unrelated parent renders', () => {
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    const input = screen.getByRole('combobox');
    fireEvent.change(input, { target: { value: 'Lib' } });
    rerender(field({ ...places[0] }, onChange));
    expect(input.value).toBe('Lib');
    expect(screen.getByText('Library')).toBeTruthy();
  });

  it('drops a draft query when a different building is selected externally', () => {
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    const input = screen.getByRole('combobox');
    fireEvent.change(input, { target: { value: 'Lib' } });
    rerender(field(places[1], onChange));
    expect(input.value).toBe('Lab');
    expect(onChange).not.toHaveBeenCalled();
  });

  it('cancels an old blur commit when an external selection arrives', () => {
    vi.useFakeTimers();
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    const input = screen.getByRole('combobox');
    fireEvent.change(input, { target: { value: 'Lab' } });
    fireEvent.blur(input);
    rerender(field(places[2], onChange));
    act(() => vi.advanceTimersByTime(200));
    expect(onChange).not.toHaveBeenCalled();
    expect(input.value).toBe('Library');
  });

  it('allows a fresh exact-match commit after an external change', () => {
    vi.useFakeTimers();
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange));
    const input = screen.getByRole('combobox');
    rerender(field(places[1], onChange));
    fireEvent.change(input, { target: { value: 'Library' } });
    fireEvent.blur(input);
    act(() => vi.advanceTimersByTime(200));
    expect(onChange).toHaveBeenCalledExactlyOnceWith(places[2]);
  });

  it('does not ask for location again when only the selection changes', () => {
    const onNeedLocation = vi.fn();
    const onChange = vi.fn();
    const { rerender } = render(field(places[0], onChange, onNeedLocation));
    const input = screen.getByRole('combobox');
    fireEvent.focus(input);
    rerender(field(places[1], onChange, onNeedLocation));
    expect(onNeedLocation).toHaveBeenCalledTimes(1);
  });
});
