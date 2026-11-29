# 0400 – CI: merges first, small runs while building

**Who:** worker · **Status:** running · **Branch:** `claude/loving-heisenberg-d24kwc`
**Started by:** lead, 29 Nov 2026 (owner's "yes" 16:45) · **Model:** Opus · effort High
**Area:** Quality & delivery – `.github/workflows/tests.yml`, `tools/ci_precheck.py`, `tools/ci_groups.py`,
`tools/ci_status.py`, `tools/ci_times.json`, `tests/test_ci_tools.py`, CLAUDE.md sections 2 and 5 (CI paragraphs only).
**Not:** app code. `tools/ci_real_app.py` / `tools/ci_check_pccheck.py`: running tasks add lines there – change them only
additively and merge `main` first. No version of its own (like 0386).

## What the lead saw (29 Nov afternoon, 10 code tasks at once)

- All **40 job slots full** and **21 jobs waiting** (16:4x): 0357 8 running, 0395 12, 0381a 18 (2 Windows), 0363 2.
- **The merge run waits behind work in progress:** 0389's run on `main` (9 jobs, the one that releases 0.2.287) queued
  at 16:35 behind four branch runs; GitHub has no priority. 0389's version run was green at 15:32, its merge an hour later.
- Branch runs take **22–49 min**; full runs on branches have ~24 jobs; several runs were **cancelled** after using slots
  (a newer push on the same branch). Workers push `[full run]` more than once per task (0378: three).
- So with 10 tasks only ~1–2 merges an hour land, whatever the number of tasks running.

## Do

1. **Measure first** (report table): the last ~2 days of runs (`gh api …/actions/runs` + `/jobs`): per run its mode
   (full / lane / catchup / docs / reuse / stale – from the precheck's output), jobs, minutes queued vs running,
   cancelled minutes; per task how many full runs. Name where the slot-minutes go.
2. **The merge path never waits behind building:** a `main` run and a version-claim run (catch-up of the task holding the
   claim in `tasks/MERGING.md`) must get slots fast. Options to weigh and measure (pick, say why): cap the width of lane
   / work-in-progress runs (`max-parallel`, fewer bigger groups for lane runs) so headroom stays free; a branch
   `concurrency` rule so at most N work-in-progress runs run at once; the precheck turning a work-in-progress run into a
   smaller one while a claim is held; anything better you find. Goal: a merge run starts within ~2 min with 10 tasks
   building.
3. **Small runs while building:** a lane run takes only the jobs its changed files need (check `lane_plan` really does –
   today's lane runs look wide); no Windows / demo jobs in a lane run unless its files need them.
4. **One full run per task:** CLAUDE.md's rule becomes plain and checked – while building, lane runs only; **one**
   `[full run]` at the end (a second only after a red one); the precheck warns in the run summary (not fails) when a
   branch's second green `[full run]` comes without a code change in between. Fewer cancelled runs: say in CLAUDE.md to
   wait for a run (or push only `tasks/`) rather than push code every few minutes, and measure what the `stale` cancel
   still wastes.
4b. **Sessions that go quiet while holding the claim** (added 29 Nov 16:58, owner): 0389 held the claim from 15:10,
   its run was green at 15:32 and nothing happened until the owner wrote to it at 16:35 (0386 sat 15 h, 0377 hours).
   - `tools/ci_status.py --wait`: blocks up to ~10 min per call (polls the run), prints the state and exits with a code
     the worker acts on (green / red / still running); CLAUDE.md tells workers to keep calling it until their run is done.
   - CLAUDE.md rule: **a worker never ends its turn while it holds the version claim** unless its last line starts
     "WAITING FOR YOU:".
   - A warning in the run summary (precheck of any run, `main` included) when the claim in `tasks/MERGING.md` is held
     > 20 min after that branch's run went green with no merge – naming the task, so the owner sees it on GitHub.
5. **Running sessions:** today's commit tags and modes keep working (branches started before this task must still merge
   green). In the report give the lead **one paste line** for sessions started before 0400 merged.
6. Report: before / after numbers (slot-minutes per merged task, time from claim to release) from runs after the change
   – at least a few real merges, or a replay with `tools/ci_replay_mode.py` where it can't wait.

## Done when

- [ ] Every point fixed or, if a point turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] A test per point that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow any visible change (`since=` / `changed=`)
- [ ] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (29 Nov afternoon – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0389** Left panel (`ui.py`, `ui_left.py`, `lead_motions.py`, `__init__.py`) – merging ·
**0391** Workspaces (`workspaces.py`, `ops_workspace.py`, `updates.py`, `core/compat.py`) · **0392** Coolant
(`ops_liquid.py`, `liquid.py`) · **0376** Flex (`flex.py`, `paths.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`web3d_drawn.py`, `core/flex_chain.py`, `core/flex_kinds.py`) · **0382** 3D page light (`web3d.py`, `web3d_env.py`,
`core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) · **0395** Size + Export mesh (`measure.py`, `ops_measure.py`,
`ui_measure.py`, `ops_export_mesh.py`, `core/measure.py`, `core/export_mesh.py`, `quiet.py`, `ui_topbar.py`,
`__init__.py`) · **0357** Settings > Assets (`assets.py`, `ops_assets.py`, `ui_assets.py`, `ops_settings.py`,
`ui_settings.py`, `prefs.py`, `gpu_choice.py`, `core/assets_view.py`, `__init__.py`) · **0381a** hide_viewport
(`logic.py`, `handlers.py`, `joints.py`, `states.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`,
`lifting_zones.py`, `measure.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0361** Assets light (`world.py`,
`surroundings.py`, `ops_main.py`, `core/assets_registry.py`) · **0363** Assets learning + small looks (`learning.py`,
`ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`; `cable_looks.py` after
0376) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) after 0361 + 0381a · **0398** Coolant idle cost
(`liquid.py`, `coolant.py`, `liquid_lab.py`) after 0392 · **0399** small follow-ups (`setup_crane.py`,
`tools/make_test_mill.py` + the test-mill STEPs, `ops_motion.py` queue, `lock.render_animation`; `__init__.py` one line
last). Shared files only additively, each in its own spot: `props.py`, `ui.py` (own rows), `core/functions.py`,
`tour.py`, `tests/data/tour_versions.json`, `pccheck/checks.py`, `tools/ci_real_app.py`, the guide. Whoever merges
second updates its branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
