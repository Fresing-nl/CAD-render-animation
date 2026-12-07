# 0561 – PC check `stress.hover` failed on the owner's PC: the app's hover ray and Blender's ray disagree on 1 of 40

**Who:** worker · **Status:** open – can start (brief 7 Dec 2026 15:5x) · **Branch:** `task/0561-stress-hover-ray`
**Started by:** lead, 7 Dec 2026 (the owner's PC check Stress on 0.2.403, 15:35) · **Model:** Opus · effort Medium
**Area:** `fresing_render/pccheck/stress.py` (**`stress_hover` only**), `fresing_render/blender/hover.py` (only if a
real miss is found – the box index / `_Index.ray`), `tests/test_stress.py`, a new pytest for the ray.
**Not:** what a click picks (0553a–d come later and will use this ray for every click – that is why it matters); the
hover drawing; any other PC-check line.

## What the owner saw (his PC, 7 Dec 15:35, 0.2.403, Windows 11, RTX 3090)

```
NEW [FAIL] stress.hover 0.5 s | peak memory 1249 MB, … | the boxes found another part or spot than Blender's ray on 1
of 40 mouse positions
```
Every other Stress line OK (24 of 25). `tests/test_stress.py` runs `stress.hover` on Linux and passes there – so the
case only shows on his PC (other numbers, or a model that comes out slightly different on Windows). The line fails
before it writes its metrics, so the report says nothing about which ray, which parts or how far apart.

## What the check does (`pccheck/stress.py` ~l. 552)

40 rays (`random.Random(3)`) from round the model through a random part's middle; each asked `scene.ray_cast` (Blender,
every object) and `hover.ray` (the app's box index, task 0475: only parts whose box the ray crosses). "Same" = the same
object name and, on a hit, a location within 1e-4 m.

Two likely causes (the lead's reading of `hover.py` – **check, don't trust**):
1. **A tie:** two parts' faces at the same distance (a bolt head flush on a plate, two coincident copies – the stress
   model is 44 % fasteners). `_Index.ray` keeps the first at `t < best_t`; Blender's tree may return the other. Harmless
   for the hover; the check should count it as the same.
2. **A box a hair too tight:** `_mesh_box` (~l. 185) reads the points as float32, `_Index` (~l. 94) the matrices too, and the boxes are crossed with an exact
   `t_in > best_t` break – a ray grazing a box's edge can skip a part Blender hits. A real (small) fault: the hover, and
   later every click (0553a), would land on the part behind.

## The work

1. **The check tells what happened:** for each ray that differs, a line in the report with the ray's number, both
   objects' names, both distances along the ray and the gap between the two hit points. Write the metrics **before** the
   `_check`, so a failing run still shows its numbers.
2. **Find the cases on Linux:** in the real app, run the same comparison with many more rays (e.g. 2,000 seeds, also
   rays that graze part edges on purpose) on the stress model and on a 25k module of 0465's ship
   (`claude/study-whole-ship-cad-hwl39x`'s generator). Sort every disagreement: tie (|t₁ − t₂| < 1e-4 m), missed box,
   something else. Put the counts in the report.
3. **Fix what is real:** a tie → the check counts it as the same (same distance within 1e-4 m), and `hover.ray` picks
   ties the same way every time (say which rule – e.g. the nearer box centre; 0553a will read it). A missed box → pad
   the boxes (or keep them float64) so no hit Blender finds is skipped; a pytest with a ray that grazes a box edge.
4. **Speed:** `hover a mouse move, mean / slowest` on the stress model before and after – it must not get slower
   (the owner's run: `stress.select` hover mean 2.47 ms, slowest 121 ms).
5. If something else turns up (e.g. an object Blender's ray sees that the index leaves out – instances, hidden,
   "loose" objects), report it with a picture and fix it if it is small; otherwise a row for the lead.

`hover.py`: **0476a (show a row's parts) is merging 0.2.404 now and touches `hover.py` and other functions of
`pccheck/stress.py`** – merge `main` before you change either file.

## Done when

- [ ] the report's table of disagreements (tie / missed box / other) on the stress model and the 25k module
- [ ] the check names a differing ray and writes its metrics first; ties count as the same; a real miss fixed + pytest
- [ ] hover time not slower (numbers in the report)
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
      line: *Fresing > PC check > Stress once more – `stress.hover` OK (if not: paste its line, it now names the parts)*
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 15:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
**0476a** merging .404 (`hover.py`, `pccheck/stress.py` other lines, `lock.py`, `prefs.py`, `ui_settings.py`,
`pccheck/heavy.py`); **0556** (`handlers.py`, `logic.py`, `tree.py`); 0551a / c / d, 0480g, 0554, 0555, 0558 and the
others prompted at 15:0x (none of them in `hover.py` or `stress_hover`). Whoever merges second merges `main` first.

---

## Report (filled in by the chat that did the task)
