# 0667 – gear area findings (independent review, main at 0.2.523)

Letters: W wrong, C crash, S slow, L Client view, U undo, O old project / fields, M missing entry, K cosmetic / words,
T test tests nothing. Line numbers are today's `main`.

#### 0551f gear pictures fixes (0.2.396)

1. **K** `fresing_render/blender/gear_pictures.py` (`_remove_old`) – an install from before 0.2.396 still deletes every
   other `v*` folder at its start (its old cleanup), and a `v1` folder with no `.used` marker is judged by the folder's
   own mtime. Only costs a re-draw of pictures, never wrong pictures. Suspected (reading).
2. **K** `fresing_render/core/lifting_pictures.py` `own_hash` – the cache signature is (path, size, mtime_ns): an own
   item's model edited to the same size with its mtime kept (copy tools that keep times) keeps the old key and the
   old picture. Edge case. Suspected (reading).
3. **K** a project copy of an item (`project:<name>`) gets its kind's picture, not one from its own model. Suspected
   (reading).

Checked and fine: the persistent timer + `is_registered` check, `_fail_key` (path, mtime, size) so a fixed file is
tried again, the eyes' count, folder clean-up only after 30 unused days; the cache is keyed by content (own_hash of
the model), not by memory address – the old 0551 finding is fixed.

#### 0545 the lifting-gear canvas, top-down (0.2.398)

1. **K** `fresing_render/blender/gear_nodes.py:423` – the canvas header is "Rating 3.15 t · load 2.5 t" with Units =
   Imperial (0536e did not reach this file); `:546` `f"{v:g} t"`, `:561/563` "Chain … mm" likewise. Proven
   (`proofs/test_hand_cases.py::test_put_on_words_stay_in_t_in_imperial`).
2. **K** `fresing_render/core/gear_layout.py:684` – the strip's tooltip "Bow shackle – WLL 4.75 t" in Imperial.
   Proven (`proofs/test_gear_list_words.py`).

Checked and fine: `GN.add` refuses while the lock is on, `_push` pushes one undo step per change, amber ≥ 80 % /
bad ≥ 100 % states.

#### 0546 the Lifting gear window (0.2.419)

1. **W** `fresing_render/core/lifting_set.py:119/136` (`rate`, used by `gear_window.put_on` and the canvas) – a 4-leg
   set at one hook is rated by EN's uniform-load method (2.1 x leg WLL at ≤ 45°), while the plan's own C3 check (study
   0180, `lifting.multi_leg` rigid = two legs carry) is used on the same sheet. Invented case B (5 t box, CoG 0.4 /
   0.2 m off centre, 4 legs 3.5 m, chain 10 mm grade 8): the window shows the set **green, legs 76 %**, the printed
   sheet's gear list says **76 %** and its C3 row on the same page says **104 % red**. The two numbers on one sheet
   contradict; the window gives no warning. (Real statics: largest leg 74.5 %, one leg slack.) Proven
   (`proofs/test_hand_cases.py::test_case_b_four_legs_off_centre_contradicts_c3`).
2. **K** `fresing_render/core/lifting_set.py:1075-1079` – case B's summary says "limited by chain leg A" while the
   Put-on words of the same set say "Leg A is slack": with equal legs the first leg is named the weakest. Proven
   (same test).
3. **K** `fresing_render/blender/gear_window.py:709` (and `:712` "used X %") – "The set carries 3.15 t – less than the
   load's 4.00 t" with Units = Imperial. Proven (`proofs/test_hand_cases.py::test_put_on_words_stay_in_t_in_imperial`).
4. **K** `fresing_render/blender/gear_window.py:1510` – hover in the window "Hole Ø76 mm – click: lifting point 1" in
   Imperial, while the main 3D view's hover says "Hole Ø2.992 in"; `:299`, `:466` ("Lifting point n: hole Ø… mm, plate
   … mm") and `ui_gear.py:53/137` the same. Proven (`proofs/test_hole_sizes.py`).
5. **K** stale place names "3 Lifting > Rigging / Load" – `ops_gear.py:56, 293, 319`, `gear_window.py:3, 654, 672`,
   `ui_gear.py:50`; `core/places.py` puts Rigging at "8 Lifting plan > Rigging". These texts should ask
   `places.where()`. Suspected (reading / grep).

Checked and fine: Ctrl+Z after every operator of the window in the real app (card, 4 picks – one step per point –,
Put on, Take off, Remove point): 26 / 26 checks, no crash (`proofs/app_undo_gear.py`); Client view: every gear
operator's poll asks `lock_on`, `window_pick` too, none has `fr_client_view`; hover on a big model goes through
`hover.look`'s box tree and a per-mesh hole cache.

#### 0547 the printed plan lists the lifting gear (0.2.429)

1. **W** `fresing_render/core/lifting_gear_list.py:41` `clean()` – strips any short word before a colon from the
   user's set name: "Skid: 4 legs" prints "4 legs", "AT-40: tandem" prints "tandem", "Job12:west" prints "west". Meant
   for "builtin:" / "own:" codes only. Proven (`proofs/test_gear_list_words.py`).
2. **K** `fresing_render/core/lifting_gear_list.py:177` – the branch without a mass says "{n} items" always: a set of
   the hook only prints "Lifting gear set – 1 items" (CLAUDE.md: `words.plural`). Proven (same file).
3. **K** the crane's own hook is counted as an item and listed as a gear row ("10 items" for 9 pieces of gear) –
   not lifting gear the plan's user brings. Proven (same file).
4. **K** `core/lifting_gear_list.py:56` `label()` – a chain's name becomes "Chain leg 0.394 in" in Imperial, while
   0536e's own rule keeps names (sizes in a product's name) metric. Proven (same file).
5. **T** `tests/test_lifting_plan_app.py:112/121` – comment "a code is never printed", but the test asserts the
   rigging line starts with "CH8-4L-10 – " (the code). It pins the opposite of what it says. Suspected (reading).
6. **M** `fresing_render/pccheck/lines/lifting.py` line `lifting.plan` – does not look at the gear list on the sheet;
   no PC-check line shows the printed gear list. Suspected (reading).

Checked and fine: every number in the gear list against hand calculations (tables below), metric and Imperial
(groups by a thin space from 5 digits), the hang's real leg forces and C2 / C3 rows, the PDF of an old project.

#### 0548 alike legs folded on the canvas (0.2.450)

Checked and fine (reading): folding only joins legs whose items and lengths are equal, the count shows; the use %
shown for a folded group is its weakest leg's. No finding.

#### 0605 own lifting gear groundwork (0.2.455)

Checked and fine: fields `FROwnGear.data / mesh / name / revision` (stamp), `FRLifting.own_gear` recorded in
`tests/data/compat/fields.json`; own_hash on content.

#### 0606 make your own lifting gear (0.2.466)

1. **K** `fresing_render/blender/ui_own_gear.py:49, 158, 210` and `own_gear.py:518` ("Ø… mm hole") – t / mm / m in
   Imperial (0536e's brief named these files; `git diff --stat v0.2.500 v0.2.501` touches none of them). Suspected
   (reading; same pattern as 0546 #4, which is proven).

Checked and fine: Ctrl+Z after `own_gear_remove` (after `own_gear_example`) in the real app: one step back, redo,
readable (`proofs/app_undo_gear.py`); own-gear operators carry no `fr_client_view` (refused in the Client view);
`frowngear.undo` (Ctrl+Z in the window) only where the window is.

#### 0607 your own lifting gear in a plan (0.2.471)

Checked and fine: `own_gear_keep / remove / use_newer` have UNDO; the project's copy is used by the plan's gear list.

#### 0608 a hole shows its own size (0.2.510)

Checked and fine: hand Ø from the mesh's vertices = the app's Ø (table below); `fr_axis_radii` falls back to the
line's radius when missing (older import caches). Proven (`proofs/test_hole_sizes.py`).

#### 0536e lifting texts in your units (0.2.501) / 0536k plan sheets in the project's units (0.2.517)

1. **K** 0536e did not reach the gear window, the canvas, the strip tooltip and the own-gear window (see 0545 #1–2,
   0546 #3–4, 0606 #1): with Imperial the plan sheet and Rigging say lb / in, the gear window next to it says t / mm.
   Proven for the window's words, canvas header, hole hover and strip tooltip.
2. **O** `fresing_render/blender/units_choice.py:245-276` (0536k `plan_once` from `_after_load`) – a new load-time
   conversion of projects saved before 0536k (writes `fr_plan_length` "mm"/"m"), added before the baseline, outside
   `core/compat.STEPS`; CLAUDE.md section 6 says no new upgrade code for older projects until the baseline. Harmless in
   effect (it only keeps the old sheet unit). Suspected (reading).

Checked and fine: an old project saved by 0.2.389's code (pump skid hung on AT-40 with chain 4-leg + shackle 4.75 t)
opens on 0.2.523 with no traceback: rigging words read, plan info and PDF (2 pages), Set the load, a card on the hung
load takes it off the hook as designed (`proofs/old_project_make.py`, `old_project_open.py`). All new gear fields are
in `fields.json`.

## Extra checks – hand calculations

Chain 10 mm grade 8, one leg WLL 3150 kg; EN uniform method: 2 legs × 1.4 (≤ 45°) / × 1.0 (45–60°), 3–4 legs × 2.1 /
× 1.5. Imperial: 1 kg = 2.20462 lb.

**Case A – 2 legs, 2.5 t box 3.0 × 0.6 × 1.0 m, CoG 0.4 m off centre, Put on the load**

| Number | App | Hand | Formula |
| --- | --- | --- | --- |
| Leg angles (Put) | 32.07° / 47.31° | 32.07° / 47.31° | atan(horizontal / vertical) from hook over CoG |
| Rating | 3.15 t | 3150 kg | 3150 × 1.0 (largest 47.31° > 45°) |
| Leg use | 79 % | 79.4 % | 2500 / 3150 |
| Shackle use | 53 % | 52.6 % | 2500 / 4750 |
| Master link use | 57 % | 56.7 % | 2500 / 4410 |
| Hang leg A / B | 1909.8 kg @ 33.70° / 1397.6 kg @ 49.31° | same | statics: ΣF = load, moments about CoG |
| Sheet C2 | 61 % | 60.6 % | 1909.8 / 3150 |
| Imperial: rating / load / master link / shackle | 6945 / 5512 / 9722 / 10 472 lb | 6944.6 / 5511.6 / 9722.4 / 10 471.9 | × 2.20462 |

Note: the same sheet prints leg 79 % (gear list, uniform method) and C2 61 % (real leg force) – both right by their
own rule, but not explained on the sheet.

**Case B – 4 legs 3.5 m, 5 t box, CoG +0.4 / +0.2 m off centre**

| Number | App | Hand | Formula |
| --- | --- | --- | --- |
| Largest leg angle | 39.22° (Put) / 40.04° (hang) | same | geometry |
| Rating | 6.615 t | 6615 kg | 3150 × 2.1 |
| Leg use (gear list, window) | 76 % green | 75.6 % | 5000 / 6615 |
| Shackle use | 50 % | 50.1 % | app's share rule |
| Quad master link use | 76 % | 75.5 % | 5000 / 6620 |
| Hang legs A / B / C / D | 1301 / 2313 / 0 / 2346 kg | vertical sum 5000.0 | statics, leg C slack |
| Largest real leg | 74.5 % | 74.5 % | 2346 / 3150 |
| Sheet C3 (rigid: two legs carry) | **104 % red** | 103.7 % | 5000 / (2 cos 40.04°) / 3150 |
| Imperial: quad set / rating / load | 14 595 / 14 584 / 11 023 lb | 14 594 / 14 584 / 11 023 | × 2.20462 |

With 2.5 m legs case B reaches 61°: the gear list says "–" with the reason (not rated) – fine; Hang on the hook is
still allowed then (C3 179 %), older behaviour.

**A hole's Ø (0608)**, `tests/data/test_round_faces.step`

| Part | App (window / hover) | Hand (vertex distance to axis × 2) | Imperial |
| --- | --- | --- | --- |
| LUG | Ø40.4 mm (faces 40.4 / 80.0) | 40.4 mm | main view right, window "mm" (0546 #4) |
| PADEYE | Ø76.0 mm (its line's R120 end not used) | 76.0 mm | main view "Ø2.992 in", window "Ø76 mm" |

**Ctrl+Z (0565 rule)**: real app, Blender 5.2.3 under xvfb – card, 4 picks, Put on, Take off, Remove point,
own_gear_remove: each changes the project, one Ctrl+Z puts it back, redo again, no crash: 26 / 26.

## Fix rows

| Files | Findings | Model · effort |
| --- | --- | --- |
| `core/lifting_set.py`, `blender/gear_window.py`, `blender/gear_nodes.py` | 0546 #1 (4-leg rating vs C3), #2 (slack leg named weakest) – decide with the lead which rule the window shows; at least warn when C3 is red | Opus · High |
| `core/lifting_gear_list.py`, `tests/test_lifting_plan_app.py` | 0547 #1 clean(), #2 plural, #3 hook as item, #4 chain name in in, #5 test | Sonnet · Medium |
| `blender/gear_window.py`, `gear_nodes.py`, `ui_gear.py`, `core/gear_layout.py`, `blender/own_gear.py`, `ui_own_gear.py`, `ops_gear.py` | 0536e #1 (units in gear / own-gear windows), 0546 #3–5 (units, place names via `places.where`) | Sonnet · Medium |
| `pccheck/lines/lifting.py` | 0547 #6 (gear list on the sheet) | Sonnet · Low |
| `blender/units_choice.py` | 0536k #2 (load-time step before the baseline) – lead decides keep or drop | Sonnet · Low |
| `blender/gear_pictures.py`, `core/lifting_pictures.py` | 0551f #1–3 (edge cases, picture only) | Sonnet · Low |
