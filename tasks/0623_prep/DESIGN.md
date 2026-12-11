# P0623 – Design: overhead cranes on a runway in the Workshop maker (Surroundings W3)

**Prep session** (CLAUDE.md 2, "Prep sessions"), 11 Dec 2026, web machine (4 cores, no graphics card). Read: study
0571 §2.7 and its picks (`crane=C1`, `jib=W6`), 0617's report (the crane, 0.2.465), 0618's hand-over
`tasks/0618/WORKSHOP-API.md`, 0620's design (`tasks/0620_prep/DESIGN.md` §7, the hook `AFTER`) and the code of
`core/workshop_crane.py`, `blender/workshop_crane.py`, `core/workshop.py`, `blender/maker_workshop.py`,
`ui_maker_workshop.py`, `maker_simple.py`, `ops_maker_workshop.py`.
**Prototype:** branch `prep/0623-runway-cranes` (= `main` at 11 Dec 21:5x + 3 files + 2 small edits, below). Never
merged. **Numbers:** `numbers.json` (written by `tests/test_maker_cranes_proto.py` on that branch). **Picture:**
`crane_in_workshop.png` (1280 × 720, 48 samples, 2.3 min on the CPU – the workshop in its plain stand-in colours: 0621
makes the looks).

## 1. What the owner gets

In the Surroundings maker's Workshop tab a step **Cranes**: *Add crane* in the picked room puts a runway on the
room's columns (or on brackets on its walls when it has none) along the room's long side, and a crane on it whose
**span, runway length and rail height follow the room**: drag a corner, raise the eaves, switch columns on – the crane
follows and keeps its joints, their values and its lead motion. Per crane: capacity, one / two girders, the hook's
lowest point, Pendant / Radio (and the remote in the scene or not), walkway, **a colour per section** (bridge, trolley,
hook block, runway – the owner's wish at 0617), a second crane on the same runway. The Simple page's *Crane* tick
(greyed since 0620d) makes one. The crane plays in lead motions (*Lift and move* from the door to the machine).

## 2. The files

| File | Owner (piece) | What |
| --- | --- | --- |
| **new** `core/workshop_runway.py` | 0623a | the runway entry of `ws.cranes`; `plan(ws)` → every crane's choices + place + problems; `check(ws)`; `new_entry` |
| `core/workshop_crane.py` (0617's) | 0623a | additive: supports `"BRACKETS"` + `brackets`, `bracket_out`, `bracket_on`, `keep_free` fields; the brackets' shapes in `_runway`; `envelope(c)` from the sizes; `from_data` reads a list |
| `core/workshop.py` (0618's) | 0623a | additive: a public `room_frame(ws, rid)` (today the prototype reads `_Topo` / `_Frame` / `_column_points` / `_wall_gap` / `_section` – privates); `check()` ends with `workshop_runway.check(ws)` (lazy import); `from_data` keeps `cranes` as it is (it does) |
| **new** `blender/maker_cranes.py` | 0623a (+ 0623c adds the lead motion) | `sync` (the `AFTER` hook), `roots`, `HOLD`, the change calls |
| `blender/maker_workshop.py` (0620a's) | 0623a | `machine_roots` leaves the cranes out (§6 finding F1); `problems()` gets the cranes' sentences through `check` |
| `blender/ui_maker_workshop.py` (0620c's) | 0623b | the step **6 Cranes** (§5) – shared with 0621f / 0622: whoever merges second merges `main` |
| `blender/props.py` (`FRMaker` block) | 0623b | the picked crane's get / set fields (never `update=`) |
| **new** `blender/ops_maker_cranes.py` | 0623b | Add crane, Add a second crane, Remove, the RAL search per section |
| `blender/maker_simple.py` (0620d's) | 0623b | the *Crane* tick live |
| `blender/ops_maker_workshop.py` (0620b's) | 0623c | `maker_cranes.HOLD` round a live corner drag; a click in the view picks a crane |
| `blender/maker_workshop_draw.py` (0620b's) | 0623c | the runway's two rails drawn in the maker's view while step 6 is open |
| tour set "maker", `pccheck/lines/scene.py`, `core/functions/scene.py`, guide, `fields.json` | 0623d | §8 |

## 3. Saved data (CLAUDE.md 6: choices only)

The workshop's ONE settings text (`scene.fresing.maker.workshop`, 0620a) holds the cranes in its list `cranes`
(0618 kept it free for this). One plain dict per **runway**:

```
{"id": "k1", "room": "r1", "on": "auto", "bay": 0, "rail_z": null,
 "cranes": [{"capacity_t": 10, "girders": 2, "hook_low": 0.8, "control": "PENDANT", "pendant_at": 0.85,
             "walkway": "AUTO", "colour": "RAL 1003", "colour_trolley": "", "colour_hook": "", "colour_runway": "",
             "remote": true, "name": "Overhead crane"},
            {…the second crane on this runway…}]}
```

| Key | Meaning |
| --- | --- |
| `room` | the room it runs in (0618's room id – it stays with the face that keeps most of its corners) |
| `on` | `"auto"` (the room's columns when it has them, else brackets on its walls) · `"columns"` · `"walls"` |
| `bay` | a room with a grid of columns: the bay it runs in (1 = between the first and second row …; 0 = by itself: the outer rows when no row stands between them, else bay 1) |
| `rail_z` | `null` = as high as fits (§4); a number = the user's height (a problem when the crane then reaches the roof) |
| `cranes[i]` | the crane's own choices – `workshop_runway.OWN` = 0617's `Crane` fields that are the user's. **Never** span, length, rail height, supports, brackets: those are worked out (§4) |

The crane's model is 0617's app-made model; its root keeps 0617's `fr_wcrane` (the whole `Crane` as JSON – here a
copy the workshop made) and **one new key** `fr_ws_crane` = its id in the workshop (`"k1"`, `"k1.2"` for the second on
runway k1) – kind **name** in `tests/data/compat/fields.json` (`compat_fields.py --record`). No new property group;
the picked crane's page fields are get / set on `FRMaker` and store nothing of their own (0620c's pattern) – they read
and write the entry in the text. Before the baseline: no upgrade step; the workshop's `FORMAT` stays 1 (the list was
there, its entries are new).

## 4. Where the crane goes (the rules – `core/workshop_runway.plan`)

Worked out from the room **as built** (0618's frame: u along the ridge / long side, v across):

1. **The rails run along u.** The faces that carry the beams: the two outer **column rows** (`column_points`, grouped
   by v; the columns' inner flange face = row + section depth / 2), or without columns the **walls' inner faces**
   (wall centre + half the thickest wall). A grid room runs in one bay (prototype: bay 1 by itself – a crane over the
   outer rows met the middle row: measured −5.7 m of "clearance"); a bay too narrow is said in words ("does not fit
   between the columns: 5.59 m, and a crane needs at least 5.68 m").
2. **Span** = the faces' distance − 2 × (the bridge's reach past a rail + `SIDE_GAP` 0.10 m). The reach depends on
   the crane's sizes and they on the span: worked out 3 × (it settles in 2). Measured on a 30 × 18 m hall with HEA 240
   columns: span 16.56 m (columns), 17.02 m (walls).
3. **Runway length** = end wall to end wall, `END_GAP` 0.05 m off their inner faces (29.60 m in a 30 m hall).
4. **Rail height** = as high as lets the crane's highest point (crab, walkway rail) keep `TOP_GAP` 0.20 m under the
   roof's underside over the whole width the bridge sweeps (a pitched or mono roof: its lowest point there), and – when
   the room has lamps – `LAMP_ZONE` 0.35 m more for the lamps to hang above the crane (Q1). Measured: eaves 8 m → rail
   5.77 m, hook up to 6.40 m; 6 m → 3.66 / 3.00 m (5 t single); 12 m grid bay, 32 t → 9.03 / 9.65 m; 7 m, 50 t → 3.42 /
   4.19 m. 0617's `fitted` raises a rail that is too low for its crane without a word: that `problems()` sentence is
   shown (0617's open point).
5. **Brackets** under each beam at every column of the row it rides on (or every bay of the size table on a wall),
   from the column's / wall's face to the beam (`Crane.brackets`, `bracket_out`); 0617's own supports `"HALL"` drew the
   beams floating.
6. **The lamps**: *Add crane* sets the room's lamp drop so its lamps hang between the crane's top and the roof (one
   line on the page says so); a lamp drop set lower later is a problem sentence ("The lamps … hang in the crane's way: a
   lamp drop of 0.40 m or less keeps them above it"). Measured lowest gap lamp → crane top: 0.10 m in all four halls.
7. **Two cranes on a runway**: the first draws the runway and parks at its start; the second's model stands at the far
   end turned half a turn (`runway=False`, its own name and colours) and parks there; each crane's bridge leaves the
   other's parked length free (`Crane.keep_free`), so neither can push into the other's parking place (they can still
   meet in the middle – the clash check shows it; Q3). Measured on 40 m: A travels 31.41 m and reaches 35.18 m; B is
   parked from 35.98 m.
8. **Not on a crane**: a room without a roof ("an overhead crane needs a hall round it" – a gantry crane is 0626's),
   a room that is not a rectangle where the bridge sweeps (to do in 0623a: the swept rectangle must lie in the room's
   outline and miss every room standing inside it), a room that went (its walls changed): the model is removed and the
   entry stays with a sentence, so Ctrl+Z or a new room brings it back.

**Clearances measured** (`numbers.json` `clear_*`; the bridge and trolley at both bridge limits × both trolley limits,
boxes against each column's box, the walls' faces, the roof's underside and every lamp): side ≥ 0.10 m (the −y side
0.33 m: the conductor collector makes the +y reach 0.23 m longer – R4), top 0.55 m to the roof at the rails (the roof
rises from there), lamps ≥ 0.10 m above the crane. The workshop stays out of the clash check (0620's Q5), so **these
rules and this test are the only guard** that a crane never runs through the building: 0623a keeps the test, over more
halls (pitched / mono / flat, columns walls / grid / none, 1–50 t, both girders).

## 5. The page (0623b) – step **6 Cranes** in the Workshop tab

0620c's rules (one step open at a time, a pick opens its step, fits 1080p at UI scale 1 and 1.25, the problems line
always drawn, one blue button per section). STEPS becomes 1 Floor plan · 2 Walls · 3 Rooms · 4 Doors and windows ·
5 Columns · **6 Cranes** · 7 The machine · 8 Building (`PICK_STEP["crane"] = "cranes"`).

```
6 Cranes                                    1 crane
  [ Add crane ]  (blue)  in "Workshop" ▾ the picked room
  ┌ Overhead crane      10 t · 16.56 m · rail 5.77 m   ← rows: one per crane (the picked one highlighted)
  └ Crane B              5 t · on the same runway
  ── the picked crane ──────────────────────────────
  Capacity      10 t          Girders   One | Two
  Hook lowest   0.80 m
  Rail height   ☑ as high as fits   (5.77 m)          ← unticked: a number
  Carried by    Columns | Walls        Bay  1 ▾ (grid only)
  Control       Pendant | Radio        ☑ Remote in the scene (Radio)
  Walkway       Auto | Yes | No
  Colours       Bridge   [■ RAL 1003 ] 🔍
                Trolley  [■ as bridge ] 🔍
                Hook     [■ as bridge ] 🔍
                Runway   [■ RAL 7001 ] 🔍
  [ Add a second crane on this runway ]   [ Lift and move ]   [ Remove ]
  ⚠ the crane's problem line (always drawn: "Fits.")
```

The colour rows are 0617's `core.SECTIONS` (field, what it paints, start colour); the 🔍 opens a RAL search popup
(the pattern of `fresing.pick_ral`, `invoke_search_popup`), an empty text = "as the bridge". Each field is a get / set
on `FRMaker` that changes the entry through `maker_cranes.set_crane` (one undo step per change, 0620's rule). The Simple
page's *Crane* tick: one crane by the room's size (Q7) after Make the workshop.

## 6. In the scene (0623a) – `blender/maker_cranes.py`

- `sync(scene, ws, names)` is in `maker_workshop.AFTER` (registered in its `register()`): `plan(ws)` → for each crane
  its root (found by `fr_ws_crane` among `panel_cache.model_roots` – no walk of the scene): none → 0617's `make(at=)`;
  its choices changed → 0617's `remake` (in place: the same objects, joints, values brought inside the new limits,
  lead motions, Build steps); its place changed → **the root moved** (`matrix_basis`; never a part, 0468); a root
  whose entry is gone → 0617's `remove`. Proven in the prototype: eaves 8 → 10 m gives rail +2.00 m, the same three
  joint names, the bridge's value 5.0 m kept, the lead motion kept; two corners moved 6 m out: runway +6.00 m, bridge
  travel +6.00 m; a wall removed: the crane and its joints gone.
- **F1 – Place the machine moves the cranes too** (0620d): `maker_workshop.machine_roots` = every model root, and a
  crane is one. 0623a leaves every crane root out (`workshop_crane.TAG in root` – also 0617's own cranes: they belong
  to the hall, Q6).
- **A live corner drag** (0620b: under 5,000 objects the walls follow the mouse) calls a rebuild per mouse move; a
  crane remake costs 0.09–0.14 s – too much per step. `maker_cranes.HOLD` is raised round the live steps and the crane
  follows at the release (0623c, in `ops_maker_workshop.py`). Measured: two changes with one held 0.018 s at 25k.
- The change calls (one rebuild each, so one undo step for the caller): `add(scene, room, **choices)` (+ the lamp drop,
  §4.6), `add_second(scene, runway, **choices)`, `set_crane(scene, runway, index, **choices)`,
  `set_runway(scene, runway, on=, bay=, rail_z=)`, `remove(scene, runway, index=None)`.
- **The model update**: a workshop change never makes a crane again (remake in place, above); the machine's own model
  update (`reimport.py`) never touches it (it is not that model). 0617's open point – "Update to new revision…" and the
  Up-axis buttons still show for an app-made root – is outside this lane (`ui.py` / `reimport.py`): a small task for
  the Structure lane (named in the brief's open points).

**Numbers** (prototype, bpy module, web machine): `plan` of two cranes 0.065 s; `sync` with nothing changed 0.6 ms +
1.3 ms; a crane remade by an eaves change 0.09–0.14 s; **the first plan of a new crane size 0.42 s** (the bridge's
reach and top are measured on its shapes, `parts()` three times – 0623a works them out from the sizes:
`core.workshop_crane.envelope(c)`, a test holds it to the shapes within 1 cm); *Add crane* 1.0 s alone, **4.1 s with
25,000 other objects** (0617's `make` adds ~30 objects: relations rebuilt, CLAUDE.md 8 – a rare click; say "Making
the crane…" in the status bar), an eaves change with a crane at 25k 0.15 s, a change that does not touch the crane
0.01 s. Triangles: 34,740 for a 10 t crane with its 29.6 m runway and 12 brackets (0617's limit is the crane alone,
40,000).

## 7. What 0639 and the Lifting lane take from it

- **0639** (Background: Workshop with a working crane): writes a workshop dict with one runway entry
  (`workshop_runway.new_entry(ws, room, capacity_t=…)`) and calls `maker_workshop.new_from` – `sync` makes the crane;
  or, without the maker, `workshop_runway.plan(ws)` + 0617's `make(scene, p.crane, at=p.matrix)`. Its stored choice +
  the crane's joint values are 0617's.
- **0573's multi-crane lifts (M6 0614, after L8) / L8**: the crane's three joints (`workshop_crane.joint(scene, root,
  key)`), `hook_point`, `fr_ws_crane` to tell a workshop crane from a free one.
- **The swing wish (owner 11 Dec)**: a task of its own; the hook block's tilt joints would ride on 0617's hoist joint –
  nothing in 0623 blocks it.
- **0624** (trusses, mezzanine): a truss's bottom chord lowers the ceiling over the crane. `plan` asks the roof's
  underside today; 0624 gives a `ceiling(ws, rid, v)` (or adds its steel to `room_frame`) and the crane goes under it.
  A mezzanine under a runway: a problem sentence (0624).

## 8. Visible bits (CLAUDE.md 6) – 0623d

- **Function entry** `scene.maker_cranes` in `core/functions/scene.py` (family of 0620e's maker entries, `panel=
  "TOPBAR_MT_fresing"`, `button="fresing.maker"`), guide anchor `maker-cranes`.
- **Tour stop** in 0619's set "maker" (`blender/tour_sets/maker.py`): `maker_crane` – the tour's hall with one 10 t
  crane, the test mill placed under it, *Lift and move* from the roller door to over the mill; `check`: 1 crane, span /
  rail as worked out, 3 joints, the lead motion's rows; **0 clashes** in its animation (the hook travels at its
  highest – choose the place point over the mill's top). `since=`, the set's `changed=`.
- **PC check** `maker.crane` (Full) in `pccheck/lines/scene.py`: add a crane, raise the eaves 1 m (rail +1 m, joints
  kept), a picture inside (Cycles, small), `ctx.metric` of the add and the change. **Heavy** `heavy.maker_crane`: the
  eaves change with the Heavy machine loaded (`expected` ~0.2 s).
- **Guide**: "Surroundings maker > Workshop > Cranes" + pictures (`guide_screens.py` with
  `FRESING_WORKSPACE_START="All functions"`); search words (crane, runway, hoist, bridge crane, overhead travelling
  crane) and a guide question.
- **Real-app test** `tools/ui_test_maker_cranes.py` with `META`: add a crane by clicks, change the capacity, pick a
  colour by search, Ctrl+Z twice, drag a corner live (the crane follows at the release).

## 9. Splitting the work (study 0585: an API piece first, then pieces side by side, one owner per file)

```
0623a API (core + sync + hooks, no button) ──► 0623b page ∥ 0623c view + drag + lead motion ──► 0623d tour · PC check · guide · real-app test
```

0623b and 0623c own different files (§2). 0623b's buttons for 0623c's operators are greyed until registered (0620c's
`have()` / `fresing.ws_later` pattern). If Wave 0's registries let each piece carry its own entry / stop / line, 0623d
shrinks to the real-app test + pictures.

## 10. Risks

- **R1** the live drag: while `HOLD` is up the crane stands at its old size, then jumps at the release – acceptable?
  (0620b's drag above 5,000 objects draws outlines only and rebuilds once at the release anyway.)
- **R2** the first plan of a new size (0.42 s): `envelope()` from the sizes is needed, not a cache – a corner drag
  changes the span at every release.
- **R3** *Add crane* at 25k objects 4.1 s: 0617's `make` – fewer objects per crane would help (its ~30 pieces);
  measure on the Stress model in 0623a.
- **R4** the bridge's reach is not the same on both sides (the conductor collector on +y): a centred span wastes
  0.23 m on −y. Either rails off the room's middle by half the difference, or accept it (★ accept – a real runway is
  centred on the column rows).
- **R5** undo: the crane's objects are made inside the rebuild → a real-app test: Add crane, Ctrl+Z (crane and text
  gone together), Ctrl+Shift+Z; the 0565 rule for the drag (an undo step after the release, not inside the held steps).
- **R6** a Build standing: a workshop change remakes the crane, its joints' limits move, the lead motion's values may
  lie outside them (0617 clamps). Q9.
- **R7** 0621's looks: the runway's brackets and beams take 0617's "Crane runway" group (grey RAL 7001) while the hall's
  columns take 0621's column look – two greys side by side. 0621d could give the columns' look to the runway too
  (a question for 0621d, not 0623).
- **R8** the room's id when a wall is drawn across a crane's room (0618's `sync_rooms`): the crane stays with the face
  that keeps "r1" – it may now be the smaller half; `plan` then fits it there or says it does not fit.
- **R9** `fitted()` changes a rail without a word (0617): the page must show `problems()`; a test asks it.

## 11. Questions for the owner (★ = the default the draft brief uses)

- **Q1 Lamps and the crane:** ★ *the lamps hang above the crane* – Add crane raises the room's lamps to just under the
  roof and says so (the crane as high as it fits) · the crane hangs under the lamps (≈ 0.5–1 m lower hook) · ask each
  time.
- **Q2 Clearances** (rules of thumb, not a standard): ★ *0.10 m beside the bridge, 0.20 m above it* · bigger
  (e.g. 0.5 m where people walk) · his company's numbers.
- **Q3 Two cranes on one runway:** ★ *the second parks at the far end; each may travel up to the other's parked place*
  (they can meet in the middle – the clash check shows it) · each its own half (they never meet) · more than two.
- **Q4 A room with a grid of columns:** ★ *the crane runs in one bay* (he picks which; by itself the first that fits) ·
  one crane per bay at once ("a crane in every bay") · over the outer rows (not real: the middle columns would stand
  in its way).
- **Q5 Rail height:** ★ *as high as fits, or typed* (a sentence when typed too high) · always typed.
- **Q6 Place the machine:** ★ *never moves a crane* (the workshop's or 0617's own) · moves 0617's free-standing cranes
  with the machine.
- **Q7 The Simple page's Crane tick:** ★ *by the hall's size* – a 5 t single girder up to 12 m span, 10 t double above
  · always 10 t double (0617's default).
- **Q8 A yard (a room without a roof):** ★ *refused in words* – a gantry crane outdoors comes with 0626 · a runway on
  its own columns there too (0617's supports "COLUMNS").
- **Q9 Lift and move after the hall changes:** ★ *kept as it is* (its values inside the crane's new limits; a line
  "The crane changed – make Lift and move again if it should end elsewhere") · made again by itself when he did not
  change it.

## 12. The prototype (branch `prep/0623-runway-cranes`) – what to take

| File | What it proves | Take for the build |
| --- | --- | --- |
| `fresing_render/core/workshop_runway.py` (new) | the rules of §4: rows, span loop, rail height under roof + lamps, brackets, two cranes, problems | yes – replace the privates of `core/workshop.py` by `room_frame`; `_bridge_box` by `envelope()`; add the "room not a rectangle" check |
| `fresing_render/core/workshop_crane.py` (4 fields, BRACKETS, `keep_free`, `from_data` lists) | brackets under the beams (12 brackets ≈ 700 triangles), the second crane's travel | yes – give the brackets a real look (a welded console with a stiffener; 0617's bar for "looks real"), add `envelope()` |
| `fresing_render/blender/maker_cranes.py` (new) | `sync` in `AFTER`, make / remake / move / remove, `HOLD`, the change calls | yes – add `set_runway`, `remove(index=)`, F1, the lamp line |
| `tests/test_maker_cranes_proto.py` (11 tests) | §4 / §6's numbers, the clearance test, F1 (it asserts the fault today) | rename, keep every check, turn F1's around |

Run: `FR_P0623_NUMBERS=tasks/0623_prep/numbers.json ~/venv/bin/python -m pytest -q -s tests/test_maker_cranes_proto.py`
(11 passed, 20 s). The picture: `tasks/0623_prep/picture.py` on the prep branch (`PYTHONPATH=. ~/venv/bin/python
tasks/0623_prep/picture.py 48 <out.png>`: a 30 × 18 × 9 m hall, columns along the walls, highbay lamps, one 10 t crane
at bridge 9 m / trolley −3 m / hook 3.5 m down, an area light inside).
