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

**Built (26 Dec 2026), waits for the owner's OK on the pictures.** Opus · High.

**The switch** (`core/close_up.py` the rule, `blender/close_up.py`, hand-over note `tasks/0918/CLOSE-API.md` on `main` since the first hour):
- Fine shapes are made only for a picture or film, shared by all copies, taken out after it (also after a stop, an error, a save, an
  undo, a paste). A thing gets one when a picture point covers ≤ 2 mm of it and it is ≥ 100 points long: at 1920 × 1080 a trolley from
  about 4 m, a shackle from about 2 m, twice as far in 4K. One level for a whole shot.
- **5 Scene & Render > Image size & render > From near:** Up to Close-up / Normal, Plants, the clicked thing by hand (Automatic, Close-up,
  Normal, Light), **Show in the view**. A load's gear: **Detail** under 8 Lifting plan > Rigging.
- The same level in Cycles, EEVEE, the queue, Quick look, the instructions, a saved scene. The 3D page takes Normal or Light.
- **How worn (owner, evening of 26 Dec; `tasks/0921/WEAR-API.md`):** the materials have no wear of their own. How much is the thing's own
  numbers, read on the thing that shows the shared shape: two copies, one new and one worn, tried in Cycles and EEVEE. No numbers = brand new.

**The two:** shackle about 38,600 triangles (limit 40,000), tool trolley 117,374 (limit 120,000).

**Measured (4-core web machine, processor only, 960 × 540, 32 samples; not on a graphics card).** Measured with the first materials;
those with the wear numbers were not timed again.

| | before | after |
| --- | --- | --- |
| Hall, 60 things, 5 trolleys near: render | 11.9 s | 15.4 s |
| – preparing (time to the first picture) | 0.02 s | 0.60 s |
| – peak memory | 575 MB | 667 MB |
| Lift with all its gear, 1 shackle near: render | 24.2 s | 26.6 s |
| – preparing | 0.07 s | 0.29 s |
| – peak memory | 1,226 MB | 1,248 MB |
| A frame while playing beside 11,500 parts | 47 ms | 51 ms (noise: nothing of it is there while playing) |

**Independent tester** (a subagent that did not write the code): 12 faults, no crash. Fixed, most with a test: edited things came out as the
app's own shape; X-ray, Fade and own colours were lost; "Automatic" stuck on Normal; a paste with the button on left a fine shape in the
scene; Convert to Mesh emptied the thing; old colour after a change; a long film missed a short visit; Quick look and queue differed for a
square film with Crop; leftovers after a failure; copies written without a save. Its scripts for the edited, pasted, undone and converted
things were run again on the fixed code, in the real app too.

**Left open:** a graphics card and Windows (his PC); a real Esc; plants have no shape yet (0818c); things in a collection instance or only in
a second view layer stay Normal; 101 different shackle sizes near at once took 28 s to make; choosing Light while **Show in the view** is on
shows after it is off; things begin brand new until 0921b gives them "Nearly new".

**From real ones** (looked at, no picture or badge kept): tool trolley – Hazet
<https://uk.rs-online.com/web/p/tool-chests-tool-cabinets/0644758>, Bahco <https://uk.rs-online.com/web/p/tool-chests-tool-cabinets/1762441>,
Bott <https://uk.rs-online.com/web/p/tool-chests-tool-cabinets/0659256>. Shackle – Crosby
<https://www.thecrosbygroup.com/wp-content/uploads/catalog/2022/en-US/36.pdf>, pewag
<https://shop.pewag.com/it/downloads/download/pewag-shackles-brochure-en>, EN 13889
<https://knowledge.bsigroup.com/products/forged-steel-shackles-for-general-lifting-purposes-dee-shackles-and-bow-shackles-grade-6-safety>.
