# 0918 – Close-up quality for everything that stands beside a machine

**Started by:** the owner, 26 Dec 2026, on the pictures of the spreader beams, the things in a workshop, the fittings outside and the trees: "Also higher quality looks for close-up shots, like for the vehicles different quality levels. Close-up should look very realistic."
**Who:** worker · **Model:** Opus · effort High (the switch, render time, memory) · **Status:** open – **can start** · **Branch:** the session's
**Two things in this file: the rule** (for every task that draws a thing) **and task 0918** (the shared switch).

## The rule

The levels are those of the vehicles (`tasks/0885-simple-and-detailed-vehicles.md`), with the same words. **Close-up comes above what is there;** today's near, light and far forms keep their names, places and limits.

| Level | Seen from | What it has |
| --- | --- | --- |
| **Close-up** | 0.5 – 5 m | everything a photo from there shows: edges with a real radius, gaps with depth, welds as beads, bolts with washers and thread, stamped plates, hoses and cables, wear where hands, chains and forks touch |
| **Normal** (near) | 5 – 25 m | today's |
| **Light, Far** | beyond | today's |

Triangles at most, Close-up – the lead's start, measure and change them with a reason:

| Thing | Triangles |
| --- | --- |
| Small (hand tool, vent, lamp, tap, clamp, sign) | 40,000 |
| Middle (hoist, bench, cabinet, hatch with ladder, hook block) | 120,000 |
| Large (spreader beam or frame, racking bay, hood with its pipe) | 250,000 |
| Tree or palm | 600,000 |

1. **Shape first, then the look.** Pieces of their own with a thickness and a gap, as 0885's section "Depth" says. The test is the grey picture: one mid-grey, low sun from the side; the pieces can be told apart by their shadows.
2. **The look close by:** no even colour over a whole surface. Paint with fine orange peel, chips and rust at edges, dust in corners, finger marks on handles, grain in wood; nothing that repeats or smears at 0.5 m.
3. **From real ones:** sizes and build from real things, two or three sources each, named in the report. No maker's badge or name, no reference picture in the repository.
4. **No two alike:** small seeded differences in wear and place, as today.
5. **Size, place and moving parts are the same at every level:** changing it moves nothing.
6. **Pictures for the owner's OK:** each kind from 1 m and from 3 m beside today's form, the grey picture of the same, and one whole scene. Large enough to judge: at least 1,600 px wide.

## Task 0918 – the shared switch

Props, a workshop's things and fittings, lifting gear and plants each choose between near and far in a way of their own (`fr_lod` with "FR prop detail"; the plants' scatter; two forms in one object for the gear). None knows Close-up.

1. **One small module** that gives a thing a Close-up form: who draws it, when it is made, when it is shown. The kinds above only hand it a function. **Never made while modelling:** a Close-up form is made and loaded when a picture or a film needs it, shared by all copies, dropped again after.
2. **Which level:** by size in the camera's picture (pixels, not metres), for the whole shot, so nothing jumps inside a shot. Automatic, and per thing Close-up / Normal / Light by hand; for a slow PC "Nothing better than Normal" for the project. The words and the rule are 0885's section 0885b; that task takes this module for the vehicles.
3. The 3D view shows Normal at most, unless asked. The 3D page takes Normal or Light.
4. Cycles, EEVEE, the queue, Quick look, a saved scene and a render on the server give the same level.
5. **The hand-over note early on `main`:** `tasks/0918/CLOSE-API.md`. Four sessions draw Close-up forms right now and wait for it: 0818c, 0825c, 0860c, 0860d.
6. **Prove it on two:** today's toolbox trolley (0155) and one shackle (0825a), both drawn at Close-up by this task.

**Measure** (web machine): a hall of 60 things with 5 at Close-up, and a lift with all its gear: time to the first picture, render time, memory, a frame while playing beside 11,500 parts, before and after.
**An independent tester:** a camera that flies past, two cameras, a thing copied, deleted, undone, changed while its Close-up form is there, a render stopped half way.
**Not:** the vehicles' own files (0915 is moving them), the shapes of the four tasks named above.
**Done when:** the numbers above · pictures of the two **for the owner's OK ("WAITING FOR YOU:")** · guide, tooltip, PC-check line with a Heavy one, tour stop · one green `[full run]`, `changes/0918.md`, report, queued.

---

## Report (filled in by the chat that did the task)
