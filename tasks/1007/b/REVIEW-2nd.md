# 1007b – From the app to the printer’s plate

Second AI · GPT-6 · 29 Dec 2026 · main at `1ec7ab47c` · public plain examples only

**Verdict so far — allow for a tight pin even if the gap test passes.**

## Findings

1. **The same number buys half the room at the screw.** Follow `docs/guide/060-import.md:423–431` with Own gap 0.20 and M2. The 6 mm peg gets a 6.40 mm hole, but a 2 mm screw gets 2.20 mm through a normal hinge or turntable. That leaves 0.10 mm per side. Lose 0.15 mm of clearance and the peg still clears by 0.05 while the joint binds by 0.05. Even the test disc differs. Its side runs 1 mm in 1.7 mm, so the 0.20 mark gives roughly 0.244 mm normal clearance. See `fresing_render/core/print_plate.py:41–69` and `print_joints.py:619–630,744–755`. **Before the long print, fit the actual screw in a sample eye in the same orientation. Open only the free bore to suit it.**

## Fix rows

| Change | Files under fresing_render/core | Size |
|---|---|---|
| Give the strip a real M2 eye and mark radial and diameter allowances separately | print_plate.py, print_joints.py, print_sheet.py | S |
