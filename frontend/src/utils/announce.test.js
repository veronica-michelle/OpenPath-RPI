import { describe, expect, it } from 'vitest';
import { routeAnnouncement } from './announce.js';

const route = { distanceFt: 412.4, accessibility_notes: ['Paths are provisional.'] };

describe('routeAnnouncement', () => {
  it('is empty without a route', () => {
    expect(routeAnnouncement(null, 'A', 'B')).toBe('');
  });

  it('says when a route is step-free', () => {
    expect(routeAnnouncement({ ...route, usedStairs: false }, 'Carnegie', 'Lally'))
      .toBe('Route found from Carnegie to Lally. Step-free route. 412 feet. Paths are provisional.');
  });

  it('says when a route includes stairs', () => {
    expect(routeAnnouncement({ ...route, usedStairs: true }, 'Carnegie', 'Lally'))
      .toContain('Includes stairs.');
  });

  it('claims nothing about stairs when the server does not say', () => {
    expect(routeAnnouncement(route, 'Carnegie', 'Lally'))
      .toBe('Route found from Carnegie to Lally. 412 feet. Paths are provisional.');
  });
});
