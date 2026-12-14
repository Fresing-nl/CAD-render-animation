# 0604a–f – Slings round a part W3: in the app (six pieces)

**Started by:** lead, 11 Dec 2026 (study 0504 picks; core 0602 = 0.2.460, looks 0603 = 0.2.464; prep P0604
`tasks/0604_prep/` – DESIGN, BRIEF-DRAFT, `results/times.json`, prototype on `prep/0604-slings-in-app`) · **Pieces and
models:** each piece's header below.

## Lead's review (11 Dec) – read first

**The owner's answers (11 Dec 21:1x, DESIGN.md "Questions for the owner" – all four as the prep recommended):**
1. **Lift points and slings round a part in one set: refused in plain words for now** ("Use lift points or slings
   round a part in one set, not both – for now"); a later task (row **0656**).
2. **Slings round a part from a spreader's hooks: refused in words for now**; follow-up **W4** (row **0655**: 0602's
   core hangs spreader + wraps as two bodies, then the window allows it).
3. **After a model update the wrap is made again by itself** (the spot is kept by uid, the wrap derived, ~30 ms a sling).
4. **The sling's plane: a typed angle with ‹ 15° › buttons**; a drag in the view is a later item.

**The lead's answers (DESIGN.md "For the lead"):**
5. **0603's mesh function is `core/lifting_shapes.sling_round_part(path, seats=None, detail="near", outline=None)`**
   → `{"textile", "steel", "fittings", "pads"}` (each a Mesh or None; `detail` "near" / "far"; the textile and pads
   carry `attrs["normal"]`, `fr_sling`, `fr_sling_w` for the look). **Pass `outline=`** – the part's section where the
   sling goes round it, points in the path's frame (0603's open point: without it a snug choke on a hexagon is 2.6 mm
   off, with it 0.9 mm). No new function in 0603's file; the draft's `wrap_sling` name is dropped.
6. **0602's `part` / `spot` node keys live only in a solving copy:** 0604b (owner of `core/lifting_set.py`) says so in
   `lifting_set`'s docstring; 0604a adds a test that a set written back after Put on holds neither key.
7. **No Heavy line** (the wrap's cost grows with the part's mesh, not the model); 0604c measures the preview on the
   Stress model's largest part and writes it in its report.

**Order** (0585 rules – one owner per file):

```
0604a (API)  ∥  0607 (own gear O3)  ──►  0604b canvas ∥ 0604c click ∥ 0604d settings ∥ 0604e rigging  ──►  0604f visible
```

- **0604a can start now**, beside **0607** (no shared file: 0607 owns `lifting_rig.py`, `core/lifting_set.py`'s lookup,
  `gear_window.py`'s card line; 0604a owns new `blender/lifting_wrap.py`, `props.py` additions, `lifting.py` one line,
  `core/lifting_wrap.py` additive).
- **0604b, c, d, e start when 0604a and 0607 are both merged** (b: `core/lifting_set.py`, c: `gear_window.py`, e:
  `lifting_rig.py` – all three are 0607's files today). Four start sentences together.
- **0604f** after 0604b–e.
- Each piece takes from the prep branch what it names (`git show origin/prep/0604-slings-in-app:<file>`); **never merge
  that branch** (it holds a merge of 0602's unfinished branch).
- **Wave 0:** 0585c / e / d3 are merged – a tour stop goes in its own `tour_sets/<set>.py`, classes by a `CLASSES` tuple
  (`blender/registry.py`), never `__init__.py`'s list. **0585d1 (PC-check lines one file per area) and 0585d2 (the
  function list one file per family) are running:** if they have merged when 0604f starts, its PC-check line goes in
  `pccheck/lines/<area>.py` and its function entry in `core/functions/lifting.py`; otherwise in the one file each.
- **Running beside (11 Dec 21:4x):** 0637 and 0627b add to `props.py` / `fields.json` too (additions only – whoever
  merges second merges `main`, re-records `fields.json`); 0620b–d (workshop), 0653 (CI), 0585d1 / d2, 0647 – no file
  of this task. The claim: `python3 tools/ci_status.py --claim --when-free` (0584b's queue – never `--claim` alone).

---

## 0604a – Slings round a part W3 P0: the app's API (the stored end, solve, draw, model update, balance)

**Who:** worker · **Status:** done (11 Dec, 0.2.470) · **Branch:** `task/0604a-wrap-api`
**Model:** Opus · effort High · **Area:** new `blender/lifting_wrap.py`, `blender/props.py` (additions only),
`tests/data/compat/fields.json`, `blender/lifting.py` (one line in `after_model_update`), `core/lifting_wrap.py`
(additive: `balance`), new `tests/test_lifting_wrap_app.py`, new `tests/test_lifting_wrap_balance.py`.

### Goal
The calls every other W3 piece uses: a sling's end stored on the load, the sling worked out round the part by 0602's
core and drawn with 0603's shapes, riding with the part, kept through a model update – in code and tests, no buttons.

### Background
- DESIGN.md "Interfaces" is the contract: `FRLiftWrap` (4 choices + name, kinds for `fields.json`), the functions of
  `blender/lifting_wrap.py`, `core/lifting_wrap.balance`, the end's choices as keys in the set text.
- Take from the prep branch: `fresing_render/blender/lifting_wrap.py` (prototype – every function of the table; replace
  `band_mesh` by **`lifting_shapes.sling_round_part(path, seats, detail, outline=)`** – answer 5 above),
  `FRLiftWrap` + `wraps` in `props.py`, its `fields.json` lines, `tests/test_lifting_wrap_prep.py` (rename, keep every
  check) and `tools/make_test_wrap.py` (the tests write the model to a temporary folder until 0604f commits the STEP).
- Measured on the prep branch (`results/times.json`, web machine): preview 2.7–4.7 ms, Put on 28–54 ms, balance
  0.36–0.55 s.
- A saved field only adds (CLAUDE.md 6: new fields under new names; an enum with explicit numbers).

### Do
1. `FRLiftWrap` + `FRLiftLoad.wraps` (additions only); `tools/compat_fields.py --record`, kinds as DESIGN.md.
2. `blender/lifting_wrap.py` from the prototype; `draw` with 0603's `sling_round_part` (both detail levels, the
   props-for-scale switch), **its `outline=` from the part's section at the spot**, the pieces' looks from 0603's look
   keys; the mesh cache dropped at `load_post`.
3. `core/lifting_wrap.balance` – plain Python, its own tests (one end, two ends, an end that cannot level: says so).
4. `lifting.after_model_update` calls `lifting_wrap.after_model_update` (spots by uid; amber "Pick the spot again" /
   red "The part is gone"; a set that was put on is put on again by itself – answer 3).
5. A test that a set written back after Put on holds no `part` / `spot` keys (answer 6).

### Done when
- [ ] The prototype's 10 checks green under their new names, + balance's core tests, + a drawn wrap uses 0603's pieces
      with `outline=` (a test: nothing of the sling inside the part's section)
- [ ] `fields.json` marked; `test_compat_fields.py` green
- [ ] 0602's, 0603's and 0546's tests unchanged and green
- [ ] Report: times measured again (same machine kind); merged with a version (CLAUDE.md 7) – nothing visible yet, no
      PC-check line, no tour stop (0604f)

### Not in this task
Any button, the canvas, the window's click, Rigging (0604b–e); `core/lifting_shapes.py` (0603's – call it, don't change
it; a fault there goes in the report).


### Report (0604a – done 11 Dec 2026)

**What changed**
- **New `blender/lifting_wrap.py`** – the calls of DESIGN.md "Interfaces": `end_ids`, `point_of`, `mesh_local` /
  `mesh_world`, `spot_of_hit`, `pick` / `pick_ray` (refusals "Not the load – …", "Nothing under the mouse – …"),
  `forget_end`, `preview`, `filled`, `ends`, `solve`, `draw`, `put_on` (red = `blocked`, draws nothing), `take_off`
  (only the wraps; lift-point rigging stays), `words`, `check_spots`, `after_model_update`, `balance`; also
  `rest_world` / `rest_cog` (a load on the hook is worked out where it stood – also while the hang's constraints are
  off during a model update), `outline_of`, `pieces`, `mesh_of`, `drawn`.
- **Drawn with 0603's `sling_round_part(path, None, detail, outline=)`** – `outline` = the part's convex section in the
  path's plane, worked out again from the part's mesh (`outline_of`). One object per sling: near + far in one mesh
  (face attribute `fr_lod` 1 / 2, the props-for-scale modifier "FR prop detail" – task 0155), material slots
  textile (0603's `sling_round` / `sling_web` look in the WLL colour) · chain steel · a chain choke's hook (red paint) ·
  edge pads (black webbing); `custom_normal`, `fr_sling`, `fr_sling_w` per point. The mesh is in the part's own
  coordinates, parented to the part with identity matrices: it rides with the load, nothing per frame.
- **`core/lifting_wrap.balance`** (additive, + `pitch_of`, `_fresh`, `LEVEL`, `LEVEL_SAID`, `BALANCE_STEP`): a secant
  search on the part's pitch; one end starts under the CoG. Says in words when that end cannot level the load (it would
  leave the part / it carries nothing / > 0.1° left). The ends handed in are not changed.
- **`props.py`:** `FRLiftWrap` (`node`, `obj`, `co`, `axis` + `name`) and `FRLiftLoad.wraps` – additions only (the
  class on its own new line in `CLASSES`, before `FRLiftLoad`). `fields.json`: 5 choices + `name` name + key `fr_wrap`
  derived; **only these 7 lines** – `--record` also rewrote ~30 unrelated key file lists (stale since the tour split
  0585d3); left out to keep merges clean (`compat_fields.py` says OK).
- **`lifting.py`:** `after_model_update` calls `lifting_wrap.after_model_update` (notes added) **before**
  `lifting_rig.after_model_update` puts the hang back – the load is at rest then; `forget()` drops the part-mesh cache
  (every `load_post`).
- **After a model update** (answer 3): each wrap to its part's new object by uid; a gone part → `obj` None (red); a
  changed spot → amber; a set that was drawn is drawn again with the hook it hung from (stored in `fr_wrap`), or taken
  off with a note when a spot needs picking again.
- `tools/make_test_wrap.py` from the prep (tests write the STEP to a temporary folder; 0604f commits it).

**Tests** – `tests/test_lifting_wrap_app.py` (15, ~17 s): the prototype's 9 checks + its time line under new names
(click / wraps not points, preview = pipe only, choke 120° put on, rides with the part, web sling + pads, balance,
model update said, hung on a hook, save + reopen) and new: 0603's pieces + **nothing of the sling inside the pipe's
section at either level** (hull distance > −0.5 mm), a red check stops Put on and draws nothing, no spot / no mass
said, **a set written back after Put on (`GN.solve` + `GN.write`) holds no `part` / `spot`**, a model update through
`lifting.after_model_update` draws the sling again (and takes it off with words when the part changed under the spot),
the cache dropped at load. `tests/test_lifting_wrap_balance.py` (5, ~1.3 s): one end, two ends (either one), an end
that cannot level says so, no ends. 0602's, 0603's and 0546's tests unchanged and green (with `test_lifting.py`,
`test_lifting_set.py`, `test_gear_*`, `test_compat_fields.py`: 1,091 passed locally).

**Measured** (web machine, 4 cores Intel Xeon 2.1 GHz, Blender 5.2.3 as a Python module, the invented test model at
draft; 2 runs): preview first 4.5–5.5 ms, then **3.1–3.3 ms a mouse move**; **Put on, one choke round the pipe:
84–93 ms** (solve ~24 ms, 0603's near + far meshes ~38 ms, writing the mesh ~8 ms); **the first Put on in a project
420–470 ms** (0603's two sling looks' node trees are built once); two web slings round the beam 440–460 ms (first in
the project); **Over the balance point 410–420 ms** (two chokes, 4.58° → 0.03°). The prototype's 28–54 ms for Put on
drew a plain band – 0603's real shapes cost the difference.

**Runs:** 2 on GitHub – the `[full run]` (red only in real-app piece r48, the libraries-by-address listing of task 0506, outside this task; that one job re-run green) and the catch-up after merging `main` (run in full mode, green). Version **0.2.470**; `main` moved by task files only before the fast-forward (merged once more, no run).

**Open points**
- 0603's `sling_round_part` gets `seats=None` (a bar by the top's kind): the drawn loop round the hook is near the
  hook's point (< 6 cm in the test), not seated on the real hook's bowl – 0604e can hand the crane hook's seat
  (`lifting_shapes.hook_seat`).
- The props-for-scale switch: a change of the scene's Detail setting goes to the props (`props_scale.apply_detail`),
  not to drawn wraps (they take it when drawn). One line in `props_scale.apply_detail` (not this task's file) – for
  0604f or a follow-up.
- No subagents ran; no independent review (no Windows code, the brief's own tests cover the contract).

---

## 0604b – Slings round a part W3 P1: the canvas (Round a part and Web sling as nodes, pictures)

**Who:** worker · **Status:** done (12 Dec, 0.2.490) · **Branch:** `ccr-d23c3b6f-0vceab`
**Model:** Opus · effort Medium · **Area:** `core/lifting_set.py`, `core/gear_layout.py`, `blender/gear_nodes.py`,
`core/lifting_pictures.py`, `blender/gear_pictures.py`, their tests.

### Goal
"Round a part" and "Web sling" sit in the gear strip and on the canvas like every other node; the canvas never lets
the user build a set the core refuses.

### Background
- Today the canvas **drops** both kinds silently (no node class: they are in 0602's `LS.LATER`); `gear_layout.decide`
  says "The round a part is full" and lets a shackle between a sling and its round part (DESIGN.md "In short").
- Owner's pick 1 (0504): "Round a part" is an end node, beside "Lift point".
- 0607 changed `core/lifting_set.py`'s lookup (project → library → built-ins) – build on it, don't redo it.

### Do
1. `lifting_set`: both kinds from `LATER` into `LEGS` / `KINDS`; templates "round part" and "2 round part"; the
   docstring line on `part` / `spot` (answer 6).
2. `gear_layout.decide`: nothing below a round part ("Round a part is an end: nothing hangs below it"); a round part
   only right below a sling (round, web or chain), never below a shackle or a ring; no connector put between them;
   **a set mixing lift points and round parts refused** ("Use lift points or slings round a part in one set, not both
   – for now"); **round parts below a spreader refused** ("Slings round a part from a spreader's hooks come later –
   hang them from the hook for now"); `STRIP` (group "Ends": Lift point, Round a part; Web sling under slings),
   `DEFAULTS`, `next_letter` counts round parts.
3. `gear_nodes`: classes, Shift+A families, `short_name` ("A · choke · picked" / "A · pick the spot"), the dot from the
   end's rating (`lifting_wrap.check_spots` + the last put-on result).
4. Pictures of both from 0603's shapes; `SHAPES_VERSION` + 1.

### Done when
- [ ] A set with web slings and round parts survives `GN.build` → `GN.graph` unchanged (a test that failed before)
- [ ] Every refusal above has a test; the words are the ones above
- [ ] Gear pictures of both, looked at small (one crop each in the report); merged with a version

### Not in this task
The window's click and the end's settings (0604c, 0604d).

### Report (0604b – done 12 Dec 2026, 0.2.490)

**What changed**
- **`core/lifting_set.py`:** `web_sling` and `round_part` are kinds like every other (`LEGS` = chain, wire, round sling,
  web sling; `round_part` in `KINDS`; `LATER` = `()`, kept as a name). The refusal words in one place – `MIXED_ENDS`
  ("Use lift points or slings round a part in one set, not both – for now."), `WRAP_UNDER_SPREADER` ("Slings round a
  part from a spreader's hooks come later – hang them from the hook for now."), `ROUND_PART_IS_END` – and
  `wrap_refusals(g)`, which `problems(solving=True)` now says too (0604c / e use the same words). Templates
  `"round part"` / `"2 round part"` (`ROUND_TEMPLATES`; `template(..., sling=)` = round / web sling or chain) for
  0604d's cards. The docstring says `part` / `spot` live only in a solving copy (answer 6).
- **`core/gear_layout.py`:** `decide` – nothing below a round part ("Round a part is an end: nothing hangs below it."),
  a round part only right below a round sling, web sling or chain ("Put a sling above it: a sling goes round the part,
  a shackle does not." – a wire rope says it is not offered yet), nothing in between a sling and its round part; the
  two owner refusals by trying the drop on a copy of the set (a move, an "in between" and a paste with ends in it
  too; a set that already broke a rule is not blocked from other edits). Strip: group "Ends" (Lift point, Round a
  part), Web sling under Legs and slings; `DEFAULTS` (web sling 2 t × 3 m; round part choke, once, 0°, no pads);
  `next_letter` and paste name round parts too; a library sling of material "web" becomes a web sling.
- **`blender/gear_nodes.py`:** node classes and Shift+A for both (family "Spreaders and ends"); node lines "Web 2 t",
  "A · choke · picked" / "A · basket twice · picked" / "A · pick the spot"; an unpicked spot is no longer the set's red
  problem but its end's amber dot; the dot (`wrap_states`): red when the part left the model, amber when it changed
  under the spot or the spot is not picked, else the worst check of the last Put on the load – **`gear_nodes.rated(load,
  result)` is for 0604c to call after `lifting_wrap.put_on`** (kept while the set's text and the spot are unchanged;
  cleared at load).
- **Pictures (`core/lifting_pictures.py`):** a web sling (8 EN 1492 colours by WLL) and "Round a part" (choke /
  basket) drawn from the app's own sling – 0602's wrap on a pipe mesh, 0603's `sling_round_part` (far detail);
  `SHAPES_VERSION` 2 → 3. `blender/gear_pictures.py` needed no change (it is kind-free).

**Tests:** `test_gear_layout.py` +10 (every refusal in its words, strip, templates, paste, an old mixed set still
editable), `test_gear_nodes.py` +3 and two new sets "w" / "r" in `tests/gear_sets.py` (so every set test runs on them:
**`GN.build` → `GN.graph` unchanged – failed before, the canvas dropped both kinds**), `test_gear_pictures.py` (48 keys,
colours, the two pictures are 0603's meshes round the pipe), `test_lifting_set.py` (the kinds).

**Pictures looked at** (256 px, NumPy drawer): web sling (green, a basket – flat band, sewn eyes), Round a part choke
and basket (green round sling round a grey pipe). Made in 0.1–0.3 s each, once per key.

**Runs:** 4 on GitHub – a lane run (green, incl. real-app `gear` + `gearnodes`); the `[full run]` (red only in
`test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`, a timing check of the lift path on a slow runner –
no file of this task; that one job re-run green); the catch-up after merging `main` (0604c / d / e had merged, merge
clean, 443 gear / wrap tests green locally) green; the fast-forward after merging `main`'s task-file commits. No
subagents; no independent review (no Windows code). Local: the wide lifting run (~90 files) was stopped at its 25 min
time box – GitHub's full run covered it.

**Open points**
- **0604c merged without calling `gear_nodes.rated(ld, result)`** after `lifting_wrap.put_on`: the end's dot shows its
  spot (amber unpicked / amber changed / red gone) but not yet the sling's amber checks (edge protection) – one line in
  `gear_window.put_on` (0604f or a follow-up).
- `core/gear_points.as_gear` (0604c's file) maps a web sling to chain gear – a set with round parts goes through
  `lifting_wrap` there anyway; 0604c may want `"web_sling": "web"`.
- The web sling's strip picture is a basket (its band twists in the free run, 0603's look) – reads as a web sling at
  node size; a flat straight sling would need a new 0603 shape.

---

## 0604c – Slings round a part W3 P2: the click on the part, the plane preview, Put on the load

**Who:** worker · **Status:** done (12 Dec, 0.2.489) · **Branch:** `claude/task-0604c-slings-88qiug`
**Model:** Opus · effort High · **Area:** `blender/gear_window.py`, `core/gear_points.py`, their tests.

### Goal
With a round-part end selected, the load's view lights the section under the mouse and one click puts the sling's spot
there (pick 2); Put on the load draws the slings, only red checks stop it (pick 4).

### Background
- 0546's hole picking is the pattern (`look`, `pick`, `pick_ray`, `click`, `hover_event`, `markers`, `draw_view`).
- `lifting_wrap.preview` gives the outline + plane normal (2.7–4.7 ms a move on the test pipe); `pick` stores the end.
- 0607 added a line to the gear window's card ("A newer … is in your library") – keep it.

### Do
1. `gear_points.target` with round-part ends (DESIGN.md); its words for a wraps-only set.
2. `look` / `click`: a round-part target takes any face of a load part (refusals "Not the load – …", "The cut through
   the part is not closed here – click on its body"), one undo step per click (`GN._push`).
3. `draw_view`: the section outline + a faint plane disc in the hover look; a marker per wrap with its letter.
4. `put_on` / `take_off` / `unbind_missing` / `clear_points` with wraps; the two refusals of answers 1–2 also here, in
   the same words as 0604b's.
5. Measure the preview on the Stress model's largest part (answer 7); throttle the hover if above ~20 ms.

### Done when
- [x] Click → stored end → Put on → drawn sling, through the window's own functions (bpy-module test)
- [x] The refusals tested; Ctrl+Z of a click takes the spot back
- [x] Preview times in the report (test pipe, the Stress model's largest part); merged with a version

### Not in this task
The end's settings page (0604d), Rigging (0604e).

### Report (0604c – done 12 Dec 2026, 0.2.489)

**What changed**
- **`core/gear_points.py`:** `target(g, selected, taken, wraps=None)` – the selected end (lift point or round part),
  else the first free lift point, else the first round part without its spot; all spots taken: "The set has 2 slings
  round a part – each has its spot; select one to move it". `refusal(g)` = **`MIXED`** ("Use lift points or slings
  round a part in one set, not both – for now") / **`UNDER_SPREADER`** ("Slings round a part from a spreader's hooks
  come later – hang them from the hook for now") – the brief's words, for 0604b to use the same. `NOT_PART`,
  `NO_SECTION` ("The cut through the part is not closed here – click on its body"), `round_parts`, `letter_of`,
  `picked_words`, `full_wraps`. A set of lift points only is picked exactly as before.
- **`blender/gear_window.py`:** with a round-part end to place, `look` → `look_wrap`: the part under the mouse
  (`hover.cast`), refused when it is not the load / nothing is there / the cut is not closed, else the **section
  round the spot** (`lifting_wrap.preview`, the turn from the end's `turn` key). `draw_view` draws it as a thick line
  in the hover look over a faint disc of its plane (`plane_disc`); words beside the mouse "PIPE – click: sling A goes
  round it here". The click (`pick_wrap`, also through `pick_ray` and the window's own click) stores the spot with
  `lifting_wrap.pick`, drops a put-on, says "Sling A: round PIPE, choke – Put on the load to see it" and pushes **one
  undo step** ("Sling A: its spot"). Markers carry the end's letter (a click selects its node); a click on a
  round-part node says what to do. **Put on the load** (`put_on` → `put_on_wraps`): the two refusals, "Pick the spot of
  sling B on the load first …", then `lifting_wrap.put_on` – only red stops it (nothing drawn, first line "Not put on:
  a red check below …"), amber is said; the button's own sentence works unchanged (`WrapPut` answers `tilt` and
  `rating.rating`). **Take off** also removes the drawn wraps. `unbind_missing` drops the spot of a removed end,
  `clear_points` (a new set) all spots. The canvas hook `_label` answers "A · choke · picked" / "A · pick the spot"
  for round parts too (0604b's `short_name` may call it).
- **Faster direction on big parts:** where no CAD round face gives the part's direction, `axis_near` works it out
  from the triangles whose box lies within each of the core's reaches of the spot – the same triangles `axis_at` takes
  at that reach, so the same answer (a test compares on the beam and the pipe) – instead of from all of them.
- **Throttle:** a preview slower than 20 ms (`SLOW_MS`) makes the hover wait 50 ms or twice the preview's own time
  before the next one (`LIVE_EVERY`), so the window stays free on a huge part.

**Tests** – `tests/test_gear_points.py` +6 (target, refusals, words); new `tests/test_gear_window_wrap.py` (13, ~17 s):
the hover's section closed, square to the pipe and through the spot, the disc in its plane; the refusals (the saddle,
nothing, an open cut); click → stored end (`ld.wraps`, never `ld.points`) with one undo push each, the next click to B,
a third refused, a selected end moved; markers' places; mixed set refused at the click and at Put on; Put on needs
every spot, then draws both slings parented to the pipe, Take off removes them; the Put on button's sentence; a red
check draws nothing; removed end / new set; the node click words; a lift-point set still picks holes; `axis_near` =
`axis_at`. 0546's `test_gear_window.py`, 0604a's `test_lifting_wrap_app.py`, `test_gear_nodes.py` unchanged and green
(89 passed together). **Real app** (`tools/ui_test_gear.py`, 42 → 50 checks, 50/50 locally; the section lit on the skid's coupling guard in 3.8 ms; Put on drew 1 sling, amber: edge protection, tilt 18.6°): the skid gets a one-sling set, the mouse
over a skid part lights its section, a real click stores sling A's spot, **one Ctrl+Z takes it back**, Ctrl+Shift+Z
puts it back, Put on, Take off, then the spreader set again for the steps after.

**Measured** (web machine, 4 cores Intel Xeon 2.1 GHz, Blender 5.2.3 as a Python module):
- the test pipe (draft): preview **4.4–6.6 ms** a mouse move; Put on (two chokes, first in the project, 0603's looks
  built) **~640 ms**.
- **the Stress model's largest part** (Normal, "BUSHING HV 72.5 kV": 64,194 triangles, 0.43 × 0.43 × 1.2 m; 54 spots
  hit from above and the side): **before 69–71 ms**, **after 42–50 ms** a mouse move (direction ~10 ms, the core's
  section ~29 ms median, slowest 85 ms) – above 20 ms, so the throttle holds: a new section at most every ~0.1 s there.
  What is left is 0602's `hull2d` and `chain_loops` (plain Python loops over ~3,500 outline points) – not this task's
  file (open point).

**Runs:** 2 – the `[full run]` (red only in two pieces outside this task: the timing test `test_lifting_path_app::test_drag_is_no_slower_with_the_plan`, 0.488 s against 0.481 s, and a segfault in `test_project_files.py`'s clean-up `read_homefile` while a helper thread ran; those two jobs re-run green), then the catch-up after the claim (green). `main` moved by a queue line before the fast-forward (merged once more, no run needed). Released as **0.2.489**.

**Open points**
- `core/lifting_wrap.hull2d` / `chain_loops` (0602's) cost ~29 ms on a 64k-triangle part; done in NumPy they would
  bring the preview under 20 ms there – a small follow-up for the core's owner.
- The window draws the section at the turn stored on the end (`turn`, degrees – the key 0604d's ‹ 15° › buttons write);
  the hover follows at the next mouse move. Checked after merging 0604d / 0604e: 72 gear and sling tests green together.
- Over empty space the window says nothing while a round-part end is selected (the red "Nothing under the mouse" was
  noise there); over another object it still refuses in words.
- No subagents ran; no independent review (no Windows code).

---

## 0604d – Slings round a part W3 P3: the end's settings, Over the balance point, the cards

**Who:** worker · **Status:** done (12 Dec, 0.2.488) · **Branch:** `ccr-4f13d796-ha4k8r`
**Model:** Sonnet · effort Medium · **Area:** `blender/ui_gear.py`, `blender/ops_gear.py`, their tests.

### Goal
The selected round-part end shows its few choices – hitch, wraps, turn of the plane, choke point, pads – and the
button **Over the balance point** (0504 picks 3 and 5).

### Background
- The choices are keys of the end node in the set's text (DESIGN.md); a WindowManager property is not saved, so each
  value goes through an operator that writes the set and pushes one undo step.
- `lifting_wrap.balance` moves the end along its part (0.36–0.55 s on the test pipe).
- The turn of the plane is typed with ‹ 15° › buttons (answer 4); no drag.

### Do
1. `fresing.gear_end_set(node, key, value)`, `fresing.gear_end_balance`, `fresing.gear_end_repick` – one undo step
   each, refused in the Client view (`GN.lock_on`), tooltips.
2. The rows in the words page (DESIGN.md "The window"): Choke | Basket · Once | Twice · ‹ 15° [0°] 15° › · Towards the
   hook | Where I put it · ☐ Pads on the edges · Over the balance point · Pick the spot again · the end's check lines.
3. Cards "Sling round a part" and "2 slings round a part" (`ops_gear.CARDS`, templates from 0604b).

### Done when
- [ ] Each setting written to the set and undone by one Ctrl+Z (tests)
- [ ] Balance: the test pipe's two chokes level within 0.1° through the button
- [ ] `tools/tooltip_report.py` clean for the new buttons; a screenshot of the page checked; merged with a version

### Not in this task
The canvas (0604b), the click (0604c).


### Report (0604d – done 12 Dec 2026)

**What changed**
- `ops_gear.py`: `fresing.gear_end_set(node, key, value)` (hitch / wraps / turn / choke_at / pads, written into the end's node in the set's text through `set_end`, one undo step, refused in the Client view, words on bad values), `fresing.gear_end_balance` (`lifting_wrap.balance`, refused in words without a spot), `fresing.gear_end_repick` (forgets the spot, keeps the settings); a change drops an earlier Put on. Cards "Sling round a part" and "2 slings round a part" (`card_graph` = `LS.round_part_set(1 / 2)`; the card names `round part` / `2 round part` match 0604b's templates, so its templates can replace this without a change; the strip picture is a group stand-in until `round_part` is in `LS.KINDS`).
- `ui_gear.py`: the selected round-part end's rows under the canvas, five rows always drawn (the panel stays still, what does not apply is greyed): header + Pick the spot again · Hitch | Wraps · Turn the plane ‹ 15° [0°] 15° › · Choke point (+ ‹ › when "where I put it") · Pads | Over the balance point; the end's check lines. The words page now asks `problems` of `lifting_wrap.filled(...)` for such sets and counts "Slings round a part: n of m spots picked".

**Tests** – `tests/test_gear_end_settings.py` (11, ~13 s): every setting written and read back by the core (`problems` empty), no-change / wrong values in words, a change takes a Put on away, chain basket said by the core, Client view refused, tooltips + UNDO flags, **Over the balance point through the button levels the test pipe's two chokes within 0.1°**, repick, both cards. Real app `tools/ui_test_gear_end.py` (32 checks, ~30 s): each setting button written and **taken back by one Ctrl+Z**, two buttons = two steps, repick undone, page drawn (picture looked at: all rows visible). `tooltip_report.py --strict` clean. Neighbouring gear / compat tests green (211).

**Runs:** 2 `[full run]` jobs sets – the first red only in `test_lifting_path_app::test_drag_is_no_slower_with_the_plan` (a timing test, outside this task; that one job re-run green), then the catch-up (green). `main` moved by task files before the fast-forward (merged once more, no run needed).

**Open points**
- **For 0604b:** `gear_nodes.solve` calls `problems(solving=True)` on the unfilled set, so the canvas summary says "pick the spot on the part" even when the spot is stored (use `lifting_wrap.filled`). Also the canvas never matches a set with round-part nodes until 0604b, so Ctrl+Z over-undoes (`_half_done`): `ui_test_gear_end.py` removes the canvas tree before its Ctrl+Z checks for that reason; with 0604b merged it can keep the canvas.
- Balance and the checks lines show the last Put on only after 0604c's Put on for wraps; Over the balance point drops the old drawing and asks for Put on.
- The turn is typed with buttons only (answer 4); no drag. No guide / tour / PC line (0604f).
- No subagents; no Windows code, no independent review.

---

## 0604e – Slings round a part W3 P4: Hang on the hook, Rigging and the plan

**Who:** worker · **Status:** done (12 Dec, 0.2.487) · **Branch:** `claude/task-0604e-slings-n1dpij`
**Model:** Opus · effort Medium · **Area:** `blender/lifting_rig.py`, `blender/ui_lifting.py` (Rigging's list block
only), `core/lifting_sheet.py`, their tests.

### Goal
A load put on with slings round it hangs on the crane's hook like a load on lift points – the slings drawn to the hook,
riding with the lift path – and the plan lists them with their hitch.

### Background
- `lifting_rig.solve` reads `ld.points` (lift points) today; `lifting_wrap.solve(scene, ld, hook=…)` gives the hang.
- The prototype proved: the drawn leg ends on the hook within 2 cm and follows the hook (`RG._attach`).
- 0607 changed `lifting_rig.py` (own gear drawn with its model, the lookup) and 0610 (multi-crane, 0.2.467) is merged –
  build on both.

### Do
1. `solve`: a set with round-part ends → `lifting_wrap.solve` with the crane's hook; `_draw` draws the wraps (not
   bars); `rigging_mass`, `results`, `check_hang` include the slings and their ratings.
2. Rigging's list: a row per wrap ("Sling A round PIPE – choke 120°, 1.60 t").
3. The plan sheet: web slings in the gear list, the hitch and its factor on each sling round a part.
4. Multi-crane (0610): a load on two cranes with slings round it – the same refusal words as a spreader's (W4 later),
   unless 0610's sets already hand each crane its own ends (say which in the report).

### Done when
- [ ] Hang on the hook with two chokes: tilts, sling forces and ratings as `LW.solve` gives them (test)
- [ ] The lift path plays with the slings on (nothing per frame – test the frames)
- [ ] The plan's gear list shows the slings (test on the sheet's text); merged with a version

### Not in this task
The window (0604c, 0604d).

### Report (0604e – done 12 Dec 2026, 0.2.487)

**What changed**
- **`blender/lifting_rig.py`** – a set with "Round a part" ends hangs by **`_solve_wraps`**: 0602's
  `core/lifting_wrap.solve` with the crane's hook block as the top and the load's mass × contingency, worked out where
  the load stands at rest (a hung load is detached for it, as the lift-point path does). `_draw` draws the slings with
  0604a's `lifting_wrap.draw` (0603's shapes, a child of each part, both detail levels) – no straight bars, shackles or
  master link; `hang` now sets `rig_state` before drawing (a wrap is drawn in its part's rest frame). The hang's empty
  moves the part and the sling with it: a lift path or a lead motion moves the hook only, nothing per frame.
  `rigging_mass` counts the set's slings without lift points; `_key` adds the wraps' spots (only when there are some);
  **`results`** for wraps: legs (with their sling and their bottom at rest), `wraps` = a row per sling (end, part, kind,
  hitch, wraps, choke angle, WLL in the hitch, factor, what it carries, use, its checks, `words`), and ONE **C4** row
  with a part per sling – status = the worst of its rating's checks and its use (amber from 90 %) – which the lift
  path's checks read as they read the lift points' rows. `check_hang`: the two-leg statics on the choke / tangent
  points (the C3 rule is not used for slings round a part). New: `wrap_ends`, `has_wraps`, `wrap_refusal`, `wrap_words`,
  `wrap_rows`, `WRAPS_AND_POINTS` / `WRAPS_SPREADER` / `WRAPS_MULTI` (0604b's words for the first two).
- **`blender/ui_lifting.py`** (Rigging's list block only): a row per sling ("Sling A round PIPE – choke 120°, 1.60 t"
  once hung; "Sling A round PIPE – choke" / "Sling A – pick the spot on the part in the Lifting gear window" before);
  the header "2 slings" (the header allows 14 letters); the set's row "· 2 slings round a part"; the gross load counts
  the slings; the leg's zoom button finds a drawn wrap (`ops_lifting_rig.py`, one line).
- **The plan's gear list** – it lives in `core/lifting_gear_list.py` (task 0547), not `core/lifting_sheet.py`, so that is
  where it changed: an end round a part is no item of its own; each sling round a part is listed as "Web sling – choke
  × 0.80" (twice for a double wrap; the hang's own factor once hung, the hitch's before); `GL.gear(hitch=)` hands the
  factors to `lifting_set.rate`. `blender/lifting_plan.gear_of` fills the ends' parts and spots (`lifting_wrap.filled`)
  so the list is rated instead of saying "pick the spot", and uses the hung legs' angles.
- **Multi-crane (0610): its sets do NOT hand each crane wrap ends** – `lifting_multi_sets.parts` walks to `lift_point`
  ends only and the lift's own hold rows name lift points. So a load whose set has slings round a part is **refused in
  words** ("Slings round a part on two or more cranes come later – hang the load on one crane's hook for now (or use
  lift points)") in `lifting_multi_sets._problems` and `lifting_multi.core_holds` (one check each; W4 / row 0655).

**Tests** – new `tests/test_lifting_wrap_rigging.py` (7, ~20 s, the invented pipe of `make_test_wrap.py` + an AT-40):
two chokes on the hook – tilt, leg forces (0.5 %), angles, each sling's WLL in its hitch / factor / choke angle exactly
0602's solve with the same hook and mass; the drawn slings children of the pipe and reaching the hook (leg top < 2 cm,
mesh < 6 cm); no lift-point drawing; `check_hang` statics; Remove; a web sling in a double-wrapped basket (two legs
A1 / A2), a proposed lift path built and checked (C4 among the rows), the sling following the hook at three frames
(the hook moved > 1 m) with no frame handler added; the refusals (lift point + round part, a spreader, two cranes);
the plan's gear list before and after the hang; Rigging's panel drawn on a stand-in layout (rows, header, C4 rows).
The tests of every file touched passed locally (172 + 7; one drag-timing test failed under 4 parallel workers and
passed alone).

**Runs:** 2 on GitHub – the `[full run]` (red only in `test_lead_bars.py`, the lead motions, outside this task: that one job re-run green) and the catch-up after merging `main` (green). Version **0.2.487**; `main` moved by the queue file before the fast-forward (merged once more, no run); the release published and offered.

**Open points**
- The drawn loop round the hook is near the hook's point, not seated on the hook's own bowl (0604a's open point:
  `lifting_shapes.hook_seat` – the crane's hook model has no seat data handed over yet; the leg ends within 2 cm).
- No independent tester (no Windows code; the result is checked against 0602's own solve).
- 0604f: guide section, tour stop, PC check (`lifting.wrap` can hang the pipe with `lifting_rig.hang`).

---

## 0604f – Slings round a part W3 P5: test model, tour, PC check, guide, real-app test

**Who:** worker · **Status:** done (12 Dec) · **Branch:** `task/0604f-wrap-visible`
**Model:** Opus · effort Medium · **Area:** `tools/make_test_wrap.py`, `tests/data/test_wrap.step`,
`fresing_render/data/test_wrap.step`, the tour (`tour_sets/lifting_wrap.py`, stop "lifting_wrap"), the PC-check line
`lifting.wrap` (`pccheck/lines/<area>.py` if 0585d1 merged, else `pccheck/checks.py`), the function entry "Slings round
a part" (`core/functions/lifting.py` if 0585d2 merged, else `core/functions.py`), `docs/USER-GUIDE.md` + `docs/img/`,
`docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, new
`tools/ui_test_wrap.py`, `docs/TOOLTIPS-TODO.md`, `CHANGELOG.md`.

### Goal
The owner can find, learn and check the feature: a tour stop, a PC-check line, a guide section, a real-app test.

### Do
1. The test model from the prep's maker (copy to both folders, byte check).
2. Tour set "lifting_wrap" (the pipe, two chokes put on and hung): stop "Slings round a part" with a number check; 0
   clashes (`test_tour_clash.py`); raise `MIN_LINES_TOUR`, `MIN_CHECKS["tour"]`; version fields.
3. PC check `lifting.wrap` (click by ray, Put on, the angle and rating, a picture); `MIN_LINES_FULL` + 1.
4. Function entry (`lifting-wrap` anchor, the window, tour stop, PC line), guide section with pictures (2560 px wide
   window shots + 100 % crops of a sling), SEARCH-WORDS ("choke", "basket", "round a pipe"), a guide question in the
   top 3.
5. `tools/ui_test_wrap.py`: open the window, drag "Sling round a part" in, click the pipe, Put on, Ctrl+Z.
6. An **Owner's check** in the report: numbered, click by click, on his PC.

### Done when
- [ ] Tour, PC check, functions, guide, real-app test green on GitHub; the precheck's lists satisfied
- [ ] Screens of the window with a sling put on, looked at small; merged with a version

### Not in this task
Anything in 0604a–e's files: a fault there goes back as a follow-up row.

### Report (0604f – done 12 Dec 2026)

**What changed**
- **Test model** `test_wrap.step` (0604a's `tools/make_test_wrap.py`, unchanged) committed in `tests/data/` and
  `fresing_render/data/` (byte check in the new test file).
- **Tour set "lifting_wrap"** (`blender/tour_sets/lifting_wrap.py`, set order 605, stop order 812 – after "Lifting gear
  window"): the pipe on the yard, the card '2 slings round a part', **its slings made 5 m long in code** (as the IBC
  example sets its shackles: the card's 3 m slings are 443 mm too short for spots 3 m apart and lean 23–43° along the
  pipe – amber, limit 20° – at any spacing from 0.8 to 1.4 m; 4 m at 1.6 m apart: 23°), the two spots clicked from
  above at x = ±0.8 m (a ray each, `gear_window.pick_ray`), Put on the load, then hung on the AT-40's hook.
  `set_up_example` / `summary` / `_check_lifting_wrap` are shared with the PC check. Stop "Lifting: slings round a part"
  checks: hung, 2 rows in Rigging, 2 slings drawn, both chokes 100–180°, tilt < 3°, C4 not red. 0 clashes
  (`test_tour_clash.py -k lifting_wrap`).
- **PC check `lifting.wrap`** (`pccheck/lines/lifting.py`, order 245): the same steps on a fresh project, then Hook to
  here + Hang, the check above, a small processor picture (`_cpu_still`), metrics "card to Put on" and "hook + hang".
- **Function entry** `lifting.wrap` (`core/functions/lifting.py`, short "Round a part" – 16 characters at most), guide
  anchor `lifting-wrap`, tour stop, PC line, the window's button.
- **Guide:** a section "Slings round a part (choke, basket)" under the Lifting gear window, with the window picture
  (`docs/img/gear_wrap.png`, from the real-app test's 100 % window shot, 1300 px as `gear_window.png`) and a 100 % crop
  of the two slings (`gear_wrap_crop.jpg`); guide question "choke a sling round a pipe" (top 3 without a SEARCH-WORDS
  line – that list is full at 80 rows).
- **Real-app test `tools/ui_test_wrap.py`** (META key `wrap`, 15 checks): opens the window, the card, the section lit
  under the mouse over the pipe, a click on a saddle refused ("Not the load …"), two real clicks → spots A and B, one
  Ctrl+Z takes B back, Ctrl+Shift+Z puts it back, Put on the load draws both slings (children of the pipe, nothing
  red), **one Ctrl+Z takes Put on back** (no sling drawn, spots kept), Ctrl+Shift+Z draws them again, Take off. The
  set starts from the card (a click), not by dragging "Round a part" from the strip – the drag is 0604b's canvas test.
- **0604a's open point done:** the scene's Detail setting (props for scale) now reaches the slings drawn round a part
  (`props_scale.apply_detail`, one loop; the test failed before the change).

**Tests:** new `tests/test_lifting_wrap_visible.py` (3, ~4 s): the copy check; the example's numbers (2 chokes ~121°,
rating 1.60 t, no words at Put on, tilt < 0.5°, C4 ok, Rigging's two rows); the Detail switch reaching the drawn slings.
`test_functions.py`, `test_user_guide.py`, `test_places.py` green (52); the PC line alone OK; `ui_test_wrap.py` 15/15
locally; the precheck passes.

**Measured** (web machine, 4 cores Intel Xeon 2.3 GHz, Blender 5.2.3 as a Python module, draft): the card to Put on
with two clicks **0.51–0.54 s**, Hook to here + Hang with 2 slings **0.22–0.23 s**, the whole PC line 3.4–5.5 s; in the
real app the section preview under the mouse a few ms (in the test's json).

**Open points (follow-up rows for the lead – files of 0604b / 0604c)**
- **The window cannot change a sling's length** (nor a node's WLL): the card's 2 t × 3 m round slings choked twice
  round the Ø610 pipe always lean > 20° along it (amber). A length / WLL field for the selected leg node in the words
  page (0604d's `ui_gear.py` / `ops_gear.py`) would let a user do what the tour's example does in code.
- The canvas's summary line says "Rating 2.24 t … limited by round sling A" while Put on says "rating 1.60 t" for the
  same set (2 t × 0.8 in a choke): the canvas does not yet take the hitch's factor (0604b's `gear_nodes`).
- 0604b's open point stands: `gear_window.put_on_wraps` does not call `gear_nodes.rated(ld, result)`, so an end's dot
  shows its spot but not the sling's amber checks.
- The window's top line still says "click the holes on the load" for a set of slings round a part (0546 / 0604c's
  window text).
- The drawn loop round the hook is not seated on the hook's bowl (0604a / 0604e open point, `lifting_shapes.hook_seat`).
- No subagents ran; no independent review (no Windows code).

**Runs:** 4 on GitHub – the `[full run]` (red: the SEARCH-WORDS list over its 80 rows and the tour snapshot not written
again), a second `[full run]` (red: the PC-check and function-list snapshots; cancelled by the fix), a third `[full run]`
(green after re-running `test_lifting_path_app::test_drag_is_no_slower_with_the_plan`, a timing test outside this task),
then the run after the claim and merge of `main` (full mode, green). `main` moved by queue lines before the
fast-forward (merged once more, no run needed). Released as **0.2.500**.

**Owner's check (on your PC, after Update now)**
1. Help > Make test tour project… (or open the test tour project), go to the stop **"Lifting: slings round a part"**
   and press **Go**. You should see a blue pipe hanging level under the AT-40's hook on two green round slings, each
   wrapped once round the pipe with its eye pulled tight on top.
2. In **8 Lifting plan > Rigging** you should see two rows "Sling A round PIPE – choke 121°, 1.60 t" and "Sling B …",
   and in the checks a green row "Slings round a part".
3. Press **Remove** under Rigging, then **Lifting gear…**. In the window, click the card **2 slings round a part**.
4. Click on a saddle under the pipe (right): the words beside the mouse say "Not the load …" and nothing is picked.
   Move the mouse over the pipe: a ring lights where the sling would go. Click once a little left of the
   middle, once a little right of it – markers **A** and **B** appear. Press **Ctrl+Z**: B goes; **Ctrl+Shift+Z**
   brings it back.
5. Press **Put on the load**: both slings are drawn round the pipe. The card's slings are 3 m long, so the words under
   the canvas show an amber line "The sling leans …° along the part" – nothing red. (The tour's set uses 5 m slings;
   the window cannot change a sling's length yet – open point.)
6. Select node **A** and press **Basket**, then **Put on the load** again: sling A now goes under the pipe and up on
   both sides. Ctrl+Z puts it back to a choke.
7. Run the PC check (Help > Fresing Render PC check…): the line **"Slings round a part: two chokes clicked on a pipe,
   Put on the load, hung on the hook"** should be OK with a small picture of the pipe on its slings.

