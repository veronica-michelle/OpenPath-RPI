The /tests directory is for testing and accessibility documentation.

Accessibility.txt serves to give direct guidelines to ensure the website fits
WCAG guidelines in accessibility to the physically and visually impaired. This
includes navigation using keyboard commands such as TAB and SHIFT + TAB(functions
as a backwards TAB), visual discernment between items and buttons for people with
visual impairments(e.g. color-blind), and, ideally, a site navigable via screen
reader(we never got this to work, but there are guidelines available for future
designers).

ConceptualGraph.jpg visualizes the data in CGLocations and CGPaths.json, and
AdvConceptualGraph.jpg visualizes the data in AdvCGLocations and AdvCGPaths.json.
Lines represent paths between locations named after letters, with their respective
lengths and features. These hypothetical pathways serve as the basis for black-box
testing, as outlined in ConceptualTests.txt

ReviewLog.txt serves as a way to write down advice for fellow teammates to follow,
by advising certain changes when they deviate from the accessibility rules, or when
a potential function to assist comes to mind. Ideally, a team has strong communication
in every meeting, but having a written assessment can help prepare for discussion and
serve as a reminder.

Advice for future testing and accessibility members:
Find the hardest working members of each team, and keep an open discussion with them
as often as possible. That way, you can always have up to date knowledge on what systems
are currently in use, what has changed, and provide them with a perspective on what can
be added. Make sure that the front end listens to the color advice you give, as people
are often working on their own parts. Regarding pathfinding, as of the end of the Fall
2026 semester, the traversal algorithm is the A* search algorithm, which ideally relies
on coordinates to facilitate direct paths quicker than the standard dijkstra's algorithm.
Keep this in mind when deciding what is a valid test to offer up.
As of right now, the goal is to facilitate integration of the pathfinding algorithm with
the backend, so be prepared to ensure effective communication between those two groups.
As another note, the light/dark mode toggle is not aligned with the compass, making it
stick out on the UI. Fixing this would be very helpful to the aesthetic appeal of the
website.

If more issues appear with the pathfinding, I would recommend testing whether Nodes(id:
"N###" in locations) are acting the same as locations. Nodes are meant to represent
locations on the map that aren't named buildings, such as a sidewalk or intersection.
They should be the bulk of the pathfinding system, and a large amount of them with even
more paths between them would be needed to create the appearance of a curve on the
frontend display. It is important that situations such as a 4-way intersection work
properly, and can direct people to locations on any side of the intersection. Create 
more tests taking advantage of the fact that nodes can branch out in multiple ways. We
also haven't yet incorporated door buttons into the testing data, and presumably the
pathfinding, so discuss with the team on whether automated door buttons is a worthwhile
investment.

For the frontend, we have an issue with the map's color pallete where nobody can
identify how to change the colors of the underlying leaflet map that the website uses.
If anybody on the frontend has leaflet experience, get them on the job *immediately*.
In the meantime, I will log what I can gather. 
Key: --Variable: purpose
--map-accent: Title, compass N, start location dot, about page link, highlighted path
--pin-idle: Color of the pin used in frontend/favicon.svg
--pin-start: dot next to the start location input
--ink-dim: location marker names, avoid stairs button(off), swap button(off), zoom buttons
--label-halo: The outline of the names attached to each location marker