# 0799 – Study: big, dense landscapes that stay fast – what "Chlorophyll Engine" and others do

**Who:** worker + the owner's PC · **Model:** Opus · effort Medium · **Status:** running · **Branch:** claude/cool-newton-illkzk
**Started by:** lead, 22 Dec 2026 (owner: "'Chlorophyll Engine' and projects like this is something to look into for improvements on background generations and performance. and live preview")
**Area:** findings only: `tasks/0799-*.md`, `tasks/0799/`; prototype on its own branch only. No app code on `main`.
**Beside it:** 0793 (engine as live preview) – hand over what belongs there. 0795 / 0796 leave alone.

**This repository is public.** Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

Know which ideas make forests, grass and terrain of kilometres run smoothly, which of them work in our 3D view and which only in an engine – and what that gives a machine standing in such a landscape.

## Background

- **Chlorophyll Engine** (Toni Macaroni, one developer, own engine; videos and posts Nov – Dec 2026): 10 million trees on 15 km². From what the lead read in search results (the pages themselves were not opened): the graphics card first skips whole cells of trees (behind hills, outside the picture), shape detail follows the size on screen, light far away comes from a coarse voxel copy of the scene. **Its source is closed**, and the maker says it stays so. **Inspiration only: nothing of it is copied or recreated from its pictures.**
- `github.com/metaphorz/chlorophyll-engine` is somebody else's three.js project inspired by it: check its licence at the source before looking at its code; describe ideas, copy nothing.
- **Ours today:** 0627 terrain in tiles, 0628 plants and rocks (camera culling, light shapes far away; 100,000 trees rendered in 79.6 s against 99.3 s without culling, web machine), 0633 (realistic outdoors, later), 0635 / 0636 (generator, real places from map data: done, waiting for picks), 0645 (photo grounds).
- Cycles and a game engine differ: Cycles hardly cares how many copies there are, but shading leaves costs time; the 3D view cares about triangles and draw calls.

## Do

1. **Read the makers' own words** (Chlorophyll's posts and videos, Unreal's foliage and landscape, The Isle, two or three open projects): each idea in two plain sentences, with a link and its licence.
2. **A table: idea × place** – our 3D view (Blender 5.2) · Cycles render · an engine window (0793): works / works partly / cannot, and why.
3. **Try the best two or three in our 3D view** on 0628's plants: for example cells skipped behind hills, three detail steps by size on screen, a flat or voxel stand-in far away. Test site 260 m and 2 km; 100,000 and 1 million plants.
4. **Measure:** pictures a second in the 3D view (web machine; a kit of at most 10 minutes for the owner's RTX 3090), a Cycles frame, memory, project size. A machine of 11,000 parts stands in the same view.
5. **Looks:** where our outdoors looks poor beside these projects – pictures side by side of our own scenes only, in words for the others: light under trees, grass edge, variety, distance haze. Input for 0633's brief.
6. **Generation:** which of their ways to place plants and rocks (by slope, water, height, distance to roads) our generator studies 0635 / 0636 do not have yet.

## Done when

- [ ] the table of step 2 with sources
- [ ] two or three ideas tried, numbers before and after, machine named
- [ ] report: In short · recommended build tasks in order (files, model, effort) · what goes to 0633, 0635 and 0793 · at most 5 choices for the owner
- [ ] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
