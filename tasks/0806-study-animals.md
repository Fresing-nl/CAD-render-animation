# 0806 – Study: birds, fish and other animals that bring a scene to life

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** `task/0806-study-animals` (prototype only)
**Started by:** lead, 22 Dec 2026 (owner: "Research into animals, birds and fishes to add more feeling to the renders/animation.")
**Area:** findings only: `tasks/0806-*.md`, `tasks/0806/`, `tasks/0806_page/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0805 (the ocean floor) does everything that lies still. This study does what lives and moves.

**This repository is public.** Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The owner sees in short clips which animals make his films feel alive, how good they look and what they cost, and picks what gets built.

## Background

- His films show offshore machines, ships, cable laying, quays, workshops and, later, landscapes. **The machine stays the subject:** animals are small, far off or passing, and never look like a mistake or a toy.
- The bar for everything outdoors is his: it must look real. Better five animals that hold up than twenty that do not.
- In the app already: people with a walk of their own (0157), plants scattered and left out of the camera's sight (0628), 11 sea types, terrain, ponds and rivers (0627, 0631). The camera under water waits for his picks (0597 part F).
- Everything is worked out at Build and stored: the same film twice, nothing in Python while playing.

## Do

1. **Which animals, where:** a table scene × animal. For example gulls round a ship and on a quay, gannets, a seal, porpoises far off, a shoal round a monopile, crabs and starfish; cows, sheep, horses, deer, crows, a dog on a farm road. Per animal: does it really live there, at which distance is it seen, how much feeling does it add?
2. **How they move**, from sources with links: gliding and flapping, a flock, a shoal that turns, grazing, walking, resting on a railing or bollard.
3. **Where the models come from:** made by ourselves · free to use (CC0) · bought. Read each licence at its source; mark what you could only read in a search result. It must allow use in a sold film, in an app that may be sold later and, separately, in this public repository. Look at other add-ons for ideas only; copy nothing.
4. **Two levels:** far (a few dozen triangles, thousands possible) and near (fur, feathers, scales?). Say honestly from which distance ours stop looking real.
5. **Prototype, four clips of 4 – 6 seconds** beside the same scene without animals: gulls round a working ship · a shoal round a monopile · animals in a field beside a machine · birds on a quay that fly up when something moves.
6. **How simple it can be:** one button "Add life" that knows the scene, one slider for how much, a list to leave animals out. They keep clear of the machine, the cable, the crane's load and the camera, and are not in the clash check.
7. **Cost:** render time, playing speed beside a machine of 11,000 parts, project size, the 3D page.
8. **When not:** a plain technical film, a lifting plan, a client's strict rules. What is the right default? (Lead's view: off.)
9. Sound (gulls, wind, waves) in one paragraph: worth a study of its own or not.

## The pick page

In `tasks/0806_page/index.html`, one file with its clips beside it. The owner's form since 22 Dec:
- the words used, explained at the top
- per choice: what you decide, how it is today, then every option with **what it is, for, against, "choose this if"**; the recommendation marked ★ and ticked; one line of advice
- plain English in short sentences, no code names; the clips where the choice is
- at most 6 choices and one list of animals to tick; a bar at the bottom with one line to copy that starts with "0806 pick:"

## Done when

- [ ] the four clips, looked at frame by frame for sliding feet, wings through bodies and animals in the machine
- [ ] licence table with links and how each was read
- [ ] cost measured, machine named
- [ ] report: In short · build tasks in order (files, model, effort) · what waits for 0597 F
- [ ] pick page checked at 1280 and 390 pixels wide; this row "done – findings (pick page …)", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
