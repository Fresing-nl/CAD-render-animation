# Review 0959b – Lifts and transporters (second AI, GPT-6, 29 Dec 2026)

**Verdict** — Faults need follow-up. First findings on main `10de3d42e`, Linux, Blender 5.2.3.
## Findings
- **0936 · A tandem overload loses its red warning.** In Beam between ship and quay, winches Off, set Beam to 5.6 t, keep 75% limits and put the master slider at 1.67% or 98.33%. Both bars say **use 103%** with a question mark. Exact gives **77% of chart, red** against 75%. The table is current. `blender/lifting_multi_table.py:320–322` takes the nearer colour while interpolating use. At 1.625% it still reads 97%. `tests/two_cranes_agree.py` compares colours only at 0 and 50%.
- **0936 · Worst line pull is the empty hook.** Same lift, first crane. Check and the sheet give **0.05 t** at 0%, the app's exact reading at 50% is **1.54 t**. No maximum was entered, so grey is right. The printed worst force is wrong. `core/lifting_path.py:432–437` saves the pull as text only.
## Not checked yet
Ground and deck contact, the pair in reverse and on a ramp.
## Fix rows
| Title | Files | Size |
| --- | --- | --- |
| Flag overloads between slider samples | blender/lifting_multi_table.py, tests/two_cranes_agree.py | S |
| Compare line pulls when the maximum is missing | core/lifting_path.py, tests/test_two_cranes_agree_0936.py | S |
