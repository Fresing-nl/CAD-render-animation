# Report 0883h – truck bodies, open and tipping (25 Dec 2026)

**What there is now.** Eleven bodies, one file each in `core/vehicles/bodies/`, OK by the owner on 25 Dec (page `tasks/0883_page/h/index.html`, 67 pictures): flat bed, drop sides with stakes, tipper to the
rear (square, half round, insulated), three-way tipper, hook lift, skip loader, 20 ft container carrier, swap body, timber, beaver tail with ramps, steel and pipes. Lengths and heights in steps, two or three looks,
loads, and what moves on its hinge: sides, tailgates, tipping bodies, ramps, container doors; a container or skip set down on the road, the swap body's legs. No button yet (0883m, 0836g).

**A floor for the user's own machine:** `layout.floor()` = height, free area, strongest places, tonnes on each, lashing rings, in the truck's coordinates.

**Changed in 0883a's files** (described in `TRUCK-API.md`): `truck_frame.py` (`Floor`, `Body.standing`, `reach`, `floor`), `truck_space.py` (sizes with them, `Layout.standing`, `Layout.floor`), `parts.py` +
`kit.py` (hinge along the vehicle, `how="x"`), `looks.py` + `blender/vehicles.py` (materials of the loads, their grain), `bodies/plain.py` (its flat bed and tipper are gone, the box stays for 0883g).

**Sizes:** `tasks/0883/REF-h.md`. Three-way tippers, rear tippers' heights and the insulated tipper read on the makers' own pages; hook height, hook lift containers, skip, swap body length and ramps from search
results. **Estimates:** timber bunks and stakes, drop-side heights and posts, tipping angles, plate and beam sizes, tonnes per strong place, the runners' distance.

**Tests.** `tests/test_truck_bodies_open.py` (28): every body in every choice at three levels – within its triangles, as large as it says, above the road; more posts on a longer body; every hinge moves; the low side
of a tipped body; things set down stand on the road; something is under every strong place; loads lie inside. 0883a's 500 random trucks found six overlaps of mine (container frame and wheels, props and battery box, a
container drawn twice with a crane in the middle), mended: one-piece bodies refuse a crane between two beds, bodies that work over the rear a crane there. In `test_vehicles_core.py` one limit went from 1.0 to 0.8 m
(a tipped half-round body moves back 0.9 m).

**Open.**
- A 20 ft high container fits only on the town cab with the low frame (4.12 m on the long-distance cab, 4.00 allowed).
- The pictures show the first cabs; 0883b's come later. Not looked at on a real graphics card.
- For the train: git needs minutes to merge `tests/data/compat/fields.json` when `main` and a branch have two common ancestors, as every branch from 0883a's has now (the counts driver was stopped after
  6 min; git's own merge settled it without a conflict at once). A step of the train may be slow there. For the lead.
- The second AI's review follows after the merge, as the brief says.

**Runs:** two full runs. The push with the pictures became a full run by itself (shared files changed; 51816103060, green), then the `[full run]` after merging `main` (51824281418: 179 jobs, green; two of them hung at GitHub while fetching the repository, before any test, and were run once more). **Model:** Opus · Medium, right for this one.
