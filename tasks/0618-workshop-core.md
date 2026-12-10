# 0618 – Surroundings W1a: the workshop core (walls, rooms, roofs, openings – pure Python)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** the web session's branch
**Started by:** lead, 10 Dec 2026 (study 0571 picked 22:22 – picks table at the top of
`tasks/0571-study-surroundings-maker-round-2.md`) · **Model:** Opus · effort High
**Area (only these):** new `fresing_render/core/workshop.py`, new `fresing_render/core/workshop_trace.py`, new
`tests/test_workshop.py`, `tests/test_workshop_trace.py` + an independent test file. Pure Python, no Blender.
**Not:** reading a DXF / PDF / picture and the two-click scale (**0619** owns `core/dxf_read.py` and `core/plan.py`);
any window, tool or object in Blender (0619 / 0620); doors that open (0622); mezzanine, stairs, saw-tooth roof,
trusses, walkways (0624); the crane (0617); materials and looks (0621).
**Running beside it (10 Dec 22:3x):** **0619** (the maker window + the plan) and **0617** (the crane) – no shared file.
**The line format between you and 0619 is fixed here:** a plan's lines reach you as the prototype's
`tasks/0571/proto/dxf_read.py` gives them (segments in metres with their layer name; arcs as the prototype hands them
on). Neither task changes that shape without writing it in its hand-over note first.

## Goal

The geometry under the Workshop tab: from corners, walls, rooms and openings as plain data, the app gets the parts of a
workshop building – fast enough to redraw while the user drags a corner.

## Background

- Read study 0571's report §2.2–2.4, §2.6 (markings wait), §2.8–2.9, §3 and the prototype `tasks/0571/proto/`
  (`workshop.py` ~730 lines, `plan_trace.py`, `layout.py`). The prototype is the design; its numbers are your first
  tests (moving a corner: 41 of 44 parts in 0.026–0.038 s of geometry; a door: 4 parts).
- **Owner's picks (10 Dec 22:22):** `window=one`, `first=W1`, `doors=W2` (in W1 an opening is a hole with a frame and
  a still leaf), `mezz=W4`, `halls=yes` (today's four halls will be presets – 0625 – so the data must be able to
  describe them).
- **Owner's note:** "must look real – wall and roof materials (roofing, brick, metal cladding) …; saved workshops and
  outdoor areas also in Add model from project; study the generator (shed to drydock, simplified / detailed, always
  editable in the tab) …". For this task that means:
  1. **Every face knows what it is.** Each part comes with a **surface kind per face** (outer wall, inner wall,
     plinth, roof outside, roof inside, roof light, floor, door / window frame, glass, column, lamp body, lamp glow) and
     **UVs in metres** along the wall and up it, so 0621 can put profiled cladding, brick and roofing on without
     touching the geometry. Per wall and per roof a **material choice** in the data (a name, empty = the default).
  2. **A workshop is settings, complete and small:** one plain dict (nodes, walls, rooms, openings, columns, lamps;
     room for mezzanine, cranes, doors-that-open, a plan file – filled by later tasks) with `to_data` / `from_data`
     and a format number. A saved workshop, a preset, a generated one (study 0635) and the project all hold **this**
     and nothing else – that is what keeps a generated workshop editable in the tab.
  3. **Two detail levels** asked for by the generator note: `parts(..., detail="simple" | "full")` – simple = the
     shell only (walls, roof, floor, openings as holes), full = frames, columns, lamps, plinth, gutters and trims.
- The study's open points that are yours: **arcs and curved walls** (straight only in the prototype – build walls
  along an arc, or refuse in words and say so in the report), the rule "openings on one wall must not overlap" (refuse
  with a sentence), a corner where three walls meet, a shared wall takes the higher room's height.
- Real sizes (0258): door and window sizes, plinth, parapet, column sections from a small table; a 3 × 4 m shed and a
  120 × 40 m hall must both come out right (the generator's "small shed to large" – test both ends).
- Numbers are stored in metres; nothing here formats a number (the window does, through `core/units.py`).

## Do

1. `core/workshop.py` from the prototype made proper: the wall graph, mitred corners, wall pieces round openings,
   rooms as the closed faces of the graph, roofs flat (parapet) and pitched (angle, ridge direction, roof lights,
   gutters), floors, columns on a grid, lamps in rows, openings (personnel door, double door, roller / sectional door
   as a still leaf, window, gate), **surface kinds + UVs**, `parts_of_node` / "which parts change" for a change of one
   corner, wall, room or opening.
2. `core/workshop_trace.py`: snaps (line ends, middles, along a line, other walls, right angles), **walls from a layer**
   (pairs of parallel lines 0.08–0.6 m apart → walls on the centre line, gaps → openings, the false gaps at T-joints
   dropped), a wall's side (inside / centre / outside of the clicked line).
3. Checks in plain words (what the window will show): a room not closed, a wall too short, openings that overlap or
   leave the wall, a roof angle out of range – each a sentence, none a traceback.
4. Speed on the web machine (say so): a 2-room workshop, a 12-room one and a 120 × 40 m hall – full build and a
   one-corner change; the target is the prototype's (≤ 0.05 s of geometry for a corner on the 2-room one).
5. **The hand-over `tasks/0618/WORKSHOP-API.md` on `main` early** (`[skip ci]`): the settings dict, the calls, the
   surface kinds, the checks' words – 0620, 0621, 0622, 0624, 0625 and study 0635 are briefed from it.

## Done when

- [ ] the prototype's workshop reproduced; shed and big hall; curved walls built or refused in words
- [ ] surface kinds + UVs in metres on every face; the two detail levels; `to_data` / `from_data` both ways
- [ ] walls from a layer on the study's plan: 7 of 7 walls, every door gap, no false gap
- [ ] every check's sentence tested; `WORKSHOP-API.md` on `main`; an independent test file by a helper that did not
      write the code
- [ ] tests green on GitHub, merged with a version (CLAUDE.md 7), report filled in; TASKS.md: 0620 / 0621 "after 0618"
      lifted

## Not in this task

Anything the user sees. The first visible build is 0620.

---

## Design (worker, 10 Dec 2026)

- **Files and owners.** The worker writes `core/workshop.py`, `core/workshop_trace.py`, `tests/test_workshop.py`,
  `tests/test_workshop_trace.py` and the fixture `tests/data/workshop/plan_lines.json` (the study plan's lines).
  One helper that did not write the code writes `tests/test_workshop_independent.py` from the hand-over note only
  and tries to break the code; its findings go back to the worker.
- **Interfaces:** `tasks/0618/WORKSHOP-API.md` (on `main` since 10 Dec) – the settings dict, `parts` / `part_names` /
  `changes`, `Part` (per-face points, UVs in metres, kind, material choice; `arrays()`), `check` → `Problem`, the
  trace calls, the line format.
- **Decisions.** Curved walls are built (a `bulge` per wall → straight pieces); an opening in a curved wall is refused
  in words; a plan's arcs are not turned into curved walls. Openings on one wall may sit above each other, holes that
  overlap are refused. A gable is part of its wall (no second mesh on a shared wall). Roofs: flat, pitched, mono, open.
  A room inside a room works. Roof steel, mezzanine, markings wait for 0624; looks for 0621 (a plain colour per kind).

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
