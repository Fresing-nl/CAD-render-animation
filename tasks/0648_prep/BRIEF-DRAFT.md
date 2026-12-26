# BRIEF DRAFT – lead review (prep P0648, 10 Dec 2026)

**Draft – lead review.** Written by the prep session from `DESIGN.md`; the lead turns it into the brief of task 0648
(its task file `tasks/0648-soft-parts-springs-bellows.md`) and the outlines of 0649 / 0650 / 0651 into their briefs
when they can start. Nothing here changes the order of tasks or the owner's picks.

---

# 0648 – Soft parts A: springs and bellows that follow their two parts (0300 pick A)

**Who:** worker · **Status:** open · **Branch:** `task/0648-soft-springs-bellows`
**Started by:** lead · **Model:** Opus · effort High
**Area:** new `core/soft_parts.py`, `blender/soft_parts.py`, `blender/soft_clash.py`, `blender/setup_soft.py`,
`blender/ops_soft_parts.py`, `blender/ui_soft_parts.py`, `tools/make_test_soft.py`, `tests/test_soft_parts*.py`;
additive: `ui_setup.py` (one line), `props.py` (`setup_kind` item SOFT at the end), `reimport.py` (one line – **core
shared: the branch runs full**), `__init__.py` (module list, none after 0585e), `core/compat.py` FAMILY_DATA,
`tests/data/compat/fields.json`, `core/functions.py`, `core/places.py`, the test tour, the PC check, the guide.

## Goal

A spring or a bellows in the owner's model follows the two parts it sits between – it gets shorter and longer, the
wire stays round, the end turns keep their size, a spring never goes shorter than solid – in the view, in renders, in
the queue and in a copy of the project on another PC. Set up in a few clicks, per part or for the whole machine.

## Background

- Study 0300 (branch `task/0300-study-soft-parts`) and prep P0648 (`tasks/0648_prep/DESIGN.md`, branch
  **`prep/0648-soft-parts`**: take `core/soft_parts.py`, `blender/soft_parts.py`, `tools/make_test_soft.py`,
  `tests/test_soft_parts_prep.py`, `tasks/0648_prep/measure_stress.py` from there). The prep proved: the node group
  "FR soft axial" = the NumPy map to ≤ 5 µm on five shapes; the reader reads 12 invented shapes (table in DESIGN.md);
  the cost on the Stress model (DESIGN.md "Measured").
- **The owner's real springs** (2–3, catalogue downloads, attached by the owner in a chat – never committed, numbers
  only): run the reader on them first thing; the thresholds were tuned on invented shapes.
- Registration: write operators 0585c's way if it is on `main` (`fr_client_view` / `fr_form` on the class); with
  0585e on `main` no `__init__.py` line.

## Pieces (subagents, section 2 "Subagents"; commit the Design first)

| Piece | Owner of | Model · effort | Starts |
| --- | --- | --- | --- |
| **A0 API** | `core/soft_parts.py`, `blender/soft_parts.py`, `tests/test_soft_parts.py` | worker itself, Opus · High | first |
| **A1 clash + model update** | `blender/soft_clash.py`, `tests/test_soft_clash.py`; `after_model_update` is A0's (A1 writes its test) | Opus · Medium | after A0's API is committed |
| **A2 Set-up window + panel** | `blender/setup_soft.py`, `ops_soft_parts.py`, `ui_soft_parts.py`, `tools/ui_test_soft.py` (real app) | Opus · Medium | after A0 |
| **A3 test model + independent tests** | `tools/make_test_soft.py` (+ `test_soft.step` in `tests/data` and `fresing_render/data`), `tests/test_soft_parts_indep.py` written **from this brief, not from the code** | Sonnet · Medium (tests) – the STEP maker on Opus if OpenCascade fights | in parallel with A0 (the maker), tests after A0 |

The worker keeps every shared file (above) and does the tour set, the PC-check line, the function entry, the place,
the guide chapter and pictures, fields.json, the version and the merge.

**A0 – API** (DESIGN.md "Functions"): the reader from the prep (tidied; keep `axial` = the node group, tested point by
point); `FRSoft` / `FRSoftPart` + `Scene.fresing_soft` in the module's own `register()`; the read kept on the mesh
(`fr_soft_read`, keyed by the mesh signature: once per unique mesh – copies share it); `seats()` = `flex._Near` at the
two **end turns only** (a spring round a rod touches it all along); `set_up()` does every copy of the same mesh whose
seats are found **in one batch with ONE scene update** (an update per copy cost ~0.7 s on the Stress model – DESIGN.md
"Measured"); a load handler writes the modifier inputs again only when the node group's version changed (derived).
`free_mm` typed for a spring drawn squeezed (the mesh cannot say it). Bellows: Helix 0, Body = the folds, cuffs ride
with their seats.

**A1 – clash + model update**: `clash.HOOKS` leaves every soft part out; `clash.ROW_HOOKS` gives "Spring <name> goes
solid at <time> (<mm> past)", "Spring <name> is pulled past <mm>" (extension: free + its read max), "Bellows <name>
pulled past its longest" – from the seats' places in `check.mats` (no extra pass through the frames). Model update:
seats and part found by uid, re-read only when the mesh signature changed, every choice kept, a part gone = the item
says so (not removed).

**A2 – Set-up window and panel**: kind **"Spring or bellows"** in the Set-up window (`setup_soft.STEP_LISTS["SOFT"]`,
merged in `ui_setup.py` like the cranes): 1 the part (a click, or the list from Find springs and rubber) → 2 the two
parts (found by touching, shown; click to change) → 3 Check (turns, wire, free length / solid length; the length range
over the animation; a squeeze test: seat B moved to solid and back) → Done. Panel **4 Motion > Soft parts**: Find
springs and rubber (a list: part, kind found by name, kind read, copies), the list of soft parts, the selected one's
numbers and Free length, Flip, Remove, "Soft parts move" (all on / off), and the warning above the count (DESIGN.md
question 2). Layout rules of `ui.py`; one `primary()` per section.

**A3 – test model and independent tests**: `test_soft.step` – a base plate and a top plate on a slide joint with four
springs between them (closed, closed + ground, left hand, rectangular wire), a bellows round the slide's rod, an
extension spring from the base to a lever on a turn joint; every part one solid (`demo_model/geom.write_step`). The
independent tests break it: wrong seats, a spring round a rod, a copy moved by hand, a model update with a spring
removed / changed, scripts off (`tools/coupling_check_noscripts.py` way), the render queue.

## Done when

- [ ] The reader reads the prep's set (DESIGN.md table, same tolerances) **and the owner's 2–3 real springs** (numbers
      in the report only)
- [ ] "FR soft axial" = `core/soft_parts.axial` to ≤ 10 µm (test); wire round, end turns kept, never shorter than solid,
      hooks and cuffs ride with their seats (tests)
- [ ] Works with scripts off, in the render queue and in a copy of the project opened on another machine (tests)
- [ ] Set-up window kind and Find springs and rubber on `test_soft.step` (real-app test); copies set up together
- [ ] Clash: soft parts left out; the solid / pulled-past rows (tests); every tour animation still 0 clashes
- [ ] Model update keeps every choice (test with a changed spring and a removed one)
- [ ] Measured on the Stress model: frame cost with 50 / 200 springs, set-up time for 200 copies (in the report, with
      DESIGN.md's numbers beside); nothing at set-up or play walks parts that are not soft
- [ ] Warning above the count the owner picked (question 2)
- [ ] Clips today | soft (crane-free test model, 5 s each) for the owner's OK **before the claim**
- [ ] Tour set "soft" + stop(s), PC-check line `motion.soft` (+ Heavy line `heavy.soft`: 200 springs on the Heavy
      machine), function entry + guide anchor, place in `core/places.py`, fields.json marked, FAMILY_DATA
- [ ] Tests added; full suite passes; screenshots checked; guide chapter + pictures; version fields
- [ ] Report filled in

## Not in this task

Rubber that squeezes (0649), gas springs (0650), the 3D page (0651), right-click "Make it springy" (D), tyres (E →
Vehicles lane), torsion springs / bending gaiters (G), springs that push back (H). No change to `web3d*.py` (a soft
part goes to the 3D page as a still shape until 0651). Not the importer (finer meshes are 0649's).

---

## Outlines (one paragraph each; briefs after 0648)

**0649 – B rubber that squeezes** (Opus · Medium, after 0648). A new `blender/soft_squeeze.py` with the study's "FR
soft squeeze" node group (squeezed along its axis, bulges out so its volume stays; Soft / Firm = how far it bulges
and how its edges round) and the `kind` item RUBBER + `firm` added **at the end** of `FRSoftPart` (fields.json). Buffers,
bump stops, mounts, feet: the reader's `classify` → "block"; set up through 0648's Set-up kind and Find springs and
rubber (one more branch in A2's files – a two-line addition, or 0649 owns them while it runs). **Finer meshes only for
parts set up as soft**: a rubber part at Draft has too few points to bulge; the import re-meshes just those parts
(`importer/` is core shared → full run; a cache key per part's facet setting). Measured on the Stress model like A.

**0650 – C gas springs and dampers in one click** (Sonnet · Medium, after 0648; may run beside 0649 – it owns
`blender/soft_gas.py` only and adds one button). Parts of type `gas_spring` (and dampers) found by Find springs and
rubber get **Make it a cylinder**: barrel and rod told apart by their meshes (the rod the thinner, longer round part;
one-piece gas springs split like the site kit's `ceb.py` does – or refused with a plain reason), pins from the eyes'
round faces, `cylinders.create(..., mode FOLLOW)` – the cylinder then follows its two parts like every cylinder. A
coil-over = C (the damper) + A (its spring, seats = the damper's two ends). No new saved field (a cylinder item).

**0651 – F soft parts on the web 3D page** (Opus · Medium, Web 3D lane, after 0648 and 0649). `web3d_drawn.py` gets
a kind **MORPH**: a soft part is written as its CAD mesh + morph targets – a spring / bellows ONE target along its
axis (the map is linear in the seats' distance: exact) + two across it when its seats move sideways; rubber 2–3
(bulge is not linear: fitted, the error measured). The weights per frame come from the seats' distance in the
export's own pass through the frames (the Film too); the page plays them (`fr_player.js`). Measured: file size and the
page's frame time for 200 springs.
