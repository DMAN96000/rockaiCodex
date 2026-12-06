# c03 Zoom Map (family 1: Expandable workspaces)

**One line:** The modules are islands on a map; click one and the camera glides in, revealing more detail while neighbours stay visible at the edges.

## The idea
Semantic zoom. At rest you see the whole archipelago with a **summary level of detail** on each island (name plus one key fact in large type, so it stays legible when the world is scaled down). Click an island and the **camera travels** to it: the world transforms (translate and scale, animated), the island switches to its **detail level of detail** (full content), and the neighbouring islands remain visible as dimmed shapes around the edges because the world is larger than the frame.

## Primary interaction
- Click an island: camera glides to it (about 450 ms ease). Detail content appears (cross-fade LOD).
- Click a dimmed neighbour at the edge: the camera **travels** along to it without going back to the overview.
- Return: `Esc`, the Zoom out button, a click on the minimap, or a click on empty sea. Mouse wheel scrolling down zooms out to the overview.
- A **minimap** (bottom right) shows the world and the current viewport rectangle; click it to travel.

## Layout of the world
World about 3000x1900 CSS px, overview scale about 0.46 (fit). Islands (organic rounded shapes via `border-radius`, soft pale fill, thin coastline) arranged like a map: Project large left, Active run centre (a route line with seven harbours for the steps), Evidence right, Decisions lower right with a flag, Model and Skills upper left as a small archipelago (skills are tiny islets with monograms, each clickable), Chat a buoy at the lower left that opens a small floating panel (closed by default). Sea has faint contour lines (inline SVG).
Island detail content is built for a fixed box in world coordinates (for example 900x560) so that at the zoom scale (about 1.2 to 1.4) it fills most of the frame at a comfortable 14px text.

## HUD (not part of the world, always visible, unscaled)
Top bar: project, status chip, step, clock, model chip, a **"Needs you"** decision button that travels to the Decisions island. Hooks must be visible at load at the overview scale: summaries in the world must be large enough that effective on-screen text is 11px or more.

## Visual identity
Cartography. Pale sea-blue paper `#dcebef`, islands in pale sage `#e4eedf`, ochre `#e8d9b0` and dusty rose `#ecd3d0`, with ink-navy `#1d2f44` text and coral `#e0614f` pins. Place names in italic serif (`Charter, "Iowan Old Style", Georgia, serif`); small facts in `"Avenir Next", Inter, sans-serif`. Compass rose motif near the model chip.

## Avoid
No columns or accordions. The camera and levels of detail are the concept. Use `ctx.point` for any pointer maths; the world is transformed.
