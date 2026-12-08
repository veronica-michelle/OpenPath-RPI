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