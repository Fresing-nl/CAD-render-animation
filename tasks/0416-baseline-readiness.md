# 0416 – Baseline readiness audit (findings only): what still stands between today and the baseline

**Who:** worker · **Status:** open – can start · **Branch:** `task/0416-baseline-readiness` (task file + report only,
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none – findings only, no code. Read `main` and the running branches named below.

## Goal

Full backward compatibility starts at **the baseline** (CLAUDE.md section 6; owner 25 Nov): the first version with the
assets pack's groundwork and the new materials in. From then on every saved project must keep opening and look the
same, for years. Before the lead sets it, he needs **one checked list** of what is still missing, what each "before the
baseline" task leaves behind, and what saved data would be frozen in a form we regret.

## What to check

1. **Saved data vs 0352's format list.** Walk every property the app saves in a `.blend` project (`props.py`, every
   `PropertyGroup`, custom properties `fr_*` set in code, text blocks, the project folder's own files) and compare with
   0352's list (`tasks/0352-compatibility-kit.md`, `core/compat.py`, `tests/data/compat/README.md`; 0355 adds
   `assets_source`, `assets_version`, `fr_asset`). Per item: listed? choice or derived (CLAUDE.md 6: bakes, caches,
   app-made meshes, liquid, cable shapes, baked light are rebuilt, never upgraded)? **too big** (stored data that could be
   rebuilt)? a name or unit we would regret freezing (vague names, mm vs m, enums stored as numbers)?
2. **The "before the baseline" list** (progress note / TASKS.md): 0340 → 0342 → 0341 → 0287, 0345, 0358, 0359 (running),
   0360, the build tasks of 0305 and 0286 (picks pending), the 0350 rounds (0350a running; b … per lane: Looks after 0340,
   Import, Sea after 0401, Lifting after 0412, Flex after 0409, list (ii) derived data). For each: which saved fields it
   adds or changes, and whether it **must** be before the baseline or could come after as "adds data only".
3. **The 0350 rounds:** read 0352's findings list (i) / (ii) and 0350a's branch (`claude/amazing-cannon-9n70kp`); list
   what each later round must remove, per lane and file, so the lead can brief 0350b … without re-reading 0352.
4. **0352's open points:** the upgrade chain "stops at a failing step" (differs from the brief's "as `_on_load`") – give
   a view with an example; and the README's step 2 (commit `tests/data/compat/format_<n>/`) – is everything ready for the
   day?
5. **New-feature data waiting in the pipeline** (0396's sea picks 0401–0407, 0412 lifting plan, 0408 / 0409 cables, 0305
   animation panel): which of them add saved choices, and whether their names / units should be agreed before the
   baseline.

## Report

An **"In short (for the owner)"** list: how far we are, the few decisions only he can make. Then: (a) the saved-data table
with a verdict per item; (b) the before-baseline task list with must / could-come-after; (c) 0350b … rounds as ready-to-brief
rows by lane (files named, no two rounds sharing a file); (d) a **baseline-day checklist** in order (what the lead and the
releasing task do that day). No code changes.

## Done when

- [ ] Saved-data table complete (say how you found every field – grep patterns used)
- [ ] Task list with must / after; 0350b … rows; baseline-day checklist
- [ ] Report filled in, pushed with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 23:2x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) – holds the version claim (0.2.295) ·
**0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`,
`surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`)
– done, waits for the claim · **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – done, waits for the claim · **0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done,
waits for the claim · **0399** small follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`, `tools/make_test_mill.py`
+ the test-mill STEPs, `tools/machine_parts.py`) · **0359** assets P6 (`assets.py`, `ops_assets.py`, `ui_assets.py`,
`assets_looks.py`) · **0408** cable-lay sea side (`core/catenary.py`, `paths_sea.py`, `paths.py`, `core/paths.py`,
`core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`, `paths.py` drum entry) · **0410** picker names
(`ui_material_picker.py`) · **0411** hunt 10 (no code; branch `claude/charming-darwin-uzpcg4`) · **0412** Lifting L7 (new
`lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a** old-project
cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`;
`handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house re-pin (`tests/data/house/`, the example house,
the tour's house stop) · waiting: **0397 → 0401** Sea S0 / S1 (`surroundings.py`, `core/sea.py`) after 0381a, **0358**
assets P4 (`installer/`, `tools/build_release.py`, `tools/release_tools.py`) after 0400. **Monday 30 Nov: 0340** (import +
looks: `importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup), then 0342 → 0341 → 0345.
Research beside each other (no code on `main`): **0414** open-points re-check · **0415** Stress view speed · **0416**
baseline readiness · **0417** next Blender version.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine, the app version and the model):

**Open points / follow-up tasks:**

**Owner's check:**
