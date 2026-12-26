# 0920 – The deep, narrow slot in the app

**Started by:** lead, 26 Dec 2026 · **Group:** "Tracked machine that digs and lays cable" (0868 – 0874, 0879) · **Before everything else; ready by 1 January 2027**
**Who:** worker · **Model:** Opus · effort High (new drawn geometry) · **Status:** running · **Branch:** `claude/sweet-wright-eyxpwf`
**Starts from:** `main`, then merge `claude/dazzling-maxwell-xbndru` (0874, his OK) and `claude/task-0861c-cad-render-oxwfc4` (0861c), unless they are on `main` by then; queues when both are
**Area:** `blender/soil.py`, `soil_draw.py`, `ops_soil.py`, `ui_soil.py`, `soil_example.py`, `tour_sets/soil.py`; `core/soil.py` only for a fault; tests, PC check, guide. **Not:** `ground_cut.py` (0869b, in round 2), `paths_ground.py` (0870d), the looks (0861c), the tracks (0922)

## Why

0869a made the solver for a slot 0.3 – 3 m wide and up to 10 m deep with walls that stand (`core/soil.Slot`). **Nothing in the app calls it:** `blender/soil.py` makes every `C.Tool` without `slot`. So a digging chain that goes deep in sand still leaves a crater with sliding sides, many times wider than the machine. Named as open by 0869b; no task had it.

**Read:** `tasks/0861/SOIL-API.md` ("A deep, narrow slot"), `tasks/0861/APP-API.md`, `tasks/0861/LOOK-API.md` (`fr_slot`), `tasks/0861/CHAIN-HULLS.md`.

## What he gets

1. **4 Motion > Live ground, for the picked part: "Digs a narrow slot".** Under it, always as high: width (★ the part's own) · stays open behind it for … m · falls shut within … m · how much falls shut (★ as the soil does) · soil that comes up in % · heaps: both sides, left, right, taken away. The defaults alone give a good film. "Presses" and "Takes away" do not count for such a part and are grey.
2. **It says so when it is needed:** a part that goes deeper than about twice its width without the tick gets one line, "Digs deep and narrow: tick Digs a narrow slot". Nothing is switched by itself.
3. **A made digging chain (0868b) with one tick,** also while the boom tilts or slides out, and a CAD chain or a plain block.
4. **A cable guide or box behind it:** its length goes into "stays open". Ticked as an ordinary digging part inside the slot it is refused with the reason.
5. **Drawn right:** straight, upright walls from every side, also in a bend and at the slot's end (`Field.walls`), no steps, no gap at a tile's edge, no flicker; `fr_slot` written, so 0861c's scratched walls show. Heights stay exact to 5 mm over a range of 12 m.
6. **While dragging** and in the film, Ctrl+Z, save and open, the queue, the server: as Live ground does today.

## Together with the rest (this is the point of the task)

One film with an invented machine, from the dry beach through the water line: tool down to 4 m, on to **10 m**, back to 2 m, tool up; 60 m of way with one bend; three cables. Check with numbers, at 1, 4, 8 and 10 m:
- the cables (0870b) lie on the slot's bottom within 3 cm and are covered when it shuts;
- the slot under water (0874): the sea stands in it, no hole in the sea;
- the look into the ground (0869b, its branch `claude/focused-allen-ljg4j6`): the cut shows slot, mixed soil, chain and cable whole, and the depth line says the true depth;
- the tracks beside the slot neither float nor sink more than today.
What another branch must mend: a line in its report's section, and tell the lead.

**Note early on `main`** (`[skip ci]`): `tasks/0920/SLOT-APP.md`, one page: which setting, what 0879b and the private practice film call.

**Measure** (web machine): a picture in the film at 10 m deep, alone and beside 11,500 parts; Build of 60 s of film; memory. Aim: at most 10 ms a picture more than today's Live ground.
**An independent tester** (a subagent that did not write it): two slots that cross, driving backwards, a stop with the tool down, a tool pulled up on the spot, a machine that leans, a slot 0.3 m wide, a 3 m one, tick on and off after Build, undo in between.
**Not:** forces, stability, how deep a real machine can dig. Panel and guide say "It looks right, it is no calculation".

**Done when:** the film above · a clip of 10 s **for the owner's OK ("WAITING FOR YOU:")**, from above and with the ground cut open · tour stop, PC-check line, guide · one green `[full run]`, `changes/0920.md`, report, queued.

## Design (26 Dec 2026)

Merged first: 0874 and 0861c. No new solver: `core/soil.Slot` gets its button.

- **Choices** on the part's row (`FRSoilPart`, table in `tasks/0920/SLOT-APP.md`). `soil._slot(row, across)` makes the `C.Slot`; it is one more
  part of `Shape.key`, so a tick after Build, Ctrl+Z and the queue go today's way.
- **Sideways**: from the film's places at every Build (`C.across`). By hand: a made chain's own axis, else square to the slide joint that
  carries the part, else the part's thin side.
- **A made chain** = `chain_make.hull_of`, not its thousand teeth. **A boom that slides out** changes the body, and a core tool is rigid: the
  hull at the shortest boom stands there two or more times, the copies moved along the boom by a share of its length now
  (`Shape.slide`). Together they are the long hull; none of them ever goes away, so the slot never thinks its part left.
- **The guide in the slot**: `soil.in_slot` looks from the slot part's side: within its width, down into its depth. Refused at the tick, and
  at Build when the slot was ticked after it.
- **Hand-dug ground** kept over a change of the parts: the slots' owner numbers are translated; a slot whose part is no longer one is
  finished first (what waits in it falls in).
- **Drawing**: a tile's picture gets a third block of rows: dx, dy (`Field.walls`), and which cells stand open. In the node tree only
  tiles with a slot take the second way: points moved onto the wall, wall faces split along their short diagonal (no steps in a bend), flat
  normals there, `fr_slot` = 1. The slopes beside a wall are taken from its own side, so its edge is sharp.
- **The line "Digs deep and narrow …"**: at the bottom with the other lines, from the film's places or where the part stands.
- **Example** `blender/slot_example.py` on a new invented model (`tools/make_test_slot.py`): deck on tracks, a boom with a made chain, a cable
  guide, three cables. The film of the brief, the tour, the PC check, the guide and the clip all use it.

---

## Report (filled in by the chat that did the task)
