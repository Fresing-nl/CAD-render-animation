# Prep 0553bd – Click pick T2 (the level row) + T4 (big levels fast): design

**Prep session, 10 Dec 2026** (CLAUDE.md section 2, "Prep sessions"). Read: the study 0553 (owner's picks q1–q8, all ★,
7 Dec 15:37 – the table at the top of `tasks/0553-study-click-pick.md`), 0553a's report (0.2.423, what it built and its
"What 0553d must do"), 0585's worked example 1 (P0–P5), the code on `main` (`blender/pick.py`, `core/pick.py`,
`blender/logic.py`, `core/keys.py`, `blender/lock.py` `APP_KEYS`, `blender/quiet.py`, `blender/ui_header.py`,
`blender/ui_top.py`, `blender/settings_store.py`, `blender/hover.py`, `blender/ui.py` 2 Structure).
Prototype: branch **`prep/0553bd-click-pick`** (never merged). Measurements: this folder (`measure_*.py`,
`header_shot.py`, `results.md`).

## 1. What the prep found (numbers in `results.md`)

1. **The per-user store needs no new file.** Since task 0283 every setting of `prefs.FRESING_AP_prefs` is kept over a
   restart in `<config>/fresing_settings.json` by `settings_store.py` (enum kinds included). One EnumProperty
   `pick_level` in `prefs.py` is "with the user, every project, after a restart" (q7) – and the header row can draw it
   with `prop(..., expand=True)`. 0585's P0 suggested a new `fresing_pick.json`; that would need its own read / write /
   timer and a WindowManager property to draw – more code for the same thing. **Changed from 0585 P0: no
   `core/pick_store.py`.** (The prototype proves it: the row draws `prefs.pick_level`, `logic.pick_level` reads it.)
2. **Blender's selection floor is the whole cost of a big level, and it does not depend on how many objects are
   selected.** Stress topside (11,542 objects, bpy module, 4 cores): any selection change – one object toggled, only the
   active object changed, even `select_set` to the value it already has – makes the next update cost **87–111 ms**;
   3,699 or 11,540 objects selected cost the same. The app's own `depsgraph_update_post` handlers add nothing (113 vs
   111 ms). With half the parts hidden ("disabled in viewports") it is **55 ms** – it scales with the objects shown,
   ~8–9 µs each (0553a: ~960 ms at 101,782 objects).
3. **The click's own work is small next to it.** With the prototype (kept member lists, selection by difference):
   `pick.click` on stress = part **1.9 ms**, level 1 (3,699 objects) **10 ms**, top (11,540) **38 ms**. A plain
   `select_set` loop over all 11,540 objects is 14 ms; `bpy.ops.object.select_all` is no faster (it pays the update
   inside: 101 ms + 0). `Tree.descendants` for the top = 6 ms (0553a: 270 ms at 100k) – a kept member list makes it 0.
   `bpy.ops.object.select_all(action="DESELECT")` costs ~100 ms (it updates); the loop over the selected 0.7–18 ms.
4. **The undo step of a click** (`fresing.click_pick` has `UNDO`, as Blender's own `view3d.select`): `ed.undo_push`
   in the real app = **50 ms (one object) / 58 ms (3,700 objects)** on stress – also a per-file cost, not per selected
   object. At 100k expect ~0.4–0.5 s (not measured: the 100k ship was not rebuilt in this prep).
5. **So on the 100k ship a click on any level costs ~1.4–1.6 s that is Blender's** (update ~0.96 s + undo ~0.45 s),
   plus the click's own 0.1–0.36 s today. 0553d can take the click's own part to ~0.05–0.15 s (member lists, by
   difference, the box index warmed after a load – 0.85 s on the first click today) and measure the rest on the
   owner's PC. Getting under Blender's floor is only possible by **not changing Blender's selection** for a big level
   (draw it as an overlay, 0476a's drawing piece; the functions that act on "what is selected" ask the app's picked set)
   – a large change; **owner question Q1** below. Recommendation: not now; measure on the PC first (D4).
6. **The header has room on a wide window, not on a narrow one** – pictures in this folder (`header_2560.png`,
   `header_1600.png`: the real app, All functions workspace, the stress model's deepest part picked at level 2). The
   row (Part · Sub · 1 · 2 · 3 · Top) is ~280 px; the breadcrumb of the 7-deep chain ~1,200 px. **At 2560 px all 7
   crumbs fit. At 1600 px** the prototype folds one crumb into "…" (`core/pick.crumbs`: the top, the picked crumb and
   the last two stay) **and the last crumb – the part itself – is still cut off** at the header's right edge: the
   width guess (7 px a character + the header's own buttons 620 px) is too small, because each crumb is a button with
   padding and Blender spreads the row's buttons over the free room. The real task measures the text with `blf` at the
   UI scale (+ ~20 px a button) instead of guessing, and folds until it fits. A header that still overflows scrolls
   (Ctrl+wheel), Blender's own behaviour.

## 2. Files and owners

| File | 0553b (T2) | 0553d (T4) | Shared? |
| --- | --- | --- | --- |
| `core/pick.py` | **adds** `ROW`, `DEFAULT_ID`, `level_of_id`, `id_of_depth`, `step`, `crumbs` (prototype has them) | – | 0553a's; additive |
| `blender/pick.py` | **adds** `picked_depth`, `set_row`, `pick_depth`, operators `fresing.pick_step`, `fresing.pick_crumb` | **changes** `members` (→ `tree.members`) and `select_level` (by difference; no `context.selected_objects` per click: the last click's set kept in `_SEL`) | **both** – see split §4 |
| new `blender/pick_header.py` | the row + breadcrumb (appended to `VIEW3D_HT_header`) | – | own |
| `blender/logic.py` | `pick_level` reads `prefs.pick_level` (3 lines) | `Tree.members` (kept per node with the Tree) | **both**, different functions |
| `blender/prefs.py` | `pick_level` EnumProperty (one block, additive) | – | shared (0525 runs in Settings) |
| `blender/lock.py` | `APP_KEYS` + 2 rows (Page Up / Down); `ALLOWED` + `fresing.pick_step`, `fresing.pick_crumb` | – | shared – additive lines |
| `core/keys.py` | `OWN` + `pick_up`, `pick_down` | – | shared – additive |
| `blender/ui.py` | 2 Structure's "Click selects" row out (q8) + its label; a hint "Pick level: in the header" | – | shared (edit, not add → full run) |
| `blender/props.py` | `pick_mode` stays as a dead field (before the baseline: may go – lead's call, see Q3) | – | shared |
| `blender/hover.py` | – | the box index (`box_index`) built in idle time after a load, own load handler (not `handlers.py`) | 0561 done; free |
| `pccheck/heavy.py` / `pccheck/stress.py` | – | Heavy / Stress line: a click at level 1 and top, ms split (work / update / undo) – the owner's PC numbers | shared – additive |
| `pccheck/checks.py` | `app.click_pick` reads the row (not `pick_mode`); a new line `app.pick_row` | – | shared – additive / one edit |
| `blender/tour.py` | stop `pick_row` (crane set) + `click_pick`'s set-up uses the pref | – | shared |
| `core/functions.py` | `structure.click_pick` → `prop=`/panel changes to the header; new `view.pick_row` | – | shared |
| `docs/USER-GUIDE.md` | "What a click picks" (`click-pick`): the row, breadcrumb, Page Up / Down, Fn note | – | shared |
| tests | `tests/test_pick_level_row.py` (pure, from the prototype), `tests/test_click_pick.py` (prefs), real-app `tools/ui_test_click_pick.py` + header + keys | `tests/test_click_pick.py` (member lists, by difference), a speed test with a budget | `test_click_pick.py` both |

## 3. Interfaces

```python
# core/pick.py (no Blender) – T2
ROW = (("PART","Part","part"), ("SUB","Sub","sub"), ("L1","1",1), ("L2","2",2), ("L3","3",3), ("TOP","Top","top"))
DEFAULT_ID = "L1"                                   # q1: starts at 1 = today
level_of_id(ident: str) -> level                    # unknown id -> 1
id_of_depth(depth: int, n: int) -> str              # which row button a pick shows (deeper than 3: SUB if it is the
                                                    #   part's own sub-assembly, else L3)
step(depth: int, n: int, up: bool) -> int           # Page Up / Down; stops at the ends (no wrap)
crumbs(names: list[str], picked: int, width_chars: int, keep_end=2) -> list[(index | -1, text)]

# blender/prefs.py – T2 (kept per user by settings_store, no new file)
pick_level: EnumProperty(items=ROW ids, default="L1")        # fields.json: not a project field (prefs are not saved)

# blender/logic.py
pick_level(scene=None) -> level                     # T2: core.level_of_id(prefs.get().pick_level), 1 without prefs
Tree.members(node) -> list[Object]                  # T4: node + everything under it, kept per node while the Tree is

# blender/pick.py
picked_depth(context) -> (part, chain, depth) | None                       # T2
pick_depth(context, part, chain, depth, follow_row=True)                   # T2: select + the row follows (q3)
FRESING_OT_pick_step(up: bool)    "fresing.pick_step"   Page Up / Page Down # T2
FRESING_OT_pick_crumb(depth: int) "fresing.pick_crumb"  a breadcrumb button # T2
select_level(context, node, part, tree, extend=False, times=None) -> int   # T4 owns its body (same signature)
```

Keys (T2): two rows in `lock.APP_KEYS` – `("Object Mode", "EMPTY", "PAGE_UP", {}, "fresing.pick_step", {"up": True})`
and `PAGE_DOWN` / `{"up": False}` – and `core/keys.OWN["pick_up"|"pick_down"]` so Settings > Keys can change them (the
keys note in the study: **keep Page Up / Page Down**; the tooltip says "Fn + Up / Down on many compact and laptop
keyboards"). Blender has nothing on plain Page Up / Down in Object Mode (Ctrl+Page Up / Down = workspaces stays).
Client view: the row and the crumbs show; the click selects nothing there (0553a), so Page Up / Down and a crumb only
change the row and Measure's part (`lock.LAST_PICK`) – the real task checks with `lock.ALLOWED`.

## 4. The split (pieces that can run side by side)

0553b and 0553d share `blender/pick.py` and `blender/logic.py`, but different functions. Two ways:

- **Recommended: two tasks as briefed, side by side**, one owner per function: 0553b adds only new functions and the
  `pick_level` body; 0553d changes only `members`, `select_level`'s body and adds `Tree.members`. Whoever merges second
  merges `main` (no overlap in lines). Each ≤ one session.
- 0585's finer cut (P0 / P1 / P2 for T2, P3 / P4 for T4) is possible but buys little here: with no new store file (§1.1)
  P0 is ~60 lines in `core/pick.py` + the prefs block, which the prototype already has. **Cut T2 into P1 (row +
  breadcrumb + store) and P2 (keys + 2 Structure row out) only if the lead wants 4 sessions at once**; P2 then needs
  P1's `pick_depth`.

Order: **0553b ∥ 0553d** now (0553a is merged, 0476a and 0561 are done); 0553c after 0553b.

## 5. Risks

- **The header overflows** on a narrow window (two 3D views side by side, a laptop at 125 % scale) – seen at 1600 px
  (§1.6). The fold into "…" uses a guessed width (`OTHERS_PX` 620 at scale 1, `CHAR_PX` 7): too small. Real task: measure the header's own buttons once per
  workspace (Full access shows Blender's whole header) – or put the breadcrumb in a fold-out (`…` as a popover with the
  whole chain). Picture it at 1280 / 1600 / 2560 and at UI scale 1.25.
- **The row draws a preference in the 3D header**: a change is written by `settings_store`'s 1 s timer – fine. In a
  background Blender (queue, PC check) prefs are not read (`FRESING_SETTINGS_FILE` for tests): `logic.pick_level`
  falls back to 1. Module tests need the add-on's prefs entry (`addons.new().module = prefs.ADDON_ID`, as
  `test_settings_blender.py`).
- **`id_of_depth` for a chain deeper than 3**: a pick at depth 4 of 8 shows "3" lit though it is level 4 – the
  breadcrumb shows the truth. Acceptable (the owner picked Part · Sub · 1 · 2 · 3 · Top); a "4+" button is Q2.
- **Page Up after a click on empty space**: nothing is picked → the key does nothing (prototype: `CANCELLED`). Page Up
  with a sub-assembly picked in 2 Structure (no part active) also does nothing – the real task decides (Q4).
- **Selection by difference** keeps objects that the user added by Shift / box select and that lie inside the new
  level selected – correct; objects outside go. Tests: Shift+click then a plain click.
- `select_set` to the same value still tags the scene (§1.2): skipping it when `select_get()` is already right saves the
  loop's time, not the update.

## 6. Questions for the owner (the lead asks; recommendation first)

- **Q1 – a big level without Blender's selection?** On the 100k ship any click costs ~1.4 s that is Blender's (update +
  undo). Only a level drawn as an overlay (not Blender's selection) avoids it; then Hide, Copy, Paint, Measure … act on
  the app's picked set. ★ *Not now*: 0553d makes the app's part fast and measures the click on your PC (a Heavy line);
  decide after those numbers.
- **Q2 – deeper than 3:** the row has Part · Sub · 1 · 2 · 3 · Top (your pick). ★ Keep; the breadcrumb shows any depth
  and its crumbs pick it.
- **Q3 – 2 Structure's old field:** "Click selects" goes (q8). ★ Remove the field `pick_mode` too (before the baseline:
  no upgrade needed; a project that had Part opens with the user's level).
- **Q4 – Page Up with a sub-assembly picked from the list (no part):** ★ go up / down from that sub-assembly (down =
  its first child on the way to … nothing: down does nothing), so the keys also work after a list click.

**Owner's answers (10 Dec 2026 23:4x, lead chat box): all ★** – Q1 not now (decide after 0553d's numbers and his Heavy line) · Q2 keep the row, the breadcrumb for any depth · Q3 remove `pick_mode` · Q4 Page Up / Down work from a sub-assembly picked in the list (down does nothing).
