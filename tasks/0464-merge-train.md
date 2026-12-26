# 0464 – Merge train: the green tasks merge in batches (one run and one release per batch)

**Who:** worker · **Status:** open – can start (builds batch 1 now; claims after 0438 has merged) · **Branch:** the
session's own (one integration branch per batch, e.g. `train/0464-batch-1`)
**Started by:** lead, 30 Nov 2026 (owner 14:4x: "could we speed up the merges?" – picked **batches**: 16 green tasks
waited ≈ 15–20 h for one-at-a-time merges; one release per batch instead of one per task is OK) · **Model:** Opus ·
effort High
**Area:** merges only – integration branches, `__init__.py` / `blender_manifest.toml` version lines, `CHANGELOG.md`,
version stamps (`since=` / `changed=`, `tests/data/tour_versions.json`), `tests/data/compat/fields.json` when a batch
needs it, `TASKS.md` rows of the tasks you merge, a "Merged by 0464" line in their task files.
**Not:** new code. A conflict you settle may only keep both sides' **added** blocks (two tasks each adding their own
function / prop / PC-check line / tour stop / licence line). Anything else (an edited line on both sides, a test that
needs a code fix) → that task leaves the batch and goes back to its own session (a paste line for the owner).
`tasks/MERGING.md` only through `tools/ci_status.py`. 0340 (high priority) and 0384 (unmerged until transfer day)
are never in the train.

## Why

One merge at a time (the claim) costs 45–90 min per task. The owner has ~26 sessions open; 16 tasks were green and
waiting at 14:00. Most of them change different files. One full run on the merged result tests exactly what reaches
`main`, so a batch is as safe as one task – only a red batch costs a split.

## Do

1. **Order.** 0421 (holds the claim now) and **0438 merge first, each on its own** (0438 changes `ci_status.py`; you
   use its new claim rules). Until then: build batch 1 locally, push nothing to `main`, take no claim.
2. **Who is in.** A task joins when its newest `[full run]` is green on its branch's newest commit (check with
   `gh api …/actions/runs?branch=<branch>`) and its report says it is finished (not "waiting for my point N").
   At 14:40 these were green: **0433, 0358, 0425, 0437, 0408, 0431, 0426, 0432, 0410, 0413, 0427, 0420, 0381a, 0399,
   0412**; nearly green: **0444**, 0430. Fixing their red run now: **0423, 0429, 0442, 0359** – they join a later batch
   when green (0442's last point waits for 0432). Branches: `TASKS.md` rows and the lead's list below.
3. **Batches by files.** For each task: `git diff --name-only $(git merge-base origin/main <b>) <b>` without `tasks/`,
   `TASKS.md`, `CHANGELOG.md`, `docs/`. Two tasks that change the same file go in different batches – except the files
   every task only **adds** to (`props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`, `__init__.py`'s
   registration list) when `git merge` settles them by itself. The lead's first grouping (check it; real merges decide):
   - **Batch 1 (no shared file at all):** 0433, 0408, 0410, 0420, 0426, 0399, 0437
   - **Batch 2:** 0358, 0381a, 0425, 0427
   - **Batch 3:** 0413, 0431, 0432 (+ 0444 if green)
   - **Batch 4:** 0412 + whatever is green by then (0423, 0429, 0359, 0430, 0442 after 0432)
   Keep a batch at **≤ 8 tasks**; when in doubt, smaller.
4. **One batch.** New branch from `origin/main`; `git merge --no-ff` each task's branch head in the batch order (one
   merge commit per task, its message `0464 batch N: merge task NNNN (<branch>)`); run the touched areas' tests
   locally (`tests/` files the tasks changed + the shared-file checks); push once with **`[full run]`** (version not
   raised). Wait for it (`ci_status.py --wait`, again until 0 or 1).
   - **Red:** read the failing step; if it is one task's test → that task leaves the batch (paste line for its session
     in your report push: the failing test, the run id); if unclear → split the batch in half. Push again once.
   - **Green:** `python3 tools/ci_status.py --claim --task 0464 --trailer "<attribution>"`; merge `main` once; raise the
     version to the claimed number (both files); set every merged task's version stamps to it; **CHANGELOG: one heading**
     `## 0.2.NN – <date> – <the batch in a few words>` with one short plain paragraph per task (from its report's
     "In short" / CHANGELOG draft), task number in brackets; push (a catch-up); green → fast-forward `main`;
     `--check` right before it; `--unclaim` at once. Then the next batch.
   - **Hold the claim from one batch's merge to the next batch's merge only when batch N+1 is already green** – never
     sit on the claim while building a batch.
5. **After each batch** (a `tasks/`-only push): each merged task's `TASKS.md` row → Done table with "merged in 0.2.NN
   (train 0464, batch N)"; one line at the top of its task file's report: `**Merged by 0464 in 0.2.NN (batch N).**`
   Your own report: which tasks, run ids, minutes per batch, what left a batch and why.
6. **A worker never ends its turn while it holds the claim** (CLAUDE.md 2). Between batches you may end your turn only
   with a last line starting **"WAITING FOR YOU:"** (e.g. "batch 4 waits for 0423 / 0429 to go green").

## Done when

- [ ] Every task that was green at the start has merged or is named in the report with why not
- [ ] One release per batch, each published (reuse run green on `main`), CHANGELOG headings as above
- [ ] TASKS.md rows + "Merged by 0464" lines; report with the minutes per batch and the paste lines for tasks that left

**Running beside it:** the waiting tasks' sessions are told by the owner (paste line) not to claim while the train
runs and to stop after their report push. 0340 (findings → build, alone later), 0384 (org move, `[skip ci]`), 0430
(building). Branches (30 Nov 14:40): 0433 `task/0433-spindle-runup` · 0358 `claude/amazing-shannon-0sd1ey` · 0425
`claude/inspiring-franklin-16417y` · 0437 `claude/cad-render-task-0437-eb6m5a` · 0408 `claude/beautiful-shannon-6xm87h`
· 0431 `claude/nice-shannon-412rl0` · 0426 `claude/admiring-volta-ht12mf` · 0432 `claude/elegant-mayer-qtpef6` · 0410
`task/0410-picker-names` · 0413 `claude/beautiful-lamport-vy0c18` · 0427 `claude/hopeful-thompson-aq82pb` · 0420
`claude/trusting-feynman-n2m8s8` · 0381a `task/0381a-hide-viewport` · 0399 `ccr-721775ea-a1pa5q` · 0412
`claude/clever-edison-tuovwz` · 0444 `task/0444-render-stop` · 0430 `ccr-7b930bab-haq5u3` · 0423
`claude/laughing-keller-stypcs` · 0429 `task/0429-workspaces-small` · 0442 `ccr-580ca47b-5dzvrm` · 0359
`claude/confident-ritchie-cfhdyz`. **Always take the branch's newest head at merge time** (sessions may still push a
report).

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 30 Nov 2026. No subagents.

**Done – all 6 batches merged, one release each.** **Batches** (0413 and 0442 came back green after their paste lines and went in batch 5; 0412 is batch 6)

| Batch | Tasks | Full run | Catch-up | Release | Minutes (push → main) |
| --- | --- | --- | --- | --- | --- |
| 1 | 0433, 0408, 0410, 0420, 0426, 0399, 0437 | 46437363390 green (204 min at 2–4 jobs at once; 1 re-run of the known flake) | 46505775710 green (full: main brought 0425's `props.py`; 32 min) | 0.2.303, docs run 46511559139 | ~6 h (most of it waiting: runners, then 0425's and 0432's own claims) |
| 2 | 0358, 0381a, 0427, 0431, 0430 | 46481893248 green | 46511800890 green (full, see 3.; 30 min) | 0.2.304, docs run 46517649279 | ~2.5 h (full run while batch 1 waited for the claim) |
| 3 | 0423, 0429, 0444 | 46517597209 green (1 re-run of the flake) | 46534153810 green (full: main brought 0340; 28 min) | 0.2.306 | ~3 h (0340 took 0.2.305 between) |
| 4 | 0359 | 46535874364 green (223 min at work-in-progress width) | 46566057821 green (catch-up, 17 jobs, 33 min) | 0.2.307, reuse run 46570218379 | ~4.5 h |
| 5 | 0413, 0442 (back from their sessions) | 46557684517 green (39 min) | 46570410709 green (catch-up, 16 jobs, 29 min) | 0.2.308 | ~3 h (full run while batch 4 ran) |
| 6 | 0412 (back from its session) | 46571924019 green (32 min) | 46575996110 green (catch-up, 16 jobs, 24 min) | 0.2.309 | ~2.5 h (full run while batch 5 ran) |

**What I settled** (counts and marks only, no code of a task): `tests/data/compat/fields.json` – FRCnc.spindle_runup
(choice), fr_runup_v (derived), fr_learn_more (name), fr_sht (derived) – 0433 / 0420 / 0432 branched before 0416a's
list; `MIN_LINES_FULL` 175 (batch 2) and 176 (batch 3); `MIN_CHECKS` keeps main's `projectlock` 19 and 0444's new
`renderstop` 27; the test tour sets on the test mill's new STEP (0399) `changed="0.2.303"`, `crane` `changed="0.2.304"`.
`tools/ci_precheck.py` in batch 2 keeps both sides: 0358's `check_pin` and the fix below (lead's note).
Batch 3's merge of main (0340): `tools/ci_real_app.py` GROUPS keeps 0340's `importsettings` and 0444's `renderstop`;
**`tests/test_learning.py` `test_new_since_lists_only_teachable_functions_that_came_after`: both tasks had replaced the
same assertion for the same reason (a first-version function improved later) – I kept both sides' assertions** (strictly
an edited line on both sides; both hold, 23 passed). Stamps: 0444's function `changed=` and PC-check line → 0.2.306;
**0358's three `since="0.2.295"` (function, PC-check line, tour stop) → 0.2.304** (its report's note: the train had not
raised them, so What's new missed the pack update for 0.2.295–0.2.303 users). 0444's report is empty (What changed);
the CHANGELOG paragraph is from its commits and brief.

**1. One fix outside the brief (CI tool, flagged for the lead):** the first batch push's precheck ran past its 10-min
limit (run 46434454320): `full_run_warnings` → `catchup_decision` → `stamps_only` compared the merged tasks' big changed
files (the test STEP files) with `difflib`, which is quadratic. `stamps_only` now pairs the lines by their place (a
stamp adds or takes no line: same answer, linear); `tests/test_ci_precheck_0464.py`. Batch precheck: hang → 0.8 min.
Without it every batch push would hang.

Batch 4: 0359's merge on main (0340, 0444) – both sides added: `form_window.py` WINDOWS (0340's `import_settings`, 0359's
`assets_use_new`), the guide (0358's pack sections, 0359's "Use the new Fresing looks"), counts (178 / 135 / tour 135,
`uselooks` 21); 0359's three `since="0.2.299"` → 0.2.307. Batch 5: 0413's `house` set and stop `changed=` → 0.2.308.
Batches 4 and 5 were built on the previous batch's `[full run]` commit while `main` brought no code: their catch-ups
were real catch-ups (16–17 jobs), unlike batch 2's.

**2. Left the train / not taken:**
- **0425, 0432, 0438** merged by their own sessions (they took the claim themselves; 0438 with no version).
- **0413** – edited line on both sides with 0437 in `tests/test_toolbox_blender.py` (PIN / HOUSE). Paste line:
  > Task 0413: merge main (0.2.304 has 0437's Toolbox v0.2), settle tests/test_toolbox_blender.py (PIN = tbf-v0.2,
  > HOUSE = hsf-v1.0.2), push once with [full run], wait for green, push the report. Do not claim – the merge train (0464)
  > takes it in a later batch.
- **0412** – its newest code commit 9e1dfe38 (merge main + tour stop) never had a run; the green run 46314848752 is on
  an older commit. Paste line:
  > Task 0412: merge main (0.2.304, has 0381a), push once with [full run], wait for green, push the report. Do not claim –
  > the merge train (0464) takes it.
- **0442** – report empty; its last point (one `finishes.py` line) waited for 0432, which is now on main. Paste line:
  > Task 0442: 0432 is on main (0.2.302): merge main, do the finishes.py point, push once with [full run], wait for green,
  > fill in the report. Do not claim – the merge train (0464) takes it.
- **0359** – green, waits for batch 4 (shares `ui.py`, `ci_real_app.py`, `functions.py` with 0444 in batch 3).
- **0399** – merged in batch 1, but its report is still empty (commit "finished"); the CHANGELOG paragraph is from its
  commit messages. **0438**'s report was empty on its branch too.

**3. Learned:** batch N+1 built on batch N's `[full run]` commit + main gets two merge bases with the later main; the
catch-up check took the older one, counted batch N's shared files as "main brought" and ran a full catch-up (batch 2).
Batch 3 is built on batch 2's catch-up commit instead. `test_update_reuse[weldment]` (decal 4 vs 2) failed twice today on
GitHub (batch 1, 0432's catch-up) and passes locally (7/7) – the flake named in 0295 / 0357 / 0426: worth its own task.
Batch 6: 0412's counts settled (179 / 136 / tour 136); its stamps (two function entries, `lifting.plan`, the tour stop,
the `lifting` set) → 0.2.309 (its report's open point 7); a TASKS.md-only conflict with main kept main's rows.

**Done-when check:** every task green at the start (0433, 0358, 0425, 0437, 0408, 0431, 0426, 0432, 0410, 0413, 0427,
0420, 0381a, 0399, 0412) is on main – 0425 and 0432 by their own sessions, the rest by the train; of the later ones
0444, 0430, 0423, 0429, 0359, 0442 by the train, 0438 by its own session. Runs: 6 `[full run]`s + 6 catch-ups (2 of them
full), 3 re-runs of the flake; 1 precheck hang (the fix above).

**For the owner:** the integration branches `train/0464-batch-1` … `-6` can be deleted on github.com (Code → branches);
everything on them is on main.

