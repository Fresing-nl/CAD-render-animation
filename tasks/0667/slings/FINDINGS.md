# 0667 – slings round a part (0602, 0603, 0604a–f): findings

Reviewer agent "slings", 13–14 Dec 2026, 4-core web machine, `main` 0.2.523 + task files (`51eddc8e3`); core in plain
Python, the app in Blender 5.2.3 as a Python module (no real-app run – the real-app Ctrl+Z tests of 0604c / d / f were
read, not re-run). Proofs in `proofs/` (the worker re-ran `test_hand_calcs.py`: 6 passed, 5 xfailed).

#### 0602 slings round a part: the core (0.2.460)

1. **W – a basket's use and its red "carries more than its rating" count the leg angle twice.**
   `core/lifting_wrap.py:1048` hands `rate_wrap` `carried = sum(leg tensions) / g`; `blender/lifting_rig.py:857–860` makes
   Rigging's C4 use from the same sum. The basket factor (1.4 for 5° < β ≤ 45°, EN 1492 / EN 13414-1) already holds the
   angle (1.4 ≈ 2 cos 45°): M × WLL is the MASS the basket may lift. So the use is 1/cos β too high (+16.6 % at 31°,
   +41 % at 45°). Box 400 × 400 × 2000, 2000 kg, 3 t web sling 2 m in a basket (β 31°): app 55.5 %, standard 47.6 % (the
   plan's gear list, `LS.rate`, says 47.6 %). At 3900 kg (93 % by the standard): red "Sling A carries 4.55 t: more than
   its rating in this hitch (4.20 t)", Put on blocked. Chokes are right. **Proven** (`proofs/test_hand_calcs.py`
   `test_C_…`, xfail `test_D_…` ×2).
2. **W – a part whose corners are all rounded and finely faceted reads as one round part; its edges are never checked
   (unsafe side).** `core/lifting_wrap.py:473` (`corners`): every hull vertex turning < `SMALL_TURN` 30° (`:82`) is "part
   of a round"; when no vertex turns more (a box / RHS with four rounded corners in ≥ 3–4 facets a quarter: the
   importer's draft 28.6° and fine 22° steps) the whole outline is one run → "a pipe" R ≈ 190 mm, `is_round` True; `:779`
   then finds no edge. A 10 mm chain over R 12 mm corners keeps 1.0 (EN 818-6: 0.7 – 43 % too high); a 2 t round sling
   (7 mm) on R 5 mm corners asks no edge protection; a basket says "A single basket round a round part can roll".
   2 facets a quarter gives 0.5 everywhere (also at R 30 mm, where 1.0 is right). `corners(faces=)` exists but
   `prepare` (`:880`) never passes the CAD face radii (0608's `fr_axis_radii`). **Proven** (`test_E_edge_table`, xfail
   `test_E_chain_over_a_12_mm_round_corner_is_rated_0_7`, `test_E_textile_on_a_5_mm_round_edge_needs_protection`).
3. **K – "The choke angle is 120° (below 120°)".** `core/lifting_wrap.py:771` at 119.6° (rated 87 %). Rarely reached:
   with one hook the load turns till the choke is on top again (`test_B0_…`: back to 120.00°). **Proven** (xfail
   `test_B_words_just_below_120`).

Checked and fine: the frictionless choke is 120.000° on 12–96-sided pipes Ø168–610; the hand cases A and B below; the
basket band; pads turn the edge line green; Imperial words; never the word "safe".

#### 0603 slings that look real (0.2.464)
No finding (not deep-reviewed: drawn from 0602's path; 0603 had its own independent tester). 0604a's "nothing of the
sling inside the pipe's section" test passes `outline=`.

#### 0604a the app's API (0.2.470)
4. **S – the words page reads every end's whole part mesh at every redraw.** `blender/ui_gear.py:221` (`draw_end`, drawn
   while a round-part end is selected) → `lifting_wrap.check_spots` (`blender/lifting_wrap.py:454–468`) → the core's
   `spot_distance` over all triangles of EVERY end's part, each redraw: 2 full passes a draw
   (`test_words_page_redraw_reads_every_ends_part_mesh`); one pass on 64,128 triangles (the Stress model's largest
   part's size) 44 ms → ~88 ms a redraw with two slings (`time_spot_distance.py`). Keep it per (set text, spot, mesh) or
   work it out at the changes that can alter it. **Proven** (count + core timing; the redraw itself not timed in the
   real app).

Checked and fine: a REAL model update (`fresing.import_step(update_root=…)`) with a sling put on – moved by its placement:
followed and drawn again 0.3 m over; renamed: kept, drawn again; removed: red, taken off; shortened under the spot: amber
"pick the spot again", taken off; geometry moved inside the part: amber, taken off (`test_model_update_with_a_wrap_put_on`
×5). `FRLiftWrap.*`, `FRLiftLoad.wraps`, key `fr_wrap` in `fields.json`; no new enum; the mesh cache dropped at load and
at a model update.

#### 0604e hang on the hook / Rigging / plan (0.2.487)
Finding 1 shows here (C4 use, `lifting_rig.py:857–860`). Checked and fine: crane hook + mass × contingency; the lift
path moves only the hook; two cranes / a spreader refused in words; Rigging's row in Imperial via `ut.t`.

#### 0604d the end's settings (0.2.488)
Checked and fine: `gear_end_set` / `_balance` / `_repick` plain UNDO operators, refused in the Client view, page greyed;
`ui_test_gear_end.py` undoes each (read). Note: "Choke point: Where I put it" only turns the hung load (one hook) – it
never changes the rating (`test_B0_…`).

#### 0604c pick where a sling goes round a part (0.2.489)
5. **K – the Put on sentence.** `blender/ops_gear.py:343` prints `rating … t` in any units ("On the load: tilt 0.0°,
   rating 1.60 t" in Imperial); for wraps that is `min` of one sling's WLL in its hitch (`gear_window.py:754`), while the
   canvas summary of the same set says "Rating 2.24 t · load 1.15 t · limited by round sling A" (`gear_nodes.py:423`,
   also hard "t"). 0604f's open point, still open. **Proven** (`test_put_on_sentence_and_imperial_words`, xfail
   `test_put_on_sentence_follows_the_units`).
6. **M – the end's dot never shows the sling's checks.** `gear_nodes.rated()` has no caller on `main`
   (`gear_window.put_on_wraps` does not call it). 0604b / 0604f open point. **Proven** (grep).

Checked and fine: hover / click are not modal (the hover's invoke returns PASS_THROUGH, writes module state only; the
click pushes one undo step after its change – the 0565 rule); Client view refused; the hover throttle above 20 ms.

#### 0604b Round a part + Web sling on the canvas (0.2.490)
Checked and fine: the refusal words in one place; the gear list rates a basket as the standard does (47.6 % in case C).

#### 0604f visible: test model, tour, PC check, guide (0.2.500)
Checked and fine: the tour stop / PC line judge hung, 2 rows, 2 drawn, angle 100–180°, tilt < 3°, C4 not red; the
function entry, the anchor `lifting-wrap`; the guide text matches the app.

## Hand calculations

**A – 2 round slings 2 t × 3 m choked round a pipe Ø300 × 3 m, 1200 kg, at x = −0.9 / +0.6 (CoG 0), hook over the CoG.**
R' = r + t/2 = 153.5 mm; choke point R'/sin 60° above the centre; loop = 2 R' cot 60° + 300° arc = 0.981 m; leg = 3 −
loop; hook over the chokes' middle → tilt = atan(0.15 / (z_hook − r)); statics T_A d_A + T_B d_B = (0, m g).

| Number | App | Hand |
| --- | --- | --- |
| tilt | 4.1806° | 4.1812° |
| leg A / B angle | 25.979° / 17.619° | 25.987° / 17.625° |
| tension A / B | 5.165 / 7.475 kN | 5.166 / 7.476 kN |
| choke angle | 120.000° | 120° |
| factor · WLL | 0.80 · 1.60 t | 0.8 × 1.0 · 1.60 t |
| use A / B | 32.9 % / 47.6 % | 32.9 % / 47.6 % |
| Imperial | "choke 0.8 × 4409 lb = 3527 lb" | 1600 kg = 3527 lb |

**B – choke angle below 120° (`rate_wrap`, 3 t round sling, 1500 kg):** 100° → 0.696, 2088 kg, 71.8 %; 75° → 0.592,
1776 kg, 84.5 % – app identical.

**C – 3 t web sling 2 m in a basket round a box 400 × 400 × 2000, 2000 kg.**

| Number | App | Hand |
| --- | --- | --- |
| β | 30.964° | 30.969° |
| leg tension | 11.436 kN | 11.437 kN (m g / 2 cos β) |
| factor · WLL | 1.4 · 4200 kg | 1.4 · 4200 kg |
| carried by the hitch | **2332 kg** | **2000 kg** |
| use | **55.5 %** | **47.6 %** |
| edges | amber "edge of 0.7 mm … (6 mm)"; pads: green "Edge protection on the 4 edges" | sharp corners < 6 mm |
| Imperial | "basket 1.4 × 6614 lb (legs up to 31°) = 9259 lb", "edge of 0.027 in … (0.236 in)" | |

**D – the box at 3900 kg:** standard 93 %; app red, blocked.

**E – edge rules (box 300 × 300; wire rope round a part, where D/d applies, is refused):**

| R, facets a quarter | read as | chain 10 mm app / EN 818-6 | 7 mm round sling app / hand |
| --- | --- | --- | --- |
| 5 mm, 2 | 8 corners R 1 | 0.50 / 0.5 | amber / amber |
| 5 mm, 4 | one round R 190 | **1.00 / 0.5** | **none / amber** |
| 12 mm, 3 | 12 corners R 1 | 0.50 / 0.7 | amber / none |
| 12 mm, 4 | one round R 188 | **1.00 / 0.7** | none / none |
| 30 mm, 2 | 8 corners R 1 | 0.50 / 1.0 | amber / none |
| 30 mm, 4 | one round R 183 | 1.00 / 1.0 | none / none |

No MBR / D/d check exists (wire rope refused); the pads have no number of their own.

## Extra checks
- Ctrl+Z: no new modal; the new operators are REGISTER | UNDO; the click pushes one step (`gear_window.py:496`).
- Big model: hover 42–50 ms and throttled (0604c); the words page not (finding 4).
- Model update with a wrap: fine in 5 cases. Client view: refused. Saved fields: recorded.

## Fix rows

| Files | Findings | Waits for | Model · effort |
| --- | --- | --- | --- |
| `core/lifting_wrap.py` (basket `carried` = the hitch's vertical share; `corners` with CAD face radii via `faces=`, a whole-outline run only for a truly round outline; the "below 120°" words), `blender/lifting_wrap.py` (`ends` hands the face radii), `blender/lifting_rig.py` (`_wrap_results` use), tests | 1, 2, 3 | – | Opus · High |
| `blender/ui_gear.py`, `blender/lifting_wrap.py` (`check_spots` kept, selected end only) | 4 | after the row above (shares `blender/lifting_wrap.py`) | Sonnet · Medium |
| `blender/ops_gear.py` (sentence via `ut.t`, "weakest sling" for wraps), `blender/gear_window.py` (`put_on_wraps` calls `gear_nodes.rated`), `blender/gear_nodes.py` (summary via `ut.t`) | 5, 6 | – | Sonnet · Medium |
