# 0927 – Keep open: place many things without opening the window again

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start (0836g is in since 0.2.705). Beside you 0883m fills the vehicle window (`ui_vehicles.py`): the placing and the window's staying are yours · **Branch:** the session's
**Started by:** owner, 28 Dec 2026: "when placing from the menu a user should be able to select to keep the menu open that way a user can quickly place multiple vehicle without needing to reopen the menu constantly, this is also
for other menus that a user use to place items from."
**Area:** `blender/ops_vehicles.py`, `ops_parts.py`, `ops_asset_picker.py` and the other windows things are placed from; one small shared module; tests, tour, PC check, guide

## Goal

A tick **Keep open** on every window that things are placed from. With it on, the user places one thing after another and picks the next one without opening the window again.

## Background

- Today the parts library closes its window when a part is picked, as it lies over the 3D view (`ops_parts.start_from_window`), and the part hangs on the mouse. The vehicle window (0836g) and the Assets window work much the same.
- Read 0836g's report ("For the lead – the owner's wish") and `tasks/0836/PAGE.md`, `tasks/layout/0859b.md`.

## What it does

1. **First a list** of every window or panel list that places something in the view (vehicles, parts library with own parts, Assets window: props, people, plants; lifting gear, fittings, screens, signs …), in the report: which get
   the tick, which do not and why.
2. **One way for all:** tick off (as today) = one thing, done. Tick on = after the click the same thing hangs on the mouse again; the window stays, beside the view and not over the place where he clicks; another picture in it changes what
   hangs on the mouse. Esc or a right-click ends the placing; a second Esc closes the window. The bar at the bottom says so.
3. **Vehicles:** with Random on, each next one is another one (locks stay).
4. The choice is remembered per user, one for all windows. Client view: as today.
5. Every thing placed is one undo step; Ctrl+Z while placing takes the last one back and the placing goes on.
6. When Blender cannot keep a window open beside a running placement, say so early and take the nearest that feels the same: a small strip in the view with the last picks and "More…". Real app first, before the rest is built.

## Done when

- [x] Ten vehicles, ten parts and ten props placed in the real app with one opening of the window each; ten undo steps each
- [x] Beside 25,000 objects the next thing hangs on the mouse within 0.3 s when its shape is already made (measured)
- [x] A short clip for the owner's OK, then "WAITING FOR YOU:"
- [ ] One green `[full run]`, `changes/0927.md`, report, queued after his OK

---

## Report (filled in by the chat that did the task)

**State:** built, branch `claude/inspiring-euler-8pvms5`, clip sent to the owner (28 Dec); **not queued: waits for his OK.** Model: Opus · Medium – right.

### 1. Everything that places something

| Window or panel | Keep open | Why |
| --- | --- | --- |
| Vehicles: Add vehicle… | yes, with "Each next one at random" | |
| Assets window: Parts (My own too) and Props | yes | |
| Parts library (the strip in 2 Structure) | yes | |
| Props for scale | yes | with the tick on a prop hangs on the mouse; off = beside the machine, as before |
| People: Add person | yes | from the panel, no window to keep |
| Ready-made screens and signs | yes | from the panel |
| Logos & stickers: Add decal… | yes | from the panel |
| Vehicles: Many at once… | no | puts a whole row down by itself |
| Lifting: the crane from its window | no | one crane per lift, made and rigged while it is placed |
| Lifting gear (slings, shackles, spreaders) | no | chosen for a load, not clicked into the view |
| Screen on a face, labels, lamps, welds | no | each belongs to one part and gets its own film, words or settings next |
| Plants, rocks | no | painted: they go on by themselves |
| Walls, doors, yards, roads, car parks, workshop cranes (Surroundings maker) | no | drawn in the maker's own window, which stays open already |
| Heavy transporter, ship, a model from another project | no | put there without a click |
| Environments, 360° photos, materials | no | not placed |
| Hoses, cables, drag chains | no | drawn with several clicks |

### 2. What it does

As the brief says. The window can stay open beside a running placement (tried in the real app first), so the strip in the view was not needed.
New: `blender/keep_open.py`, `prop_hold.py`, `ui_keep_open.py`; notes in `tasks/layout/0927.md`. In `ui_vehicles.py` only the two ticks were added (0883m).
Different from the brief: with more than 3,000 objects the click only notes the thing; it is drawn at its place and written when the mouse rests
for a second, on Esc, when the mouse leaves the view, or when more than 12 wait. Each still has its own undo step.

### 3. Tested and measured (4-core web machine, software drawing; not on Windows, not on the owner's PC)

- `tools/ui_test_keep_open.py`, real app, 41 of 41: ten vehicles, ten parts, ten props with one opening each, ten undo steps each; Ctrl+Z and
  Ctrl+Shift+Z while placing; another picture; locks with Random; Esc, Esc; people, screens, stickers; the waiting way; the tick off; Client view.
- **Beside 25,000 objects, click to the next one on the mouse** (`tools/measure_keep_open.py`, six clicks each): vehicle 0.02 – 0.03 s, part 0.03 – 0.05 s,
  prop 0.01 – 0.22 s (goal 0.3 s). In one run a prop took 0.33 s the first time. Before the waiting way: 2.9 – 4.7 s.
- **What it costs instead:** writing them takes about 2.3 – 3.1 s each once the mouse rests (six: 14 – 18.5 s), and the app is busy meanwhile. 1.6 – 1.9 s of
  that is Blender's own work for every new object.
- A bolt held over a detailed vehicle beside 25,000 objects: 0.8 – 1.1 s per new vehicle (not Keep open's: the parts library reads its faces).
  A part on a shaft or in a hole does not wait: it goes in at once and takes 3 – 5 s there.
- The Assets window's own test found a fault of mine (a library prop could not be used); fixed, 52 of 52 after that.

### 4. Open

- **Windows only:** the window moving beside the view (`keep_open._aside`, with the existing `winplace`) cannot run here; its sum has a unit test. In the
  clip the window was put beside the view by the recording. The owner's PC has to show it.

### 5. Runs

- **First `[full run]`: red.** Mine, all fixed: the tour stop had no saved scene; four recorded lists (tour, PC check, functions, saved fields) were
  not written again; my real-app test was made for a 1800 x 1300 screen and clicked beside the view on GitHub's taller one (it now has its own
  screen in `tools/ci_real_app.py`), and being cut off it left the tick on for the parts test after it. Not from a file of mine:
  `test_site_thor_loop_8.py` ran out of time (12.9 min on GitHub; 4.9 min here, passed).
- **Second `[full run]`: green** (run 52402744710, commit 13a37b86). "Test suite 82" (tour sets of others) first stopped at its 15 min on a slow runner; that job
  alone was run again, 13 min, green. The slow step, building the tour projects, takes 91 s here with this task and 109 s on `main`.
- **For the lead:** suite 82 is close to its limit (planned 7.9 min, took 13). The real-app test `move` fails one check on the web machine ("Blender's move after Stop"), the same on `main` without this task.
- Subagents: none.
