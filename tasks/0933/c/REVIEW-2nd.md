# 0933c – Vehicles and driving (second AI, GPT-6 Codex, 28 Dec 2026)

## In short

Review in progress on main at `a20266d8c`, Linux, Blender 5.2.3 as a Python module.
Of the 27 entries in part c, 0883f is still marked running. `git log --oneline --grep=0883f` finds only the start notice (`48dd6f0c5`).
I will check the vehicles that landed together in 0915 and the later driving and ground changes. The separate 0889c findings are excluded.

## Faults

- **New obstacles leave old bays open** (0895a/c). In `tests/test_car_parks_blender.py` use the example deck. Add a 1 × 1 × 1.5 m post centred on bay 1 to the STEP and run `reimport.update_model`. The new post spans x = 1–2, y = 5.15–6.15, z = 3–4.5 m. The planner still gets the bay at (1.50, 5.65, 3) m inside the post. Both the update notes and the park problem list were empty. `blender/maker_car_park.py:590–604,663–688` checks obstacles when first laying out bays, then only remaps the part.
- **Bays jump back when a moved deck goes missing** (0895c). In the same test move the whole model +7 m in X and +1 m in Z before updating without the pontoon. The message says “they stay where they were”. Bay 1 went from (8.50, 5.65, 4) back to (1.50, 5.65, 3) m. The painted lines moved back too. `blender/maker_car_park.py:103–113,452–457` saves the last drawing position. Moving the deck by its parent leaves that value behind.

## Fix rows

| Title | Files under fresing_render | Size |
| --- | --- | --- |
| Check bays against the revised model and remember the last world position before replacement | blender/maker_car_park.py, blender/reimport.py | M |
