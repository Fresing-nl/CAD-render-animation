# 0797 – Drag anything over the ground: it finds its height, and its angle if you want

**Who:** worker · **Model:** Opus · effort High (new geometry on the owner's saved places) · **Status:** done (22 Dec) · **Branch:** `claude/inspiring-fermat-2r88bf`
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

## Design (22 Dec 2026)

**Files:** `core/ground_place.py` (the sums: a thing's underside, standing it upright or leaning, wheels or not – no
Blender), `core/ground_catch.py` (what it catches on, typed numbers: 0756's rules for any outline; 0630b has its own
`core/site_move.py` for buildings), `blender/ground_drag.py` (what moves, the ground under it, one drag, what a thing keeps), `blender/
ops_ground_drag.py` (mouse, keys, drawing, the quiet look at the ground). Shared files only get additions: `props.py`
(`FRPlaceSettings.ground_height`, no stored value), `ui_place.py`, `context_menu.py`, `reimport.py`, `queue.busy_job`.

**The gesture and why.** Select the thing, press on it, drag, let go. The key is a click-drag without Shift, Ctrl or Alt
in the select tools' own keymaps (the way the Exploded views window's drag works since 0600). It never fights with
- *selecting*: a click still selects (a drag starts only after the mouse moved); a drag that starts on empty ground, on
  anything not selected, on a single part of a locked machine or with Shift / Ctrl is the box select as before;
- *turning the view*: middle mouse and wheel stay the view's, also while something is dragged.
Compared: a handle to take hold of (one more thing in the way, small on a far machine), a key like G (nothing on the
screen says so; G is Blender's move and stays Place's), a button first (slower – kept as the second way: Place and the
right-click menu; the thing then comes to the mouse and a click puts it down).

**Height.** The underside is read once at the grab: the lowest faces under the thing on a grid of fine points and every
small foot's own corner; about 80 of them are used at a mouse step, all of them (thousands) at the release, with the
ground's own corners (a bolt head, a kerb) between them. Rays go down from 1 m above its lowest point: under a roof it
stays under the roof, it climbs a kerb or a platform up to 1 m. When less than half of its feet find ground there, the
face under the mouse counts, then the next one below, then above. Page Up / Page Down takes another level by hand.

**Angle.** Upright: the highest contact decides; the largest gap is said. Following: the highest plane under the points
that still lies on the ground (three contacts or more), the way it faces stays; steeper than 45° or on one line of
contact it stays upright and says so; more than 15° is said in a warning colour. By itself a thing follows the ground
when nearly all its feet are the app's own tracks, round faces about a lying axis that touch the ground, or parts named
wheel / tyre / track / crawler / caster (EN, NL, DE), in at least three places (tracks: two). Unsure = upright. The two
buttons in Place change it; the choice is kept on the thing.

**What it keeps** (one custom property `fr_ground`, JSON, ≤ 1.5 kB): the choice (only when the user made one), the height
above it, the lean, up to 12 contact points and what they stood on. "The ground under it changed" compares those points
in a quiet moment, only for the thing Place shows, never while drawing.

**Real or outline.** Real: ≤ 300 parts in a file of ≤ 8,000 objects with no built animation, hose or cable. Else the
boxes of its 40 biggest parts and its contact points, drawn over the view; the thing follows at the release. The project
changes once, at the release, through Place's own move: joints, cylinders, labels, cameras and hoses come along.

---

## Report

**Chat / date:** Claude Code on the web, 22 Dec 2026 · Opus · effort High (right: the first version passed all its own tests and
an independent tester still found 19 faults, several of them wrong places in a saved project).

**What changed**
- **Drag anything over the ground.** Select a machine, a subassembly or a prop, press on it and drag; let go and it stands on what
  is under it. No button first. A press on anything else still selects, and the middle button still turns the view. The button
  **Drag over the ground** (2 Structure > Place, right-click menu) does it without holding the mouse.
- **Stay upright / Follow the ground**, one click per thing, kept with it. By itself only what has wheels or tracks leans.
- R turns, a number = metres, arrow keys, H = height above the ground, Page Up / Down = the next level, L = upright or leaning, Ctrl =
  no catching, Esc = back. One undo step.
- "The ground under it changed: stand on it again" in Place. Nothing moves by itself.
- A part that is locked offers its whole machine; the workshop's own doors and cranes stay where they belong; a cable to something
  that stays behind is named.
- Files: `core/ground_place.py`, `core/ground_catch.py`, `blender/ground_drag.py`, `blender/ops_ground_drag.py`; one stored property `fr_ground`.
  Tour set "ground_drag" (2 stops), PC-check line `place.ground_drag`, Stress line `stress.ground_drag`, guide section, function entry.

**Pictures** (public test models): `tasks/img/0797-grounds.jpg` – crane, test mill and an IBC tank on terrain (upright and leaning), a
workshop floor, the quay, the ship's deck. Deepest sink 0.1 mm.

**Tested and measured** (web machine, 4 cores, no graphics card)

| | own work per mouse step, middle (worst) |
| --- | --- |
| 11,000-part model, whole | 0.27 ms (0.68) |
| 25,000-object ship, whole | 0.18 ms (0.54) |
| a prop in those files | 0.41 ms (1.2) · 0.68 ms (1.3) |
| crane or mill on terrain | 0.2 – 0.3 ms (2.4) |
| crane or mill on workshop, quay, deck | 0.3 – 3.1 ms (6.7) |
| real app, simulated mouse | 0.87 ms (1.29) |

- **One goal not fully met:** single steps on quay, deck and workshop took up to 6.7 ms (goal < 5); the middle stays under 3.2 ms.
- Taking hold the first time costs 1.5 – 1.7 s on the two big files, 0.1 – 0.25 s after that; letting go 0.7 – 0.8 s. Drawing on the
  owner's PC is not measured: his PC check's line gives it.
- 120 heaps of random sharp blocks: at most 0.7 mm into the ground. A 30 m plate on hills: at most 0.15 mm.
- While the mouse moves about 80 points are looked at, so something narrow under a big flat base is only seen at the release: the
  thing can then come up by that much.

**Independent check** (a Claude subagent that did not write the code; `tests/test_ground_drag_break.py`): 19 faults in 35 failing
tests, all mended. The worst: the buttons took over the ship's motion at sea · a trolley hanging on a selected machine moved twice · an
error during the release left the thing moved · small things under a flat base were swallowed · a long machine on a ramp did not see
its uphill end · ground raised more than 0.5 m was not noticed. It did not try: windows, way covers and mechanisms as
subassemblies, catching, stairs and pits. Making the pictures showed two more, mended too: the words named the quay while the crane stood on
the mill; the workshop's doors could be dragged away.

**GitHub runs:** 2 full runs. The first was red on 2 of 793 tests in one piece (the kept test project had to hold the new choice, the right-click list the new entry) and was replaced anyway: 0630b's branch had its own `core/site_move.py`, so the catching rules moved to a file of their own. The second (commit 2a85482e): green, 15.1 min, 162 jobs. **Sent back by the train on 22 Dec 08:29** (a conflict with `main` in `tests/test_guide_search.py`): `main` merged in, its new rule for the search-word list (0792) kept instead of the number this task had raised, the tour, PC-check and function lists written again with `merge_train.py --settle`; no app code changed by hand. Third full run (commit 0e9f1990): green, 19.5 min, 165 jobs. **Queued with `--as-merged`:** the queue's check named the saved keys `fr_name` and `fr_uid` in `tests/data/compat/fields.json` as lost by a merge. Nothing is lost: at the branch's first merge of `main` (a10237fc) `compat_fields.py --record` added `blender/review_motions.py` to the files that use them (0778's code does, `main`'s list did not have it yet). For the lead: 0792's check reads such an added file name as a loss (`shared_lists.compare`, the key `files`).

**Open points**
- `core/site_move.py` (0630b) and `core/ground_catch.py` hold the same catching rules (~80 lines): put them together once both are merged.
- 0630b's branch and this one both touch `guide_questions.json`, `tour_dump_0585d3.json`, `test_ci_tools.py` and `test_guide_search.py`: whoever
  merges second merges `main` by hand.
- A thing under 0.2 m stays level on a gentle slope with Follow the ground: gaps under 2 mm count as touching.
