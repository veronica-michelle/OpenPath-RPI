// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import AboutPage from './AboutPage.jsx';

afterEach(cleanup);

const externalLinks = () =>
  screen.getAllByRole('link').filter((a) => a.getAttribute('target') === '_blank');

describe('AboutPage content', () => {
  it('has a main landmark and one level-one heading', () => {
    render(<AboutPage />);
    expect(screen.getByRole('main')).toBeTruthy();
    expect(screen.getAllByRole('heading', { level: 1 })).toHaveLength(1);
    expect(screen.getByRole('heading', { level: 1, name: 'About OpenPath RPI' })).toBeTruthy();
  });

  it('has its section headings', () => {
    render(<AboutPage />);
    for (const name of ['An RCOS project', 'Accessibility', 'Open source']) {
      expect(screen.getByRole('heading', { level: 2, name })).toBeTruthy();
    }
  });

  it('links back to the map', () => {
    render(<AboutPage />);
    expect(screen.getByRole('link', { name: /back to the map/i }).getAttribute('href')).toBe('#/');
  });
});

describe('AboutPage external links', () => {
  it('has three, pointing to RCOS and the project on GitHub', () => {
    render(<AboutPage />);
    const hrefs = externalLinks().map((a) => a.getAttribute('href'));
    expect(hrefs).toHaveLength(3);
    expect(hrefs).toEqual(
      expect.arrayContaining([
        'https://rcos.io',
        'https://github.com/veronica-michelle/OpenPath-RPI',
        'https://github.com/veronica-michelle/OpenPath-RPI/issues',
      ]),
    );
  });

  it('opens each safely in a new tab', () => {
    render(<AboutPage />);
    for (const link of externalLinks()) {
      expect(link.getAttribute('rel')).toContain('noopener');
      expect(link.getAttribute('rel')).toContain('noreferrer');
    }
  });

  it('tells screen reader users each one opens in a new tab', () => {
    render(<AboutPage />);
    for (const link of externalLinks()) {
      expect(link.textContent).toContain('(opens in a new tab)');
      expect(link.querySelector('.visually-hidden')).not.toBeNull();
    }
  });
});

describe('AboutPage on arrival', () => {
  it('moves focus to the heading', () => {
    render(<AboutPage />);
    expect(document.activeElement).toBe(screen.getByRole('heading', { level: 1 }));
  });
});