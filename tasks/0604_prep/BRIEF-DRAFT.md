# 0604 – briefs (DRAFT – lead review)

**Draft – lead review.** Written by the prep of 0604 (10 Dec 2026) from `tasks/0604_prep/DESIGN.md`. The lead turns
these into the real task files (`tasks/0604a-…md` … or one 0604 with pieces – the lead's choice), fixes the numbers,
settles Q5 with 0603 and gives the start sentences. The drafts use the recommended answers to DESIGN.md's questions
1–4 (no mixed sets, no spreader wraps, redraw after a model update, typed turn).

**Order** (0585 rules): **0602 and 0603 merged** → **P0** alone → **P1 ∥ P2 ∥ P3 ∥ P4** (one layer, four start
sentences together; one owner per file, the table in DESIGN.md) → **P5**. Each piece takes from the prep branch
`prep/0604-slings-in-app` what it names (`git show prep/0604-slings-in-app:<file>`); never merge that branch (it holds
a merge of 0602's unfinished branch).

---

## 0604a – Slings round a part W3 P0: the app's API (the stored end, solve, draw, model update, balance)

**Who:** worker · **Status:** open · **Branch:** `task/0604a-wrap-api`
**Model:** Opus · effort High · **Area:** new `blender/lifting_wrap.py`, `blender/props.py` (3 additions),
`tests/data/compat/fields.json`, `blender/lifting.py` (one line in `after_model_update`), `core/lifting_wrap.py`
(additive: `balance`), new `tests/test_lifting_wrap_app.py`.

### Goal
The calls every other W3 piece uses: a sling's end stored on the load, the sling worked out round the part by 0602's
core and drawn with 0603's shapes, riding with the part, kept through a model update – in code and tests, no buttons.

### Background
- DESIGN.md "Interfaces" is the contract: `FRLiftWrap` (4 choices + name, kinds for `fields.json`), the functions of
  `blender/lifting_wrap.py`, `core/lifting_wrap.balance`, the end's choices as keys in the set text.
- Take from the prep branch: `fresing_render/blender/lifting_wrap.py` (prototype – every function of the table; replace
  `band_mesh` by 0603's mesh function), `FRLiftWrap` + `wraps` in `props.py`, its `fields.json` lines,
  `tests/test_lifting_wrap_prep.py` (rename, keep every check) and `tools/make_test_wrap.py` (the tests write the model
  to a temporary folder until P5 commits the STEP).
- Measured on the prep branch (`results/times.json`): preview 2.7–4.7 ms, Put on 28–54 ms, balance 0.36–0.55 s.

### Do
1. `FRLiftWrap` + `FRLiftLoad.wraps` (additions only: a lane run); `compat_fields.py --record`, kinds as DESIGN.md.
2. `blender/lifting_wrap.py` from the prototype; `draw` with 0603's mesh (both detail levels, the props-for-scale
   switch), pieces' looks from 0603; the mesh cache dropped at `load_post`.
3. `core/lifting_wrap.balance` – plain Python, its own tests (one end, two ends, an end that cannot level: says so).
4. `lifting.after_model_update` calls `lifting_wrap.after_model_update` (spots by uid, amber "pick the spot again" /
   red "gone", a set put on is put on again).

### Done when
- [ ] The prototype's 10 checks green under their new names, + balance's core tests, + a drawn wrap uses 0603's pieces
- [ ] `fields.json` marked; `test_compat_fields.py` green
- [ ] 0602's and 0546's tests unchanged and green
- [ ] Report: times measured again (same machine kind), what 0603's function needed

### Not in this task
Any button, the canvas, the window's click, Rigging (P1–P4).

---

## 0604b – Slings round a part W3 P1: the canvas (Round a part and Web sling as nodes, pictures)

**Who:** worker · **Status:** open · **Branch:** `task/0604b-wrap-canvas`
**Model:** Opus · effort Medium · **Area:** `core/lifting_set.py`, `core/gear_layout.py`, `blender/gear_nodes.py`,
`core/lifting_pictures.py`, `blender/gear_pictures.py`, their tests.

### Goal
"Round a part" and "Web sling" sit in the gear strip and on the canvas like every other node; the canvas never lets
the user build a set the core refuses.

### Background
- Today the canvas **drops** both kinds silently (no node class: they are in 0602's `LS.LATER`); `gear_layout.decide`
  says "The round a part is full" and lets a shackle between a sling and its round part (DESIGN.md "In short").
- Owner's pick 1: "Round a part" is an end node, beside "Lift point".

### Do
1. `lifting_set`: both kinds from `LATER` into `LEGS` / `KINDS`; templates "round part" and "2 round part".
2. `gear_layout.decide`: nothing below a round part ("Round a part is an end: nothing hangs below it"); a round part
   only right below a sling (round, web or chain), never below a shackle or a ring; no connector put between them;
   `STRIP` (group "Ends": Lift point, Round a part; Web sling under slings), `DEFAULTS`, `next_letter` counts round parts.
3. `gear_nodes`: classes, Shift+A families, `short_name` ("A · choke · picked" / "A · pick the spot"), the dot from the
   end's rating (`lifting_wrap.check_spots` + the last put-on result).
4. Pictures of both from 0603's shapes; `SHAPES_VERSION` + 1.

### Done when
- [ ] A set with web slings and round parts survives `GN.build` → `GN.graph` unchanged (a test that failed before)
- [ ] Every refusal above has a test; the words are the ones above
- [ ] Gear pictures of both, looked at small (one crop each in the report)

### Not in this task
The window's click and the end's settings (P2, P3).

---

## 0604c – Slings round a part W3 P2: the click on the part, the plane preview, Put on the load

**Who:** worker · **Status:** open · **Branch:** `task/0604c-wrap-click`
**Model:** Opus · effort High · **Area:** `blender/gear_window.py`, `core/gear_points.py`, their tests.

### Goal
With a round-part end selected, the load's view lights the section under the mouse and one click puts the sling's spot
there (pick 2); Put on the load draws the slings, only red checks stop it (pick 4).

### Background
- 0546's hole picking is the pattern (`look`, `pick`, `pick_ray`, `click`, `hover_event`, `markers`, `draw_view`).
- `lifting_wrap.preview` gives the outline + plane normal (2.7–4.7 ms a move on the test pipe); `pick` stores the end.

### Do
1. `gear_points.target` with round-part ends (DESIGN.md); its words for a wraps-only set.
2. `look` / `click`: a round-part target takes any face of a load part (refusals "Not the load – …", "The cut through
   the part is not closed here – click on its body"), one undo step per click (`GN._push`).
3. `draw_view`: the section outline + a faint plane disc in the hover look; a marker per wrap with its letter.
4. `put_on` / `take_off` / `unbind_missing` / `clear_points` with wraps; a set mixing lift points and round parts is
   refused in words (Q1); slings from a spreader's hooks refused in words (Q2).
5. Measure the preview on the Stress model's largest part; throttle the hover if above ~20 ms.

### Done when
- [ ] Click → stored end → Put on → drawn sling, through the window's own functions (bpy-module test)
- [ ] The refusals tested; Ctrl+Z of a click takes the spot back
- [ ] Preview times in the report (test pipe, the Stress model's largest part)

### Not in this task
The end's settings page (P3), Rigging (P4).

---

## 0604d – Slings round a part W3 P3: the end's settings, Over the balance point, the cards

**Who:** worker · **Status:** open · **Branch:** `task/0604d-wrap-settings`
**Model:** Sonnet · effort Medium · **Area:** `blender/ui_gear.py`, `blender/ops_gear.py`, their tests.

### Goal
The selected round-part end shows its few choices – hitch, wraps, turn of the plane, choke point, pads – and the
button **Over the balance point** (picks 3 and 5).

### Background
- The choices are keys of the end node in the set's text (DESIGN.md); a WindowManager property is not saved, so each
  value goes through an operator that writes the set and pushes one undo step.
- `lifting_wrap.balance` moves the end along its part (0.36–0.55 s on the test pipe).

### Do
1. `fresing.gear_end_set(node, key, value)`, `fresing.gear_end_balance`, `fresing.gear_end_repick` – one undo step
   each, refused in the Client view (`GN.lock_on`), tooltips.
2. The rows in the words page (DESIGN.md "The window"): Choke | Basket · Once | Twice · ‹ 15° [0°] 15° › · Towards the
   hook | Where I put it · ☐ Pads on the edges · Over the balance point · Pick the spot again · the end's check lines.
3. Cards "Sling round a part" and "2 slings round a part" (`ops_gear.CARDS`, templates from P1).

### Done when
- [ ] Each setting written to the set and undone by one Ctrl+Z (tests)
- [ ] Balance: the test pipe's two chokes level within 0.1° through the button
- [ ] `tooltip_report.py` clean for the new buttons; a screenshot of the page checked

### Not in this task
The canvas (P1), the click (P2).

---

## 0604e – Slings round a part W3 P4: Hang on the hook, Rigging and the plan

**Who:** worker · **Status:** open · **Branch:** `task/0604e-wrap-rigging`
**Model:** Opus · effort Medium · **Area:** `blender/lifting_rig.py`, `blender/ui_lifting.py` (Rigging's list block
only), `core/lifting_sheet.py`, their tests.

### Goal
A load put on with slings round it hangs on the crane's hook like a load on lift points – the slings drawn to the hook,
riding with the lift path – and the plan lists them with their hitch.

### Background
- `lifting_rig.solve` reads `ld.points` (lift points) today; `lifting_wrap.solve(scene, ld, hook=…)` gives the hang.
- The prototype proved: the drawn leg ends on the hook within 2 cm and follows the hook (`RG._attach`).
- Watch 0610 (multi-crane M2) – it may hold `lifting_rig.py`: the lead orders them.

### Do
1. `solve`: a set with round-part ends → `lifting_wrap.solve` with the crane's hook; `_draw` draws the wraps (not bars);
   `rigging_mass`, `results`, `check_hang` include the slings and their ratings.
2. Rigging's list: a row per wrap ("Sling A round PIPE – choke 120°, 1.60 t").
3. The plan sheet: web slings in the gear list, the hitch and its factor on each sling round a part.

### Done when
- [ ] Hang on the hook with two chokes: tilts, sling forces and ratings as `LW.solve` gives them (test)
- [ ] The lift path plays with the slings on (a key per frame is not needed: nothing per frame – test the frames)
- [ ] The plan's gear list shows the slings (test on the sheet's text)

### Not in this task
The window (P2, P3).

---

## 0604f – Slings round a part W3 P5: test model, tour, PC check, guide, real-app test

**Who:** worker · **Status:** open · **Branch:** `task/0604f-wrap-visible`
**Model:** Opus · effort Medium · **Area:** `tools/make_test_wrap.py`, `tests/data/test_wrap.step`,
`fresing_render/data/test_wrap.step`, the tour (set "lifting_wrap", stop "lifting_wrap"), `pccheck/checks.py`
(line `lifting.wrap`), `core/functions.py` (entry "Slings round a part"), `docs/USER-GUIDE.md` + `docs/img/`,
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, new
`tools/ui_test_wrap.py`, `docs/TOOLTIPS-TODO.md`, `CHANGELOG.md`.

### Goal
The owner can find, learn and check the feature: a tour stop, a PC-check line, a guide section, a real-app test.

### Do
1. The test model from the prep's maker (copy to both folders, byte check).
2. Tour set "lifting_wrap" (the pipe, two chokes put on and hung): stop "Slings round a part" with a number check; 0
   clashes (`test_tour_clash.py`); raise `MIN_LINES_TOUR`, `MIN_CHECKS["tour"]`; version fields.
3. PC check `lifting.wrap` (click by ray, Put on, the angle and rating, a picture); `MIN_LINES_FULL` + 1.
4. Function entry (`lifting-wrap` anchor, button `fresing.gear_end_balance` or the window, tour stop, PC line), guide
   section with pictures, SEARCH-WORDS ("choke", "basket", "round a pipe"), a guide question in the top 3.
5. `tools/ui_test_wrap.py`: open the window, drag "Sling round a part" in, click the pipe, Put on, Ctrl+Z.

### Done when
- [ ] Tour, PC check, functions, guide, real-app test green on GitHub; the precheck's lists satisfied
- [ ] Screens of the window with a sling put on, looked at small

### Not in this task
Anything in P0–P4's files: a fault there goes back to its piece's lane as a follow-up.
