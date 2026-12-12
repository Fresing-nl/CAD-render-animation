# Prep 0553c – Click pick T3: Alt+click "Pick from list" – design

**Prep session, 11 Dec 2026** (CLAUDE.md section 2, "Prep sessions"). Read: study 0553 (owner's pick **q5 altlist ★**:
*"Alt+click opens a small list: the levels and the parts behind, with their names"*; the lead's note: no "N below" per
opening), its prototype C (`tasks/0553/proto_pick.py`), 0553a's report (0.2.423), 0553b's branch
(`claude/nice-meitner-8q36y8`, read only: `pick_step` / `pick_crumb` / `pick_depth`, `prefs.pick_level`, `core/pick.ROW`),
0553d's brief (`tasks/0553bd-click-pick-levels.md`), 0476a's drawing piece (`blender/part_show.py`, `core/part_show.py`),
task 0338's own-drawn popups (`blender/place_popups.py`), `blender/hover.py` (the box index, task 0475 / 0561).
Prototype: branch **`prep/0553c-pick-from-list`** (never merged). Numbers: `results.md`; pictures and logs in this folder.

## 1. What the prep found

1. **The list has to be drawn by the app, not a Blender popup.** A Blender popup or menu (`invoke_popup`, the study's
   prototype C) tells Python nothing about which row the pointer is over – the owner's "hovering a row shows its parts"
   cannot be built on one. The app already draws its own popups for this reason (task 0338: `place_popups.py` – a
   POST_PIXEL draw handler + a modal operator that reads the mouse). The prototype does the same: box, rows, the
   hovered row in the app colour, a dot on what is picked now (pictures `list_hover_level1.png`,
   `list_hover_behind.png`). Real app (crane, xvfb): **16 / 16 checks, twice** (`ui_proto_list.log`).
2. **The parts behind in one pass over the hover box index** (`pick_list.along_ray`): the boxes the ray crosses come
   nearest first (`core.boxes.crossing`), each object is asked once (`Object.ray_cast`), the walk stops once the box
   entries pass the 9th part found. **0.7 ms median / 3.8 ms max on the stress topside** (11,542 objects), 0.2–0.5 ms on
   the crane. The study's stepped `hover.cast` loop (a part is met at its front and back faces; up to 64 rays) is only the
   fallback when no index is there.
3. **The ray index was thrown away by every click.** `hover._on_update` marks the boxes stale at *any* depsgraph update,
   and a selection change is one. So the Alt+click right after a click (and 0553a's next click) rebuilt the index or
   fell back to Blender's whole-scene ray: **53 ms on stress per opening** (the index made again, `stress_before.json`;
   0553a: 0.85 s at 100k for a whole build). Measured in Blender 5.2.3 (`probe` in `results.md`): a selection / active
   change updates **OBJECT + SCENE**, no MESH, no COLLECTION; a move updates OBJECT alone (SCENE false); hide / add /
   remove update COLLECTION. Prototype fix (**`hover.expect_selection()`**, called by `pick.select_level`): the app's own
   pick announces "only the selection changes"; the next update keeps the boxes when it updated SCENE and no MESH /
   COLLECTION. It never reads `depsgraph.updates` (task 0475's crash – a first try that read the updates' flags failed
   `test_hover_boxes.py`'s guard, rightly). With it: **0 rebuilds in 24 openings, opening 0.7 + 1.2 ms** (ray + rows) on
   stress. The 0553a / 0553b / 0553d clicks gain the same.
4. **No "N below" counts.** The study's counts per opening: 4.5 ms on stress, 1.1 s on the 100k ship; one count of every
   node per tree: 33 ms on stress (~0.3 s at 100k, scaled). Neither is needed: **hovering a row shows its parts and
   0476a's label says how many** ("BOOM.ASM · 3 parts"). The rows carry only names (a part behind also "in <its
   sub-assembly>", grey, so two "BOLT M12" can be told apart).
5. **Hovering a big level is the one slow thing** – 0476a's `part_show.show` making its arrays: on stress level 1
   (1,002 parts median) **80 ms median, 300–480 ms for a whole deck (3,000–3,600 parts)** the first time, 170–240 ms
   again (meshes cached); level 2 22 / 103 ms; a part 2 ms. Tint only instead of Tint + edges saves only ~40 %. The
   prototype shows a row only after the pointer rested on it **120 ms** (`DWELL`), so sweeping over the rows makes no
   pictures, and the top row ("the whole model") shows nothing (everything would light up; its row says what it is).
   At 100k a level-1 hover (38,119 parts, ~10 M triangles) falls under 0476a's box rule (boxes only) – not measured here
   (the 100k ship was not made in this prep). **Owner question Q2.**
6. **Picking a row costs what a click costs**: level 1 4 ms median / 59 ms max (3,699 objects), a part behind 3 ms
   (`pick.select_level` – 0553d makes the big ones cheaper), plus Blender's update after any selection change (~85–100
   ms on stress; the floor 0553bd's prep measured).

## 2. Behaviour (what the brief asks for)

- **Alt+click** a part in the 3D view (Object Mode, any workspace) → the list opens by the pointer, the selection
  unchanged. Rows: heading "Pick from list"; the **levels** top → part, indented (top: "the whole model" in grey); a dot
  on the level the app's last click picked (or the header row's level); heading "Behind it, front to back"; up to **8
  parts behind**, each "in <sub-assembly>". Alt+click on empty space = Blender's own (nothing).
- **Pointer on a row** (≥ 120 ms) → its parts shown in the view (0476a, kind `pick`, the standard Tint + edges, the
  label with the count); off the rows → nothing shown. Up / Down arrows move the row and show it at once.
- **Click a row** / Return → picked: a level selects that node with the clicked part active (as the click does –
  `pick.select_level`, 2 Structure follows, the header row follows via 0553b's `set_row` / `id_of_depth`); a **part
  behind selects that part alone** (it becomes the clicked part: Page Up / a click again go up from it – Q1). One undo
  step ("Pick from list").
- **Esc, the right button, a click outside** → closed, nothing changes. The wheel / middle mouse pass on (the view can
  turn while it is open – the list stays by the pointer's old spot).
- **Client view**: the list opens and shows; a row click selects nothing and tells Measure the part (`lock.LAST_PICK`,
  as 0553a's click) – `fr_client_view` on the operator class (0585c).
- **"Emulate 3 Button Mouse"** (Blender's preference: Alt + left mouse = the middle button) makes Alt+click an orbit –
  the list would never open. The right-click menu gets **"Pick from list…"** (opens the same list at the pointer) – also
  the way in for a touchpad. Settings > Keys lists "Alt+click – Pick from list" in the Select group (a mouse row; mouse
  keys are not changeable there, `core/keys.check_new`).

## 3. Files and owners

| File | 0553c | Shared? |
| --- | --- | --- |
| new `core/pick_list.py` | rows, `layout`, `row_at`, `inside`, `step`, `unique_behind` (prototype has them, 8 tests) | own |
| new `blender/pick_list.py` | `along_ray`, `gather`, `show_row` (dwell), `pick_row`, the draw, the modal `fresing.pick_from_list`, its keymap item (own `_add_keys`, as `pick.py`) | own |
| `blender/hover.py` | `expect_selection`, `selection_only`, 3 lines in `_on_update`, 1 in `stale` | **0553d** (the index after a load – other functions) |
| `blender/pick.py` | one line in `select_level`: `hover.expect_selection()` | **0553d** owns `select_level`'s body – whoever merges second keeps the line |
| `blender/context_menu.py` | one entry "Pick from list…" (opens the list at the right-click spot) | free today |
| `blender/keys.py` | one static row in the Select group | shared (additive) |
| `fresing_render/__init__.py` | `pick_list.register()` / `unregister()` beside `pick`'s (keys) | shared (additive) |
| `core/functions/import_.py` | entry `structure.pick_list` (guide `pick-from-list`, tour, PC check) | 0553b edits `structure.click_pick` there – additive |
| `docs/USER-GUIDE.md` | a short section under "What a click picks", anchor `pick-from-list`; `docs/SEARCH-WORDS.md` ("select other", "behind", "hidden part") | 0553b writes `click-pick` – merge after it |
| `tour_sets/crane.py` | stop `pick_list` (Alt+click the boom's pin – the prototype's spot) | 0553b adds `pick_row` there |
| `pccheck/lines/app.py` | `app.pick_list`: open on the crane at a scripted ray, ms of ray / rows, a part behind picked | 0553b adds `app.pick_row` |
| `pccheck/stress.py` (or heavy) | `stress.pick_list`: open + hover level 1 on the stress model – ms (the owner's PC answers Q2) | 0553d adds `stress.click_level` |
| tests | `tests/test_pick_list.py` (pure, from the prototype), `tests/test_pick_list_blender.py` (bpy: along_ray = the stepped ray's order on the crane, rows, pick a level / a part behind, the index kept after a pick and dropped after a move / hide / add), real-app `tools/ui_test_pick_list.py` (`META`, from `tasks/0553c_prep/ui_proto_list.py`), `tests/test_hover_boxes.py` + one case | own + hover's tests |

Not touched: `part_show.py` (kind `pick` is unknown to its Settings → the standard Tint + edges; no `prefs.py` field),
`lock.py` (declared on the class), `props.py` (nothing saved – nothing in a project).

## 4. Interfaces

```python
# core/pick_list.py (no Blender)
MAX_BEHIND = 8; DWELL lives in blender/pick_list.py (0.12 s)
Row(kind: "head" | "level" | "behind", text, note="", depth=0, index=-1, picked=False).pickable
rows(chain_names, behind=[(name, owner)], picked_depth=None) -> [Row]
layout(rows, mouse_xy, region_wh, s=ui_scale, text_w=None) -> Box(x, y, w, h, s, tops, heights)
row_at(box, rows, x, y) -> int (-1: none) ; inside(box, x, y) ; step(rows, current, down) -> int
unique_behind(hits=[(t, name)], front, limit) -> [name]

# blender/pick_list.py
along_ray(scene, depsgraph, origin, direction, limit=9) -> [(t, part)]   # one pass over hover.box_index
gather(context, origin, direction, times=None) -> (front, chain, behind, rows) | None
open_at(context, region, mouse_xy, origin, direction) -> bool            # tests' / PC check's way in (no mouse)
show_row(i) -> {ms}; pick_row(context, i) -> objects selected; close()
FRESING_OT_pick_from_list  "fresing.pick_from_list"  (Alt+LEFTMOUSE CLICK in the add-on "3D View" keymap, head)

# blender/hover.py
expect_selection()            # the app's own pick: the next update changes only the selection
selection_only(depsgraph)     # _on_update: keep the boxes (SCENE updated, no MESH / COLLECTION, the mark set)
```

## 5. The split

One task, one session (~600 lines with tests): the pieces are small and share `blender/pick_list.py`. If the lead wants
two sessions: **(a) the ray index kept over a pick** (`hover.py` + the `pick.py` line + its tests – it speeds up
0553a's click too, can go now beside 0553d if 0553d leaves `_on_update` alone) and **(b) the list** (after (a), 0553b
and 0553d merged). Order: 0553c after **0553b** (its `set_row` / `id_of_depth` for "the row follows") and **0553d**
(`select_level`'s new body).

## 6. Risks

- **Alt+click is not free in every keymap**: Blender's own Alt+click is "Select Menu" (`view3d.select` enumerate) – the
  app's item in the add-on keymap's head takes it (prototype: works; Ctrl+click / Shift+click untouched). With
  "Emulate 3 Button Mouse" it is an orbit – the right-click entry (§2) is the way in. A right-click-select keymap:
  Blender's Alt+right-click stays (as 0553a leaves Blender's right-click select alone); the list on Alt+left only.
- **A merged object** (0341, one object per sub-assembly): `Object.ray_cast` gives one hit per object, so the parts
  *behind* inside the same merged object are not listed (the front member is). Acceptable (a merged sub-assembly is
  picked as one); a test says so. The front part's name comes from `hover.member_at`.
- **The list over the model**: it opens beside the pointer (12 px), the levels' top row level with it; near the right /
  top edge it flips / moves into the view; a list taller than the view is cut (8 behind + a deep chain ≈ 18 rows ≈
  420 px – fits any view over ~450 px; scrolling not built).
- **The timer** (`event_timer_add` 0.04 s) runs only while the list is open. Under xvfb the hover's dwell needs ~0.3 s of
  wall time before the picture is there – the real-app test waits 1 s after a move (a 0.5 s wait failed once).
- **The kept index**: a script that moves a part *and* selects in the same update after `expect_selection` would keep
  stale boxes (a move alone updates no SCENE, so it is caught; both together are not). Only the app's own pick sets the
  mark, right before its selection change; `stale()` clears it.
- **Hovering a deck on a big model** freezes the view for 0.2–0.5 s (stress) once the pointer rests on its row (§1.5).

## 7. Questions for the owner (the lead asks; recommendation first)

- **Q1 – a part behind, clicked in the list:** ★ *selects that part alone* (then Page Up / a click again go up from it)
  – or picks it at your level from the header row (level 1 would often select the same sub-assembly as the front part).
- **Q2 – resting on a whole deck on a big model** (stress topside: 0.2–0.5 s before its parts light up): ★ *accept it
  and measure it on your PC* (a Stress line `stress.pick_list`) – or show only an outline box round a level above
  ~2,000 parts (instant, less telling).
- **Q3 – its look in Settings > Colours > "Show a row's parts":** ★ *no own row* – the list always shows Tint + edges –
  or a row "Pick from list" there like the other lists.
- **Q4 – the way in without Alt+click** (Blender's "Emulate 3 Button Mouse", a touchpad): ★ *"Pick from list…" in the
  right-click menu* – or no other way in.
