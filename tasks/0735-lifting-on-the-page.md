# 0735 – The lifting gear on the 3D page

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** `task/0735-lifting-on-the-page`
**Started by:** lead, 22 Dec 2026 (study 0678, package B1, picked; the reeved rope is done in 0613c)
**Area:** `blender/web3d.py` (`objects()` gets a hook list), `blender/web3d_drawn.py`; one new function each in `lifting_rig.py`, `lifting.py`, `lifting_multi_sets.py`; page scripts only if a shape must be drawn per moment; tests, PC check, tour, guide.
**Not:** the hoist rope (`web3d_rope.py`, 0613c: use it) · how gear is worked out or drawn in the app (0655, 0656) · workshop and doors on the page (0736) · the sea on the page (0407).

## Goal

A lift you send as a 3D page shows everything between hook and load: shackles, slings, chains, spreader beams, box loads and crane mats. They move with the sliders and the film. Today the hook hangs in the air above a load that floats.

## Background

- Read in `tasks/0678-web-3d-page-round-2.md`: the table rows marked B1 and package 2. Missing today: `fr_rigging` objects (gear, slings round a part, own gear), the box load (`FR load box`), the multi-crane beam, crane mats.
- Read 0613a and 0613c in `tasks/0613-multi-lift-page.md`: how a page node finds the joint it rides on (`_best`), and what the page already draws again per pose.
- Screens (0579b3) show the pattern: each family tells the export which objects it owns, and `web3d.py` stays free of lifting code.
- 0655e (a basket over two padeyes) is finished and waits to merge: merge `main` before you change `lifting_rig.py`.

## Do

1. **The hook:** `web_objects(scene)` per family, found by name; `objects()` collects them. 0736 uses the same hook for the workshop.
2. **Stiff gear** (shackles, hooks, beams, box loads, mats) rides on the right node through sliders, animation and Film.
3. **Slings and chains** whose shape changes during the lift: work out first which really change shape and which only move and turn. Draw only the first kind per moment, as 0613c does with the rope.
4. **What cannot go along is said** in the export's result line, by name.
5. **Weight:** size and frame rate of the page before and after; round slings and chains in a lighter version when the page gets heavy.

## Done when

- [ ] lifting plan, slings round a part, own gear and a two-crane lift compared with Blender at five slider positions: at most 1 mm off, in the Python twin and in a real browser
- [ ] looks of the gear kept (the colour that tells a sling's capacity too)
- [ ] a hidden part or hidden gear stays hidden on the page; the travel check still works
- [ ] an independent subagent tried to break it (hidden crane, exploded view, a model update, two lifts in one project)
- [ ] PC-check line `web3d.lifting`, tour stop, function entry, guide; `changes/0735.md`; full run green, report, queue for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
