// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import MapLegend from './MapLegend.jsx';

afterEach(() => cleanup());

describe('MapLegend', () => {
  it('explains recorded paths, stairs, and closures before route selection', () => {
    render(<MapLegend showRoute={false} hidden={false} />);
    const legend = screen.getByRole('complementary', { name: 'Map line key' });
    expect(legend).toBeTruthy();
    expect(screen.getByText('Recorded path')).toBeTruthy();
    expect(screen.getByText('Stairs')).toBeTruthy();
    expect(screen.getByText('Closed path')).toBeTruthy();
    expect(screen.queryByText('Selected route')).toBeNull();
  });

  it('distinguishes a selected route from the recorded network', () => {
    render(<MapLegend showRoute hidden={false} />);
    expect(screen.getByText('Selected route')).toBeTruthy();
    expect(screen.getByText('Recorded path')).toBeTruthy();
    expect(screen.getByText('Selected route').querySelector('.is-route')).toBeTruthy();
    expect(screen.getByText('Closed path').querySelector('.is-closed')).toBeTruthy();
  });

  it('states that the underlying campus paths are unverified', () => {
    render(<MapLegend showRoute hidden={false} />);
    expect(screen.getByText('Campus paths are provisional and unverified.')).toBeTruthy();
  });

  it('hides the legend during turn-by-turn navigation', () => {
    render(<MapLegend showRoute hidden />);
    expect(screen.queryByRole('complementary', { name: 'Map line key' })).toBeNull();
    expect(screen.queryByText('Closed path')).toBeNull();
  });

  it('restores the legend when navigation ends', () => {
    const { rerender } = render(<MapLegend showRoute hidden />);
    rerender(<MapLegend showRoute hidden={false} />);
    expect(screen.getByRole('complementary', { name: 'Map line key' })).toBeTruthy();
    expect(screen.getByText('Selected route')).toBeTruthy();
  });

  it('uses nonverbal swatches without repeating line names to screen readers', () => {
    render(<MapLegend showRoute hidden={false} />);
    const legend = screen.getByRole('complementary', { name: 'Map line key' });
    const swatches = legend.querySelectorAll('.map-legend-line');
    expect(swatches).toHaveLength(4);
    expect([...swatches].every((swatch) => swatch.getAttribute('aria-hidden') === 'true')).toBe(true);
  });
});
