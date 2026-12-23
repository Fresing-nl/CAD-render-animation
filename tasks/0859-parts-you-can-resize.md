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

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/nice-babbage-pc4qre`
**Area:** new `core/parts/` (`__init__.py`, `shapes.py`, `rolling.py`), new `blender/parts.py`, one hook in `reimport.py`, `fields.json`, tests, `tasks/0859/PARTS-API.md`. **Not:** panels and the Assets window (b)

1. **A kind is one small file:** how it reads what is typed, its settings with real sizes, its arrows, its joints, its shape. c – h each add one file and run side by side, so this contract must hold without touching a shared file.
2. Five basic shapes → a mesh with round faces the app knows as round (joints, dimensions and paths work on them) and → STEP.
3. **Only the choices are saved;** the shape is made from them. A part placed today keeps its shape when a kind is improved, until the user takes the new one.
4. Make, change, attach to a part, copy, copy with joints, undo, model update of the machine beside it, hide, X-ray, looks, clash check, 3D page. A change in a project of 25,000 parts takes at most 0.4 s.
5. The prototype's four kinds made good: beam, pipe, bolt, gear (gears under 17 teeth right, not cut away; one tooth copied).
6. **Sizes from a source, never from memory:** each table names it (`SOURCES.md` lists what is still from memory).

**An independent tester** writes a fifth kind from the note alone, and tries sizes of 0, negative, huge, with a comma, in inches.
**Done when:** the fifth kind needed no change in a shared file · STEP out and in again gives the same sizes.
