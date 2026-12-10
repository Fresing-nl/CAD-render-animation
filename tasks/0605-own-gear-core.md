# 0605 – Your own lifting gear O1: the core (finder, checks, item format)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** `claude/nifty-gates-ratmxy` (the web session's branch)
**Started by:** lead, 10 Dec 2026 (study 0505 picked 21:46 – picks table at the top of
`tasks/0505-study-own-lifting-gear.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/lifting_own.py`; `core/lifting_gear.py` and `core/lifting_library.py`
(additive); new `tests/test_lifting_own.py` + an independent test file; new `tools/make_test_gear.py` →
`tests/data/test_gear_*.step` + the `fresing_render/data/` copies. Pure Python, no Blender.
**Not:** any window, button, marker or `props.py` (0606); the rigging's drawing and the set graph's lookup (0607); the
importer (0608 reads the real hole size).
**Running beside it (10 Dec 21:5x):** **0602** (slings round a part, core) also **adds** to `core/lifting_gear.py`
(web slings) – both only add; keep your additions in their own block, whoever merges second merges `main`. 0603 works in
`core/lifting_shapes.py` (not yours). 0585c adds one line per operator class (not your files).

## Goal

The app can take a user's own spreader, lifting frame, yoke or special tool from a model: find where it hangs and where
loads hang from it, check it in plain words and keep it as an item – the core under the "Make lifting gear" window.

## Background

- Read the report of `tasks/0505-study-own-lifting-gear.md` in full (sections 1–4, Open points, Build tasks) and the
  prototype `tasks/0505/` (`proto_gear.py`: `propose`, `guess_kind`, `checks`; `numbers.json`). The prototype is the design.
- **Owner's picks (10 Dec 21:46):** `0505 pick: 1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate` – yours: 2 (points proposed and ticked), 4 (four kinds: spreader / lifting
  beam, lifting frame, yoke, special tool), 5 (mass from the model, a typed plate mass wins and is marked "from the plate").
- **Owner's note:** "the default of pick 3 can be changed in Settings; window must fit a 1080p screen (steps fold); WLL per hole position and a top sling angle limit for adjustable spreaders; read the real hole size so the shackle fit is checked, soon after; my check = one of my own gear models on my PC". For this task that means:
  1. **A WLL per hole position and a top sling angle limit** (adjustable spreaders – new, not in the study): an item
     may carry several **positions** (which bottom points are used together, e.g. a beam's hole pairs at 2 / 3 / 4 m,
     each with its own WLL) and **the smallest allowed angle of the top slings to the level** (or the largest to the
     plumb – read at the source how makers' plates state it and use that; say where you read it). One position and no
     limit = today's simple item. Checks in plain words: the position in use decides the WLL; top slings flatter than
     the limit = red. Never a guessed number: empty until typed. Additive 1.1 fields beside `top_spare` /
     `bottom_wll`; an older app reads the item's one WLL (the lowest of its positions – say so in the report).
  2. **The real hole size** comes with 0608 (importer). Carry an optional bore per point now (empty until 0608 fills
     it) and write the check's words ("the Ø… shackle pin does not fit the Ø… hole") behind it, tested with a typed bore.
  3. **Names will not help on real gear** (the lead's remark on the page: the three test models are tidily named).
     `make_test_gear.py` therefore also makes **badly named and awkward** items: a frame welded as one part with CAD
     default names ("Part1", "Body3"), eyes that are holes in a plate with no own part, a beam with six hole positions,
     a hollow section modelled solid, a hook named in none of the listed words. Report found / missed / wrong per
     model – honestly; a miss must end as a grey row or one click, never a wrong ticked point.
- The study's gaps for later tasks (boxes instead of the model, built-ins only in the set graph) are 0607's.

## Do

1. `core/lifting_own.py` from the prototype made proper: the finder, the kind guess, the checks of section 2 (each
   with its words and level), the item data, the project-copy format of section 3 ("Use once") – as plain data, the
   Blender side writes it in 0606.
2. `core/lifting_gear.py`: kind `lifting_tool` with `rigging.tool`; `core/lifting_library.py`: format 1.1 (only
   additions: `top_spare`, `bottom_wll`, positions, the sling-angle limit, `mass_from`, `revision`); a 1.0 item reads
   unchanged, a 1.1 item read by today's code stays usable (test both ways).
3. The hand-over for 0606 / 0607 as `tasks/0605/OWN-GEAR-API.md` on `main` early (`[skip ci]`): the calls and the data
   they return.
4. Speed: the study's numbers again on the stress-sized case (finding points ≤ 0.002 s on the test models) – only the
   item's own parts are read (owner's rule, 1 Dec).

## Done when

- [ ] the study's three models + the awkward ones: the table found / missed / wrong in the report; no wrong ticked point
- [ ] every check's words tested; red refuses, amber says; positions and the sling-angle limit tested; never "safe"
- [ ] library 1.0 ↔ 1.1 both ways; compat fields recorded if a saved project field is new
- [ ] `OWN-GEAR-API.md` on `main`; an independent test file by a helper that did not write the code
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0606 "after 0605" lifted

## Not in this task

The window, Settings, the guide, the tour (0606). Upending tools and clamps with seats (later, after tandem lifts).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
