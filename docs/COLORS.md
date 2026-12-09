# Frontend Colors Guide:

**Description:** A brief overview of the color variables present within the frontend app, and their roles.

Edit the shared colors in [`frontend/src/index.css`](../frontend/src/index.css). The `:root` block sets the light theme. The `:root[data-theme='dark']` block overrides those values in dark mode. If a variable has no override, both themes use the value from `:root`.

| Color Variable | Purpose |
| --- | --- |
| `--map-accent` | Active route line, GPS marker, start pin, and UI highlights |
| `--map-accent-soft` | Tinted backgrounds for selected controls |
| `--map-ground` | Map background visible while tiles load |
| `--map-path-stairs` | Dotted stair paths |
| `--pin-idle`, `--pin-transit`, `--pin-start`, `--pin-end` | Default, transit, start, and destination pins |
| `--ink`, `--ink-dim`, `--ink-faint`, `--panel-bg` | Text shades and panel background |

## Picking a color

- Try colors in your web browser’s DevTools, then copy the chosen value into `index.css`. Hex works for solid colors, and `rgba()` lets you set opacity. In `oklch()`, the three values control lightness, chroma (color intensity), and hue.
- Check both light and themes. Make sure text is readable against its background and the route and pins stand out against the map tiles. See **Part 6 of Ease of information access** in [Accessibility.txt](../tests/Accessibility.txt)
- When changing `--map-accent`, update `--map-accent-soft` to match. The start pin follows the accent unless you give `--pin-start` its own value.

## Leaflet tiles and overlays

Buildings, roads, and water are drawn into OpenStreetMap tile images. To change their palette, use a different tile style or source in the `TileLayer` in [`BoardMap.jsx`](../frontend/src/components/BoardMap.jsx). The `.leaflet-tile-pane` rule in `index.css` applies a filter to the entire tile layer in dark mode.

`BoardMap.jsx` also sets a few overlay colors directly, including the white outline around the active route.
