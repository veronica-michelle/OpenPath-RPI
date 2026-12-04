// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import LocateControl from './LocateControl.jsx';

afterEach(cleanup);

describe('LocateControl', () => {
  it('invites the user to share their location when idle', () => {
    render(<LocateControl onLocate={vi.fn()} status="idle" />);
    const button = screen.getByRole('button', { name: 'Show my location' });
    expect(button.disabled).toBe(false);
    expect(button.className).not.toMatch(/is-locating|is-denied/);
  });

  it('disables itself and reports progress while locating', () => {
    render(<LocateControl onLocate={vi.fn()} status="locating" />);
    const button = screen.getByRole('button', { name: 'Finding your location' });
    expect(button.disabled).toBe(true);
    expect(button.className).toMatch(/is-locating/);
  });

  it('flags a denied request without disabling the retry button', () => {
    render(<LocateControl onLocate={vi.fn()} status="denied" />);
    const button = screen.getByRole('button', { name: 'Show my location' });
    expect(button.disabled).toBe(false);
    expect(button.className).toMatch(/is-denied/);
  });

  it('calls onLocate when clicked', () => {
    const onLocate = vi.fn();
    render(<LocateControl onLocate={onLocate} status="idle" />);
    fireEvent.click(screen.getByRole('button', { name: 'Show my location' }));
    expect(onLocate).toHaveBeenCalledTimes(1);
  });
});
