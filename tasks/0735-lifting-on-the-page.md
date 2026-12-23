# 0735 – The lifting gear on the 3D page

**Who:** worker · **Model:** Opus · effort High · **Status:** done (22 Dec) · **Branch:** `claude/funny-goodall-jf3aua`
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

- [x] lifting plan, slings round a part, own gear and a two-crane lift compared with Blender at five slider positions: at most 1 mm off, in the Python twin and in a real browser
- [x] looks of the gear kept (the colour that tells a sling's capacity too)
- [x] a hidden part or hidden gear stays hidden on the page; the travel check still works
- [x] an independent subagent tried to break it (hidden crane, exploded view, a model update, two lifts in one project)
- [x] PC-check line `web3d.lifting`, tour stop, function entry, guide; `changes/0735.md`; full run green, report, queue for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026, branch `claude/funny-goodall-jf3aua`. Opus · High – right: most of
the time went into places (what rides on what) and into the independent tester's faults.

**What changed:**
- **The hook (0736 uses it):** a module of `blender/` with a line `WEB_PARTS = web_objects` hands its own objects to the
  export, one with `WEB_LEFT = web_left_out` says in words what cannot go along (in the line under Export…). Found by
  name; `web3d.py` names no lifting module. Used by `lifting_rig.py`, `lifting_rope.py`, `lifting.py`,
  `lifting_multi_sets.py`.
- **On the page:** shackles, legs, master links, slings round a part, spreaders, own gear, box loads, crane mats, the
  multi-crane beam. **No sling changes shape in the app** – every piece only moves and turns – so all are normal parts of
  the page; no page script changed, none is drawn per moment.
- **Lighter slings:** a sling has a near and a far shape; the page takes the near one, and the far one once the near
  shapes together pass 60,000 triangles (`web3d_drawn.one_level`).
- **Said, not shown:** the slings of a lift with more than one crane – the app does not draw them.
- **Older faults fixed on the way** (also on `main` before): the load of a *hidden* crane was up to 419 mm off on the
  slider; a part with a user's own bevel or thickness stayed hanging when a slider moved; mesh copies stayed in the project when
  an export stopped with an error.
- PC-check line `web3d.lifting`, tour stop `lifting_page` ("Swing the beam" in the set `lifting_wrap_spreader`), function
  `web.lifting`, guide section "The lifting gear on the page", `changes/0735.md`.

**Tested and measured** (web machine, 4 cores, no graphics card):
- Six lifts – lifting plan, slings round a part, the same under a spreader, one sling over two padeyes (0655e), own gear,
  two cranes – against Blender at 10 / 30 / 50 / 75 / 100 % of the slider: every piece ≤ 1 mm in the Python twin and in
  headless Chromium (GitHub's Linux runners have no browser: there the browser half is skipped). PC-check line: worst
  0.03 mm.
- Also tests: capacity colour, hidden gear / crane / load, load set down, exploded view, Film with a fade-in, two lifts, the
  project unchanged by an export, the travel check's grey.
- **Page before → after** (file KB · triangles · parts): lifting plan 1863 → 1895 · 41,629 → 42,853 · 89 → 98; slings round a
  part 1805 → 1997 · 37,335 → 49,171 · 66 → 68; with spreader 1807 → 1935 · 37,335 → 46,675 · 66 → 72; own gear 1801 →
  1831 · 36,799 → 38,331 · 63 → 70; two cranes 1811 → 1827 · 99,130 → 100,878 · 147 → 148. Export time the same (3–4 s).
- **Pictures per second** while the page turns, drawn by the processor, 640 × 400, 2 repeats: slings round a part 17 → 16,
  with spreader 17 → 15. On a graphics card: not measured.
- **Independent tester** (one subagent that did not write the code): 7 findings on the page. Fixed, each with a test: gear hidden at
  the export frame was missing in the Film, the hidden crane, gear with a modifier, the leaked copies, the lost "not
  shown" line after renaming the load. Left: the first two open points. It also tried a model update (≤ 0.20 mm), two
  lifts (≤ 0.37 mm), exploded views (≤ 0.48 mm). Not tried: a lead motion made of several, halls and decks around the lift.
- **GitHub runs:** three full runs. 50949192312: 1 test of 162 jobs red – `test_part_with_other_modifiers` expected a part
  with a user's subdivision to be sorted as a still shape; it rides along now, so that expectation was changed (shape
  check kept, its place per frame added). 50951714817: all green, 13.6 min.
  50960678332: all green, 12.7 min – needed because 0772, 0623d and 0754 merged meanwhile and clashed in the tour list.

**Open points / follow-up tasks:**
- Merge train: `tests/data/tour_dump_0585d3.json` stores every tour stop's running number, so **any two tasks that each add
  a stop clash there** and the train sends the later one back (22 Dec: 0532e, 0657d, 0798 and 0797 clashed with `main` in
  it). Let the train write the file itself, or leave the number out of it.
- Lifting lane: after a **model update** the app itself draws the spreader, its top legs and the link **twice** (`FR
  spreader …` and `FR gear …`); the page copies it. On `main` too.
- Lifting lane: the rim of a **reeved hoist drum** is 1.1–1.5 mm off on the page (many turns; 0613a). On `main` too.
- Lifting lane: with **vessel motion** on, a load on a single crane gets the ship's motion twice (326–624 mm off), the
  multi-crane beam and the crane mats get none (301–640 mm). In the app itself, not the page.
- 0655 / 0656's area: slings and shackles of a multi-crane lift are not drawn by the app; once they are, the hook takes
  them along.
- With **Soft light** the slings are lit live, as hoses are.
- `test_web3d_film_blender::test_the_page_shows_blenders_camera` fails on this web machine on `main` too (0.996° at frame
  13); GitHub skips it (no browser).
