# 0756 – Study: moving a building by hand, and how the ground and a building meet (findings only; the moving part first, for 0630b)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0756-study-buildings-ground` or the session's
**Started by:** lead, 16 Dec 2026 (owner 01:15) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0756-*.md`, `tasks/0756/`, `tasks/0756_page/` and this row, each `[skip ci]`.
**Not:** app code on `main` (0630b builds the step "Buildings"); which buildings there are (study **0755**, beside you); the owner's answers
to 0630 (Q1 – Q7 in `tasks/0630-buildings-outdoors.md`) – they stand; show what would be better, do not change them.
**Waits for:** nothing

## The owner's words (16 Dec 2026)

> "And easily moving a building in the workshop/ house builder 3d viewport should be very easy, and also how the terrain interacts with
> buildings should be researched."

## Goal

**A** – picking up a building and putting it somewhere else feels as easy as moving a chess piece, in every view of the maker.
**B** – a building looks as if it was built on that spot: on flat ground, on a slope, beside a road, a neighbour or water.

## Background (on `main`)

- **0630a** (merged 16 Dec): `core/workshop_site.py`, `tasks/0630/SITE-API.md`, `tasks/0630_prep/DESIGN.md`. `move_building` moves walls, columns,
  mezzanines and markings; the ground under it is a "building" stamp: flat 0.15 m under the floor, 1 m past the walls, blending over 4 m; a floor
  level where cut ≈ fill; aprons at the doors; a removed building leaves the user's ground bit for bit.
- **Measured there** (web machine, 4 cores): a move with its terrain 0.11 s – about 9 pictures a second, too slow to feel smooth.
- **0630b** (not started) has "Move / Turn (modal drag on the terrain ray)" in its brief and will read your part A.
- The Workshop tab can drag a corner and a mezzanine; **it has no "move this whole building"**.
- Also on the ground: `core/terrain.py` (0627), plants (0628), roads (0629, `tasks/0629/ROADS-API.md`), water (0631, `tasks/0631/`).
- The rules for a drag: 0565's (an undo step per click, Esc puts everything back) and CLAUDE.md 6 "the panel stays still".
- 0636: a real place has hundreds to thousands of buildings on heights that are 2 – 30 m apart.

## Part A – moving (first; push `tasks/0756/MOVE.md` to `main` as soon as it stands, within the first hours)

1. **The gesture.** Compare on the real app: grab the building itself and drag · click it, then handles (move, turn) · a Move button first. Count
   clicks and seconds for "this store 6 m to the left and a quarter turn". A new user must find it without the guide.
2. **Smooth at once.** What follows the pointer (the real building, its light form, only an outline with the doors) and what waits for the release
   (walls, ground, plants, roads). Target: 30 pictures a second on the web machine with a big model loaded, or say what is possible.
3. **Snapping that helps:** walls in line, a set distance to a neighbour, the road's direction, yard edges, 15° steps; one key switches it off.
   Exact numbers typed while dragging, in the user's units.
4. **What goes along and what stays:** aprons, yards, the end of a road at a door, cranes, doors, lamps, things inside, plants, **the machine**.
   The machine's building stays at level 0: what does a drag of that one do? Say it in words on the screen.
5. **Several at once**, copy while dragging, put back (Esc, Ctrl+Z as one step), and the same gesture in the Workshop tab (plan from above), the
   Outdoor tab, the Map view and for an imported house.

## Part B – the ground and the building

1. **How it is really built**, with dated sources: flat pad, stepped foot, split level, retaining wall, bank, cellar or garage in the slope, piles at
   the water. From which slope on does each make sense, per kind of building?
2. **Today's rule on slopes of 2, 5, 10 and 20 %:** pictures of a shed, a house and a hall. Where does it look wrong?
3. **One automatic choice** from slope, kind and size, which the user can change; never a refusal (the owner's rule).
4. **Neighbours:** two buildings closer than 8 m at different levels – their stamps overlap: who wins today, and what should happen? A row of
   houses along a sloping street. A building at the edge of the terrain.
5. **The other things on the ground:** a door that must reach a road at another height (ramp, steps, the road gives way?), a building moved
   onto a road, into water or into trees, and away again: everything comes back as it was.
6. **The ground changed afterwards:** the user sculpts or loads new heights under a building – does the building follow, stay, or say so?
7. **The line where wall and ground meet:** gravel strip, paving, grass against the wall, splash dirt. Pictures close to the ground; cost per picture.
8. **Many:** the stamps of 100, 1,000 and 10,000 buildings on one terrain – time and memory. What does a map area need instead?

Prototype on the branch with the app's real functions; a small test for each rule you propose. One agent that designed nothing tries to
break it (CLAUDE.md 2: at most 3 subagents).

## Report

In short (plain words) · `tasks/0756/MOVE.md` · pictures before / after per slope · numbers with the machine named · proposed build tasks in small
pieces (files, model, effort, order), **and what 0630b should take in at once** · **choices for the owner (≤ 5, a ★ each)** in
`tasks/0756_page/index.html` (one offline file, Copy bar, lists and tables as HTML, checked at 390 px). The lead joins them with the
open picks of 0635, 0636 and 0755 into **one** pick page.

## Done when

- [ ] `MOVE.md` on `main`, with the gesture tried in the real app and its pictures per second
- [ ] slopes, neighbours, road, water and trees shown in pictures, today against proposed
- [ ] a building moved away leaves ground, plants, road and water exactly as before – proved by a test, or the exceptions named
- [ ] the 100 / 1,000 / 10,000 measurement
- [ ] report and pick page; this row "done – findings"; pushed `[skip ci]`

---

## Report (filled in by the chat that did the task)
