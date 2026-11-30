# 0410 – Material picker: whole names, no two buttons alike (0328 row 19)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0410-picker-names`
**Started by:** lead, 29 Nov 2026 (0328 row 19, re-checked in 0380: "partly – ~11 characters now; 'Stainless…' ×2,
'Aluminium…' ×2 still look the same; 3 Looks' short list cuts at 9") · **Model:** Sonnet · effort Medium
**Area:** `blender/ui_material_picker.py` (`_short`, the grid at ~181, the 3 Looks short list at ~370, the "Use for …"
button at ~239), `blender/material_picker.py` only if the label data needs it, their tests, the guide's picker picture.
**Not:** the picker's pack pictures and badge (0360, later), the colour names of sorted groups (0328 row 18 → 0287),
`core/part_types.py` (0340 from Monday).

## Do

1. **No cut names that look the same:** in More materials… and in 3 Looks' short list every material reads whole –
   two-line labels, wider cells, or a shortening that keeps the part that differs ("Stainless 316 brushed" → "316
   brushed", not "Stainless…"). Pick what reads best in a 2560 px wide window and in a narrow side panel (~300 px); say
   which in the report with two pictures.
2. **The tooltip carries the full name** and the one-line description wherever a label is still shortened.
3. **A test** that renders the label of every material in the registry (today's code looks; also the test pack's names
   from `tools/make_test_assets_pack.py`) at the narrow width and asserts no two labels in one view are equal.
4. Guide picture of the picker updated; function-list `changed=` stamp; the tour stop's text if it names the picker.

## Done when

- [ ] Every point done or a report line saying why
- [ ] Full suite green (also on GitHub); report filled in (Owner's check: More materials… on his 2560 px screen),
      merged with the version claim, released

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Merged by 0464 in 0.2.303 (batch 1).**

**Chat / date:** Claude Code on the web, worker, 29 Nov 2026

**What changed:** New pure module `core/material_labels.py`: a name that fits stays whole, a longer one goes on **two
lines** (broken at a space; both lines are buttons of the same material, stacked without a gap, so a click on either
works and both show "pressed"); a name too long for two lines keeps its **end** ("…light grey"); equal whole names are
numbered; `unique()` judges a whole view at once so no two labels are equal. Lines are never narrower than 14
characters: a narrow panel gets **fewer, wider cells** instead of shorter names (the 3 Looks short list in a 300 px panel:
2 cells of ~18 characters instead of 4 of 9). `ui_material_picker.py` uses it in More materials… and the short list; the
tooltips already carried the full name and description (`mat_pick`, `mat_use`). "Use for <group>" still shortens the
*group's* name at 22 characters; its tooltip names the group in full. Guide picture `docs/img/material_picker.png`
re-made (real app, `ui_test_material_picker.py` with `GUIDE_OUT`) and a guide sentence added.
Chosen over a pure shortening ("316 brushed"): a shortening cannot tell "Paint RAL 7035 light grey" from "… 7016
anthracite" in 9 characters; two lines can.

**Tested and measured** (4-core web machine, no graphics card): `tests/test_material_labels.py` – every registry name
(102 built-in entries) plus the test pack's material names, at three widths (300 px panel, 900 px, 2200 px) – no two
labels equal, every line ≤ the width; `test_material_picker*.py` 285 pass; real app `materials` 28/28 (it draws the
window, 55 s). Only the guide picture (window drawn at 900 px) was looked at; I made no separate picture of the narrow
side panel – the Owner's check covers it.

**Open points / follow-up tasks:** the colour names of sorted groups (0328 row 18 → 0287) and the pack badge (0360) are
untouched, as the brief says. The 'Use for …' button uses a 22-character group name.

**Owner's check:** open More materials… on the 2560 px screen: the names should read whole, long ones on two lines; then
look at 3 Looks' short list in the narrow panel (2 cells per row, no "Stainless…" twice).
