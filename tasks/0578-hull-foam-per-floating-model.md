# 0578 – Hull foam per floating model: no white band across the sea when a wind park is loaded

**Who:** worker · **Status:** done 11 Dec 2026 – 0.2.462 (owner's OK on the pictures 10 Dec) · **Branch:** your own (`task/0578-hull-foam-per-model` or the session's)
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

**In short.** The hull foam now goes round each floating model on its own. Turbines, the substation and anything else
that stands on the seabed get none. In the public demo "Vessel in a wind park" the foam outline was 2,536 × 3,111 m
with the old code (0576's band, also in the public demo). Now it is 142 × 42 m, the ship's own strip. A lone ship gives
the same strip as before, point for point (1,529 points, the same bytes). The old band also left the ship itself with
no foam along its side. Now it has its strip (night pictures).

**Findings (step 1).**
- Every visible part with a point or an edge within 0.6 m of the still water reached `_measure_waterline`. In the demo
  that is the ship's hull and every monopile, J-tube, ladder and boat landing of the park. The park is one model
  (764 parts).
- Before this task the app had no rule for "floating". It did have two marks that say "fixed":
  - `build.PROP_SCENERY` on the demo's park (task 0166);
  - vessel motion's **Still** mark (`add_marks(..., "STILL")`, also on the demo's park). Every model root rides on
    the vessel's motion, and so does the hull foam. Foam round a Still pile would have rolled with the ship.

**The rule chosen** (`surroundings._measure_waterlines` / `_floating_hulls`):
1. Leave out parts of scenery and of anything marked Still.
2. Group the waterline points **per model**. Within a model, join the parts whose waterlines lie within **5 m** of
   each other (`FOAM_GAP`). A part's own points always stay together: a hull side drawn as one long face has
   crossings 50 m apart.
3. A group is **fixed** when its widest part reaches deeper under the water than **1.5 × its own width**
   (`PILE_DEPTH`). Examples: a monopile (Ø 8 m, 30 m deep), a jacket leg, a wire going down. A ship is much longer than
   it is deep, so it floats.
4. A group longer than **500 m** gets no foam (`HULL_MAX`; the largest ships are ~460 m).
5. Each group left gets its own convex hull. The largest is the **main hull**, which the wake, bow spray, bow
   direction and vessel work read as before. The foam strip is one mesh with one ring per hull.

Why: unmarked turbines need no mark from the user (the depth test catches them), and the existing marks are kept
working. Fixed piles get **no** ring. A thin ring was not made: in the pictures the water round the piles looks right
without one. Owner: say so if you want one.

**Cache (0554).** The outlines are kept on the surroundings' root: `fr_wl` (all points) + `fr_wl_n` (points per ring,
a new derived key in `tests/data/compat/fields.json`). The key now also holds the Still marks and a rule number, so a
project saved with the old single outline measures once again. Typing Hs / Tp reads no part (tested with two models).
Moving a model measures again.

**Numbers.**
| What | Before | After |
| --- | --- | --- |
| Demo "Vessel in a wind park" (small form), foam outline | 2,536 × 3,111 m, 119,185 points | 142 × 42 m, 2,970 points |
| Test ship alone, foam strip | 1,529 points | the same 1,529 points, same bytes |
| Test ship + three Ø 8 m piles (one model or three) | 1,221 × 824 m | the ship's strip only |
| Waterline measure, synthetic 11,000 parts (2,000 legs crossing the water), web machine, median of 9 | 0.35 / 0.38 s | 0.30 / 0.31 s |

The waterline is faster because piles no longer get a convex hull. I did not build the real 11k stress model; the
synthetic model has the same part count.

**Pictures** (`tasks/img/0578/`, 2560 × 1440, Cycles 16 samples, web machine, the public demo):
- `day_park_before / _after`: "Park overview" at 12:00. The white line across the park is gone.
- `day_turbine_before / _after`: "Beside turbine A". The teal slab is in both; it is the sea's cut-away water box, not
  foam (see Open points).
- `night_park_before / _after`: the demo's "Park at night" shot.
- `night_ship_before / _after`: "Open sea" at night. Before, the ship had no foam; after, its strip.
- 100 % crops: `crop_park_edge_*` (the band's edge by a turbine) and `crop_ship_night_*` (the hull side).

**Tests.** `tests/test_hull_foam_models.py` (6 tests):
- a lone ship: the same strip, point for point;
- ship + workboat + three piles: two strips, none within 50 m of a pile;
- a park as one model: no band;
- scenery and Still models get no foam;
- Hs / Tp read nothing, a moved model measures again;
- the 500 m limit.

Run locally: `test_sea_in_place`, `test_vessel_work`, `test_sea_horizon`, `test_workboat_hull` (63 passed) and
`test_sea.py`'s foam tests. GitHub lane run 48277185345: green (22.9 min). The full run comes with the version.

**Open points.**
- The demo's cut-away water box shows as a flat teal slab at the water from some views ("Beside turbine A", "Open sea":
  `FR Sea: cut-away water`, 246 × 126 m). It is in the old version too and outside this task; flagged for the lead.
- A ship moored within 5 m of a pile of the **same** model is one group. The depth test then follows the widest part
  (the hull), so the foam goes round both.
- No PC-check line or tour stop: a fix of an existing look.

### Merge (11 Dec)

- Owner's OK on the pictures: "OK merge 0578" (10 Dec). Version **0.2.462**.
- Runs: lane 48277185345 green; `[full run]` 48637539595 green (61 jobs); the claim was held by other tasks for ~7 h
  (0548 → 0585c → 0600 → 0652 → 0572e → 0585e → 0605 → 0609 → 0654); merge run 48719908305 ran full (main had changed CI
  files) – one piece red twice on `test_lifting_path_app::test_drag_is_no_slower_with_the_plan` (0.456 ms vs a limit of
  0.453 ms); the same test on main measured 4.4–4.6 % of its 5 % limit here, so a noisy time box, not this change:
  re-run of that job green. Main fast-forwarded to 0b37139 (plus main's task-list commits).
- **Open point for the lead:** the owner asked what the demo's cut-away sea box ("FR Sea: cut-away water", 150 × 30 m
  behind the stern) is for now that the cable-lay equipment is private. Answer given: a leftover of the cable-lay demo
  that still shows turbine A's seabed cable and the two under-water cameras; options offered – remove it, shrink it to
  turbine A's foot, or fix how its top draws. No pick yet.
- **Open point:** `test_lifting_path_app`'s 5 % time box is at its edge on 0583d's pieces (4.0–4.9 % on a web machine).

