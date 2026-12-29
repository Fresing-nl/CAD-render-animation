# 0626 – Jib cranes and gantry cranes (0626a, 0626b)

**Started by:** lead, 22 Dec 2026 (study 0571, the owner's pick jib=W6) · **Order:** **0626a** → **0626b**

## Goal

Beside the overhead crane a workshop or yard can have a pillar jib, a wall jib, a gantry crane and a semi-gantry, with joints that work in poses, lead motions and "Lift and move".

## Background

- `core/workshop_crane.py` (0617) makes the overhead crane from its choices: `sizes`, `parts` (groups `runway`, `bridge`, `trolley`, `hook`), `rig` (three stacked slide joints), `envelope`, `hook_point`, `LOOKS`. `Crane.kind` has room for `"JIB_PILLAR", "JIB_WALL", "GANTRY", "SEMI_GANTRY"`; today only `"BRIDGE"` is built. `blender/workshop_crane.py` makes the objects, the joints and the rope's driver.
- `core/workshop_runway.py` and `blender/maker_cranes.py` (0623) put the overhead crane in a room: room fit, crash line, `lift_points`, `lift_and_move`.
- 0617's budget: at most 40,000 triangles a crane.

## Rules for both parts

1. Invented, no maker's shape or name. Sizes as rules of thumb **with sources**, for pictures and motion, not a design. The app never says a crane is safe.
2. An overhead crane made before stays the same: parts, triangles, joints.
3. The hoist, trolley, hook block and rope of 0617 are used again, not drawn anew.

---

# 0626a – Shapes and joints (no button)

**Who:** worker · **Model:** Opus · effort High (new shapes and mechanisms) · **Status:** running (22 Dec, `claude/confident-rubin-r5mrty`)
**Area:** new `core/workshop_crane_kinds.py`, additive in `core/workshop_crane.py` and `blender/workshop_crane.py`, tests
**Not:** the Workshop tab (0626b) · the hall's shapes (0820a) · the crane models of the Lifting library (0807)

1. **Pillar jib:** base plate with anchors, pillar, arm with its bracing, hoist on a trolley. Joints: slew (0 – 360° or a typed sector), trolley, hoist. 0.25 – 5 t, arm 2 – 10 m.
2. **Wall jib:** the same arm on two wall or column brackets, slew at most 180°.
3. **Gantry:** two legs a side on wheels and floor rails, or on rubber tyres without rails; girder(s), end ties, buffers, cable reel. Joints: travel, trolley, hoist. 1 – 50 t, span 4 – 35 m, optional cantilevers.
4. **Semi-gantry:** one side on floor rails, the other on a runway beam of the hall.
5. `envelope` and `hook_point` for every kind, so 0626b can fit a room and warn.
6. Pictures at eye height with a person beside the crane, per kind small and large.

**Done when:** [ ] 200 random cranes per kind: closed solids, no part through another through the whole travel · [ ] joints right at both limits, rope plumb, hook where `hook_point` says · [ ] ≤ 40,000 triangles · [ ] an independent subagent tried extreme sizes · [ ] **the owner's OK on the pictures before queueing** · [ ] a hand-over note `tasks/0626/KINDS-API.md` · [ ] ONE green `[full run]`, report, queue with `--no-version`

# 0626b – In the Workshop tab

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (see the report) – **started from 0834b's finished branch** (green, waiting for the merge train): if `main` does not have 0834b yet, merge `claude/zealous-carson-z8jofg` into yours first; queue only when 0834b is on `main` (0626a and 0834a are in)
**Area:** `core/workshop_runway.py`, `blender/maker_cranes.py`, `ops_maker_cranes.py`, step 6's rows, tour, PC check, guide

1. **Add crane** gets the kinds in the list that exists. A pillar jib is put down by a click on the floor, a wall jib on a wall or column, a gantry by its two rail lines in the room or the yard.
2. The fit and crash line as for the overhead crane: doors, columns, mezzanine, other cranes.
3. "Lift and move" and its lead motion for every kind.
4. The Simple page gets no new row; the kinds show in its crane list.

**Done when:** [ ] each kind added, dragged, changed, undone, saved and opened again · [ ] a real-app test · [ ] tour stop, PC-check line, function entry, guide section with a picture · [ ] the usual end

---

## Report – 0626a (0626b adds its own section below)

**State:** done – built and tested, full run green, the owner's OK on the nine pictures (23 Dec); queued with `--no-version`, sent back once, queued again 24 Dec.

**What was made (no button yet – 0626b):** four new kinds beside the overhead crane: **pillar jib**, **wall jib**, **gantry**
(rails or tyres, one or two girders, cantilevers on either side) and **semi-gantry**. Shapes, sizes, rig and zones in the new
`core/workshop_crane_kinds.py`, reached through `core/workshop_crane.py` (same functions for every kind); 0617's hoist,
trolley, crab, hook block and rope are used again. `blender/workshop_crane.py`: a slew is a Rotate joint, a travel a Slide;
poses, lead motions, "Lift and move" and a built animation work as for the overhead crane. Hand-over for 0626b:
`tasks/0626/KINDS-API.md` (choices, origins, zones to test a room with). Invented shapes; sizes are rules of thumb, their
sources are at the top of the module. Nothing says a crane is safe.

**Tested (4-core web machine and GitHub):**
- 200 random cranes per kind: closed solids, no part through another over the whole travel, every part inside a zone. (0617's
  hook block has small open pieces of its own – rope arcs, the hook; left as they were, not counted.)
- Joints right at both limits, rope plumb, hook where `hook_point` says – also turned, tilted, saved and opened again.
- Triangles: at most about 39,100 found (limit 40,000) – a tall two-girder gantry with walkway and ladder.
- The overhead crane is unchanged: frozen numbers of the code before this task; the tester compared 340 random ones too.

**Independent tester (a subagent that did not write the code):** eight faults, all fixed, its 71 tests are in the suite. The two
that mattered: a double-girder gantry's pendant arm ran through its control cabinet (91 mm) at some pendant places; and
changing a wall jib's capacity, or a jib into a gantry, **deleted a joint the user had made on the hook**. Joints are now
changed in place. Found while fixing it, older than this task (0617): **removing** a crane sent a load on its hook to the
origin and left a broken joint – fixed for every kind.

**GitHub:** 4 runs (the last two after the train sent it back, see below). The first push was meant as a lane run but ran in full mode (red: a tall gantry over the triangle limit and
two older tests that used "GANTRY" as their example of an unknown kind). The `[full run]` 51178315631 was green first time,
170 jobs, 19.7 min.

**Sent back by the train (23 Dec), done again 24 Dec:** 0639a had made removing a crane quicker (everything in one go) in the
same lines of `blender/workshop_crane.py`. Merged: its one-go removal stays, the user's own joints come off first in one step
(nothing to do = no extra scene update). Notes on the new module: `tasks/layout/0626a.md`.
The first full run after it (51620486217) had one piece stopped at GitHub's 15 minutes: this task's own check "no part through
another" was too long for a slow runner. It is three times faster now (same findings in 15,312 comparisons with the old way,
200 cranes a kind as before), in a file of its own, and the files' times are recorded. The next `[full run]`, 51629758850, was green: 175 jobs, 47.9 min (GitHub had few machines free that evening).

**Pictures:** `tasks/0626/1_pillar_small.jpg` … `9_gantry_tyres.jpg` (`tools/workshop_crane_kinds_pictures.py`).

**Model and effort:** Opus · High, right for this one (new geometry; the tester found faults the author's tests had not).

**Open:** a load hung on the hook by the user's own joint keeps its place when the crane gets another size; it rides on, but is
not moved to the new hook height (as for the overhead crane before). On 32–50 t two-girder cranes the power collector's bracket
sinks 13–35 mm into the end carriage – the overhead crane has the same and had to stay the same. Not made: see KINDS-API.md.

---

## Report – 0626b

**State:** done – built and tested, full run green (25 Dec). Queued on 26 Dec, sent back for a conflict, merged and tested again on 27 Dec.

**What was made:** step 6 Cranes of the Workshop tab has a list beside **Add crane** with four new kinds.
- **Put down by clicks:** a pillar jib on the floor, a wall jib on a wall (inside, outside, a wall by itself) or a column, a gantry by
  its two rail lines in a room, a yard or on open ground, a semi-gantry by its wall and its floor rail. It is drawn under the
  mouse first, with what it would run into. It is made to stand clear where it can: lower, a shorter arm, less of a turn.
- **Dragged with Pick:** pillar jib and gantry over the floor, a wall jib along its wall or to another wall or column, a
  semi-gantry's floor rail in and out (its span). Esc puts it back, one Ctrl+Z per drag. Or typed on the page.
- **What is in the way:** walls, columns, mezzanines, roof, lamps (with **Set it**), doors shut / open / on the way, and the ways of
  other cranes. **Lift and move** works for every kind; its red sentence now looks at every other crane as it stands.
- The cranes go along with a moved building, a ready-made hall, a split wall; a crane whose wall is gone is hidden and comes back.
- Notes on the modules: `tasks/layout/0626b.md`. No new saved fields besides the crane's own entry in the workshop's text.

**Found on the way, fixed:** the clash check read a hook block as inside a trolley beam it hangs 45 mm beside (10 t cranes with
two girders, the overhead crane too): it turned one side of a beam inside out where that beam ends in another. Now a closed
piece is turned as a whole or not at all (`core/clash_pairs.Mesh._whole_pieces`), with a test that failed before.

**Tested (4-core web machine):** `tests/test_workshop_stands.py` (33, no Blender but one) · `tests/test_maker_stands.py` (12: each kind
added, dragged, changed, undone, saved and opened again; the overhead crane beside them stays as it was) · the real app with mouse
clicks, `tools/ui_test_maker_stands.py`, 14 of 14 · tour stop **maker_jibs** (set workshop_jibs, 0 clashes) · PC check
**maker.jibs** · the older crane, mezzanine, site, preset and clash tests. Undo is tested with real Ctrl+Z in the real app; the
Blender-module test puts the settings back by hand.
Measured there: eight cranes planned in ~28 ms, four cranes made in 2.5–3.1 s, one moved in 0.08–0.12 s.

**GitHub:** six full runs; the last, 52176990959 (27 Dec, the version that is queued), was green at once on 177 jobs; the third, 51831947013, after the merge of 25 Dec evening, was green at once. The fourth, 51971721246 (26 Dec, after 0834b landed), was red on one job: the tour holds 321 stops with this one and `test_tour.py` allowed 320; raised to 400, as 0523, 0535 and 0846c did. `main` itself stands at 320, so every task that adds a stop meets it. The fifth, 51976991382, was green on 184 jobs after two were run again, neither about this task: the sampler test once more (2 instead of 7), and `test_render_server.py::test_both_cards_share_the_film_and_the_faster_does_more` (one card did no picture; it passes on the web machine). 51799975935 was red with three faults of this task: the tour title too long, the PC-check record not written again, and the example's pillar jib swung its low hook into the mill (now a longer arm, past the mill). The second, 51802862538, was green on 180 jobs after one job was run again: `test_local_run.py::test_the_sampler_counts_the_whole_process_tree` (the test tools' own; it counted 4 helper programs instead of 7 or more; not touched here, passes on the web machine).

**Merged with `main` once more (25 Dec evening):** 0860b's generated halls, 0866c and others had changed the same places. Main's order of
the crane hook and its way to remove a building stay; a generated hall now also takes its jibs and gantries along when it is
lifted out, put back or removed (`core/workshop_halls.py`, with a test). 0834b has the same conflicts with `main` in
`maker_cranes.py` and `place.py`; they are settled here.

**Merged with `main` again (26 Dec, 0834b on `main` since 0.2.682):** the picked crane's rows were changed by 0803c too; its row
"Load swings" shows for the new kinds as well.

**Merged with `main` a third time (27 Dec):** the train sent it back on 26 Dec for one line (the tour's stop limit, raised by 0916b
too). 0831a had meanwhile given the jibs up to 1 t a chain hoist whose body and pendant go along with the hook. Found by the
tests here and settled: a jib set to more than 1 t was refused ("a jib's chain hoist lifts at most 1 t") – it takes the wire
rope hoist by itself now; Lift and move counts the chain hoist's body under the arm (not its pendant: the driver holds it
aside); a warning calls it "hoist"; Control is grey on such a jib; the example's pillar jib is 2 t, so that no pendant swings
through the mill (0 clashes). Each with a test.

**Not made as the brief says:** point 4, "the kinds show in its crane list": the Simple page has no crane list, only the tick
Overhead crane. Nothing was added there; the kinds are on the More page.

**Open:**
- Two cranes that can reach each other are named on one of them; the app does not keep them apart while they move.
- The guide section stands under the overhead crane's, not as its own line in the contents: the chapter *Scene* fills the screen
  already (its test allows no more lines).
- The small cranes for low and narrow halls are 0831a, b.

**Independent check:** none here (the brief asks for none); left to the second AI's review after the merge.

**Model and effort:** Opus · Medium; it was a big task for one session (the session had to be continued once).
