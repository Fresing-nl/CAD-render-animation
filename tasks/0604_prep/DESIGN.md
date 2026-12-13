# Prep 0604 – Slings round a part W3: in the app – design

**Prep session, 10 Dec 2026** (Claude Code on the web, Opus · High). Made from: study 0504 (report, the owner's picks
`1 end-node · 2 click-square · 3 button · 4 red-only · 5 tick-pads` and his note), 0602's hand-over
`tasks/0602/WRAP-PATH.md` and its core on its branch (`claude/zealous-johnson-43b9p2` at `881514d`: `core/lifting_wrap.py`,
the `round_part` / `web_sling` kinds in `core/lifting_set.py`), 0603's brief (no code pushed yet), the Lifting gear
window of 0546 / 0545 / 0548 on `main` at `3c35081`, and study 0585 (how to cut a feature).
**Prototype:** branch `prep/0604-slings-in-app` (never merged; on top of a merge of 0602's branch) –
`fresing_render/blender/lifting_wrap.py`, `FRLiftWrap` + `FRLiftLoad.wraps` in `props.py` (+ `fields.json`),
`tools/make_test_wrap.py` (an invented pipe on two saddles + a chamfered box beam), `tests/test_lifting_wrap_prep.py`
(**10 tests, all green, ~10 s**; with 0546's and 0602's own tests 108 green).

## In short

- **Everything W3 needs works on 0602's core as it is** (bpy module, the invented test model): a click on the pipe
  stores the end, the plane preview is the pipe's own section (the saddles under it left out), Put on the load gives a
  natural **choke of 120 ± 3°**, rated 0.8, the sling's middle line within 4 mm of the pipe + half its thickness; two
  web slings choked round the chamfered box beam say **"Edge protection needed"** (amber) and the ticked pads turn it
  green (pick 5); a hung load's drawn leg ends **on the hook (< 2 cm)** and follows the hook when it moves; a save and
  reopen gives the same wrap again; a model update keeps the spot (part uid) and says "pick the spot again" (amber) when
  the part changed under it, red when it is gone.
- **Measured** (web machine, 4 cores Xeon 2.3 GHz, Blender 5.2.3 as a Python module, draft meshes): the plane preview
  **2.7–4.7 ms a mouse move**; Put on the load **28–34 ms** (one choke, pipe) and **36–54 ms** (two web slings, beam);
  **Over the balance point 0.36–0.55 s** (two chokes, the pipe 4.6° → 0.0°).
- **The stored end:** its own collection **`FRLiftLoad.wraps`** (`FRLiftWrap`: `node`, `obj`, `co`, `axis` – 4 saved
  choices). Not the lift points' `FRLiftPoint`: about ten places read `ld.points` as padeyes (Rigging's legs, lengths,
  masses, the plan, the gear window's numbers, `unbind_missing` which would delete a wrap). The end's own choices
  (hitch, wraps, turn, choke place, pads) stay in the set's text as 0602 made them; the part and spot are filled into
  a **copy** of the set when it is solved, so a set saved to the library never carries one project's part.
- **What the canvas does today with the new kinds (found by a probe):** it **drops** `web_sling` and `round_part` nodes
  silently (no node class – they are in 0602's `LS.LATER`), `gear_layout.decide` says "The round a part is full"
  instead of "is an end", and lets a shackle in **between** a web sling and its end (which `problems` then refuses);
  `gear_points.target` says "0 lift points" for a set of wraps only. All four are P1 / P2 work below.
- **Not in 0602's core, needed by W3:** "Over the balance point" (pick 3) – proved on the prep branch as a 1-D secant
  search on the part's pitch (the roll of a round part about its own axis is no tilt this button can fix); proposed as
  a pure function in `core/lifting_wrap.py` (P0, additive). **Slings from a spreader's hooks** (the study's picture f):
  0602's `End.top` is a *fixed* point – a spreader that swings is a second body the core does not hang. Owner / lead
  question Q2.
- **Cut (study 0585):** **P0** API (new `blender/lifting_wrap.py`, `props.py` + `fields.json`, a line in `lifting.py`,
  `balance` in the core) → **P1** canvas + pictures ∥ **P2** the window's click, preview, Put on ∥ **P3** the end's
  settings + cards ∥ **P4** Hang on the hook, the Rigging panel, the plan → **P5** the visible bits (test model, tour,
  PC check, function entry, guide, real-app test). Six briefs in `BRIEF-DRAFT.md` (draft – lead review).

## What the owner's picks ask of W3

| Pick | Means for W3 | Where |
| --- | --- | --- |
| 1 end-node | "Round a part" is an **end node** on the canvas, beside "Lift point", below a round sling, web sling or chain | P1 |
| 2 click-square | **one click** on the part = the spot; the sling's plane square to the part there (CAD round face's axis first, else the mesh's – 0602's `axis_at`); **a typed turn** for a slant (no drag – see Q4) | P2, P3 |
| 3 button | **Over the balance point** – a button on the selected end | P0 (core), P3 (button) |
| 4 red-only | only red checks stop **Put on the load** (`lifting_wrap.blocks`); amber ones show in the words and on the end's node dot | P2 |
| 5 tick-pads | **Pads on the edges** tick on the end; a padded sharp edge → the green line, 0603 draws a plain pad | P3 (tick), P0 (draw) |
| note | slings must look real (0603's shapes and looks) – W3 draws 0603's meshes, never its own | P0 |

## Files

| File | New / shared | What | Piece |
| --- | --- | --- | --- |
| `blender/lifting_wrap.py` | **new** | the app side (API below): the stored end, the filled copy, the ends from the parts' meshes, `solve`, `draw` (0603's meshes), `put_on`, `take_off`, `after_model_update`, `check_spots`, `preview`, `balance` | P0 |
| `blender/props.py` | core shared (additive → lane run) | `FRLiftWrap` (4 fields) + `FRLiftLoad.wraps` + the class in the register list (3 additions) | P0 |
| `tests/data/compat/fields.json` | shared list | the 6 new lines marked (prototype: `wraps`, `node`, `obj`, `co`, `axis` choice; `name` name; `fr_wrap` derived) | P0 |
| `blender/lifting.py` | Lifting shared | one line in `after_model_update` (l. 1219): `notes += lifting_wrap.after_model_update(scene, by_uid)` | P0 |
| `core/lifting_wrap.py` | 0602's (merged by then) | **additive:** `balance(ends, mass, cog, hook, index) -> (offset m, pitch deg)` – the prototype's search in plain Python | P0 |
| `core/lifting_set.py` | Lifting core | `web_sling`, `round_part` from `LATER` into `LEGS` / `KINDS` (0602's note says W3 does it); a template `"round part"` (1 round sling choked) and `"2 round part"` for the cards; `as_gear`'s sling material for `web_sling` | P1 |
| `core/gear_layout.py` | gear canvas core | `decide`: `END_KINDS` (nothing below a round part: "Round a part is an end: nothing hangs below it"); only a sling **right above** a round part ("Put a sling above it: a sling goes round the part, a shackle does not"); no connector put **between** a sling and its round part; `STRIP` + `DEFAULTS` (web sling 2 t × 3 m; round part `{hitch: choke, wraps: 1, turn: 0, pads: false}` + its letter); `next_letter` counts round parts too | P1 |
| `blender/gear_nodes.py` | gear canvas | node classes for `KNOWN` (or the new `KINDS`), the Shift+A families, `short_name("round_part")` = "A · choke · picked" / "A · pick the spot", the dot from the end's rating | P1 |
| `core/lifting_pictures.py`, `blender/gear_pictures.py` | gear pictures | a web sling and "Round a part" (a sling choked round a pipe's section) drawn from 0603's shapes; `SHAPES_VERSION` + 1 | P1 |
| `blender/gear_window.py` | the window | the click for a round-part end (any face of a load part), the plane preview in `draw_view`, a marker per wrap (its letter), `put_on` with wraps (`lifting_wrap.put_on`), `take_off`, `unbind_missing` / `clear_points` for wraps too | P2 |
| `core/gear_points.py` | window core | `target(g, selected, taken, wraps)`: the selected end (lift point or round part), else the first free lift point, else the first free round part; `NOT_PART` / `NO_SECTION` texts | P2 |
| `blender/ui_gear.py` | the window's pages | the selected round-part end's settings in the words page (below) | P3 |
| `blender/ops_gear.py` | the window's buttons | `fresing.gear_end_set(node, key, value)` (one undo step, refused in the Client view), `fresing.gear_end_balance`, `fresing.gear_end_repick`; two cards "Sling round a part", "2 slings round a part" | P3 |
| `blender/lifting_rig.py` | Rigging | `solve`: a set with round-part ends hangs by `lifting_wrap.solve(hook=the crane's hook)`; `_draw` draws the wraps instead of straight bars for their legs; `rigging_mass` + the slings round; `results` rows with the wraps' ratings; `check_hang` | P4 |
| `blender/ui_lifting.py` | Lifting panels | Rigging's list: a row per wrap ("Sling A round PIPE – choke 120°, 1.60 t") | P4 |
| `core/lifting_sheet.py` | plan sheet | the gear list: web slings; the hitch and its factor on a sling round a part | P4 |
| `tools/make_test_wrap.py`, `tests/data/test_wrap.step`, `fresing_render/data/test_wrap.step` | **new** test model | the prototype's maker (pipe Ø610 × 6 m on saddles, box beam 400 × 300 × 5 m, 20 mm chamfers) | P5 |
| `blender/tour.py` (+ `tour_sets/` after 0585d3), `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` + `docs/img/`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, `tools/ui_test_wrap.py`, `docs/TOOLTIPS-TODO.md` | shared | the visible bits (below) | P5 |

## Interfaces (fixed in P0 – the other pieces only call them)

### Saved data – `FRLiftWrap` on `FRLiftLoad.wraps`

| Field | Type | kind in `fields.json` | Note |
| --- | --- | --- | --- |
| `name` | String (PropertyGroup's) | name | the end's letter ("A"), for lists |
| `node` | String | choice | the "Round a part" end's id in the set |
| `obj` | Pointer Object | choice | the part the sling goes round |
| `co` | Float × 3 | choice | the clicked spot in the part's own coordinates (m) |
| `axis` | Float × 3 | choice | the part's direction there (a CAD round face's axis, part coordinates); 0 = read from the mesh |
| `fr_wrap` (key on a drawn wrap object) | JSON | derived | end id, hitch, angle – for tests and the words |

The end's choices are **not** Blender properties: they are keys of the end node in the set's text (`fr_gear_set`, a
choice already): `hitch` (choke / basket), `wraps` (1 / 2), `turn` (°), `choke_at` (° or absent = towards the hook),
`pads` (bool) – 0602's `_round_part_problems` checks them. `part` and `spot` are 0602's node keys too, but **only the
filled copy** carries them (`filled(g, ld)`, world m, the part's uid) – the load's own set never does.

### `blender/lifting_wrap.py` (P0)

| Function | Does |
| --- | --- |
| `end_ids(g)` | the set's round-part end ids, in order |
| `point_of(ld, nid)` | the end's `FRLiftWrap` or None |
| `mesh_local(ob)` / `mesh_world(ob)` | the part's triangles (`foreach_get`, cached per mesh name + counts; cleared at `load_post`) |
| `spot_of_hit(ob, polygon, loc, normal)` | (spot, axis) in part coordinates: `joints.axis_from_hit` for a round face, else axis 0 |
| `pick(ld, nid, ob, polygon, loc, normal)` | stores the end's spot; `ValueError("Not the load – …")`; the caller pushes the undo step |
| `pick_ray(scene, ld, nid, origin, direction)` | the same from a ray (tests, tour, PC check) |
| `preview(ob, loc, turn=0, axis=None)` | (closed outline, world points; the plane's normal) – the slice round the spot, `LW.WrapError` when the cut is not closed |
| `filled(g, ld)` | a copy of the set with `part` / `spot` filled in |
| `ends(ld, g=None)` | (`LW.End` list, problems in words) |
| `solve(scene, ld, hook=None)` | `LW.Result`; hook None = straight over the CoG high enough for the longest sling (the window's rest hang); `ValueError` in words |
| `draw(scene, ld, res, parent=None)` | one object per path from **0603's mesh** (Q5), parented to its part (rides with the load), tagged `lifting_rig.TAG`, in `ld.rig_objects`; both detail levels in one mesh with `fr_lod` + the props-for-scale switch (task 0155's "FR prop detail" pattern) |
| `put_on(scene, ld)` | solve + draw + the words (`[(text, "bad" / "warn" / "ok")]`, red = `"bad"` only from `LW.blocks`) |
| `after_model_update(scene, by_uid)` → notes | each wrap to its part's new object by uid; `check_spots` words as notes; a set that was put on is put on again (Q3) |
| `check_spots(ld)` | [(amber / red, words)] – `LW.spot_words` after `LW.spot_distance > LW.CHANGED` |
| `balance(scene, ld, nid=None)` | Over the balance point: the end moved along its part's axis (core `balance`), stored, one undo step by the caller; returns the pitch left (°) |

### `core/lifting_wrap.balance` (P0, additive to 0602's module)

`balance(ends, mass, cog, hook, index, tries=14) -> (offset_m, pitch_deg)`: one end → the offset that puts its spot
under the CoG along the plane's normal; two or more → a secant search on the **pitch** (the part's axis against the
level, sign by which end is low) until |pitch| < 0.05°. Prototype: 4.6° → 0.0° in 0.36–0.55 s (5–8 solves).

## The window (P2 + P3) – what the user sees

- **Canvas (P1):** "Round a part" in the gear strip under **Ends** (the group "Lift points" renamed "Ends": Lift point,
  Round a part); "Web sling" under Legs and slings. A round-part node shows its picture, its letter and "choke · picked"
  / "pick the spot", the dot from its rating (red / amber / green).
- **The click (P2):** with a round-part end selected (or none selected and every lift point taken, a round part still
  free), the load's view lights the **section under the mouse** – the slice's outline drawn thick in the hover look,
  the plane as a faint disc – and a click puts the end's spot there ("Sling A: round PIPE, choke – Put on the load to
  see it"). Refusals beside the mouse, as for holes: "Not the load – …", "The cut through the part is not closed here –
  click on its body". A marker with the end's letter sits on the spot; a click on it selects the node.
- **The end's settings (P3)**, in the words page when its node is selected – one row each, values through
  `fresing.gear_end_set` (one Ctrl+Z each):
  Hitch **Choke | Basket** · Wraps **Once | Twice** · Turn the plane **‹ 15° · [ 0° ] · 15° ›** · Choke point
  **Towards the hook | Where I put it** · **☐ Pads on the edges** · **Over the balance point** · Pick the spot again ·
  the end's own check lines (amber / red) under them. Client view: shown, greyed.
- **Put on the load (P2):** a set with round-part ends goes through `lifting_wrap.put_on`; red stops it in words,
  amber shows. **Take off** removes the wraps' objects too.
- **Hang on the hook (P4):** the crane's hook is the top; the wrap is drawn once, a child of its part – the hang's empty
  moves the part and the wrap with it; Set down / Remove as today. Lift path and lead motions move the hook only:
  nothing is worked out per frame (the study's finding; G3's per-moment hang is later).

## Risks

- **0603 not merged when W3 starts** – P0's `draw` needs its mesh function (Q5); the prototype's plain band
  (`band_mesh`) is the stand-in for tests only, never shipped.
- **Running beside it:** 0605 / 0606 (own lifting gear – 0606 "the window pattern shared with 0546" may touch
  `gear_window.py` / `ops_gear.py` / `ui_gear.py`), **0610** (multi-crane M2 – "the hang across two cranes' sets",
  likely `lifting_rig.py`), 0585c (a class line on every operator: `ops_gear.py`), 0585d1 / d2 / d3 (PC check, function
  list and tour sets moved one file per area – P5 writes where they put them). The lead orders P2 / P3 / P4 against
  them (one task per file).
- **Big parts:** the slice reads the whole part's mesh once (`foreach_get`, cached); a 20,000-triangle part took
  3–12 ms in the study. A huge one-part weldment (1 M triangles) was not measured – P2 measures the preview on the
  Stress model's largest part and throttles the hover to `LIVE_EVERY` if it is over ~20 ms.
- **Undo:** the click and each setting push one step through `gear_nodes._push` (the 0546 pattern); the drawn wraps
  are derived – after Ctrl+Z of a Put on they go with it as the lift points' gear does today (0565's rule: no modal
  changes IDs while passing Ctrl+Z through – the window's click is an operator, not a modal).
- **A part made of several separate shells** (a merged object): the slice keeps only the loop round the spot (0602's
  `section`) – checked by 0602's test; P2 adds the window's refusal text when nothing closed is round the spot.

## Questions for the owner (the lead asks; a recommendation each)

1. **Lift points and slings round a part in one set** (e.g. two padeyes at one end, a choke at the other)? 0602's
   solve can take lift-point legs, but the window's Put on places shackles with G1's `place`, which knows no wrap.
   **Recommended: not in W3** – such a set is refused in plain words ("Use lift points or slings round a part in one
   set, not both – for now"); a later task if you want it.
2. **Slings round a part from a spreader's hooks** (the study's picture f, two pipe spools under a frame): the core
   hangs the load from fixed tops only; a frame that swings is a second body. **Recommended: a follow-up (W4: 0602's
   core hangs spreader + wraps as two bodies, then W3's window allows it)**; until then refused in words.
3. **After a model update**, when the set was put on: make the wrap again by itself (recommended – the spot is kept,
   the wrap is derived, ~30 ms a sling) or wait for Put on the load?
4. **Turning the sling's plane:** typed angle with ‹ 15° › buttons (recommended – pick 2 was "one click, square to the
   part"); a drag on the view is a later item.

## For the lead

5. **0603's mesh function:** W3 calls one function per path – proposed `lifting_shapes.wrap_sling(path: dict,
   detail: int) -> Mesh` (rest frame; pieces with their look keys: sling, label sleeve, pad; both detail levels or one
   per call). Please fix the name with 0603 before P0's brief goes out.
6. **0602's `part` / `spot` node keys:** W3 fills them only in a solving copy; ask 0602 (or P1) to say so in
   `lifting_set`'s docstring, so no one writes them into a saved set.
7. **A Heavy line?** The wrap's cost grows with the part's mesh, not the model; the study's worst case (40 slings on 40
   loads, 6 s once at Put on) is a set nobody makes. Recommended: no Heavy line; P2's measurement on the Stress
   model's largest part goes into its report.

## Measurements (`results/times.json`)

Web machine, 4 cores Intel Xeon 2.3 GHz, Blender 5.2.3 as a Python module, the invented `test_wrap.step` at draft:
preview first 3.5–4.7 ms, then 2.7–3.2 ms per mouse move (20 spots along the pipe); Put on the load 28–34 ms (one
round sling choked round the pipe) and 36–54 ms (two web slings choked round the box beam, the edge check across the
band's width included); Over the balance point 0.36–0.55 s (two chokes 2.7 m apart, the second 0.3 m off the balance
line: pitch 4.6° → 0.0°). Each over 3 runs of the prototype's tests.
