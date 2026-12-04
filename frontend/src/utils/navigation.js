// Selects the next server-provided maneuver for the current route progress.
// Progress is UI state; the maneuver sequence is returned by the route API.
export function currentInstruction(steps, traveledDistance) {
  if (!steps.length) return null;
  const next = steps.find((step) => step.atDistance > traveledDistance + 0.01) ?? steps[steps.length - 1];
  return { ...next, remaining: Math.max(0, next.atDistance - traveledDistance) };
}

// Turns the server's maneuver list into written steps. Each step's distance
// is measured from the step before it, not from the start: "after 120 ft"
// should mean the next 120 ft of walking, the way people read directions.
export function describeSteps(maneuvers, destinationName) {
  let previous = 0;
  return (maneuvers ?? []).map((step) => {
    const legFt = Math.max(0, step.atDistance - previous);
    previous = step.atDistance;
    if (step.type === 'arrive') {
      return { action: `arrive at ${destinationName ?? 'the destination'}`, legFt };
    }
    const magnitude = step.magnitude ? `${step.magnitude} ` : '';
    return { action: `turn ${magnitude}${step.direction}`, legFt };
  });
}
