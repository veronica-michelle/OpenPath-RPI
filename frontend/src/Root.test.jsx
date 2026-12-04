// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { act, cleanup, render, screen } from '@testing-library/react';
import Root from './Root.jsx';

// The pages have their own tests, so stub them and check only which one Root shows.
vi.mock('./App.jsx', () => ({ default: () => <div data-testid="map-page" /> }));
vi.mock('./components/AboutPage.jsx', () => ({ default: () => <div data-testid="about-page" /> }));

function goTo(hash) {
  act(() => {
    window.location.hash = hash;
    window.dispatchEvent(new HashChangeEvent('hashchange'));
  });
}

beforeEach(() => {
  window.location.hash = '';
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('Root', () => {
  it('shows the map by default', () => {
    render(<Root />);
    expect(screen.getByTestId('map-page')).toBeTruthy();
    expect(screen.queryByTestId('about-page')).toBeNull();
  });

  it('shows the About page when the page loads at #/about', () => {
    window.location.hash = '#/about';
    render(<Root />);
    expect(screen.getByTestId('about-page')).toBeTruthy();
    expect(screen.queryByTestId('map-page')).toBeNull();
  });

  it('switches to the About page when the hash changes', () => {
    render(<Root />);
    goTo('#/about');
    expect(screen.getByTestId('about-page')).toBeTruthy();
    expect(screen.queryByTestId('map-page')).toBeNull();
  });

  it('goes back to the map when the hash is cleared', () => {
    window.location.hash = '#/about';
    render(<Root />);
    goTo('');
    expect(screen.getByTestId('map-page')).toBeTruthy();
  });

  it('shows the map for any other hash', () => {
    render(<Root />);
    goTo('#/somewhere-else');
    expect(screen.getByTestId('map-page')).toBeTruthy();
  });

  it('stops listening for hash changes when it unmounts', () => {
    const remove = vi.spyOn(window, 'removeEventListener');
    const { unmount } = render(<Root />);
    unmount();
    expect(remove).toHaveBeenCalledWith('hashchange', expect.any(Function));
  });
});