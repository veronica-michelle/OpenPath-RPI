import { describe, expect, it } from 'vitest';
import { currentInstruction } from './navigation.js';

const steps = [
  { type: 'turn', direction: 'left', atDistance: 50 },
  { type: 'turn', direction: 'right', atDistance: 150 },
  { type: 'arrive', atDistance: 200 },
];

describe('currentInstruction', () => {
  it('returns null when there are no steps', () => {
    expect(currentInstruction([], 0)).toBeNull();
  });

  it('picks the first step not yet reached and reports remaining distance', () => {
    const instruction = currentInstruction(steps, 20);
    expect(instruction.direction).toBe('left');
    expect(instruction.remaining).toBe(30);
  });

  it('skips a step once traveled distance passes it', () => {
    const instruction = currentInstruction(steps, 60);
    expect(instruction.direction).toBe('right');
    expect(instruction.remaining).toBe(90);
  });

  it('falls back to the last step once every step has been passed', () => {
    const instruction = currentInstruction(steps, 500);
    expect(instruction.type).toBe('arrive');
    expect(instruction.remaining).toBe(0);
  });

  it('moves on to the next step once traveled distance reaches the current one exactly', () => {
    const instruction = currentInstruction(steps, 150);
    expect(instruction.type).toBe('arrive');
  });
});
