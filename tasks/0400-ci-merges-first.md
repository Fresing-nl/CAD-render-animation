# 0400 – CI: merges first, small runs while building

**Who:** worker · **Status:** done (merged 30 Nov 00:2x, no version) · **Branch:** `claude/loving-heisenberg-d24kwc`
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

**Chat / date:** Claude Code on the web (Opus · High), branch `claude/loving-heisenberg-d24kwc`, 29 Nov 2026.

**What changed:**
- **Measuring (point 1):** new `tools/ci_usage.py` – the runs of a window from GitHub: mode per run (from its jobs),
  slot-minutes running / queued / thrown away by cancels, the merge path's waits along its chain of jobs, per task,
  the busiest minutes, and every version claim (held, claim → release, last green → claim freed).
- **Merges first (point 2):** the precheck gives every test matrix a `max-parallel` (output `par`). `main`, the
  catch-up of the task holding the claim and a run started by hand run every job at once; every other run shares
  40 − reserve (16 while a claim is held, else 6) over the work-in-progress runs going now, 2 … 24 jobs each.
  Picked over a branch `concurrency` rule (GitHub keeps one pending run per group and cancels the next – it would
  cancel other tasks' runs) and over a "gate" job (it would hold a slot while waiting). Checked on GitHub with this
  task's own run: precheck said "6 jobs at once"; 2 test-suite + 2 real-app + 1 Windows + demo ran, the other 15 held,
  while all 40 slots were full.
- **Small runs while building (point 3):** lane runs now happen – a test counts when it *uses* the module (import,
  `module.x`, `mod("blender.module")`; plain mentions only as a fallback; `matrix_world` no longer names `world.py`);
  the append-only shared files (`functions.py`, `tour.py`, `pccheck/`, `places.py`, `tools/ci_*`, `.github/`) run
  their own pytest checks; `__init__.py` / `props.py` / `ui.py` stay lane when the change only adds; a file no test
  names is followed to its importers (2 steps); picked real-app tests run alone, packed into ~12-min jobs ("lane 1" …,
  `--only`); Windows only when the changed *lines* touch Windows code; lane pytest groups ~15 min (was 10).
- **One full run (point 4):** CLAUDE.md section 2 says it plainly (lane runs while building, ONE `[full run]`, a
  second only after a red one; wait for a run before the next code push). The precheck warns (summary + annotation,
  never a failure) at a branch's 2nd+ `[full run]` and when a catch-up would have done.
- **Claim held by a quiet session (point 4b):** `ci_status.py --wait` waits at most 9 min per call, then prints
  "STILL RUNNING – call … again" (exit 2); CLAUDE.md: a worker never ends its turn while it holds the claim unless its
  last line starts "WAITING FOR YOU:"; every run's precheck (main too) and `--claimed` warn when the claim's branch has
  had a green run for > 20 min that `main` lacks. Also: a claim of a task with a letter (0381a) is read now (it was
  taken as "free").
- Tests: 18 new in `tests/test_ci_tools.py` (each point; all fail on the old code), 5 updated for the deliberate changes.

**Tested and measured** (GitHub's runs, 27 Nov 16:00 – 29 Nov 16:00 UTC, `tools/ci_usage.py`; replay on the 4-core web machine):

| Before (2 days) | Number |
| --- | --- |
| Runs / slot-minutes | 126 / 30,489 (13 merges: **~2,500 slot-min per merged task**) |
| Full runs | 93 runs, 96 % of slot-minutes; lane runs: **2** |
| Cancelled runs | 20 full runs, 3,442 slot-min thrown away (11 %); `stale` cancels: 2, ~0 slot-min (precheck only) |
| `[full run]` | 33 in 21 tasks; 12 were a 2nd+ (6 after a red one), 4,490 slot-min |
| Busiest minute | 40 running, 96 waiting (28 Nov 15:28) |
| Claim → release | median 48 min (32 … 104); green → claim freed: 0377 33 min, 0389 73 min, others ≤ 1 |
| Merge path | main's chain of single jobs waited up to 64 min (28 Nov 15:16), 11.5 min (29 Nov 15:35, 0389) |

- **Replay of the lane rules** (each branch full run of those 2 days without `[full run]`, at its own commit, against
  main at that time): 12 runs become lane runs – **2,767 → ~670 slot-min (−76 %)**; 7 stay full (an edit of
  `props.py` / `handlers.py` / `importer/runner.py`, 4 with nothing a test names); 44 had their version raised and 29
  carried `[full run]` (unchanged by design). Today's branches as lane runs: 4–7 jobs (0399: 4, 0395: 5, 0391: 6,
  0357: 7) instead of ~24.
- **After numbers from real merges: not yet** – the change has to be on `main` and the running sessions on it first.
  The lead re-measures with `python3 tools/ci_usage.py --since <merge time>` after a day (open point).
- Runs of this task: 8 lane runs while building, 1 `[full run]` (46283526930, green, ~30 jobs), 1 run after the merge of
  `main` (46320864984: a **lane** run, not a catch-up – `main` had brought `props.py` / `__init__.py`, so the catch-up was
  refused and the no-version branch fell to a lane run; green, 13 jobs, 15 min), then the fast-forward; `main`'s own full
  run 46322426568 tests the combination. The claim took **~4 h** to get (green 18:28 → claimed 23:59): 0391, 0357, 0398
  took it in between – retries every 3 min lost the race each time.

**Open points / follow-up tasks:**
- **The claim has no queue:** whoever asks first after a release gets it; a finished task that waits can be passed over
  for hours (0400: ~4 h). A small queue line in `tasks/MERGING.md` (next in line, by green time) would fix it.
- **A no-version task whose merge of `main` brings a core file gets a lane run, not a full one** (the lane plan only
  compares with `main`, which now holds those files): the combination is then first tested on `main` itself. The same
  was true before 0400; a catch-up refused for a core file should make a no-version push full.
- After a day on `main`: measure claim → release and the merge path's waits again (`ci_usage.py`); tune
  `MERGE_RESERVE` / `IDLE_RESERVE` / `WIP_MIN` in `tools/ci_precheck.py` from that.
- The width is decided once, at the precheck: a run that started alone keeps its wide width when others start after
  it (bounded by `WIP_MAX` 24), and a narrow run does not widen when the others end.
- The precheck job itself (and main's single jobs) still queues behind *started* jobs; the reserve keeps that short
  once every running session is on the new rules.
- `version raised` branch runs (44 in 2 days) are full runs by design; most were catch-ups before 0383's rules.
- **A branch gets the width cap only from its own copy of the workflow:** branches that have not merged `main` since
  0400 still run every job at once (29 Nov 16:47: a `main` run waited while 0399, 0392, 0381a ran 17–20 jobs each).
- **Paste line for sessions started before 0400 merged:** "Task 0400 is merged: fetch main and read CLAUDE.md
  section 2 (ONE `[full run]`, the merge path first, the claim rule). Merge main into your branch with your next code
  push (only then do your runs share the slots). While building push lane runs only; ONE
  `[full run]` at the end; while you hold the version claim keep calling `python3 tools/ci_status.py --wait` (it
  returns within 9 min) until green or red – never end your turn holding the claim unless your last line starts
  WAITING FOR YOU:."
- **Owner's check:** none on the PC – on GitHub, a `[full run]` of a task's branch now shows "Width: N jobs at once"
  in its precheck summary and may take longer while many tasks build; merges should land within minutes of a green
  catch-up.
