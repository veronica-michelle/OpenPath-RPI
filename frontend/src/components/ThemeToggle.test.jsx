// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import ThemeToggle from './ThemeToggle.jsx';

afterEach(cleanup);

describe('ThemeToggle', () => {
  it('describes itself as off and not pressed in light mode', () => {
    render(<ThemeToggle theme="light" onToggle={vi.fn()} />);
    const toggle = screen.getByRole('button', { name: 'Dark mode: off' });
    expect(toggle.getAttribute('aria-pressed')).toBe('false');
    expect(screen.getByText('☀')).not.toBeNull();
  });

  it('describes itself as on and pressed in dark mode', () => {
    render(<ThemeToggle theme="dark" onToggle={vi.fn()} />);
    const toggle = screen.getByRole('button', { name: 'Dark mode: on' });
    expect(toggle.getAttribute('aria-pressed')).toBe('true');
    expect(screen.getByText('☾')).not.toBeNull();
  });

  it('calls onToggle when clicked', () => {
    const onToggle = vi.fn();
    render(<ThemeToggle theme="light" onToggle={onToggle} />);
    fireEvent.click(screen.getByRole('button', { name: 'Dark mode: off' }));
    expect(onToggle).toHaveBeenCalledTimes(1);
  });
});
