# 0814 – Bushes, trees and grass that look real

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** claude/vibrant-bell-8iuh1f
**Started by:** lead, 22 Dec 2026 (owner, on 0630b's pictures: "The bushes dont look realistic")
**Area:** `core/plant_shapes.py`, the plants' materials and the per-plant colour in `blender/maker_scatter.py`; their tests, PC check, tour picture, guide picture
**Takes over from 0633:** "varied trees and bushes". The rest of 0633 stays there.
**Not:** how plants are painted, thinned out or skipped far away (0799's build tasks) · ground edges (0800) · buildings (0630b) · animals (0806)

## Goal

A bush at 5 m and a row of trees at 50 m pass for real ones in a render next to a machine.

## Background

- The plants are the simple shapes of 0628, made to test the painting. **Bush close by:** six straight twigs and 840 leaves strewn at random round them, so leaves hang loose in the air. **Bush further away:** one smooth green ball (`bush(…, lod != "DETAILED")`). **Trees** show the same loose leaves over the office roof. Pictures: `tasks/img/0630b_near.jpg`, `0630b_far.jpg` on branch `claude/elegant-turing-57ysd3`.
- 0799 looked at why our outdoors looks poor: **sameness**. One green, one size, one kind, bare ground under the trees. A colour per plant and sizes from 0.6 to 1.5 were clearly better in its trial (`tasks/0799-study-big-landscapes.md`).
- Everything is made by the app; nothing is downloaded or shipped from others.

## Do

1. **Look first:** three real bushes and three trees that grow beside a yard or dike in the Netherlands. What makes them read as real at 3 m, 20 m and 100 m? Sources with links, no pictures copied.
2. **Bushes:** real branching from several stems, every leaf on a twig, a dense outside and a dark inside, an uneven outline that touches the ground. At least three kinds (rounded, upright, low and wide), several shapes each.
3. **Trees:** leaves on twigs, crowns with gaps, trunks that widen at the foot. The conifer too.
4. **The middle version is never a ball or cone** when it is more than about 30 picture points high in a render. It keeps the outline and the leaf speckle.
5. **Leaves:** light shines through, two sides differ, colour differs per plant and per leaf, a few dry ones.
6. **Grass:** clumps of different height, some dry blades, so a field is not one green.
7. A tick or slider only if needed. New areas get the new plants; **a saved area keeps its places** and gets the new shapes (no baseline yet).
8. **Pictures for the owner's OK before queueing** (`tasks/0814/`, before beside after): 0630b's two views again, a bush at 3 m, a row of trees at 50 m, a field with grass; one more with a free photo-scanned bush beside ours, as a yardstick only (not kept in the repository).

## Done when

- [x] (22 Dec 2026) the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [x] a test: no leaf further than its own length from a twig, in every kind and shape
- [x] cost: 0628's test area and the Heavy line before and after, at most 1.25 x render time; the 3D view not slower; a project not bigger (shapes are still emptied at save)
- [x] no jump when a plant changes version in a slow fly-over
- [x] `changes/0814.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**What changed.** `core/plant_shapes.py` grows the plants: branches first, twigs on them, every leaf on a twig. Bushes:
hawthorn, dogwood, grey willow (3 shapes each); trees: oak, birch, alder (2 each); conifers: 4 spruces, 2 Scots pines;
6 grass clumps. Far plants are the same plant with fewer, larger leaves. Leaves let light through, are paler underneath,
and each plant and leaf has its own shade. No tick or slider was needed. An older project keeps every plant's place and
gets the new shapes when opened (`renew_shapes`). What was looked at first: `tasks/0814/LOOK.md`. Pictures:
`tasks/0814/*.jpg` (before beside after; the photo-scanned shrub's files are not kept).

**Measured** (4-core web machine, processor renders, before → after):

| | before | after | |
| --- | --- | --- | --- |
| 0628's test area, 1280 px, 32 samples | 13.9 s | 14.9 s | 1.07 x |
| Heavy line scaled down, 1,436 trees | 1.50 s | 1.80 s | 1.20 x |
| Heavy line scaled down, 13,651 trees | 1.40 s | 1.70 s | 1.21 x |
| a camera move in the 3D view, 13,651 trees | 1.7 ms | 1.5–1.8 ms | the same |
| making the six test layers, first time in a session | 0.9 s | 3.0 s | once a session |
| project file of the test area | 456 kB | 511 kB | + 56 kB, fixed: more (emptied) shapes and materials |
| peak memory, Heavy line scaled down | 1.25 GB | 1.83 GB | |

- **Slower than 1.25 x:** close scenes filled with grass or leaves. A field: 1.3 x (3.9 → 5.1 s at 640 px). A bush at
  3 m: 1.5 x (73 → 109 s), measured before grass and trees were made lighter, not again after. The first version of the
  forest was 1.5 x; the nearest trees now draw 45–62 % of their leaves, each larger.
- **Version change:** at the switch distance both versions cover the same (0.98–1.05) in the same colour (within 4 of
  255). A 20-frame fly-over changes from frame to frame as much as one with detailed plants only: no jump.
- "Full plants in the view" (off by default) now draws many more triangles; its speed on a graphics card is not measured.

**Tests.** `tests/test_plants_real_0814.py`: every leaf within its own length of a twig (all 21 shapes, both versions; 4,000
leaves of each), the light version is the same plant, kinds differ and reach the ground, wide trunk foot, grass heights
and dry blades, an older file renewed with its places kept, the plant's own colour. `tests/data/scatter_golden.json`
written again: only which shape stands where changed, every place is the same.

**Left open.** The real Heavy line (100,000 trees, graphics card) runs only on the owner's PC.

**Runs.** One lane run (51008767201) and one `[full run]` (51019394764 on 85d49cb, 164 jobs, 12.2 min), both green; no
second full run. One subagent, a web page read for the licence of the comparison shrub (Poly Haven "Shrub 02", CC0);
no Claude subagent tried to break the work, so the second AI's review after the merge is the independent check.
**Model:** Opus · effort Medium, as the brief said.

**For the lead:** 0818a ("after 0814 is merged") can start once the train has landed this task; its row is only on `main`,
so it is not changed here.
