# 0624 prep – mezzanine + stairs, saw-tooth roof, roof steel, walkways and markings (DESIGN)

**Prep of task 0624** (row P0624 in TASKS.md), 14 Dec 2026, Claude Code on the web (4 cores, no graphics card).
Source: study 0571 (pick W4: mezzanine + stairs, saw-tooth roof, trusses, roof lights, walkways / markings), 0618's
`core/workshop.py` and its hand-over `tasks/0618/WORKSHOP-API.md`, 0620's `blender/maker_workshop.py`, 0621's
`core/workshop_looks.py`, the 0623 prep (`tasks/0623_prep/`). **Prototype:** branch `prep/0624-mezzanine-roofs`
(commit 6226161) – never merged; the build tasks take files from it with `git show`.

## 1. What the prototype proves

| Thing | State on the prep branch | Proof |
| --- | --- | --- |
| Saw-tooth roof | roof kind `sawtooth`: `teeth` (0 = one per ~8 m), `pitch` 10–35°, `glazing` 60–85° (the steep face), `saw_flip`; walls and gables follow the zigzag; valley gutters (full detail); UVs in metres | 30 tests in `tests/test_workshop_0624.py`, pictures `img/outside_sawtooth.jpg`, `outside_glazing.jpg` |
| Roof steel | room `steel` = `none` / `rafters` / `trusses` (Pratt, level bottom chord) + purlins ≤ 1.8 m apart; frames on the room's column lines; cut upright where they meet the roof (no corner pokes through) | tests (every roof × kind), `img/inside_hall_trusses.jpg` |
| Ceiling for 0623 | `workshop_steel.ceiling(ws, rid, x, y)` = the lowest thing under the roof there (truss chord, rafter, or the roof); lamps hang under the steel | tests |
| Mezzanine + stairs | `Workshop.mezzanines` (list of dicts, §3); deck, edge beams, joists, SHS columns ≤ 4.5 m, guard rails 1.1 m with knee rail + toe board on free edges; stairs: straight, `out` / `left` / `right`, in-line landing above 3 m rise | tests (2h+g 0.60–0.66, 30–45°, landings), `img/inside_shop_mezzanine.jpg` |
| Markings | `Workshop.markings`: `line`, `walkway`, `zone`, `hatch`, 2 mm over the floor, 0621's marking looks | tests, the shop picture |
| Rebuild in place | `changes(ws, old, mezzanine="m1")` → only that mezzanine; `marking=` → only `markings`; a roof change → its room's steel too | tests + Blender times (§5) |
| Saved data | no new field outside the workshop dict; `FORMAT` stays 1 (additions only); a dict without the new keys builds as before | round-trip test, the 0618 tests unchanged except §7 R2 |

All of 0618's / 0620's / 0621's workshop tests still pass on the prep branch (452 core, 56 bpy).

## 2. Files

**New (one owner each):**
- `core/workshop_steel.py` – rafters, trusses, purlins, `ceiling`, its problem sentences.
- `core/workshop_mezz.py` – mezzanines, stairs, rails, `stair_steps`, `along_wall`, its problem sentences.
- `core/workshop_marks.py` – markings.
- `blender/ops_maker_mezz.py` (0624c) – the view tools: Draw mezzanine, Add stair, Draw marking.
- tests: `tests/test_workshop_0624.py` (rename per module in 0624a), an independent test file, a bpy test.

**Shared (named – merge `main` first):**
- `core/workshop.py` (0618's) – roof kind `sawtooth`, four room fields, `_Frame.breaks`, `_build_saw`, the add-on hook
  (`ADDONS`), lamps under steel, 6 KINDS appended. **0623a also edits it** (`room_frame`, `check`): same lane, so they
  run one after the other; whichever goes second merges `main`. 0623 prep names `ceiling()` as 0624's: if 0623a goes
  first it reads the roof's underside and 0624a switches it to `workshop_steel.ceiling` (one line, §6).
- `core/workshop_looks.py` (0621's) – FIXED looks for `steel`, `handrail`, `tread`, `deck`; the marking field; the
  glazing look (Q1).
- `blender/maker_workshop.py` (0620's) – change calls `add_mezzanine`, `set_mezzanine`, `remove_mezzanine`,
  `add_stair`, `set_stair`, `remove_stair`, `add_marking`, `set_marking`, `remove_marking` (each one `_change(scene,
  edit, mezzanine=… | marking=…)`); `problems` already reads `W.check`.
- `blender/ui_maker_workshop.py`, `props.py` (FRMaker get / set fields only, never `update=`) – 0624b. 0621f and 0623b
  also add rows there: one at a time in the lane.
- `blender/maker_workshop_draw.py` (0620's view drawing) – 0624c adds the mezzanine / marking outlines.
- `blender/floor_wear.py` (0621's) – additive: a walkway is a people lane (0624a, small).
- the tour set "maker", `pccheck/lines/looks.py` or a new area file, `core/functions/<family>.py`, the guide's
  workshop file, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json` – 0624d.

**Never:** `blender/surroundings.py`, `world.py`, `ui.py`, `reimport.py`, `animation.py`, `handlers.py`.

## 3. Saved data (all inside the workshop dict, `maker.workshop`)

No new Blender property is stored; `tools/compat_fields.py` sees nothing new (the page's fields are get / set).

| Where | Key | Kind (fields.json words) | Default = as before |
| --- | --- | --- | --- |
| Room | `roof` gains `"sawtooth"` | choice (a new value at the end of `ROOFS`) | – |
| Room | `teeth` int ≥ 0 | choice | 0 = one tooth per ~8 m (`TOOTH`) |
| Room | `glazing` ° 60–85 | choice | 70 |
| Room | `saw_flip` bool | choice | False (glass faces +v; flip it to face north) |
| Room | `steel` `none` / `rafters` / `trusses` | choice | `none` (Q2: a NEW workshop may start with steel) |
| Workshop | `mezzanines` list | choice | [] |
| Workshop | `markings` list | choice | [] |

Mezzanine:
```
{"id": "m1", "x": 20.0, "y": 18.0, "length": 14.0, "depth": 5.0, "turn": null, "deck": 3.2,
 "stairs": [{"edge": "front", "at": 0.0, "width": 1.0, "run": "out"}],
 "rails": "free", "deck_material": "", "steel_material": ""}
```
`turn` null = along the room's ridge; `rails` `free` (edges not against a wall) / `all` / `none`; edges front / right /
back / left in its own frame; `at` = the stair's middle along the edge from the edge's middle.

Marking:
```
{"id": "k1", "kind": "walkway", "points": [[2, 3], [20, 3]], "closed": false, "width": 1.2, "line": 0.1,
 "look": "marking_yellow"}
```
Unknown keys in either dict are kept (0618's rule; `test_unknown_keys_are_kept` holds a mezzanine with `"lift"`).

**Surface KINDS** appended at the end (0618's order kept): `steel`, `deck`, `deck_under`, `handrail`, `tread`,
`marking` (28 kinds). Existing workshop meshes get the new slots once, at their next rebuild (0620's "slots for every
kind from the start" costs ~1.5 s at 25k objects – measure in 0624a, §7 R5).

## 4. Interfaces

**Add-on hook in `core/workshop.py`** (so the three new modules stay out of 0618's file):
```
ADDONS = ("workshop_steel", "workshop_mezz", "workshop_marks")
each module:  plan(T, detail) -> {part name: builder}      # joins _plan
              changes(T, rooms: set, **items) -> set        # joins changes(); items: mezzanine=, marking=
              check(ws, T) -> [Problem]                     # joins check()
W.changes(ws, old, mezzanine="m1")   W.changes(ws, old, marking="k1")
```
Part names: `steel <rid>` (full detail only), `mezzanine <id>` (simple: deck + columns + stair, no rails / joists),
`markings` (one part, all markings; flat faces, ~1 ms).

**Public calls:**
- `workshop_steel.ceiling(ws, rid, x, y) -> float` – for 0623 (crane under trusses) and the mezzanine's head room.
- `workshop_steel.rafter_depth(span)`, `truss_depth(span, roof)`.
- `workshop_mezz.stair_steps(deck, width) -> {"risers", "rise", "going", "run", "treads", "angle"}` (treads from the
  top as (t0, t1, z); a landing is a long tread).
- `workshop_mezz.along_wall(ws, rid, side="back", depth=5.0, deck=3.2, stair="front", …) -> dict` – a mezzanine
  against a room's wall, the page's "Add mezzanine" without a click (0624b) and the tour's set-up.
- `workshop_mezz.stair_outline(P, st)` – what the view draws and the floor wear keeps clear.

**Problems** (each a `Problem` with `{name}` values, numbers through `core/units.show`):
`steel_low` (truss chord under 2.5 m), `mezz_room` (not in one room), `mezz_wall` (through a wall),
`mezz_head` (too little head room between the deck and the roof / steel), `mezz_under` (too little clear height
under the deck's beams), `number` (a value out of range – a safe value is used), `stair_wall`
(a stair runs into a wall or off the room), `no_stair` (remark: a mezzanine without a stair), `mark_points` (too few points),
`mark_floor` (remark: a marking off the floor). When 0623 lands: `mezz_runway` (a mezzanine under a crane's sweep) –
0623a or 0624a, whichever is second.

## 5. Numbers (web machine, 4 cores, Blender 5.2.3 as a Python module; Cycles CPU)

The example: a saw-tooth hall (trusses) + a flat shop (rafters) + one mezzanine with a stair + 4 markings.
- Core `parts(full)`: 49 parts, 6,566 triangles, **0.011–0.031 s**; one mezzanine 0.004–0.005 s.
- In Blender (`tasks/0624_prep/proto_render.py`, `numbers.json`): first build 1.9 s, 42 objects. Steel hall 1,760
  triangles, steel shop 168, mezzanine 896, markings 89. Change the deck height **0.016 s** (1 part rebuilt), turn the
  stair 0.015 s (1), a marking 0.012 s (1), the hall's eaves 0.076–0.078 s (34 parts).
- Renders 960 × 540, 16 samples: outside 7.1 / 8.2 s, inside the hall 23.3 s, the shop 28.8 s.
- **Not measured:** the 25k-object project (0620's slot rule, the new kinds' slots) – 0624a measures it.

## 6. Split into pieces

```
0624a API (no button) ──► 0624b page ∥ 0624c view tools ──► 0624d tour · PC check · functions · guide · pictures for OK
```
- **0624a** – the three core modules + the `core/workshop.py` changes from the prep branch, an independent tester, the
  change calls in `maker_workshop.py`, the real looks of the new kinds (0621's style, `workshop_looks.py`), walkways in
  the floor wear, the 25k measurement, `ceiling` hooked into 0623 if it is on `main`.
- **0624b** – the page: room rows (Roof Saw-tooth: Teeth, Glass angle, Glass faces the other way; Roof steel), steps
  "Mezzanines" (list, Add along a wall, its fields, its stairs) and "Floor markings" (list, kind, width, look).
- **0624c** – the view: Draw mezzanine (two corners, snaps from `workshop_trace.Snapper`), Add stair (click an edge),
  Draw marking (a chain of clicks, Enter / double-click ends, close on the first point), drag a mezzanine.
- **0624d** – tour stops, PC-check lines (with the three roofs outside + inside as pictures – the study asked for
  them), function entries, guide, search words + questions, a real-app test; the owner's OK on the pictures.

## 7. Risks

- **R1 `core/workshop.py` is shared with 0623a** – one after the other; the hook (`ADDONS`) keeps 0624's own code out
  of it.
- **R2 the independent test's dict changed:** 0618's independent tester guessed a mezzanine shape for
  `test_unknown_keys_are_kept`; the prep branch puts the real shape in (same check: the extra key `"lift"` is kept). The
  lead OKs this one edit of another task's independent test.
- **R3 stair numbers** are from EN ISO 14122-3 "as usually quoted" (risers ≤ 0.19 m here, the study said ≤ 0.20;
  2h+g ≈ 0.63; goings ≥ 0.25; 3 m per flight; rails 1.1 m / knee / toe 0.15; handrail 0.9 m) – **not checked at the
  source**. 0624a checks them (or names a free source) before they become tests.
- **R4 the glazing looks grey** from outside and the inside is not visibly brighter (F1 below) – Q1.
- **R5 25k objects** not measured; the new slots on existing meshes cost once.
- **R6 hatch at a distance:** 0.12 m stripes blend into a solid patch far away (F2; the geometry is right, 58 %
  painted). A far fade or wider stripes – 0624a picks after a look.
- **R7 not drawn yet:** downpipes in the saw-tooth valleys, wind bracing, a stair's quarter turn, an office under the
  mezzanine (Q4–Q6).

**Findings from the pictures** (`img/`): F1 – the saw-tooth glass uses 0621's `rooflight` (opal) look: it reads as
grey sheet from outside and gives no visible daylight inside. F2 – see R6. Trusses, purlins, mezzanine, stair, rails and
walkways look plausible at 960 px; the owner should judge at full size (0624d).

## 8. Questions for the owner (★ = the drafts' default)

1. **Saw-tooth glass:** ★ clear glass (daylight shows inside) · opal like today's roof lights · polycarbonate.
2. **Roof steel in a NEW workshop:** ★ rafters under sloped roofs, trusses under flat roofs wider than 15 m · always
   none (tick it on). Workshops made before stay as they are.
3. **Mezzanine deck:** ★ chequer plate (galvanised) · chipboard · open grating.
4. **An office under the mezzanine** (glass front, door – study's "More"): now · ★ later (own task).
5. **Symbols on markings** (arrows, pedestrian signs): ★ later · now.
6. **Stairs:** ★ straight with an in-line landing now, quarter turn later · both now.
7. **Handrail colour:** ★ safety yellow RAL 1023 · galvanised · light grey RAL 7035.
8. **Roof steel in the simple (Shell) view:** ★ no (full detail only) · yes.

Lead items: the order 0623a / 0624a (R1, `ceiling`), the independent-test edit (R2).
