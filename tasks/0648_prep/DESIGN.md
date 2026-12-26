# Prep P0648 – soft parts: design (springs, bellows, rubber, gas springs, the 3D page)

Prep session of 10 Dec 2026 for tasks **0648** (A springs + bellows), **0649** (B rubber), **0650** (C gas springs and
dampers), **0651** (F soft parts on the web 3D page) – study 0300, owner's pick `0300 pick: A B C F` (10 Dec 23:1x).
Prototype on branch **`prep/0648-soft-parts`** (never merged): `fresing_render/core/soft_parts.py` (the reader + the
map in NumPy), `fresing_render/blender/soft_parts.py` (the node group "FR soft axial" + `add`),
`tools/make_test_soft.py` (the widened invented set), `tests/test_soft_parts_prep.py` (19 tests, 18 s),
`tasks/0648_prep/measure_stress.py` (the cost on the Stress model). Draft briefs: `BRIEF-DRAFT.md`.

## In short

- **Study 0300 still fits today's app.** One deformer per part, on the part's own object, reading its two seats with
  Object Info – no driver, no Python while playing or rendering, works with scripts off, in the render queue and in a
  copy of the project. Re-made on today's app (Blender 5.2.3, `mod.properties.inputs`) it draws exactly what the NumPy
  map says: **≤ 5 µm** on every point of five shapes, turned and moved, seats moved along and across the axis
  (`test_node_group_draws_the_numpy_map`).
- **The reader now reads the widened set** (12 invented shapes, all turned 40° about a tilted line and moved, as an
  import gives them): closed, closed + ground, open + ground, open, conical, rectangular wire, drawn squeezed, left
  hand, extension with machine loops, V bellows, round-fold bellows, a buffer. Axis within 0.01–0.1°, turns within
  0.05, wire within 0.05–0.1 mm, ends and hand right, bellows folds / OD / ID / length exact. Two open points (conical
  dead turns, rectangular wire ground ends) and one thing a mesh cannot say (the free length of a spring drawn
  squeezed) – below.
- **Cost on the Stress model** (11,228 parts, 4-core web machine): **0.32–0.46 ms a spring a frame** (200 springs:
  80 ms a frame, of which 15 ms is the model's own floor); setting up 200 copies 2 s **if the set-up updates the scene
  once per batch** (an update per copy: 186 s); finding candidates by name 0.5 s, the touching search 0.24 s once +
  0.9 ms an end. Proposed warning at 100 soft parts.
- **One family, own files.** A new saved family `Scene.fresing_soft` registered by its own module (like `welds`,
  `decals`, `measure`: no `props.py` field), a node-group file, a clash file, a Set-up window kind file. Shared files
  get only additions; the one core shared file is `reimport.py` (one line, as the hoses / cables have) → that piece
  runs full once.
- **Split:** A = an API piece **A0** first, then **A1 clash + model update ∥ A2 Set-up window + panel ∥ A3 test model
  + independent tests**; the worker keeps the shared files (tour, PC check, function list, guide, places, fields.json,
  `__init__.py`, `reimport.py`). B and C each own one new file and add to A's; F is a `web3d_drawn.py` change in the
  Web 3D lane.

## What changed since study 0300 (re-checked on `main` 495858d)

| Then (study, 23 Nov) | Now | What it means for 0648 |
| --- | --- | --- |
| Set-up window: CNC and mechanism | `ui_setup.SETUPS` / `CHECKS` / `KIND_ICONS` + the crane kinds merged in from `setup_crane.py` (`.update(...)` of its `STEP_LISTS`, l. 1299); `props.FRSetup.setup_kind` = CNC, MECH, CRANE_MOBILE, CRANE_CRAWLER, CRANE_KNUCKLE, CRANE_OTHER | a kind **SOFT** the same way: `blender/setup_soft.py` + one `.update` line in `ui_setup.py` + one enum item **at the end** of `setup_kind` (`fields.json` freezes the numbers) |
| `clash.HOOKS` only | `clash.HOOKS` (`fn(scene) -> (add, leave_out)`) **and** `clash.ROW_HOOKS` (`fn(check) -> rows`, `check.names / times / mats (P, T, 4, 4)`; `flex.clash_rows` is the example); `clash.leave_out(ob)` / `NO_CLASH` stored tag | soft parts left out by HOOKS; "goes solid" / "pulled past its longest" rows from the seats' places in `check.mats` – no extra pass through the frames |
| model update: hooks | no hook list: explicit lines in `reimport._put_together` (`flex / spool / paths / tracks .after_model_update(scene, by_uid, mapping)`, l. 1196–1222) | one more line `soft_parts.after_model_update(...)` – `reimport.py` is a core shared file: the task's push runs full (it runs full anyway: it adds a `props.py` enum item) |
| registration in `__init__.py` | **0585c** running (operators declare `fr_client_view` / `fr_form` on the class), **0585e** waits (modules with `CLASSES` found by name, no `__init__.py` edit) | write the operators 0585c's way if it is merged when 0648 starts (else `lock.ALLOWED` / `form_window.WINDOWS` as today); if 0585e is merged, no `__init__.py` line |
| – | `tests/data/compat/fields.json` (task 0416a): every saved field marked choice / derived / stamp / name | the new fields below, with their kinds |
| – | study **0588** (soft straps, covers): proposes `core/soft_strap.py`, `core/soft_cover.py` (XPBD) | our files are `soft_parts*` – no clash of names; 0588 itself says machine springs need their ends, not physics: the two families stay apart |
| – | `web3d_drawn.py` sorts modifier-drawn parts RIGID / TUBE / SPOOL / SHAPE / HIDDEN | a soft part is SHAPE today (its evaluated mesh at the shown frame, still) – F adds a kind that moves |
| part types | `core/part_types_data.py`: `spring` ("Springs", Misumi / Lee codes), `rubber` ("Rubber parts": BELLOWS, BALG, FALTENBALG, GAITER, BOOT, BUFFER, BUMP STOP, MOUNT …), `gas_spring` ("Gas springs & shock absorbers") | Find springs and rubber = `part_types.type_of` over the parts (as `flex.candidates`), then the reader's `classify` on the meshes found |
| `compat.FAMILY_DATA` | `"machines": True` covers cylinders, mechanisms, hoses … | a family line `"soft_parts": True` and the family in the test project's `COMPAT_SETS` (a test says so) |

## The reader (`core/soft_parts.py`, no Blender)

`classify(v, f) -> "spring" | "bellows" | "block" | ""`, `spring(v, f) -> dict`, `bellows(v, f) -> dict`, `axial(v,
spec, L, lateral) -> v'`. Raises `SoftError` with a plain reason. Works on the mesh in the part's own coordinates, so
**once per unique mesh** (copies share it).

How it reads a coil: the axis of revolution (Nelder–Mead on the spread of the radius in slices, three starts; refined
on the coil once hooks are dropped) → the wire's outermost row of points → the helix followed turn by turn from the
middle (`_follow`: hooks and loops whose far side looks like a next turn are left) → turns = the unwrapped angle's
span → wire from the radial thickness (round) or from the face normals and the gap between top and bottom edges
(rectangular) → ground ends from flat faces across the axis → closed end turns where the local pitch drops to the wire
(the dead-turn line has slope 2π / wire) → active turns, pitch, **solid length** (free − active × (pitch − wire); for
a conical spring whose turns nest, less).

Read back (made → read; the set's shapes turned and moved; `tests/test_soft_parts_prep.py`):

| Shape | Turns | Dead | Wire | Other | |
| --- | --- | --- | --- | --- | --- |
| closed | 10 → 9.998 | 1 → 1.001 | 4 → 4.01 mm | | ✓ |
| closed + ground | 9.5 → 9.498 | 1 → 1.000 | | ends: ground | ✓ |
| open + ground | 8 → 7.997 | 0 → 0.02 | 3 → 3.05 mm | ends: open_ground | ✓ |
| open | 6.5 → 6.498 | | 2 mm | | ✓ |
| left hand | 12.25 → 12.248 | 1 → 1.005 | | hand: left | ✓ |
| drawn squeezed (fitted 60, free 80 mm) | 10 → 9.998 | 1 → 1.013 | | reads **60 mm** as free | the free length must be typed (question 1) |
| extension, machine loops | 14 → 13.95 | (closed body) | 2.5 → 2.56 mm | ends: hooks; OD 24 → 23.64 mm | ✓ (OD 1.5 % low: 12-sided wire) |
| rectangular wire 6 × 3 mm | 8 → 7.81 | 1 → 1.04 | 6.03 mm | radial 3.13 mm | ground ends lose a little band: open point |
| conical OD 50 → 30 | 7 → 7.21 | 1 → 0.23 | 4 → 5.07 mm | OD, top OD right | **open point**: the dead turns of a cone |
| V bellows, round-fold bellows | | | | OD, ID, length, folds exact | ✓ |
| buffer | | | | classify → block (B's) | ✓ |

Read time 0.5–1.8 s a mesh (4-core web machine), so ~1 s per unique spring at set-up and at a model update when the
mesh changed (the read is kept on the mesh, keyed by its signature).

## The deformer: node group "FR soft axial" (`blender/soft_parts.py`)

Made once per file, shared by every soft part; **one modifier "FR soft" on the part's own object** (the CAD mesh, its
looks, decals, selection, hide all stay the part's – as the hoses' "FR flex"). Inputs (set with
`getattr(mod.properties.inputs, identifier).value`, `flex._put`):

| Input | What | From |
| --- | --- | --- |
| Seat A, Seat B | the two parts the spring sits between (Object Info, Original) | the set-up (touching search) |
| Seat A point, Seat B point | the spring's two ends in each seat's coordinates | the CAD pose at set-up |
| Origin, Axis, Ref, Side | the spring's frame in the part's coordinates; Side = axis × ref × hand | reader |
| Free length, Active from / to, Phase, Pitch, Wire | the coil | reader (free typed when drawn squeezed) |
| Helix | 1 = follow the wire (springs), 0 = squeeze along (bellows: folds flatten, cuffs keep) | kind |
| Shortest | never shorter: solid length (springs), cuffs + ¼ body (bellows) | reader |
| Body from / to | outside it a point rides with its seat (hooks, loops, cuffs) | reader |

What a point does: its place along the wire (φ) is found from its angle and height; the active turns spread evenly
between the closed end turns, which keep their pitch (= the wire); points outside the body ride rigidly with their
seat; a seat moved across the axis shears the part along its length. Linear in the seats' distance for a fixed point –
what F needs (one morph target per direction).

Proved: NumPy `axial` = evaluated mesh to ≤ 5 µm (float32), along the axis (−12 / +9 mm) and across it (2 mm); never
shorter than solid when seat B goes 70 mm in; the whole part moves along unchanged when both seats move; points move
only along the axis (the wire's section is not bent: "stays round"); hooks ride with their seat to 1e-9 m.

## The saved family (A0 owns it; B adds at the end)

`bpy.types.Scene.fresing_soft = PointerProperty(type=FRSoft)` registered in `blender/soft_parts.py`'s `register()` (as
`welds.py`, `decals.py`, `measure.py`) – no `props.py` field; compat's summary picks every `fresing*` pointer up by
itself (`blender/compat.py` l. 382, 669). `core/compat.FAMILY_DATA["soft_parts"] = True`.

| Field | Type | fields.json kind | Note |
| --- | --- | --- | --- |
| `FRSoft.items` | Collection of `FRSoftPart` | choice | one item per placed copy |
| `FRSoft.active` | Int | derived | list row |
| `FRSoft.enabled` | Bool, default True | choice | "Soft parts move" (off = all drawn as CAD, the slow-PC switch) |
| `FRSoftPart.name` | String | name | the part's name |
| `FRSoftPart.kind` | Enum SPRING, EXTENSION, BELLOWS (B adds RUBBER at the end) | choice | |
| `FRSoftPart.part`, `.seat_a`, `.seat_b` | Pointer Object | choice | |
| `FRSoftPart.part_uid`, `.a_uid`, `.b_uid` | String | choice | the model update finds them again (as `FRFlex.a_uid`) |
| `FRSoftPart.free_mm` | Float, 0 = as read | choice | typed for a spring drawn squeezed |
| `FRSoftPart.flip` | Bool | choice | seat A ↔ B (the spring's foot on the other part) |
| `FRSoftPart.enabled` | Bool | choice | this one moves |
| `FRSoftPart.status` | String | derived | "OK" / the reader's reason |
| mesh key `fr_soft_read` | JSON string on the mesh | derived | the reader's dict + the mesh signature it was read from |
| the modifier's inputs | – | derived | written from the read + the seats at set-up / update / load |

B (0649) adds at the end: `kind` item RUBBER, `firm` Enum SOFT / FIRM (choice), `fine` Bool (derived: finer mesh
asked). C stores nothing here – a gas spring is a cylinder (`FRCylinder`, mode FOLLOW).

## Functions (A0's API; the other pieces call only these)

```python
# blender/soft_parts.py
def candidates(scene) -> list[Object]               # parts whose name says spring / rubber / bellows, CAD pose
def read(part) -> dict                              # core reader on the part's mesh, kept on the mesh (fr_soft_read)
def seats(scene, part, spec, near=None) -> (a, b)   # touching search at both ends (flex._Near), None when not found
def set_up(scene, part, seat_a=None, seat_b=None, copies=True) -> list[FRSoftPart]   # read + seats + modifier,
                                                    #  every copy of the same mesh whose seats are found
def remove(scene, item) / sync(scene, item)         # modifier off and gone / inputs written again
def length_of(scene, item, mats=None) -> float      # seats' distance along the axis now (or from (4,4) matrices)
def limits(item) -> (shortest, longest)             # solid / longest (springs: free + 50 % for EXTENSION; bellows)
def after_model_update(scene, by_uid, mapping)      # re-read where the mesh changed, seats by uid, keep choices
# blender/soft_clash.py
def leave_out(scene) -> (add, leave_out)            # clash.HOOKS: soft parts never "clash" with their seats
def rows(check) -> list                             # clash.ROW_HOOKS: "goes solid at 0:04.2 (2.1 mm past)" …
# blender/setup_soft.py
STEP_LISTS = {"SOFT": [...]}, CHECKS, KIND_ICONS    # the Set-up window kind: Find → pick → seats → Check → Done
```

## Files

| File | New / shared | Piece | What |
| --- | --- | --- | --- |
| `core/soft_parts.py` | new | A0 | reader, classify, NumPy `axial` (from the prep branch, tidied; the open points) |
| `blender/soft_parts.py` | new | A0 | node group, `FRSoft` / `FRSoftPart` + `Scene.fresing_soft`, the API above, load handler that re-writes inputs |
| `blender/soft_clash.py` | new | A1 | HOOKS + ROW_HOOKS, registered in its own `register()` |
| `blender/setup_soft.py` | new | A2 | the Set-up window kind |
| `blender/ops_soft_parts.py`, `blender/ui_soft_parts.py` | new | A2 | Find springs and rubber, Set up, Remove, Flip, free length; panel 4 Motion > Soft parts |
| `tools/make_test_soft.py` | new | A3 | the invented set (prep branch) + `test_soft.step` (a test model: springs and a bellows between two plates on a slide, an extension spring on a lever; each part one solid, `demo_model/geom.write_step`) |
| `tests/test_soft_parts*.py` | new | A0 (reader, map, node group), A3 (independent: written from the brief) | |
| `ui_setup.py` | shared, add | worker | one `.update` line |
| `props.py` | shared, add | worker | `setup_kind` item SOFT at the end |
| `reimport.py` | **core shared** | worker | one `after_model_update` line → full run |
| `__init__.py` | shared, add | worker | module list (none after 0585e) |
| `core/compat.py`, `tests/data/compat/fields.json` | shared | worker | FAMILY_DATA line, the fields above |
| `core/functions.py`, `core/places.py`, `tour.py` (or `tour_sets/` after 0585d3), `pccheck/checks.py`, `docs/USER-GUIDE.md`, `tools/ci_*` counts | shared | worker | function, place, tour set "soft", PC-check line `motion.soft`, guide chapter |
| `web3d_drawn.py`, `web3d.py` | shared | **F (0651)**, Web 3D lane | morph targets |
| `blender/soft_squeeze.py` | new | **B (0649)** | "FR soft squeeze" (volume kept) + finer meshes for soft parts only |
| `blender/soft_gas.py` | new | **C (0650)** | "Make it a cylinder" → `cylinders.create(..., mode FOLLOW)` |

B and C share no file with each other (each its own module, each adds one button to `ui_soft_parts.py` – a two-line
addition; run them one after the other if the lead prefers no shared file at all).

## Measured (prep, 4-core web machine)

Stress model (`tools/make_test_stress.py`, Draft import: 11,228 placed / 1,995 unique parts, 11,542 objects), bpy as
a Python module on the 4-core web machine; springs = the prep's closed spring (7,698 points, one mesh shared by all
copies), each between two empties, seat B keyed to squeeze it 25 mm and back over 48 frames, each copy its own phase.
`results/stress_cost.json`, `measure_stress.py`.

| What | Time |
| --- | --- |
| A frame, 50 springs working / the same with their modifiers off | **36.1 ms** / 13.2 ms → **0.46 ms a spring** |
| A frame, 200 springs working / modifiers off | **80.0 ms** / 15.4 ms → **0.32 ms a spring** (12.5 frames a second) |
| Dragging one seat (live posing), 50 / 200 springs in the scene | 20.6 / 23.0 ms an update (the 11k-object floor is ~15 ms) |
| Setting up 50, then 150 more copies, **one** scene update per batch | 1.0 s + 1.0 s |
| … the same with an update per copy (first run) | 44 s + 142 s – **A0 must batch** |
| Find by name over all 11,228 parts (`part_types.type_of`) | 0.54 s |
| The touching index (`flex._Near`, once) / one end looked up | 0.24 s / 0.9 ms |
| Reading one spring (once per unique mesh) | 0.6 s |

Reading: the modifier's cost grows with the spring's points (the study's springs had ~5,000: 0.22–0.26 ms), and a
frame's floor on this model is ~15 ms whatever moves. Nothing a soft part does walks the other parts at play; the
set-up walks them once (0.24 s + 0.54 s). The owner's PC (24 cores) evaluates modifiers of different objects side by
side – expected faster per spring, **not measured**. **Proposed warning count: 100 soft parts** (about +35–45 ms a frame
here, i.e. playing drops below ~20 frames a second on this machine) – question 2.

## Risks

1. **Real CAD meshes.** The set is made by hand-written NumPy sweeps; OpenCascade's meshes of a real spring (Inventor's
   coil feature, a supplier's STEP) are coarser along the wire and may be split per face. The reader works on points
   and face normals only, but its thresholds (band 0.47 of the wire, helix test R̄ > 0.5) were tuned on the set. The
   owner's 2–3 real springs (numbers only) are the check; a STEP spring from a public supplier library (Misumi / Lee)
   is a test model A3 can make **only if its licence allows** (else invent).
2. **Draft facets.** At Draft a 4 mm wire may get 6 sides; the read wire size then reads the hexagon (≤ 13 % low). The
   reader keeps working; the drawn spring is what the import drew. B's "finer meshes only for parts set up as soft"
   would help A too – kept for B.
3. **Seats that are not plates.** A spring inside a cup or round a rod touches the rod along its length: the touching
   search must look at the two ends only (points of the end turns), not the whole spring – A0 does so.
4. **Cost of many.** ~0.3–0.5 ms a spring a frame here (Measured); a set-up that updates the scene per copy costs
   ~0.7 s a copy on a big model – batch it.
5. **Name clash with 0588** avoided (`soft_parts*` vs `soft_strap` / `soft_cover`).

## Questions for the owner

1. **A spring drawn squeezed** (the CAD shows it at its fitted length): its real free length is not in the mesh. Type
   it in the panel (default: as drawn = it only gets longer / shorter from there)? *Proposed: yes, a field "Free
   length" with "as drawn" by default.*
2. **The warning count** – how many soft parts before the panel says "many soft parts: playing may slow down"?
   *Proposed: 100 (Measured: about +35–45 ms a frame on the 4-core web machine with the Stress model).*
3. **Clash with other parts:** a soft part is left out of the clash check (it always touches its seats). Should a
   spring that hits a third part (a guide rod, a cover) still show? *Proposed: later – today only "goes solid" /
   "pulled past".*
4. **Conical springs and rectangular wire** read less well (dead turns). *Proposed: in A, but the panel shows the read
   turns so a wrong read is seen; a fix when one of the owner's springs is such a spring.*
