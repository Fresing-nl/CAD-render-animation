# 0689 – Lifting ratings: rounded corners, basket, 4-leg sets

**Who:** worker · **Status:** done (0.2.531) · **Branch:** `claude/intelligent-planck-f0nhce`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `core/lifting_wrap.py`, `blender/lifting_wrap.py`, `blender/lifting_rig.py`, `core/lifting_set.py`, the C3 warning in `blender/gear_window.py` (that one place; 0690 owns the rest of the window after you), tests
**Not:** `core/lifting_sheet.py` / `lifting_path.py` (0691)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row A – slings 1, 2, 3, 4; gear 0546 #1, #2

## The owner's picks

- 0667 choice 1 ★: a 4-leg set whose balance point is off centre is rated as two legs carrying, in the gear window and the gear list too (the window is never greener than the sheet)
- 0667 choice 4 ★: the lifting numbers first

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each finding with a hand-worked number in its test (the report's proofs give the cases).
4. The gear window's colour follows the same rating as the plan's C3 row.

## Done when

- every case of row A by hand in a test; the plan-sheet numbers of 0664's two checked cases unchanged (or the change explained)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0689.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Changed (all on the branch, files of the Area plus the rating's callers):**
- **Slings 1 – rounded corners** (`core/lifting_wrap.corners`): a section's hull is read as flats and runs of short
  facet edges; a run between two flats is ONE corner of radius chord / (2 sin(step / 2)). Points that turn < 1e-3 rad
  (a slice puts them in the middle of a facet) are dropped first. No flat at all (a pipe) reads as before; a run of one
  edge or a step ≥ 50° gives sharp edges (a chamfer = two sharp edges, a sharp box = four).
- **Slings 2 – chain edge share / textile pads**: follow from 1 (EN 818-6 R ≤ d 0.5, R > d 0.7, R > 2d 1.0; pads when
  R < the sling's loaded thickness).
- **Slings 3 – basket**: `carried_by(hitch, legs)` = Σ T cos β / g for a basket (the 1.4 factor already holds the
  angle), Σ T / g otherwise – used by the window's words and Rigging's C4 (`blender/lifting_rig._wrap_results`).
- **Slings 4 – choke angle words**: 119.6° shows "119.6°" (a decimal from 119.5° to 120°), never "120° (below 120°)".
- **Gear 0546 #1 – 3 / 4 legs** (owner's pick 1 ★): `core/lifting_set.rate(multi=)` applies C3's own rule
  (`multi_factor`: rigid = 2 cos β, Equal share = n cos β, Share x 1.25 = n cos β / 1.25, never above EN's 2.1 / 1.5);
  the window (Put on), the canvas (`gear_nodes`), the plan's gear list (`lifting_plan.gear_of` → `lifting_gear_list`)
  read the project's 3 / 4 legs setting (`lifting_rig.multi_of`). Put on adds the line "3 or 4 legs on a rigid load:
  rated as two legs carrying it, as the plan's C3 row (8 Lifting plan > Rigging: 3 / 4 legs)".
- **Gear 0546 #2 – equal legs named as a group**: "limited by the 4 chain legs, two carry" (or "… the 4 chain legs")
  instead of one leg's name; a weaker shackle is still named.
- Also (slings finding beside row 1): the words page caches the spot check per mesh (`blender/lifting_wrap._SPOT`), it
  read the whole mesh at every redraw.

**Hand-worked cases (all in `tests/test_lifting_ratings_0689.py`, 46 tests; `_app.py`, 4 bpy tests):**
- Rounded box 200 × 100 mm, R 5 / 12 / 30 mm × 2 / 3 / 4 / 8 facets (12 cases): four corners, each within 15 % of R
  (8 facets: 3 %); on `main` the fine ones read as ONE pipe of R ≈ 190 mm, the coarse ones as 8 – 12 sharp edges.
  Chain d 10: R 5 → 0.5, R 12 → 0.7, R 30 → 1.0; round sling (t 7 mm): R 5 → pads, R 12 / 30 → none.
- Basket, 2 t round sling × 1.4 = 2.80 t … case C (β 30.97°): carried 2000 kg, use 47.6 % (main 55.5 %). Case D:
  3.90 t not red; 4.30 t red "carries 4.30 t: more than its rating in this hitch (4.20 t)" (main: 93 % red).
- 4 legs of 3.15 t at 30°: rigid 2 × cos 30° × 3150 = 5456 kg (main 2.1 × 3150 = 6615); case B off-centre 5 t: window
  use = C3's rigid leg use 104 % (main 76 % green beside C3's red); Equal share 2.1 × 3150, green.
- On `main` 33 of the 46 core tests and all 4 bpy tests fail.

**0664's two checked plan-sheet cases:** unchanged – both are 2-leg chokes on round slings round a pipe: no 3 / 4
legs, no basket, no flat-faced section; their tests (`test_lifting_wrap*.py`, `test_lifting_sheet*.py`) pass as they were.

**Tests changed:** `test_lifting_set.py` / `_independent.py`: 10 tests that check EN's uniform-load table (2.1 × for
3 / 4 legs) now say `multi="equalised"` – the default is C3's rigid rule now.

**Runs:** 3 runs on GitHub. (1) the `[full run]` (49309492871): green after re-running 2 real-app pieces that hung
in apt's package install for 15 min before any test (runner network, not the change). (2) the catch-up after `--land`
(49331518008): red in the precheck – `main` held a 6-cell row of 0350d in the 3-column Done table (TASKS.md line 663);
fixed on the branch. A TASKS.md-only push starts no run, so (3) a run started by hand on that commit (49332692247, full):
green after re-running suite 34 (`test_drag_is_no_slower_with_the_plan`, a known timing flake). `main` fast-forwarded
after merging one queue-only commit; main's own run publishes the release.

**Open points:**
- C3 rigid looks at no balance point, so the window rates EVERY 3 / 4-leg set as two legs carrying on a rigid load,
  centred ones too (the owner's pick named the off-centre one; the window now follows C3 exactly, so it is never
  greener than the sheet). A 3-leg set is treated the same.
- `lifting_snap.place_spreader` (a spreader's own legs) still rates with EN's table – not in row A.
- The CAD's own face radii (`faces=` of `corners`) are still not passed by the caller; the hull reading covers it.
- Slings findings 5 / 6 and gear #3 – #5 belong to 0690 (the gear window's words).
- No PC-check line or tour stop: no new function, the existing lines (lifting.gear_window, lifting.wrap) check the
  same buttons.
