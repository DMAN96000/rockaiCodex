# c07 Floating Inspectors (family 2: Pop-out workspaces)

**One line:** Click anything and it opens in a movable, pinnable inspector window; pin two to compare, or snap them to half the screen.

## The idea
The dashboard is a calm base layer (module cards on a soft wallpaper); detail lives in **floating inspector windows** you drag around. Opening an inspector is how you "look closer" at a file, a check, a hunk, a skill, the model, a step, the older run, a decision.

## Primary interaction
- Click any item (a file row, a test row, a step, a skill chip, the model chip, the older run, a decision) and an inspector opens next to it. Inspectors are draggable by the title bar (`ctx.drag`), resizable (CSS `resize: both` on the window), and come to the front when clicked.
- **Preview behaviour:** an unpinned inspector is replaced by the next click, like a preview tab, so you do not litter the screen. The **pin** button keeps one; the next click opens a second. Maximum four; opening a fifth closes the oldest unpinned.
- **Snap:** dragging a window to the left or right edge shows a translucent snap guide and releases as an exact half-width window. Two snapped windows give a side-by-side compare.
- `Esc` closes the front unpinned window. A taskbar at the bottom lists open inspectors (click to focus) and holds launchers for Chat, Model, Skills, Evidence.
- Evidence: `[data-rf-open="evidence"]` opens the evidence inspector (`data-rf="evidence-view"`).

## Where the seven modules live
Base layer: Project brief card, Active run card (status, steps, clock), Decision card with options. Model chip and skill chips sit in a floating "palette" bar top left. Chat is a launcher in the taskbar; its inspector is a small thread window (closed by default).

## Visual identity
Frosted glass desk. A soft dusk wallpaper gradient from `#6f86d6` to `#c9a7e8` to `#f2b5a0`, windows as translucent white panels (`backdrop-filter: blur(18px)`) with 14px radius and a thin inner highlight, window traffic dots in the title bar. Text deep slate `#1c2340`. Type: `-apple-system, "SF Pro Text", "Segoe UI", Inter, sans-serif`. Make sure contrast stays at 4.5:1 or better on glass (use enough white opacity).

## Avoid
Do not let windows leave the frame; clamp. Pointer maths via `ctx.drag` / `ctx.point`.
