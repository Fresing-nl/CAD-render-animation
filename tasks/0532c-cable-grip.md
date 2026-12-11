# 0532c – Cable-lay L2: the tensioner as a GRIP on the one cable

**Started by:** lead, 11 Dec 2026 (study 0532 picked 5 Dec 23:53 – pick 2 grip ★, notes n4, n5; 0532b done .403; prep P0532c `tasks/0532c_prep/`; prototype + tests on `prep/0532c-grip`) · **Model:** Opus · effort High (pieces D and E: Sonnet · Medium) · **Branch:** `task/0532c-cable-grip`

## Lead's review (11 Dec 2026) – read first

**The owner's answers (11 Dec 22:5x, DESIGN.md questions 1–5 – all ★):**
1. **The test line's tensioners drawn open:** yes – both top tracks 100 mm open in `make_test_lay.py`'s CAD file, so the
   pads are seen closing on any cable.
2. **Tension:** a "Back tension" field on the cable (default 2 kN, the pull left on the carousel side) and the drop
   shared evenly over the tensioners, shown in each grip's row. (A new field under a new name – `fields.json`.)
3. **Four-track tensioners** (two pairs at 90°): later. 0532c does the usual two facing tracks.
4. **The tensioner's own in- and outlet rollers** join the cable's route by themselves when a grip is made – no kink at
   its mouth.
5. **One click for both tracks** ("this tensioner"): later, a small task of its own (for the lesson 0535).

**Can start now** (0532b merged .403). Next in the lane: 0532d, then 0532g / 0532h; 0535 after 0532c / d.
Cable-lay is the owner's main goal – done well, not fast.

**Running beside it:**
- **0403** (briefed at the same time) also changes `blender/paths_sea.py` (`current(scene)`, the lean words line, the
  chute warning) and `blender/paths.py` (`water_key` only). 0532c owns `_Arrive` and the grip parts of `paths.py`.
  Different functions; whoever merges second merges `main` first and runs both sea-cable test files.
- `blender/props.py`: the GRIP enum item at the end with an explicit number + the new fields – **0604a, 0627b, 0637** add
  their own classes; refresh `fields.json` after merging `main`.

**For every piece (lead, 11 Dec):**
- **Wave 0 is in** (0585c .451, 0585d3 .452, 0585e .454, 0585d1 .468; 0585d2 queued 11 Dec 22:04): a tour stop goes
  in its own `blender/tour_sets/<set>.py`; a PC-check line in `pccheck/lines/<area>.py`; function entries in
  `core/functions/<family>.py` once 0585d2 has merged (before that in `core/functions.py`); classes by a `CLASSES` tuple
  (`blender/registry.py` finds the module); a new operator declares `fr_client_view` / `fr_form` on its class (0585c)
  instead of a line in `lock.ALLOWED` / `form_window.WINDOWS`. Where the draft below names `tour.py`,
  `pccheck/checks.py`, `core/functions.py`, `__init__.py`'s module chain or `lock.ALLOWED`, read it as these.
- **Re-check every name on `main` at the start:** the prep read 0.2.448 – 0.2.450; .451 – .468 have merged since.
- **The prep branch** is read with `git show origin/<prep branch>:<file>` – take what the draft names; never merge it.
- **CI (11 Dec, task 0653):** GitHub runs about 90–95 jobs at once (not Enterprise's 500); a full run is ~129 jobs and
  waits behind the others. Work with lane runs; push `[full run]` once, when the work is done.
- **The claim:** `git fetch origin && git merge origin/main` first (so you run the newest `tools/ci_status.py`), then
  `python3 tools/ci_status.py --claim --when-free` – never `--claim` alone (0584b's queue; on 11 Dec a branch older than
  0584b claimed past the queue with its old copy of the tool).
- **Saved data:** before the baseline only new fields under new names, enum items at the end with explicit numbers;
  refresh `tests/data/compat/fields.json` after merging `main` (others add fields too).

---

*Below: the prep's brief, checked by the lead. Where it differs from the review above, the review wins.*

**Who:** worker · **Status:** open · **Branch:** `task/0532c-cable-grip`
**Started by:** lead, 11 Dec 2026 (study 0532 picked 5 Dec 23:53 – pick 2 grip ★, notes n4, n5; prep 0532c 10 Dec)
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
Prep answers (owner, 11 Dec 2026): 1–5 all ★ – see the Lead's review above (questions at the end of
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

## Design (worker, 11 Dec 2026 – the subagents' brief)

Split as DESIGN.md section 7, one owner per file. **Pieces A, B and C were done by the worker itself** (they share
`grips.py` ↔ `paths.py` calls at every step; splitting them cost more than it saved); D and the independent tests go to
subagents (worktrees, "`git merge claude/dazzling-cerf-f7al3i`" first).

**Interfaces (piece A, on the branch):**
- `core/paths.solve_frames(..., grips=[(k, entry (F,3), exit (F,3))])` / `solve(..., grips=[(k, entry, exit)])`: k =
  SHAPING contacts before the grip; result + `grip_first` (G,), `grip_kink` (F, G, 2) rad (solve: (G, 2)).
- `core/grip.py`: `Run`, `Grip(a, b, face_a, face_b, normal a→b, direction, gap, length)`, `runs_of`, `best_grip`,
  `passes(g, pts, Ø) -> float` (k + share along the polyline, -1), `middle`, `line`, `closing`,
  `tension_steps(top, back, n) -> [(carousel side, sea side, held)]`.
- `props.FRCableContact`: kind `GRIP` (number 4) + `grips` (choice, "Grips the cable"), `normal`, `length`, `tracks`
  ("key\nkey": standing track first), `closes` (key of the track whose pads move, '' = both), `squeeze`
  ("joint|+1" per line), `squeeze_made`, `gap_cad`; `centre` = the standing track's pad faces mid-grip, `axis` = the
  way the cable runs, `carrier` = the standing track's carrier. `FRCable.back_tension` (kN, default 2).
- `blender/grips.py`: `find_on(scene, item) -> notes` (all three ways end here), `track_added(scene, track)`,
  `track_removed(scene, key)`, `after_model_update(scene)`, `squeeze(scene, item, contact)`,
  `diameter_changed(scene, item)`, `toggled(scene, contact)`, `switch_side(scene, item, contact)` ("Closes"),
  `grip_removed`, `tensions(scene, item) -> [(name, carousel side kN, sea side kN, held kN)]` (sea cables only),
  `kinked(item, res, shown)` / `kinks(...)`, `grips_of_item(item)`, `track_keys(c)`, `TAG` (made squeeze joint).
- `blender/paths.py`: `grip_contacts(scene, item) -> [(k, c)]`, `grips_of(scene, item, rel, slots, scale, W=None)`; a
  slot per grip carrier in `_inputs_of`; `_solve_item`, `_free_of`, `paths_sea._Arrive` pass `grips=`; `read_cad` ends in
  `grips.find_on`; `_merge` keeps GRIP rows (`GRIPS_WAS` over a model update); `remove_contact` / `remove` drop a made
  squeeze; `_note` adds the kink words and the MBR at radius 0.
- `blender/tracks.py`: `pad_height`, `gripping_runs(scene, item, carrier=None)`; `add(..., grip=True)` →
  `grips.track_added`; `remove` → `grips.track_removed`; `after_model_update` → `grips.after_model_update`.

**Piece D (subagent, Sonnet):** `ui_paths.py`, `ui_tracks.py`, `ops_paths.py` (+ an operator "Closes" → 
`grips.switch_side`), tooltips. **Independent tests (subagent, Opus):** `tests/test_grips.py` only.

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
