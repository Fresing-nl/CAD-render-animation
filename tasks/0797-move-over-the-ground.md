# 0797 – Drag anything over the ground: it finds its height, and its angle if you want

**Who:** worker · **Model:** Opus · effort High (new geometry on the owner's saved places) · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (owner: "I want to be able to move objects around easily in the projects, if I have a background, I can just move an object / machine across the surface and it locates itself over it in height and potentially the angle")
**Area:** new `core/ground_place.py` (no Blender), new `blender/ops_ground_drag.py`; `blender/place.py`, `ops_place.py`, `ui_place.py`; additive: `core/places.py`, functions, tour, PC check, guide
**Not:** buildings in the Outdoor tab (0630b runs; study 0756), driving along a path (0598), floating on the sea (vessel motion), copies in a pattern (0798)
**Independent check:** a Claude subagent tries to break it (it writes the places a project keeps).

## Goal

Take hold of a machine, a sub-assembly, a prop or an imported model, drag it over the background, let go. It stands on what is under it: terrain, workshop floor, quay, a ship's deck, a road, another machine's platform. One tick decides whether it stays upright or leans with the ground.

## Background

- **There is already** (0292): 2 Structure > Place, "Move with the mouse", "Put on the floor" – but the floor is ONE height (`place.floor_z`): no terrain, no deck, no slope. Read the docstring of `blender/place.py` first: Place moves the **CAD place**, joints and axes go along, locked things refuse, a built animation is taken off first. All of that stays.
- `core/terrain.py` answers `height(x, y)`, `normal(x, y)` and where a ray meets the ground.
- **Study 0756** (`tasks/0756/MOVE.md`, prototype `core/site_move.py` on branch `claude/cad-render-animation-0756-c4mk4r`): grab and drag without a button, R turns, it catches on neighbours, Ctrl = no catching, a typed number, Esc, one undo step. Moving the real objects redraws everything (2 – 3 pictures a second on the web machine), an outline 11.7. **Same gesture and words here.** 0630b takes that code for buildings: read its branch (`claude/elegant-turing-57ysd3`) and share, never a second copy.
- A click picks a part (0553's rules); a drag on empty space turns the view.

## Do

1. **What moves:** the top of what is selected (model, prop, or a sub-assembly that is unlocked). An import's locks stay: pointing at a locked part offers its whole machine.
2. **The gesture:** with the thing selected, press on it and drag; also a button **Drag over the ground** in Place and the right-click menu. Find a way that never fights with selecting and turning the view; say which and why.
3. **Height:** rays down from the thing's lowest points onto everything visible that is not itself and does not hang on it. **It rests on its real contact points** (feet, wheels, tracks, a flat base), not on its bounding box: nothing sinks in, nothing floats. Under a roof it stays under the roof: look from the thing's own height first, then further.
4. **Angle – a choice kept per thing:** **Stay upright** (highest contact decides; say how big the largest gap under it is) or **Follow the ground** (leans so that at least three contacts touch, heading kept). A line when it leans more than 15°.
   **Standard (owner, 22 Dec): things on wheels or tracks follow the ground, everything else stays upright.** Say how the app tells (its tracks, wheels it knows, names) and what it does when it is not sure (upright); one click changes it.
5. **Fine work:** R turns, Ctrl = no catching, typed distance, arrow keys in steps, a height offset ("0.2 m above": on blocks or mats).
6. **Stand again:** when the ground changed later (brush, another workshop), nothing moves by itself; Place shows "The ground under it changed: Stand on it again".
7. **Speed:** under 5 ms of our own work per mouse step on the 11,000-part model and on the 25k ship. Small things move for real; big ones as outline or box with the real thing following at the release. Measure where the change lies; the owner's PC decides the final number (a PC-check line).
8. Joints, cylinders, cables, hoses, labels and cameras riding on it come along as with Place today. A cable to something that stays: say so in words.

## Done when

- [ ] a crane, the test mill and a prop dragged over terrain, a workshop floor, the quay and the ship's deck; pictures of each, upright and leaning
- [ ] tests: a flat plate, three feet, four wheels, tracks on a plane, a 20 % slope, a step, an edge; largest gap and deepest sink in mm
- [ ] one undo step; save and reopen; a model update and Build keep the place
- [ ] real-app test with simulated drags; tour stop, PC-check line, guide section with one picture, function entry; tooltips
- [ ] the independent subagent's findings answered
- [ ] full run green, report, queued for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
