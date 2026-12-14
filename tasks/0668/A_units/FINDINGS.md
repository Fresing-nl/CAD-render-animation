# 0668 – area A: units (0536b, c, d, e, f, g, h, i, j, k + the open points of 0536a)
Measured on: the 4-core web machine; bpy module, and real Blender 5.2.3 under xvfb (own settings folder,
`fresing_units.json` = Imperial). Line numbers are at main (0.2.523+). Reviewed by a helper agent that did not write
the code; written up by the worker. Scripts and outputs in this folder.

## 0536a (review 0551) – still open
1. **W** `core/units.py:92`: "ton" / "tons" / "tn" = the US short ton. Reachable since 0536e through the Make a crane
   dialog (`blender/ui_lifting_make.py:88`, `units.read`): "5 ton" in a mass field stores **4.536 t** (Metric), "5 tons"
   in Imperial the same – 9 % low on a capacity. Proven: `probe_dialog.py`, `probe_core.py`
   (`read("5 ton","mass") = 4535.9 kg`). Fix: refuse a bare "ton". Still on main: yes.
2. **C** (latent) `core/units.py:521`: `stored == u.word` skips the dimension check; `show(12.5, "force", stored="t")`
   raises ValueError with Metric. No caller today. Proven: `probe_core.py`.
3. **K** (latent): Metric mass = t with 2 decimals, so 3 kg shows "0.00 t" (only the Settings example uses default
   decimals). Proven: `probe_core.py`.

## 0536e (0.2.501) – crane dialog, lifting texts
4. **W** `blender/ui_lifting_make.py:66`, `lifting_model/params.py:94`: the list's unit word comes from
   `unit_text(…, 1.0).split(" ", 1)[-1]`; for ft + in it is "3 3/8″", so a boom list reads "78′ 8 7/8″, 100′ 13/16″,
   118′ 1 5/16″ 3 3/8″" and typed back gives 24, 30.501, **36.085 m** (36 m wanted). Proven: `probe_dialog.py`. Fix: no
   trailing word for ft + in. Still on main: yes.
5. **W** `blender/ui_lifting_make.py:61–88`: the text uses display decimals (ft: 1) and reads them back – editing the list
   "78.7, 100.1, 118.1 ft" stores 23.988 / 30.51 / 35.997 m; a single 34.0 m shown "111.5 ft" and given back stores
   33.985 m (12.5 → 12.497 m). Proven: `probe_dialog.py`; whether Enter on an unchanged field calls the setter is
   suspected. Fix: round-trip decimals (as the `_i` twins do), or keep pieces whose text did not change.
6. **K** tonnes-force loads go through the mass kind: "Outrigger A carries 61 509 lb" while rope pulls read kip.
   Fix: the force kind.

## 0536k (0.2.517) – plan sheets (`core/units_text.retext`)
7. **W** `core/units_text.py:148` with `core/lifting_path.py:440,445`, `core/lifting.py:866`: "its 1.2 × 2.4 m mat"
   becomes "its **1.2 × 7.9 ft** mat" on an Imperial sheet (true 3.9 × 7.9 ft) – only the number before the unit word is
   converted; "(12.30, 4.50) m" (`lifting.py:89`, `lifting_path.py:59`) stays in metres. Proven: `probe_dialog.py`.
   Fix: a unit word per number, or rows rendered from their values.
8. **W** `core/units_text.py:137` `_words`: "t" maps to mass before force – with a company preset whose force is
   tonnes-force, "Rope pull 12.5 t" becomes "27 558 lb" (should be 27.56 kip). Proven: `probe_core.py`.
9. **K** (reading) `blender/lifting_plan.py` `stored_rows`: results checked before 0.2.517 carry no `units` and are
   taken to be in today's screen units – lb / ft rows can stay on a Metric sheet.

## 0536f / g / h (0.2.393, 0.2.394, 0.2.505) – texts
10. **W/K** Imperial speed has 1 decimal of mph: a 1 m/min cable reads "**0.0 mph**", a 0.02 m/s hoist "0.0 mph",
    0.02 kN "0.00 kip", 0.1 kg "0 lb" (`ut.old(MOTOR_SPEED/60, 'speed', 'm_min', 0)` in the cable and track hints; the
    labels use ft/min). Proven: `probe_core.py`. Fix: `sig=` or ft/min.
11. **K** mm² stays in Imperial texts (`core/toolpath.py:595`, `blender/machining.py:1357`).
- Checked and fine: old line vs new line of every `*1000` → `stored="mm"` change (exploded-view distance, clash `mm()`,
  forklift centre, map cell, stepover, drum / track / rope sizes) – right. One Metric wording change: "12 cm short" now
  "120 mm short".

## 0536d (0.2.511) – the twin fields
12. **K** twin tooltips keep metric examples in Imperial (`twin_desc.py` → `twin_desc.txt`): Layback "26 to 39 m … 20
    to 50 m", Eaves "2.5 m / 6 m / 9 m", Water clarity "5 to 10 m … 30 to 40 m"; 0536j's guard test lets them pass.
- Typing, Imperial: twin "Water depth (ft)" "300" → 300 ft, "300 mm" / 1'6" refused (as the guide says); Blender's
  length fields "300" → 300 in, "300 mm" → 0.3 m, 1'6" → 0.4572 m; Place / Exploded-view typing the same. All 46
  stored settings behind twins have the stored unit they declare (`twins_dump.py`).

## 0536b / 0536c (0.2.480, 0.2.506) – the choice and company presets
- **Survives a restart:** the choice lives in `<config>/fresing_units.json` (not the add-on preferences); company presets
  come from the set-up files' local copies (an offline share keeps them). `probe_old_project.py`: Imperial + distance
  decimals 2, unregister, clear, register → "Imperial (changed)" with {'distance': 2}; the task's own real-app restart
  test (`ui_test_units.py`, 25 checks) covers the template.
13. **U** (suspected, not run) `blender/units_choice.py:420` `_output_set`: "Units for outputs" writes scene ID
    properties from a window-manager property with no undo push – a later Ctrl+Z can silently take the change back.
    Fix: `ed.undo_push` after `set_output`.
14. **M** `core/functions/help.py:158` `help.units_org` names no tour stop and no PC-check line (the org case does run
    inside `app.units`).

## Old projects
- `fields.json` has `fr_output_units`, `fr_plan_length`, `FRMeasureSettings.units` (default MM → MINE, items 0–3 – allowed
  before the baseline). A 0.2.195 project opened by an Imperial user: no error, not marked changed, its plan sheet keeps
  mm; its video labels and 3D page follow the user ("Load 27 558 lb") – by design, but plan in mm beside labels in lb is
  a design note for the lead.

## Cut-off at 125 % / 150 % UI scale (Imperial, default panel width, real app, sections 4 and 5 with the sea on)
- No unit label is cut (Water level / depth / clarity in ft, Sun height, "Calm – Hs 1.4 ft, Tp 3 s", joints' 0" / 20°).
  Cut but not unit texts: "Custom (Calm / Roug…", "Cut-away behind the…", "Set-up: what moves, axis, ty…".
  Pictures: `imperial_*.png`. Not looked at: section 8 and the crane dialog.

## Summary
- W 7 (1, 4, 5, 7, 8, 10; 6 as K), C 1 latent, U 1 suspected, K 6, M 1.
- Worst: "5 ton" = 4.536 t in the crane dialog; plan-sheet mats "1.2 × 7.9 ft"; the crane dialog's imperial round trips
  (ft + in list gets "3 3/8″", every edit moves values by up to 15 mm).
- Files: `core/units.py` (1–3); `blender/ui_lifting_make.py`, `lifting_model/params.py` (4, 5); `core/units_text.py`,
  `core/lifting_path.py`, `core/lifting.py`, `blender/lifting_plan.py` (6–9); `core/units_text.py` + cable / track hint
  texts (10); `blender/props.py` + maker props (12); `blender/units_choice.py` (13); `core/functions/help.py` (14).
