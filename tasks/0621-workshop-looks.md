# 0621a–f – Surroundings: workshop looks that are real (six pieces)

**Started by:** lead, 11 Dec 2026 (study 0571 picks + the owner's note "must look real"; core 0618 = 0.2.457; prep P0621
`tasks/0621_prep/` – DESIGN, BRIEF-DRAFT, `img/`, `results/`, prototype on `prep/0621-workshop-looks`) · **Pieces and
models:** each piece's header below.

## Lead's review (11 Dec) – read first

**The owner's answers (11 Dec 21:1x, DESIGN.md §7 – all ★):**
- **Q1 the standard new workshop:** grey-white sandwich panels (RAL 9002) on a concrete plinth, anthracite trapezoid
  roof (RAL 7016), concrete floor, silver roller doors.
- **Q2 weathering:** one setting per workshop **New · Used · Old**, standard **Used**.
- **Q3 colours:** any RAL colour beside every sheet, door and frame look (the app's RAL list).
- **Q4 own materials** from the material picker on a wall or floor: **later** (after 0621) – a row when he asks.
- **Q5 (which picture looks least real):** no answer – DESIGN §4.2's list stands as the next round's start.
- **The bar is "must look real" (owner, 0571 note); he judges on the whole picture.** The prep's first round
  (`img/overview.jpg`) reads as a render inside (too bright, too white, the floor one colour at eye height). Every
  piece looks at its own pictures at 100 % before it pushes and writes in its report what still does not look real.
  Pictures: **2560 px wide** (his screen) plus 100 % crops; say the render time and the machine.

**The lead's answers (DESIGN §7 "For the lead"):**
- **L1 – the floor:** 0637 (halls, waiting for the owner's last retake) **made `core/floor_wear.py` and
  `blender/floor_looks.used_floor(t, base, coating, wear, traffic, seed, layout, pitch, vec, fast)`** – the coordinate
  socket is there (`vec=`); the wear map is not. **0621e adds the wear map** (additively to both files, after 0637 has
  merged) and the maker's floors call that one function – one look, not two.
- **L2 – where the looks plug in:** 0620a (merged) left a hook: `blender/maker_workshop.LOOKS: list = []`
  (`fn(kind, choice) -> Material | None`, tried before the plain stand-in in `_look_for`). **0621a registers
  `maker_looks.look` there** at register time and never edits 0620's files (`maker_workshop.py`, `ui_maker*.py`,
  `ops_maker_workshop.py`).
- **L3 – corner flashings and the plinth drip** are parts of the core (`core/workshop.py`, 0618's file – no running task
  in it): 0621a adds them, additively.

**Order** (0585 rules – one owner per file):

```
0621a (API) ──► 0621b walls ∥ 0621c roofs ∥ 0621d openings
            └─► 0621e floors (also after 0637 is merged)
                                   ──► 0621f tab rows · owner's OK · PC check · tour · guide (after 0620e and 0621b–e)
```

- **0621a can start now**, beside 0620b / c / d (no shared file – L2).
- **0621b, c, d** after 0621a (three start sentences together); **0621e** after 0621a and 0637; **0621f** after 0620e
  and 0621b–e.
- Each piece takes from the prep branch what it names (`git show origin/prep/0621-workshop-looks:<file>`); **never merge
  that branch.**
- **Wave 0:** a tour stop goes in its own `tour_sets/<set>.py`; classes by a `CLASSES` tuple (`blender/registry.py`).
  If 0585d1 / d2 have merged when 0621f starts: its PC-check line in `pccheck/lines/<area>.py`, its function entries in
  `core/functions/<family>.py`; otherwise the one file each.
- **The time rule:** every set of `look_sheet.py` ≤ 1.3 × the plain colours, inside and outside (DESIGN §5, measured
  with the camera-ray gate). A look that cannot get there: say so with the numbers, don't drop it silently.
- The claim: `python3 tools/ci_status.py --claim --when-free` (0584b's queue – never `--claim` alone).

---

## 0621a – Workshop looks P0: the API (look table, materials, the gate, flashings, the weather setting)

**Who:** worker · **Status:** done (0.2.473) · **Branch:** `claude/relaxed-carson-mzgzgs`
**Model:** Opus · effort High · **Area:** new `core/workshop_looks.py`, new `blender/maker_looks.py` and the four
family modules `blender/maker_looks_walls.py`, `_roofs.py`, `_openings.py`, `_floors.py` (stubs); `core/workshop.py`
(**additive**: the `weather` setting, corner flashings, the plinth drip); new `tasks/0621/look_sheet.py`; new tests
`tests/test_workshop_looks.py`, `tests/test_maker_looks.py`.
**Not:** `blender/surroundings.py`, `blender/floor_looks.py`, `core/floor_wear.py` (0637's), 0620's files (L2),
`world.py`.

### Goal
Every face of a maker workshop gets a material from its surface kind and choice – in code and tests, with plain
stand-in looks that the next pieces replace one file each.

### Background
- DESIGN.md §3 is the contract (choice string, `resolve`, following faces, standards, `material` / `apply`, the gate).
- Take from the prep branch: `fresing_render/core/workshop_looks.py` (keep its checks; the standards are the owner's
  answers Q1–Q3 above), `fresing_render/blender/maker_looks.py` (`T`, `profile`, `weather`, `oil_canning`, the gate,
  `material`, `apply`) – **split**: the recipes go to the four family modules as stubs (`powder` with the look's colour),
  each module has its own `RECIPES` that `maker_looks.RECIPES` gathers; `tests/test_workshop_looks.py` (16 checks);
  `tasks/0621_prep/proto_render.py` → `tasks/0621/look_sheet.py` (cameras out / corner / in / in_shop / roof, the five
  sets, `--time` = plain · looks without the gate · looks with it; add a 1.75 m person from the app's props for scale).
- Measured in the prep (DESIGN §5): without the gate the inside cost 1.5–1.8 ×.
- A material once made stays as it is (CLAUDE.md 6); `material_index` after the slots (validate() clamps to 0).

### Do
1. `core/workshop_looks.py` as on the prep branch; `Workshop.weather` ("new" / "used" / "old", default "used") in
   `core/workshop.py` + `to_data` / `from_data` (an older dict reads "used"); 0618's and 0620a's tests stay green.
2. `core/workshop.py`, full detail only: an L-shaped **corner flashing** (0.15 m each way, kind `trim`) on every outer
   corner of a wall whose outer look is sheet (a plain list of sheet look ids in the core, so it does not import the
   looks module – or say why not), and a **plinth drip** (a 30 mm flashing where the plinth meets the wall).
   `changes()` names them with their walls.
3. `blender/maker_looks.py` + the four stub modules; `maker_workshop.LOOKS.append(maker_looks.look)` at register (L2);
   the gate on by default (`GATE`), off for glass / roof light / glow / markings.
4. `tests/test_maker_looks.py` (bpy): every look builds, a part's slots are right after `apply` (every face its own
   slot – the validate trap), one material per key, a second build reuses them, the gate's two branches, a workshop
   built through 0620a's path gets the looks (not the stand-ins).
5. `look_sheet.py --time` once: the numbers in the report.

### Done when
- [x] every surface kind of 0618 resolves; a choice that does not read gives the standard + a note; tests
- [x] the flashings + drip; the weather setting saved and read back
- [x] `look_sheet.py` runs; numbers in the report; merged with a version (nothing the owner sees changes much yet – no
      PC-check line, no tour stop: 0621f adds them)

### Report (0621a – done, 0.2.473)

**What changed**
- `core/workshop_looks.py` (from the prep): the look table (owner's standard: sandwich RAL 9002 on a concrete plinth,
  trapezoid roof RAL 7016, concrete floor, silver roller doors RAL 9006; any RAL colour), `resolve` for every surface
  kind (a choice that does not read → the standard + a note), new: `Context(ws)` = the look of a face *at its place*
  (a plinth / the corner flashings / the drip follow their wall, gutter / ridge trim their roof, a leaf its opening's
  kind, a room with eaves ≤ 3 m the shed's standards, a flat roof bitumen – also on a shed), a sheet on a roof has its
  own recipe id (`roof_trapezoid`, `roof_corrugated`, key `…/roof`) so walls (0621b) and roofs (0621c) each own a file.
- `core/workshop.py` (additive): `Workshop.weather` new / used / old (default used; an older dict reads used; any
  other word is refused in plain words); `SHEET_LOOKS` (a plain list, no import of the looks); full detail: part
  **`flashings <wall>`** (group trim) = L-shaped corner flashings 0.15 m each way on every outer corner of a sheet
  wall (never on an inner corner, brick / concrete / blocks, or an inside wall) + the 30 mm plinth drip, broken by
  openings that reach the floor; `changes()` names it with its wall and with an opening in that wall.
- `blender/maker_looks.py` + `maker_looks_walls/_roofs/_openings/_floors.py` (stubs: `powder` in the look's colour; the
  roof light, glass, opal glass and the lamps' glow are already the prep's real ones): `material(res, age, plain=)` –
  one material per key and weather, made once and then kept as it is (`fr_ws_key`, `fr_ws_age`, `fr_ws_version` as a
  record only); the camera-ray gate (`GATE`, off for glass, roof light, glow, markings); `look` in
  `maker_workshop.LOOKS` and **`after` in `maker_workshop.AFTER`** at register (0620's files not touched): the hook
  `(kind, choice)` has no place, so `look` answers the hall standard and `after` gives each face of the parts just
  made the look of its place (re-points `material_index`; a slot is added only for a material the mesh lacks –
  `SLOTS_CHANGED`); a face another hook dressed (an own material – the owner: later) keeps it; a choice that names no look of
  ours keeps 0620's stand-in. `set_weather(scene, w)` stores it and restyles every part (no mesh made again).
- `tasks/0621/look_sheet.py`: the five sets, cameras out / corner / in / in_shop / roof, two 1.75 m people of the app's
  props, `--time` (plain · looks without the gate · looks with it, `--repeat` = middle of N), `sheet.png` by
  ImageMagick.
- Tests: `tests/test_workshop_looks.py` (30, no Blender), `tests/test_maker_looks.py` (10, bpy: every look × every
  place it fits × every weather builds, one material per key + reuse, a material once made kept, the gate's two
  branches, the plain baseline, a workshop through 0620a's path wears the looks on every face – `validate` changes
  no index –, a change adds no slot and no material, a new choice / a choice not ours, the weather restyles).
  0618's / 0620a's tests: the part lists now include `flashings <wall>` (43 parts in the example instead of 37), the
  "unknown key from a newer version" example renamed from `weather` to `snow_load`, 0620a's hook test puts its own
  look first (`insert(0, …)`).
- `tests/data/compat/fields.json`: `fr_ws_key`, `fr_ws_age` derived, `fr_ws_version` stamp (only these three lines
  added).

**Measured** (`look_sheet.py --time --sets hall,brick,metal,concrete,shed --cams out,corner,in --res 480 --samples 32
--repeat 3`, web machine, 4 cores Intel Xeon 2.3 GHz, Cycles CPU, no denoising; the middle of 3 renders; × plain):

| set | cam | plain s | no gate | gate |
| --- | --- | --- | --- | --- |
| hall | out / corner / in | 2.57 / 3.69 / 6.70 | 0.88 / 1.09 / 1.26 | 1.26 / 1.17 / 1.29 |
| brick | out / corner / in | 1.97 / 2.84 / 5.86 | 1.15 / 1.12 / 1.20 | 1.21 / 1.17 / 1.21 |
| metal | out / corner / in | 1.99 / 2.87 / 5.53 | 1.09 / 1.07 / 1.13 | 1.19 / 1.11 / 1.18 |
| concrete | out / corner / in | 2.29 / 3.04 / 6.07 | 1.07 / 1.10 / 0.95 | 1.21 / 1.08 / 0.83 |
| shed | out / corner / in | 1.97 / 2.80 / 6.06 | 1.09 / 1.09 / 1.04 | 1.17 / 1.07 / 1.11 |

All ≤ 1.3 ×, but **with the stub looks** (one Principled BSDF each): the gate itself costs ~0.05–0.1 × here, because
the stubs are as cheap as the plain baseline. Its gain shows only with the real recipes (prep: inside 1.5–1.8 ×
without it) – each of 0621b–e runs this again for its family. Noise between the 3 repeats: up to ±15 % inside (hall
in plain 5.6–7.6 s). Building the 43 parts' looks: 0.05 s.

**Runs:** 4 on GitHub. 1 lane run while building. 1 `[full run]` (73fe67a): two pieces red outside the change – `test_lifting_path_app`'s timing assert on a slow runner and an artifact upload error (r17) – "Re-run failed jobs" → green; it took 98 min, mostly waiting for runners. 1 catch-up after the merge of main (a6a6506, mode full because main brought shared files): one piece red – 0647's new Blender-switch real-app test ("the pill is drawn", 0 draws); the same test passed 23/23 locally on the merged code, the re-run of that job → green. Then a merge of main's task-file commits only, fast-forward.

**Subagents:** none.

**Open**
- The roof-light / glass / glow recipes are the prep's; every other recipe is a stub until 0621b–e.
- The flashings' place (`flashings <wall>`, group trim) is the core's – 0621b may want to draw them with the wall's
  ribbed look; their material follows the wall (sheet colour, else RAL 7016).
- `look()` can only answer the hall standard (no place in 0620's hook): for a moment between `write_mesh` and `after`
  a shed's faces wear the hall's materials; `after` runs in the same call, nothing is drawn in between.

---

## 0621b – Workshop looks P1: walls that look real

**Who:** worker · **Status:** done (0.2.514) · **Branch:** `claude/task-0621b-workshop-looks-xicz5b` · **Model:** Opus · effort Medium
**Area:** `blender/maker_looks_walls.py` only (+ `tests/test_maker_looks_walls.py`).
**Running beside it:** 0621c (roofs), 0621d (openings), maybe 0621e (floors) – no shared file.

### Goal
Sandwich panels, trapezoid and corrugated sheet, brick, painted blocks, precast concrete panels, timber boards, the
panel liner, flashings and the concrete plinth that pass "must look real" in a close shot and at 30 m.

### Background
- The prep's recipes are the start (`r_sandwich`, `r_trapezoid`, `r_corrugated`, `r_brick`, `r_block`,
  `r_concrete_panel`, `r_concrete_plinth`, `r_timber`, `r_flashing` on the prep branch). Pictures `tasks/0621_prep/img/`.
- **What still does not look real (DESIGN §4.2, yours):** (1) too clean and even – streaks under every sill and
  flashing, a darker band where the panels end at the plinth, rows of fixings in the bump, a dent or two, one "other
  batch" panel per wall at random; (2) inside too bright and white – the liner's white 0.70–0.75 (not 0.80+), a dark
  skirting / kerb at the wall's foot; (4) brick far away reads as painted red – fade the brick tone first, the joints
  last; (5) galvanised: the spangle mottle too big and regular at 10 m – scale it with the far fade. Also: brick mortar
  too even, concrete panels' sealant joints, colour per panel too even.
- Real sizes are in the look table (35/207 trapezoid, 1 m sandwich modules, 210 × 50 brick + 12 mm, …) – keep them.
- Cost: no images, ≤ 2 noises + the shared weathering per look, one bump; the gate does the rest.

### Do
1. Each look: improve until a close shot (`look_sheet.py --cams corner`) and the 30 m shot hold; 100 % crops in the
   report's picture list; New · Used · Old each visibly different and each believable.
2. `look_sheet.py --time --set hall,brick,metal,concrete,shed`: every set ≤ 1.3 ×.
3. Tests: every wall look builds with each tone / a RAL colour; the numbers in metres are used (a test reads the
   trapezoid pitch back from the node tree).

### Done when
- [x] the nine wall looks; pictures + crops on the branch; numbers ≤ 1.3 ×; merged with a version

### Report (0621b)

**What changed**
- `blender/maker_looks_walls.py`: the nine wall recipes, from the prep's (sandwich, trapezoid, corrugated, brick, block,
  concrete panel, concrete plinth / dado, timber, flashing; the panel liner is the sandwich recipe inside). Added for
  DESIGN §4.2:
  - not one even tone: a shade per panel / sheet / precast panel and ~6 % of "another batch" (cooler, darker), drawn
    per wall (`Object Info` Random); precast panels also warmer / cooler; timber greys with age;
  - sandwich: butt joints every 12 m, two screw heads per panel on every 6 m column line; trapezoid: a screw head in
    the valleys every 1.8 m (both in colour only – see cost), oil canning and **a dent or two** from one noise (more on
    an old wall), a rust run under the screws when old;
  - **streaks**: thin, uneven, only in patches; on sandwich they start under each panel joint's ledge and fade down,
    shifted per panel; a **splash band** up to 2 m (the material does not know the plinth's height, so it reaches
    over any plinth) – the shared weathering's own streaks are off where these run;
  - **inside**: a lining's white is held to an albedo of 0.72 (`INSIDE_WHITE`); the dado has a dark 10 cm kerb at the
    floor; no rain;
  - **brick**: tone per brick fades first (pixel foot 1.75–3.5 cm), the joints last (4–8 cm), then a mean with 24 %
    mortar – the courses stay from 30 m; mortar uneven; efflorescence low on an old wall;
  - **galvanised**: spangle ~2.5 cm that fades with the distance, white rust, red rust at the foot when old; old
    concrete plinths get green algae.
- `core/workshop_looks.py` (a fix of 0621a's key, 3 lines + a tuple): faces seen from inside (`wall_in`, `dado`,
  `roof_in`) get the key suffix `/in`. Before, a look used inside and outside shared one material and its inside /
  outside drawing depended on which face was built first – it hit the standard hall itself (plinth outside and dado
  inside both `concrete_plinth`). `roof_in`'s material is now `FR_ws roof_liner/in …` (0621c: only the name changes).
- `tests/test_maker_looks_walls.py` (16): every wall look × each brick tone / two colours × every place it fits ×
  New / Used / Old builds; the trapezoid's pitch (0.207) read back from the node labelled `FR pitch`, the 1 m module,
  12 m panels and the brick's 222 / 62.5 / 12 mm from the trees; inside and outside are materials of their own; the
  inside white; the kerb on the dado only; old trees larger than new; the spangle's and the brick's distance fades.

**Measured** (web machine, 4 cores Intel Xeon, Cycles CPU, 480 px, 32 samples, no denoise; **interleaved** plain /
looks pairs, the middle of 4, after a warm-up render – `look_sheet.py --time` runs plain, no-gate and gate in blocks
minutes apart and its ratios wandered ±0.2 between runs on this machine, e.g. hall corner 0.99 → 1.55 with no change
in between; the pair script: `look_sheet.build` + `render`, plain and looks alternately). With 0621c/d/e still stubs:

| set | out | corner | in |
| --- | --- | --- | --- |
| hall | 1.20 | 1.28 / 1.30 | 1.08 |
| brick | 1.10 | 1.28 | 1.22 |
| metal | 1.25 | 1.33 → **1.20** (screws out of the bump) | 1.20 |
| concrete | 1.23 | 1.24 | 1.01 |
| shed | 1.15 | 1.19 | 1.17 |

All ≤ 1.3 ×. Hall corner without my wall looks (stubs): 1.18 – the walls add ~0.12; the sandwich most. What it took:
one noise for waviness and dents (the bump works its height out three times), the screw heads in colour only, the
shared streaks off where the walls draw theirs, one distance foot for both brick fades, the concrete's air holes in
colour only. Render times of the pictures (2560 px, 64 samples, denoised): outside 118–128 s, corner 189–222 s, inside
394–416 s.

**Pictures** (`tasks/0621/img_0621b/`, 2560 px, Used unless named): the five sets `*_corner`, `*_out`, `hall_in`,
`brick_in`; 100 % crops `crop100_<set>_corner`, `crop100_hall_in` (dado + kerb), `crop100_brick_30m`,
`crop100_hall_streaks_used_old`; `weather_new_used_old` (hall, shed, concrete: New · Used · Old side by side).
(`metal_corner` was rendered with the screws still in the bump – they do not show at that distance.)

**What still does not look real (my eye, at 100 %)**
- Inside still reads bright: `look_sheet.py`'s inside camera has +1.6 exposure, and the gate's bounces see the
  lining's own colour, not the 0.72 white (`maker_looks.material` – 0621a's file; a one-line change there: pass the
  darker inside colour to the gate's plain shader). For 0621f / the lead.
- No streaks under window sills or reveals: the material is shared by every wall and does not know where the
  openings are. Needs a per-face or per-point attribute from the core (distance below an opening) – a later piece.
- The darker band right above the plinth: the same – the splash band reaches 2 m on every wall instead.
- Old sandwich streaks still a little regular at a distance; corrugated galvanised fine; brick at 30 m holds.
- Screw heads are colour dots only; they read at 1–3 m, not from the corner camera.

**Runs:** 5 lane runs while building (all green). 1 `[full run]` (fb11188): one piece red in attempt 1
(`test_lifting_path_app`'s drag-timing check, 0.473 vs 0.467 ms allowed, plus a crash with exit 139 in suite 40 with
no test named), red again in attempt 2 (the same timing check), green in attempt 3 – the check gave 0.32 / 0.33 ms
on my branch / on `main` locally, so not this change. 1 catch-up after the merge of main (c162cb0, mode full: main
brought shared files): the same timing check and `test_lifting_ground_0660`'s thinning ratio red, the timing check
again in attempt 2, green in attempt 3. Then a merge of main's task-list commit and the fast-forward (8d30c82b).
**For the lead:** `test_drag_is_no_slower_with_the_plan` (5 % of a drag step) failed on 6 of 9 runners tonight –
other tasks needed 2–4 attempts too; its limit is near what a GitHub runner measures.

**Subagents:** none.

---

## 0621c – Workshop looks P2: roofs, roof lights, gutters

**Who:** worker · **Status:** done (0.2.494) · **Branch:** `claude/workshop-looks-0621c-d4t9ty` · **Model:** Opus · effort Medium
**Area:** `blender/maker_looks_roofs.py` only (+ `tests/test_maker_looks_roofs.py`).

### Goal
Trapezoid and sandwich roof sheet, bitumen, corrugated fibre cement, the liners seen from inside, opal roof lights that
let the day in, gutters and ridge caps – real from the yard, from a drone view and from inside.

### Background
- Prep recipes: `r_trapezoid` (roof), `r_bitumen`, `r_fibre_cement`, `r_roof_liner`, `r_rooflight`. Roof lights: shadow
  rays pass tinted, the camera sees milky polycarbonate (daylight inside for little cost – DESIGN §5).
- Missing (DESIGN §4.2): moss / dirt lines at the eaves of sheet roofs, the roof light's frame (kerb) darker, the
  liner a little darker inside (0621b's 0.70–0.75); the purlins are 0624's trusses – not here.

### Do / Done when
As 0621b, cameras `roof`, `in`, `out`.

### Report (0621c – done, 0.2.494)

**What changed** – `blender/maker_looks_roofs.py` only (the stubs replaced), + `tests/test_maker_looks_roofs.py` (8
tests, bpy) and `tasks/0621c/roof_shots.py` (three roof cameras on top of 0621a's `look_sheet.py`, which is unchanged:
`roof_eaves` a drone 4 m over the hall's eaves, `roof_flat` the shop's flat roof, `roof_up` the liner and a roof light
from the hall's floor).
- **Trapezoid sheet / roof sandwich panels on a roof** (`roof_trapezoid`, the standard RAL 7016): the real 35/207
  profile (333 mm for roof panels) as a bump faded out where a rib is under a few pixels, sheets each a shade of their
  own, a row of fixings on every purlin (1.8 m), chalked paint (lighter, duller with age), dirt that runs down the
  valleys and gathers in a band at the eaves, moss in that band when Old.
- **Corrugated** on a roof: galvanised spangle that fades with distance, white rust in patches, zinc that goes from a
  mirror (New) to a matt grey patina (Old), red rust at the eaves and fixings when Old; painted: as the trapezoid.
- **Bitumen** (flat roofs): 1 m rolls with their welded laps (a bead), granules near only, light rings of dried puddles,
  darker repair patches when Old, sheets never quite flat.
- **Fibre cement**: the 51/177 wave, sheets 1.1 × 2.5 m with their end laps, a mottled grey that darkens with age,
  lichen spots, moss in the troughs at the eaves and along the laps, black streaks down the slope.
- **Liner / steel deck inside**: the profile, white no lighter than 0.74 (`liner_colour`; DESIGN §4.2 item 2), the
  purlin lines, dust on the lower ribs and near the eaves.
- **Roof lights** (ungated, they let the day in): the roof's profile, a joining bar every 1 m, dirt / algae on the
  outer face (more towards the eaves) that dims the light inside and greys it outside.
- **Gutters and downpipes**: the roof's colour (or aluminium grey), dirt runs and a darker underside, white bloom when
  Old; no bump (small on screen).

**Measured** – `roof_shots.py --time --res 480 --samples 32 --repeat 3` (middle of 3; metal's roof cameras again with
`--repeat 5`), web machine, 4 cores Intel Xeon 2.3 GHz, Cycles CPU, no denoising; × the plain colours, gate on.
The walls / openings / floors are still 0621a's stubs on `main`, so these numbers are the roofs' own cost:

| set (roof) | out | in | roof | roof_eaves |
| --- | --- | --- | --- | --- |
| hall (trapezoid 7016 + bitumen shop) | 1.08 | 1.15 | 1.17 | 1.15 |
| brick (trapezoid 7016) | 1.14 | 1.11 | 1.19 | 1.18 |
| metal (roof panels 9006) | 1.10 | 1.08 | 1.14 | 1.21 |
| concrete (fibre cement) | 1.19 | 0.81 | 1.05 | 1.06 |
| shed (corrugated galvanised) | 1.15 | 1.18 | 1.18 | 1.10 |

The first version (the rib fade, fixings and oil-canning inside the bump's height) cost 1.41 / 1.46 × on the hall's
roof cameras: Cycles works a bump's height out three times. Now the height is the profile alone and the fade is the
bump's strength. Noise between runs: one metal render at 1.39 × in a set of 3, 1.21 × in a set of 5 (load on the web
machine). Building the materials: < 0.1 s.

**Pictures** (`tasks/0621c/img/`, 2560 × 1440, 32 samples + denoise, the same web machine: 125–165 s each, the
inside view 246 s): `hall_roof_used` (the whole hall from a drone), `<set>_roof_eaves_<weather>` (hall · shed ·
concrete · metal; New · Used · Old for hall and shed, Used · Old for concrete), `hall_roof_flat_used` (bitumen),
`hall_roof_up_used` (liner + roof lights from inside); 100 % crops `crop100_*`.

**What still does not look real** (my judgement at 100 %; for 0621f's round with the owner):
- the anthracite roof reads a little blue and clean from a drone: the sky's reflection; a real one is darker and has
  more uneven dirt; the fixings are 2–4 px and hardly show;
- the roof lights from outside read as flat light-grey bands (no depth, no inside showing through);
- fibre cement is too light and busy in this light (the mottle + lichen + streaks together);
- a galvanised roof still shows the clouds when Used (soft) – right for a newer sheet, too much for a farm shed;
- ridge caps and the roofs' edge trims are the `flashing` recipe (0621b's file) – not changed here.

**Tests** – `tests/test_maker_looks_roofs.py`: the roofs own their recipes and every roof face resolves; every roof
look builds with each weather, no picture, gated except the roof light; the profiles in metres read back from the node
trees (207 / 333 mm, the purlins, the corrugated and fibre-cement waves, the bitumen laps); New and Old differ; the
roof light lets shadow rays through; the liner's white ≤ 0.74; ≤ 4 noises and one bump per recipe; a RAL colour
reaches the roof. 0621a's `test_maker_looks.py` / `test_workshop_looks.py` still pass (40).

**Runs:** two `[full run]`s – the first was replaced 10 min after its push by the zinc / fibre-cement fix (my mistake:
I pushed before looking at the big pictures); the second green in 86 min (GitHub ran ~7 jobs at a time). Queue: claimed
at once (empty queue). Catch-up after merging `main` (0621d's 0.2.493 among it): mode full, green in 11 min. Then a
merge of `main`'s task-file commits and the fast-forward.

**Subagents:** none.

---

## 0621d – Workshop looks P3: doors, windows, columns, lamps

**Who:** worker · **Status:** done · **Branch:** `claude/workshop-looks-0621d-xoehpy` · **Model:** Opus · effort Medium
**Area:** `blender/maker_looks_openings.py` only (+ `tests/test_maker_looks_openings.py`).

### Goal
Roller door slats, sectional panels with their ribbed face, steel doors, powder-coated aluminium frames, glass that
reflects and lets light in, galvanised guides, painted columns with base plates, high-bay lamp housings and their glow.

### Background
- Prep recipes: `r_roller`, `r_sectional`, `r_door_steel`, `r_powder`, `r_glass` / `r_glass_opal`, `r_galvanised`,
  `r_glow`. The glow lights nothing (0620's lamps do).
- 0622 moves the leaves later: a look must not depend on where the leaf stands (coordinates ride with it).
- DESIGN §4.2 item 7: the open sectional door and the corner trims are prototype stand-ins – make them read as real
  at the corner camera.

### Do / Done when
As 0621b, cameras `corner`, `in`, `in_shop` (+ a close shot of a roller door from inside).

### Report (0621d – done, 0.2.493)

**What changed**
- `blender/maker_looks_openings.py` – the real recipes (all gated except glass and glow, ≤ 2 noises and one bump each):
  - **roller slats**: 100 mm slats (the look table's `slat`), each with a slight bulge, a dark hinge groove at every
    joint and a fine bead in the middle, each slat a touch another tone; far away the grooves turn into their mean
    shade and lose their relief (`far_fade`) – no moiré at the `in` / `corner` cameras; dirty foot, boot scuffs.
  - **sectional panels**: stucco-embossed face, ribs every 125 mm (`rib`) counted from **each panel's own lower edge**
    (the moving door's point attribute `fr_s0`), a darker line along each panel's lower edge, dirty foot.
  - **steel door / gate**: powder coat with orange peel, the waviness of thin sheet in the reflections, scuffs low,
    a faint grimy band at handle height.
  - **powder coat**: frames a touch uneven; **columns** chipped to the dark primer and dirty below ~1 m (more with
    New → Used → Old); **lamp housings** dust on what faces up.
  - **galvanised** (guides, tracks, roll, hood, handles, base plates): a 3–4 cm spangle that fades to a grey mottle far
    away (DESIGN §4.2 item 5), dull patches growing with age.
  - **glass**: the prep's (reflects, shadow rays pass) + a thin dirt film that blurs reflections a little (Used / Old).
  - Leaves draw on their **UVs** (they ride with the curtain and panels that 0622a's nodes bend); only the shared
    weathering's building-wide tone (12 m features) reads the object's coordinates – a test holds that.
  - No rain streaks on leaves (one material for both faces: streaks showed on the inside of the sectional door).
- **A fault found and fixed outside my file – `core/workshop_doors.py` (0622a's, small):** the doors that open made
  every leaf with the choice `""`, and 0620's look hook (kind + choice, no opening) answers that with the **steel
  door** – so in the app every roller and sectional door showed a grey steel sheet, and an opening's own leaf choice was
  ignored. Now `Door.material` (the opening's choice) and `leaf_choice(d)` = that choice or its kind's standard
  (`workshop_looks.default_choice("leaf", opening=kind)`); `door_of` fills it. `Door("door", …)` without a choice is as
  before (0622's tests unchanged and green).
- `tasks/0621/openings_sheet.py` – `look_sheet.py` with this piece's close cameras (`roller_in`, `roller_out`,
  `sectional_out`, `sectional_in`, `door_out`, `window_out`, `column`) and the sectional door **as the app hangs it**
  (0622a's panels with `fr_s0`) instead of 0618's still leaf.
- `tests/test_maker_looks_openings.py` (25, bpy): every leaf look × colour × weather builds and is gated; frames,
  hardware, columns, lamps, glass build (glass / glow ungated); the slat pitch and rib pitch read back from the trees; the
  ribs read `fr_s0` and the moving door writes it; leaf patterns ride with the leaf; the weathers differ; far fade on
  slats, ribs and spangle; glow / glass; every door kind that opens wears its kind's leaf look (also through the hook);
  an opening's own leaf choice reaches its leaves.

**Measured** (web machine, 4 cores Intel Xeon, Cycles CPU, 480 px, 32 samples, no denoising, middle of 3;
`openings_sheet.py --time`; walls / roofs / floors still 0621a's stubs on this branch, so the numbers are this family's):

| set | corner | in | in_shop |
| --- | --- | --- | --- |
| hall | 0.88 | 1.07 | 1.12 |
| brick | 1.01 | 1.11 | 1.13 |
| metal | 1.12 | 1.16 | 1.20 |
| concrete | 1.19 | 0.93 | 0.91 |
| shed | 1.33 | 1.36 | 1.38 |

The shed's row is noise, not the looks (its openings are the hall's): an A/B on the same machine – main's stub openings
against these, 2 runs x 3 renders each, gated – gave **real / stub = 0.85 – 0.97** on all six shots (shed and hall).
Between runs of the *same* scene the ratio moved ±0.15 (stubs alone: 0.96 – 1.35). So: the opening looks cost nothing
measurable; the ≤ 1.3 x rule holds within the noise.

**Pictures** (`tasks/0621/img/0621d/`, hall set, weather Used, 2560 x 1440, 64 samples, denoised;
4.3–8.4 min each on the 4-core web machine, Cycles CPU; 100 % crops `*_crop.jpg`): `corner` (roller door far and the
shop's sectional door), `roller_in` (the close shot of a roller door from inside), `sectional_out`, `door_out`,
`window_out`, `column` (a column's foot and its plate beside a roller door), `in_shop`. Made with
`tasks/0621/openings_sheet.py --sets hall --cams corner,roller_in,sectional_out,door_out,window_out,column,in_shop
--res 2560 --samples 64`.

**What still does not look real**
- The sectional door shows a bright line where two panels meet seen from inside – daylight through the 8 mm gap of
  0622a's panels (no seal drawn): a geometry point for 0622 (or 0622d's visible bits).
- Inside, everything is still bright and even (DESIGN §4.2 item 2 – walls / floor / exposure, 0621b / e / f).
- Steel doors read right but plain; a kick plate or a door closer would help (geometry, not a look).
- Column feet: chips show, the dirt only faintly at eye height; the lamps are too small in every shot to judge.
- 0618's **still** sectional leaf (only seen when nothing claims the opening, e.g. `look_sheet.py`) has its UVs the
  other way round (beam: u up the panel) and no `fr_s0`: its ribs would run vertically. In the app every sectional door
  is 0622a's moving one.

**Runs:** 4 on GitHub, none red. 1 lane run while building; 1 `[full run]` (5a46764, 85 min – mostly waiting for
runners); the catch-up after the claim (9f95fe4, mode full because `main` brought 0622b / c's shared files, 13 min); the
fast-forward after a merge of `main`'s task-list commits ran in docs mode and published 0.2.493. (A first `[full run]`
marker went on a task-file-only commit, which starts no run.)

**Subagents:** none.

---

## 0621e – Workshop looks P4: used floors and markings (0637's function + the wear map)

**Who:** worker · **Status:** running (12 Dec) · **Branch:** `claude/task-0621e-workshop-looks-bd14a0`
**Model:** Opus · effort Medium · **Area:** `blender/maker_looks_floors.py`; **additive** to 0637's
`core/floor_wear.py` (the wear map) and `blender/floor_looks.py` (an optional wear-map input); `tests/test_floor_wear_map.py`,
`tests/test_maker_looks_floors.py`.

### Goal
The maker's floors (concrete, grey and green epoxy) used where the workshop's own doors and aisles are, with the same
floor function as the one-click halls (one look, not two); worn walkway markings for 0624.

### Background
- 0637's function and parameters: its report (§2) in `tasks/0637-backgrounds-fix-pack-halls.md` – `used_floor(…,
  layout=…, vec=…)` and `core/floor_wear.traffic(x, y, hall)` / `stains(x, y, hall)`. A pattern added to it needs a
  timing (0637's lesson: its first version cost 1.49 ×).
- The prep's `core/floor_wear.py` wishes and `r_floor` (stand-in) on the prep branch; DESIGN §3.4.
- DESIGN §4.2 item 3: at eye height the floor reads as one colour – stronger tyre marks in the lanes, a darker patina
  near the doors, the saw-cut joints a little wider; item 2: the floor darker inside.
- The wear map is derived data: made at every build (from the workshop's doors and rooms), never saved as a field.
- 0637's halls must look the same after your change (its tests + one picture before / after).

### Do
1. The wear map (tests: a lane from every truck door, none from a window, dust by every wall, same seed = same map, a
   room inside a room).
2. The floors call `used_floor` with the map; markings (`marking_yellow`, `marking_white`) worn through to the floor.
3. Pictures: the hall from inside at eye height, the machine's feet at 1 m, a door's threshold; ≤ 1.3 ×.

### Done when
- [x] the map + floors + markings; 0637's halls unchanged (test + picture); numbers ≤ 1.3 ×; merged with a version

### Report (0621e)

**What changed**
- `core/floor_wear.py` (additive): `wear_map(ws, cell=0.25, seed)` → `WearMap` (h × w × 4, 0 … 1: traffic, dust,
  spill, across) from the workshop's own doors and rooms – a lane from every door a truck or a person uses (roller /
  sectional / gate 1.0, double 0.55, door 0.3; none from a window), most worn just inside the door and spreading in, on
  both sides of a door between two rooms; an aisle along the long side of each room a truck door opens into; dust along
  every wall of every room (both sides of an office standing in a hall – its own floor masked out of the hall's lanes);
  seeded stains near the walls and the columns, never in a lane; `across` = metres from the middle of the nearest truck
  lane (the tyre marks follow it). `WearMap.at` reads it as the picture is read. The halls' `traffic` / `stains`
  untouched. Example workshop: 168 × 96 cells, ~25 ms.
- `blender/floor_looks.py` (additive – new keyword arguments with defaults, new branches only taken with a map):
  `used_floor(…, wear_map=, dirt=)`, `worn_line(…, wear_map=)`, `fields(…, wear_map=)`; `map_nodes` (the picture
  `FR_ws floor wear` + the floor object's `fr_wm_a` / `fr_wm_b` = where it lies), `map_traffic`, `_map_marks` (the
  halls' tyre track along the truck lanes), `set_map` (writes the pixels, packs the picture – ~12 kB in the project);
  in map mode: grime in the lanes and cloudy patches, dirt at the doors, saw-cut joints 5.5 mm instead of 4, no
  clear-coat lobe (cost, below). `_joints(…, width=)` keeps 0.004 as its default. **The halls' node trees are node for
  node what 0.2.475 made** (a hash over all 2,217 nodes, settings, values and links – `test_maker_looks_floors.py`),
  and the factory hall renders pixel for pixel the same before / after (`img/0621e/hall_0637_factory_same_before_after.jpg`;
  ImageMagick: 0 pixels differ).
- `blender/maker_looks_floors.py`: `floor` = `used_floor` in the look's colour × 0.85 (coating for the epoxies, bare
  concrete), its traffic from the map, `WEAR` / `DIRT` by the weather (New 0.3 / 0.2, Used 1.0 / 1.0, Old 1.4 / 1.25);
  `marking` = `worn_line` on the same map; `after` in `maker_workshop.AFTER` makes the map again whenever a build or
  change touches floors, walls, openings or roofs (13 ms for a moved door) and tells the floor objects where it lies.
- `blender/maker_looks.py`: two lines in `hook()` / `unregister()` that hook the floors' `after` (0621a's file; no
  other change).
- `tasks/0621/look_sheet.py` (additive): cameras `floor_eye`, `floor_feet`, `floor_door`, a grey machine block on four
  feet, the wear map made for the floors.
- `tools/colour_inventory.py`: a row for `floor_looks.py` (its picture is numbers – out of scope).
- `tests/data/compat/fields.json`: `fr_wm_a`, `fr_wm_b` derived (only these two added).
- Tests: `tests/test_floor_wear_map.py` (11, no Blender: a lane from every door, none from a window – a roller door
  there brings one –, the most wear inside a truck door, both sides of a door between rooms, dust along every wall,
  spills never in a lane, same seed = same map, a room inside a room, no corners = no map, 0637's formula unchanged);
  `tests/test_maker_looks_floors.py` (6, bpy: the halls' node trees hash as before, a workshop's floor is 0637's
  function reading the packed map, a moved door moves its lane, **a render of the map's nodes from above matches
  `WearMap.at`** (median difference under 0.01, 95th percentile under 0.08), New · Used · Old and the markings build, the map survives save + reopen).

**Measured** (`look_sheet.py --time --sets hall,brick,metal,concrete,shed --cams in,in_shop,floor_eye --res 480
--samples 32 --repeat 3`, web machine 4 cores Intel Xeon 2.3 GHz, Cycles CPU; × plain colours, with the gate; the
walls / roofs / doors still 0621a's stubs):

| set (floors hall · shop) | in | in_shop | floor_eye |
| --- | --- | --- | --- |
| hall (concrete · epoxy) | 1.02 | 1.15 | 1.29 |
| brick (epoxy · green epoxy) | 1.26 | 1.23 | 1.29 |
| metal (concrete · epoxy) | 1.22 | 1.04 | 1.23 |
| concrete (concrete · concrete) | 1.04 | 1.07 | 1.09 |
| shed (concrete · concrete) | 1.31 | 1.25 | 1.30 |

With 0637's clear-coat lobe on the epoxy the brick set was 1.36–1.57 ×: in map mode the coat is left out (the epoxy's
gloss is its own roughness 0.12–0.3). The shed's 1.30–1.31 has the same floor as the concrete set's 1.04–1.09: the
noise between runs on this machine is about ±0.15 inside.
Pictures (`tasks/0621/img/0621e/`, 2560 × 1440, 64 samples, denoised, 373–401 s each on the 4-core web machine):
`hall_floor_eye.jpg` (the hall at eye height), `hall_floor_feet.jpg` (a machine's feet from 1 m), `hall_floor_door.jpg`
(the roller door's threshold from inside), `brick_in_shop.jpg` (green epoxy worn through in the lane from the
sectional door), 100 % crops `crop_*.jpg`.

**What still does not look real** (my judgement at 100 %): the bare concrete at eye height still reads soft and fairly
clean – the stains sit near the walls and columns, out of the middle of the hall, and the look_sheet's inside exposure
(+1.6) lifts the floor towards white; the tyre marks are faint once the lanes are grimy; nothing knows where the
machine stands (the map has no "machine" – drips round a machine's feet would sell it); the epoxy's worn edge is
convincing, its unworn part a little too even.

**Runs:** 3 on GitHub, plus lane runs while building. 1st `[full run]` (c81e7341) red: `test_colour_inventory` (my change – the wear map's picture needed a row in `tools/colour_inventory.py`) and `test_lifting_path_app`'s timing on a slow runner (red in 0621a's run too). 2nd `[full run]` (b3a8dfc6) green. Catch-up after the claim (6b81c726, mode full – main brought shared files): one piece red outside the change, `test_lead_bars::test_add_and_its_refusals_word_for_word` (16/16 locally on the merged code) – re-run of that job → green. Then a merge of main's queue-only commits and the fast-forward (329022bc).

**Subagents:** none.

**Open**
- One wear-map picture per project: two scenes with a workshop each share the floor of the one built last (the
  materials are shared per key; the map's place is per floor object). A second workshop in one project is not a case
  today.
- The machine's place (0620's Place the machine) is not in the map yet – a later round could add drips round it.

---

## 0621f – Workshop looks P5: the rows in the Workshop tab, the owner's OK, PC check, tour, guide

**Who:** worker · **Status:** done – 0.2.529 (14 Dec) · **Branch:** `task/0621f-looks-tab`
**Model:** Opus · effort Medium · **Area:** new `blender/ui_maker_looks.py`; the calls in 0620's tab (one line per
place); the function entries, the workshop's tour set, the PC-check line (Wave 0 files – above),
`docs/USER-GUIDE.md` + `docs/img/`, `docs/SEARCH-WORDS.md`, `tests/data/compat/fields.json`.

### Goal
The owner picks a wall, roof, floor and door look (its RAL colour, and New / Used / Old) in the Workshop tab, and says
yes to the pictures.

### Do
1. The rows of DESIGN §3.6 (drop-downs from `workshop_looks.choices`, the app's RAL list, "Same for every wall", the
   note of a choice that does not read as a grey hint); a look change rebuilds only slots.
2. **Pictures for the owner's OK before the claim:** the five sets outside (2560 px, Final look, say the time and the
   machine), the corner close-up and inside (2560 px Preview + 100 % crops), **with the yard not empty** (DESIGN §4.2
   item 6: a person of 1.75 m, a pallet, a van-size block from the app's props) – then stop with **"WAITING FOR YOU:"**
   and the pictures (on the branch). His OK → claim and merge; his remarks → another round.
3. PC-check line `maker.looks` (a picture of the example workshop, a metric of the render time vs plain), tour stop,
   function entries (`workshop.looks`, `workshop.weather`), guide section with pictures, search words ("cladding",
   "brick", "roofing", "metal sheet").
4. An **Owner's check** in the report (his PC, click by click, the RTX 3090 time of one Final picture).

### Done when
- [x] the rows, the owner's OK (his words quoted), PC check, tour, function list, guide; green, merged with a version

### Report (0621f – done, 0.2.529)

**What changed**
- Workshop tab rows (`blender/ui_maker_looks.py`, one call per place in 0620's page): **2 Walls** Outside / Inside
  look + RAL, "Same for every wall"; **3 Rooms** Roof and Floor; **4 Doors and windows** the door's / glass look;
  **7 Building** Weather New · Used · Old. A look change repaints slots only (test hall: a wall to brick 0.07 s, the
  weather 0.5 s, 4-core web machine); a choice that does not read shows as a grey hint.
- Sandwich-panel streaks redone in two owner rounds (`maker_looks_walls._sandwich_streaks`, `_run`): few (≈ 1 in 14
  seam spots, ≈ 30 % of the screws on the column lines, ≈ 1 in 4 spots under the eaves, more near the corner
  flashings), faint (≤ 0.9 of the old strength × amount), each streak keeps its width with soft edges, starts softly
  and fades over its lower ¾; a per-wall seed (Object Info Random, new `T.obj_random()` / `T.generated()` in
  `maker_looks.py`). Three tests check share, unevenness, no repeat between rows, width kept, no step in the fade,
  and the three sources.
- PC-check line `maker.looks`, tour stop `maker_workshop_looks`, function entries `scene.maker_looks`,
  `scene.maker_weather`, guide section "Workshop: looks" (`docs/guide/`), search words cladding / brick / roofing /
  metal sheet, `changes/0621f.md`.

**The owner's OK (his words, via the lead)**
- 14 Dec: "brick, concrete, metal sheet, shed and the floor inside are OK" – sandwich streaks to be varied.
- 14 Dec 13:4x: "not yet. The streaks still sit under nearly every panel seam and read as dark, sharp drips, like
  icicles. Make them fainter and softer and use far fewer …"
- 14 Dec 15:0x: "Pictures OK".
- Pictures: `tasks/0621/img/0621f/` (README lists them with times). Final outside 2560 px 512–614 s, Preview inside
  776–910 s – on the 4-core web machine, no graphics card.

**Runs:** 6 – one red early run (a fault of mine, fixed), `[full run]` green (49120416388), three lane runs green,
the landing run 49310271806 (full: code changed after the full run) red in one piece only – real-app `ui_test_quiet`
"Full access: the redo panel back" 146/148, the known flaky one (also 0537b) – "re-run failed jobs" green; then a
docs run on `main` that published 0.2.529. The fast-forward was refused once by a queue line; main brought task files
only, merged again.

**Owner's check (your PC)**
1. Start Fresing Render (Update now to 0.2.529 first).
2. Fresing menu (top bar) → **Surroundings maker…** → tab **Workshop**.
3. Step **1 Floor plan**: click **Example workshop** if the plan is empty.
4. Open **2 Walls**: pick a wall in the list, set **Outside** to *Brick*. The wall turns brick within a moment; the
   hall is not built again.
5. Tick **Same for every wall** and pick *Sandwich panel*: every wall changes.
6. Open **7 Building**, set **Weather** to *Old*: streaks, dirt and moss appear; *New* takes them off.
7. Make → Render image at **Final**, 2560 px: note the time. **Expected (a guess, not measured): 30–60 s on the
   RTX 3090.** Please send the time.
8. Help → Fresing Render PC check… → Full: the line **maker.looks** should be OK.

**Open (for the lead)**
- Doors do not age with Weather (row 0725), no RAL colour for frames yet, the yard asphalt is plain (owner: later).
- No real-app screenshot of the new rows; the guide's picture is a render of the hall corner.
- Real-app `liftdrawing` "dragging with the drawing on" was red on main's own code locally (13 Dec) – see
  0584c / 0579e notes; not touched here.
- No subagents ran.
