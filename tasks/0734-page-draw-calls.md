# 0734 – 3D page: big models turn smoothly (fewer draw calls)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0734-page-draw-calls` or the session's
**Started by:** lead, 15 Dec 2026 (0678 D, choice 3 ★, owner 14 Dec) · **Model:** Opus · effort High
**Area (files you own):** `fresing_render/web/fr_page.js` (what is drawn), `web/fr_tools.js` (picking, highlight, fade, slice), new
`web/fr_merge.js` if it helps; `core/web3d.py` (part ids, additive); one Heavy PC-check line in `pccheck/heavy.py`; tests
**Not:** `blender/web3d.py`, `blender/web3d_lead.py`, `fr_player.js` (0613a – 0613d), the look of the page
**Waits for:** nothing to start. **0613a is about to merge and adds 8 lines to `fr_page.js` (`jointValues`)**: merge `main` once it is in,
before your `[full run]`.

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Goal

A customer opens a page with a big machine and can turn it. Today every part is drawn by itself, so a ship of 23,840 parts takes
47,680 draw calls a picture.

## Background (0678, 4-core web machine, headless Chromium, software graphics – not the owner's PC)

- 25k ship page (Normal, 5.7 MB): **47,680 calls, 0.5 pictures a second**, opens in 7.1 – 8.1 s. Crane 20 calls, two-crane lift 276.
  Scripts: `tasks/0678/measure_page.js`, `ship_export.py`, `export_sets.py`; report §2 and proposal D.
- Exactly **two calls per part** on the ship, also with shadows off. 0678 did not find out why. Find that first – it may be half
  the gain.
- 0149 counted what merging could give on the old demo: ~4,000 → ~450 calls.
- The bundled three.js (`web/three-viewer.min.js`) already holds `BatchedMesh` and `InstancedMesh`.
- `page.drawInfo()` gives calls and triangles of a picture; `pickAt` / `partOf` in `fr_tools.js` find a part by walking up from the
  mesh hit to `userData.frPart`.

## Do

1. **Findings (an hour, in the report):** why two calls per part; which parts can never be merged because something moves or
   changes them alone (joints, lead motions and their followers, exploded views, tracks, hoses and cables, stock that is cut, screens,
   decals, the film). Measure the page today with 0678's script: crane, two-crane lift, overhead crane in the mill, 25k ship.
2. **Choose** between merged geometry with a part id per vertex, `BatchedMesh` (a part keeps its own matrix and can be hidden alone)
   and `InstancedMesh` for copies, or a mix. Decide with numbers from a small trial on the ship: calls, memory, time to open. Write
   the choice and why in this file before building it.
3. **Build it so that every function still works on a merged part.** Make the list from the code and test each one: click a part and its
   card, highlight and hover, hide / show only / fade, Slice and its caps, Measure (faces, edges, holes), the parts tree, looks and
   paint schemes, shadows, baked light, quality levels, the film, exploded views, lead motions, `fr_faces`. A part that starts to
   move leaves the merged set and comes back when it is at rest again – or is never in it; your choice, say which.
4. **Small pages must not get slower or bigger.** Merge only above a size you measured. The page's file does not grow by more than the
   part ids; memory on the ship does not grow (1.2 – 1.45 GB of Chrome today).
5. **The picture stays the same.** Compare before / after pictures of the test pages pixel by pixel; explain any difference (z-order
   of see-through parts is the likely one) and show it at 100 %.
6. **Old pages:** a page exported before keeps its own player code, so nothing to carry over; check that the Viewer's shared files
   (`tools/build_web_viewer.py`) still build.
7. A Heavy PC-check line `heavy.web3d_turn`: the stress model's page opened, calls and pictures a second as metrics, so the
   owner's RTX 3090 says what it really gives.

## Done when

- 25k ship: under 1,000 calls a picture at rest, and the pictures a second before / after (name the machine); no small page slower
- every function in 3 has a test on a merged part (`tests/test_web3d*.py` and the page tests' way of driving Chromium)
- before / after pictures compared; `docs/guide/100-scene/210-web3d.md` changed only where a user would notice
- function entry `changed="next"`, `changes/0734.md` with measured numbers only
- an **Owner's check**: PC check > Heavy > the new line, and turning the page of his biggest model
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

_Not started._
