# 0759 – Supplier files: composite parts, surfaces and parts of several bodies (test them, keep their colours)

**Who:** worker · **Status:** done (16 Dec, 0.2.593) · **Branch:** `claude/wonderful-wright-hy3h4q`
**Started by:** lead, 16 Dec 2026 (owner 13:09) · **Model:** Opus · effort High
**Area:** `importer/step_reader.py` (colours, orientation), a new maker in `tools/` with small invented test files in `tests/data`, tests, the guide's import chapter, one PC check line.
**Not:** splitting a part into its bodies (its own task when the owner says yes), weld splitting (0323), mesh import (0117).
**Waits for:** nothing

## The owner's words (16 Dec 2026)

> "Has composite parts been tested in the app? like a step model rechieved from a supplier that is a composite?"

Answer given: no. Correct import of painted and bare parts is very important to him (25 Nov).

## What the lead found (0.2.592, `step_reader.read_step` on small invented files; the reader only, not the app)

| File, one part | Result |
| --- | --- |
| a solid · a closed shell · an open shell · six loose faces · 100 loose patches | all faces there, colour kept |
| two solids, or a solid + surfaces, one colour | all faces there, **colour lost** (the file has it, one STYLED_ITEM per body) |
| loose faces, half of them turned inside out | all there, half the triangles **still point inwards** |
| only curves, no faces | an empty part, 0 triangles, no message seen |

- **Why the colour goes:** `_face_colors` returns the bodies' colours as (body, colour), but `_face_colour_list` compares each only with single faces (`IsSame(face)`), so a body's
  colour never reaches its faces. **Known and worked round since long** in our own models: CLAUDE.md "A STEP part whose shape is several solids … without its colour",
  `demo_model/geom.py`, `tools/make_test_*.py`. No real user file has that help.
- Where it may hurt besides colour, not tried: section cuts (an open shell shows its inside in the cap colour, 0086), clash check, "Leave out parts hidden inside others",
  finding round faces for a joint, shading over patch edges, the 3D page, a model update.

## Do

1. **Test files**, written the way CAD programs do (read what Inventor, Fusion, SolidWorks and Creo write for these; name the source): a composite of surfaces · a multi-body part
   with a colour per body · bodies with one colour · a solid with a painted face beside a second body · surfaces mixed with solids · one whole small machine as ONE part ·
   loose patches of which some are inside out · a part with only curves. All invented.
2. **Colours:** a body's colour goes to its faces; a face's own colour wins over its body's, a body's over the part's. Works with the import settings popup (painted / bare / partly painted),
   with the material colours, with instances and helper processes. A part with one colour on all its bodies counts as **one** coloured part.
3. **Inside out:** where connected patches point different ways, turn them one way; a single open sheet stays as it is. Never change a part that is right today.
4. **A part without faces:** say in plain words what was left out and how many.
5. **Try each file in the real app** through the list above ("where it may hurt"). Fix what is small; write the rest down for the lead, with a picture each.
6. Every STEP model in `tests/data` must come out as before, except for colours that were lost. Import time of the Heavy and Stress models: no slower than 2 %.
7. The cache version goes up, so old imports are read again; **a saved project keeps its look** until the user updates the model (the owner's rule).
8. Put CLAUDE.md's and the guide's lines right.

**For the next task, in the report:** how often the bodies of one part could be split into parts of their own, what that costs on a big file, and where the button would sit
(at import, and on a part already in the project).

## Owner's check

A short list for his PC: import one supplier file that he may use, answer "are the colours there, is anything missing, black or see-through?" He tells it in words; the file and its name stay with him.

## Done when

- [x] the test files import with the right colours, proved by tests that failed before
- [x] no model of ours changed but for lost colours; import times measured, machine named
- [x] the list under 5 tried in the real app, with pictures
- [x] guide, CLAUDE.md, CHANGELOG; merged after a green run

---

## Report (filled in by the chat that did the task)

**What changed** (`importer/step_reader.py`, cache version 11 → 12):
- **A body's colour reaches its faces** (`_face_colours_of`): face colour > shell > solid > the part's own colour, each
  face by its rank. A part whose faces all got one colour from its bodies is one coloured part (Inventor writes the
  colour on every body); several colours keep a palette, and the part's own (group) colour is the one covering the
  most area. An occurrence colour in the assembly still wins over everything. The import window's quick scan
  (`step_meta.scan`) does the same, so Import settings counts body colours too.
- **Inside-out loose patches turned** (`_open_sides`, `_turn_faces`): only faces outside any solid are looked at (one
  `TopExp_Explorer(…, FACE, SOLID)` – a part of solids costs one call). Faces that meet along an edge (matched by the
  points at ⅓ and ⅔ of the edge, rounded to 0.01 mm, so patches with their own copies of the edges count) must run it
  opposite ways; a closed set is turned outwards (signed volume), an open sheet the way most of its area points.
  Only triangles and normals of the faces that were the odd ones out are flipped.
- **A part of only lines or points is left out** before meshing, with a reason `no_faces`: the report says "1 part with
  only lines or points, no faces (nothing to show)"; a file of nothing else stops with a sentence. A model update's
  title says "… without faces left out" (it said "left out by the import settings" – found in the tries).
- New maker `tools/make_test_composite.py` → `test_composite.step` (tests/data + fresing_render/data): every case of
  the brief, invented; its docstring names the sources (SolidWorks / Creo / Siemens / Inventor export documentation).
- Tests: `tests/test_import_composite.py` (13; on `main`'s reader 12 fail), PC check line `import.composite`
  (Full; passed locally, 10 s), guide (060-import: the paragraph "Supplier files", the report reason), SEARCH-WORDS,
  CLAUDE.md §8 (two bullets), `changes/0759.md`.

**Every STEP of ours, `main` against this branch** (all 71 files in tests/data, draft + normal, the reader alone):
the same triangles, points, faces and palettes everywhere. Colours changed only where they had been lost: the
linkage models' bracket, lug, cylinder tube and rod end (no colour → their body colour), the Creo weldment's WELD_2
and the Inventor weldments' Welds (no colour → their grey).

**Import time** (web machine, 4 cores, normal quality, default helpers, 3 rounds each, the reader alone):
Heavy (600 unique / 2,992 placed) `main` 12.90 / 12.96 / 13.44 s, 0759 12.98 / 13.15 / 13.06 s (best +0.6 %);
Stress topside (1,995 unique, 206 MB) `main` 62.70 / 63.33 / 63.74 s, 0759 64.01 / 64.32 / 64.94 s (best +2.1 %,
median +1.6 %). The new steps themselves, timed inside one run of Stress: `_open_sides` 0.02 s, `_faceless` 0.01 s,
`_face_colours_of` < 0.01 s – 0.05 % of the import; the rest of the gap is run-to-run noise on this machine (the same
reader swung 0.7 s between rounds).

**Tried in the app** (`tasks/0759/try_composite.py`, bpy module, CPU, pictures in `tasks/img/`):
| Where it may hurt | What happened |
| --- | --- |
| Colours, overview | every body in its colour (`0759_after.jpg`); a project made before this task keeps its old look on opening (`0759_before_update.jpg`: the two-body parts all one colour, the machine all red) |
| Model update | Update to the same file: 10 parts kept, the four parts with several bodies get their colours, 1 without faces left out |
| Section cuts | solids are capped right; **an open surface shows its inside in the cap colour** (the hood, `0759_cuts.jpg` left – known since 0086, `section.py` says so). For the lead: a cap only where the cut closes a solid, or a "no cap" for open parts |
| Clash check | the patch box keyed through the solid block: 1 row, 20.0 mm – the inside test works on turned patches |
| Leave out parts hidden inside others | 8 parts kept, nothing taken wrongly |
| Round faces for a joint | the machine's motor and bolts: 35 axes, the hood's patches 7 – read from the bodies' faces as before |
| Shading over patch edges | the hood's 12 patches look smooth at draft (`0759_after.jpg`); each patch is its own CAD face, so a hard line at a patch edge is the CAD's own |
| Web 3D page | 10 parts, 1,118 triangles, no error |

**For the next task (0760, splitting a part into its bodies):**
- How often: in our 71 test files 16 of 1,040 parts have several bodies (54 bodies) – the linkage models (4), the
  Creo / Inventor weldments, the loads model, the new test file; Heavy and Stress none. Supplier files are where they
  live (a whole machine saved as one part).
- Cost: finding them is one solid count per unique part – 56 ms on Stress's 1,995 parts (its read takes 40 s). Expected, not measured: a
  split part would be meshed as now (meshes are made per face, the faces then shared out by body); what costs is the extra Blender objects (~1.7 s per 25k objects for a relations change, CLAUDE.md §8) – a few hundred
  bodies cost nothing noticeable.
- Where the button sits: at import in the **Import settings** window (task 0342), a tick "Split parts of several
  bodies into parts of their own" beside the leave-out choices, with the count from the quick scan ("4 parts have
  several bodies"); on a part already in the project in the **right-click menu** (`context_menu.py`, "Split into its
  bodies") and on its row in 2 Structure – it then needs a model update of that part only (the cache keeps the faces).

**Runs:** 2 – the branch's `[full run]` (49810632592, 157 jobs, 13.8 min) green the first time, the catch-up after the
claim (49813824695, 36 jobs, 6.8 min) green; merged as 0.2.593. **Subagents:** none (the change is in one file; the tries ran here).
**Left open:** the open-surface cap colour in a section cut (above); a part whose loose patches touch only at a
corner, not along an edge, stays as the CAD wrote it.

**Owner's check (on your PC, after the update):**
1. Fresing > Import STEP…, pick a supplier file you may use (one with parts made of several bodies or surfaces).
2. In the Import settings window, look at the colour list: each body colour should be there.
3. Click Import. Look at the model: are the colours there, is anything missing, black or see-through?
4. If the report says "parts with only lines or points … left out": those parts had no faces in the file.
Tell me in words what you saw; the file and its name stay with you.

