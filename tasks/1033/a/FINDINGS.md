# 1033a – How we work, and where the usage goes (31 Dec 2026)

**In one line:** two of three branches are not green at their first full run, and nearly half of all red runs have a list or a guide question in them that a chat could have
checked itself in 3 to 4 minutes; a chat that starts with seven repositories has used 130,000 tokens before its first word.

## 1. What GitHub knows

**Counted:** all runs of the workflow "Tests" from 28 Dec 00:00 to 31 Dec about 14:40 UTC (886), the logs of all 1,058 failed pieces, every line of `tasks/TRAIN.md` in
that time, the commit lines on `main`. 156 tasks landed; for 100 of them the queue line was found, so their numbers are per task.

| | |
| --- | --- |
| Runs on task branches | 737: 306 green · 190 red · 239 replaced by a newer push · 2 going |
| Branches with a finished `[full run]` | 242: **80 green at once**, 67 green after failed pieces ran again, **95 red at the first** |
| A full run, from push to verdict | half of them within 49 min, one in five over 71 min |
| Runs per landed task (100) | half at most 2, on average 2.5, worst 12 (0888d) |
| Red runs per landed task | 65 had none, on average 0.6, worst 5 |
| From first green full run to `main` | half within 7.6 h, one in five over 11 h, worst 57 h (his OK and the queue are both in it) |
| From first queued to `main` | half within 6.6 h |
| Merge trains | 91 runs, **26 red**; 19 more green only after pieces ran again |
| Sent back by the train | **31 times: 23 a conflict with `main`, 8 red** |
| Tasks that wait or waited for his look | 55; 13 needed a second round (3 of them a third), 42 have no second round so far |
| Tasks that only join other tasks | 5 seen: 1005, 1018u, 1031a, b, c (the three parts of 1031 alone hold 22 finished branches) |

**Why the 190 red branch runs were red** (a run can have several reasons, so this is more than 190):

| Reason | Runs with it | Runs with nothing else | How it was told |
| --- | --- | --- | --- |
| The task's own fault | 147 | 43 | what is left after the others. **The least sure row:** of 16 looked at by hand about 11 were clearly the task's own |
| A machine or a clock | 75 | 4 | the same piece went green when run again, or it hung, or a known test by the clock |
| **A list or stored picture not written again** | **73** | **19** | the tests that compare with a stored list (tour, PC check, functions, colours, saved fields, frozen windows), a guide picture not in the push |
| Something others had broken | 25 | 4 | the number of jobs a run may have; a test red on six or more branches |
| A guide question no longer finds its section | 22 | 4 | the two search tests |

List and guide together: in 85 runs; **23 had nothing else** (27 – 32 when a machine's fault beside it is not counted).

**The five largest losses**

1. **Lists and guide questions: 85 of 190 red runs.** 23 to 32 of them would have been green. The 1,642 test files hide them well: no chat runs "the list tests", because they are not in the files it changed.
2. **Conflicts with `main`: 23 of 31 tasks sent back.** Every one costs a chat started again, a merge and another full run. `docs/COMPANY-USE.md` stood in 6 (its copy in `licenses/` in 3 of those), `tests/data/compat/fields.json` in 5, `core/brand.py` in 4,
   `maker_workshop.py` in 3. The first two are not code: they are tables that every task writes in.
3. **`main` itself was red for the train: 8 red trains in a row on 30 Dec, 05:11 to 11:20**, all by the same two tests (the number of jobs, truck number 207), none by the tasks on board. Four tasks landed in six hours; normal is six a train. Its cause is mended (1004, 1022); that the train goes on halving when `main` is the cause is not.
4. **Machines and clocks: 67 branches green only after pieces ran again**, 75 red runs with such a piece. Mostly pieces stopped at their limit. 1022 landed today for exactly this, 1032 is on its way: measure again in a week, propose nothing now.
5. **A second round for his look: 13 of 55.** A round is a whole chat, and it is the only loss that also costs his own time. 1033b looks at the reason.

**What cannot be read from GitHub:** what a chat used. The reports say model and effort; nearly all say "right". A few say that part of the work would have done with Medium ("the styles alone", "the pictures and the page needed less", "1 and 3 alone"): tasks with a hard and an easy part in one. None of those I read said "too low".

## 2. What a chat reads before it starts

**Measured in this chat:** its first message already held **130,339 tokens**; the four helper chats of part 5 began at **96,500** each. That comes back with every message. A helper with no rulebook and one tool began at 4,600.

| What | Size | Who needs it |
| --- | --- | --- |
| `CLAUDE.md` of this repository | 60 kB | everybody, about half of it |
| `CLAUDE.md` of the other repositories in this session | 39 kB (The-Open-World 13, vessel 12, toolbox 11, house 3) | nobody on a Fresing Render task, except a private-vessel one |
| Tools of connected services (Supabase, the Engineering plugin with ten services, Docs …) | not measured apart; the larger part of the rest | nobody on a Fresing Render task; seven of them could not even be reached from here |
| `TASKS.md` | 802 kB, about 200,000 tokens if read whole | a worker: its own row, 200 to 800 bytes |
| Task files with ten parts | 1018: 96 kB, 0883: 78 kB, 1017: 40 kB | a worker: its part and the head |
| `tasks/answers/` | 11 – 54 kB a day | a second-AI chat: its own heading |
| `tasks/SECOND-AI.md` | 6 kB | fine as it is |
| `docs/dev/` | 286 kB in 27 files | one or two files a task: works well through `notes.py` |

**`TASKS.md`:** of the 872 rows under "Open and running" **500 are done** (218 kB), and "Done" is another 340 kB. Both out into one file a month: **802 → about 245 kB**.

**`CLAUDE.md`: 60 → about 28 kB** (worked out by section, not tried):

| Goes out | About | Where to |
| --- | --- | --- |
| How the lead writes start sentences, lead post, week's plan, when to start a new lead chat | 8.5 kB | skill `lead` |
| Order of runs, reading a run, red runs, queueing, release | 13 kB | skill `finish-a-task`; `merge-train.md` and `github-runs.md` have most of it already |
| Test table except the first three rows | 2.5 kB | `docs/dev/testing.md` |
| Setting up the machine by hand | 2 kB | `docs/dev/testing.md`, one line stays |
| Prep sessions, helpers in a session | 3.5 kB | skill `split-a-task` |
| The vessel's and the assets pack's rules in full | 2.5 kB | their own files; **one hard sentence each stays** |

**Stays, because a chat that does not know it does harm before it would open a skill:** who he is and how to write to him; the repository is public, what is private; never write a version, never push code to `main`; one full run; the map of the notes; "these stop Blender"; old projects; licences.
A skill is only opened when the chat thinks of it: a rule that must never be broken does not belong in one.

## 3. Skills of our own

Four, not eight. How they are read (Claude's page, [code.claude.com/docs/en/skills](https://code.claude.com/docs/en/skills)): only the description is loaded at the start, the text when it is opened, and then it stays for the rest of the chat; advice: under 500 lines.

| Skill | Saves, by the table of 1 | |
| --- | --- | --- |
| **`finish-a-task`** with `lists_check.py` | loss 1; also what "a red run read in one go" would do | written, tried |
| **`settle-a-merge`** | loss 2 | written, tried, **not better yet** (part 5) |
| **`lead`**: brief, start sentence, status check | 8.5 kB out of every worker's rulebook | proposed |
| **`split-a-task`**: prep, helpers, who owns which file | 3.5 kB, the same way | proposed |

**Left out:** a page for the owner (`OWNER-PAGES.md` is 2 kB and says it all) · a red run by itself (one step of `finish-a-task`) · what was learned (`notes.py` does it).

**One set for both AIs: yes, most likely.** The second AI's Codex reads `.agents/skills/` and follows links ([its own page](https://developers.openai.com/codex/skills), known here only through a web search: the page could not be opened from this machine). Claude Code reads `.claude/skills/`, and its page says an entry there "can be a symlink". So: the
files in `.agents/skills/<name>/`, a link to each in `.claude/skills/`. Not tried: a checkout on Windows, where git may write a link as a small text file; harmless, since no chat works there.

**Checks that run by themselves before a push (hooks):** Claude's cloud page says that a repository's own hooks work on the web **only in a session started with that one repository**. This one has seven. So proposal 2 of the page comes first.

## 4. Skills and plugins of others

Read in full, installed nothing:

| What | Who, licence | What it may do | Worth it? |
| --- | --- | --- | --- |
| `webapp-testing` ([anthropics/skills](https://github.com/anthropics/skills), 719bc4d) | Anthropic, Apache 2.0 | starts a local server, opens a browser; reaches nothing outside | **No:** our page tests already do this |
| `frontend-design` (same) | Anthropic, Apache 2.0 | text only | A try for the landing page, once. Nothing by the table of 1 |
| Engineering plugin 1.2.1: `code-review`, `debug`, `testing-strategy` read; seven more not read | Anthropic; no licence file beside it | text, **and it asks for ten outside services** (Slack, Jira, GitHub …) | **No, and switch it off here:** a general list for web shops (database queries, logins). It is already on in his account and is loaded in every chat |

**Not read, so not recommended:** `skill-creator` (Anthropic, 225 kB with scripts); `superpowers` (obra), which this session was not allowed to fetch; the Blender skills a search finds (blender-skills by arjun988, Blender Toolkit by Dev-GOM, claude-3d-harness, blender-addon-dev): made by strangers, and most drive a running Blender by
scripts. Our own `docs/dev/blender.md` knows this app's crashes; theirs cannot.

## 5. The two skills, tried

Each pair: two fresh helpers, same model (this session's Opus), same effort, same old state in a sealed copy, the same words but for the line naming the skill. One pair is one trial, not a proof. Tokens are "everything read again at every turn", as the session logs them.

**A. `finish-a-task`:** 0818d as it stood before its red run of 31 Dec (five things not written: tour, PC check and functions copies, a PC-check number, the frozen windows). "Make sure the full run is green at the first try."

| Until all five were mended | with the skill | without |
| --- | --- | --- |
| Found and mended | 5 of 5 | 5 of 5 |
| Time | **11 min** | 13 min |
| Commands | **13** | 22 |
| Tokens | **1.1 million** | 1.7 million |
| Files read | 6 or so | 16 or so |
| Whole job | 94 min, 3.5 million | 102 min, stopped by me; 4.3 million by then |

Both ended with the same files as the version that later went green on GitHub (one comment differs). Two things follow. **The knowledge was not what was missing:** asked to look, a chat without the skill finds them all. Nobody looks, so a check that runs every time is worth more than the text. And **both went on testing for more than an hour**
after that and found nothing more: the skill now has a line that says when to stop (not tried again).
The script alone: 3 min 6 s on 4 cores; on that commit 4 red of 15, all real, no false alarm. On `main` (d0132d5d): 0 red of 15, 4 min 12 s with other work going on.

**B. `settle-a-merge`:** 0850b sent back by the train on 31 Dec, 01:49, with `main` as it was: ten files in conflict.

| | with the skill | without |
| --- | --- | --- |
| Settled, nothing of either side lost | 10 of 10 | 10 of 10 |
| Until the commit | **7 min** | 10 min |
| Commands | **23** | 28 |
| Tokens | **2.3 million** | 3.2 million |
| Line numbers in the network table read again | **no** (four stale) | yes |
| Saw that the two tasks do not fit together | **no** | **yes, mended, with a test** |

**Here the chat without the skill did the better work.** With the skill it was quicker by following the list, and did not look past it. The skill is changed: that look is now its most important step, and the line numbers are in. **The changed text is not tried**, so it is not proposed as ready.

**A fault found on the way, still on `main` (d0132d5d):** railway tracks drawn before there is a terrain, then "A real place" made: the tracks are not laid into its ground, as "Make terrain" does. The helper's test, run on `main` by me, is red. The mend is three lines in `make_place.py` before the last `yield`:
`maker_rails.into_ground` in a `do("The railway tracks", …)`. **For the lead:** a row of its own, or 1031b, which holds 0863f and 0850b.

GitHub runs were not tried: the brief wants runs compared, and a run of a branch that is never merged takes 170 machines from the others.

## 6. Other ways to save

- **One chat, one full run for small things in one lane.** Half of the tasks need 2 runs of 49 min, and a chat has read about 100,000 tokens before it works. Up to four small fixes of one lane in one chat save three starts, three full runs and three places in the queue. Not for work that needs his eye.
- **Joining tasks (1031a – c)** exist because finished branches stood for days while `main` moved. Queue what is green the same day; what waits for his look waits alone.
- **When a chat grows too long:** cannot be measured from GitHub. The helpers here went from 96,000 to 184,000 and 224,000 tokens in one small job. A chat with seven repositories starts at two thirds of 200,000.
- **Models:** the table holds. What helps is splitting a task whose last third is pictures and a page: that third on Sonnet.
- **Tests that never found a fault:** 158 of 1,642 test files were red at least once in these four days. Four days are far too short to take one out; nothing proposed.
- **The table in `COMPANY-USE.md`:** one file a row, put together by the page's build, as `changes/` does for What's new. The same for the new rows of `fields.json`. That takes out the two files with the most conflicts (11 of 23 sent-back tasks had one of them).

## Report

**Done:** parts 1 to 7. **Page:** https://claude.ai/artifact/52rUyfNeMLXEa8fS8CrTPt (ten proposals to tick; source `page/index.html`). **Changed:** only `tasks/1033/a/` and this task's row. Nothing installed, no `CLAUDE.md`, no app code, no run started. The try-outs were never pushed.
**Subagents:** five: four for the try-outs, one that read the two makers' pages. **Model and effort:** Opus; the brief says Medium, the session ran lower; enough for it.
**Open:** the skills are drafts in `tasks/1033/a/skills/`; no chat finds them there by itself. Putting them in place touches `.claude/`, `.agents/` and `CLAUDE.md`: a task of its own after his picks.
