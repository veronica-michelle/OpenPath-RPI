// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import EntrancePicker from './EntrancePicker.jsx';

afterEach(cleanup);

const entrances = [
  { id: 'west', label: 'West', accessible: true },
  { id: 'east', label: 'East', accessible: false },
  { id: 'north', label: 'North', accessible: null },
];

describe('EntrancePicker', () => {
  it('renders nothing when there are no entrances', () => {
    const { container } = render(
      <EntrancePicker label="Start entrance" entrances={undefined} selectedId={null} onChange={vi.fn()} />,
    );
    expect(container.firstChild).toBeNull();
  });

  it('renders nothing when there is only one entrance to choose from', () => {
    const { container } = render(
      <EntrancePicker label="Start entrance" entrances={[entrances[0]]} selectedId={null} onChange={vi.fn()} />,
    );
    expect(container.firstChild).toBeNull();
  });

  it('shows one chip per entrance once there are at least two', () => {
    render(
      <EntrancePicker label="Start entrance" entrances={entrances} selectedId={null} onChange={vi.fn()} />,
    );
    expect(screen.getByText('Start entrance')).not.toBeNull();
    expect(screen.getAllByRole('button')).toHaveLength(3);
  });

  it('labels an accessible entrance accordingly', () => {
    render(
      <EntrancePicker label="Start entrance" entrances={entrances} selectedId={null} onChange={vi.fn()} />,
    );
    expect(screen.getByRole('button', { name: /West entrance, marked wheelchair accessible/ })).not.toBeNull();
  });

  it('labels an inaccessible entrance accordingly', () => {
    render(
      <EntrancePicker label="Start entrance" entrances={entrances} selectedId={null} onChange={vi.fn()} />,
    );
    expect(
      screen.getByRole('button', { name: /East entrance, marked not wheelchair accessible/ }),
    ).not.toBeNull();
  });

  it('labels an entrance with unknown accessibility as unverified', () => {
    render(
      <EntrancePicker label="Start entrance" entrances={entrances} selectedId={null} onChange={vi.fn()} />,
    );
    expect(
      screen.getByRole('button', { name: /North entrance, accessibility not verified/ }),
    ).not.toBeNull();
  });

  it('marks only the selected entrance as pressed', () => {
    render(
      <EntrancePicker label="Start entrance" entrances={entrances} selectedId="east" onChange={vi.fn()} />,
    );
    expect(screen.getByRole('button', { name: /West/ }).getAttribute('aria-pressed')).toBe('false');
    expect(screen.getByRole('button', { name: /East/ }).getAttribute('aria-pressed')).toBe('true');
  });

  it('reports the chosen entrance id when a chip is clicked', () => {
    const onChange = vi.fn();
    render(
      <EntrancePicker label="Start entrance" entrances={entrances} selectedId={null} onChange={onChange} />,
    );
    fireEvent.click(screen.getByRole('button', { name: /North/ }));
    expect(onChange).toHaveBeenCalledWith('north');
  });
});
