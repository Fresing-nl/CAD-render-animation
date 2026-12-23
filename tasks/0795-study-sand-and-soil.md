# 0795 – Study: sand and soil that move – trenching, digging, backfill, live in the 3D view

**PICKED by the owner, 23 Dec 2026: all ★ → 0861.**

**Who:** worker + the owner's PC · **Model:** Opus · effort High (a new solver, live) · **Status:** done – findings (the owner's two tests still open) · **Branch:** claude/festive-galileo-n1bzhb (prototype, never merged)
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

- [ ] step 1's numbers and clips from the owner's PC (open: the kit is with him)
- [x] `HELPER-API.md` on `main` in the first session
- [ ] the Live level moves in the real 3D view (clip) ✓, its speed measured on the web machine ✓ and on the owner's PC (open: second small test)
- [x] checked against known behaviour: the natural slope of a heap, a collapsing sand column
- [x] an independent subagent tried to break the prototype (tool jumps, scrubbing, a tool leaving the ground, two tools)
- [x] report: In short · clips per level · table of time and memory · recommended level per kind of shot · build tasks · at most 6 choices for the owner
- [x] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026. **State: findings complete except the numbers from the owner's PC** (two
small tests: `tasks/0795/kit/FresingSandTest-1.zip`, `tasks/0795/kit/FresingLiveSandTest-1.zip`).
**Page with the clips, the clickable mock-up and the choices:** `tasks/0795_page/index.html`.

### In short

- **Sand that follows the machine live in the 3D view works, on every PC, without an NVIDIA card and without a helper program.**
  It is a height field in plain NumPy: about 40 ms a picture for a trencher on the 4-core web machine (30–58 ms on different
  runs, 17–33 a second: just at the aim of 25).
- **Real sand lumps (Newton) work in a box that travels with the tool**, joined to the simple ground before and behind it. On the
  processor that is 0.75 s a picture: only for a card, or worked out before the render.
- **Recommendation: build the Live level first, for everybody.** It carries most shots, also rendered. Single grains come second, once
  the owner's card has given its numbers.
- **Not good enough yet:** in the project with the 11,000-part test model a picture takes 101–105 ms (10 a second; the model alone 21–42 ms).
- **Set-up: 2 clicks** (the part, "Moves the ground"), 4 with another soil kind.

### Clips per level (`tasks/0795_page/`)

| Clip | What | Still looks fake |
| --- | --- | --- |
| `view.mp4` | Live, the real app window while a joint is dragged (one picture per step, played at 25 a second) | one colour for all soil, black specks for loose grains |
| `dry.mp4` | Live, Cycles, dry sand | ridges too even, no dust |
| `tyre.mp4` | Live, Cycles, four tyres in wet sand | no sand on the tyres, track sides too clean |
| `sea.mp4` | Live, Cycles, under water with lamps and a cloud | the cloud is puffs on a rule, it does not flow round the frame |
| `grain.mp4` | Live + grains, Cycles, 56,000 lumps of 6 cm | heap soft and round; moving crumbs vanish when they stop |
| `fine.mp4` | Final, Cycles, 258,000 lumps of 4 cm | the same; the shape hardly differs from `grain.mp4`, so finer lumps alone do not buy much |
| `soil-*.jpg` | the five kinds | clay's lumps too round; mud too steep right behind the share |

### Tested and measured

Web machine: 4 cores, no graphics card. Test shapes: an invented trencher (share 0.8 m deep) and an invented carrier with four 1.2 m tyres.

| Level | Time a picture | Memory | Owner's RTX 3090 |
| --- | --- | --- | --- |
| Live, trencher, dry sand | about 40 ms (30–58; this machine's own speed swings) | ~300 MB for 60 m of trench, every step kept | second test |
| Live, trencher, clay | ~48 ms | " | " |
| Live, four tyres, wet sand | 65–97 ms | " | " |
| Live, dragging a joint in the real app | 30 ms (Lift), 58 ms (Travel) | " | " |
| Live beside the 11,692-object stress project, real app | 101–105 ms; without the sand 21–42 ms | " | second test (11,000 simple parts) |
| Live, 60 m of trench | 25 → 49 ms as it gets longer | ~300 MB | – |
| Live + grains, 56,000 lumps, box 3.4 × 3.75 × 1 m | ~0.75 s (processor, busy machine) | – | first test |
| Final, 258,000 lumps | 3.4 s (processor, busy machine): about 4 minutes for 3 s of film, plus the render | 1.2 GB in the helper | first test |
| Cycles, 960 × 540, 14 samples | 7–20 s on 2 threads | – | – |

The view itself draws with software graphics here, so pictures a second in the real window are only known from the owner's PC.
Other people's figures (1.5 million lumps at 8–12 a second on an RTX 4090) let me **expect** 15 a second or more for
50,000–100,000 lumps on his card. That is an expectation, not a measurement.

**In the real 3D view** (Blender 5.2.3 with the app, the app's own joints): drag, play, scrub back (frame 110 the same after going
to 40 and back), a changed path is noticed and read again, Ctrl+Z puts the sand back to where the drag began (up to 8 mm off,
a heap was still settling), redo exactly.

**Known behaviour**

| Check | Live level | Newton lumps (coarse) | Experiments |
| --- | --- | --- | --- |
| Slope of a heap | dry sand set 33°: 34.3–34.7°; gravel 38°: 39.2–39.8°; mud 6°: 7.9–9.8° (still creeping at the end of the test) | 16–21° on collapsed columns | 30–35° for dry sand |
| Round column, height 0.8 × radius: runs out by | 0.59 × radius | 0.62 | about 1.0 |
| Round column, height 2 × radius | 1.16 × radius | 1.61 | about 2.3–2.5 |
| Soil lost or won | none (1.00000) | +0.09 m³ over 3 m, about the share's own volume | – |

Neither spreads as far as real sand. The Live level has no swing; it only slides. The experiments' figures are **not checked at the
source** (the sites are closed to this session): a [talk by Hinch](http://www.damtp.cam.ac.uk/user/hinch/talks/FACM06.pdf) is quoted by a
search as 1.8 √a for tall columns, the rest is from memory. For trenches it does not matter; for a pile that is dropped it does.

**Independent tester** (a subagent that did not write the code): 21 findings, 14 fixed (sand leaking through a wide blade, slopes that
slid for ever, a changed key not read again, undo twice, long jumps, broken meshes …). It held: no broken numbers, soil books to
3·10⁻⁷ m³, the same path gives the same ground bit for bit, tile borders exact.
**Helper program:** 20 checks green on Linux, processor only; not on Windows or a card.

### What real trenching looks like

| Tool | What a viewer must see | Sources |
| --- | --- | --- |
| Plough | wedge-shaped ridges both sides, part falls back behind the share | [US 4655639](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/4655639), [US 12163311](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12163311) |
| Jetting | sand as soup, the trench fills again behind the swords, sight close to nothing | [Windpower Engineering](https://www.windpowerengineering.com/adaptable-cable-trencher-digs-in-soft-and-hard-seabed-soils/), [ISFOG 2025](https://www.issmge.org/uploads/publications/132/133/ISFOG2025-446.pdf) |
| Chain cutter | hard ground: narrow slot, straight walls, crumbs beside it; jetting does not work in clay or gravel | [ORE Catapult](https://cms.ore.catapult.org.uk/wp-content/uploads/2018/02/Overview-of-the-offshore-transmission-cable-installation-process-in-the-UK.pdf) |
| Bucket, dredge pipe | soil fills the bucket and pours out; a funnel round the pipe | general knowledge, no source read |
| Tyres and tracks | tread print, raised sides, deeper in soft ground | " |
| Walls | clay stands up to 53°, sand 34° for safe slopes | [OSHA](https://www.osha.gov/otm/section-5-construction-operations/chapter-2) |

These were read as search extracts, not as whole documents.

### Which level for which shot

| Shot | Level |
| --- | --- |
| Whole machine, long trench, drive-by, tracks | Live |
| Under water | Live + cloud |
| Close-up of the share, 2–5 seconds | Final |
| Trying a movement with real lumps | Live + grains (NVIDIA card) |
| Bucket that lifts and pours | Final; the Live level cannot lift soil |

### Without an NVIDIA card, and the helper

Without a card: the Live level, all five kinds, renders and films. The "Single grains" row says in one grey line why it is not there.
The sand engine (Newton + Warp, 146 MB, both Apache-2.0) is fetched by itself the first time somebody ticks Single grains, into
a folder of its own, checked by its fingerprint; the Live sand keeps moving meanwhile. **It reaches the network:** `docs/COMPANY-USE.md`
needs a row, and a company can switch it off.

**Honesty label:** "Looks right. Not a calculation of trench depth, forces or stability."

### Two findings for the rest of the app

1. **Changing any mesh's data from Python costs +65 ms a picture in an 11,500-object project**, however small the mesh (the real app about
   +110 ms). The sand avoids it: heights go into small pictures that a Geometry Nodes tree reads, and the object is nudged by a
   millionth of a metre: about +1 ms. **Milling and coolant liquid could gain the same.**
2. Writing in `frame_change_post` makes Blender update the scene twice; writing in `frame_change_pre` does not.

### Build tasks (proposal)

| # | What | Model · effort |
| --- | --- | --- |
| A | `core/soil.py`: the Live ground with tests; squares that grow with the tool; "takes soil away", "falls in again", hard ground | Opus · High |
| B | In the app: "Moves the ground" on a part, sand made by itself, terrain as the ground, picture drawing, undo, changed paths, render queue, model update; guide, tour, PC check; **first job: the 101 ms beside a big model** | Opus · High |
| C | The look: five kinds, crumbs, dust, wet sand, cloud (with 0796) | Opus · Medium |
| D | Helper program, sand solver, quiet download, Windows and the card (with 0796) | Opus · High |
| E | Final level: bake on disk, queue, bucket that lifts soil | Opus · High |
| F | The drawing trick for milling and coolant liquid | Opus · High |

A → B → C first; D and E after the owner's numbers; F on its own.

### Choices for the owner (★ = recommended; on the page with a Copy button)

1. Built first: ★ a Live for every PC, grains after the test numbers · b Live only · c all three at once
2. Switching on: ★ a click the part, tick "Moves the ground", sand made by itself · b make the ground first, then pick the part
3. The sand engine: ★ a by itself at the first "Single grains" · b ask first · c in the installer
4. A changed movement: ★ a worked out again at once · b only at Build
5. Cloud under water: ★ a by itself, slider for the sight · b off until ticked
6. A trench under water: ★ a stays open, slider "falls in again" · b fills about three quarters by itself

**Open points / follow-up tasks:**

- The owner's two tests (the first "Done when" item, and the Live speed on his PC) are open.
- Limits of the prototype: tools of several metres pile up too high; at most 128 tiles, about 126 m of trench; a diagonal trench is
  slower; a tool hidden in the view or renamed after the start is missed; left and right of a trench differ up to 5.6 cm; Solid
  view's object outline draws a line round every tile; about 20 ms of the 101–105 ms are unexplained.
- The seam of the box is hidden by blending over 0.8 m at each side; the solver's own 0.45 m showed the edge as a 2 cm step.
  The clips do this when rendering; the build has to do it in the box itself.
- Not tried: the render queue, a hollow bucket, a real Windows run of anything here.
- Prototype: branch `claude/festive-galileo-n1bzhb`, `tasks/0795/proto/`. No app code changed, no GitHub test run needed.
- Subagents: one independent tester, one page reader (its sites were closed). Model and effort (Opus · High) were right for a new solver.
