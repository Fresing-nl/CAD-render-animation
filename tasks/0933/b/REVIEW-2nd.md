# Review of 0933b – Lifting and cranes (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. Follow-up needed.

## In short

- Turning two shackle pins can leave **54% green** where the same lift checked from scratch gives **108% red**.
- A crane sheet prints **97%** for a moment when its own warning says **103%**.
- A film can pass straight to render after its parts start clashing.

## Findings, worst first

Reproduced on main at `a20266d8c` with Blender 5.2.3 on Linux. Paths below start in `fresing_render/` unless marked `tests/`.

1. **A different pull looks like the same hole.** In the 3.6 t case in `tests/test_side_pull_0833b.py:72`, put the two points at opposite corners of a diagonal, (−0.707107, −0.707107) and (+0.707107, +0.707107) m on top. Set both pin axes parallel to (1, −1, 0). Put on, hang and check a 1 s slew of 0.1 rad. Change only both point axes to (1, 1, 0) in the fixture. Neither hang nor path says out of date. Even Check again gives **C4 green 54%**. Clear keys, hang again and check → **46° sideways, 50% capacity, red 108%**. `blender/lifting_rig.py:910–917` takes the absolute value of each axis component. These perpendicular pins get the same stored direction. Only reversing the whole vector preserves the hole. This also fools the hang itself, distinct from 0865b’s path cache.

2. **The load at sea has two chart percentages on one page.** Use `tests/test_lifting_multi_sea_app.py` → `scene(True, "OFF")` (ship and quay, Rough). Set Beam to 5.6 t and run Check and Plan sheet. In the first ship crane’s PDF at 74% of the slider, the red row says **2.98 t** but “Use of chart” says **97%**. Check and the sentence under the table say **103%**. With the 0.10 t hook and a 3.00 t chart, (2.98 + 0.10) / 3.00 gives 103% rounded. `core/lifting_multi_sheet.py:146–154,268–273` prints use for the still 2.80 t share even though `core/lifting_multi_sea.py:454` supplies the use at sea. Confirmed in `texts(crane_pdf(...))`.

3. **A shape change can skip the clash check.** Use the Arms meet fixture in `tests/test_film_check_0852h.py`. After Build, shorten ARM.A by 250 mm in its mesh (subtract 0.25 m from local y above 0.45 m). Update the mesh and view, run `clash.check` and `film_check.note_check(fresh=True)` → 0. Restore that end and update. With the test switch on, `record_of` still gives 0 and `before` returns True to go straight on. A fresh check finds **ARM.A in ARM.B by 6.0 mm**. `blender/film_check.py:196,305–308` sees the same mesh name and 130 vertices. This was an in-place mesh edit.

## Scope so far

0626b, 0803b/c, 0807e, 0831b, 0833b/d, 0851e, 0852h/n/o, 0857c/g and 0858b/d/f. More comparisons in progress.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Distinguish mirrored holes and expire the path with the hang | `blender/lifting_rig.py`, `blender/lifting_path.py` | Small |
| Print the sea row’s own chart use | `core/lifting_multi_sheet.py` | Small |
| Check a changed mesh again before render | `blender/film_check.py`, `blender/clash.py` | Medium |
