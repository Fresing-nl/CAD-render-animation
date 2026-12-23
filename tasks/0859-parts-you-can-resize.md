# 0859 – A library of parts you can resize (0859a – j)

**From:** study 0827 (`tasks/0827-parts-library-to-resize.md`, `tasks/0827/SOURCES.md`; rows L1 – L10). Prototype: branch `claude/fervent-heisenberg-h5by4r`, `tasks/0827/proto/`. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** steel and pipes first, then drives, then the rest · a real part like one from a STEP file: in 2 Structure, with a look, joints and the clash check · a tab Parts in the Assets window, and Add a part… · type "DN 200" or "400 x 100", or pull a green arrow · a size that does not exist: the nearest real one, said, with "Make it anyway" · Make it turn in one click.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0859/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (L1) | The frame | Opus · High | **now** |
| **b** (L2) | In the app | Opus · Medium | a |
| **c** (L3) | Bolts, nuts, holes | Opus · Medium | a |
| **d** (L4) | Steel, stairs, ladders, handrails, gratings | Opus · Medium | a |
| **e** (L5) | Pipes, bends, flanges | Opus · Medium | a |
| **f** (L6) | Motors, bearings, gears, chains, cylinders, with their motion | Opus · High | a |
| **g** (L7) | Controls and handling | Sonnet · Medium | a |
| **h** (L8) | Ship and quay | Sonnet · Medium | a |
| **i** (L9) | Own parts, STEP out | Opus · Medium | b |
| **j** (L10) | Guide, lesson, tour set | Sonnet · Medium | b and the sets so far |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0859a – The frame

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/nice-babbage-pc4qre`
**Area:** new `core/parts/` (`__init__.py`, `shapes.py`, `rolling.py`), new `blender/parts.py`, one hook in `reimport.py`, `fields.json`, tests, `tasks/0859/PARTS-API.md`. **Not:** panels and the Assets window (b)

1. **A kind is one small file:** how it reads what is typed, its settings with real sizes, its arrows, its joints, its shape. c – h each add one file and run side by side, so this contract must hold without touching a shared file.
2. Five basic shapes → a mesh with round faces the app knows as round (joints, dimensions and paths work on them) and → STEP.
3. **Only the choices are saved;** the shape is made from them. A part placed today keeps its shape when a kind is improved, until the user takes the new one.
4. Make, change, attach to a part, copy, copy with joints, undo, model update of the machine beside it, hide, X-ray, looks, clash check, 3D page. A change in a project of 25,000 parts takes at most 0.4 s.
5. The prototype's four kinds made good: beam, pipe, bolt, gear (gears under 17 teeth right, not cut away; one tooth copied).
6. **Sizes from a source, never from memory:** each table names it (`SOURCES.md` lists what is still from memory).

**An independent tester** writes a fifth kind from the note alone, and tries sizes of 0, negative, huge, with a comma, in inches.
**Done when:** the fifth kind needed no change in a shared file · STEP out and in again gives the same sizes.

## Report (23 Dec 2026)

**What there is now.** The frame of the parts library, nothing of it visible in the app yet (that is 0859b). `core/parts/`: the contract of a
kind, the five basic shapes as a mesh and as STEP solids, a checker, and **five kinds**: beam (HEA, HEB, HEM, IPE, UPE), bolt with nut and
washers, pipe with bend, flanges and bolts, wheel (solid tyre and truck wheel), gear pair. `blender/parts.py`: make, change, fix to a machine,
let go, make it turn, copy, STEP. How to write a kind and how the app uses one: `tasks/0859/PARTS-API.md`.

**Done when**
- *The fifth kind needed no change in a shared file:* yes. The independent tester wrote three kinds from the note alone (a castor, a drawn
  tube line, a clamp ring): no shared file changed.
- *STEP out and in again gives the same sizes:* yes, tested for every kind (its named sizes and its box).

**Measured** (4-core web machine, invented ship of 25,000 objects, no window): a changed size 0.26 – 0.30 s in all (limit 0.4 s). **Not within
0.4 s:** what adds or takes away a part (flanges on / off, solid tyre → truck wheel) or changes a joint's ratio (another number of teeth on a pair
that turns): 1.6 – 2.5 s, and so do make, fix and make it turn: Blender goes over the whole scene once for each (1.6 s of it).

**Differs from the brief**
- The prototype's four kinds were wheel, pipe, handrail and gears, not beam, pipe, bolt and gear. Built: the brief's four and the wheel. The
  handrail is left to 0859d.
- More shared files were touched than `reimport.py`: a part fixed to a machine has to ride with it everywhere (`build`, `logic.world`,
  `vessel_motion`, `place`, `ops_place`, `ground_drag`, `flex`, `copy`), and a resize writes the same mesh again (a new mesh: 1.6 s), so what is
  kept per mesh or per check now sees another shape (`build.mesh_id` in `hover`, `measure`, `decals`, `drawn`, `gear_window`, `lifting`,
  `lifting_inhook`, `lifting_plan`; `scene["fr_shapes"]` in `clash`, `review_motions`; `lifting_zones`).

**Sizes:** all read from a source on 23 Dec, none from memory; list in `tasks/0827/SOURCES.md`, with what the tester doubts for 0859c and 0859e.

**The independent tester** (a subagent that did not write the code; ~10,000 random settings, 60,000 nonsense texts, ~3,700 random steps in the
scene) found eight groups of faults, all put right, each with a test: the STEP file of some bends had lost half of the pipe without a word
(OpenCascade; every solid is now held against the mesh) · a clash check, a motion's mark and a lifting check stayed valid after a resize · a
hidden part jumped when it was fixed or let go · a knurl was lost at a resize · no joint could ride on another · gears and truck wheels with
sizes at the edge could not be drawn · "DIN 933 M16x60", "M16 x 1.5 x 60", "6 000" and others were misread · a part moved to another collection
was drawn twice. Its random scene runs were repeated after the fixes: 576 steps, nothing.

**Left open**
- Labels and screens put on a part are not moved along at a resize (decals and painted faces are).
- A machine deleted with Blender's own Delete leaves its part at the wrong place (the app's Remove does not).
- Threads are plain cylinders; keyways above a 50 mm shaft and a wheel's own proportions follow no table.

**Tests:** `tests/test_parts.py` (scene, one real Ctrl+Z in Blender), `tests/test_parts_kinds.py` (runs over every kind by itself), the neighbours
of every file touched. Model · effort: Opus · High – right for it. Subagents: one, the tester.
**Runs on GitHub:** one `[full run]` (51315796593), after merging `main` (one conflict in `vessel_motion.py`, settled by hand). Two of its
jobs were red the first time for reasons outside this task and were run again alone: the test tour's real-app test did not finish in its
10 minutes (it took 9 – 10 minutes in three other tasks' green runs that morning: **it needs splitting**), and one timing check of the
welcome test ("About opens in a window of its own").
