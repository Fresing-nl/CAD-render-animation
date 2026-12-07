# 0545 – Lifting G2a: the gear canvas, top-down – each piece snaps in below, one calm node look, a big gear strip

**Who:** worker · **Status:** running (6 Dec) · **Branch:** `claude/dreamy-tesla-myfj7h`
**Started by:** lead, 6 Dec 2026 (study 0503 picked 5 Dec 17:17 – all ★ + notes a–c) · **Model:** Opus · effort High
**Area:** new `fresing_render/core/gear_layout.py` (no Blender: layout, snap rules, remove rules – the study's
`topdown.py`), new `fresing_render/blender/gear_nodes.py` (the node tree, the nodes, our drawing layer, the gear strip),
new `fresing_render/blender/ops_gear_nodes.py`, **`core/lifting_set.py`** (the format additions below) +
`tests/test_lifting_set.py`, new `tests/test_gear_layout.py`, `tests/test_gear_nodes.py`, a new real-app test
`tools/ui_test_gear_nodes.py` (+ its lines in `tools/ci_real_app.py`: `TESTS`, `MIN_CHECKS`, the lightest `GROUPS`
entry – add only), `__init__.py` module lines (add), `tests/data/compat/fields.json` only if you add a saved field.
**Not:** the gear window, its cards and the load's 3D view, Put on the load, the lifting points picked in the preview
(0546); the pictures themselves (0544 – you use its interface); the plan sheet (0547); folding repeated legs "× 4"
(pick 4 – 0548, later; keep the layout able to do it); the function list / tour stop / PC-check line / guide (0546 –
nobody can open the canvas before the window exists); `prefs.py` / `ui_settings.py` (the Colours chain); the user's
own node editors and theme.

## Owner's picks (study 0503, 5 Dec 2026 17:17)

`0503 pick: 1 compact · 2 click-strip · 3 app · 4 fold` **+ his notes (must-haves in this task):**
- **Pick 1 = compact node:** picture + one line ("Bow · 30 %") + the status dot; the values stay in the "Gear" side panel.
- **Pick 2 = click-strip:** click a node, then a picture in a gear strip beside the canvas – the piece snaps in below (or
  in between); Shift+A with search and a drag still work.
- **(a) "the menu to select the lifting gear in preview is not large enough"** → the gear strip gets **bigger pictures
  and its own width** (study's strip: 58 px with letters). Pictures ~72–96 px at 100 % with the name under each, grouped
  (Hooks and fixed points · Links and shackles · Legs and slings · Hoists and swivels · Spreaders · Lift points · My
  items), its width remembered. **The nodes stay compact.**
- **(b) "not a fan of all the colours for the nodes"** → **one calm node look for every kind**: no body tinted by kind,
  no custom colour, the start node like the others. **Colour only where it means something:** the status dot (green /
  amber / red), the use % in amber / red over its limits, a refusal in red, the snap mark. This replaces 0478's pick 5 A
  (body tinted by kind, start in the app colour).
- **(c)** lifting points picked in the small 3D preview → 0546 (the window). You only keep a lift-point node selectable
  from outside (0546 calls it).
- **Pick 3 = "app"** (0544 makes the pictures) · **pick 4 = fold** (later, 0548).
- The lead's notes on the pick page (4 Dec): the node picture is small at 100 % (34 px – check it is readable; the
  study's numbers: compact rows 84 apart, 8.7 rows fit); **the refusal text beside the mouse must wrap, not run off the
  canvas**; the window layout is 0546's.

## Read first

- CLAUDE.md sections 2, 6 (projects keep choices; compat fields), 8
- `tasks/0503-study-gear-nodes-top-down.md` – the whole report; the prototype on `main` in **`tasks/0503/`** – start
  from it: `topdown.py` (layout + rules, 32 tests in `test_topdown.py`), `canvas.py` (socket-less nodes, our lines, the
  end-of-move tidy-up, undo), `sets.py`, `drive.py` (the 28 real-app checks), `window.py` (only to see how the canvas
  sat in the window)
- `tasks/0478-study-gear-node-editor.md` (where the tree lives, delete-at-save, the click hook) and its prototype on
  branch `claude/charming-clarke-9kkdhu` (`tasks/0478/gear_nodes.py`)
- G1: `core/lifting_set.py` (`Graph`, `KINDS`, `TITLES`, `MAX_OUTS`, `problems`, `rate`, `template`, `TEMPLATES`,
  the graph text, `pos`), `core/lifting_gear.py` (`list_catalogue` – the strip's items incl. the user's own),
  `tasks/0479-lifting-g1-gear-core.md` ("What G2 and G3 must wire")
- 0544's brief (`tasks/0544-gear-pictures.md`) – the picture interface you call
- `blender/quiet.py` `swap` (how the app swaps one of Blender's draw functions), `blender/lock.py` (Client view)

## Do

1. **G1's format** (`core/lifting_set.py`, additions only – a 1.1 set file stays readable both ways):
   - **a node hung by two** (a spreader or frame on two legs) – today "Two ways meet again …"; an **in-port per top
     padeye** so the order is known; `problems` / `rate` / the solver accept it (the frame's legs share the load by
     geometry as G1's spreader does – say in the report what G1's maths does with it);
   - **children order = port order** (links without a port keep their order in the list);
   - **`pos` is no longer used** – keep reading it, never require or write it;
   - a group's inner set needs a start (G1 already asks); the master link takes 2 below (a 3-leg set needs a quad set
     – the message says so).
2. **`core/gear_layout.py`** = the study's `topdown.py` made real: `slots` (rows by depth, children centred, a node hung
   by two centred under both, branches packed), `decide` (below · in between · refused, with 0478's plain messages),
   the remove rules (in a chain the rest moves up · with several below it goes with its branch · the start stays), the
   "× n" fold left open for 0548. Its 32 tests and more: every template, the study's sets, a spreader under a spreader,
   41 and 190 nodes – no overlap, no crossing, centred.
3. **`blender/gear_nodes.py` / `ops_gear_nodes.py`** = the study's canvas made real: the "Lifting gear" tree with
   **socket-less nodes** (Blender's links never used), layout after every change, **our elbow lines** (`POST_VIEW`,
   only in this tree), the **end-of-move tidy-up** (`window.modal_operators`, a timer that waits while a transform
   runs), the **snap mark and the outcome beside the mouse while dragging** (wrapped, inside the canvas), **one undo
   step per snap** and **"the text wins" after Ctrl+Z / Ctrl+Shift+Z** (keep a test of `ed.undo` from a timer after
   `undo_post`); **find the extra empty Ctrl+Z step the study saw once and remove it**; X / Ctrl+C / Ctrl+V by the
   rules; the Client view read-only (a drag is put back); **`ON_CLICK`** hooks (a clicked node's id – 0476b wires them);
   **our own Home** (fit, up to 100 %); where the tree lives: the set's text on the load is the truth, the canvas tree is
   made from it (decide delete-at-save or derived, as 0478's open point says; a saved field → `fields.json`). Give 0546
   an interface: `canvas(area, load)`, `select_node(id)`, `selected()`, `add(kind, under=id)`, `on_change` hooks.
4. **The calm compact node (pick 1 + note b):** picture + "name · use %" + dot. The picture drawn by **our own layer**
   (one batch per picture – the study's fast way; Blender's icon per node was too slow at 190 nodes) from
   `gear_pictures.texture(kind, node, 128)` (0544) – **until 0544 has merged**, call it through a small guard that falls
   back to a plain grey square; if 0544 merges before you take the owner's pictures, merge `main` first and use it.
   **Blender draws every Python node's title bar in one red** (the study's open point – route 1 cannot colour it per
   node): find a calm way – e.g. a node base class Blender draws with a neutral theme colour, the header hidden with our
   own title line in our layer, or a neutral strip drawn over it if that holds at every zoom, collapsed node and
   selection – **never by changing the user's theme or any user-wide setting** (their Shader / Geometry editors stay as
   they are). Write in the report what you tried and what each cost in ms.
5. **The gear strip (pick 2 + note a):** in the node editor's toolbar region beside the canvas (the study's place):
   pictures from `gear_pictures.icon_id(kind, node, 256)` (or our layer) at ~72–96 px at 100 % with the name under each,
   2 columns, grouped as above, the user's own items under "My items" (`list_catalogue(user_items)`); its width set by
   us at open and **remembered when the user drags it** – without `prefs.py` / `ui_settings.py` (a small JSON of its
   own under `<config>`, or the window's own screen data – say which); a click on a picture with a node selected =
   snaps in under it (or in between / refused in words), one Ctrl+Z; with nothing selected: "Click a piece of the set
   first – the new piece hangs under it." Hover = the item's name + WLL as a tooltip.
6. **Speed** (web machine, software drawing, the study's way of measuring): a drop → drawn ≤ 50 ms at 41 nodes,
   ≤ 150 ms at 190 nodes, with the calm look, our pictures and the strip shown. Report before / after.
7. **Tests:** `test_gear_layout.py` (pure Python), `test_gear_nodes.py` (bpy module: canvas ↔ text without loss for every
   template and the study's sets, snap / in between / every refusal, a move with its branch, the remove rules,
   register / unregister / register, save + reopen, a file without the tree types, a Shader editor untouched),
   `tools/ui_test_gear_nodes.py` (real app: the study's 28 checks that do not need the window – Ctrl+Z after a snap / X /
   a move / a strip click, the drag mark, the Client view).

## Pictures for the owner's OK – before you claim

2560 px wide + 100 % crops (look at a contact sheet yourself first and name what looks wrong): (1) the 0478 (b) set
(8 rows) at 100 % in the calm look – no kind colours, no red title bars; (2) the same with one node amber and one red
(the only colours); (3) the gear strip at 100 % and 200 %, with a node selected; (4) a drop in progress with its mark and
its message, and after; (5) a refused drop with a long message (wrapped); (6) a set with a frame hung by two legs. Push
them to `tasks/img/0545_*`, list them in the report and say **"WAITING FOR YOU: pictures"** – the owner may want the
look or the strip changed. His reply goes into the report.

## Done when

- [x] G1's additions (hung by two, port order, `pos` unused) with tests; a 1.1 file read both ways
- [x] the canvas as above; the calm look (no kind colours, no red title bar); the strip with big pictures, its width
      remembered; one undo step per snap, text wins, no empty step; Client view; `ON_CLICK`; our Home
- [x] times ≤ 50 / ≤ 150 ms (web machine) in the report; tests as in step 7 green locally
- [x] the owner's OK on the pictures (his reply in the report)
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      ("nothing to open yet – the canvas comes with the gear window, 0546") and the interface 0546 calls
- [x] TASKS.md: this row done; the Lifting lane line updated (0546 can start once 0544 has merged too)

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

**Chat / date:** Claude Code on the web, 5–6 Dec 2026. No subagents (the canvas files are one tight piece; the
independent tests of the layout rules were written from the brief before the canvas).

**What changed (so far – before the owner's OK on the pictures):**
- `core/lifting_set.py` (G1 additions): a frame can hang from two legs (a link's `in` = which top padeye), children
  read in port order, `pos` no longer read or written, the master link takes 2 below it and its "full" message adds
  that 3 or 4 legs need a quad set; a lookup index so `node` / `outs` / `ins` stay quick at 190 nodes.
- `core/gear_layout.py` (no Blender): the top-down layout (rows, columns, a frame hung by two in the middle of its
  legs), where a drop or a moved node lands and why not, the strip's groups and tooltips.
- `blender/gear_nodes.py` + `ops_gear_nodes.py`: the canvas – socket-less nodes in a "Lifting gear" tree derived from
  the load's text (`fr_gear_set`), one calm look (Blender's red title strip covered in the node's own colour, the
  user's theme untouched), our own lines, picture + "name · use %" + a dot (amber from 80 %, red from 100 %; a hook
  shows its own use of its own WLL, the set's is in the header), the snap mark and the outcome beside the mouse
  (wrapped, kept inside the canvas), a tidy-up after every change, one undo step per snap (Blender's half-done Add /
  Move steps passed over, a refused drop's step taken back), the text wins after Ctrl+Z / Ctrl+Shift+Z, X / Ctrl+C /
  Ctrl+V by the snap rules, the Client view read-only, a collapsed node opened again, our own Home (fit, at most
  100 %), the gear strip in the node editor's toolbar region (pictures 96 px at 100 %, 2 columns, 4 groups; width set
  when it opens and a dragged width kept in `<config>/fresing_gear_strip.json`; a click with a node selected snaps the
  piece in – one Ctrl+Z; with none: "Click a piece of the set first – the new piece hangs under it."; hover: name + WLL).
  Pictures from 0544's `gear_pictures.texture(kind, node, 128)` (strip: 256) – `main` merged at 0.2.387; a made
  picture is asked once per node (`_NTEX`, dropped when the set's text changes, on load and at unregister).
- **Interface for 0546:** `canvas(area, load)` · `select_node(id)` · `selected()` · `add(kind, under=id)` → `Added(ok,
  id, message)` · `home(area)` · `graph(load)` / `set_graph(load, g)` · hooks `ON_CHANGE(load, graph, what)`,
  `ON_CLICK(id)`, `LOAD_INPUT(load) -> (kg, angles)`.
- `tests/data/compat/fields.json`: `fr_gear_set` choice; `fr_gid`, `fr_from`, `fr_gear_load` derived.

**Tested and measured (web machine, 4 cores):**
- `test_gear_layout.py`, `test_gear_nodes.py` (29), `test_lifting_set*.py`, `test_lifting_snap*.py`, `test_panels.py`,
  `test_compat_fields.py`: 311 passed.
- Real app `tools/ui_test_gear_nodes.py` (Blender 5.2.3 under xvfb, 2560 x 1440): 36 / 36 checks (new: the nodes and
  the strip show 0544's made pictures, not the stand-in; the test waits for them before each picture; 7 Dec: the
  node pictures are 48–56 px and fit in their nodes; no name or use % is cut short, calm and with a load).
- A drop with its redraw, best of 3: **41 nodes 30.8 ms** (≤ 50), **190 nodes 27.8 ms** (≤ 150) with grey squares.
  Before the lookup index: 157 ms at 190 nodes. With 0544's real pictures: 41 nodes 44.6 ms – asking `gear_pictures`
  for every node at every draw; with the picture kept per node: **41 nodes 37.8 ms, 190 nodes 34.8 ms**.
- Bigger node pictures (owner 7 Dec): picture 34 → 52 px (the test read 54 px on its screen), node 176 x 63 →
  212 x 70 px, column step 196 → 232, row step 84 → 96. A drop with its redraw, best of 3: before **41 nodes 37.8 ms,
  190 nodes 34.8 ms**; after **41 nodes 34.8 ms, 190 nodes 34.5 ms** (same machine; the runs spread up to 46 ms).
  At 196 px wide "Spreader 2 eyes · 62 %" was cut to "Spreader 2 e…" (caught by the new check): hence 212.
- Faults found by the real-app test and fixed: after Ctrl+Z onto Blender's half-done Add-node step the tidy-up snapped
  the node in again (a loop that also wiped the redo steps); the size factor counted the UI scale twice (everything
  doubled at 200 %); a click on a title strip's left end collapsed the node; a just-dropped node showed Blender's red
  title and no picture; Blender's node sidebar was open; a simulated Ctrl+Z left Ctrl "held" in the test.

**Pictures for the owner (`tasks/img/`, each as the whole screen `_screen.png` and the canvas at 100 % `_100.png`;
retaken 6 Dec after merging `main` 0.2.387 – with 0544's real gear pictures in the nodes and the strip; retaken again
7 Dec after merging `main` 0.2.389 – with the bigger node pictures):**
1. `0545_1_set_calm` – 0478's (b) set (8 rows), the calm look
2. `0545_2_set_amber_red` – the same with a load: one amber (80 %), one red (104 %)
3. `0545_3a_strip_100` / `0545_3b_strip_200` – the gear strip at 100 % (hover on Swivel) and at 200 %, a node selected
4. `0545_4a_drop_in_progress` / `0545_4b_after_drop` – Shift+A → Lift point carried onto shackle D (mark + message), and after
5. `0545_5_refused_long_message` – a chain leg dropped on a master link that already holds its 2 legs: the long reason
   in red, wrapped
6. `0545_6_frame_hung_by_two` – a spreader hung by two legs, each line to its own top padeye

**Owner's reply on the pictures (7 Dec 00:4x):** "OK, but bigger node pictures" – done above (52 px), all eight retaken.
**Owner's OK on the retake:** lead 7 Dec: "52 px pictures as the owner asked, shot 5 right; the owner's OK stands."
After merging `main` 0.2.397 (0551f remade every gear picture: shape version 2) the pictures were taken again: only
anti-aliasing pixels at picture edges differ (5,600–12,400 px of 3.2 M), nothing to the eye – the reviewed ones stay.
The real-app test on the merged code: 36 / 36, drop 33.3 ms at 41 nodes, 33.1 ms at 190.

**Owner's check:** nothing to open yet – the canvas comes with the gear window, 0546.

**Open points / follow-up tasks:**
- Released as **0.2.398** (7 Dec): main fast-forwarded to 74906c2, reuse run 47783527755 published it, the old
  version updated itself on Windows, offered to the apps. Runs: 4 lane runs (1 red, below), one `[full run]` green
  (47720578810 – 239 min, mostly waiting at 3 jobs wide while the slots were full), the merge + version run full
  (47777760511, 37 min – `main` had brought a core file), then the reuse. The claim waited ~4 h for others' merges.
- GitHub runs: lane run 1 red (the real-app test assumed where Blender puts a new node under the mouse – wrong on GitHub's 1800 x 2600 screen; it now reads it); the drag message now sits beside the carried node, not over its name.
