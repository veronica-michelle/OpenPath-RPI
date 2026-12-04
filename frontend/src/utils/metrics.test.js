import { describe, it, expect } from 'vitest';
import { formatDistance, formatMinutes } from './metrics.js';

describe('formatDistance in feet', () => {
  it('shows short distances in feet', () => {
    expect(formatDistance(120)).toBe('120 ft');
  });

  it('shows zero as 0 ft', () => {
    expect(formatDistance(0)).toBe('0 ft');
  });

  it('rounds to a whole number of feet', () => {
    expect(formatDistance(120.4)).toBe('120 ft');
    expect(formatDistance(120.6)).toBe('121 ft');
  });

  it('still uses feet at 500', () => {
    expect(formatDistance(500)).toBe('500 ft');
  });
});

describe('formatDistance in miles', () => {
  it('switches to miles at 501 ft', () => {
    expect(formatDistance(501)).toBe('0.09 mi');
  });

  it('shows two decimal places', () => {
    expect(formatDistance(1000)).toBe('0.19 mi');
  });

  it('converts exact miles correctly', () => {
    expect(formatDistance(2640)).toBe('0.50 mi');
    expect(formatDistance(5280)).toBe('1.00 mi');
    expect(formatDistance(7920)).toBe('1.50 mi');
  });
});

describe('formatDistance boundary quirks (current behavior)', () => {
  it('shows 500.5 ft as 501 ft, because the check happens before rounding', () => {
    expect(formatDistance(500.5)).toBe('501 ft');
  });

  it('shows 501 ft as miles, so the label jumps from feet to miles', () => {
    expect(formatDistance(501)).toBe('0.09 mi');
  });

  it('shows NaN for a missing distance', () => {
    // Current behavior. A route with no distance would show "NaN mi" in the UI.
    expect(formatDistance(undefined)).toBe('NaN mi');
  });
});

describe('formatMinutes', () => {
  it('formats minutes', () => {
    expect(formatMinutes(7)).toBe('7 min');
  });

  it('does not pluralize', () => {
    expect(formatMinutes(1)).toBe('1 min');
  });
});