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

**Chat / date:** Claude Code on the web, 10–11 Dec 2026, branch `claude/admiring-mendel-ni364e`. Version **0.2.457**.

**What changed:**

- New `fresing_render/core/workshop.py` (pure Python; NumPy only in `Part.arrays()`): a workshop is ONE settings dict
  (`to_data` / `from_data`, `FORMAT = 1`, unknown keys kept). Corners + walls as a graph, rooms = its closed faces
  (`sync_rooms`), mitred corners with filled middles where three or more walls meet, curved walls (built as straight
  pieces), a shared wall as high as the higher room, the wall's top following the roofs on both its sides (gables),
  flat / pitched / mono roofs and yards, roof lights, parapets with copings, floors, six kinds of opening with frames
  and still leaves, columns, lamps, gutters. `parts(ws, detail="simple" | "full", only=)` → `Part` (per face: points,
  UVs in metres, one of 22 surface kinds, a material choice; `arrays()` for `foreach_set`), `changes()` = the parts a
  change touches, `check()` = 26 kinds of problem as plain sentences with the numbers left to the window's units.
- New `fresing_render/core/workshop_trace.py`: walls from a plan layer (`walls_from_layer`), `Snapper` (corner, end,
  crossing, middle, right angle, on a wall / line), `centre_points` (the clicked line is the wall's inside / centre /
  outside), `lines_of` (a workshop back as plan lines).
- Tests: `tests/test_workshop.py` (95), `tests/test_workshop_trace.py` (28), and
  `tests/test_workshop_independent.py` (157) **written by a helper that did not write the code**; the study's plan as
  plan lines in `tests/data/workshop/plan_lines.json` (invented, from study 0571).
- `tasks/0618/WORKSHOP-API.md` – the hand-over note, on `main` since the first working code and updated after each
  round of the independent test. `CLAUDE.md` section 3: the two modules.
- **Curved walls:** built (a wall's `bulge`, as in DXF). **An opening in a curved wall is refused in words**
  (`curved_opening`); curved walls are not read from a plan as curves (they come out as short straight walls).
- Nothing to see in the app yet: no panel, no function-list entry, no tour stop, no PC-check line (they come with 0620).

**Tested and measured** (4-core web machine, Python 3.13, no Blender needed):

- Study 0571's two-room workshop comes out as there: rooms of 572 and 308 m², the shared wall 9 m, a filled corner at
  B and E, the shop's parapet 0.5 m, 15 openings. A 3 × 4 m shed and a 120 × 40 m hall build with the sizes that go
  with their height.
- **Speed** (target 0.05 s for a corner on the two-room workshop): two rooms – full 4.1 ms, simple 1.5 ms, **a corner
  moved 4.4 ms** (27 of 39 parts rebuilt); twelve rooms with 62 openings – full 18 ms, a corner 10 ms; the 120 × 40 m
  hall – full 6.4 ms. Walls from the study's plan layer (126 lines): 2.6 ms; the plan 40 times (26,960 lines) under
  the test's 5 s box; a snap in a 27,000-line plan under 20 ms.
- **Walls from a layer on the study's plan: 7 of 7 walls, all 7 door gaps, no gap at the two T-joints**; 62 of the
  layer's 126 lines left out (jambs and the like). The same with the plan turned and moved (7 placings), and with
  every line cut at random into pieces (480 trials on three plans at four angles: all the same walls).
- Every check's sentence has a test with its exact words. 4,500 random workshops (my own fuzz, not in the repository)
  build with no exception and no bad face.
- **GitHub:** 2 lane runs while building (green), ONE `[full run]` (run 48678840737, green, 61 jobs, 32 min from start
  to end – most of it waiting for runners), then after the claim (0.2.457; the merge slot was held by four other tasks in turn, 100 minutes of waiting)
  the merge of `main` ran as a second **full** run, not a catch-up, because `main` had brought shared files (run
  48697120996, 21 min): one job red on another lane's time box (`test_lifting_path_app.py::
  test_drag_is_no_slower_with_the_plan`, 0.454 ms against a limit of 0.450 ms on a busy runner), green after
  re-running only that job. Then `main` moved by documents only: merged once more and fast-forwarded.

**Subagents:** one – the independent tester (general-purpose, the session's model), two rounds. It wrote
`tests/test_workshop_independent.py` from the brief and the hand-over note and was told to break the code.
Round 1: **16 faults + 5 doubtful points** while all 99 of my own tests passed – gables and mixed roofs that left
walls open, a flat roof with no parapet beside a yard, lamps by the million from a typing slip, braces in a name
breaking a sentence, `from_data` crashing on garbage, five walls at one corner, the editing helpers accepting NaN,
and in the plan tracing: four walls at one crossing, a building a little out of square (corners 37 mm off), a door
0.45 m from a corner lost, a 6.0 m gate found or not by the plan's angle, a recess and an alley read as doors.
Round 2 on the fixes: **5 more** – a face drawn as several short lines lost a wall (the most serious for real DXF
plans), a tall room inside a lower hall, a hole at a very sharp corner between a low and a high wall, lists and ids
set from code. All 21 are fixed, each with the tester's failing test now passing; I re-did the wall builder's top
(a height field over both rooms' roofs) and the tracing's pairing step (direction clusters in two passes, faces
joined before pairing, corner / jamb rule for gaps). Decisions I made on its doubtful points are in the hand-over
note (a wall ending inside a room is built as a wall in that room; a room in a yard is a building outdoors; the lining
goes up through the roof's thickness).

**Open points / follow-up tasks:**

- **A door right in a corner**, with no piece of wall between the door and the wall it meets: the traced wall stops at
  the door's far jamb, so the room is not closed – that wall has to be drawn by hand (said in the hand-over note; every
  door with at least 0.1 m of wall to the corner traces right). For 0620 to mention in the tab, or a small follow-up.
- A room inside a hall that is **higher than the hall's roof** is refused in words (`inside_height`), not built (the
  hall's roof would need a hole round it). A follow-up if the owner wants a tower through a roof.
- Not tried by the tester for lack of time: hand-drawn plans 0.3–0.9° out of parallel beyond my own two cases, and a
  deeper garbage sweep of `from_data`.
- With a stopping problem (a curved wall crossing another) `parts(problems=[])` still hands out what it can; 0620's
  tab should show the problem, not trust those parts.
- Openings in a curved wall; curved walls read from a plan as curves (`bulge`): not in this task.
- The progress note `claude/render-app-progress.md` cannot be reached from this session: the lead adds the entry.
- TASKS.md: 0620 and 0621 no longer wait for 0618 (0620 still waits for 0619).
