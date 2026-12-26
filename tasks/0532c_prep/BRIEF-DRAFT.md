# DRAFT – lead review (prep 0532c, 10 Dec 2026) – not a brief yet

# 0532c – Cable-lay L2: the tensioner as a GRIP on the one cable – pads close on the cable, two tensioners in a row

**Who:** worker · **Status:** open · **Branch:** `task/0532c-cable-grip`
**Started by:** lead, <date> (study 0532 picked 5 Dec 23:53 – pick 2 grip ★, notes n4, n5; prep 0532c 10 Dec)
**Model:** Opus · effort High (pieces D and E's model: Sonnet · Medium, see Design)
**Area:** `fresing_render/core/paths.py` (grips in `solve_frames` / `solve`), new `fresing_render/core/grip.py`, new
`fresing_render/blender/grips.py`, `blender/tracks.py` (`gripping_run`, hooks, the flip), `blender/paths.py` (slots,
solve, Draw cable route, keep GRIP rows, the kind audit), `blender/paths_sea.py` (`_Arrive`), `blender/kinds.py` (the
mouth's kink), `blender/ui_paths.py`, `blender/ui_tracks.py`, `blender/ops_paths.py`, `props.py` (enum item at the end +
fields), `tools/make_test_lay.py` + `tests/data/test_lay.step` + `fresing_render/data/test_lay.step` (if question 1 = yes),
new `tests/test_paths_grip.py`, `tests/test_grip_core.py`, `tests/test_grips.py`; appends to `pccheck/checks.py`,
`core/functions.py`, `tools/ci_check_pccheck.py`, `docs/USER-GUIDE.md`, `docs/SEARCH-WORDS.md`,
`tests/data/guide_questions.json`, `tests/data/compat/fields.json`.
**Not:** MBR along the whole cable, tension at every station, label fields, the sea cut-away (0532d); the second end
over the quadrant (0532g); one- and four-track tensioners; a tensioner open / close step; slip; friction; the lesson
(0535); the private demo vessel (never copied).

## Owner's picks – read first

Study 0532's picks table (top of `tasks/0532-study-one-continuous-cable.md`): **pick 2 = grip ★** – the tensioner is a
GRIP on the cable: the cable runs straight between the pads, the tracks follow, the tension steps there. **n4** two
tensioners one behind the other, both grip, the tension steps at each. **n5** the pads close onto the cable's diameter.
Prep answers (owner, <date>): 1 <…> · 2 <…> · 3 <…> · 4 <…> · 5 <…> (questions at the end of
`tasks/0532c_prep/DESIGN.md`).

## Today (prep's check on `main` 0.2.448, 10 Dec – re-check)

- Read `tasks/0532c_prep/DESIGN.md` first: the measured numbers, the design, the risks. Its probes
  (`probe_grip.py`, `probe_squeeze.py`) run on any web machine.
- The test line (0532b) has two tensioners (`make_test_tracks.py`'s, × 2) with two cable rollers each, exactly in
  line; the cable passes them as ROLLER / SHEAVE contacts; nobody adds their tracks (`set_up_lay_line` makes the
  cable only). The pads' CAD gap is exactly 120 mm = the drawn cable's Ø.
- Tracks run on the nearest cable's joint already (`tracks._default_speed`, `NEAR_CABLE` 0.6 m); a slide joint on a
  top carriage moves the top track (also made after the tracks – prep measured it).
- Without its rollers in the route the cable runs 0.6–1.0 m under the pads; with the prototype's grips it is held on
  the pads' line (4490.00 mm at Ø 100, every frame), with a 16.9° kink at tensioner 1's mouth.
- Prep branch `prep/0532c-grip`: take `core/paths.py` `solve_gripped` / `_renumber` / the `grips=` argument and
  `tests/test_paths_grip.py`; **not** the hook `paths.grips_of` / `GRIPS_PROTO` and its calls in `paths_sea._Arrive`
  (an ID property standing in for GRIP rows – rewrite them as below).

## Do

**Design first (CLAUDE.md 2, Subagents):** copy DESIGN.md section 7's split into this file under "Design", with the
interfaces of piece A, and commit it before any subagent starts.

1. **Piece A – the API (you, first):** grips in `core/paths.solve_frames` and `solve` (sections joined by the grips'
   straights; `grip_first`, `grip_kink`; wheel numbers as without grips; `lift_near` per section in `solve`). New
   `core/grip.py`: from two tracks' gripping runs (pad-face line points, outward normal, run direction) → whether they
   face each other across a line (parallel within 2°, normals opposite within 5°, overlapping), the grip's entry / exit,
   gap, normal, length; the cable's middle for a Ø and which side closes; `tension_steps(top, back, n)`. `props.py`:
   `GRIP` at the END of `FRCableContact.kind`, the fields of DESIGN.md section 5 (record them, mark their kinds). New
   `blender/grips.py`: names, arguments and docstrings of `find_on(scene, item)`, `track_added(scene, track)`,
   `track_removed(scene, track)`, `squeeze(scene, item, contact)`, `diameter_changed(scene, item)`,
   `tensions(scene, item)`, `after_model_update(scene, …)`. Tests from the prototype + `test_grip_core.py`.
2. **Piece B – grips (subagent, Opus · High, worktree):** `blender/grips.py` + `tracks.gripping_run` and the hooks in
   `tracks.py`; the squeeze joint (the user's lift joint, else one made on the smallest assembly of one track's
   wheels; value = CAD gap − Ø; limits 0 … gap; set again on a Ø change); the tracks' flip from the grip.
3. **Piece C – the cable (subagent, Opus · High, worktree):** a slot per grip's carrier, `_solve_parts` → grips,
   `_solve_item` and `paths_sea._Arrive` pass them; Draw cable route: a click on a track's part is a grip station (the
   route solved with `grips=`; tracks not made: refused in words); GRIP rows kept by `read_cad` / `_merge`, BEND rows
   read at a grip's mouth dropped; the kink note; **first an audit of every `kind` test** in `paths.py`, `paths_sea.py`,
   `spool.py`, `kinds.py`, the UI and ops for a fifth kind (list it in the report).
4. **Piece D – panel and words (subagent, Sonnet · Medium):** GRIP rows in 4 Motion > Cables and paths (icon, "Grip",
   the detail: its tracks, Closes, gap, "Grips the cable", holds … kN), a state line in Tracks and belts ("Grips 'Lay
   cable' – pads closed 20 mm"), `KIND_WORDS`, tooltips; the panel stays still (CLAUDE.md 6).
5. **Piece E – test line (question 1) + independent tests:** the two tensioners drawn open 100 mm
   (`make_test_lay.py`, `TOP CARRIAGE.ASM` + 50 before the × 2 scale; `NUMBERS["tensioner_open"]`), the STEP + its
   byte copy, 0532b's tests still green; `paths.set_up_lay_line(…, tracks=True)` adds the four tracks the way a user
   clicks them. **An agent that did not write B / C** writes `tests/test_grips.py` from this brief and DESIGN.md: Ø 100
   and 120 and a Ø changed after a Build; the tensioner rollers taken out (the cable still on the pads' line, the kink
   note); the grip on `test_tracks.step` while it tilts 6° (the grip moves with it); remove a track → its grip goes and
   a made squeeze joint with it; a model update keeps the grip; the study's numbers at Ø 120 (30.0 m, 6.12 / 3.04 kN).
   Its findings go back to the author (SendMessage).
6. **Measure** (report, before / after): Build of the 10 s lay with and without grips; the four Add tracks; Draw cable
   route; the same beside the stress model (`tasks/0532/run_big.py`) – grips must add nothing that grows with the model.
7. PC-check line **`cables.grip`** (Full: the test line with its four tracks, Ø 100, pads 0.0 mm from the cable, the
   cable on the grip line ≤ 0.1 mm at three frames of the Build, tension steps shown); function entry `paths.grip`;
   guide section "A tensioner that grips the cable" (`#grip`, 4 Motion > Cables and paths, with a word in Tracks and
   belts); `docs/SEARCH-WORDS.md` (tensioner, caterpillar, squeeze, pads); a guide question. No tour stop (0535 is the
   lesson; give 0535 its step list for the grip in the report).

## Done when

- [ ] GRIP contacts made by Add track along a cable, by a cable read / drawn after its tracks, and by a click on a
      track's part in Draw cable route – one result
- [ ] the cable straight through every grip (≤ 0.1 mm) live and at every built frame; two tensioners in a row
- [ ] the pads close on the cable's Ø (gap = Ø ± 0.1 mm) by the user's lift joint or one the app makes; again after a Ø
      change and a model update
- [ ] tension steps at each grip shown (question 2); study numbers unchanged at Ø 120
- [ ] the kind audit listed in the report; every `tests/test_paths*.py`, `test_tracks*.py`, `test_spool*.py`,
      `test_cable*.py` green
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      (his PC: the PC check's grip line; the test line, Ø 100: the pads close; his private demo kit's cables and tracks
      still work – Help > Make demo project… > the kit)
- [ ] TASKS.md: this row done; Cable-lay lane: **0532d can be briefed (lead)**; 0535's grip steps named

---

## Report (filled in by the chat that did the task)
