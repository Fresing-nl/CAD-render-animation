# Prep 0611 – the "Multi-crane lift…" window: design

Prep session, 11 Dec 2026, on `main` 0.2.470 (0610 merged at 0.2.467). Prototype on the branch
**`prep/0611-multi-crane-window`** (commit 7cd481841; never merged). Study 0573's picks 2, 4, 6, 7 (10 Dec 21:55, all ★).

## 0 · In short

- **It works as a prototype.** A window like the gear window: **page** on the left (lift, hooks, the load's way,
  limits, Propose / Check, events), **the lift's own 3D view** on the right (the load's pose handle with Blender's
  move / turn gizmo), and **a strip along the bottom** (the master slider as a 0–100 % strip: each crane's share as
  played **solid** and as planned **dashed**, each crane's lane of phase bars, the hand-over band shaded, events as
  chips, "Now" as a red line you drag).
- **Measured** (real Blender 5.2.3 under xvfb, 4-core web machine, two AT-100s + the 12 t test beam of 0610's PC-check
  line): real-app test **18/18**; open + lay out the window 4.9–5.1 s; page draw 0.4 ms; Propose 1.0–2.0 s; strip
  draw 0.5–4.5 ms median (first draw 44–91 ms: the shaders are made); drag Now 0.7 ms median, 1.2 ms max. Unit
  tests (bpy module) 4/4: tandem proposed from the window's draft in 0.99 s, rope 0.36°; upend recipe rope 0.17°,
  events Off the ground 2.28 % / Handed over to West 93.63 % / East's rope slack 94.44 %, band 73–93 %.
- Pictures: `img/0611_02_recipe.jpg` (the upend recipe filled in), `img/0611_04_now_60.jpg` (Now dragged to 60 %),
  `img/0611_05_ghost.jpg` (the pose handle moved with G). Log: `real_app_run.log`.
- **Six questions** for the lead / owner at the end (§8). The biggest: how a crane is hooked (§8 Q1), and that the
  "crane lesson step" does not fit the tower-crane lesson (§8 Q4).

## 1 · What the prototype is (files on the prep branch)

| File | What | Lines |
| --- | --- | --- |
| `blender/multi_window.py` (new) | the window: open / lay out / close, the draft of poses + recipes, the pose handle, the strip's geometry and drawing, Now | 849 |
| `blender/ops_multi_window.py` (new) | the page panel (`FRESING_PT_multi_page`) and its 10 operators + the page's fields | 379 |
| `blender/lifting_multi_table.py` (0610's) | `sample` keeps the plan's share as a 5th number per crane; `curves(it)` = the whole lift for the strip | +25 |
| `panels.py`, `ops_setup.py`, `ops_make.py`, `__init__.py` | the mark `fr_multi` in `SIDE_MARKS` / `PAGE_MARKS` / `place_key`; `multi_window.register()` | +12 |
| `tests/test_multi_window.py` (new) | 4 tests (recipe → Propose → curves → Now → exact → Check / rename; poses by hand; strip geometry; upend) | 149 |
| `tools/ui_test_multi_window.py` (new, META key `multiwindow`, 18 checks) | the real-app test | 475 |

The build takes these files as its start (named per piece in BRIEF-DRAFT) – they follow 0610's names and the gear
window's pattern; the parts marked "prototype" below are what the build changes.

## 2 · The window

**Made like the gear window** (0546) and Make lifting gear (0606, `own_gear_view.py`): `ops_setup.open_window(…,
mark="fr_multi", value="multi", size=)` then timer steps that wait for `editors.settled()` (CLAUDE.md §8: never set a
3D view's settings before it was drawn). Size 1600 × 960 at UI scale 1 (`own_gear_view.fit_size` keeps it inside
1080p; measured 1674 × 997 px on the 1920 × 1200 test screen).

```
+--------------------------+------------------------------------------------+
| page (TOOLS region of a  |  the lift's 3D view: cranes + load framed,     |
| 3D view, HIDE_HEADER     |  gizmo translate + rotate on,                  |
| panel, poll is_page)     |  the pose handle (an Arrows empty on the CoG)  |
|  1 Lift                  |  + the load's outline drawn at the handle      |
|  2 Hooks                 |  (POST_VIEW, the load's triangles at rest)     |
|  3 The load's way        |                                                |
|  4 Limits                |                                                |
|  Propose · Check         |                                                |
|  5 Events                |                                                |
+--------------------------+------------------------------------------------+
| strip (an empty TEXT_EDITOR area, POST_PIXEL handler – 0572c's way):        |
|  gutter: Now %, per crane "7.0 t · use 51 % · 0.0°"  | ruler + event chips  |
|                                                      | share curves         |
|                                                      | lanes of phase bars  |
|  hint line                                                                  |
+-----------------------------------------------------------------------------+
```

Layout order (one step a timer tick, `layout_step`): split the strip off the bottom → make it a Text editor → split
the top to make the page → fit the page (`ui_left.fit_width`) and dress the view (gizmo on, header off) → frame the
cranes and the load. Areas measured: page 488 × 733, view 1179 × 733, strip 1670 × 257 px.

**The strip's geometry** (`Strip`, pure numbers, tested without Blender): gutter 190 px, ruler 24, curves 112, a lane
18 per crane, hint 18, pad 10; `x_of(pct)`, `pct_of(x)`, `y_of(kg)`, `hit(x, y)` → `"ruler"` / `"curve"` /
`"lane:<crane>"`. A press in the strip runs `fresing.multi_strip_press` (Text keymap, `head=True` – 0572c's way): drag
Now (sets the master's `position`, the table drivers move the load), a ruler click within 8 px of a chip jumps to the
event, Esc goes back, release works out the exact moment (`ML.moment(exact=True)`, ~10 ms).

**What the strip draws:** the hand-over band shaded (from `it.found`), each crane's played share solid and plan share
dashed (`T.curves`), each crane's lane = the master's child rows "<crane> · <phase>" as bars, event chips on the ruler,
Now as a red line, the gutter's numbers at Now (`T.readout`). The page's section 5 lists the events (% · name ·
rename).

## 3 · Interfaces

### 3.1 `blender/multi_window.py` (the build keeps these names)

| Function | Does |
| --- | --- |
| `the_lift(scene=None)` → `FRMultiLift` or None | the lift the window shows (`W["lift"]`, else the plan's active one) |
| `master(scene, it)` | `ML.master_of` |
| `draft(it)` → dict / `set_draft(it, d)` | the draft: `{"recipe", "args", "poses": [{name, matrix 16, span, release, via}]}` |
| `draft_poses(it)`, `shown_poses(it)` | the draft's poses (shown = without the recipe's via poses) |
| `use_recipe(scene, it, "UPEND" \| "TANDEM", **args)` → poses | `MM.upend_poses` / `MM.tandem_poses` on the lift's own load and holds → the draft |
| `propose(scene, it)` | the draft → `MM.Pose` list → `ML.propose(scene, it, poses=)` (0610) |
| `ghost(scene, it, make=True)` | the pose handle: an Arrows empty tagged `fr_multi_lift = uid` (so 0610's `remove` deletes it), standing on the load's CoG at rest |
| `ghost_pose` / `ghost_to(scene, it, M)` | the handle's place as the load's pose (4 × 4) and back |
| `add_pose`, `set_pose(i)`, `go_pose(i)`, `pose_words(p)` | the page's pose rows: Add where the handle stands / Set this row to it / put the handle there / "up +5.35 m · plan 0.00 m · turn +0° · tilt 83°" |
| `window()`, `window_of(ctx)`, `parts(win)`, `is_page/is_view/is_strip(ctx)` | finding the window and its three areas |
| `open_window(ctx, it)`, `layout_step()`, `frame()`, `close()` | open / lay out / close |
| `Strip`, `curve_points`, `dashed`, `events_of(it)`, `bands_of(it)` | the strip's numbers |
| `set_now(scene, it, pct)` → ms, `exact_now(scene, it)` | Now |

### 3.2 `blender/ops_multi_window.py`

`fresing.multi_window` (open; `fr_form` not needed – it is a window, not a dialog), `multi_new` (a lift from the active
load + every placed crane, holds by the nearest crane), `multi_holds_auto`, `multi_recipe`, `multi_pose` (ADD / GO /
SET / REMOVE), `multi_offer` (enters 75 % and 2° **with the user's name in "by"** – pick 5: never the app's),
`multi_window_propose`, `multi_go` (Now to an event), `multi_event_name` (props dialog → `ML.rename_event`),
`multi_window_close`. Page fields `FRMultiWindowFields` on the window manager (recipe, main, tail, lift_off, move,
set_down, lift_by, dx, dy, turn) – not saved.

### 3.3 Additions to 0610's files

- `lifting_multi_table.sample` → a 5th number per crane: the plan's share (`m.plan_share`, NaN where none).
  `readout` takes `[:4]`. `curves(it)` → `(xs, {crane: n × 5 [share kg, use, rope °, status 0/1/2, plan kg]})` from
  the cache, nothing worked out. **The table cache shape changes** (still derived data: no field, no step).
- **One saved field:** `FRMultiLift.draft` – StringProperty (JSON of §3.1's draft), **kind choice** (the user's poses
  / recipe). The prototype keeps it as an ID property `fr_draft`; the build makes it a property and runs
  `tools/compat_fields.py --record` + marks it in `tests/data/compat/fields.json`. Nothing else new is saved (the
  handle is an object the window makes again; page fields live on the window manager).
- **Event rename:** `FRMultiLiftEvent.name` has no update in 0610 → the prototype uses an operator. The build may add
  an update with a `name_was` (CLAUDE.md §8, 0160) so the name can be typed in the row; either way it calls
  `ML.rename_event`.

### 3.4 What it takes from 0572c (`claude/charming-cannon-cr8gr5`, running – not copied)

The prototype draws its own strip with 0572c's **technique** (an empty Text editor area, POST_PIXEL handler that checks
the window's mark, a press operator in the Text keymap with `head=True`). Once 0572c is on `main`, the build:
- uses `core/lead_strip.py`'s `layout` / `hit` / `dragged` / `Bar` for the **crane lanes** (pick 2's "a crane's own
  bars touch it up") instead of the prototype's read-only lanes, and its `STOP` part for the event chips;
- keeps its own curve layer (shares solid / dashed, band) – 0572c has no curves;
- the press operator: one per window kind, or 0572c's made generic with the mark – decide when 0572c's code is read.
If 0572c is not merged when 0611 starts, 0611 waits (TASKS.md says "after 0572c").

## 4 · Tour, PC check, function entry, guide, lesson

- **Tour:** a new set **`lifting_multi`** in `tour_sets/lifting_multi.py` (`order=` after "lifting", 580 → e.g. 585):
  two AT-100s at (±6, −10) and the 12 t beam 9 × 0.6 × 1 with points at x = ±4 (0610's PC-check set-up – share it,
  CLAUDE.md §8 "share set-up helpers"), the upend recipe, Propose. Stop **`lifting_multi_window`**: the window open,
  Now at 60 %; check = the number of events (3) and the band's start (73 %). The tour-clash test must give 0 clashes:
  the beam's lower end slides on the ground while it is upended – check `tests/test_tour_clash.py` early.
- **PC check:** `lifting.multi_window` in `pccheck/lines/lifting.py` (order after `lifting.multi_slider`): open the
  window, upend recipe, Propose, drag Now to 60 %, the beam moved, the strip drew; `ctx.picture` of the window;
  `ctx.metric` Propose s and the strip's draw ms.
- **Function entry:** `lifting.multi` in `core/functions/lifting.py` – panel 8 Lifting plan > Rigging (the button
  "Multi-crane lift…" under the rigging rows; where exactly: the build reads `ui_lifting.py`), guide anchor
  `multi-crane-lift`, tour stop, PC-check line, `since=`.
- **Guide:** a section "Multi-crane lift" in the Lifting chapter: hook, recipe or poses, Propose, the strip (solid /
  dashed, band, chips), limits entered by the user, Check; one picture of the window (`tools/guide_screens.py` window
  mode). Search: "tandem", "two cranes", "upend", "tailing" in `docs/SEARCH-WORDS.md`; a question in
  `tests/data/guide_questions.json`.
- **Lesson:** see §8 Q4.

## 5 · The pieces (one owner per file)

| Piece | Files (owner) | Model · effort | Needs |
| --- | --- | --- | --- |
| **P0 · API** (worker, first) | `multi_window.py` window + draft + handle parts; `lifting_multi_table.py` (5th number, `curves`); `props.py` (`FRMultiLift.draft`), `fields.json`; registrations (`panels.py`, `ops_setup.py`, `ops_make.py`, `__init__.py`) | Opus · High | 0572c merged |
| **P1 · page** | `ops_multi_window.py` (panel + operators), the button in `ui_lifting.py` (one line) | Sonnet · Medium | P0 |
| **P2 · strip** | `blender/multi_strip.py` (split out of the prototype: `Strip`, drawing, the press operator) on 0572c's `core/lead_strip.py` | Opus · High | P0 |
| **P3 · visible bits** | `tour_sets/lifting_multi.py`, `pccheck/lines/lifting.py` (one line), `core/functions/lifting.py` (one entry), guide section + picture, search words | Sonnet · Medium | P1, P2 |
| **P4 · independent tests** | `tests/test_multi_window_break.py` by an agent that wrote none of P0–P3 | Opus · Medium | P1, P2 |

P1 and P2 side by side (worktrees); the worker owns the shared files (`props.py`, `ui_lifting.py`, `__init__.py`,
`TASKS.md`, version files, CHANGELOG, `fields.json`) and the real-app test.

## 6 · Findings from the prototype (the build fixes these)

1. **Blender's G needs its own step in a real-app test.** G, the mouse moves and the click sent in one step did not
   move the handle (0.0 m); G in a step of its own, the moves in the next, the click in a third: moved 4.2 m. The app's
   left click (`pick`) did not get in the way. (CLAUDE.md §8 "event_simulate only queues events" – the same rule.)
2. **Event chips overlap** when events lie close: "Handed over to West" (93.6 %) and "East's rope slack" (94.4 %) are
   8 px apart and their labels draw over each other (picture 04, top right). Stack a chip's label one row up, or give
   the later one only its mark with the name as tooltip.
3. **The plan's share before lift-off.** The dashed curve says 6.0 t for East at 0 % while the played share is 0 (the
   beam still lies on the ground); "most apart" 6,000 kg, and more than 0.5 t apart over 5.6 % of the slider – mostly
   before "Off the ground". Draw the dashed curve from the first lift-off event on (the plan's share means "if it
   hangs").
4. **The page is taller than the window** (733 px): section 5 Events is cut off at the bottom (picture 04). The events
   are on the strip as chips anyway: keep 5 short (the list folds), rename by a double click on a chip (or the row).
5. **Strip draw time varies** between runs on the same machine (median 0.49 ms one run, 4.46 ms the next; software GL
   under xvfb). Both far under a frame; the first draw makes the shaders (44–91 ms). No measurement on a graphics card.
6. **Two lifts on the same cranes share joints** (0610 open point) – the window shows one lift at a time; Propose on
   the second rewrites the cranes' motions of the first. The build: refuse Propose when another lift uses one of the
   cranes ("East is also in 'Beam turned'") until 0610's follow-up settles it.
7. **The 3-D hang** (a lift whose hooks are not in one plane) costs 25–160 ms a sample (0610's note in `sample`): the
   table job is 0610's modal job; the window shows "working out…" in the gutter until `T.ready(it)`.
8. **Ctrl+Z** after the page's buttons in the main window: no crash (one check, one Ctrl+Z). The page's operators carry
   `UNDO`; the strip press changes only the slider (no undo step – like 0610's slider). The build tries several
   Ctrl+Z in a row and Ctrl+Z while the handle is dragged (CLAUDE.md §8, 0565).

## 7 · Risks

- 0572c's strip code is not on `main`: if its press operator or strip module changes shape, P2 adapts – the
  prototype's own strip is the fallback (it works, 18/18).
- The window's three-area layout on a small screen: `fit_size` keeps 1080p; a 1366 × 768 laptop gets a page that
  scrolls and a strip of 250 px (not measured).
- Tour clash: the upended beam's lower end on the ground (§4).
- Windows: nothing Windows-only. The window's place is remembered like every app window (`ops_make.place_key`).

## 8 · Questions for the lead / owner

1. **How a crane is hooked (pick 2).** The study says "the gear window gets a second start node"; the lead's answer 2
   in 0610 keeps two starts in one gear-window set refused (`lifting_set.problems`). The prototype hooks **per lift
   point on the page** ("A: West, B: East", Nearest crane) with 0610's `holds`. **Recommendation:** the page's rows for
   0611; the gear-window start node later, when slings between two hooks are needed. Who changes
   `lifting_set.problems`, if anyone?
2. **The draft is saved** (`FRMultiLift.draft`, a choice) so the poses and the recipe come back after a reopen and
   Propose gives the same lift. OK? (The alternative – only the proposed motions are saved – loses the user's poses.)
3. **Touching up a crane's bars on the strip** (pick 2's last half): with 0572c's bars that is a drag in a crane's lane.
   In 0611, or read-only lanes in 0611 and touch-up in the editor (0572c's window) as today?
4. **The lesson step.** The task row asks for a "crane lesson step", but the crane lesson (`lessons/crane.py`) is the
   tower crane's build (import, joints, animation …) on the set "crane": a multi-crane lift does not fit there. The set
   "lifting" has the short workspace lesson `ws_lifting` (switch, Place a crane, back). **Recommendation:** no lesson
   step (the new tour set `lifting_multi` has no lesson, so the rule does not ask one); or, if wanted, one step in
   `ws_lifting` after "Place a crane". Lead's call.
5. **Where the button sits:** 8 Lifting plan > Rigging (recommended: the lift is hooking + motion), or Lift path.
6. **A third crane:** 0609 calculates 1–3 hooks; the strip and the colours take 3 (three colours in `CRANE_COLOURS`).
   The tour and PC check use two. Enough?
