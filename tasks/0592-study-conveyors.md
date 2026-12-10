# 0592 – Study: conveyors and product flow – parts that travel through a machine (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0592-study-conveyors`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "start lots of jobs and further research"; the automation company: their machines move products – belts, rollers, pallets, pick-and-place) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0592-study-conveyors.md`, `tasks/0592/`, `tasks/0592_page/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building it into the app; copying code from any project into this repository; anything of the owner's or a
customer's models (invented test models only, CLAUDE.md section 6).
**Running beside it:** studies 0590–0593 and app tasks – no shared files.

## Goal

Products (boxes, bottles, workpieces on pallets) travel through a machine in the app: on belts and roller conveyors, through turns and transfers, stopped by stoppers, lifted by lifters, picked and placed by grippers and robots – driven by time, by lead motions, or later by the PLC (0589). Not a physics simulator: what looks right in a clip.

## Do

1. What exists: tracks and belts (`core/tracks.py`, `blender/tracks.py`), cables over sheaves (`core/paths.py`), the
   assembly sequence's part flights (`core/sequence.py`), the clash check, the 3D web page's players.
2. Ways compared: products as instances riding on a path parameter (Geometry Nodes, like the track run), keyed
   objects, Blender's rigid-body physics (stability, speed, repeatability – measured, not guessed), a simple own
   "conveyor logic" (spacing, accumulation, stoppers, transfers) in `core/`. How a gripper "takes" a product (parenting
   at a frame) and gives it back. Thousands of products: what stays fast.
3. Set-up by the user: pick the belt's top face → a path; add a stopper / transfer by a click; spawn rate; product from a
   STEP or a box of a size.
4. **Prototype:** an invented belt + roller conveyor with a 90° transfer and a stopper (model makers), 200 boxes
   flowing with accumulation at the stopper, baked; frames per second while playing, memory, a short clip / pictures;
   the same with Blender's rigid bodies for comparison.
- **Report:** In short (for the owner, plain words, no code), what exists in the app today, the ways compared on one
  table (quality, speed, cost in worker tasks, licences checked at their source, Windows, what can only be tested on the
  owner's PC), the prototype with numbers and pictures (2560 px + a 100 % crop where it is about looks), proposed
  tasks (file sets, model · effort, order, lanes, cut into pieces that can run side by side – study 0585), **Choices
  for the owner** (≤ 5, a ★ on the recommended answer each) as a pick page `tasks/0592_page/index.html` (one offline
  file, like 0589's), and "For the lead" (shared files, what touches `props.py` / `animation.py` / `joints.py`).

## Done when

- [ ] the report and the pick page as above; prototype numbers measured (machine and model named)
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)
