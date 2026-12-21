# 0796 – Study: water that moves round things – hull, rocks, tyres in a river, live in the 3D view

**Who:** worker + the owner's PC · **Model:** Opus · effort High (a new solver, live) · **Status:** running · **Branch:** `claude/intelligent-allen-plxbz0`
**Started by:** lead, 22 Dec 2026 (owner: "And water moving around objects? like ship hull, rocks, tires of vehicle driving through river etc.")
**Area:** findings + prototype: `tasks/0796-*.md`, `tasks/0796/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0795 (sand) owns the helper program's interface: read `tasks/0795/HELPER-API.md` as soon as it is on `main`; until then keep the solver a plain module without a program round it. **0631e** (waterfalls) runs: leave its files alone, reuse its drops and mist later.

**This repository is public:** public test models only. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

Water reacts to what stands or moves in it: it piles up in front of a rock, splits, swirls behind it; a hull pushes a bow wave and leaves a wake; tyres push water aside, throw spray and leave a trail that closes. **Live in the 3D view**, finer in the final render, switched on per part.

## Background – much is there already; do not make it twice

- **0597** (vessels round 2, done 10 Dec): bow wave, wake, slick, propeller churn on the app's one sea – **waits for the owner's picks**. A hull on open sea is its subject; here only what it cannot do (a hull in a river, close to a quay, stopping and turning in its own wake).
- **0646** (water at the edge, done): foam and wet band at quay, hull, pile and shore – waits for picks.
- **0598** (vehicles round 2, done): wheels on terrain, one drive tool – waits for picks. The tyres' path comes from there.
- **0631a–d**: ponds, lakes, rivers on the terrain (`core/water.py`: levels, flow, shore). The river's surface does not react to anything in it.
- **0251 / 0255** (`core/liquid.py`): a shallow-liquid height field with walls, drains and drops, on the processor.

## Do

1. **What must be seen** for each case: rock in a fast and a slow river · bridge pile · tyre and track through 10 / 30 / 60 cm of water · hull at the quay and in a river · a crane hook, a pipe or a cable going into the water · a tool leaving the water, dripping. Sources with links.
2. **Compare the ways, with numbers:** (a) a shallow-water height field round the objects + spray particles (the likely live level) · (b) real 3D water in a box round the object (particles / FLIP) · (c) made of points and shapes from the known path, no simulation. Licences read at the source.
3. **Three levels like 0795's:** Live · Live + 3D water near the object · Final. Aim for Live: 25 pictures a second or more in the 3D view on the owner's RTX 3090; without an NVIDIA card a simpler Live still works.
4. **Prototype of the Live level in the real 3D view** for two cases: a rock in 0631's river, and a wheel driven through it. Drag, play, scrub back, Ctrl+Z.
5. **The seam** between the moving patch and the app's sea or river: no visible border, no jump in height.
6. **The picture in Cycles:** stills and 3-second clips of both cases. Water is judged in motion. One line each: what still looks fake.
7. **Easy set-up:** a tick **Moves the water** on a part; the app finds the water it stands in. A mock-up beside 0795's, the same words and order.
8. **Together with sand:** wet tracks, mud, the cloud a trencher leaves in the water – only a plan: what 0795 and 0796 must agree on.
9. **Kit for the owner:** at most 15 minutes, numbered clicks: speed at three sizes, clips.

## Done when

- [ ] the Live level moves in the real 3D view for both cases (clips), measured on the web machine and the owner's PC
- [ ] checked against known behaviour: water piles up before a pile and drops behind it, the wake's angle behind a moving object, no water made or lost
- [ ] an independent subagent tried to break the prototype
- [ ] what 0597, 0646 and 0598 already cover is named; nothing proposed twice
- [ ] report: In short · clips · table of time and memory · recommended level per case · build tasks · at most 6 choices for the owner
- [ ] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
