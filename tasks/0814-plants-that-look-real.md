# 0814 – Bushes, trees and grass that look real

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running · **Branch:** claude/vibrant-bell-8iuh1f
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

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] a test: no leaf further than its own length from a twig, in every kind and shape
- [ ] cost: 0628's test area and the Heavy line before and after, at most 1.25 x render time; the 3D view not slower; a project not bigger (shapes are still emptied at save)
- [ ] no jump when a plant changes version in a slow fly-over
- [ ] `changes/0814.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._

