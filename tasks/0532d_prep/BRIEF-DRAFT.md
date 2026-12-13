# DRAFT – lead review (prep 0532d, 11 Dec 2026) – not a brief yet

# 0532d – Cable-lay L3: the bend and the pull along the whole cable, the cut-away that shows the touch-down

**Who:** worker · **Status:** open · **Branch:** `task/0532d-cable-along`
**Started by:** lead, <date> (study 0532 picked 5 Dec 23:53 – pick 3 warn ★, pick 4 stations ★, notes n1, n4, n6;
0550 rows 18 + 22; prep 0532d 11 Dec)
**Model:** Opus · effort High (piece C: Opus · Medium; piece D: Sonnet · Medium – see Design). (TASKS.md's row says
Medium; the prep found three checks to merge into one and the pull model across grips and heights – High.)
**Area:** new `fresing_render/core/lay_line.py`, new `fresing_render/core/sea_cut_fit.py`, new
`fresing_render/blender/lay_stations.py`, new `blender/cable_mark.py`, new `blender/ops_sea_cut.py`; `blender/paths.py`
(`_note`, `_new_cable_joint`), `blender/paths_sea.py` (`_notes`, `bends`, `numbers`, heights from `_Arrive.bed`),
`blender/kinds.py` (`mbr_checked`, `mbr_words`), `blender/spool.py` (`tightest_wound`), `blender/surroundings.py`
(`_cable_box`, the cut key), `blender/sea_settings.py` / `ui_sea.py`, `blender/animation.py` (one hook at the end of
Build), `blender/ui_paths.py`, `blender/ops_paths.py`, `blender/joint_show.py` (a cable joint's label), `core/callouts.py`
(fields), `props.py` (fields of DESIGN 8); `tools/make_test_lay.py` + `tests/data/test_lay.step` +
`fresing_render/data/test_lay.step` (if question 1 = clean); new `tests/test_lay_line_core.py`, `tests/test_lay_stations.py`,
`tests/test_sea_cut_fit.py`, `tests/test_cable_joint_place.py`; appends to `pccheck/lines/motion.py`,
`core/functions/offshore.py`, `blender/tour_sets/sea_cable.py`, `docs/USER-GUIDE.md`, `docs/SEARCH-WORDS.md`,
`tests/data/guide_questions.json`, `tests/data/compat/fields.json`.
**Not:** a curved route, bends on the seabed, layback / tension steps during a lay (0532f); the second end over the
quadrant (0532g); friction; dynamic tension; a cable coloured by its pull; the lesson (0535 – its steps in the report);
the private demo vessel (never copied).

## Owner's picks – read first

Study 0532's picks table (top of `tasks/0532-study-one-continuous-cable.md`): **pick 3 = warn ★** – the smallest bend is
checked along the whole cable, a warning names where, Build does not refuse; **pick 4 = stations ★** – the pull at every
station (start of the line, each tensioner, chute top, touch-down) in the panel and as lay-data-label fields; **n1** the
carousel's inner turns and the loading arm are checked; **n4** the pull steps at each of the two tensioners; **n6** the
sea cut-away keeps the touch-down in view. **0550 row 18:** "Tightest: R … at frame … (where)" + a red mark in the view;
**row 22:** a brought winch's cable arrow sits at the crane's base – repeated and explained by the prep (DESIGN.md
"What was measured", section 6). Prep answers (owner, <date>): 1 <…> · 2 <…> · 3 <…> · 4 <…> · 5 <…> · 6 <…> · 7 <…>
(questions at the end of `tasks/0532d_prep/DESIGN.md`).

## Today (prep's check on `main` 0.2.470, 11 Dec – re-check; 0532c merges before this task starts)

- Read `tasks/0532d_prep/DESIGN.md` first: the measured numbers, the design, the risks. Its probes run on any web
  machine (`probe_table.py` on the prep branch).
- The MBR is checked in three places that do not know each other: the wheels in `paths._note` (the tightest one
  only, rollers never, the 10 × Ø default only on a sea cable and only on what it bends round), the chute's end and the
  touch-down in `paths_sea._notes`; the panel's two lines come from `paths_sea.bends` at the frame shown. The spool is
  never checked. Tension exists only at the sea end (`numbers()["top"]`, `["bottom"]`).
- On the lay line (Ø 120, default MBR 1.2 m) three stations are under it: carousel 1.06 m, guide sheave 0.80 m,
  tensioner 1's inlet roller 0.16 m – today's warning names only the last.
- The cut-away (`paths_sea.cut_box`) is centred on the cable's line, 24 m wide: no camera of the prep sees the
  touch-down through it.
- `paths._new_cable_joint` puts a cable's joint on `build.model_roots(scene)[0]` at its origin (row 22).
- Prep branch `prep/0532d-stations`: take `core/lay_line.py`, `core/sea_cut_fit.py`, `tests/test_lay_line_core.py`
  (8 tests) and the reading in `blender/lay_stations.py` (rewrite its heights – the bed's up per moment – and add the
  grips, the chute's end and the kinks as DESIGN 1 says).

## Do

**Design first (CLAUDE.md 2, Subagents):** copy DESIGN.md section 7's split into this file under "Design", with the
interfaces of piece A, and commit it before any subagent starts.

1. **Piece A – the API (you, first):** `core/lay_line.py` (stations, `tightest`, `too_tight`, `pulls` with grips and
   heights, words, the 0.5 % tolerance), `core/sea_cut_fit.py` (`seen`, `fit`), `blender/lay_stations.py`'s functions
   with docstrings (`stations`, `table`, `along_info`), `props.py` fields (DESIGN 8), `core/callouts.FIELDS` + the field
   pattern with digits. Tests: the prototype's + the GRIP shares with 0532c's real names.
2. **Piece B – the check (subagent, Opus · High, worktree):** one MBR source along the whole cable at Build and live
   (DESIGN 2), the warning's words (question 7), `along_info`; the pulls in `paths_sea.numbers` (DESIGN 3; question 2);
   the spool's inner turns; row 22's joint place (DESIGN 6). **First an audit** of every test and PC-check line that
   reads an MBR or tension text (list it in the report).
3. **Piece C – the cut-away (subagent, Opus · Medium, worktree):** DESIGN 5 – the fit at Build / Touch-down here / the
   button, the tick, the stored box, the "too low" line; tests with the prep's five cameras.
4. **Piece D – the panel, the mark, words (subagent, Sonnet · Medium):** the fold "Along the cable" (DESIGN 4; the panel
   stays still), the red mark (`cable_mark.py`, only while the fold is open), Go to frame, the cable joint's label
   (metres paid out), tooltips.
5. **Piece E – independent tests (an agent that did not write B / C):** DESIGN 7 row E. Findings back to the author.
6. **Question 1 = clean:** `make_test_lay.py` – carousel core and guide sheave 1.2 m, the guide's top at the line
   (DESIGN question 1); the STEP + its byte copy; 0532b's / 0532c's tests and their numbers measured again (say the old
   and new in the report).
7. **Measure** (report, before / after): Build of the 10 s lay; the station table per Build (prototype 5 ms); a
   changed box (Simple / Detailed); the same beside the stress model (`tasks/0532/run_big.py`) – the stations must add
   nothing that grows with the model.
8. PC-check line **`cables.along`** (DESIGN 7), function entries `paths.along` and `surroundings.cut_camera`, tour stop
   (sea_cable set: the touch-down seen), guide section "The bend and the pull along the cable" (`#along`) + the
   cut-away's paragraph, `docs/SEARCH-WORDS.md`, a guide question; the sea pictures of the tour and the guide made again.

## Done when

- [ ] the tightest bend along the whole cable – spool, every contact, a grip's kink, the chute's end, the touch-down –
      over every built frame, in the panel ("Tightest bend: R … at …, frame …") and as a red mark; every station under
      the MBR named (question 7); Build never refuses
- [ ] today's three MBR checks read the stations; 0531's words and the 10 × Ø default's order kept
- [ ] the pull at every station in the panel and as label fields; study numbers unchanged at Ø 120 (6.12 / 3.04 kN,
      question 2); with 0532c's two grips and back tension 2 kN each grip's share shown
- [ ] the cut-away fitted to the camera: the tour's camera and the prep's four test cameras see 100 % of the hanging
      cable and the touch-down; a too-low camera says so
- [ ] row 22: a cable drawn on the second model has its joint and arrow at its start on that model; its label in metres
- [ ] the audit listed in the report; every `tests/test_paths*.py`, `test_cable*.py`, `test_spool*.py`, `test_sea*.py`,
      `test_tracks*.py` green
- [ ] lane runs; **one `[full run]`** green; version claim (`--claim --when-free`); merged; released; report with an
      **"Owner's check"** line (his PC: the PC check's `cables.along`; the lay line: type 3 m → the stations named; a
      camera from the side sees the touch-down; his private demo kit's cables still work – Help > Make demo project…)
- [ ] TASKS.md: this row done; Cable-lay lane: **0532g can be briefed (lead)**; 0535's steps for the bend and the pull
      named in the report

---

## Report (filled in by the chat that did the task)
