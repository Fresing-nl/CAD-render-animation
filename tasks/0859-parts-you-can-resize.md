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

---

# 0859b – In the app (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** new `blender/ops_parts.py`, new `ui_parts.py`, `core/places.py`, the Assets window's source (`libraries.register_source`), functions, tour, PC check, guide. **Not:** `core/parts/` (c – h add to it beside you), `blender/parts.py` beyond a fault found

`tasks/0859/PARTS-API.md` part 2.
1. **A tab Parts in the Assets window** with a picture per kind, by set, with search in three languages (`words`). Kinds are found by themselves: one that lands tomorrow shows up. Pictures are made from the shapes, kept, and made again when a kind's `version` changes.
2. **Add a part…** in 2 Structure: pick, then it hangs on the mouse. On a face, on a shaft or in a hole (it takes the size of the hole), along a drawn line. R turns, Esc stops, one undo step.
3. **Its box** when it is selected: one text field ("DN 200", "400 x 100", "M16 x 60"), its settings under it, notes on a row that is always there, **Make it anyway**, **Take the new shape**. A half-typed size is not drawn: it waits for Enter or a short pause.
4. **Green arrows** in the view for the sizes; a light outline while pulling, the change at the release.
5. **Make it turn** in one click, fixed to what it was put on; **Let go**.
6. Client view: not there. Look, groups, joints, clash check and 3D page as any part.
7. 25,000 parts: a size at most 0.4 s, putting one down says what it takes (1.6 – 2.5 s) with the hand symbol, not a frozen window.

**Done when:** the five kinds put on the test crane by clicks in a real-app test: a wheel on a shaft that turns, a pipe along a line, a bolt in a hole · one green `[full run]`, `changes/0859b.md`, report, queued.

## Report (0859b, 24 Dec 2026)

**What there is now.** 2 Structure > **Parts library**: **Add a part…** opens the Assets window on its new tab **Parts** (17 kinds today, a picture each,
found by themselves; search in English, Dutch, German). Double-click one: the window closes and the part hangs on the mouse. It goes on a
face, on a shaft (round side or flat end), in a hole (it takes the hole's size, a bolt also its length; no nut where there is no room behind a
blind hole), on the shaft of another library part, on the floor, or from point to point (**L**; a third point bends a pipe). Typing gives the
size, R turns 15°, Esc leaves nothing behind, one undo step. The selected part has its box: one text field, two lines that are always there,
Make it … anyway, Take the new shape, All sizes, Fix it to… / Let go, Make it turn, Let it push… (cylinder), remove. Green arrows in the view
with the new shape as an outline. Not in the Client view.

**Done when**
- Five kinds by clicks on the test crane: `tools/ui_test_parts.py`, 32 checks (a wheel on the boom's pin turns 40° with it, a pipe with a bend through
  three points, an M24 in the emptied Ø26 hole, a beam with a typed size, gears that turn; an arrow pulled; Ctrl+Z each time).
- `tests/test_parts_app.py`: 42 tests. Tour set "parts" (1 stop, 0 clashes to check: no film), PC-check line `structure.parts`, three function
  entries, guide section with two pictures, search words, three guide questions.

**Measured** (4-core web machine, 25,034 objects = the test crane copied, no window): a new size **0.34 – 0.37 s** (limit 0.4 s); a mouse move
with a part on it 0.7 ms (the first one 0.15 s). **Not as the brief expected:** putting one down takes **3.0 – 3.6 s** (a wheel on a shaft 5.9 s: its joint as well),
not 1.6 – 2.5 s; two thirds of it is Blender's own update for a project that got new objects. The text by the mouse says the time first and the
mouse shows Blender's wait sign; from the second part on it says what the last one took on that PC. Not measured on the owner's PC.

**Differs from the brief**
- The "hand symbol" is Blender's wait cursor + the words "Putting it in: takes about 3 s".
- The Assets window closes when a part is picked: it lies over the view the part has to go into.
- Several of the same with one pick: not made (copy, or Pattern…).
- `core/parts/` and `blender/parts.py` unchanged.

**Left open**
- A cylinder is two steps: draw it from pin to pin, then Let it push… and click the two parts.
- Only the shapes' own real sizes are arrows; a cylinder that already pushes shows none (the machine sizes it).
- 0859i (own parts) can use `asset_sources` kind "part"; a new kind needs nothing in this task's files.

**Runs on GitHub:** two `[full run]`s: the first (51654773067) was replaced while 142 of its 169 jobs still waited, because two faults were found
meanwhile (the flat end of a shaft, a cylinder that waited for a third click); the second, 51656197725, is green at the first try (32 min, runners were scarce).
**Work:** Opus · Medium, right for it. No subagent (the brief asks for none); the second AI's review follows after the merge.

---

# 0859c – Bolts, nuts, holes (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec 2026) · **Branch:** `claude/wonderful-goldberg-30fi66`
**Area:** `core/parts/fasteners.py` (yours alone; today's bolt kind stays as it is), tests. **Edit no shared file:** `tasks/0859/PARTS-API.md` part 1 is the contract; what it cannot do goes in the report

1. Hexagon bolts and screws (ISO 4014, 4017), socket head (ISO 4762), countersunk (ISO 10642), nuts (ISO 4032, lock nut), washers, studs, eye bolt for machines (not lifting gear: 0825a), levelling foot (table of a maker).
2. **Every hole of a pattern in one part:** a flange with 12 holes gets 12 bolts with nut and washers, the length worked out from what is clamped, rounded up to a real one. Give the function; 0859b's button calls it.
3. Names so that `core/fasteners.py` puts them in the right group.
4. What the tester of 0859a doubted in the bolt's sizes (`SOURCES.md`).

**Every kind:** sizes read **at the source** (named in the file's head, with the day; `tasks/0827/SOURCES.md` lists what is still doubtful) · `core.parts.check --step` clean · looks right next to a person at 1 m and at 10 m: a picture sheet of every kind small, usual and large in `tasks/0859/c/` · under 20,000 triangles at the usual size, or a light form. No button yet when 0859b is not merged: `--no-version`; else its line in the guide's list.

## Report 0859c (25 Dec 2026)

**What there is now.** Nine new kinds in the set "Fasteners", nothing of it visible in the app yet (0859b's button is not on `main`): hexagon
screw (ISO 4017 / 4014), socket head cap screw, countersunk screw, nut and lock nut, washer (plain, large), stud (two nuts, screwed in, threaded rod), eye
bolt, levelling foot, and **bolts for a hole pattern**. 0859a's bolt stays.

- **Every hole of a pattern:** one clicked hole finds the others (`same_holes`), `for_holes` makes the bolts: a flange with 12 holes of 22 mm that clamps
  48 mm gets 12 x ISO 4014 M20 x 80 with washers and nuts, 8 mm past the nut. The length is always one that is sold; if none is long enough it says so. Holes
  that lie on no circle work too. For 0859b: `tasks/0859/FASTENERS-API.md`.
- **Sizes:** all read at the source; what differs between sources and what we drew ourselves is in `tasks/0859/c/SOURCES.md`.
- **The tester's doubt (M14) was right:** 21 mm across flats, not 22. The first bolt has it now (its version is 2). Pipes and wheels are unchanged.
- **Names:** every part is sorted into the group it starts in (tested per part).
- **Pictures:** a sheet per kind in `tasks/0859/c/`, looked at.

**Differs from the brief**
- The eye bolt is DIN 444 (the flat eye a pin goes through), because DIN 580 is lifting gear (0825a). Typing "DIN 580" says so.
- 0859a's bolt was to stay as it is; only its M14 size changed.
- One line in a shared file, `core/parts/check.py`: a kind may name a saved value that nobody types (`kept`: the places of holes that lie on no
  circle). As a `Field` it failed 0859b's test "every setting has a field"; found by trying both branches together, before the train.

**Measured** (4-core web machine, 25,000 simple objects, no window): 12 bolts with nuts and washers (48 parts): another thickness or thread 0.27 – 0.29 s;
making them 1.9 s, another number of holes 1.6 s, a single screw 1.5 s (Blender's own pass over the scene, as in 0859a). Triangles: 12 x M20 11,280 with
nuts and washers; 24 x M30 studs 29,568.

**Tested:** `core.parts.check --step` clean for all ten kinds; 99 new tests, 4 of them in Blender (bolts put into a leaning flange from its own round
faces; every screw of a set turns out about its own middle). Two `[full run]`s, both green (51681424021, 51684268545): the second for the `check.py` line, found after the first. Together with 0859b's branch: 532 parts tests pass.

**Left open**
- How thick the clamped parts are is the button's to find (0859b); the function takes the number.
- The levelling feet are one maker's range (Elesa LMP, plate 40 – 80, M8 – M24), without the rubber versions. Which eye-bolt lengths exist per thread was
  in no source: the usual series is offered.
- No independent tester (the second AI's review follows after the merge).
- With the owner's OK in the chat, `www.elesa.com` and `www.westfieldfasteners.co.uk` were added to the environment's allowed hosts (still there).

**Model · effort:** Opus · Medium, right for this. No subagent wrote code; one was used to read web pages and got nothing (sites blocked then).

---

# 0859d – Steel, stairs, ladders, handrails, gratings (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (24 Dec 2026) · **Branch:** `claude/gallant-lamport-jnn63w`
**Area:** `core/parts/steel.py` (yours alone; today's beam kind stays as it is), new `core/parts/access.py`, tests. **Edit no shared file:** `tasks/0859/PARTS-API.md` part 1 is the contract; what it cannot do goes in the report

1. Angles, channels, flat bars, square and round tube beside today's beams, cut at an angle; end plates and base plates with their holes.
2. **Handrail along a line**, also on a slope and round corners: posts, knee rail, toe board (EN ISO 14122-3). **Stairs** and **ladder with cage** (EN ISO 14122-3 and -4): height typed, steps and rungs worked out inside the limits, and said when it cannot be.
3. **Grating** with its bearing bars, light from afar; **cable tray** along a line with supports and cables; **safety fence** with posts, mesh panels and a door that opens.
4. A walkway from these: grating between two beams with rails on the open sides, as one kind.

**Every kind:** sizes read **at the source** (named in the file's head, with the day; `tasks/0827/SOURCES.md` lists what is still doubtful) · `core.parts.check --step` clean · looks right next to a person at 1 m and at 10 m: a picture sheet of every kind small, usual and large in `tasks/0859/d/` · under 20,000 triangles at the usual size, or a light form. No button yet when 0859b is not merged: `--no-version`; else its line in the guide's list.

## Report (0859d, 24 Dec 2026)

**What there is now.** Fourteen new kinds, ready for the panel of 0859b (nothing to see in the app before that):

- **Steel** (`steel.py`; the beam is as it was): angle, channel, flat bar, square / rectangular tube, round tube, all but the round one cut at an
  angle; column with foot and end plate and anchors; plate with holes. "50 x 50 x 1500" is read as a length of 1,500, not a wall of 1,500.
- **Access** (`access.py`): handrail along a line (corners round, slopes up to 45°), stairs, ladder with cage, grating, walkway.
- **Routes** (`routes.py`, one file more than the brief named: one file would have been 1,085 lines): cable tray with supports and cables (also
  straight up a wall), safety fence with a door that is a joint (0 … 110°).

**The rules are worked out, and said when they do not hold.** Stairs from 300 to 15,000 mm high, every 37 mm at four slopes: each step inside the rule,
above 4 m several flights with landings. Ladders up to 10 m, a cage from 3 m; higher is refused in words. Rails: posts at most 1,500 apart on a run, a
second knee rail when a gap would pass 500. A line that crosses itself or turns too tightly for a tray or a toe board is cut off there, and said.

**Pictures:** `tasks/0859/d/` – every kind small, usual, large, and beside a person at 1 m and 10 m. **Sources:** `tasks/0859/d/SOURCES.md`.

**Measured (web machine, 4 cores).** `check --step` right for all new kinds. Triangles at the usual size: 12 (flat bar) … 11,600 (stairs); fence 10,216,
handrail 5,592, cable tray 5,572, walkway 3,300, ladder 2,444. Long gratings, walkways, trays and fences draw themselves light and say so. Twelve
sections weigh what the lists say within 2.5 %. The library's own check never bends a line: 25 random lines for each of handrail, tray and fence are
in the tests; before that was tried, 4 of 60 trays came out broken.

**Left open / to know**
- **The numbers of EN ISO 14122-3 and -4, gratings, trays, fence and flat-bar widths come from web-search summaries; the pages could not be opened
  from here** and the standards are sold. Right for a picture; hold them against the standard before something is built by them. The angle, channel
  and tube tables were opened and read.
- **Out as STEP is slow for what has many openings:** about 15 s for the walkway's floor, 48 s for a 5 m stair (four other programs running). Cause: `step.py` cuts each opening by
  itself; one face with all its holes, made solid once, should take a fraction (not tried; `step.py` is shared). "Drawn: light" is quick.
- **`step.py` stops with an error** when OpenCascade gives an empty shape back (seen with two tubes of the same thickness crossing on a slope): `_box` in
  `_melted` should sit inside the `try`. Avoided here: posts are 6 % thinner than the rail.
- **What the contract cannot do:** a round tube cut at an angle; round corners on a tube or angle with a cut end (drawn sharp there). Both need a new
  piece in `shapes.py` + `step.py`.
- A walkway is straight and level; a fence and a tray with corners are level; the cross bars of a grating are as high as its bearing bars.
- Not tried: Windows, the app's window (no button yet), undo, a model update under a part.
- No independent tester (the brief asks none): the second AI's review after the merge.

**Runs:** one full run, 51655360053 (176 jobs). One piece was red, the timing check of the real-app test `liftdrawing` (33 ms for the drawing on the
ground), which uses none of these files; only that job was run again and was green.

**Work:** Opus · Medium, right for it.

---

# 0859e – Pipes, bends, flanges, valves (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/trusting-ride-75jitb`
**Area:** `core/parts/pipes.py` (yours alone; today's pipe kind stays as it is), tests. **Edit no shared file:** `tasks/0859/PARTS-API.md` part 1 is the contract; what it cannot do goes in the report

1. **A pipe along a line with any number of bends:** cut lengths worked out, a bend that does not fit between two corners is said with the millimetres.
2. Tee, reducer (even and flat on one side), cap, loose and weld-neck flange, blind flange, gasket; two flanges face to face with their bolts.
3. Valves with a hand wheel that turns: gate, ball, butterfly (EN 558 lengths). Pipe supports and clamps.
4. What 0859a's tester doubted for this part (`SOURCES.md`): walls and most weld-neck rows were from memory.

**Every kind:** sizes read **at the source** (named in the file's head, with the day; `tasks/0827/SOURCES.md` lists what is still doubtful) · `core.parts.check --step` clean · looks right next to a person at 1 m and at 10 m: a picture sheet of every kind small, usual and large in `tasks/0859/e/` · under 20,000 triangles at the usual size, or a light form. No button yet when 0859b is not merged: `--no-version`; else its line in the guide's list.

## Report (24 Dec 2026)

**Made:** twelve new kinds in the set "Pipes", no Blender in them: `pipe_line` (`pipes.py`); tee, reducer (even, flat on one side), cap, flange (welding neck,
loose on a collar, blind), flanged joint, gasket, clamp (two halves, U-bolt), support (`fittings.py`); gate, ball and butterfly valve (`valves.py`). For 0859b / i / j:
`tasks/0859/PIPES-API.md`. Pictures: `tasks/0859/e/*.jpg`, sources: `tasks/0859/e/SOURCES.md`.

- **Pipe along a line:** up to 40 corners in any direction, also from clicked points. It says what to saw ("Pipe to cut: 796, 896, 596 mm") and where a bend does not
  fit ("Between corner 1 and 2: two bends do not fit, 115 mm too short").
- **Flanged joint:** the bolts' thread and length are worked out and said ("12 bolts M20 x 80, clamping 50 mm"); "Is there already" gives gasket, bolts and
  the other flange for a pipe that stands there.
- **Valves:** the gate valve's hand wheel turns; the ball valve's lever and its ball, the butterfly's lever (or gearbox with hand wheel, 40 : 1) and its disc turn together.
- **0859a's doubts:** its tester was right on the raised faces, the heights at DN 450 – 600 and the bend of DN 15; also wrong were the thicknesses at DN 450 – 600.
  All put right in the table, so today's `pipe` is drawn a few mm different there (its `version` is 2).

**Measured (web machine, 4 cores).** `check --step` right for all 13 kinds. Triangles at the usual size 576 (gasket) … 19,872 (flanged joint); the older `pipe` kind stays at
33,408. Every valve at every size opened and shut: no part cuts another; so do flanged joints, clamps and supports at every DN from 15 to 600. Every kind goes through
the scene and out as STEP and in again with the same sizes.

**Left open / to know**
- **Pipe walls have one source only** (`dodo`): no second table of EN walls could be opened. DN 65 has 8 holes; 4 are in use too.
- **Makers' sites were blocked** for this machine. Gasket, clamp, EN 558 lengths, the gate valve's height and four butterfly heights were seen in web search results,
  not on the page itself; hand wheels and ball valve levers are an American valve's. All named in `SOURCES.md`.
- **STEP files:** a tee's bores meet in fine steps and a flat reducer is 32 thin cones; in the app both are exact. A cut hole and a slanted cone as pieces of
  `shapes.py` + `step.py` would cure it.
- **A fault in `step.py` (0859a's, shared, not touched):** `_melted` does not catch OpenCascade's own error (`Standard_Failure`), so a hard shape stops the STEP export
  instead of trying the next way. My kinds stay clear of it at every size tried; one line cures it.
- The gate valve is drawn open only. PN 16 only. No click yet that puts a fitting on a pipe's end (0859b / i; the frame is worked out by `pipes.meet`).
- **Seen on the merged code (25 Dec):** since 0859b the new kinds show in the tab Parts by themselves, each with its picture, and are put down with a click. **A pipe along a line
  takes three clicks at most there** (one bend; `ops_parts` `three`), though `pipe_line` itself, and `parts_put.line`, take 40 points: a line for 0859i or j. The guide does not
  name the pipe set yet (0859j).
- Not tried: Windows, clicks in the real app's window. No independent tester (the brief asked for none).
- `THIRD-PARTY-NOTICES.md` has a new entry (and its copy in the app): the flange and fitting tables are CC BY 4.0 and want their maker named.

**Runs:** one full run (51654402798, 174 jobs, 37 min). One job red: the speed check of the lifting plan's drawing (`tools/ui_test_lift_drawing.py`, 27.4 and 20.2 ms against 20), which this task does
not touch. It swings with GitHub's machine (0.04 – 16 ms in three other tasks' green runs) and is already mended on `main` (d9a3ac17d, 0860g), after this branch began. Run
again alone twice: red, then green.
**The train (24 – 25 Dec):** sent back at 04:32, red on `tests/test_parts_app.py` (0859b's test asked a field for a list setting such as the line's points); mended on `main` by 0882.
`main` merged, a second full run (51803202607, 179 jobs) green after two jobs that hung in GitHub's own code fetch, before any test, were run again alone.

**Work:** Opus · Medium, right for it; the OpenCascade faults took the most time. Subagents: four tried to open makers' pages and got nothing. Queued without a version, like
the other sets (0859c, d, g, h): no What's new line names the pipe parts; the lead can add one.

---

# 0859f – Motors, bearings, gears, chains, cylinders, with their motion (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** the session's
**Area:** new `core/parts/drives.py`, new `core/parts/chains.py`, new `blender/parts_drives.py` for what needs the scene, tests. **Edit no shared file:** `tasks/0859/PARTS-API.md` part 1 is the contract; what it cannot do goes in the report

1. Electric motor (IEC 60072-1: size or kW, foot or flange), gearbox (worm and in line), bearing loose and housed, coupling, shaft with key, hydraulic cylinder (ISO 6020-2) with its ends as pins or balls.
2. **Chain with two sprockets, belt with two pulleys:** the path worked out, a whole number of links, the centre distance set right and said. They run with `core/tracks.py` / `blender/tracks.py`: use that code, no second one.
3. **Motion ready:** motor shaft → gearbox (ratio) → sprocket → chain in "Make it turn" steps that couple by themselves when one is put on the other's shaft; a cylinder becomes the app's own cylinder (`blender/cylinders.py`).
4. A rack with its gear; a bevel gear pair if the time allows, else say so.
5. Clash check: a gear pair, a chain and a bearing give 0 rows over a full turn.

**An independent tester** (a subagent that did not write it): 300 random pairs of teeth, chain and belt; nothing cuts, nothing slips.

**Every kind:** sizes read **at the source** (named in the file's head, with the day; `tasks/0827/SOURCES.md` lists what is still doubtful) · `core.parts.check --step` clean · looks right next to a person at 1 m and at 10 m: a picture sheet of every kind small, usual and large in `tasks/0859/f/` · under 20,000 triangles at the usual size, or a light form. No button yet when 0859b is not merged: `--no-version`; else its line in the guide's list.

---

## Design (0859f, 23 Dec 2026)

- `core/parts/drives.py` motor, worm and in-line gearbox, coupling, shaft, rack; `bearings.py` loose and housed; `hydraulics.py` the
  cylinder; `chains.py` chain, toothed belt, V-belts. A kind with a shaft end or a bore says so with **`ports(s)`** → `Port` (at, along,
  up, dia, length, gives, joint): a shaft in a bore = the two frames in one place. That is all putting together needs.
- `chains.py` lays its links on `core/tracks.Loop` built from the teeth, the centre distance found by halving from a whole number of
  links; so what is drawn is what `blender/tracks.py` runs. `apart` = every link a part of its own (needed to run).
- `blender/parts_drives.py`: `put` (one on the other's shaft: placed, sized, held, coupled), `run` / `stop` (a chain by `tracks.add`),
  `cylinder` (→ `blender/cylinders.py`), `change` (other settings for one that runs or is such a cylinder). Nothing new is saved.

## Report (0859f, 23 Dec 2026)

**What there is now.** Twelve kinds in the set "Drives": electric motor (frame 63 … 315 by size or kW; foot, flange, both), worm gearbox, in-line
gearbox (with a motor flange or a shaft of its own), jaw coupling, shaft with keys, rack with its gear, ball bearing, bearing in a housing
(pillow, square, oval), hydraulic cylinder (pins, balls or a flange), chain with two sprockets, toothed belt and V-belts with two pulleys.
The gear pair is 0859a's. `blender/parts_drives.py` puts them together; for the panel: **`tasks/0859/DRIVES-API.md`**. Pictures of every kind
small, usual, large and beside a person: `tasks/0859/f/`; `drive-train.jpg` is a whole train put together by `put`.

- **Put on a shaft:** placed key on key, the bore takes the shaft's size (a sprocket gets the teeth it needs, a gearbox the flange of the motor), two
  shafts get a coupling, and the turning couples by itself: one slider moves motor → gearbox → chain → second shaft. What sits on a part goes along
  when that part gets another size.
- **Chain and belts:** a whole number of links (chains: even; belts: lengths that exist), the centre distance worked out from it and said. They run by
  the app's own tracks. V-belts are drawn standing still, their pulleys turn.
- **Cylinder:** becomes the app's own cylinder between two parts of a machine, whatever pose the machine is in.

**Measured (web machine, 4 cores).** Clash check over a full turn: 0 rows for a gear pair, a chain, a toothed belt, a bearing; the rack over a tenth
of a turn too. Independent: 300 random drives, worst cut 0.053 mm (chains) and 0.012 mm (belts) – the size of the wheels' facets –, nothing can slip.
Triangles at the usual size 1,160 (shaft) … 19,516 (chain). `check --step` right for all twelve.

**The independent tester** (a subagent that did not write it) found 14 faults, 3 bad: a cylinder made in another pose than the file's was 291 mm off its
pin; a refused circle was left half done; what sat on a part stayed behind when it grew. All are repaired; its 59 checks are
`tests/test_parts_drives_independent.py`.

**Left open / to know**
- **Bevel gears: not made.** The contract's shapes have no tooth that gets smaller along its length; that needs a new piece in `shapes.py` + `step.py`.
- **A 3 mm toothed belt on a pulley of 40 teeth or more cannot run** (rarely an 8 mm one near 96): `core/tracks.py` takes three pins within 0.2 mm for a
  straight run. `D.run` says so. The cure is one line there, not mine to change: `STRAIGHT` → `min(STRAIGHT, 0.02 * p)`.
- **0859b:** use `parts_drives.change` in place of `parts.change`, and `D.run` for "Make it turn" of a chain; else a chain stands still while its
  sprockets turn.
- Two files more than the brief named (`bearings.py`, `hydraulics.py`): one file would have been 1,450 lines.
- Sizes come from one transcription of one handbook and four smaller MIT sources, no maker's sheet was opened; what has no source is listed in
  `tasks/0859/f/SOURCES.md`. Chains 40B and 48B are left out (no tooth width found).
- Not tried: Windows, the real app's window (there is no button yet), undo, copies of a whole train, a model update under one.

**Runs:** two full ones. The first was red: `tests/test_parts.py` sends every kind out as STEP and in again and took every part for round (keys, screw heads
and a name plate are not): one line of that test put right; I had not run that file with the new kinds before pushing. In the second, two
pieces outside this task failed on slow runners (`tests/test_soil.py` 26.2 ms against 25; the real-app test `startupdate` at its 10-minute limit); both
green when only those were run again (run 51458088182).

**Work:** Opus · High, right for it. One subagent (the tester); its findings were repaired by the session. No version: nothing to see in the app before 0859b.

# 0859g – Controls and handling (brief 23 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done (24 Dec 2026) · **Branch:** `claude/keen-lovelace-h6t945`
**Area:** new `core/parts/controls.py`, tests. **Edit no shared file:** `tasks/0859/PARTS-API.md` part 1 is the contract; what it cannot do goes in the report

Control cabinet with doors that open, box with buttons and emergency stop (how many, which colours), signal lamp with its colours, hand wheel, handle, knob, lever, castor (swivel or fixed; its fork turns, the wheel rides on it), gauge, sensor, light fitting. No maker's name, logo or colours.

**Every kind:** sizes read **at the source** (named in the file's head, with the day; `tasks/0827/SOURCES.md` lists what is still doubtful) · `core.parts.check --step` clean · looks right next to a person at 1 m and at 10 m: a picture sheet of every kind small, usual and large in `tasks/0859/g/` · under 20,000 triangles at the usual size, or a light form. No button yet when 0859b is not merged: `--no-version`; else its line in the guide's list.

## Report (0859g, 24 Dec 2026)

**Built:** eleven kinds in `core/parts/controls.py` – control cabinet, button box, signal lamp, hand wheel, U handle, knob
(star or ball), clamping lever, castor (swivel or fixed), pressure gauge, sensor, light fitting. Doors, hand wheel and
its handle, lever, castor and gauge needle turn. Nothing to see in the app before 0859b, so no version.

**Checked** (on the web machine): `core.parts.check --step` right for all eleven; `tests/test_parts_controls.py` with
`tests/test_parts_kinds.py` 160 passed (clash check over each turning joint: 0 rows); all far below 20,000 triangles
(largest about 10,600, the 500 mm hand wheel). Picture sheets in `tasks/0859/g/` (small, usual, large, a person at 1 m
and 10 m).

**Sizes** (`tasks/0859/g/SOURCES.md`, row by row). Read on the maker's sheet: hand wheels 80 – 250, star knobs, levers,
U handles, the 100 mm castor. Seen only in a web search's text: ball knobs, other castors, button boxes, signal lamps,
gauges, sensors, cabinets. No source: hand wheels 315 – 500, light fittings, and the single numbers listed there.
Reading the sheets corrected the hand wheel, the star knob (four lobes, not five), the handle, the lever and the
100 mm castor. For this the owner allowed `docs.rs-online.com` on the card (environment "CAD-render-animation").

**Left open, in a shared file (not edited, as the brief says):** `blender/parts.py` line 642 writes a turning joint's
limits to `angle_min` / `angle_max`; the fields are `rot_min` / `rot_max`, so a kind with limits on a turning joint
stops with an error. Until it is fixed the cabinet's doors and the gauge's needle have no limits
(`tasks/0859/CONTROLS-API.md` says what to give them then).

**Not tried:** Windows; the parts in the real app's window (put, resize by arrow, undo, model update) – 0859b's part.

**Work:** Sonnet · Medium, right. Two web-fetch subagents tried the makers' pages before the network allowed them and
got nothing. One `[full run]`.

**25 Dec, after the merge train went red with this task on board:** 0859b (on `main` meanwhile) asks a field for every
setting of a kind (`test_every_setting_of_every_kind_has_a_field`); `buttons` and `colours` are texts and had none.
`blender/ops_parts._field` now makes a text field for a text setting (shared file, on the owner's request), with a test;
the guide's parts-library section names the controls. Checked: `test_parts_app.py`, `test_parts_controls.py`,
`test_parts_kinds.py` 232 passed, guide tests 24 passed, `[full run]` 51827097657 green – after re-running two jobs that
hung while GitHub fetched the code. Still no version. Two `[full run]`s in all.

---

# 0859h – Ship and quay (brief 23 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/parts/ship.py`, tests. **Edit no shared file:** `tasks/0859/PARTS-API.md` part 1 is the contract; what it cannot do goes in the report

Bollard (ISO 13795, double and single), cleat, fairlead with rollers that turn, Panama chock, hatch cover, watertight door that opens, ventilator, manhole, ladder rungs for a hull, rubber fender (cylinder, cone, D), container corner casting and twist lock, sea-fastening plate and stopper, deck padeye drawn as steel only (rated ones are 0825a's). Sizes from standards or two makers' tables.

**Every kind:** sizes read **at the source** (named in the file's head, with the day; `tasks/0827/SOURCES.md` lists what is still doubtful) · `core.parts.check --step` clean · looks right next to a person at 1 m and at 10 m: a picture sheet of every kind small, usual and large in `tasks/0859/h/` · under 20,000 triangles at the usual size, or a light form. No button yet when 0859b is not merged: `--no-version`; else its line in the guide's list.

## Report (0859h, 25 Dec 2026)

**Built:** `core/parts/ship.py`, the set **"Ship and quay"**, 17 kinds: bollard (double and single), cleat, chock (closed, Panama), roller
fairlead (2 – 4 rollers that turn), hatch cover and weathertight door (both open), manhole, mushroom ventilator (cap lifts), rungs for a
hull, fenders (cylinder, cone, D), container corner casting, twist lock (head turns), sea-fastening plate, stopper, deck padeye (steel
only, nothing rated). No shared file edited. Nothing raises a version (0859b had not landed).

**Checked on the web machine:** `core.parts.check --step` clean for every kind; `test_parts_kinds.py`, `test_parts.py`,
`test_parts_list.py` 265 passed; 0859b's `test_parts_app.py` (its branch, with this file) 42 passed. Every usual size is under 20,000
triangles (most under 7,000; manhole 15,900). The longest rung ladder is 30,720. Picture sheets: `tasks/0859/h/`.

**Against the brief** (details and sources: `tasks/0859/h/SOURCES.md`):
- ISO 13795 was not found: bollards are drawn after JIS F2001 (double) and JIS F2804 (single).
- The door is **weathertight** (CB/T 3477), not watertight: no watertight table was read.
- Most sizes rest on one maker's datasheets, not two, and the standards themselves were not opened.
- Cleat, twist lock, sea plate, stopper, padeye and rungs have no table: ours.
- The chock sheets do not name their letters; read as opening, outside length and height, depth.

**Network:** `www.jinbomarine.com`, `therubbercompany.com`, `www.shibata-fender.team` were added to the allowed hosts of the personal
environment "CAD-render-animation" (the owner approved the card). Before that, a web-fetch attempt on a blocked site was refused by the
permission check; nothing was fetched another way until the hosts were allowed.

**Open:** watertight door from a table; ISO 13795 sizes; a second maker for the fenders and fittings.

**Model:** Sonnet · Medium – right. **Runs:** one `[full run]`. **Subagents:** web-fetch only (they got no data).

---

# 0859i – Own parts, STEP out (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/loving-carson-lx2ah1`
**Area:** new `blender/ops_parts_own.py`; a kind `parts` in `core/locations.py` (`KINDS`); additive in `ui_parts.py`, `asset_sources.py`; tests, tour stop, PC check, guide. **Not:** `core/parts/<kind>.py`, `core/parts/__init__.py`, new kinds of parts

Study 0827 (how a part is kept, "Own parts"; row L9) and `tasks/0859/PARTS-API.md`.

1. **Keep this part…** in the part's box: a name, and Mine / Department / Company, asked the way `ops_library_keep.py` asks. Kept = a small file with kind, shape version, settings, looks and name; **no mesh**. It stands in the tab Parts under "My own" with its picture and badge, and is placed like any other part.
2. **An improved shape never changes a kept part or an older project.** "Take the new shape" appears only when there is one, says what will be different in size, and is one undo step.
3. **Save as STEP…:** one part or the selected ones, at the place where they stand if ticked, in mm, with names. `core/parts/step.write` needs no Blender: run it beside the app with progress and Cancel (0.1 s for a beam, about 10 s for a lorry wheel).
4. **Read back:** the file imported again with Import STEP… gives the same size within 0.01 mm, closed solids, the same names.
5. **Pipes with several bends:** `pipe_line` takes 40 points, the app three clicks. Let the user click on until Enter; Backspace takes the last one off.
6. Refused in words: a folder that cannot be written, a file made by a newer app, a kind this app does not know, a name that exists (replace or keep both).

**Done when:** every kind on `main` kept, placed again and written as STEP (a test that goes over all kinds by itself) · a file spoilt by hand is refused, nothing crashes · one green `[full run]`, `changes/0859i.md`, report with what 0859j needs, queued.

## Report 0859i (26 Dec 2026)

**What is there now**
- **Keep this part…** (box of 2 Structure > Parts library): a window with name, folder (own / department / company, only those you may write to) and Keep both / Replace. The file (`.frpart`, 223 bytes for a beam) holds kind, shape version, settings, name and the looks that are not the kind's own; no mesh. It stands in Add a part… under **My own** with a picture drawn from its settings and colours, and among the last used.
- **Placed again** like any part, with one click; a kept pipe line keeps its bends (L draws a new route). A look goes into the group that looks the same in this project, else into "<name> (2)". Not kept, and said: Blender materials, painted faces, stickers. Joints are not kept.
- **Take the new shape** says before the click what gets another size. Parts in a project and kept files never change by themselves.
- **Save as STEP…**: one part or all selected library parts, by a program beside the app, percent on the button, Esc or X stops it. Tick "Where it stands": place and turned joints as in the project; without it at the zero point, several side by side (100 mm apart).
- **Lines:** pipe line, handrail, fence and cable tray take up to 40 points; Enter ends, Backspace takes the last one off, a typed length counts as the last piece. A pipe keeps its three clicks, the others two (more points change nothing in them).

**Found and corrected on the way**
- A pipe line with two bends came out of the STEP writer as a **damaged solid** (0.3 % too heavy, so the old check let it pass). `core/parts/step.py` now also asks OpenCascade's own check and tries more orders. Tried: 3 sizes on 2 routes of 3 and 4 pieces, each one closed solid.
- Names with accents were garbled in every STEP file the app writes (`demo_model/geom.write_step`).

**Tested** (test machine; nothing on the owner's PC)
- All 80 kinds by themselves: kept, placed again with the same mesh, written as STEP and read back with OpenCascade: closed solids, same names, same box within 0.01 mm. The walkway and the stairs are tested short (0.7 m): a grating has thousands of faces. The 3 m walkway passed once by hand in 84 s with all its checks.
- Through Import STEP… in the app: a beam, a beam with a flat bar at their places, turned gears. The gears are held to 0.2 mm only (the mesh of the teeth has facets). The other kinds through Import STEP… are 0859b's test in `tests/test_parts.py`.
- 20 kinds of spoilt file and 1,500 randomly damaged ones: refused in words or made to fit, no crash.
- Real app (40 checks): five clicks, Backspace, Enter; the Keep window; the kept part on the mouse; Save as STEP… beside the app.
- Writing: beam and wheel 1.0 s; a 3 m walkway with grating about 40 s.

**To know**
- No mesh is stored, so a kept part of an older shape version is placed with **today's** shape, at its kept sizes; the text by the mouse says what differs first. Its file stays as it was.
- A part that still has an older shape has to take the new one before it can be saved as STEP (said in words).
- Dialog, pictures and STEP were not tried on Windows by hand; the full run's Windows PC check runs the line `structure.parts_own`.

**What 0859j needs**
- Guide sections `parts-own` and `parts-step` (docs/guide/070-structure.md) and the longer line table are written; picture `panel_parts.png` is new. Still without a picture: the Keep window and "My own" in the Assets window.
- Tour stop `parts_own` stands in the set "parts" (`tour_sets/parts.py`); functions `structure.parts_own` and `structure.parts_step`; PC check `structure.parts_own`. No lesson step yet: a good path is beam > Keep this part… > Add a part… > My own > Save as STEP….
- A lesson or tour must not write into the user's folders: `parts_example.keep_and_write(scene, folder)` uses a temporary one.

**Model:** Opus · Medium: right. **Subagents:** none. **Runs:** two `[full run]`. The first was red for a real reason (the new tour stop had no saved scene; tests `test_tour_go_4` and the tour's own lines found it) and lost three pieces to a hanging `git fetch` on GitHub; the second is green (51955077329). The train sent the task back (another task had added a PC check line at the same place in `pccheck/lines/scene.py`): `main` merged in, both lines kept, a third `[full run]` green (51970535223; one piece hung in GitHub's checkout and was re-run alone). Sent back once more on 26 Dec: with this task the tour had 321 stops and its test allowed 320; `main` allows 340 since 0916a / 0916b, so merging it in was the cure. The kind `parts` now stands before `vehicles` in `core/locations.py`, clear of 0869b's new line. Fourth `[full run]` green (52175781469; two pieces hung in GitHub's checkout and were re-run alone). Sent back a third time on 28 Dec by the PC check's exploded views, not this task's fault (mended by 0656a): `main` merged in, fifth `[full run]` green (52331498767; `test_vehicle_combos_break.py::test_a_truck_and_trailer_beside_three_other_vehicles` ran over its 120 s once on GitHub, 11 s here on the branch and on `main` alike; that piece was re-run alone).

---

# 0859j – Guide, lesson, tour set (brief 28 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (a – i are on `main`) · **Branch:** the session's
**Read first:** the notes `tasks/0859/*-API.md` (what each says for 0859j), 0859i's report, `docs/dev/learning.md`, one lesson as a pattern (`blender/lessons/winch.py`)
**Area:** new `blender/lessons/parts.py`, `blender/tour_sets/parts.py`, `docs/guide/070-structure.md` and its pictures, `core/functions/`, `tests/data/guide_questions.json`, `pccheck/lines/`. **Not:** the kinds in `core/parts/` and `blender/parts.py`: a fault found there is written in the report, a small one mended with a test

1. **Go through it as a new user first,** in the real app: every group of the library once from *Add a part…* to a part that stands right. Write down where you stopped and what was unclear; those places get the guide's words first.
2. **Lesson "Parts you can resize",** 10 to 14 steps on a public test model: a beam typed as a size · made longer with the green arrow · a size that does not exist · a bolt set in every hole of a pattern · a pipe along a line with a bend and flanges · a motor with its gearbox on a shaft, *Make it turn* · a part of your own kept in the library and placed again · out as STEP. The three ways as in the other lessons: View, Show me, Build it yourself.
3. **Tour set "parts":** today one stop with five of the first parts. One stop for each group (fasteners, steel and stairs, pipes, drives, controls, ship and quay, own parts), each with its own check; what moves gives 0 clashes.
4. **Guide:** the section *Parts library* gets a table of all kinds, made from the code so that a new kind is never missing, a picture for each group, and short how-to parts for the lesson's subjects. A guide question for each group; search words a user would type (HEB, DN 200, M20, handrail, bollard).
5. **A test that goes over all kinds by itself:** each has a guide row, a search word and a tour stop.

**Done when:** the lesson runs through in all three ways in the real app · every kind on `main` is in the guide's table · one green `[full run]`, `changes/0859j.md`, report with the list of point 1, queued.

## Report 0859j (28 Dec 2026)

**Model and effort:** Sonnet · Medium – right. No subagents. GitHub: two full runs (the first had three red tests from my
own change: a new saved key not listed, the Learn window's order, one search question; fixed).

**Done**
- Lesson **Parts you can resize** (`blender/lessons/parts.py`, 13 steps) on the test crane, View · Show me · Build it
  yourself make the same project (`tests/test_lessons.py`). In the real app (4-core web machine): Show me all 13 steps and
  Build it yourself with the beam and the bolts by real clicks, 44 of 44 checks (`tools/ui_test_lesson_parts.py`).
- Tour set "parts": a stop per group (fasteners, steel and stairs, pipes, drives, controls, ship and quay) beside the two
  there were. Clash check on the lesson's motor and gears over a full turn: 0 clashes.
- Guide: table and picture of all 80 kinds made from the code (`tools/parts_guide.py`), how-tos for bolts in holes, a pipe
  and a motor; a guide question per group; search words.
- `tests/test_parts_guide.py`: every kind has a guide row, is found by Find, has a tour stop for its group. PC check line
  `structure.parts` also checks the bolt in every hole (2 of 2 parts lines OK here).

**Fault found and mended (outside the brief's area, in `blender/parts_put.py`):** 0859c's "a bolt in every hole" had no
click in the app. Now a click inside one hole with **Bolts for a hole pattern** fills every hole of that pattern. Test added.

**Where the lesson differs from the brief:** the bent pipe is **Pipe with flanges** (a pipe along a line has no flanges);
motor and gearbox couple by themselves, so **Make it turn** is shown on a gear pair.

**Where I stopped as a new user (point 1)**
1. The Parts tab shows all 80 kinds as one long list, no groups: only **Find** helps. Guide says so.
2. A bolt takes a hole only when the mouse is right inside it; near the rim it lands on the face. Guide says so.
3. A coupling or gearbox takes a shaft only when the mouse is on or very near the shaft; a little beside, it lands on the floor. Guide says so.
4. A bolt in every hole could not be done at all (mended).
5. The window's pictures are made one by one the first time.

**Left open (for the lead):** group filter or group headings in the Parts tab (1); a wider catch round a hole and a shaft (2, 3).
