// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import AboutPage from './AboutPage.jsx';

afterEach(cleanup);

describe('AboutPage', () => {
  it('moves focus to the heading on mount, for screen reader and keyboard users', () => {
    render(<AboutPage />);
    expect(screen.getByRole('heading', { name: 'About OpenPath RPI' })).toBe(document.activeElement);
  });

  it('opens every external link in a new tab with a safe rel and a warning for screen readers', () => {
    render(<AboutPage />);
    const links = screen.getAllByRole('link').filter((link) => link.getAttribute('href') !== '#/');
    expect(links.length).toBeGreaterThan(0);
    for (const link of links) {
      expect(link.getAttribute('target')).toBe('_blank');
      expect(link.getAttribute('rel')).toBe('noopener noreferrer');
      expect(link.textContent).toMatch(/opens in a new tab/);
    }
  });

  it('has a link back to the map', () => {
    render(<AboutPage />);
    const backLink = screen.getByText('← Back to the map');
    expect(backLink.getAttribute('href')).toBe('#/');
  });
});
