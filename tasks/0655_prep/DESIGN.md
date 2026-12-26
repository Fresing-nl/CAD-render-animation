# Prep 0655 – Slings round a part W4: from a spreader's hooks – DESIGN

**Prep session:** 14 Dec 2026, Claude Code web (4 cores) · **Prototype:** branch `prep/0655-slings-spreader` (core only;
never merged) · **Measured:** `results/times.json` · **Brief:** `BRIEF-DRAFT.md` (draft – lead review).

Read before this: `tasks/0604-slings-in-app.md` (owner's answer 2 of 11 Dec: "refused in words for now, W4 = 0602's core
hangs spreader + wraps as two bodies, then the window allows it"), `tasks/0602/WRAP-PATH.md`, 0604f's report.

## 1. What W4 is

Today a set whose slings go round a part may not have a spreader above them: four places refuse it in the same words
("Slings round a part from a spreader's hooks come later – hang them from the hook for now"). W4 takes that away: the
slings hang from the spreader's bottom padeyes (with or without a shackle between), the spreader hangs from the crane
hook on its top legs, and the hang works the spreader and the load out **together, as two bodies** – a load whose CoG is
off the middle tilts both, the slings stay where their padeyes put them.

Why it matters (measured on the prototype, the test model's box beam, 0.85 t, two 1 t web slings of 2 m choked 2 m
each side of the middle): **from the hook** the slings cannot reach (refused: "too short to reach"); **from a built-in SB-10 beam** they hang
straight down, 425 kg each, every check green, the beam's top legs at 17.5°.

## 2. The prototype (branch `prep/0655-slings-spreader`, take from it)

`fresing_render/core/lifting_wrap.py` – additions only, 0602's tests unchanged and green (111 with the set and hang
tests):

| What | |
| --- | --- |
| `End.top_on` | new **last** field (a field in the middle shifted `end_of`'s positional arguments – found): `(body index ≥ 1, the point of that body at rest, world m)` = a spreader's padeye. Wins over `top`. |
| `solve(…, bodies=())` | more `lifting_hang.Body`s (index 1 …). Each round an end's top is where the **last round's pose of its body** puts it (`_top_world`), seen in the load's rest frame; the hang leg's top is `(b, point)` (`_leg_top`). `legs=` (already there) carries the spreader's top legs. A set without `bodies` is solved exactly as before. |
| `balance(…, **hang)` | passes `legs=` / `bodies=` on to `solve` (Over the balance point under a spreader). |
| `spreader_rest(spots, bottoms, sp_cog, z_bottom)` | the spreader at rest: level, turned so its used bottom padeyes lie best over the ends' spots (a 2-D fit of the turn), their mean over the spots' mean, at height `z_bottom`. One end: not turned. |
| `from_spreader(ends, ports, mass, cog, hook, sp_mass, sp_cog, sp_top, sp_bottom, top_lengths, …)` | puts the spreader at rest (its bottom half the shortest sling over the highest point of the parts), gives each end `top_on`, makes the top legs, solves; `(Result, SpreaderHang)` – `rest` (4 × 4), `pose` (hung), `top_legs`, `checks` {end id: [(status, text)]}. |
| `SPREADER_PLUMB = 5.0` | **planning** (no source read): a **choke** hanging more than 5° off the plumb from its padeye gets amber "Sling A hangs 12° off the plumb from the spreader's padeye: it pulls the padeye sideways – move the spot under the padeye, or use the padeye over it." (A basket's two legs from one padeye always lean – not checked.) |
| `spreader_plan(graph, lookup=None)` | reads the set: None when no end has a spreader above it; else the spreader's node, mass, CoG, top / bottom padeyes (own frame), top-leg lengths (one per top padeye; a frame hung by two legs (0545) takes those legs' lengths), `ports` {end id: bottom padeye}, `between` {end id: kinds between padeye and sling, e.g. `["shackle"]`}. Refuses in words: two spreaders; some ends under it and some not. |

`tests/test_lifting_wrap_spreader_prep.py` – 7 tests: two chokes under a beam hang straight and the top legs carry load
+ beam (±1 %); the same slings to one hook go red, under the beam they do not; spots off the padeyes say so and the beam
turns to the spots (spots along y → 90°); an off-centre CoG (+0.6 m) tilts load and beam and the forces add up; a
double-wrapped basket from one padeye (both tops the same point); 2 slings on the pipe under a beam < 1 s; the plan
reads padeyes, ports and a shackle between.

**Times** (`results/times.json`, web machine 4 cores, venv Python, median of 5): pipe Ø610, two round slings choked –
to the hook 62 ms, **from a spreader 91 ms**; box beam, two web slings – 41 ms / **75 ms**; 2 rounds each. The spreader
adds one body to the hang (6 → 12 unknowns): ~1.5–1.8 ×. No Heavy line (as 0604: the cost grows with the part's mesh).

**Not prototyped:** anything in `blender/` (a bpy round trip costs more than it proves here; the calls are listed below
to the line). Where the real task must still look: `_draw` in `lifting_rig.py` and `_draw` in `gear_window.py` (the
spreader drawing for wraps).

## 3. Interfaces (the contract between the pieces)

### Core – `core/lifting_wrap.py` (0655a, additive)
The prototype's table above, plus:
- `from_spreader` puts its `checks` into each path's `rating.checks` (so `blocks`, `words`, the node dots and Rigging's
  rows see them with no new code) – the prototype keeps them apart; and sets each path's `tops[*]["target"]` to
  `"spreader"`, or `"shackle"` when one hangs between.
- **A shackle between padeye and sling:** the sling's top is the shackle's bow, `inside_length` (mm, `lifting_gear`
  shackle data) under the padeye, hanging in line with the leg: the leg's length = sling leg + inside length. Planning
  (the shackle may turn on its pin); said nowhere unless it matters.
- `Result.spreader` = the `SpreaderHang` (None without a spreader) – callers keep one object.

### App – `blender/lifting_wrap.py` (0655a)
| Call | Change |
| --- | --- |
| `_setup(scene, ld)` | also returns the plan: `LW.spreader_plan(_graph(ld), lookup=lifting_rig.lookup(scene))` (0607's lookup: project → library → built-ins) |
| `solve(scene, ld, hook=None)` | with a plan: `from_spreader(es, [plan["ports"][e.node] for e in es], …)`; `hook_over` raised by the spreader's height + top-leg length; `res.spreader` set. Without: as today. |
| `draw_spreader(scene, ld, res, parent)` **new** | the spreader + its top legs + the master link, with 0603 / G1's shapes (`lifting_shapes.spreader`, `cyl`, `master_link` – as `gear_window._draw` draws them for lift points), in the **load's rest frame** (`inv(pose0) @ pose1 @ rest`), objects named `FR gear <load> Spreader` / `… Top leg 1`, tagged like the wraps so `take_off` removes them. The gear window calls it; Rigging draws its own on the hook (below). |
| `balance(scene, ld, nid)` | passes the spreader's legs / body when the set has one. |
| `put_on` | draws `draw_spreader` too when `res.spreader`. |

Nothing new is saved: the spreader is a node of the set text (already saved), its rest place is worked out again at
every solve. **No `fields.json` change, no FORMAT step.**

### The refusals (0655b)
`core/lifting_set.wrap_refusals` keeps `MIXED_ENDS` and drops `WRAP_UNDER_SPREADER` (the constant stays for old tests'
imports until they are changed, then goes); `spreader_plan`'s two refusals join `problems(solving=True)` (one place for
the words). `core/gear_points.refusal` drops `UNDER_SPREADER`. `core/gear_layout.decide` follows `wrap_refusals` by
itself (it compares before / after) – nothing to change there but its test. `blender/lifting_rig.wrap_refusal` drops
`WRAPS_SPREADER` (0655c).

## 4. Files and owners (one owner per file)

| File | Piece |
| --- | --- |
| `core/lifting_wrap.py`, `blender/lifting_wrap.py`, new `tests/test_lifting_wrap_spreader.py`, `tests/test_lifting_wrap_app.py` (additions) | **0655a** |
| `core/lifting_set.py`, `core/gear_points.py`, `blender/gear_window.py`, `blender/gear_nodes.py`, `tests/test_gear_points.py`, `test_gear_layout.py`, `test_gear_window_wrap.py`, `test_lifting_set.py` | **0655b** |
| `blender/lifting_rig.py`, `tests/test_lifting_wrap_rigging.py` | **0655c** |
| `blender/tour_sets/lifting_wrap.py`, `pccheck/lines/lifting.py`, `core/functions/lifting.py`, `docs/guide/130-lifting.md` (+ `img/`), `tools/ui_test_wrap.py`, `tests/data/guide_questions.json`, `docs/SEARCH-WORDS.md`, `tests/data/tour_versions.json` | **0655d** |

**Order:** `0655a ──► 0655b ∥ 0655c ──► 0655d`. b and c share no file. Nothing of this lane's files is being changed
by another running task as far as TASKS.md shows tonight (0656 is "only if the owner asks").

### 0655b – what the window does
- The canvas and the strip offer Round a part / Web sling under a spreader's padeye (follows from `wrap_refusals`).
- Put on the load (`put_on_wraps`): the slings **and the spreader** drawn on the load at rest (`draw_spreader`); the Put
  on button's numbers as today (tilt, the weakest sling in its hitch); a spreader whose WLL is under load + what hangs
  below it is red in the words (as `place_spreader` rates it – `LS.rate` already rates drops from a spreader as single
  legs).
- Node dots: the spreader node gets the rating's row (its use %); the padeye-plumb amber lands on the end's dot (it is
  in the path's checks).
- **A card** "Beam + 2 slings round a part" beside 0604d's two round-part cards (owner's question 1) – `ROUND_TEMPLATES`
  in `lifting_set.py`, the SB-10 built-in, two web slings 1 t × 2 m choked, pads ticked.

### 0655c – Hang on the hook
- `_solve_wraps`: no `WRAPS_SPREADER`; with a plan, `used["spreader"]` = the `lifting_gear` item (its WLL, mass, height),
  `used["spreader_rest"]` = `res.spreader.rest` – the same keys the lift-point path uses, so `_draw_own_model` (0607:
  an own spreader drawn with its own model) and the top legs need no new branch.
- `_draw`: today the wrap branch returns right after `LW.draw`; with a spreader it goes on to draw the **top legs only**
  (`lg.at_hook`; the slings below are 0603's drawn wraps, children of the part), the master link and the spreader
  (`h.poses[1] @ used["spreader_rest"]`) on the hook object – as for lift points.
- `_wrap_results`: the spreader's C4 row (`HG.checks(…, spreader_wll=, spreader_mass=)`), the top legs' rows, the load +
  rigging mass with the spreader and its top legs (`rigging_mass` reads the set's spreader).
- `WRAPS_MULTI` (two cranes) stays.

### 0655d – visible
- **No new test model:** the box beam of `test_wrap.step` (5 m, 0.85 t, chamfered edges) under the built-in **SB-10**
  (4 m: padeyes at ±2.0 m), two web slings 1 t × 2 m choked at ±2.0 m, pads – exactly the prototype's case (from the
  hook these slings cannot reach; under the beam all green). A second set-up in the tour set `lifting_wrap` (the beam
  lies in the same yard) → stop `lifting_wrap_spreader` (`since=` the version, the set's `changed=`), checks: HUNG, 2
  wraps drawn, spreader drawn, both slings < 1° off the plumb, C4 green, tilt < 1°.
- PC check `lifting.wrap_spreader` (Full, `order=` after `lifting.wrap`), the same steps.
- Function entry: a new `lifting.wrap_spreader` ("Slings round a part from a spreader") or `changed=` on `lifting.wrap` –
  the lead's pick (a new id gives What's new its own line; recommended).
- Guide: a paragraph + picture under `lifting-wrap` ("From a spreader"), a search word ("spreader sling round"), a
  question in `guide_questions.json`.
- `tools/ui_test_wrap.py`: the card, Put on, Hang on the hook – raise its `META["checks"]`.
- The lesson rule: the Lifting set has no lesson (`blender/lessons/`: crane, mill) – none.

## 5. Risks

1. **The rest place sets the first round.** The wrap of round 1 is worked out with the spreader at rest; if the
   spreader's padeyes are far off the spots the choke starts on the wrong side. `spreader_rest` turns the beam to the
   spots; the rounds (2 in every prototype case) correct the rest. A frame with 4 padeyes and 2 slings: the fit uses only
   the used padeyes – tested only with a beam.
2. **A choke under a padeye that is not over it** slides round (0602's friction) and the hang leans the spreader: the
   plumb check says so (amber). Not red – the owner's pick 4 (red-only stops) holds.
3. **Two bodies and a slack top leg:** a spreader with one top padeye (pipe basket case) has a free turn about the
   vertical; the hang's `YAW` keeps it (tested, the basket case).
4. **Wording only (0602, pre-existing):** two 2 m slings 4 m apart choked to ONE hook are refused as "Leg A is too short
   to reach its point (1481 mm short): choose longer slings." – the hang's lift-point words; the app shows it first, so
   the user is told. The path's rating behind it reads "12 588 t" but is never shown (the problems stop first). Small
   follow-up if wanted: say "Sling A is too short to reach the hook" for a wrap's leg (0655a may take it, one line).
5. `gear_window._draw` and `lifting_rig._draw` both draw a spreader with their own code (two looks of one beam already
   today); `draw_spreader` follows the gear window's (0603 / G1 shapes). Not unified here – an open point.

## 6. Questions for the owner (with the prep's recommendation)

1. **A card "Beam + 2 slings round a part"** in the gear window (SB-10, two web slings choked, pads)? – *Recommended:
   yes* (the common case is a long part on a beam; one click instead of six).
2. **A sling that hangs off the plumb from its padeye** (> 5°): amber words, or red? – *Recommended: amber* (it pulls
   the padeye sideways – real, but the owner's pick 4 keeps red for overloads and impossibles).
3. **A basket across two padeyes** (one sling, a leg on each hook) cannot be drawn in the set today (a node has one
   parent). – *Recommended: a basket from one padeye now; across two padeyes later, if asked.*
4. **Lift points and slings round a part under one spreader** stays refused (row 0656). – *Recommended: keep.*

## 7. For the lead

- Model per piece: 0655a **Opus · High** (two-body rounds); 0655b **Opus · Medium**; 0655c **Opus ·
  Medium**; 0655d **Sonnet · Medium** (pattern of 0604f) – or one task 0655 Opus · High for a–c if the lane is quiet:
  the whole change is ~400 lines; four pieces cost four claims.
- No saved field, no FORMAT, no cache change; the version claim as usual (`--claim --when-free`).
