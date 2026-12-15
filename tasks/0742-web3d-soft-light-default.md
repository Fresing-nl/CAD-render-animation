# 0742 – 3D page: "Soft light baked, sun live" is the standard light

**Who:** worker · **Status:** open – can start (`ui_web3d.py` / `ops_web3d.py` only after 0718 merges) · **Branch:** `task/0742-web3d-soft-light-default`
**Started by:** lead, 15 Dec 2026 00:4x (owner 00:34: "in the 3d web export i want 'soft light baked, sun live' to be standard setting"; box 00:4x: everywhere · big models stay Soft and warn · yes, push) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/props.py` (`FRWeb3D.light`'s default + its description only), `blender/web3d.py` (`Job.__init__`'s `light=` default + the long-bake line; nothing else), `blender/ui_web3d.py` (the bake estimate line only) and `blender/ops_web3d.py` (the Export ask only) – **both after 0718 merges**, every export caller that needs an explicit `light=` (`pccheck/lines/web3d.py`, `pccheck/heavy.py`, `blender/tour_sets/*.py`, `tests/test_*web3d*.py`, `tests/test_lightbake.py` – one argument per call, nothing else), `docs/guide/100-scene/210-web3d.md` (the Light fold), the function list entry's `changed=`, `changes/0742.md`, new `tests/test_web3d_light_default.py`
**Not:** `blender/house_bake.py`, `blender/ui_house.py` (House Planner's export keeps its own choice), `blender/lightbake.py` (the bake itself), `blender/web3d_env.py` (0711), `fresing_render/web/` (the page)
**Waits for:** nothing to start; `ui_web3d.py` / `ops_web3d.py` after **0718** (in the merge queue – merge `main` first)

**Running beside it (15 Dec 00:4x):** **0718** (3D page: door, sea, lighter updates – `web3d.py` `Look.__init__` /
`_changed` / `_only_selection`, `ui_web3d.py`, `ops_web3d.py`, `props.py` `env_mode`'s default, `tests/test_web3d*.py`,
the guide page 210-web3d.md) – queued for the claim; **0711** (`web3d_env.py`). The fix wave and G9 / G10 tasks touch
`props.py` in other property groups – change only `FRWeb3D.light`. Guide page: your lines in the Light fold only; whoever
merges second merges `main` and keeps both.

## The owner's words (15 Dec 00:34, with a screenshot of the export panel showing Light: "Soft light baked, sun live")

> in the 3d web export i want "soft light baked, sun live" to be standard setting.

## The owner's picks (box 15 Dec 00:4x)

1. **Everywhere:** the export window, and exports made without it (render queue jobs, ToolBox jobs, scripts / command
   line – whatever calls `web3d.Job` / `web3d.export` without a `light=`).
2. **Big models stay Soft and warn:** never fall back to Live by themselves. When the estimate says the bake takes more
   than about **2 minutes**, the estimate line turns orange (alert) and Export asks once ("The light bake takes about
   N min on this PC. Export with baked light / Live only for this export / Cancel"). An export with no one to ask
   (queue, ToolBox job, script) bakes anyway and writes one plain line in its log / report with the estimate.

## Facts (15 Dec, `main` 7f4ffb4 – check, don't trust)

- `blender/props.py` ~4670: `FRWeb3D.light: EnumProperty(name="Light", default="LIVE", items=LIVE / SOFT / ALL)`;
  `light_quality` default `NORMAL`, `light_texels` 0 = Auto. The ids are fixed (the house format uses them).
- `blender/web3d.py` ~1393: `Job.__init__(…, light: str = "LIVE", …)` → `lightbake.choice_id(light)`; `export()` at ~2639
  passes `**kw` to it. `ops_web3d.py` ~115 builds the Job from the window's `scene.…web3d` (`w.light`).
- Callers without `light=` (they would bake after the change): `pccheck/lines/web3d.py` lines ~54, 101, 153, 224, 304,
  389, 513, 579, 626; `pccheck/heavy.py` ~1167; `tour_sets/crane.py` ~1317; `tour_sets/vessel.py` ~147; tests that call
  `web3d.export` / `web3d.Job` (grep `tests/`). The two light lines (`pccheck/lines/web3d.py` ~670,
  `heavy.py` ~1191, `tour_sets/crane.py` ~1370) already pass `light="SOFT"`.
- `ui_web3d.py` ~265 / ~274: the estimate line ("Bake about 20 s on this PC's graphics card (estimate), file about
  +2.7 MB"); `lightbake.quick_estimate` gives the seconds.
- Guide `docs/guide/100-scene/210-web3d.md` ~476: "**Live only** (the default)".
- Old projects: an EnumProperty never set is not saved, so a project that never touched Light now opens on Soft; a
  project that set Live keeps Live. Before the baseline that is allowed (CLAUDE.md 6) – say it in the CHANGELOG line.
  The render queue: find out whether a queued web-3D job stores its own `light` or reads the scene's at run time.

## What to do

1. **Findings first (short, in the report):** every place an export gets its light when nobody chose one (window,
   queue job, ToolBox job, scripts, `Take from the project`, `Auto quality`, a preset / `.frsetup`); whether any of
   them resets `light` to LIVE. Measure the Soft bake on the web machine (no graphics card) for the test mill, the crane
   and the stress model at Normal – the estimate vs the real time – so the 2-minute line is honest.
2. **The default:** `FRWeb3D.light` default `SOFT`, `Job.__init__`'s `light="SOFT"`; descriptions / tooltips say
   "Soft light baked, sun live (the standard)". Live only stays one click away. Keep the ids and their numbers.
3. **Keep CI and the PC check as they are:** every PC-check line, tour set and test that is **not about light** passes
   `light="LIVE"` explicitly (one argument per call) – their expected times and pictures must not change. Compare the
   full run's web-3D jobs' times before / after in the report.
4. **The warn (after 0718 merges):** the estimate line orange above ~2 min (one constant in `web3d.py`, e.g.
   `LONG_BAKE_S = 120`); Export asks once as in pick 2 (the ask follows the existing "Everything baked + animation" ask
   in `ops_web3d.py` – one ask at a time); unattended exports bake and log the line.
5. **Tests** (`tests/test_web3d_light_default.py`): a new scene's `web3d.light == "SOFT"`; `web3d.Job(scene, path)`
   without `light=` → SOFT; an old saved value LIVE still reads LIVE; the long-bake decision (estimate 119 s → no ask,
   121 s → ask) without a real bake; an unattended export with a long estimate writes the log line.
6. **Docs:** the guide's Light fold ("**Soft light baked, sun live** (the default)", one sentence on the long-bake ask),
   the function list entry `changed=`, the tooltip, `changes/0742.md`. No new PC-check line: the existing light line
   covers it; give the owner one "Owner's check" line (open a project, File > Export 3D page – Light shows Soft; the
   100k ship shows the orange line and the ask).

## Done when

- [ ] findings in the report (callers, queue, resets, measured bake times vs estimate)
- [ ] default SOFT in the window and in `web3d.Job` / `web3d.export`; old saved LIVE stays LIVE
- [ ] CI / PC check / tour sets unchanged in time (explicit `light="LIVE"` where not about light) – numbers in the report
- [ ] orange line + one ask above ~2 min; unattended exports log the line
- [ ] tests green, guide + function list + tooltip + `changes/0742.md`; merged via the queue (`--claim --when-free`)

## Report (filled in by the chat that did the task)
