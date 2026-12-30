# 1025 – Nothing is lost when a place is made again

**Started by:** lead, 30 Dec 2026, from 1007f (`tasks/1007/f/REVIEW-2nd.md`, faults 1 and 2, and "Make again, Undo and travel").
**Who:** second AI · **Model:** GPT-6.3 Astra · High (lost work) · **Branch:** `task/1025-nothing-is-lost`, **from 0863d's finished branch** `claude/nice-bardeen-0jhuyl` (0863c is in it; both are queued)
**Area:** `blender/ops_real_place.py` (`replaces`, `make`, Undo), `blender/make_place.py` (`_switch`, `step`), `blender/maker_workshop.py` and `core/place_fit.py` only for the stamp of a building, tests. **Not:** the roofs, the photo and the fetching (0863f mends those in its own chat now), gardens and bridges (1015a)

1. **Work done while the place is being made:** a building moved, a wall changed, a piece deleted between the press and the end is found when the new place is put down, compared with the place **as it was at the press**, not only counted at the start. Then: the old place stays, the new one waits, one question with what would go, "Put it down anyway" / "Keep mine". Cancel keeps everything.
2. **A material put on by hand counts as a change:** on walls, roofs, roads, ground pieces and extras, on one face or all. It is named in the question.
3. **The pick** of a building or part is let go when another place takes its place, and on Undo and Redo of that. (Gardens, fences, bridges: 1015a's chat does the same in `ops_extras.py`.)
4. **Go through the rest by yourself:** everything a user can change on a made place (move, turn, delete, copy, hide, rename, another number, material, wear, own objects among it, a falls or rapid, plants painted or taken away) × make again, make another square, larger, smaller, Undo, Redo, save and open. A table: kept · asked · lost. **Nothing may stand under "lost".**
5. What is asked stays short: "3 buildings, 1 wall colour, 2 hedges you changed would go", with one button that shows them in the view.

**Tests** that fail before, for 1 – 3 and every "lost" of 4. **A tester that did not build it** works through the table once more in the real app under xvfb.
Several others change `make_place.py` and `ops_real_place.py`: small changes, own functions, no moving of lines.
**Done when:** one `[full run]` green, `changes/1025.md`, the guide's lines on "Make this place" right, report, "READY FOR THE LEAD: 1025". The lead queues it after 0863d.

## Report

### Design

The builder owns the comparison, handover, question, pick reset, regression tests and guide. Compare the old scene both with its original stamp and with the exact state approved for this job. Pause before unlinking, keeping the prepared scene apart. An independent tester owns a disposable xvfb script outside the repository and repeats the edit table in Blender, including Undo, Redo and reopen.
