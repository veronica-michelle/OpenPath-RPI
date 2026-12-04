// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import ThemeToggle from './ThemeToggle.jsx';

afterEach(cleanup);

describe('ThemeToggle', () => {
  it('says dark mode is off in the light theme', () => {
    render(<ThemeToggle theme="light" onToggle={vi.fn()} />);
    const button = screen.getByRole('button', { name: 'Dark mode: off' });
    expect(button.getAttribute('aria-pressed')).toBe('false');
  });

  it('says dark mode is on in the dark theme', () => {
    render(<ThemeToggle theme="dark" onToggle={vi.fn()} />);
    const button = screen.getByRole('button', { name: 'Dark mode: on' });
    expect(button.getAttribute('aria-pressed')).toBe('true');
  });

  it('calls onToggle once per click', () => {
    const onToggle = vi.fn();
    render(<ThemeToggle theme="light" onToggle={onToggle} />);
    fireEvent.click(screen.getByRole('button'));
    expect(onToggle).toHaveBeenCalledTimes(1);
  });

  it('is a native button, so the keyboard works and it will not submit a form', () => {
    render(<ThemeToggle theme="light" onToggle={vi.fn()} />);
    const button = screen.getByRole('button');
    expect(button.tagName).toBe('BUTTON');
    expect(button.getAttribute('type')).toBe('button');
  });

  it('shows a sun in light mode and a moon in dark mode, hidden from screen readers', () => {
    const { container, rerender } = render(<ThemeToggle theme="light" onToggle={vi.fn()} />);
    const icon = () => container.querySelector('[aria-hidden="true"]');
    expect(icon().textContent).toBe('☀');
    rerender(<ThemeToggle theme="dark" onToggle={vi.fn()} />);
    expect(icon().textContent).toBe('☾');
  });
});