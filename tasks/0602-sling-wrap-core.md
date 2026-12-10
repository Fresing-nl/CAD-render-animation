# 0602 – Slings round a part W1: the core (wrap, hitch, ratings, texts)

**Who:** worker · **Status:** running · **Branch:** `claude/zealous-johnson-43b9p2`
**Started by:** lead, 10 Dec 2026 (study 0504 picked 21:40 – picks table at the top of
`tasks/0504-study-slings-round-a-part.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/lifting_wrap.py`; `core/lifting_set.py`, `core/lifting_gear.py`
(additive); new `tests/test_lifting_wrap.py`; `tests/test_lifting_set.py`. Pure Python, no Blender.
**Not:** `core/lifting_shapes.py` and every look (0603, runs beside you); anything in `blender/` (0604);
`core/lifting_hang.py` (the solver stays – a wrap end hands it legs as a lift point does).
**Running beside it (10 Dec 21:5x):** 0548 (fold "× 4", merging as 0.2.450 – the gear canvas, not your files); 0585c adds one class attribute line to every operator class – whoever merges second merges `main`; 0583d works in the CI files. **0603** runs beside you on `core/lifting_shapes.py` – no shared file. **0605** (own lifting gear, core) also
**adds** to `core/lifting_gear.py` beside you: keep your additions in their own block, whoever merges second merges `main`.

## Goal

A sling set's leg can end **round a part**: choke, basket or double wrap, with a round sling, a flat web sling (new) or a
chain. The core works out where the sling lies, the angles, the rating and the warnings – nothing is drawn yet.

## Background

- Read the report of `tasks/0504-study-slings-round-a-part.md` in full (sections 1–4, "The build tasks", "Open points")
  and the prototype `tasks/0504/` (`wrap.py`, `rig.py`, its 8 tests, `measure.py`). The prototype's method is the design:
  the slice of **that part only** round the clicked spot, the hull grown by the sling's loaded thickness, the choke
  point from the balance of three pulls (120° without friction), 2–3 rounds with the hang, a choke keeps its first place.
- **Owner's picks (10 Dec 21:40):** 1 end-node · 2 click-square · 3 button · 4 red-only · 5 tick-pads – read what each
  means on the page (`tasks/0504_page/index.html`) and in the report; picks 4 and 5 are yours (which problems are red,
  the ticked edge pads turning the amber line green).
- **Owner's note (same line): "slings must look real – endless round sling as a doubled loop, one end through the other
  at a choke, flattened on the part, web sling as a wide band with sewn eyes, fabric look".** The look is 0603's, but
  the core must carry what it needs (next section) and must reckon with the real shape: an endless round sling lies on
  the part as **two strands side by side, flattened** – its lay width and loaded thickness feed the hull's growth and
  the sharp-edge check (the prototype used one round tube).

## Do

1. `core/lifting_wrap.py` from the prototype, made proper (names, errors as texts, no prints). The end kind "round a
   part" in `lifting_set.py` (part, spot, plane turn, hitch, wraps, choke place, pads – the report's field list; new
   saved fields → `python3 tools/compat_fields.py --record`). Web slings (EN 1492-1) in `lifting_gear.py`, additive.
2. **The hand-over to 0603 and 0604 – fix it first, push it to `main` early** as `tasks/0602/WRAP-PATH.md` (`[skip ci]`)
   so 0603 builds against it: one plain result per wrap – the centre line as points, **the part's outward normal at each
   point on the part** (so a band or a flattened sling can lie flat on it), which stretch lies on the part and which
   runs free, the hitch, the number of wraps, the choke point and **which end passes through which** (an endless sling:
   one bight through the other; a web sling: the band through its own eye; a chain: the hook back on the chain), the
   sling's kind, lay width and loaded thickness, both ends' targets (hook, shackle, spreader hook). 0603 never imports
   your module in its tests – it reads this shape.
3. Sizes read **at the source** before they become numbers (say where each was read; a number not found at its source
   stays a named planning constant with a line in the report): a round sling's flat lay width and loaded thickness per
   WLL (the open point "half its drawn diameter"), the double-wrap rating (the unchecked "1.6 ×" – never quoted until
   read), "parallel" basket legs (5°), friction 0.25 / 0.15. Invented sizes in public ranges, no maker's catalogue copied.
4. Ratings and texts: the hitch's mode factor and the choke-angle share in `numbers` / `rate`; every problem text of the
   report's section 3; pick 4's reds; pick 5's pads. Never the word "safe".
5. Speed: keep the study's numbers (wrap 7–15 ms a sling, hang 15–140 ms a load on the test machine) – measure again
   and say where; only the clicked part is sliced, never the model (owner's rule, 1 Dec).

## Done when

- [ ] `WRAP-PATH.md` on `main` before the rest; 0603's lead line in TASKS.md says so
- [ ] the hand cases of the study's table pass (120° choke, tangents, capstan hold / slide, corners round / sharp /
      chamfer, the section only round the spot, a bend's axis, forces add up, a doubled round sling's lay width in the
      edge check), each check's text tested
- [ ] sources named for every size and factor, or the constant named as a planning number
- [ ] compat fields recorded; function entry / tour untouched (0604's)
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0604's and 0505 O1's
      "after 0602" lifted

## Not in this task

Drawing, materials, the gear window, the click, the guide (0603 / 0604). A leaning or snugged-down choke's twist: carry
the lean angle in the result; drawing it is 0603's.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
