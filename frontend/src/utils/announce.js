// The sentence read to screen-reader users when a route is found. Whether
// the route has stairs comes right after the endpoints: for the people this
// app is for, it is the first thing that decides if the route is usable.
export function routeAnnouncement(route, startName, endName) {
  if (!route) return '';
  const stairs = route.usedStairs === true
    ? 'Includes stairs.'
    : route.usedStairs === false ? 'Step-free route.' : '';
  return [
    `Route found from ${startName} to ${endName}.`,
    stairs,
    `${Math.round(route.distanceFt)} feet.`,
    ...(route.accessibility_notes ?? []),
  ].filter(Boolean).join(' ');
}
