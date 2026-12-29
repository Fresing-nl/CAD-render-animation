# Review 0959b – Lifts and transporters (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict — Faults need follow-up.** One PDF says **76% green** and **104% over** for the same slings. Check repeats the green result.
An empty bed or an old weight can hide an axle overload. Lowering a bed can leave a beam in midair.
I ran Fresing Render on main `10de3d42e` and `e97398e36` in Blender 5.2.3's Python module on Linux. Paths start in `fresing_render/` unless indicated.

## Findings, worst first

1. **0852m · A saved lift passes C4 above the marked rating.** In 0.2.708 (`d795d74e3`) use `tests/test_lifting_marked_0852m.py`'s three bars at (−5, −0.55), (−5, 0.55), (−4.05, 0) m. Equal share, three 2 t web slings choked, 3.5 t total, contingency 1. Hang again, check a 1 s slew to 0.1 rad and save. Open on main. Hang and path both count as current. Run **Check along the path** and export PDF. “Shackles, gear” says **green 76%**, the equipment list says **104% – over**. Clear keys, Hang on the hook, Check again → **red 104%**. The marked limit is 2.1 × 1.6 = 3.36 t. Repeated on 0.2.714. `blender/lifting_rig.py:881–907,1140–1144,1301–1311` accepts the old result under the new rule. `blender/lifting_path.py:55–64` reuses it on Check.

2. **0936 · A tandem overload loses its red warning.** In Beam between ship and quay, winches Off, set Beam to 5.6 t, keep 75% limits and put the master slider at 1.67% or 98.33%. The ship crane reads **use 103%** with a question mark. The exact calculation gives **77% of chart, red** against 75%. The table is current. `blender/lifting_multi_table.py:320–322` takes the nearer colour while interpolating use. At 1.625% it still reads 97%. `tests/two_cranes_agree.py` compares colours only at 0 and 50%.

3. **0929 · An empty second bed hides an overload.** Pair two four-line beds 10 m apart at 1.50 m. Put a 2.4 × 2 m box wholly on Front, from −1.95 to +0.45 m along the bed from its centre. Enter 200 t and reverse 10 m. Build moves the box without warning. The panel gives **31 t per line, 49 t allowed**. Front alone carries (200 + 24.8) / 4 = **56.2 t per line**. `blender/transporter_load.py:208–213,409–419` finds the supporting beds for movement but counts all eight lines for weight.

4. **0929 · Build keeps an old weight.** On one four-line bed add a closed 2 × 2 × 1 m steel box, Weight 0. Reverse 20 m, clear keys, scale the box sixfold in Z and Build again. Both runs took 857 frames and reported **14 t per line**. The same estimator now gives 188.4 t, **53.3 t per line** against 48.8. `blender/transporter_ways.py:311–317` weighs on selection. Build and the panel read the saved estimate (`blender/transporter.py:682`, `blender/transporter_load.py:415–419`).

5. **0936 · Worst line pull is the empty hook.** For the first crane in 2, Check and the PDF give **0.05 t** at 0%. The exact reading at 50% is **1.54 t**. No maximum was entered, so grey is right. The printed worst force is wrong. `core/lifting_path.py:83–86,432–437` saves the pull as text only, leaving all samples tied.

6. **0852m + 0929 · A beam stands on air after the bed moves.** Use `tests/test_lifting_ground_independent.py` → `cad_beam_onto_a_bed`, structure clearance 0.10 m. Propose and Check. Lower the 1.10 m bed by 0.40 m. Check correctly goes out of date. Run Check again. At frame 1334 the underside is still at 1.10 m, **400 mm above the bed**. Clearance is green, no ground warning. Repeated with a four-line transporter centred at (−6, 1) m. Clear keys, lower Bed height from 1.50 to 1.25 m, Check → **250 mm gap**, still marked standing. `blender/lifting_landing.py:656–700` reuses the saved landing. `blender/lifting_path.py:174–175` skips the ground check while the film says the beam stands.

7. **0852m · The pick drawing labels the wrong moment.** Before lowering the first bed in 6, frame 1 places the hook at **2.94 m** (`lifting.hook_world`). The PDF table and drawing both say **3.58 m** at frame 1. `blender/lifting_plan.py:380–402` uses the checks' reader, which substitutes the lift-off pose for the slack start (`blender/lifting_path.py:519–526`).

8. **0929 · One beam weighs twice.** On the pair in 3 use a 16 × 2 × 1 m steel beam spanning both beds, Weight 0. Add selected on Front, then the same beam on Rear. The estimate doubles from 251.2 to 502.4 t, **38 to 69 t per line**, triggering “Too much”. Build carries it once. `blender/transporter.py:862` removes duplicates for movement. `blender/transporter_load.py:416` sums both lists.

9. **0929 · No warning when everything stays behind.** Clear keys in 8, move the beam 40 m sideways and Build. The beds reverse 10 m, the beam stays put and both warning lists are empty. `blender/transporter_load.py:231–235` only names things left behind when something else rode along.

## Smaller point

10. **0852m · Two lengths for one film.** In `spreader_down_a_slope` set Film length to 80 s before Propose. Propose says **79 s**, the panel **80 s**, Build gives 2,003 frames at 25 fps. Of the two readouts, only the panel counts the 1 s hold at the end (`blender/lifting_path.py:374–386`, `blender/lifting_film.py:44–51`).

## Done when and limits

- **0852m.** Propose and Build from a deck onto a 4.6° slope left under 0.01 mm gap at both ends. On the rough moving deck the largest sampled penetration was 0.11 mm. Level, film length, earlier proposals and new sling ratings passed their tests. The two 0830b project files were absent, so their exact colours remain unverified.
- **0936.** The eight earlier cases passed. With Active, 2.4 t and an 11 s move, panel, Check and combined PDF agreed on ±1.59 m vertical and ±0.42 m sideways over ten minutes. The film's hook moved ±0.046 m against a still run, shown as ±0.05 m. Turning motion on after a still Build marked it stale. I did not repeat all 200 random lifts.
- **0929.** The six regression cases and 200 simulated drives passed. The tank example reversed 14 m. Reversing 33 m up a ramp rising 1.2 m over 12 m, bed centres stayed 10 m apart within 0.01 mm in 141 samples per run. At 8° allowed the load reached 2.39°. At 0° it stayed level and Build and the panel reported 506 mm of missing stroke.
- **85 focused tests passed** on `10de3d42e`. I used app operators, Blender frames and exported PDFs. I did not test Windows, mouse clicks or a rendered video, or verify historical CI runs. The standalone Blender download returned HTTP 403. I found no private equipment in the reviewed changes or guide pictures.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Flag old three-sling ratings before Check | blender/lifting_rig.py, blender/lifting_path.py | S |
| Flag overloads between slider samples | blender/lifting_multi_table.py, tests/two_cranes_agree.py | S |
| Weigh each carried load once on the beds supporting it | blender/transporter_load.py, blender/transporter.py, blender/ui_transporter.py | M |
| Compare line pulls when the maximum is missing | core/lifting_path.py | S |
| Flag a changed landing surface | blender/lifting_landing.py, blender/lifting_path.py | M |
| Draw the hook at the stated frame | blender/lifting_plan.py, blender/lifting_path.py | S |
| Name the load when nothing rides | blender/transporter_load.py | S |
| Include the end hold in the proposed film length | blender/lifting_path.py | S |
