# Review 0959b – Lifts and transporters (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict — Faults need follow-up.** The same plan sheet gives a sling **76% green** and **104% over**. Check repeats the green result.
A transporter can count an empty bed towards capacity or keep the weight of a smaller load. Both hide overloads.
I ran Fresing Render on main `10de3d42e` in Blender 5.2.3's Python module on Linux. Paths below start in `fresing_render/` unless indicated.

## Findings, worst first

1. **0852m · A saved lift passes C4 above the marked rating.** In 0.2.708 (`d795d74e3`) use `tests/test_lifting_marked_0852m.py`'s three bars with centres at (−5, −0.55), (−5, 0.55), (−4.05, 0) m. Equal share, three 2 t web slings choked, 3.5 t total, contingency 1. Hang again, check a 1 s slew to 0.1 rad and save. Open on main. Hang and path both count as current. **Check along the path** and export PDF. “Shackles, gear” says **green 76%**, the equipment list says **104% – over**. Clear keys, Hang on the hook, Check again → **red 104%**. The marked limit is 2.1 × 1.6 = 3.36 t. `blender/lifting_rig.py:881–907,1140–1144,1301–1311` accepts the old result under the new rule. `blender/lifting_path.py:55–64` reuses it even on Check.
2. **0936 · A tandem overload loses its red warning.** In Beam between ship and quay, winches Off, set Beam to 5.6 t, keep 75% limits and put the master slider at 1.67% or 98.33%. The ship crane reads **use 103%** with a question mark. The exact calculation gives **77% of chart, red** against 75%. The table is current. `blender/lifting_multi_table.py:320–322` takes the nearer colour while interpolating use. At 1.625% it still reads 97%. `tests/two_cranes_agree.py` compares colours only at 0 and 50%.
3. **0929 · An empty second bed hides an overload.** Pair two four-line beds 10 m apart at 1.50 m. Put a 2.4 × 2 m box wholly on Front, between −1.95 and +0.45 m from its centre. Enter 200 t and reverse 10 m. Build moves the box without warning. The panel gives **31 t per line, 49 t allowed**. Front alone carries (200 + 24.8) / 4 = **56.2 t per line**. `blender/transporter_load.py:208–213,409–419` finds the supporting beds for movement, then counts all eight lines for weight.
4. **0929 · Build keeps an old weight.** On one four-line bed add a closed 2 × 2 × 1 m steel box, Weight 0. Reverse 20 m, clear keys, scale the box sixfold in Z and Build again. Both runs took 857 frames and reported **14 t per line**. The same estimator now gives 188.4 t, **53.3 t per line** against 48.8. No overload warning. `blender/transporter_ways.py:311–317` weighs on selection. Build and the panel read the saved estimate (`blender/transporter.py:682`, `blender/transporter_load.py:415–419`).
5. **0936 · Worst line pull is the empty hook.** Same lift as 2, first crane. Check and the exported sheet give **0.05 t** at 0%. The exact reading at 50% is **1.54 t**. No maximum was entered, so grey is right. The printed worst force is wrong. `core/lifting_path.py:432–437` saves the pull as text only.
6. **0852m · A beam stands on air after the bed moves.** Use `tests/test_lifting_ground_independent.py` → `cad_beam_onto_a_bed`, structure clearance 0.10 m. Propose and Check. Lower the 1.10 m bed by 0.40 m. Check correctly goes out of date. Run Check again. At frame 1334 the underside is still at 1.10 m, **400 mm above the bed**. Clearance is green, no ground warning. `blender/lifting_landing.py:656–700` reuses the saved landing. `blender/lifting_path.py:174–175` skips the ground check while the film says the beam stands.
7. **0852m · The pick drawing labels the wrong moment.** Before lowering the bed in 6, frame 1 places the hook at **2.94 m** (`lifting.hook_world`). The PDF table and drawing both say **3.58 m** at frame 1. `blender/lifting_plan.py:380–402` uses the checks' reader, which substitutes the lift-off pose for the slack start (`blender/lifting_landing.py:1010–1020`).

## Checks and limits

Reverse 33 m up a 1.2 m rise over 12 m, beds 10 m apart. In 141 sampled frames per run the distance stayed within 0.01 mm. At 8° allowed the load reached 2.39°. At 0° it stayed level and Build and the panel reported 506 mm of missing stroke.
No Windows, desktop clicks or real equipment ratings checked.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Retire old three-sling ratings before Check | blender/lifting_rig.py, blender/lifting_path.py | S |
| Flag overloads between slider samples | blender/lifting_multi_table.py, tests/two_cranes_agree.py | S |
| Count only the beds carrying the load and refresh weight | blender/transporter_load.py, blender/transporter.py, blender/ui_transporter.py | M |
| Compare line pulls when the maximum is missing | core/lifting_path.py | S |
| Flag a changed landing surface | blender/lifting_landing.py, blender/lifting_path.py | M |
| Draw the hook at the stated frame | blender/lifting_plan.py, blender/lifting_path.py | S |
