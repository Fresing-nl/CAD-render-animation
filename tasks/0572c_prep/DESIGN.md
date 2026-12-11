# Prep 0572c – Lead motions L3: the edit window with bars – DESIGN

**Prep session, 10 Dec 2026** (Claude Code on the web, 4 cores, no graphics card). Prototype on the branch
**`prep/0572c-edit-bars`** (commit 81d882c, never merged). Read with: study 0572 (picks 2, 3, 4, 7, 10 – all ★),
0572a's report ("Words for 0572c"), 0572b's report ("For 0572c"). Pictures and the prototype's run log beside this file.

## In short

- **The strip works in Blender as a strip of its own:** the edit window (a function window) gets a second area at its
  bottom – an **empty Text editor** – and a `POST_PIXEL` handler draws the bars there; a press in its "Text" keymap
  (head) drags a bar, its ends, or the ruler (= the slider). Proved in the real app (Blender 5.2.3 under xvfb, test
  crane, a composite of two child rows + one joint row): **21/21 checks** – the strip laid out 2.7 s after the press,
  a bar's end dragged 20 % (40–100 → 40–80 %), a bar's middle 10 % (0–60 → 10–70 %), the ruler to 50 % (the model at
  the core's values exactly), one Undo per drag, the warning line with 0572a's sentences, every button below.
- **Drawing 2.4–2.7 ms** a draw (median of 11; first draw 10–67 ms = the shader made) on xvfb's software drawing; it
  reads the rows only, never the scene's objects. The model follows each mouse move through today's
  `row_changed` → `apply` (0.1 ms of Python on the crane; on the 11,228-part stress model it is Blender's ~40–50 ms
  update per move, as for the drop-down's slider – 0572b's table).
- **The buttons are thin:** All at once, One after another, Add pause after, Put it after, Stops at the bar ends, Make
  the way back, Add (with the loop refusal), Record bars – each 5–15 lines over 0572a's core and 0572b's
  `set_rows` / `set_stops` / `add_child_row`; all ran in the real app.
- **Two things to fix in 0572c** (found by the prototype): Record makes a bar of **zero width** when a slider jumps
  (a click on it, not a drag) – the core should give such a stroke a width; the strip does **not redraw by itself**
  when the page or the drop-down changes a row or the slider – `lead_motions.apply` must tag it.
- **No new saved field is needed:** the window's own choices (each at its own pace, the pause size, the lead motion to
  add) can be the edit operator's properties (the function window keeps them on the window manager, never saved). The
  prototype used one scene string (`lead_child_pick`) only to be quick.

## 1 · Where the strip goes – the decision

| Option | Verdict |
| --- | --- |
| **A second area in the edit window, an empty Text editor, drawn by a `POST_PIXEL` handler** (prototyped) | ★ – the canvas is the whole `WINDOW` region (pixels and the mouse are ours), the editor draws nothing heavy, a press in its "Text" keymap with `head=True` comes first (0480d's Dopesheet way), no Fresing panel polls true there. Laid out in timer steps after the page settled (CLAUDE.md 8), as the gear window does. |
| Draw inside the page (the 3D view's toolbar region) at a reserved place | ✗ – a layout row's pixel place is not known to Python; it moves with scrolling, UI scale and every line above it (side_look had to find its markers in the pixels). |
| A second 3D view as the canvas | ✗ – its `WINDOW` region draws the whole scene at every redraw (hover, drag): on a 100k model ~seconds. |
| An Image editor as the canvas | ✗ (not measured) – its active tool (Sample) is in a tool keymap that comes before an add-on's "Image" keymap item. |
| A row of number fields per bar, no drag | fallback only – the owner picked bars to drag (pick 2). |

**What the user sees:** the page on top (it scrolls), the strip fixed at the bottom of the window (230 px at 100 %:
the ruler, up to 8 lanes of 20 px, a hint line). One lane per row of the selected lead motion, in the list's order –
joint rows too (pick 2) –, the bar's words "Boom up · 0 → 100 %" / "Boom · 20° → 10°", the selected row in the app
colour, the others grey, a row with a problem red; the places where no bar runs light (pauses); the stops as ticks on
the ruler; "Now" (the slider) as a red line. More rows than fit: lanes squeeze to 9 px (names left out below 14 px),
then "N more bars below: make the window taller".

## 2 · Interfaces (what the prototype has, and what 0572c should keep)

### `core/lead_strip.py` (new, no Blender) – prototype, keep

- Sizes (px at 100 %): `RULER_H` 22, `LANE_H` 20, `LANE_GAP` 3, `LANE_MIN` 9, `HINT_H` 20, `PAD_X` 14, `END_PX` 6;
  `MIN_W` 1 %, `STEP` 1 %, `SNAP_PX` 8. Parts `BODY`, `START`, `END`, `RULER`.
- `Bar(index, start, end, label, child, bad, selected)`, `Placed(bar, x0, x1, y0, y1)`,
  `Layout(width, height, scale, lane_h, placed, hidden)` with `x_of(pct)`, `pct_of(x)`, `px_per_pct()`, `ruler`,
  `names`.
- `layout(bars, width, height, scale)`, `hit(lay, x, y)` → `(Placed | None, part)` or None (a bar narrower than
  3 × END_PX: its right half = END, so it can always be made wider), `snap_points(bars, index, stops)`,
  `dragged(start, end, part, d_pct, shift, points, px_per_pct)` → `(start, end)` (a body keeps its width inside
  0–100 %, an end keeps `MIN_W`; whole per cent, Shift = the nearest other bar end / stop / quarter within 8 px),
  `bar_text(name, a, b, unit=None)`, `hover_text(bar)`.
- Add in 0572c: `STOP` part (a stop tick on the ruler, dragged – optional, see 6), a minimum drawn width of 4 px for a
  bar of 0 %.

### `blender/lead_strip.py` (new) – prototype, keep the shape

- `IDNAME = "fresing.lead_edit"`, `STRIP_TYPE = "TEXT_EDITOR"`, `STRIP_PX = 230`; `window()`, `is_strip(context)`
  (the area is a Text editor of the form window marked `fresing.lead_edit`), `strip_area(win)`.
- `bars_of(scene, lm)` cached on `_key` (each row's kind / child / joint / start / end / from / to / v0 / v1, the
  selected row, how many lead motions and joints) – `row_problem` (it builds every lead motion's core form) runs only
  when the key changes; `layout_of(region, scene, lm)`.
- `warnings(scene, lm)` = `core.warnings(to_core(lm), all_core(scene), unit_of=…)` cached on the rows (≈ 14 ms,
  0572a) – the page's warning line and the strip's hover read it, never per redraw.
- `_draw` (`SpaceTextEditor` `WINDOW` `POST_PIXEL`): one FLAT_COLOR batch for every box, one line batch, `blf` words
  clipped to their bar; `STATE` = hover / busy / said / draw times (tests).
- `watch()` = the timer that lays the window out: wait for `editors.settled()` and the page fitted
  (`ops_settings._settle`), `screen.area_split(HORIZONTAL)` at `STRIP_PX`, then the lower area's `type =
  "TEXT_EDITOR"` (its header, side bar, footer, line numbers off) and the page fitted again. **0572c: start it from
  `FRESING_OT_lead_edit.invoke`** (the prototype's test called it by hand).
- `REC` + `note(lm)` = Record bars (below). `redraw()` = tag the strip area – **0572c: call it from
  `lead_motions.apply` / `row_changed` / `position_changed`** (one look over the windows for the mark; the prototype
  showed a stale strip after a page edit until the mouse came over it).
- `register()` / `unregister()` = the draw handler (0572c: from `__init__.py` beside `anim_bars`).

### `blender/ops_lead_strip.py` (new) – prototype, keep

| Operator | What | Undo |
| --- | --- | --- |
| `fresing.lead_bar_drag` | "Text" keymap, LEFTMOUSE PRESS, `head=True`; poll = `is_strip`. Press on a bar: select its row (the page shows its details), modal drag: rows changed inside `lead_motions.quiet()`, then ONE `row_changed` per move (the model follows live); on the ruler: the slider (`lm.position`). Esc / right mouse put it back. | one step at the release (`UNDO`; the modal passes nothing through while it runs – CLAUDE.md 8's memfile lesson does not apply) |
| `fresing.lead_bar_hover` | "Text" keymap, MOUSEMOVE, passes every move on: outline + hover line + cursor | – |
| `fresing.lead_bars(do=ALL / SEQ / PAUSE / AFTER / STOPS, pace, size, i, j)` | `core.all_at_once` / `one_after_another(lib, by_time=pace, overlap=s.lead_overlap)` / `add_pause(c, rows_index, size)` / `put_after(c, i, j)` → `core.set_windows` → `lead_motions.set_rows` → `apply`; STOPS → `set_stops(core.stops_at_bar_ends(c))` | one each |
| `fresing.lead_add_child(child)` | `lead_motions.add_child_row` (refusal: 0572a's sentence on the warning line + a report) | one |
| `fresing.lead_way_back` | `core.way_back(to_core(lm))` → `lead_motions.add` + `set_stops` + `in_menu` | one |
| `fresing.lead_record_bars(stop)` | Start: `REC = {on: lm, t0, events: []}`; every slider moved by hand (`position_changed` → `note`) adds `(s, name, %)`; Stop: `core.from_recording(events, seconds)`, children `can_hold` refuses left out → `set_rows`, slider at 100 % without moving | one at Stop |

Saved fields: **none needed.** Recommended: `pace` (default on), `pause` (10 %) and `child` (the lead motion to add)
as properties of `FRESING_OT_lead_edit` – the function window keeps them in its group on the window manager, never in
the project, and the page's buttons copy them into their operator. (`lead_overlap` already exists and means the same
for One after another as for Order by stages.) If the worker keeps a scene field instead (like `lead_pick`), record it
in `fields.json` as choice.

## 3 · The page (`ui_lead_motions.draw_editor`) – proposed order

The page today is the list, the selected lead motion, "Its joints – three ways", the rows, the row details and the
stages – 900 px, the rows below the fold (picture `window.png`). With bars:

1. the lead motions list (as today);
2. the selected one: Name, Description, Seconds for ▶ + **"At each one's own pace: 20 s [Use]"**
   (`core.natural_seconds`), Now, Test;
3. **Its rows** (joints and lead motions) – the list, as today;
4. **Bars:** All at once · One after another (☑ each at its own pace · Overlap %) · Add pause after · **Add [lead
   motion ▾]** · **Record bars** · **Make the way back** – and **the warning line, always there** ("No warnings …" in
   grey, or the first sentence in red + "(+n more)" with the rest as its tooltip, and **Put it after** at its end
   when the first warning is an overlap) – CLAUDE.md "the panel stays still";
5. the selected row's details (child: Lead motion, From / To, **Backwards** (swaps them), Starts at / Ends at, easing,
   stage; joint: as today);
6. **Stops:** a small list (name, at %), **Add stop at Now**, **Stops at the bar ends**, Remove – a rename goes through
   `FRLeadStop.name`'s update (`stop_renamed`, 0572b);
7. a fold **"More ways to give it joints"** (From two poses, Record joints, Pick a joint – today's three boxes) and
   **Order by stages** inside it (folded when the lead motion has rows).

The strip (bottom area) shows the selected lead motion; the window opens at **720 × 960** (today 560 × 900) so the
page above the strip keeps today's height.

## 4 · Pieces (CLAUDE.md "Subagents"; one owner per file)

The task is one worker's size (~1,000 lines incl. tests). If it splits: **API first** (the worker, before spawning:
`core/lead_strip.py` from the prototype + its tests, the operator names above, `draw_editor`'s order), then:

| Piece | Files (owner) | Model |
| --- | --- | --- |
| P1 strip | `blender/lead_strip.py`, `blender/ops_lead_strip.py` (drag, hover), `core/lead_strip.py` | worker (Opus) |
| P2 buttons + Record | the `lead_bars` / `lead_add_child` / `lead_way_back` / `lead_record_bars` operators (own file or in `ops_lead_strip.py` after P1), `tests/test_lead_bars.py` | subagent (Opus) |
| P3 independent tests | `tests/test_lead_strip.py` extended + the real-app test's drag checks, written from this file and the brief | subagent (Sonnet), did not write the code |
| P4 guide, tour, PC check, function entry | `docs/USER-GUIDE.md`, guide picture, `tour.py` stop, `pccheck/checks.py`, `core/functions.py` – **the worker** (shared files) | worker, or Sonnet for the guide text |

Shared files stay with the worker: `ui_lead_motions.py` (page), `lead_motions.py` (the Record and redraw hooks),
`ops_lead_motions.py` (`lead_edit`'s invoke / props / size), `__init__.py`, `tour.py`, `pccheck/`, `functions.py`,
the guide, `tools/ci_real_app.py`, `tools/ci_check_pccheck.py`, `TASKS.md`, version files.

## 5 · What 0572c can take from the prototype branch

`git checkout prep/0572c-edit-bars -- fresing_render/core/lead_strip.py fresing_render/blender/lead_strip.py
fresing_render/blender/ops_lead_strip.py tests/test_lead_strip.py tools/ui_proto_lead_strip.py` – then: remove the
"PREP PROTOTYPE" lines; move `draw_bars_box` from `lead_strip.py` into `ui_lead_motions.py` (page order of §3);
replace the scene field `lead_child_pick` (props.py) by an operator property; start `watch()` in `lead_edit.invoke`;
register in `__init__.py`; rename the real-app script to `tools/ui_test_lead_strip.py` (TESTS + MIN_CHECKS, group
motion beside `leadcomposite`). The two hook lines in `lead_motions.position_changed` are the Record hook; add the
redraw hook next to them.

## 6 · Risks and things the prototype did not try

- **Windows' real graphics and 200 % UI scale:** measured only on xvfb at 100 % (sizes scale with `ui_scale`; the
  hidden header / side bar of the Text editor leave their small arrows at the top and right edge – picture). The
  owner's PC check line covers his PC.
- **Window resize / close / reopen / another project:** the window size is kept for the whole window (`ops_make`);
  the strip keeps its share of it. Not tried: closing with the X while dragging; a project opened with the window
  open (form windows close then – check the strip area goes with it).
- **The form window code assumes one area** in a few places (`ops_settings.settings_area` takes the first 3D view –
  still the page; Esc / Return keys poll on the window, not the area). Worked in the prototype; a test should press
  Esc over the strip (with and without a drag running).
- **Record:** a slider that jumps (a click) gives a 0 % bar – make such a stroke at least `MIN_W` (or its own pace)
  wide; the composite's **Seconds** could become the recording's length (so ▶ plays it as recorded) – recommended.
  Record replaces the rows (ask first when there are rows: "Replace its 3 bars?"); stops stay (the user's marks).
- **Big models:** each drag move costs Blender's scene update (~40–50 ms on the stress model, 0572b) – like the
  drop-down's slider. If that is too slow, the drag could move only the bars and the model at the release above
  20,000 objects (0480d's rule) – measure first.
- **Undo of the ruler drag:** it is one undo step like any other change; the drop-down's own slider behaves the same.

## 7 · Questions for the lead / the owner

1. **Lesson step:** the bars are a function on the crane hub set, which has a lesson (`lessons/crane.py`). The study's
   table puts the crane lesson step in **0572d**. Keep it there (0572c adds the tour stop and the function entry with
   no `lesson=`), or add it in 0572c? (Recommended: 0572d, as planned – one lesson step for the composite as a whole.)
2. **Stops in 0572c or 0572d?** The study gives stops' *chips* to 0572d; making / renaming / moving stops has no home
   yet. Proposed: the Stops list in the edit window = 0572c (§3.6); the chips in the drop-down = 0572d.
3. **Drag a stop on the ruler** (part `STOP`): cheap (one more hit part); in 0572c or left out?
4. **The window's size:** 720 × 960 (proposed) – or keep 560 wide and accept narrower bars (at 560 px a 1 % step is
   5.3 px).
