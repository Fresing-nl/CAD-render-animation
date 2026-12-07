# 0561 – PC check `stress.hover` failed on the owner's PC: the app's hover ray and Blender's ray disagree on 1 of 40

**Who:** worker · **Status:** done – 0.2.410 (7 Dec 2026) · **Branch:** `task/0561-stress-hover-ray`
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

**What it was:** ties. Two parts' faces at the same distance along the ray (beams under deck plates, gratings side by
side, a plate on a beam) – Blender's tree takes whichever it meets first, the box ray took whichever box came first.
Both answers are right; which one wins depends on the order of the meshes, so it differs between PCs. No box was ever
too tight.

**Disagreements, measured on the 4-core web machine** (Linux, bpy 5.2.3, Normal detail; `scratchpad` scripts, not in the
repository). Rays: 40 of the check's own + 2,000 like them (other seeds) + 1,000 through a random mesh vertex + 1,000
through a vertex on the part's box (grazing it), random directions.

| Model | Rays | Same | Tie (Δt < 0.1 mm) | Along an edge | Missed box | Other |
| --- | --- | --- | --- | --- | --- | --- |
| Stress model (11,228 parts) | 4,040 | 3,830 | 203 (130 of them in the 2,040 check-like rays) | 7 (all vertex / grazing rays) | 0 | 0 |
| 25k ship of study 0465 (23,840 parts) | 4,040 | 4,006 | 18 | 16 (3 in check-like rays) | 0 | 0 |

"Along an edge" = the ray runs through a part's exact edge or corner: Blender's own ray moved 0.02 mm sideways gives
the box ray's answer (or, on the same part, jumps to another face) – either answer is right there. Ties in the check's
own 40 rays on Linux: 3 (both rays happened to pick the same part; on the owner's PC one did not).

**Changes**
- `hover._Index.ray`: every hit within `hover.TIE` (0.1 mm) of the nearest is a tie; the ray takes the part with the
  **smallest box** (world box diagonal – the small part is the hard one to point at), then the **first name**
  alphabetically. The same part every time, whatever order the boxes come in. (A ray while the boxes are stale still
  goes to Blender's whole-scene ray, which picks ties its own way – unchanged.) 0553a can rely on this rule.
- `pccheck/stress.py` `stress.hover`: the comparison is `stress.hover_same` (same / tie / edge / differ); ties and rays
  along an edge count as the same; the numbers (incl. new metrics "rays the same", "rays a tie", "rays along an edge",
  "rays different") are written **before** the check; a differing ray is named in the failure, e.g. "1 of 40 rays
  differ – ray 12: Blender X at 3.9900 m, the boxes Y at 4.9900 m, 1000.00 mm apart". The OK line says how many ties.
- Tests: new `tests/test_hover_ray_ties.py` (a bolt head flush on a plate takes the head whatever the names, two copies
  take the first name, 1 mm behind is no tie, 1,500 rays grazing turned / scaled parts up to 1 km from the origin never
  skip a box – 21 seeds tried –, the check's words for a skipped part); `tests/test_hover_boxes.py`'s comparison accepts
  a tie (it failed on the crane's merged objects with the new rule: a cylinder flush on the boom).

**Speed** (stress model, the same 200 rays alternated 10 x, one process): the box ray 0.133 ms before, 0.135 ms after
(+1.8 µs a mouse move). The line itself, 3 runs each: hover a mouse move 0.92 / 0.71 / 0.77 ms before,
1.21 / 0.80 / 0.86 ms after (run-to-run spread, the ray is 1.3 % of it); slowest 0.8–1.6 / 1.2–2.3 ms. The 25k ship:
0.67 ms a ray (Blender's whole-scene ray 40 ms).

**Found besides:** nothing the index leaves out (no instance or hidden object Blender sees). On a part a micrometre from
its edge far from the origin, the box ray can answer the same part's far face (float32 points; test allows it).

**Runs:** 2 full runs, both green: the branch's `[full run]` (47851573421, 263 min – GitHub was crowded) and, after the claim, the merge of `main` + version (47933524840 – full, not a catch-up, because `main` brought `handlers.py` / `ui.py` / `__init__.py`). No lane run (the code was finished at the first push). ~2.5 h waiting for the version claim. **Subagents:** none (a small change; no Windows code).

**Owner's check:** Fresing > PC check > Stress once more – `stress.hover` OK (if not: paste its line, it now names the
parts and how far apart they are).
