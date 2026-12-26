# 0546 – Lifting G2b: the Lifting gear window – cards, the canvas, the load's preview where you click the lifting points, Put on the load

**Who:** worker (web) · **Status:** running (from 7 Dec) · **Branch:** `claude/task-0546-cad-render-6l7jp5`
**Started by:** lead, 6 Dec 2026 (study 0503 picked 5 Dec 17:17 – all ★ + notes a–c; 0458 / 0478's G2b) · **Model:** Opus · effort High
**Area:** new `fresing_render/blender/gear_window.py`, `blender/ops_gear.py`, `blender/ui_gear.py`, new real-app test
`tools/ui_test_gear.py`; **`blender/lifting_rig.py`** + `blender/ops_lifting_rig.py` (the rigging reads a set: Put on
the load), one button in **`blender/ui_lifting.py`**; shared, add only: `ops_setup.PAGE_MARKS`, `panels.SIDE_MARKS`,
`lock.ALLOWED`, `props.py`, `__init__.py`, `core/places.py`, `core/functions.py`, `blender/tour.py` (the `lifting` set),
`pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, `docs/USER-GUIDE.md` + `docs/img/`,
`tests/data/compat/fields.json`, CHANGELOG / versions.
**Not:** the canvas, its layout, nodes and gear strip (0545 – you call its interface; a fault there → fix it in
`gear_nodes.py` only if small, else a line in the report); the pictures (0544); the plan sheet's gear list (0547);
"× 4" folding (0548); hoists in an assembly (G3); slings wrapped round a part (0504's builds) and own gear in a few
clicks (0505's builds) – both after this; `prefs.py` / `ui_settings.py`.

## Owner's picks (study 0503, 5 Dec 2026 17:17; 0478 picks 4 Dec)

`0503 pick: 1 compact · 2 click-strip · 3 app · 4 fold` **+ his notes:** (a) a bigger gear strip with its own width
(0545 built it – check it in the window); (b) one calm node look (0545); **(c) "in the little preview of the lifting you
should be able to select the lifting points" → this task: a click in the window's 3D view of the load picks a lifting
point.** 0478's picks that stand: **window A** (cards on top, canvas left ~60 %, the load right – study 0503 step 5:
1715 × 978, canvas 1026 × 761, works with the compact node), **4 A** the Client view read-only.

## Read first

- CLAUDE.md sections 2, 6 (new panel, PC-check line, tour stop, function list, guide, compat fields), 8
- 0545's and 0544's reports (the interfaces: `gear_nodes.canvas(area, load)`, `select_node`, `selected`, `add`,
  `on_change`, `ON_CLICK`; `gear_pictures.icon_id` / `texture`)
- `tasks/0503-study-gear-nodes-top-down.md` steps 1 + 5 and `tasks/0503/window.py`; `tasks/0478-study-gear-node-editor.md`
  (the window: `ops_setup.open_window` with mark `fr_gear`, `PAGE_MARKS`, `SIDE_MARKS`, the timer steps, our header
  line) and its "G2b" row; `tasks/0458-study-lifting-gear-builder.md` (G2 row, the lead's additions)
- G1 "What G2 and G3 must wire" in `tasks/0479-lifting-g1-gear-core.md`: `template`, `problems`, `rate`, `words` /
  `weakest`, `lifting_library.write_set` / `graph_of`, `lifting_snap.LiftPoint`, `place` / `place_spreader` and
  `Placed` (`snaps[...].frame`, `lengths`, `tilt`, `slack()`, `words`, `notes`, `rating`)
- `blender/hover.py` (`cast`, the face under the mouse, `start` / `on_event` / `pick` for a click picker),
  `blender/lifting_rig.py` (today's Rigging: built-in sling sets, `fr_rigging`, take off), `blender/ui_lifting.py`

## Do

1. **The window (A):** Fresing > 3 Lifting > Rigging gets **"Lifting gear…"** (one `big()` button; the place via
   `places.py`); it opens a window of its own (`fr_gear`): the **cards strip on top** with pictures (`TEMPLATES` + the
   user's saved sets from Mine / Department / Company), **the canvas left** (0545), **the load's 3D view right**. Under
   the canvas the set's `problems` in words and its rating (`rate`, `words`, `weakest`). Use once (on this load only,
   stored in the project) / **Save to my library** (Mine / Department / Company – `write_set`) / Load a saved set
   (`graph_of`, a 1.0 sling too). The window reopens where and how big it was (the app's way for windows).
2. **Note (c) – lifting points picked in the small 3D view:** hovering a round hole or a padeye's eye on the load lights
   it (the app's hover look, `hover.py`); a click makes a **lifting point** (`LiftPoint` from the round face: centre,
   axis, Ø, plate thickness) and gives it to **the selected lift-point node**, or else to the next lift point without
   one; numbered markers on the load and the same number on the node; a click on a lift-point node lights its point,
   a click on a marker selects its node (both ways); Remove on a point; refusals in words beside the mouse ("Not a round
   hole – click inside a hole or the eye of a padeye", "This hole is already lifting point 2", "The set has 4 lift points
   – add one in the canvas first"); one undo step per point. A padeye on a merged object (0341's "one object per
   sub-assembly") must still give its Ø and plate thickness – test it. Eye bolts: "in the plane of the eye only" (G1's
   open point). Works with the mouse in that small view only; the main 3D view keeps its own clicks.
3. **Put on the load** (one undo step): `place(...)` / `place_spreader(...)` with the picked points, mass and CoG; the
   gear drawn on the load with G1's shapes at `Placed.snaps[...].frame`; `Placed.words` amber / red on the nodes and
   under the canvas; **today's Rigging reads the set** (`lifting_rig.py`: a set replaces the built-in sling set; the
   built-in sling sets become templates of the same window; take off as today; an old project's built-in rigging still
   opens – no conversion before the baseline).
4. **Client view:** the window opens look-only (canvas read-only from 0545, no picking, no Save); the operators that may
   run go into `lock.ALLOWED`.
5. **Function entry** `lifting.gear` (family lifting) + guide anchor; **tour stop** in the `lifting` set (card "Hoist + 2
   legs" → a click in the strip snaps a swivel in → 2 points picked in the preview → Put on the load; check = nodes,
   points, all green); **PC-check line** `lifting.gear_window` (open, a card, a strip click, Ctrl+Z, two points picked,
   Put on the load, `ctx.metric` of a drop → drawn at ~40 nodes); **guide section "The Lifting gear window"** with
   pictures (`tools/guide_screens.py`); tooltips on every button; `fields.json` for the new saved fields.
6. **Real app** `tools/ui_test_gear.py`: the window opens and lays out (the study's 2.7 s), a card, the strip, a drop, a
   refusal, Ctrl+Z, points picked (both ways), Put on the load, take off, Save + Load a saved set, the Client view.

## Pictures for the owner's OK – before you claim

2560 px wide + 100 % crops: (1) the whole window with the 0478 (b) set (tall, 8 rows) on an invented skid; (2) the gear
strip in the window at 100 %; (3) the preview with a hole lit under the mouse, and with 4 points picked and numbered;
(4) a refused click with its words; (5) after Put on the load, close up; (6) the Client view. `tasks/img/0546_*`, listed
in the report, then **"WAITING FOR YOU: pictures"**; his reply goes into the report.

## Done when

- [x] the window A with cards, canvas, problems / rating, Use once / Save / Load; lifting points picked in the preview
      both ways; Put on the load in one undo step; Rigging reads a set; Client view look-only
- [x] function entry, tour stop, PC-check line, guide section + pictures, tooltips, `fields.json`; `tools/ui_test_gear.py`
- [x] the owner's OK on the pictures (his reply in the report)
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      (≤ 5 steps on his PC: 3 Lifting > Rigging > Lifting gear…, a card, a strip click, two points in the preview, Put
      on the load; the window on his second monitor; the PC-check metric on his RTX 3090)
- [x] TASKS.md: this row done; the Lifting lane line updated (0547 and 0548 briefs next – lead; 0504 / 0505 builds
      and G3 can be briefed)

**Running beside it now (lead 6 Dec 01:0x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.378): **0515** `lock.py`, `props.py`, `quiet.py`, `queue.py`, `ui_motion.py`
- green, waiting for the claim: **0502** `prefs.py`, `ui_settings.py`, `joint_show.py`, `core/joint_arrows.py` ·
  **0523** `form_window.py`, `props.py` · **0514** `props.py`, `queue.py`, `video.py`, new `finish_view.py` · **0480c**
  `form_window.py`, `props.py` (waits for the owner's OK on its pictures)
- full runs: **0526**, **0527** (`lock.py`), **0528**, **0531** (`paths.py`, `kinds.py`, …), **0507** (`form_window.py`),
  **0536a** (new `core/units.py`; one-line `_mm()` changes in several files, `blender/lifting.py` among them)
- **0532a** (from 6 Dec 00:18): `flex.py`, `joints.py`, `tracks.py`, `spool.py`
- **None of them touches** `core/lifting_set.py`, `core/lifting_shapes.py`, `core/lifting_snap.py`,
  `core/lifting_library.py`, `blender/lifting_rig.py`, `ui_lifting.py`, `lifting_plan.py` or any `gear_*` file (6 Dec 01:0x).
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py` `TESTS` / `MIN_CHECKS` / `GROUPS`, `__init__.py` module lines, `props.py`
  additions, `lock.ALLOWED`, `blender/tour.py` new stops): add only; whoever merges second adds one more to the counts.
- **0544 / 0545 / 0546 (this lane):** 0544 and 0545 run beside each other – 0544 owns `core/lifting_shapes.py` (add only)
  and the picture files, 0545 owns `core/lifting_set.py` and the canvas files; 0546 starts after both have merged.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 6–8 Dec 2026. Released as **0.2.419**.

**What changed:**
- **The Lifting gear window** (`blender/gear_window.py`, `ops_gear.py`, `ui_gear.py`; mark `fr_gear`): "Lifting gear…"
  in 8 Lifting plan > Rigging opens it for the active load – the cards strip on top (6 cards with 0544's pictures, own
  rigging sets, Load a saved set, Save to my library…, Use once, Put on the load, Take off, Close), 0545's canvas on the
  left with the words under it, the load's own 3D view on the right. Reopens at its place and size.
- **Lifting points in the load's view:** the hole under the mouse is lit with its Ø and the point it becomes beside the
  mouse; a click gives the selected lift node (else the next free one) that hole; numbered markers; a marker click
  selects its node, a node lights its point; Remove; one undo step per point; refusals in words beside the mouse ("Not a
  round hole …", every point taken, no set). A ray straight along a hole's axis (the hole looks empty) is found too
  (`_through_hole`). A padeye on a merged object gives its Ø and plate from its own round face (`core/gear_points.py`);
  eye bolts get their note.
- **Put on the load** (one undo step): the set read as Rigging's gear (sling legs, shackles, spreader), the load hung
  on its picked points and drawn; the words (rating, tilt, each shackle's jaw against its plate). Rigging's Hang on the
  hook uses the set; Take off; Use once.
- **Client view:** look-only (cards, clicks and Put on refused by poll; open / close in `lock.ALLOWED`).
- Function entry `lifting.gear` (guide anchor `lifting-gear-window`), tour stop `lifting_gear` (the IBC on "Hoist + 2
  legs", a swivel snapped in under the hoist, 2 eyes, Put on), PC-check line `lifting.gear_window` (2 metrics), guide
  section "The Lifting gear window" with a picture, real-app test `tools/ui_test_gear.py` (group motion), fields.json,
  CLAUDE.md layout lines.

**Tested and measured (web machine, 4 cores, no graphics card):**
- `tests/test_gear_window.py` 9 + `tests/test_gear_points.py` 11 pass; the 10 lifting tour stops pass (5 min).
- Real app `ui_test_gear.py`: 44 / 44 checks (one window, all the clicks above simulated, real Client view switch).
  The window's first layout under xvfb took 4.9–7.7 s (software drawing; no limit in the brief – please look on your PC).
- PC-check line on the bpy module: card to drawn gear 0.12 s; a drop on a set of 41 nodes 4 ms.
- GitHub runs: 4 test runs. 47841162633 (full, red: the PC-check line's `since=` was newer than the branch's version –
  a stamp, no test failed); 47894648947 (full, red in "real app motion": my own zoom check asked for exactly 100 %, and
  GitHub's virtual screen opened the window at 1735 × 1301, so 0478 (b) showed at 96 % – the words were still at the
  panel's size and no name was cut; the check now tests the owner's words: text ≥ the panel's, nothing cut, tree ≥ 90 %;
  cancelled by the fix's push after that failure); 47927456841 (full, green – it ran 2 jobs at a time behind other
  tasks' runs, ~3 h); 48004812890 (merge of main + 0.2.419: green, full because I settled two test-list conflicts in
  `tools/ci_*` by hand). The claim took ~8 h of waiting: seven other tasks took it, each within seconds of it coming
  free. Then main's reuse run 48010083597 published 0.2.419 (release, old-version update on Windows, offered: green).

**Pictures** (`tasks/img/0546_*`, each `_screen` = the whole 2560 px screen, `_100` = the window or a part at 100 %):
1. `0546_1_window` – the whole window with 0478 (b) on the pump skid (and `0546_1b_window_four_points` with its 4 points);
2. `0546_2_strip` – the cards strip;
3. `0546_3a_hole_lit` – a padeye's hole lit; `0546_3b_four_points` – 4 points numbered;
4. `0546_4_refused` – a click beside the holes, refused in words;
5. `0546_5_put_on_view`, `_5b_put_on_window`, `_5c_put_on_close` – Put on the load ("Hoist + 2 legs" + 4 points on a
   spreader card, close up);
6. `0546_6_client_view` – the window in the Client view.

**Owner's OK on the pictures:** 7 Dec 19:3x – "OK, with two fixes. (1) A set whose rating is below the load (e.g.
"Rating 5.00 t · load 6 t · limited by hoist", the chain hoist at 120 %) must not get the green tick, neither in the
canvas header nor in the words under it: use the warning look the over-80 % lines already use, red over 100 %, and add a
test for it. (2) The node text in the canvas is too small on a 2560 × 1440 screen at 100 % (~7 px). Make the node words
at least as large as the panel's normal text, sizing the nodes to fit, and keep 0545's bigger pictures. The other object
in the load's view (the container) is fine, leave it. Retake 1_window, 1b and 5b."
- **Fix 1:** the set's summary carries a state (`gear_nodes.STATE["summary_state"]`, `summary_look()`): the tick only
  below 80 % of the rating, the warning sign from 80 %, red (alert) when the rating is below the load; no load = a plain
  line. Canvas header and the window's words both use it. Test `test_the_summary_has_no_tick_when_the_load_nears_or_passes_the_rating`
  (the same set at 50 / 90 / 120 % of its rating).
- **Fix 2:** the node words are drawn at 11 px (the panel's text) and never smaller when zoomed out (`TEXT`); the name
  on one line, the use % under it (amber / red), a long name over both lines (`node_lines`, test
  `test_node_words_on_two_lines_at_the_panel_size`); nodes 212 → 184 wide, column step 232 → 200, row step 96 → 92,
  Home's margin 30 → 14 px, pictures kept at 52 px; the window opens at 1800 × 1250 (was 1715 × 978; on the test
  screen it is held to 1881 × 1223 px) so 0478 (b) shows at 100 %. The real-app test checks it (zoom ≥ 0.97, no name
  cut); 0545's `ui_test_gear_nodes.py` still 36 / 36.
- Retakes: `0546_1_window`, `0546_1b_window_four_points`, `0546_5b_put_on_window` (`_screen` + `_100`).

**Owner's check:**
1. Open the test tour project, Go to the stop "Lifting: the Lifting gear window".
2. 8 Lifting plan > Rigging > **Lifting gear…**: the window opens with the IBC's set "Hoist + 2 legs" and 2 numbered points.
3. Move the mouse over another lifting eye's hole: it lights up with "Hole Ø… – click: lifting point …". Click it.
4. Press **Put on the load**: the gear is drawn on the IBC, the words show the rating and the tilt.
5. Close the window and open it again: it comes back at the same place and size.

**Open points / follow-up tasks:**
- 0478 (b) (a spreader beside legs on one hoist) cannot be put on the load yet: refused in words (Rigging's solver
  takes one path to the hook).
- The load's view is a normal view of the scene: other loads and their CoG markers show in it too.
- The window grows ~12 px per reopen on Linux (the kept size includes the frame; older behaviour of the output windows).
- The words area is short: with many problems the last lines are cut off below (scroll).
- Subagents: none.
