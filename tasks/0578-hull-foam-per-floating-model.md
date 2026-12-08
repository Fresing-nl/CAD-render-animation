# 0578 – Hull foam per floating model: no white band across the sea when a wind park is loaded

**Who:** worker · **Status:** waits – after **0405** has merged (Sea lane: both change the sea in
`blender/surroundings.py`) · **Branch:** your own (`task/0578-hull-foam-per-model` or the session's)
**Started by:** lead, 8 Dec 2026 (0576's report, open point "an app bug (public)") · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/surroundings.py` (`_waterline` l. ~2338, `_measure_waterline`, the hull-foam strip
`_hull_foam_mesh` / `_hull_foam_arrays` l. ~2417–2479, the `hull_foam` role), tests; the guide's sea paragraph if it
describes the foam ring.
**Not:** the fine sea / FFT tiles (0404), the camera-following sea (0405), the sea settings UI, the Vessel deck's own
hull outline (kind other than SEA keeps `_measure_waterline` as today), the 3D page's sea (0407).

## Why

0576 (the private pitch set, 8 Dec) found: on the open sea the foam along a hull is drawn round **the convex hull of
every part within 0.6 m of the water**. With a wind park loaded that "hull" is ~2.5 × 3.1 km and shows as a long white
band across the sea wherever a view looks over the park's edge – strongest at night. The kit worked round it (Foam off
in those shots); the fix belongs in the app.

## The work

1. **Findings first:** which objects reach `_measure_waterline` on a model with a ship + three turbines (an invented
   test model – `tools/make_test_lay.py` or the stress set-up + a few monopiles; never the private vessel), and what
   "a floating model" is in the app today (a top-level model / root; a vessel; a fixed pile). Say in the report which
   rule you chose and why.
2. **One outline per floating model** (each top-level model that touches the water gets its own convex hull, ≤ a size
   that makes sense for a hull – say which); fixed things in the water (monopiles, jackets, quays) get **no** hull
   foam – at most a thin ring round each pile if the look needs it (measure and show it; the owner decides from the
   pictures).
3. The cache (`WL` / `WL_KEY`, task 0554) keeps working: one key per model or one key for the set of outlines – typing
   Hs / Tp must not measure again (0554's numbers in a test).
4. **Pictures** at 2560 px: the ship among three turbines at day and night (the views 0576 named), before / after,
   + 100 % crops at the park's edge – in the report **for the owner's OK before the claim** ("WAITING FOR YOU:
   pictures").

## Tests

pytest / real app: two floating models + three piles → two foam strips, none round the piles; a single ship = today's
strip bit for bit (same points); the cache key changes when a model moves, not when Hs / Tp change; the stress model's
foam time not slower than today (+10 %).

## Done when

- [ ] foam per floating model, none (or a thin ring) round fixed piles; no band across a park
- [ ] the owner's OK on the pictures; tests green on GitHub; merged with a version (CLAUDE.md 7)
- [ ] report: "In short", the rule chosen, pictures, numbers, "Open points"; TASKS.md: this row done

## Report (filled in by the chat that did the task)
