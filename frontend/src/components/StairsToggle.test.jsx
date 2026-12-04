// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import StairsToggle from './StairsToggle.jsx';

afterEach(cleanup);

describe('StairsToggle', () => {
  it('reports itself as unchecked and off when not active', () => {
    render(<StairsToggle checked={false} onChange={vi.fn()} />);
    const toggle = screen.getByRole('switch', { name: 'Avoid stairs' });
    expect(toggle.getAttribute('aria-checked')).toBe('false');
    expect(toggle.className).not.toMatch(/is-active/);
  });

  it('reports itself as checked and active when on', () => {
    render(<StairsToggle checked onChange={vi.fn()} />);
    const toggle = screen.getByRole('switch', { name: 'Avoid stairs' });
    expect(toggle.getAttribute('aria-checked')).toBe('true');
    expect(toggle.className).toMatch(/is-active/);
  });

  it('flips the opposite value when clicked', () => {
    const onChange = vi.fn();
    render(<StairsToggle checked={false} onChange={onChange} />);
    fireEvent.click(screen.getByRole('switch', { name: 'Avoid stairs' }));
    expect(onChange).toHaveBeenCalledWith(true);
  });

  it('flips back off when already checked', () => {
    const onChange = vi.fn();
    render(<StairsToggle checked onChange={onChange} />);
    fireEvent.click(screen.getByRole('switch', { name: 'Avoid stairs' }));
    expect(onChange).toHaveBeenCalledWith(false);
  });
});
