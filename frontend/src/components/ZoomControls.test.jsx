// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import ZoomControls from './ZoomControls.jsx';

afterEach(cleanup);

describe('ZoomControls', () => {
  it('is a labelled group with a zoom in and a zoom out button', () => {
    render(<ZoomControls onZoomIn={vi.fn()} onZoomOut={vi.fn()} />);
    expect(screen.getByRole('group', { name: 'Zoom' })).not.toBeNull();
    expect(screen.getByRole('button', { name: 'Zoom in' })).not.toBeNull();
    expect(screen.getByRole('button', { name: 'Zoom out' })).not.toBeNull();
  });

  it('calls onZoomIn only when zoom in is clicked', () => {
    const onZoomIn = vi.fn();
    const onZoomOut = vi.fn();
    render(<ZoomControls onZoomIn={onZoomIn} onZoomOut={onZoomOut} />);
    fireEvent.click(screen.getByRole('button', { name: 'Zoom in' }));
    expect(onZoomIn).toHaveBeenCalledTimes(1);
    expect(onZoomOut).not.toHaveBeenCalled();
  });

  it('calls onZoomOut only when zoom out is clicked', () => {
    const onZoomIn = vi.fn();
    const onZoomOut = vi.fn();
    render(<ZoomControls onZoomIn={onZoomIn} onZoomOut={onZoomOut} />);
    fireEvent.click(screen.getByRole('button', { name: 'Zoom out' }));
    expect(onZoomOut).toHaveBeenCalledTimes(1);
    expect(onZoomIn).not.toHaveBeenCalled();
  });
});
