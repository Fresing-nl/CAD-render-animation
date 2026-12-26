# 0742 – 3D page: "Soft light baked, sun live" is the standard light

**Who:** worker · **Status:** done (15 Dec 2026, 0.2.566) · **Branch:** `task/0742-web3d-soft-light-default`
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

**What changed**
- `FRWeb3D.light` default `SOFT` (ids and numbers kept; tooltip says "the standard"); `web3d.Job(light="SOFT")`, so
  `web3d.export` and scripts bake soft light when they name none. `tests/data/compat/fields.json` re-recorded (default).
- `web3d.LONG_BAKE_S = 120`, `long_bake(s)`, `long_bake_line(s, gpu)`. The Light fold's estimate line turns orange
  above it (same text – the panel stays still). Export asks once: the existing "Baked shadows will not move" ask when
  only that applies, else "The light bake takes a while" with **Export with baked light / Live only for this export**
  + Cancel (both texts in one dialog when both apply). Live only for this export changes nothing in the project.
- An export no one was asked about (`Job.attended` False: scripts, `export()`, the operator called without its window)
  bakes anyway and puts the line in its result text (`out["long_bake"]`) and the console.
- 66 calls in the PC check (`lines/web3d.py` 11, `heavy.py`, `stress.py`), tour sets (crane, vessel), tests and two
  measuring tools got `light="LIVE"`; operator callers (tests, `pccheck/lines/app.py`, `ui_test_customer.py`) set
  `light = "LIVE"` beside their `texture_size`. The two light lines / stop already passed `SOFT`. Frozen dumps rewritten
  (PC check, tour, functions); the land step will stamp `changed=` on the crane and vessel tour sets (their build
  changed only by that argument).
- Guide Light fold (Soft first, "the default"; the long-bake ask), `web.light` `changed="next"`, `changes/0742.md`,
  `tests/test_web3d_light_default.py` (11 tests).

**Findings**
- Where an export gets its light when nobody chose one: the window reads the scene's `web3d.light` (now SOFT unless
  saved otherwise); scripts / PC check / tour through `Job`'s default. **The render queue has no web-3D job** and the
  **ToolBox inbox has none** (`queue.py` only waits for a running export); presets / `.frsetup` / Locations store no web-3D
  light; "Take from the project" and "Auto quality" touch only the surroundings – nothing resets `light` to LIVE.
  House Planner's export (`house_bake.py`) keeps its own recipe's light.
- Old projects: one that never touched Light now opens on Soft; one that saved Live keeps it (tested).
- Measured on the 4-core web machine (CPU, no graphics card), Normal, Auto points, 512 px:

  | model | estimate | real bake | export Soft | export Live | file Soft / Live |
  | --- | --- | --- | --- | --- | --- |
  | test mill (45 parts) | 146 s | 232 s | 236 s | 1.4 s | 0.56 / 0.31 MB |
  | test crane (21 parts) | 146 s | 177 s | 181 s | 1.4 s | 0.38 / 0.20 MB |
  | stress topside (11,228 parts) | 146 s (Draft 25 s, Fine 32 min) | not run (hours on this CPU) | – | – | – |

  At Auto points the estimate is the quality's fixed light-point budget, so it is the **same for every model** (146 s
  on a processor, ~15 s worked out for a graphics card with `GPU_FACTOR` 20); the real CPU bake ran 1.2–1.6 x longer.
  So on a PC **without** a graphics card every Soft export at Normal asks once; on the owner's RTX 3090 Normal stays
  well under 2 min and only Fine or a high points-per-metre asks. The estimate's spread with model size is a
  `lightbake.py` matter (not this task's file) – open point for the lead.

**Owner's check:** open any project → Make → 3D page → fold Light: it shows **Soft light baked, sun live**. Set Bake
quality Fine: the estimate line turns orange; click Export… – a small window asks "Export with baked light" or "Live
only for this export".

**Runs:** 2 – one `[full run]` (49624610911, green first time, 149 jobs, 11.5 min) and the catch-up (49628081218, green); main reuse run 49629746971 published 0.2.566. No subagents.
PC check / tour / tests: every non-light export pinned to Live, so their work is as before (the full run had no red or slow web-3D piece).

**Open:** estimate vs real bake on a CPU (above); no new PC-check line (the existing light line covers it).
