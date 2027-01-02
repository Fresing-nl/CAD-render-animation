# 1051 – Shorter lead turns (lead, 2 Jan 2027, 17:30)

**Why:** a turn of the lead takes 45 minutes to well over two hours. The owner wants that shorter with the same checks. This file says where the time went, as far as it can be measured, and holds the briefs that follow from it.
**Exception to `tasks/SECOND-AI.md`, for these parts alone:** that file keeps the second AI away from the merge tools. 1051a may change `tools/merge_train.py`, 1051c the merge driver in it, 1051b may add one job started by hand in the private clips repository: only on their own branch, and only when the owner's prompt names the part. **A Claude session that did not build it checks 1051a and 1051c before the lead queues them.** Everything else in that file holds.
**Who:** second AI, one new chat a part · **Lead review before merge, every part** · do not queue, do not merge into `main` · end with "READY FOR THE LEAD: <number>"

## Measured

Four lead turns of 1 and 2 January. Source: the list of every tool call the chats made, set against commit and run times on GitHub. All times UTC. The record holds no time per call and no tokens; the minutes before a turn's first commit or run are missing, so the turns were longer than this.

| Turn | Measured part | Waiting for test runs | Calls | Times it asked for a run's state |
| --- | --- | --- | --- | --- |
| 1 Jan, night | 02:40 – 03:16, 36 min | about 26 min | 92 | 14 |
| 1 Jan, noon | 12:41 – 13:43, 62 min | at least 45 min | 111 | 20 |
| 1 Jan, evening | 21:35 – 22:20, 45 min | about 12 min | 122 | 20 |
| 2 Jan, afternoon | 13:42 – 16:05, 143 min | 52 min | 180 | 32 |

**Together: about 135 of 286 measured minutes went to waiting.** The 2 January turn in full: 52 min waiting · 51 min joining seven branches, mending and testing them (work for a worker by CLAUDE.md section 2) · 26 min reading five reports and hunting two faults, not separable · 14 min briefs, pages, the game's landing, the note.

**Why there is so much to join and mend:** `tests.yml`, 31 December to 2 January, 16:15: of 158 finished runs on task branches **94 were red**. On 31 of 94 task and lead branches the first finished run was green. A red run took 31 minutes (median). Of the 51 red runs since 1 January 12:00, **26 had a red real-app piece**, and 17 had `test_ci_tools` or `test_place_far_break` in them, the same two files over many branches.

**Single steps, timed on 2 January:** clone 41 s · fetch of all 1,813 branches 64 s · the same list by `git ls-remote` 0.4 s · `merge_train.py --red` 12 s a run, 51 runs in 175 s four at a time.

**Expected, not measured:** that fewer red runs follow when the second AI can run the real app itself (1051b), and how many minutes 1051d saves.

## The lead's rules from today (no new ones, CLAUDE.md section 2 kept to the letter)

1. No waiting inside a turn. A run that is not done: set a check-in, end the turn.
2. The lead joins no branches and mends no red test. Two or more finished tasks that clash or are red together become one joining task, as 1038 and 1041 were.
3. A status turn and a planning turn are two turns. A status turn aims at 10 minutes.

## Order

| Nr. | Part | Takes away | Start |
| --- | --- | --- | --- |
| 1 | **1051a** The train waits for the run, not the lead | waiting | now |
| 2 | **1051b** Blender 5.2.3 on the second AI's machine | red runs found only on GitHub | now |
| 3 | **1051d** One command for the state of everything | 14 to 32 questions a turn | now |
| 4 | **1051c** Two entries at one place settle themselves | joining rounds | after 1051a |
| 5 | **1051e** Review rows from the task's own file | rows typed by hand | after 1051d |

**Left out on purpose:** four cloud environments (at most two, and only when 1051b's numbers say so) · a second review system · a change to `AGENTS.md` (the second AI's part as a builder stands in `tasks/SECOND-AI.md`) · a new set of skills beside CLAUDE.md, `notes.py` and the briefs · a page to preview running work.

---

# 1051a – The train waits for the run

**Model:** GPT-6.3 Astra · High · **Branch:** `task/1051a-queue-ahead` · **Files:** `tools/merge_train.py`, its tests, `docs/dev/merge-train.md`

**Goal:** a finished branch is queued while its `[full run]` still goes. Nobody waits for the green.
**Background:** `queue()` refuses a run that is not green; `_ready()` sends a task back whose run does not prove it. `.github/workflows/merge-train.yml` already wakes at the end of **any** branch's Tests run, so no new clock is needed.
1. `--queue --when-green`: takes a `[full run]` that is still going. Every other check of `--queue` stays and runs at once (What's new, `--also`, lost lines, `--no-version`). Without the switch all is as today.
2. The line in `tasks/TRAIN.md` says that it waits for its run. Old lines are still read.
3. `_take` passes over such a line, it keeps its place, and the tasks behind it may ride. Run done: **`_ready` decides exactly as today**, with the same proof.
4. Red: the line leaves with the failing tests named. Only when every red piece ran out of its time or was GitHub's fault (`only_stopped`, `only_github`) are the failed jobs run again, once.
5. A newer push, a branch that is gone, a cancelled run, a run nobody finds: it goes back with one plain sentence. Nothing waits for ever.
6. `--queued` shows "waits for its run, 12 of 168 jobs open".

**Done when**
- [ ] Tests for each point, among them: a red run never rides; a lane run never counts; two lines, the first waiting, the second rides; the run turns green between two steps; GitHub does not answer
- [ ] A replay of 1 and 2 January with the stand-in for GitHub: the same tasks land in the same order, none earlier than its green run
- [ ] Somebody who did not write it tried to get an unproven branch onto `main`, and the report says how
- [ ] `[full run]` green, report filled in

# 1051b – Blender 5.2.3 on the second AI's machine

**Model:** GPT-6.3 Astra · Medium · **Branch:** `task/1051b-real-blender` · **Files:** `tools/web_setup.sh`, `tests/test_web_setup.py`, a new small check in `tools/`

**Goal:** a task of the second AI runs the real app in the right version before its `[full run]`.
**Background:** many reports say the download of 5.2.3 is refused there (403) and the desktop Blender is 4.3.2, which refuses the add-on (`tasks/1044/a/REPORT.md`, `tasks/1039-new-year-next.md`). The same was solved for the game's engine: a branch in the private `Fresing-nl/fresing-render-clips` holds it in pieces with a `get.sh` and a `README.md`. GitHub's own test machines do reach download.blender.org.
1. First find out what is refused: the site, or a mirror it sends you to. Write down the exact answer. If one more allowed site is all it takes, stop and say which: the owner sets that himself.
2. Else the same way as the game's engine: branch `tools/blender-5.2.3` there, made by one short job started by hand on GitHub from the official file, its sha256 checked against Blender's own list. Blender's licence text lies beside it. Minutes of that private repository are limited: one job, no schedule.
3. `web_setup.sh` takes the official site first, then that branch, then says plainly that it failed. **Never an older Blender in its place.** Claude's sessions set up as before.
4. `python3 tools/ready_check.py`: under 2 minutes, prints versions and paths, free memory and disk, starts the real Blender once under xvfb, one small real-app test. Last line "READY" or what is missing.
5. Nothing in the owner's settings is changed by the task.
6. **One cloud environment or two?** (owner, 2 Jan, 17:3x: more than one is fine when it is a real gain in usage and speed.) Measure on your machine, in minutes and GB: what a new task does before its first own work, by repository (fetching, set-up script, Blender, Godot), and what of it a task of the app and a task of the game each really need. Say what a second environment for the game alone would save per start, and what it would lack (game tasks also take machines out of the app). What cannot be measured from inside a task stands there as not measured. The lead and the owner decide; nothing is split by the task.

**Done when**
- [ ] In a **new** chat of the second AI: READY, and `ci_real_app.py --only pccheck` and one lesson ran there; times in the report
- [ ] What still only GitHub or the owner's PC can show stands in the report: Windows, graphics card
- [ ] `[full run]` green, report filled in

# 1051c – Two entries at one place settle themselves

**Model:** GPT-6.3 Astra · High · **Branch:** `task/1051c-entries-settle` · **Starts after 1051a is on `main`** · **Files:** a new `tools/merge_entries.py`, one call in the merge driver, tests

**Goal:** tasks that each add an entry to the same list no longer go back.
**Background:** in `tasks/TRAIN.md`, 31 December to 2 January, eight conflicts sent tasks back or held them. Two were in `pccheck/lines/motion.py`, one in `pccheck/lines/workspaces.py`, two in `tests/data/compat/fields.json` (a settled list already: find out why it still stopped); the others were real code and documents.
1. Only for named kinds of file: `pccheck/lines/*.py`, `core/functions/*.py`, `blender/tour_sets/*.py`, `docs/COMPANY-USE.md` tables. Only when **both sides did nothing but add whole entries**, read as Python and not as text. Both stay, in a fixed order.
2. The same id twice, an entry one side changed, anything not understood: a conflict, as today.
3. Make the real merges of 20 December to 2 January again. Table: conflicts before, after, entries lost (must be 0).

**Done when**
- [ ] The table, 0 entries lost; somebody who did not write it tried to lose one
- [ ] `[full run]` green, report filled in

# 1051d – One command for the state of everything

**Model:** GPT-6.3 Astra · Medium · **Branch:** `task/1051d-lead-status` · **Files:** a new `tools/lead_status.py`, tests, a line in `docs/dev/ci.md`

**Goal:** `python3 tools/lead_status.py --since 2027-01-02T16:05Z` gives the lead in under a minute what changed since then, on one page, and nothing else.
**Background:** use what is there: `merge_train.py --queued` and `--red`, `ci_status.py`, `task_list.py`. Do not write a second reader of any of them. It **only reads**: no push, no edit, no queue, no decision.
1. Branches with a commit since that time, without fetching all of them (GitHub's API or `ls-remote`, then only the changed). Per branch: number, last push, the last line ("READY FOR THE LEAD", "WAITING FOR YOU", "STOPPED"), state of its newest proving run **of that commit**, where the report is.
2. Groups: **to read** · **red** with its failing tests · **waits for the owner** · **running** · **running, no push for 45 minutes** · **can start now** by `TASKS.md` (waits landed, no branch yet).
3. **Red for several:** a test that is red on two or more branches, or on `main`, stands on top once with its branches. That is one fault, not five.
4. What it could not ask says "unknown", never green and never left out. Rows and branches that say different things are listed.
5. `--repo <folder>` for the owner's other repositories: their branches and runs only. Output stays on the screen; nothing of a private repository goes into a file here.
6. `--clock <stage>` notes the time in a file in /tmp; `--clock end` prints minutes per stage in one line for the lead's note. So the next ten turns are measured without extra work.

**Done when**
- [ ] On the state of 2 January 13:40 UTC it finds every branch, red test and finished report the lead then found by hand (`tasks/answers/2027-01-02.md`): nothing missing, no false green; the comparison stands in the report
- [x] Time measured with 1,800 branches; tests with a stand-in for GitHub, also for no answer, half an answer and a branch pushed over
- [ ] `[full run]` green, report filled in

## Report 1051d

Built on `task/1051d-lead-status`. The command reads remote tips twice. A changed tip loses its result. The train and task-list readers supply the queue, proof rules, failing tests and rows. Only the stage clock writes anything, under `/tmp`. For another checkout the command skips task files and shows each workflow on the tip.

**Replay, 2 January at 13:40 UTC.** I took the public branches named in the afternoon note, walked their first parents to the cutoff and checked GitHub's runs on those commits. I treated runs updated later as still going. The note was written at 15:00 UTC and includes later results. The proxy refused repository activity (403), so these are commit times. I could not reconstruct deleted refs, the time a branch name was created, or changes pushed over since then.

| Public branches checked | What was visible at the cutoff |
| --- | --- |
| 1044a, b, c and 1041e | Four proven greens. 1041a was still running (53305114598, finished 14:07). |
| 1041b, c | Both red on `test_place_far_break.py::test_the_edge_follows_undo_and_a_second_scene_has_its_own`. One more piece on c unknown. |
| 1040d, 1021d | Both red on the PC check, 1021d also on renderstop. The available annotations did not show the individual PC line. |
| 1042c, both branches | The joined tip 896dc90 had red run 53230074714 on the original branch. It named test_ship_levels, test_ship_mended, test_ship_moves_joints and test_ship_whole. Some logs unknown. The later two-boat work had no run of its own. |
| 1041d, f | Both had reports and newer unproven changes. The green truck run in the afternoon note came later. |
| 1017r, 1046a, b, d, 1047a, b | Reports found for 1017r, 1046d and 1047a, b. 1017r and 1047b still had work in progress. 1046a, b had progress files only at the cutoff. |

19 public tips, 17 separate report files, four proven greens. No green borrowed from a different branch. The later joins, private 1014b, and the superseded failures in the 02:10 note are outside this comparison. I could not prove an exact match to the later note or read every failed job.

**Checks.** 14 status tests passed, including 1,800 refs, a missing or partial response, a moved branch, a lane run and a shared brief. The task-list and train tests also passed (61). No app change. No subagents. The brief requested GPT-6.3 Astra · Medium. The runtime identifies Codex on GPT-6 without exposing the picker variant or effort. Medium seemed appropriate.

**Time.** On this four-core cloud checkout with 1,836 live branches, the example command took 48.6 s for 49 lines, including a second tip check (four moved, shown as unknown). An earlier run took 95.4 s opening old failures. Rows quiet since before the window now get their age without reopening those runs. With activity denied, time depends on how many tip commits the checkout already holds and on GitHub response times.

**Full run.** Two requested. Run 53328040021 stopped in precheck for the new test file’s missing timing. The timing command passed all 14 tests and recorded 2 seconds. [Run 53328425125](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328425125) on `89a4e1017` finished red. The sole failed test job was [Linux real app r41](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53328425125/job/165153820128). Lessons passed 39 of 40 checks. The cleanup check found two copies each of `_after_undo` and `_before_load`. This branch changes no app or lesson code. Both retry endpoints returned HTTP 403 here. The lead can use **Re-run failed jobs** on the run page. No queue or merge.

# 1051e – Review rows from the task's own file

**Model:** GPT-6.3 Astra · Medium · **Branch:** `task/1051e-review-rows` · **Starts after 1051d is on `main`**

**Goal:** the lead reads a finished task and says yes; its row on the Reviews page is made by a tool.
1. A task for the owner's look leaves `tasks/<number>/review.json`: the four lines of `tasks/OWNER-PAGES.md`, what he decides, its pictures and clips by name, branch and commit. Clips stay in the private clips repository, only the name stands here.
2. A tool checks it (four lines there, files there, clips play through, H.264 and yuv420p, size) and makes the row's data and one contact sheet for the lead. It publishes nothing. Rows he answered are listed, so their clips can go; the page's limit of 256 MB is counted.
3. The same for a row of "Tasks to start", from `TASKS.md` and the brief.
4. Try it on one task with pictures and one with a clip. The lead puts them on the page; the owner looks on his phone.

**Done when**
- [ ] Both rows look as today's, made without typing; `tasks/TEMPLATE.md` and `OWNER-PAGES.md` name the file
- [ ] `[full run]` green, report filled in
