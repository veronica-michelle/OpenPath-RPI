import { describe, expect, it } from 'vitest';
import { describeSteps } from './navigation.js';

describe('describeSteps', () => {
  it('returns no steps for a missing list', () => {
    expect(describeSteps(undefined, 'Lally Hall')).toEqual([]);
  });

  it('measures each step from the one before it', () => {
    const steps = describeSteps([
      { type: 'turn', direction: 'left', magnitude: null, atDistance: 120 },
      { type: 'turn', direction: 'right', magnitude: 'slight', atDistance: 300 },
      { type: 'arrive', atDistance: 450 },
    ], 'Lally Hall');
    expect(steps.map((step) => step.action)).toEqual(['turn left', 'turn slight right', 'arrive at Lally Hall']);
    expect(steps.map((step) => step.legFt)).toEqual([120, 180, 150]);
  });

  it('names a generic destination when none is known', () => {
    expect(describeSteps([{ type: 'arrive', atDistance: 10 }])[0].action).toBe('arrive at the destination');
  });
});
