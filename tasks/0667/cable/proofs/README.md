# 0667 cable proofs (4-core web machine, the venv's bpy)

- `~/venv/bin/python tasks/0667/cable/proofs/lay_numbers.py` – the lay line with grips: app h 22.965 m, bottom 3.038, top
  6.120 kN, layback 30.000 = hand; 40 m / 45 m / 30 kg/m: top 21.019 = hand, layback 44.839 (typed 45); the 2.99 m above
  the water at the dry weight: 6.46 kN (app 6.12, 5.3 % low).
- `~/venv/bin/python tasks/0667/cable/proofs/layback_typed.py [--tracks]` – typed layback vs shown after depth edits:
  without grips exact (30/45/30/45/39/26 → same); with grips 29.633, 44.839, 38.652, 25.895 (and stays 25.896–25.898).
- `~/venv/bin/python tasks/0667/cable/proofs/layback_fresh.py` – made fresh at 40 m, layback 30: 30.000 with and without grips.
