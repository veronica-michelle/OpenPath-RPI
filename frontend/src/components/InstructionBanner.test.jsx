// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import InstructionBanner from './InstructionBanner.jsx';

afterEach(cleanup);

describe('InstructionBanner', () => {
  it('renders nothing without an instruction', () => {
    const { container } = render(<InstructionBanner instruction={null} destinationName="Lab" />);
    expect(container.firstChild).toBeNull();
  });

  it('tells the user to return to the route when off-route', () => {
    render(<InstructionBanner instruction={{ type: 'off-route' }} destinationName="Lab" />);
    expect(screen.getByText('You are away from the route')).not.toBeNull();
    expect(screen.getByText('Return to the highlighted path to continue.')).not.toBeNull();
  });

  it('shows the distance to a far-away turn with its magnitude', () => {
    render(
      <InstructionBanner
        instruction={{ type: 'turn', direction: 'left', magnitude: 'sharp', remaining: 120 }}
        destinationName="Lab"
      />,
    );
    expect(screen.getAllByText('Turn sharp left')).toHaveLength(2);
    expect(screen.getByText('In 120 ft')).not.toBeNull();
  });

  it('drops the distance and urges an immediate turn once close', () => {
    render(
      <InstructionBanner
        instruction={{ type: 'turn', direction: 'right', magnitude: 'slight', remaining: 5 }}
        destinationName="Lab"
      />,
    );
    expect(screen.getByText('Turn slight right now')).not.toBeNull();
    expect(screen.queryByText(/^In /)).toBeNull();
  });

  it('shows the destination and distance when arrival is still far off', () => {
    render(
      <InstructionBanner instruction={{ type: 'arrive', remaining: 100 }} destinationName="Lab" />,
    );
    expect(screen.getAllByText('Arrive at Lab')).toHaveLength(2);
    expect(screen.getByText('100 ft')).not.toBeNull();
  });

  it('announces arrival once close enough, without a distance', () => {
    render(
      <InstructionBanner instruction={{ type: 'arrive', remaining: 10 }} destinationName="Lab" />,
    );
    expect(screen.getByText('You have arrived')).not.toBeNull();
    expect(screen.queryByText('10 ft')).toBeNull();
  });
});
