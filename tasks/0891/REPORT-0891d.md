# Report 0891d – telehandlers, and platforms that lift people (30 Dec 2026)

A file of its own, so that the reports of c – g do not meet in one section. Page: `tasks/0891_page/d/index.html`.

**What there is.** Fifteen kinds in 42 size classes, 31 ready machines, all built from the frame's pieces, drawn after real ones, with our own colours, names and badge:

- **Telehandlers:** site 12 / 14 / 17 m (the approved one, now in pieces) · turning upper part 16 / 21 / 25 / 30 m on four crossed legs · compact 1.8 / 2.5 / 3 t · farm 3.1 / 3.8 / 4.2 t · farm, about 1990 · heavy 12 / 18 / 23 / 30 t.
- **People up:** scissor lift electric 6 – 12 m · scissor lift about 1990 · scissor lift for rough ground 10 / 13 / 16 m · mast lift 4.5 / 6 m · boom lift bent 11 / 14 / 18 m · boom lift straight 14 / 20 / 26 / 40 m · boom lift about 1990 · spider on tracks
  17 / 23 / 30 m · lift on a trailer 12 / 15 m.
- **What moves:** booms, folding arms, jibs, baskets that stay level, scissor arms, platforms that slide out, masts, legs that lift the machine off its wheels, the turning upper part, steering, forks. Cylinders, hoses and cable tracks follow.
- **What it refuses, in a sentence:** up without its legs down · the basket or the arm in the ground, in the machine, on its own legs or in its own lower arm · forks tipped further than their links go · further out than the sheet allows.
- `offered=False` on all: **nothing shows in the app** until his OK. So no version, no What's new, no tour stop, no PC-check line, no guide text.

**Sizes.** The numbers and links are in `REF-telehandler.md`, `REF-telehandlers.md`, `REF-boom-lifts.md`, `REF-scissors.md`, `REF-spiders.md`. Width over the wheels: as on the sheet. Height, length, how high it goes and how far out:
within 3 %. The page has real and ours side by side, ours measured on the drawing. More than 3 % off:
- the mast lift is 1,470 long (sheet 1,350: the platform's front plate and the paper box stand out);
- the bent 11 m lift is 50 mm higher than its sheet and its floor goes to 9.81 m instead of 10.0.

**Tested here (4-core web machine)**
- **Smooth check, close up:** every ready machine under 20 places on its paint, none over 10°.
- **Triangles, all ready machines:** under 200,000 / 60,000 / 6,000 (close up / near / light), and with the largest tool in front.
- **Poses:** nothing through each other and nothing in the air at both ends of everything that moves.
- **The independent tester** (a subagent that drew nothing; ~2,150 random machines with 12 changes each, 160 poses a size, all 31 pictures) found no crash and eight faults while all our own tests passed. All mended, each with a test: an arm up to 0.39 m in the
  ground; the boom inside its lower arm; the site telehandler's links in the boom's head (also in the look approved in b); a name that lay in the paint; four tools that took the machine over the limit; a guard that was not in the height it says; sections that
  hardly held each other; narrow machines whose tyres met the chassis. Our own second round (240 random machines, 2,659 tried) found two touches and 21 small gaps; the compact and heavy ones are mended. What is left is under "Left open".
- **Found on the way:** the walking excavator crashed after our change to the wheels; mended before anything was pushed.

**Left out as too rare** (named on the page): telehandlers over 35 t, boom lifts over 45 m, scissor lifts on tracks, platforms that climb a wall or mast, platforms for glass panes. Lifts on a van or truck belong to the road vehicles.

**Left open**
- The old scissor lift is the least certain: only its main sizes could be read. No drawing with sizes was found of the old farm telehandler either; both follow how they were built then.
- Some spec-sheet sites are closed to a web session; those numbers come from a search engine's text of the same sheet and are marked so in the REF files.
- The gate, the folding railing and the battery trays are drawn but do not move. No load charts: pictures only.
- The 12 m site telehandler's weight ends 10 cm further back than on its sheet (it is the 17 m one's chassis).
- On machines with sizes of one's own: small gaps of 1 to 7 cm at a lamp's holder, a vent, a bale or big bag in the clamp, a sling over its crate (the loads are 0891h's); on one straight 26 m lift a steering cylinder touches
  the tyre by 12 mm. None of the 31 ready machines has any of these.
- Colours the material list does not have: light grey tyres that leave no marks (drawn with the nearest one), matt aluminium for the mast.
- The winch's hook goes deeper than the ground, meant for a pit.

**For the lead – files 0891c has too:** `truck_big_cab.py`, `truck_big_skin.py`, `truck_small_hidden.py`, `tools/truck_check.py`, `truck_sheet.py`, `part_sheet.py`, `tests/truck_checks.py` were taken from 0891c's finished branch unchanged, for its tools
and cab shapes. Whoever lands second keeps c's version.

**Subagents:** four of Claude's – A the telehandlers on a fixed frame, B the boom lifts, C the scissor and mast lifts, and the independent tester. The session itself drew the site and turning telehandlers, the spiders and the trailer lifts, and merged.
**Model:** Opus · High – right: new geometry in 42 sizes. Too many programs ran at once on four cores; checks took 5 to 8 times as long. Three at a time is the most that helps.

**Runs:** run 52706352378 (30 Dec, all tests because the times table changed): five red pieces. Three of ours, mended: the turning telehandlers 1 – 3,000 triangles over their limit, a forklift's wheels that had got the telehandler's limit. Two that did not come back in the next run: `test_ship_moves.py` ran out of time on a slow machine; "About opens in a window of its own" in the real app. Run 52712584627, the first `[full run]`: three red pieces of ours – an excavator's wheels asked for a look they do not have, a pallet could not be put on a telehandler's (and the finished forklift's) forks because both are drawn in one piece, and long test files that ran out of time together on slow machines (cut into more files; `test_machine_tools.py` is as slow on `main`). All mended, then the second `[full run]`: run 52719489016, green.

## Round 2 (owner: "More details, look at real ones.") – state 31 Dec 2026, not finished

Built and merged on the branch: the rows of `tasks/1024/d/REF.md` for all fifteen kinds, and the independent tester's three lists. Still to do: the full round of the machine tests on this state, the lead's checker on all 31 starts once more,
`tools/ci_times.json` for the new test files, the pictures and the page again, this section with its numbers. Then the owner's OK on the page; only after that `main`, one `[full run]`, the queue.
