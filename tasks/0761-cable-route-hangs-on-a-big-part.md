# 0761 – Draw cable route hangs for minutes when the mouse is on a very big part

**Who:** worker · **Status:** open – can start, **before other cable work** · **Branch:** `task/0761-route-hang` or the session's
**Started by:** lead, 16 Dec 2026 (owner 15:09, from his PC, on real work) · **Model:** Opus · effort High
**Area:** `blender/paths.py` (`_axis_of` and who calls it), `blender/drawn.py`, `blender/ops_drawn.py`, `core/paths.py` (`is_round`), `blender/grips.py`; tests; one PC check line.
**Not:** new cable functions; the look of the pick. **Waits for:** nothing (check `TASKS.md` for a running task in `blender/paths.py`; tell the lead if there is one)

## The owner's words

> "And starting to place a cable path takes a very long time, minutes now and seeing nothing yet."

## What was seen

- Draw cable route; first click on a flat face of a **very large single part** (a supplier's structure with many holes and rounded edges). The banner changed to "Taken on …:
  0 stops so far". Then the window title said "not responding", for minutes. Number of triangles and app version not known. His screenshot is his own: it is not in the repository and is not described further.
- **The words beside the mouse were still the old ones** ("Flat face – axis at right angles to it"), not "a click here ENDS the cable". So the app was inside `_after_move` →
  `_hover_what` → `click_does`, at the first mouse move after the first click.

## The lead's reading (code read at 0.2.593 and one function timed; **not reproduced in the app – do that first**)

- On a flat face `click_does` asks `drawn.end_cap_hit` → `_round_about` → `paths._axis_of(ob, None)`. That runs `core.paths.is_round` over **the whole mesh, once per stored axis**; a part
  keeps up to 400 (`step_reader.MAX_AXES`). On a round face it runs again for the click itself.
- `is_round` alone, invented wavy sheet, web machine (Xeon 2.3 GHz, 2 cores):

| Triangles | One axis | 400 axes |
| --- | --- | --- |
| 49,298 | 94 ms | 0.6 min |
| 297,992 | 459 ms | 3.1 min |
| 996,872 | 1.5 s | 10 min |
| 1,996,002 | 3.7 s | 25 min |

- Only the words of the **last** face are kept (`self._words = {key: words}`), so each new face under the mouse pays again.

## Do

1. **Reproduce it** in the app with an invented part: one part, 300,000 and 1,000,000 triangles, 400 axes. Time each mouse move, each click and the finish. A test that fails today.
2. **Cheap first:** a part that is round all the way about an axis has that axis through the middle of its outline. Throw out every axis for which that cannot be true with one pass over the points
   (extents in a few directions), then run the exact test on the few that are left. **The answer must be the same as today** for every part of `tests/data`.
3. **Once per mesh:** keep the answer with the mesh (it only depends on the shape), dropped when the mesh changes; not saved in the project unless that is clearly better.
4. **A mouse move never computes for long.** Not ready within about 30 ms: the neutral words, and work it out at the click or in steps. A click that needs longer says so at the
   top of the view ("Looking at 'Frame' …") and Esc stops it.
5. **The same trap elsewhere:** every caller of `_axis_of` and `is_round` (Add cable, Add all found by name, What it touches > Add, drums, grips, `check_route`, finishing a route, a build) and
   the other hover picks (joints, cylinders, mechanisms, hoses). Time each on the big part; fix what is over 1 s, list the rest.
6. A PC check line with **one** very big part (Heavy and Stress have many small ones; that is why no test saw this).

## Targets (web machine, the 1,000,000-triangle part)

Mouse move ≤ 50 ms · first click ≤ 0.5 s · finishing a route over two sheaves ≤ 3 s, or say what stands in the way.

## Done when

- [ ] reproduced, then fixed, with numbers before and after from the real app
- [ ] same answers as before on all test parts; cable, drum and hose tests green
- [ ] list under 5 with times; PC check line; CHANGELOG in plain words; merged after a green run

---

## Report (filled in by the chat that did the task)
