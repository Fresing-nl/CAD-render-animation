# 0759 – Supplier files: composite parts, surfaces and parts of several bodies (test them, keep their colours)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0759-import-composite` or the session's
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

- [ ] the test files import with the right colours, proved by tests that failed before
- [ ] no model of ours changed but for lost colours; import times measured, machine named
- [ ] the list under 5 tried in the real app, with pictures
- [ ] guide, CLAUDE.md, CHANGELOG; merged after a green run

---

## Report (filled in by the chat that did the task)
