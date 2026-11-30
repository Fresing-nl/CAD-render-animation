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
