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

### What changed

Built on `task/1025-nothing-is-lost` from the finished 0863d commit `9d21d357b`. Brought in the brief from main. All pushes went to the task branch. The lead queues it after 0863d.

- Make records what the user approved. Just before removing anything it compares the live place with that record. Even a second move of the same building can require a new answer. The old place stays in view while the new one waits in its own scene. **Keep mine** and Esc discard the waiting scene. **Put it down anyway** resumes that job and checks the answer again.
- The question counts pieces by kind, including changes to a material slot or the material on one face. **Show changes in the view** outlines changed pieces and uses the old position for missing pieces. For changes across the ground it can frame the whole area. An older place without a record of its pieces gets a precautionary question.
- Workshop copies and personal objects leave collections that are about to go. A change of place clears building, part, road and water picks, also across Undo and Redo.
- Road and ground meshes are normally emptied on Save. Changed assignments travel in the existing place record until the meshes have filled again. A small change in `maker_terrain.py` was needed because reading the complete tiles after Undo copied the first tile's slots over hand colours on the other tiles. Complete real-place tiles now keep their own slots.
- Updated the guide under **Make this place** and added `changes/1025.md`. No change to fetching, the photo, roof generation or the separate garden and bridge work.

### Kept, asked, lost

**Asked** means that Keep mine kept the original and the explicit second choice allowed replacement. **New** means Redo restored the replacement the user accepted. Undo after Redo brought back the edits again. The last column records silent loss.

| Work on the old place | Again | Other square | Larger | Smaller | Undo | Redo | Save and open | Lost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Move and turn buildings, remove a building | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Change a name and eaves height | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Delete, hide or rename a wall | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Wall and roof colours, one face or all | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Road and ground colours, one face or all | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Change wear | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| River with a waterfall and a rapid | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Paint plants and erase some | Asked | Asked | Asked | Asked | Kept | New | Kept | |
| Duplicate a workshop wall | Kept | Kept | Kept | Kept | Kept | Kept | Kept | |
| Personal meshes among buildings, ground, roads and plants | Kept | Kept | Kept | Kept | Kept | Kept | Kept | |

### Evidence

- Before the fixes, the same count of moved buildings let a later move through, a deleted wall went unnoticed, a pick still read `bld r1`, a hand colour was absent from the question and personal objects disappeared. The regression tests in `tests/test_place_changes.py` cover these cases, changes while waiting, weather, a tagged extra in a child collection and waterfall choices. The extra is a two-face fixture. 1015a's gardens and bridges were outside this branch.
- The independent tester ran Blender 5.2.3 under xvfb with the invented Village map. A clean 180 m square needed no warning even after reopening. The combined edits used seven houses, a 180 m repeat, a shifted centre, 320 m and 120 m. The tester compared the objects, buildings, colours, plant sums and falls after each choice and each Undo. Every replacement and Redo had the requested square, clear picks, no warning and no temporary scene. The edited woods sum stayed the same on reopening. The untouched scrub sum rounded from 7967.284 to 7967.283.
- The tester also checked single edits, a different existing slot, hiding with H, the visible outline and buttons, late cancellation, Keep mine and a further move while the question was open. Two failures found during that pass were fixed and retested. Undo had overwritten tile materials. A new lane called Spur had one painted face before Save and zero afterwards. With the fix it had one before Save, one after and one on reopening, and the question named **1 road colour**.
- The tester wrote no repository code. The Debian Blender build uses Python 3.14, so the disposable harness adapted annotation lookup in five registration helpers in memory. The place code ran unchanged. The builder passed 22 distinct tests locally with bpy 5.2.3, including eight new tests, four cancellation stages, far land, terrain recovery and the Undo rule. The builder also repeated the combined edits with two consecutive save and reopen cycles, then checked Keep mine, replacement, Undo, Redo and a second Undo for all four squares. The guide built successfully. The local CI precheck passed. The tooltip check found no missing tooltips.
- The brief specified **GPT-6.3 Astra · High**. The builder can verify the GPT-6 family only. The exact picker label and effort are unavailable here. High was appropriate given the risk of losing work across a delayed decision, Undo and file reload.

### Full run and handover

One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52818388852) for `572b4e9b4`. Attempt 1 ended cancelled after 87.6 minutes. 161 jobs passed, including the real app, Windows install, repair, self-test, uninstall and the in-app update. The local plan puts the new tests in Linux 55, which passed.

[Linux 45](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52818388852/job/163503159359) passed pytest in 15 min 34 s and passed its test suite verdict. The 19-minute job limit stopped the packaged self-test after 2 min 46 s. The overall verdict then failed. The builder ran that step locally with the same four pinned wheels in a fresh Blender user directory. It passed in 4 min 47 s, with 16 checks OK and the three graphics card checks skipped as in CI.

**Open** — GitHub needs a retry of Linux 45 and the dependent verdict on that same run. The workspace denied the retry (HTTP 403). Keep 1025 running until the full run is green. No queue entry was made.
