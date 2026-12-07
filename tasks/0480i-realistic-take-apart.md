# 0480i – Realistic take-apart: each part's own way out, in order, worked out in helper processes (0480 pick I + 0305's L)

**Who:** worker · **Status:** done (7 Dec, 0.2.402) · **Branch:** `ccr-ed4025d8-ai0n61`
**Started by:** lead, 6 Dec 2026 23:5x (study 0480 picked 4 Dec 20:35 – all ★) · **Model:** Opus · effort High
**Area:** new `fresing_render/core/freeways.py` (no Blender: free ways and the order), new `core/freeways_pool.py`
(helper processes, as 0474's clash helpers), new `blender/freeways.py` (meshes in, results back), `core/xviews.py`
(a kind **REALISTIC appended at the end** of the view kinds and its plan), `blender/ui_xviews.py` (the kind in the list
+ the part row's "Leaves together with…"), `blender/props.py` (additions only); new `tests/test_freeways.py`; appends
(`pccheck/checks.py`, `pccheck/heavy.py`, `core/functions.py`, `blender/tour.py` spindle + mill sets,
`tests/data/compat/fields.json`, `docs/USER-GUIDE.md` 4 Motion > Exploded views).
**Not:** screws unscrewing (0480j, after this task – leave a clean place for it: a fastener's way is its axis); the
animation step (0480f – a view of this kind plays through it like any view); the web page (0480g).

## Owner's picks (4 Dec 2026 20:35)

**I ★** – a realistic take-apart: each part leaves along its own free way (the direction it can move without hitting its
neighbours), in an order that works (outer parts first, fasteners before what they hold), each piece its own window on
the slider (start %, end %, like a lead-motion row). **0305's L** folds into the window's part row: Keep in place, Reset
this part, its way, **"Leaves together with…"** (a group that leaves as one).

## Today (lead's check on `main` 0.2.389)

- The 0305 study's prototype: `tasks/0305_proto/freeways.py` and `tasks/0305_page/freeways.json` on branch
  `task/0305-study-animation-exploded` (read it first: how it finds free ways, what it cost, where it failed).
- The 0480 study's sketch (`tasks/0480-study-exploded-views-window.md` ~l. 308 and its build table row 10): kind
  REALISTIC appended; the window's row; Heavy line `heavy.freeways` (expected / shown); spindle + mill tour stops.
- 0480c's `core/xviews.py` (`plan`, `explode_offsets`, `Row`, `rows_from_moves`) and `blender/xviews.py` (`big`, the
  stand-ins above ~20,000 objects); the kinds come from `_xv_kinds()` in `props.py` (~l. 5400) – add at the end,
  explicit numbers, an old saved kind reads the same (test).
- 0474's helper processes for the clash check (`core/clash*.py` + its pool) – the pattern to follow for heavy pure
  maths (owner 1 Dec: heavy calculation to helpers; Blender's own work stays on its main thread).

## Do

1. `core/freeways.py`: per piece the free directions (its round axis, ±X Y Z of its parent and the contact normals
   first), blocked by which neighbours; an order (outer / fasteners first, then what they freed); a per-piece window on
   the slider. Pure, tested on invented boxes / cylinders (a shaft in a housing, a cover held by bolts, a stuck part
   that has no free way → "no way out – stays", in words).
2. `core/freeways_pool.py`: the same in helper processes for big sub-assemblies; the main thread stays responsive;
   cancellable.
3. The window: kind **Realistic** in the Kind list; each part row shows its way + window, "Leaves together with…" picks
   a group; Keep in place / Reset this part as 0480c.
4. Measure on the spindle and mill test models, the stress model's sub-assemblies and one 100k-ship sub-assembly:
   time to work out, how many pieces got a way, how many are "stays" – and look at it: pictures 2560 px + 100 % crops
   at 0 / 50 / 100 %.
5. Fields: new names only; compat fields recorded.
6. PC-check line `motion.realistic` (Full), Heavy line `heavy.freeways`, tour stops in the spindle and mill sets,
   guide, function entry, tooltips.

## Done when

- [x] free ways + order + windows, pure and tested; helpers on big sub-assemblies
- [x] the window's kind + row; old views read the same
- [x] times and "stays" counts measured; pictures in `tasks/img/0480i_*`
- [x] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
- [x] TASKS.md: this row done; **0480j** (unscrew) can be briefed (lead)

**Running beside it now (lead 6 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green / merging: **0526** (`material_picker.py` 6 lines, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`, `ui.py`
  4 lines) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – waits for the owner's OK on its pictures
- started 6 Dec 23:4x: **0476a** (new `part_show` files; `joint_show.py`, `prefs.py`, `ui_settings.py` Colours tab) ·
  **0508** (`material_picker.py`, `ops_material_picker.py`, `ui_material_picker.py`, `core/libraries.py`,
  `blender/libraries.py`, `world.py`, `ui.py` strips) · **0516** (new `core/outputs.py`, `render.py`, `video.py`,
  `queue.py` output path, `ops_web3d.py`, `web3d.py`, `web3d_film.py`, `ui_web3d.py`, `core/web3d.py`, `web/fr_page.js`) ·
  **0524** (`ops_copy.py`, `copy.py`) · **0512** (new `travel_check` files, one call in `ops_web3d.py` and the
  save-for-sending places)
- this wave (briefed 6 Dec 23:5x): **0532b** (`blender/paths.py`, `core/paths.py`, new `tools/make_test_lay.py` + its
  test data) · **0480d** (new `anim_bars.py`, `ops_anim_bars.py`; reads `animation.py`) · **0480f** (`animation.py` a
  kind at the end, `states.py`, `turntable.py`, `sequence.py`, `ui_motion.py` step box, `props.py` additions) · **0480i**
  (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py` one row, `props.py` an item at the end of the view
  kinds) · **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks /
  welds / import / house / clash / measure files) · studies **0550–0553** (`tasks/` only)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (4 cores), 6–7 Dec 2026. Released as **0.2.402**.

**What changed:**
- **New kind "Realistic take-apart"** in the Exploded views window's Kind list (number 6, appended – old views read the
  same). Explode works out, per piece, a **free way out** and an **order that works**: rays both ways from points on
  each piece against the pieces still in place (`core/freeways.py`, no Blender). Ways tried in order: a fastener head
  first along its axis (only its head band is tested – a thread drawn into its hole does not stop it; a nut on its bolt
  never stops it), a round part along its axis, away from its two biggest faces, the target's ±X ±Y ±Z (outward
  first). Rounds: fasteners in a round of their own while any can go, then every piece with a free way; the biggest
  piece stays (the base). A hit counts only on a face that looks against the ray, so two parts drawn a little into
  each other (the stress model's gratings) separate. When a round frees nothing, the pieces left try a **short way**
  (2 x their length along it + their size) and go that far at most ("…, a short way"). A piece with no way **stays**
  and its row names what blocks it.
- **Windows on the slider:** round k of R moves in k/R … (k+1)/R of Shown; From / To give a piece its own window
  (kept as the row's choice, `win_set`); Reset this part gives back the worked-out one.
- **Leaves together with…** (pick a piece, a sub-assembly "as one", or On its own), **Keep in place** (it stays and
  still blocks), Spread changes only the distances (no ray cast again, `respread`).
- **Helpers** (`core/freeways_pool.py` on 0474's `clash_pool`): from 150 pieces the ray tests are shared out; the
  master keeps the facts, so the answer is the same with any number of helpers (tested); a modal job with progress and
  Cancel (Cancel ends the helper processes); the main thread keeps drawing.
- Saved: only the kind and the row choices (5 new FRExplodedPart fields, `fields.json` recorded); the ways are worked
  out again after a reopen or a model change.
- PC-check line **motion.realistic** (Full), Heavy line **heavy.freeways**, tour stops **exploded_realistic**
  (sequence set) and **realistic_mill** (mill set, at 50 %), mill lesson step 14 "Take it apart", function
  `poses.realistic`, guide section "Realistic take-apart", tooltips; `tasks/0480i/measure.py` (the measurements).
- Subagents: none.

**Tested and measured** (web machine, 4 cores, Blender as a Python module, Draft import, no graphics card):

| Model (target) | Pieces | Time | Out | Stays | Rounds | Helpers |
| --- | --- | --- | --- | --- | --- | --- |
| Spindle unit (test_sequence) | 12 | 0.08–0.11 s | 11 | 0 | 6 | 0 |
| Test mill (tour set) | 42 | 0.3 s (0.8 s with 2 helpers forced) | 41 | 0 | 5 | 0 |
| PC check Heavy machine, MODULE 01 | 272 | 0.8 s | 269 | 2 | 3 | 0 |
| PC check Heavy machine, whole | 2,992 | 9.9 s | 2,957 | 34 | 5 | 3 |
| Stress model, A60 walls | 100 | 0.3 s | 99 | 0 | 1 | 0 |
| Stress model, transformer | 262 | 1.4 s | 258 | 3 | 3 | 3 |
| Stress model, grating field | 864 | 4.7 s | 863 | 0 | 2 | 3 |
| Stress model, mezzanine deck | 3,604 | 21.7 s | 3,389 | 214 | 28 | 3 |
| Stress model, whole (11,228 parts) | 11,228 | 126 s | 9,671 | 1,556 | 83 | 3 |
| 100k ship (0465's generator), a cable tray run | 97 | 1.5 s | 79 | 17 | 7 | 0 |
| 100k ship, a deck pipe line | 294 | 2.5 s | 174 | 119 | 4 | 3 |
| 100k ship, a hull block | 1,019 | 6.1 s | 833 | 184 | 8 | 3 |

- Memory: the whole stress model +615 MB peak (1,083 → 1,698 MB); the Heavy machine +540 MB; a 300-piece sub-assembly
  +30–60 MB. Meshes are kept as float32 and dropped once the rounds are decided.
- Before the "face looks against the ray" rule the stress model's grating field kept 432 of 864 in place and the
  transformer 122 of 262; before the short way the whole stress model took out 3,447 (now 9,671) and the ship's deck
  line 30 (now 174) – the time went up from 72 to 126 s on the whole stress model (more rounds).
- What still stays: the ship's deck line – its flanges are drawn **without bolt holes**, so the 80 stud bolts run
  through solid steel (a fault of the invented test model, checked: no flange point within 27 mm of a stud's axis);
  the stress model's switchgear – cables drawn through the cabinet walls block the cabinets, and the terminals inside
  them stay.
- Tests: `tests/test_freeways.py` (13, invented shapes: cover on a block, peg found by the rays back, crossing bars,
  shaft in a bore with other facets, bolts first then the cover, a part shut in a box stays in words, a slanted cover,
  the short way, windows, the same answer in shards, spread), `tests/test_freeways_blender.py` (6, the spindle in Blender:
  ways, windows, slider, words, save + reopen, Keep, together, a typed window, helpers + Cancel). Local: those, the
  exploded-view tests, compat fields, functions, lessons, the tour (247 + its stops), the guide; the PC-check line and
  the Heavy line (scaled down) on this machine.
- Pictures (`tasks/img/0480i_*`): spindle and mill at 0 / 50 / 100 %, 2560 px (JPG) and 100 % crops (PNG), Cycles
  Draft on the processor.
- GitHub runs: 3 – the `[full run]` 47721384137 green (it waited ~4.5 h for runners: many tasks at once), the
  catch-up after merging main 47764958933 ran full (my hand-settled merge of `xviews.py` / `checks.py` and the step
  change) – one real-app check ("welds: Cancel stops the picker") failed once on the runner and passed 23/23 here on the
  same commit; its job was re-run and went green. While this session restarted the version claim (then 0.2.398) ran
  out and other tasks merged 0.2.398–0.2.401; claimed again as 0.2.402, merged main once more (version and counts by
  hand: Full 222, Heavy 25, tour 164) – the third run, 47815205260, ran full for that hand-settled merge.
- After the merge with 0480f: its step **Explode to <view>** keys each piece of a realistic view in the frames of its own
  part of the slider, and `plan_of` works out the free ways of a realistic view that is not the active one (test
  `test_a_step_plays_the_take_apart_round_by_round_also_when_another_view_is_shown`).

**Owner's check:** in the test tour, the stops "Spindle taken apart, realistic" and "The mill taken apart, halfway";
or open a project, Fresing > Exploded views…, + , Kind **Realistic take-apart**, **Explode**, drag **Shown** from 0 to
100 %: screws first (head first), then the outer pieces, each along its own way; click a piece – its row says its way
and its part of the slider. On a big model: how long the "Working out the ways out …" bar takes on your 24 cores.

**Open points / follow-up tasks:**
- 0480j (unscrew): a fastener's way is its axis (`Way.head` / `coaxial`), its window is its round's – turning can be
  added on that.
- Pieces that block each other in a ring (cables through cabinet walls, a stud through a flange without holes) stay;
  a later task could offer "leave together" for such pairs by itself.
- On a tall machine the distances stack far (the mill's screws, chip tray ~3 m out): `sequence._travels`' stacking; a
  later look could shorten them.
- The whole stress model (11k parts) takes ~2 min on 4 cores here: measure it on the owner's 24 cores.
