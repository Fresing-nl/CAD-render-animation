# 0795 – Study: sand and soil that move – trenching, digging, backfill, live in the 3D view

**Who:** worker + the owner's PC · **Model:** Opus · effort High (a new solver, live) · **Status:** running · **Branch:** claude/festive-galileo-n1bzhb
**Started by:** lead, 22 Dec 2026 (owner: "realistic dirt movement … if enabled" · "How realistic does it actually look and how fast is it to run? and need easy setup in app for user" · "the best would be to get it running in realtime in the 3d preview")
**Area:** findings + prototype: `tasks/0795-*.md`, `tasks/0795/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0796 (water round moving things). **This task owns the shared helper program's interface** and pushes it early to `main` as `tasks/0795/HELPER-API.md`; 0796 uses it.

**This repository is public:** public test models only. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

A plough, jet trencher, bucket or wheel goes through sand and the sand moves believably: it is cut, heaps up, slides back, leaves a trench or a track. **It moves live in the 3D view while the joint is dragged or the animation plays.** Off by default, one switch, set up in under a minute by somebody who knows nothing of simulation.

## Background

- **The tool's path is known** (it is animated), so the soil only has to follow the tool. Soil pushing back on the machine is not needed for films; that makes it much simpler and faster.
- **Newton** (Apache-2.0; 1.9.0 of 10 Dec 2026; Windows, Linux) has a sand solver (implicit MPM) and examples "MPM Granular", "MPM Two-Way Coupling", "MPM Grain Rendering". **Speed seen by others:** ~1.5 million particles at 8–12 pictures a second on an RTX 4090, Windows (lightwheel.ai, 2025). The owner's RTX 3090 is slower.
- **What that means (lead's sum, to be checked):** 1.5 million particles in a 6 × 3 × 1.5 m box are lumps of ~2.6 cm, 300,000 are ~4.5 cm. So the movement can be right while the grains are far too coarse: the picture needs a fine surface and small added grains on top.
- **Project Chrono** (BSD-3, soil under vehicles and blades, checked against experiments, NVIDIA card) is the second candidate.
- **In the app:** terrain in tiles (`core/terrain.py`), helper programs on shared memory (`core/liquid_pool.py`), a bake with a cache (`core/liquid_cache.py`), 0251 / 0255 (a height field for liquid: 255,000 cells in 89.5 ms on 4 processor cores), 0588 (Newton on the processor alone is slow), 0598's wheels on terrain, 0631e's drops and mist.

## Three levels, one switch

| Level | What | Aim (to be measured on the owner's RTX 3090) |
| --- | --- | --- |
| **Live** | the ground as a height field: cut by the tool's real shape, heaps that slide at sand's natural slope, trench walls that cave in, wheel and track prints; loose grains and dust on top | 25 pictures a second or more in the 3D view, any trench length |
| **Live + grains** | real sand (Newton) in a box that travels with the tool, the height field before and behind it | 15 or more in the 3D view; say what box and lump size that allows |
| **Final** | the same with many more particles, worked out before the render and kept on disk | minutes per second of film |

## Do

1. **A first kit within the first session:** Newton's own granular example and a plough blade through a sand box on the owner's RTX 3090 (Windows; numbered clicks, at most 15 minutes): pictures a second at 0.1 / 0.3 / 1 / 2 million particles, graphics memory, a 5-second clip of each. **This answers his two questions with numbers from his own PC before anything is built.**
2. **What real trenching looks like:** plough, jetting, chain cutter, bucket, dredge pipe, tyres and tracks; dry and under water; sand, clay, gravel, mud. Sources with links. What must a viewer see to believe it?
3. **Live level prototype in the real 3D view** (own branch): drag a joint, the sand follows; play, scrub back, Ctrl+Z, a changed tool path. Speed with the 11,000-part stress model in the same view.
4. **Live + grains** the same way, with the seam between box and height field hidden.
5. **The picture in Cycles:** fine surface plus single grains near the camera, wet and dry, the cloud in the water. Stills **and 3-second clips** for the owner: it must look real. Say in one line per picture what still looks fake.
6. **Easy set-up – a clickable mock-up:** pick the tool part → pick the ground (or "Make sand here") → soil kind (Dry sand · Wet sand · Clay · Gravel · Mud) → **Moves the ground: on**. Everything else in More. Count the clicks. What the user sees without an NVIDIA card (the Live level only), and how the helper gets installed without him noticing.
7. **`HELPER-API.md`:** how the app and the helper program talk – the app's own plain data, shared memory, one helper for sand and water; stop, crash, restart; the same result twice.
8. **Honesty label:** looks right; not a calculation of trench depth, forces or stability.

## Done when

- [ ] step 1's numbers and clips from the owner's PC
- [ ] `HELPER-API.md` on `main` in the first session
- [ ] the Live level moves in the real 3D view (clip), its speed measured on the web machine and on the owner's PC
- [ ] checked against known behaviour: the natural slope of a heap, a collapsing sand column
- [ ] an independent subagent tried to break the prototype (tool jumps, scrubbing, a tool leaving the ground, two tools)
- [ ] report: In short · clips per level · table of time and memory · recommended level per kind of shot · build tasks · at most 6 choices for the owner
- [ ] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
