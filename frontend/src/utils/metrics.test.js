import { describe, expect, it } from 'vitest';
import { formatDistance, formatMinutes } from './metrics.js';

describe('formatDistance', () => {
  it('shows short distances rounded to the nearest foot', () => {
    expect(formatDistance(142.6)).toBe('143 ft');
  });

  it('switches to miles right at the 500 ft cutoff', () => {
    expect(formatDistance(500)).toBe('500 ft');
    expect(formatDistance(501)).toBe('0.09 mi');
  });

  it('formats long distances in miles to two decimal places', () => {
    expect(formatDistance(10560)).toBe('2.00 mi');
  });
});

describe('formatMinutes', () => {
  it('appends the minutes unit', () => {
    expect(formatMinutes(7)).toBe('7 min');
  });

  it('does not round or otherwise transform the value', () => {
    expect(formatMinutes(1)).toBe('1 min');
  });
});
