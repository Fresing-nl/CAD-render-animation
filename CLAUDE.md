# CLAUDE.md – how the AI works on Fresing Render

Read this first in every chat that works on this repository. Then read `TASKS.md`.
Keep this file current: when a rule or a way of working changes, change it here in the
same commit.

## 1. The project and the owner

**Fresing Render** is an in-house app for photo-realistic renders and animations of large
STEP assemblies (offshore wind / cable-laying machines, CNC mills; up to thousands of parts).
It is a Blender 5.2.3 LTS extension plus an app template ("Fresing Render" on the Desktop),
rendered with Cycles. Windows only for users; development and tests run on Linux.

**Owner: Sebastian (Fresing).** Designs machines in Autodesk Inventor Professional 2027 and
Fusion. Not a programmer. He tests on his own PC: Windows 11, AMD 24 cores,
NVIDIA RTX 3090. No chat and no GitHub test machine has a graphics card. GitHub tests the
Windows install, the self-test and the in-app update on a Windows machine at every push
(section 5); working in the app on Windows and everything on the graphics card (GPU renders,
render speed) only he can test, on his PC.

How to work with him:
- Plain language, short. Results first, no account of the effort. No code unless he asks.
- Anything he has to do on his PC: numbered steps, click by click, with the exact names of
  buttons and menus. Say what he should see when it worked.
- Say plainly what was measured where ("on the 2-core test machine", "on your PC") and what
  is an expectation. Never present a guess as a measurement.
- He decides priorities, tests on his PC and approves releases.

## 2. How the work is organised

**One lead chat** (the chat in the claude.ai project "STEP rendering App" that the owner
works with) plans, writes task briefs, answers the owner's questions, keeps `TASKS.md` and the
progress note current, and reads the reports and changes of finished tasks.
**The lead does not build or test** (owner's rule, 4 Nov 2026): anything expected to take more
than about 5 minutes of work goes to a worker chat – features, fixes, tests, measurements,
releases. Planning and writing briefs stay with the lead, also when they take longer. Small
edits to `CLAUDE.md`, `TASKS.md` and task files are fine for the lead.

**Worker chats** take one task each (a feature, a fix, benchmarks, the user guide, an independent
review). The owner starts them by hand. **The lead tells the owner when a task should go to another
chat and gives the exact sentence to paste, with where, which model and which effort**, for example:

> **Claude Code on the web · Opus · effort High**
> Read CLAUDE.md and TASKS.md in github.com/Fresing-nl/CAD-render-animation and do task 0013. You have my permission
> to push to main: the task list and the merge train's queue, without asking me. When your full run is green, push your
> report to your branch, queue for the merge train and end your turn.

**A start sentence only when the task can start now** (owner, 20 Nov 2026): the lead gives a task's sentence only
when the owner can start it at that moment – its brief is on `main`, every task it waits for is merged and its lane is free
(the number of code tasks already running is **never** a reason to hold a sentence back: section "Saving usage", Round 2) – **and the task has not started yet**: no branch of it on GitHub (`git fetch --depth=1 origin '+refs/heads/*:refs/remotes/origin/*'`, then `git for-each-ref --sort=-committerdate` and the branches' last commit messages), TASKS.md not "running" or "done"; when a previous lead chat gave its sentence near its end, ask the owner before giving it again (owner, 20 Nov 2026, after 0244 got a second sentence). A task that still waits gets one plain line ("0241: after 0221 and
0236 are merged") and **no** sentence; the lead gives the sentence in the status check where it becomes startable.
**Exception (24 Dec 2026):** a brief may say "starts from NNNN's finished branch": NNNN is built, its full run was green and only
the owner's OK or the train is open. The worker merges that branch into its own first and queues only when NNNN is on `main`.

**The permission to push to `main` is in the start sentence** (owner, 16 Nov 2026): a web session may push only to its
own branch unless the owner says otherwise in the chat, and a worker that stops to ask waits unseen (0164 waited over
an hour). Every start sentence the lead gives carries that line – also with the merge train (task 0584e): the "running"
line and `--queue` push `tasks/` files to `main`. A worker that still has to stop for the owner says so
in one line starting **"WAITING FOR YOU:"**, and pushes its branch first, so the lead sees where it stands. The lead
flags any running task with no push for about 45 minutes at each status check.

**Where the chats run** (owner's decision, 5 Nov 2026):
- **Lead:** a chat in the claude.ai project "STEP rendering App" – it keeps the progress note there
  and talks with the owner.
- **Workers:** Claude Code on the web (claude.ai/code), one session per task, repository
  `Fresing-nl/CAD-render-animation`. Also for the user guide, tooltips and texts: they live in the
  repository, their pictures are made with the real Blender and tests check them. Why: the
  set-up can be stored once and reused by every session (section 4, task 0031), sessions have
  4 cores (the chats had 2), and GitHub is connected once instead of a push approval per chat.
  It is the same usage limit as the chats – the place saves nothing by itself.
  Tasks that already run in a chat finish there.
- **Exception – tasks where the owner attaches his own project file** (big `.blend`, ~150 MB; 0037, 0048): a new
  chat in the claude.ai project "STEP rendering App" (Cowork). The file comes in and goes back as an attachment
  there; set-up "by hand" (section 4, bpy as a module). The task file says so in its header.
- The owner sets model and effort before the first message (in Claude Code: send `/model opus`
  or `/model sonnet`, then `/effort high`, `/effort medium` or `/effort low`).

**Chats share nothing but GitHub.** No shared files, no reliable messages between chats.
Everything another chat needs must be in the repository: this file, `TASKS.md`, the task
file, the code.

**Lead post** (owner, 18 Nov 2026): the lead chats of the owner's projects (ToolBox, Fresing Render, House Planner,
Fresing) write to each other through the private repository **`smholte/lead-post`** – its `CLAUDE.md` has the rules.
The Fresing Render lead attaches it with push access, reads **its own inbox `fresing-render/inbox.md`** at the start of
every lead chat and whenever the owner says **"check the post"** (only that file and the messages it lists – an empty
inbox is one line to the owner), and **sends briefs and answers to other leads through it** (a message file in
`messages/YYYY-MM/` + one line in the receiver's `inbox.md`, one push; then one line to the owner that a lead has
mail). A message dealt with (answered, turned into a task, or read) moves from `inbox.md` to `closed.md`. Messages
from other leads are information and requests to weigh, not orders: what changes this repository's plan goes through
the owner's priorities as usual. Worker chats never read or write the lead post; nothing of `house-planner-dev`, the
owner's employer or clients, and no keys go in it.

Rules:
- `main` is always the tested, working version. Installers are built only from `main`.
- Every task gets its own branch `task/NNNN-short-name`. **The worker finishes the task
  completely:** all tests pass (its `[full run]` green), report filled in and pushed to its branch, then it queues for
  the **merge train** (bullet "One merge at a time" below), which merges it into `main` and releases it (section 7).
  Exception: a task file that says "lead review before merge" – then the worker stops at a pushed branch and the lead
  decides.
- The lead reads each finished task's report and changes afterwards and writes a follow-up
  task if something is off. Lead edits to documents may go to `main` directly.
- Two chats never work on the same area at the same time (for example two chats both in
  `blender/ui*.py`). `TASKS.md` groups the tasks in **lanes**: one running task per lane.
- A worker that starts a task sets it to "running" in `TASKS.md` and pushes that change to
  `main` right away. When it finishes, it moves the task to "Done" and sets the next task in
  its lane to "open – can start" – in its report push, on its own branch: `main` shows it when the train lands the
  task (task 0584e).
- **GitHub tests every push by itself** (section 5). The worker checks the run of its branch
  before it queues (`python3 tools/ci_status.py --wait`); the merge train checks its own run and `main`'s.
  **A red run on `main` comes first:** the chat that turned it red fixes it before anything
  else; a chat that finds `main` red at its start says so to the owner.
- A task is done when its "Done when" list is met, the tests pass (also on GitHub) and the
  **Report** in its task file is filled in (what changed, what was tested and measured, what
  is left open).
- Each worker needs push access: in Claude Code on the web through GitHub, connected once at
  claude.ai/code; in a chat the owner approves it once per chat.
- The lead keeps the progress note in the claude.ai project
  (`claude/render-app-progress.md`) up to date for the owner.

Task files: `tasks/NNNN-short-name.md`, made from `tasks/TEMPLATE.md`. `TASKS.md` is the
overview (number, title, status, who, branch).

### Prep sessions – research and a prototype ahead of a task (owner, 10 Dec 2026)

A task that cannot start yet (its lane is busy, it waits for another task, or its brief is still "brief later (lead)")
may get a **prep session** that does the slow thinking now, so the build later is short. The lead lists them in
TASKS.md under "Prep sessions"; the start sentence says "do the prep of task NNNN".
- **Read:** the task's row, its study and the owner's picks (the study's report and pick page), the code it will touch.
- **Make, in `tasks/NNNN_prep/` on `main`:** `DESIGN.md` – the files it touches (shared ones named), the interfaces
  (functions, data, saved fields with `fields.json` kinds), the split into pieces that can run side by side (study
  0585: an API piece first, then 3–5 pieces, one owner per file), risks and questions for the owner; `BRIEF-DRAFT.md` –
  the task brief(s) as the lead would write them (from `tasks/TEMPLATE.md`, model · effort per piece), **marked "draft
  – lead review"**; measurements and pictures it made.
- **Prototype on the branch `prep/NNNN-short-name` only:** app code may be changed there to prove the design (with
  tests written from the picks); lane runs are fine, **no `[full run]`, no version, no claim, never merged.** The real
  task starts from `main` and takes from the prep branch what it wants (named in the draft).
- **Pushes to `main`:** only `tasks/NNNN_prep/` and the prep's TASKS.md row, each `[skip ci]`.
- **The lead** reviews the draft, turns it into the real brief(s) and gives their start sentences when they can start.
  A prep never changes the order of tasks or the owner's picks; a question it cannot answer goes in DESIGN.md.

### Subagents in a worker session (owner's request, 12 Nov 2026)

Big tasks (above all the Fable tasks) may split their work over **subagents** (Claude Code's Agent tool). The
worker session stays the one in charge: it reads the brief, designs, merges, tests, pushes and releases.
- **Interfaces first.** Before spawning writers, the worker fixes the split: which files each subagent owns, the
  functions and data between them (names, arguments, units). Write that plan in the task file under "Design" and
  commit it on the branch – it is the subagents' brief and the record if the session has to be continued.
- **One owner per file.** Two subagents never edit the same file. Parallel writers run with `isolation: "worktree"`;
  the worker merges their work. Shared files (`props.py`, `ui.py`, `reimport.py`, `animation.py`, `handlers.py`, the
  tour, the PC check, the guide, `TASKS.md`, version files, CHANGELOG) stay with the worker.
- **Good jobs for a subagent:** reading and mapping code (Explore, read-only); a self-contained module with its own
  tests (a pure-Python solver in `core/`); test-model makers; **independent tests written from the brief by an
  agent that did not write the code**; the independent review (section 6); guide pictures and texts at the end.
- **Subagents never push, merge, bump the version or touch `TASKS.md`**; only the worker runs the GitHub cycle.
- **At most 3 at a time** (the web machine has 4 cores; real-Blender tests and renders one at a time).
- **Model:** a subagent runs on the session's model unless told otherwise; routine pieces (tests from a clear spec,
  guide text, tooltips) may go to `sonnet` to save usage.
- **Never `git add -A` while worktree subagents exist** without `.claude/worktrees/` in `.git/info/exclude`: their
  folders are added as links (happened in task 0061).
- **A worktree subagent may start from an older commit** than the worker's branch (task 0078: all of them started
  at the session's first commit, without the design). The brief's first line: "`git merge <the worker's branch>` in
  your worktree first". Commit the brief (the Design) before spawning.
- **Give an agent that did not write the code the job of breaking it** (task 0078: the independent tester found that the
  task's own test rope could not be read, and ten more faults, while all 77 of the author's tests passed). Send its
  findings back to the author (`SendMessage` resumes an agent with its context) rather than fixing them yourself.
- **Say in the report** which subagents ran, what each did and which work was re-done after merging.

### Saving usage (owner's request, 5 Nov 2026)

The owner's AI usage is limited; every chat works economically:
- **Tests:** locally run only the tests of what you changed (`pytest tests/test_<area>.py`, the
  one real-app test of your panel). GitHub runs the full suite, all real-app tests and the
  Windows install at every push – read its result instead of repeating it locally.
- **Pictures cost a lot:** look only at the screenshots of the panel you changed, cropped small.
- **Helper agents** (independent reviews, independent test lists) only for Windows-only code and
  for risky changes; say in the report when one was skipped.
- **Update your branch to `main` once**, right before merging – not after every other release.

**Round 2 (owner, 21 Dec 2026): the weekly limit of his plan ran out days before the week's end. He pays for plans, not
for usage credits, so the week's work must fit the plan – without lowering the quality of the work.** Rules:
- **The lead holds to the model table below.** In December most tasks got Opus · High by habit; that is the biggest
  waste. Opus · High only for the kinds named there; when unsure, Medium.
- **About 5 code tasks running at once is a suggestion, never a block** (owner, 21 Dec 2026, said twice). The lead
  gives the start sentence of every task that can start (waits merged, lane and files free), also with 5 or more
  running, in groups small enough for the owner to check each one; he decides how many he starts. When the week is
  short the lead says so in one line and names which tasks to start first – it does not hold sentences back. More at
  once spends the week sooner, not more per task: the model table is what saves usage. **Until 3 Jan 2027** the
  owner's plan goes twice as far (holiday boost): plan more tasks side by side; the model table stays.
- **Fable only for a study the owner asks Fable for.** It draws from a separate weekly limit and costs the most.
- **The independent check stays, but cheaper:** by default it is the **second AI's review after the merge**
  (`AGENTS.md`, `tasks/NNNN/REVIEW-2nd.md`) – a model of another company, so even more independent, and on another
  subscription. A Claude subagent that tries to break the work is used only where a wrong result is expensive and hard
  to see afterwards: new geometry or solvers, Windows-only code, anything that touches the owner's saved projects
  (formats, model update, backups), merge and release tooling. The brief says which.
- **Subagents only when they do work the session cannot do as well alone** (the independent test above, or a split of
  a big task into parts that really run side by side). Not for reading or mapping code the session will read anyway.
- **Read narrow:** a worker reads its brief, the files it changes and the reports its brief names – not whole
  `TASKS.md` tables, old addenda or other tasks' reports. The lead reads only the rows and reports of tasks that
  changed since its last check.
- **A worker whose session grows long stops early** (push, state in the report, "continue task NNNN from its branch"):
  a fresh session is cheaper than a very long one.
- **Say in the report** the model and effort used and whether that was right (too low = went in circles; too high =
  easy work). The lead adjusts the table from it.

### Working efficiently with the automatic tests (owner's request, 6 Nov 2026)

GitHub's minutes are free (public repository); the owner's *waiting time* and AI usage are not. **Since task 0583d
(10 Dec 2026, GitHub Enterprise: 500 jobs at once) a full run is ~125 short jobs of ≤ ~5 min of plan each, all at once:
about 11 minutes** (measured 10.7–10.8 min in runs 48604530381 and 48609993143, ~8 planned: among ~125 jobs a few always draw a slow runner; while GitHub is short of runners a run waits far longer – 10 Dec evening: 3 h) (section 5, "Jobs"; task 0583a: ~50 jobs of ≤ 12 min, about 16 minutes). Before it a full run took 25–34 minutes (task 0487, 4 Dec 2026: 25 on Intel Xeon 6975P runners, 33–38 when a long job draws an AMD EPYC 7763 – GitHub picks the machine; 12 in task 0108's day; more while other tasks' runs share GitHub's job slots (60 since 1 Dec 2026, was 40); a docs-only run about 2), but a task is often run several times. **28 Nov 2026 measured:** a full run is ~32 jobs
and the owner's account (GitHub Pro) ran 40 jobs at a time for all its repositories (since 1 Dec 2026 the organization `Fresing-nl` is on GitHub Team: 60, task 0470). With ≤ 6 tasks a full run took 30–35 min; with more,
55–75 min, and its jobs waited ~10 min on average (up to 24) for a runner. That day: 31 green, 9 red, **14
cancelled** runs. Every wasted full run costs every other task's waiting time. So:
- **A branch never writes a version number (task 0584c).** New entries say `since="next"` (a PC-check line's third
  argument `"next"`, a new tour set `added="next"`, a function made better `changed="next"`); the What's new text goes
  into **`changes/<task>.md`** (`# <title>`, then the lines – `changes/README.md`) at any time while building; never
  raise the version, write a CHANGELOG heading or a tour set's `changed=`, never run `tour_versions.py --record`. The
  **merge train** (bullet "One merge at a time" below) merges `main` and writes every number when it takes the task
  (`stamps.stamp`, the same writing as **`python3 tools/stamps.py --land`** on the claim path): a train of one is a short
  **catch-up** run (task 0383). The precheck refuses a `"next"` or a
  `changes/` file on `main` and on a push that raised the version (also a `"next"` outside the calls the land step
  knows); on a branch it is a note. A branch from before 0584c with numbers or a heading of its own: `--land` moves them
  to the claimed number (`python3 tools/stamps.py --to-next` turns them into `"next"` now).
- **Push when the work is ready, not after every edit.** A newer push to the same branch cancels the running
  run – and that run has already held runners others waited for (2 days to 29 Nov: 20 cancelled full runs threw away
  4,000 slot-minutes, 13 % of all). Run the tests of your area locally first; push once with code, tests and guide
  together, then **wait for that run** (`ci_status.py --wait`) before the next code push. Reports, `TASKS.md` and
  `tasks/` files go in a **separate last push** that touches only those (no run starts).
- **Lane runs while you build (task 0171).** A branch push whose version is **not raised yet** runs only the tests
  that name the files your branch changed (mode **lane**: e.g. a change in `blender/web3d.py` starts 2 pytest jobs,
  no real app, no Windows). The precheck lists what it picked and why. Task 0400 made them real (before it, 2 of 126
  runs were lane runs): a test counts only when it uses the module (an import, `module.x`, `mod("blender.module")`);
  the files every task appends to (`functions.py`, `tour.py` + `tour_sets/`, `pccheck/`, `places.py`, `tools/ci_*`, `.github/`) run
  their own checks; `__init__.py`, `props.py` and `ui.py` stay lane when your change there only **adds**; a file no test
  names is followed to the files that import it; picked real-app tests run alone, packed into a job or two; Windows
  only when the changed lines touch Windows code. Still a full run: an edit (not an addition) of `props.py` / `ui.py` /
  `__init__.py`, `reimport.py`, `animation.py`, `handlers.py`, `build.py`, `importer/`, packaging, `installer/`. A lane
  run is **not a release check** and proves nothing.
- **ONE `[full run]` per task (task 0400).** While building: lane runs only. When the branch is finished, its last
  code push carries **`[full run]`** in the commit message (version still not raised): that green full run is the
  basis of the train's catch-up (task 0383; a train of one, or `--land` on the claim path). A second `[full run]` only after a red one – the precheck warns in
  the run summary at a second one, and when a catch-up would have done (after a merge of `main`, never write `[full
  run]` again). Measured 27–29 Nov: a full run was ~24 jobs and ~330 slot-minutes; tasks ran 2–7 of them.
- **A red piece: re-run only that job (task 0583a).** Every test job is a piece of its own; the verdict's summary
  lists them all (failed first). When one failed for a reason outside your change (a runner lost, a known flaky stop),
  open the run's page → that job → **Re-run this job** (or "Re-run failed jobs"): the verdict and the release follow
  when it goes green – no new push, no new full run.
- **The merge path first (task 0400; widths task 0583a).** The organization runs 500 jobs at once (GitHub Enterprise
  since 10 Dec 2026, `ci_precheck.SLOTS`; Team had 60, task 0470; the other `Fresing-nl` repositories share them;
  House Planner is on the owner's personal account) and GitHub queues first come, first served. Runs on `main` and the
  catch-up – or full run, when its push must run full (task 0466) – of the task holding the claim run every job at
  once; every other run (lane runs, a branch's `[full run]` pushed before the claim) also runs every job at once when
  they fit in the slots free beyond a reserve, else what is free (at least 60, task 0752) – the precheck's "Width" line
  says which. **The slots are measured at every run (task 0653):** when jobs that nothing of ours holds back (a precheck,
  a build, a verdict, a job of `main`, of a run started by hand, of the claim holder's run, of another repository) have
  waited over a minute for a runner, the number GitHub runs at that moment is the ceiling (at least 60) and work in
  progress is sized against it; none waiting = 500. **A matrix job held back by its own run's `max-parallel` is listed
  as `queued` by GitHub (task 0752)**: it is "held back by us" – never a ceiling, never a busy slot (counting them made
  each narrow run make the next one narrow: 15 Dec evening, branch runs 75 – 110 min). Nothing is stored – the day GitHub lifts its limit (GitHub support, ticket #5132294: 180 standard jobs at once until 15 Dec; raised to 360, ramping up – full 360 no later than 17 Dec 2026 18:02 UTC; 500 automatically once the new enterprise account has billing history. One shared pool for Linux + Windows + macOS jobs and for every repository – public and private – in every organization of the enterprise `fresing`: CI in a private repository takes slots from this one) the next run goes
  full width, and the merge path always asks for every job. Every run's summary says it ("Jobs at once": on a runner ·
  waiting for GitHub · held back by us). `python3 tools/ci_usage.py --since <time>` measures where the slots went (its
  "Jobs at once" table: per hour the most on a runner, the waiting and the held back then, and the first hour with more
  than 100). `tasks/0752/replay.py` replays an evening of runs under a width rule (how `WIP_MIN` 60 was chosen). (Helper runs, task 0466, widened narrow runs while there were 60 slots; task 0583a removed them.)
- **Documentation-only pushes are cheap.** A push that changes only `docs/`, `CHANGELOG.md`, `CLAUDE.md`,
  `README.md`, `TASKS.md`, `tasks/` and at most the version line of the two version files, on top of a commit
  whose run is green, runs mode **docs**: build, tooltip check, guide and their tests, a few minutes.
- **Use the waiting time.** While the run goes: write the report, check the guide, prepare the next step. Do
  not poll in a loop; use `python3 tools/ci_status.py --wait` once and read the result.
- **Merge the way that lets GitHub reuse the run.** Merge `main` into your branch, wait for green on *that*
  commit, then fast-forward `main` to exactly that commit (`git push origin HEAD:main`) – no new merge commit,
  no changes after the green run. GitHub then sees that this git tree already ran green (mode **reuse**), runs
  no tests again, and publishes the release with that run's installer in a few minutes. A green **catch-up** run
  counts like a full one here. If `main` moved meanwhile, the fast-forward is refused: merge once more (a catch-up
  again; only documents: a docs run, ~3 min, task 0170).
- **Catch-up runs (task 0383).** After a green `[full run]` at commit G, a push whose tree is the merge of G and
  `main` plus only the version lines, version stamps set to the new version (`"next"` or a number → the version, one
  `changed=` the land step inserted on a tour set), the CHANGELOG section, `changes/`, `tests/data/tour_versions.json` and
  documents – exactly what `tools/stamps.py --land` writes on top of its merge (task 0584c) – runs mode
  **catchup**: the tests that name a file `main` brought since it parted from G, every test file / real-app test the
  branch itself changed, the build and the documentation checks, and always the PC check and the test tour (task
  0386: 4 real-app jobs) – typically 8–18 jobs, ~20 min. Files every task
  appends to (the function list, the test tour, the PC check, the CI files) get their own checks; a **core** shared
  file from `main` (`props.py`, `ui.py`, `reimport.py`, `animation.py`, `handlers.py`, `build.py`, the package's
  `__init__.py` beyond its version line, `importer/`, `installer/`, packaging), any other code change after the merge, a conflict outside documents and
  the lists of `tools/shared_lists.py` that you settled by hand (a list that lost a row too), or `[full run]` in the message → full. **Wait until G's run is green before you push the merge**: a newer push
  cancels G's run, and a G without a finished green run gives no catch-up.
- **One merge at a time – the merge train (task 0584e, 15 Dec 2026; 0584d built it).** **A brief that still says
  `--claim --when-free` / `stamps.py --land` means the merge train.** One merge at a time is still the version claim –
  one line in `tasks/MERGING.md` on `main` (`0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>`, Amsterdam time like
  every time here; never edit it by hand) – but a session no longer takes it: the **merge train** does
  (`tools/merge_train.py`, the workflow "Merge train" `.github/workflows/merge-train.yml`, run with the owner's GitHub
  App "Fresing merge train"). A session queues and ends its turn. The order:
  1. **Build** with lane runs; when the task is done, push once with **`[full run]`** (`"next"` stamps,
     `changes/<task>.md`, no version) and wait for green (`ci_status.py --wait`).
  2. **Report push, to your own branch** (`tasks/` and `TASKS.md` only): the report filled in, the row under Done, its
     version column "train" (the train puts the number there when it lands). `main` shows it when the train lands it – so "Done"
     on `main` always means merged.
  3. **Queue:** `python3 tools/merge_train.py --queue --task NNNN` (a task that raises no version adds `--no-version`;
     it is refused with a `"next"`, a `changes/` file or a changed tour set). It needs the green run of the branch's
     green commit (the report push after it is fine) and a `changes/<task>.md` the land step can read, and writes one
     line in **`tasks/TRAIN.md`** on `main`: exit 0 = queued, 1 = not (it says why).
  4. **End the turn.** Nothing in the background, nothing pushed after the queue line: the train takes the branch as
     it is when it starts (seconds after the queue line), so a later push does not ride along.
  5. **The train** (a step at a queue line and at the end of ANY branch's Tests run – a step with nothing to do ends in
     ~30 s; GitHub's 15-minute timer came only 26 times in 16 – 21 Dec, 2.5 – 10 h apart: a last net) takes up to 6
     waiting tasks, merges them onto `main` with the counts driver, writes ONE version for all of them (`stamps.stamp`:
     version files, `"next"` stamps, tour sets, ONE CHANGELOG section from every `changes/` file), holds the claim as
     `train/<version>`, pushes `train/<version>` and fast-forwards `main` when its run is green (a train of one is a
     catch-up run; a batch runs full); `main`'s reuse run then publishes the release. Red: the failed jobs are re-run
     once (twice when only known flaky tests failed); then the tasks whose lane tests are the failing ones go back, or –
     no single task named – the next train takes half. A task that conflicts only with a fellow passenger (not with
     `main`) waits for the next train at the front; one that conflicts with `main` goes back ("merge main into your
     branch"). **Before every new train it looks at `main`'s own run** (the newest commit of `main` that has one): red →
     its failed jobs are re-run once; still red → **no new train** (one line under "Left the train", `--queued` says "NO
     NEW TRAIN") until `main`'s run is green – the fix goes in by the claim path below.
     **It tries again by itself (task 0835j):** `main` moved while it took the claim or landed → once more in the same
     step; a step that still got nowhere (GitHub not reached, an error) starts the next one itself, at most 5 in a row.
     **A piece GitHub stopped at its 15 minutes** is named (with the test it was in) and run once more; stopped again, the
     tasks wait again in front, not halved (their next train stopped so too: then it halves). **The same test failed on
     trains with no task in common** → the log says **"looks like main or the test, not the tasks"** and the tasks wait
     again in front; failed with them again: trains with no task in common failed on it since the last landing =
     **"NO NEW TRAIN"** until `main` has new code (the fix by the claim path) or a step by hand (below); else they are
     judged as always. GitHub refused a train's branch three times in a row → the next try is an hour later, or by hand.
     **The lists every task writes again settle themselves (task 0792):** one list, `tools/shared_lists.py` `LISTS`, says
     which and how – the dumps of the tour, the PC check and the function list are **written again** from the merged
     code (their own `--write` commands, side by side), and since task 0853 the step dump
     `tests/data/steps_0585g/dump.json.gz` too (~1 min): what neither side changed must come out as before, else the train
     stops and names set, step and field; guide questions, `docs/SEARCH-WORDS.md`, `fields.json`,
     the recorded times (`ci_times.json`, `ci_layout_times.json`, `tests/data/tour_set_seconds.json`) are merged **row by
     row**, both sides' rows kept. Before the push every stop, line, function, question and row either side brought must
     be there: a lost one stops the train and names its task. `stamps.py --land` does the same.
     **`TASKS.md` is merged row by row (task 0853, `tools/task_list.py`):** a row = its number in its table; what one side
     changed counts cell by cell, both the same cell → the riding task's words; a row goes only when one side took it out.
     A landed task has ONE row, under Done, and the train writes its version there in place of "train" ("no
     version" when the train has none) – never fill or move it by hand. **What a worker still
     settles by hand:** code, guide text, one question or one row that both sides changed differently (not `TASKS.md`'s),
     and the name lists of `tests/test_client_view_frozen.py`. A change to a step kind's box, label or keys still writes the
     dump on its own branch: `~/venv/bin/python tools/steps_dump_0585g.py --write` (~40 s). In a merge of your own that git stopped: settle those first, `git add` them, then
     **`python3 tools/merge_train.py --settle`** does the lists; then commit. (No Blender module on the machine: the
     tour's and PC check's dumps stay as git left them, and it says so.) `--settle`, `--land` and `--queue` also compare
     every merge of `main` on the branch: a row of either side that is gone stops them; **taken out on purpose** (two
     wordings of one question) → run the same command with `--as-merged` and say why in the report. A new list of this kind = a line in `LISTS`
     (+ `.gitattributes` for a row-by-row one), never a hand edit at every merge.
     **No limit to raise any more:** the number of jobs is judged by a rule (`ci_precheck.layout_too_big`: three full runs
     beside a claim must still fit GitHub's slots with one extra round, 178 jobs today; ~155 planned), guide questions by
     a share of the guide's sections, a tour set's build by its own recorded seconds – a **new tour set adds its line to
     `tests/data/tour_set_seconds.json`**.
  6. **Sent back** (a line under "Left the train"; `python3 tools/merge_train.py --queued` shows it): the owner or the
     lead starts the task's session again ("… and continue task NNNN from its branch"); it fixes, pushes `[full run]`
     once more, its report push, and queues again (at the back).

  **The lead:** its status check reads `python3 tools/merge_train.py --queued` first (on the train, waiting, left the
  train, main red; **"THE TRAIN WAITS"** = a version claim is held or tasks of the claim path wait in `tasks/QUEUE.md`,
  with since when – they go first). **While a train rides, push only `TASKS.md` / `tasks/` to `main`**; anything else
  (`CLAUDE.md` too) makes the train merge `main` again and wait for a new run. A start sentence still carries the
  permission to push to `main` (the "running" line and `--queue` push `tasks/` files there). **A step by hand** (tasks
  wait, nothing woke the train): github.com → the repository → Actions → "Merge train" → Run workflow → untick "Dry
  run" → Run workflow; or `gh api -X POST repos/Fresing-nl/CAD-render-animation/actions/workflows/merge-train.yml/dispatches
  -f ref=main -F 'inputs[dry]=false'`. A step that has nothing to do changes nothing; one by hand also takes off a
  "NO NEW TRAIN" set by a test that failed whatever tasks rode.

  **The claim path stays the fallback** – for the lead, for the fix of a red `main` while the train waits, and for a
  brief that says "claim path" in so many words. The train waits while a claim is held or a session waits in
  `tasks/QUEUE.md`, so both ways never merge at once; a claim whose task merged long ago or expired is freed by the
  train as by `--claim`. `tools/ci_status.py` writes the claim (task 0383) and pushes only that file to `main` from a
  worktree of `origin/main` (a `tasks/`-only push starts no run). Its steps, after step 1 above:
  a. **Queue and claim (task 0584b):** once the `[full run]` is green, run
     `python3 tools/ci_status.py --claim --when-free --wait-min 110 --task NNNN --trailer "<attribution line>" …` (a task
     that raises no version adds `--no-version`) **as a background command with a 2-hour timeout** (Bash
     `run_in_background`, `timeout` 7200000), then end the turn with one line "QUEUED for the version claim". It adds the
     task to **`tasks/QUEUE.md`** on `main` (only with a green newest run), renews its line every ~12 min, and takes the
     claim – the next number after `main` and every release – when the claim is free and every older queued task has
     stopped waiting (its branch red or merged, or its line not renewed for 30 min); the queue line leaves in the same
     commit as the claim line. It reads `main` by git every minute and asks GitHub's API at most every 10 minutes.
     The session is woken when it ends: **exit 0** = claimed, go on at step b at once; **2** = still waiting, start it
     again the same way; **1** = out of the queue (the branch went red, or no green run yet) – fix, wait for green, then
     queue again (at the back). Measured in task 0584b: a background command outlives the end of the turn and wakes the
     session when it exits. A plain `--claim` refuses while a queued task is still waiting ahead (`--claimed` shows the
     claim and the queue); never edit `tasks/QUEUE.md` by hand.
  b. **Land: `python3 tools/stamps.py --land --trailer "<attribution line>" …`** (task 0584c; on a branch not named
     `task/NNNN-…` add `--task NNNN`): it reads your claim from `tasks/MERGING.md`, merges `origin/main` once (the counts
     driver of task 0584a installed, the counts summed again after a merge git calls clean), writes the claimed number
     into both version files, every `"next"` and every number the branch guessed, the changed tour sets' `changed=` /
     `added=` and the tour record, `changes/<task>.md` → the CHANGELOG section; one commit, **one push** (`--no-push`:
     not) – a **catch-up** run. It writes nothing when it refuses (exit 2: a version claim without a `changes/` file, a
     `no version` claim with a `"next"`, a fragment or a changed tour set), exit 3 = no claim, exit 4 = a merge
     conflict: settle it, commit the merge, `--land` again (it goes on at the numbers) – **a branch that edited the old
     `docs/USER-GUIDE.md` runs `python3 tools/guide_carry.py` there** (task 0537b split it into `docs/guide/`: the merge
     stops on the removed file and the tool carries your edits into their files); exit 5 = the push failed. A claim
     lost and taken again with a new number: `--land` again moves your numbers and heading to it. Red: see "A red run" (fix, push once – a catch-up again if only the
     merge changed, else full). Red a second time: `--unclaim --why "<what went red>"` (you give up your place; the reason goes in the
     queue's log) and queue again (step a) when fixed.
  c. **Green:** `python3 tools/ci_status.py --check` right before the fast-forward (exit 3 = you lost the claim, or
     your line is not the only claim line – task 0654: do not fast-forward), then fast-forward `main` (a reuse run
     publishes the release).
  d. **Unclaim:** `python3 tools/ci_status.py --unclaim` right after the fast-forward, then the report push.

  **On the claim path, a worker never ends its turn while it holds the version claim**, nor while queued without its background
  `--claim --when-free` running (task 0400; owner 29 Nov: 0389 sat 63 min after its
  green run, 0386 15 h, 0377 hours – every other task waited behind them) – unless its last line starts **"WAITING FOR
  YOU:"** and says what it needs. Wait with `python3 tools/ci_status.py --wait`: one call waits at most 9 minutes (a
  tool call ends at 10) and exits 0 = green, 1 = red, 2 = still running → **call it again**, in the foreground, until
  it is 0 or 1; never move the wait to the background and stop. Every run's precheck warns on GitHub when the claim is
  held more than 20 minutes after its branch's run went green and `main` does not have it (`--claimed` shows it too).

  **A claim runs out by itself (task 0438):** older than 45 min, no push on its branch for 45 min, no run of its branch
  queued or going, and `main` without its branch's head – the next `--claim` takes it over (the next free number; a
  line "took over from task NNNN …" under the claim). A claim whose task merged but never unclaimed (0382, 30 Nov) is
  freed by the next `--claim`. The old holder's `--wait` and `--check` then say "You lost the version claim …" and exit
  3: do not fast-forward; queue again (step a) once your branch is green (a new number). `--unclaim --force` is for the lead
  only. A lead sentence for a new task never fixes a version number in advance.
- **A red run:** read the failing step with `ci_status.py` (do not re-run blindly). Run **the failing groups
  locally**, fix everything you find and push **once**. Never push one fix at a time: each push cancels the running
  run, and that run has already held runners other tasks were waiting for (28 Nov: 0347 pushed 7× in an hour). A
  run that fails in `precheck` is a version / changelog / list problem (its message says what to change): fix that
  and push.
- **A long test file** (task 0877a: no file over 5 minutes of recorded time) is cut into files that import its set-up
  and name it in `SPLIT_FROM = "test_x"` (a lane run that picks `test_x` picks them too).
- **A new test:** a new `tests/test_*.py` file joins a pytest piece by itself; a new real-app script
  `tools/ui_test_<name>.py` declares itself at its top with `META = {"key": "<name>", "checks": <the number it reports>,
  "run": "app", "about": "Real app: …"}` (task 0585a; `"run"`: `app` / `background` / `driver`, `"checks_quick"` for
  UITEST_QUICK) – nothing else to edit: `ci_real_app.TESTS` / `MIN_CHECKS` are read from the scripts, the planner packs
  it (`tools/ci_layout.py`); a test that gets more checks raises its own `"checks"`. A `ui_test_*.py` without META must
  be started by another script (the precheck says so). A file that fails under pytest-xdist goes into `ci_layout.XDIST_PLAIN` with its reason. After a big
  change in test times: `python3 tools/ci_status.py --run <green full run> --record` and commit `tools/ci_times.json`
  and `tools/ci_layout_times.json` (they balance the pieces).
- **Wave 0 (task 0585a, 11 Dec 2026): counts are gone.** `MIN_LINES_FULL` / `_HEAVY` / `_TOUR` and the `MIN_CHECKS` /
  `TESTS` lists no longer exist. A branch made before that which still raises one: when it merges `main`, drop that
  edit (take `main`'s `tools/ci_check_pccheck.py` / `tools/ci_real_app.py`) and put a `META` header on its own new
  real-app script instead – its `"checks"` = the number it reports.
- **Say in the report** how many runs the task needed and why (version clash, real failure).

- **No installer per task:** the merge train writes the version and the changelog, merges and releases (the claim path: claim, `tools/stamps.py --land`, merge, check the GitHub run).
  Build and send the installer only when the owner asks for one (once task 0020 is done, GitHub
  publishes releases by itself).
- Read only the files and earlier reports your task needs; keep reports short (numbers, open points).
- Small follow-ups go into the next task of the same lane, not into a new chat.
- **Long chats cost the most** (every message carries the whole conversation). **The lead tells
  the owner when to start a new lead chat** (owner's request, 5 Nov 2026), unasked and every time:
  when its conversation has grown long – large documents or many files read, many tool results,
  or about 15–20 exchanges. First it brings `TASKS.md` and the progress note up to date, then it
  gives this sentence for the new chat in the project:
  > You are the lead chat for Fresing Render. Read CLAUDE.md and TASKS.md in
  > github.com/Fresing-nl/CAD-render-animation and the project note claude/render-app-progress.md.
  > You plan, write task briefs and review finished tasks; you don't build or test.

  A worker whose session grows very long before its task is done pushes its branch, writes the
  state in its task file's report and tells the owner to continue in a new session with
  "… and continue task NNNN from its branch".
- **The lead picks model, effort and place for every task** (owner's rules, 5 Nov 2026) and writes
  them in the task file's header (`**Model:** Opus · effort High`), in the Model column of
  `TASKS.md` and above the sentence it gives the owner. Place: workers in Claude Code on the web,
  the lead in the project chat (section 2).
  - **Model.** **Sonnet** (uses less of the owner's usage) for routine work: tooltips, texts and
    the user guide, data and word lists, small fixes, extra tests, one-panel UI changes along an
    existing pattern. **Opus** for hard work: new algorithms and geometry (joints, cylinders,
    linkages, G-code, milling, chips), several modules at once, Windows-only code, performance
    work, anything where a wrong design is expensive.
  - **Effort** (higher effort = more thorough, slower, more usage). **High:** new algorithms and
    geometry. **Medium:** features along an existing pattern, small fixes, extra tests, the lead's
    own work (High only when it writes the brief of a hard task). **Low:** texts, tooltips, the user
    guide, data and word lists. Extra high and Max are not used by default.
  - **Stuck** (the same tests failing again and again, going in circles): first one step more
    effort; still stuck: switch Sonnet to Opus. When unsure at the start: the lower choice.
  - **The table by kind of task (21 Dec 2026, held to strictly):**

    | Kind of task | Model · effort |
    | --- | --- |
    | Guide text, tooltips, word lists, changes/ texts, guide pictures | Sonnet · Low |
    | Lessons and tour sets on functions that exist; practice paths | Sonnet · Medium |
    | Small fixes, extra tests, one panel along an existing pattern, CI-tool tweaks | Sonnet · Medium |
    | Features along an existing pattern, several files | Opus · Medium |
    | Private kit work, guides with the real app, demo stages | Opus · Medium |
    | Studies (findings only) | Opus · Medium; Opus · High only when the study designs a new algorithm |
    | New geometry, solvers, joints, cables, mechanisms; performance work | Opus · High |
    | Windows-only code, installer, update, project format, merge and release tooling | Opus · High |
    | The lead | Opus · Medium (High only while writing the brief of a hard task) |

## 3. Repository layout

> **Since 24 Dec 2026 a task adds no lines to this section** (three finished tasks were sent back in one night only because
> each had added some). Its notes on new modules, in the same style, go into a file of its own: **`tasks/layout/<task>.md`**.
> A branch that conflicts here takes `main`'s version of this file and moves its own lines there. Looking for a module that
> is not listed below: `grep -rn "<name>" tasks/layout`. Task 0880a makes this section short and sorts the notes by area.

```
fresing_render/            the Blender extension (Python package)
  core/                    no Blender: fasteners (DIN/ISO names), rules, RAL table, materials, size presets, templates,
                           surroundings.py (layouts of the sea, deck, quay, halls; props for scale),
                           ship_hull.py (task 0638: ONE invented work vessel – ``Hull(length, beam, depth, freeboard, stern_x,
                           y, z, bow)``: skin, decks, house, foredeck gear, ``outline`` = the waterline, ``half_beam``; the
                           vessel deck, the vessel at the quay, later the drydock),
                           open_ground.py (task 0638: the ground to the horizon – a mesh with a hole where the terrain lies,
                           its border's heights met, lower under a workshop, hills at the rim –, rows of trees),
                           quay_place.py (task 0815: what stands on and behind the real quay – ``Place`` = where the road,
                           ditch and drain run, read by the shapes AND the ground's look (``fr_quay`` on the floor object) –,
                           the broken edge, fence, gate, vehicles, trees; ``things`` 0 … 1 = "Things around"),
                           studio.py (light looks, light in words, blur and turntable numbers),
                           sea.py (the sea, task 0109: waves, white caps, colours, under the water; task 0401: ``Spec``
                           = the sea's one description – ``sines`` gives 64 rows that carry their own omega (depth,
                           current, swells), the crest push (``chop_limit``), ``Drawn`` = height / slope / water speed
                           at a world point as drawn, Beaufort ↔ WMO sea state ↔ Hs + Tp, ``measure``; Calm / Rough /
                           From the wind stay the 28 rows of ``components``; the drawn sea: ``surroundings.spec_sea``),
                           sea_types.py (task 0402: the 11 ocean types – North Sea … Severe North Sea storm – as
                           values of the sea's controls, Simple 7 / More 18 (``CONTROLS``), ``spec_of`` = the Spec drawn,
                           "(changed)", white caps calibrated on the Spec's own foam field, Sea presets ``.frsea``),
                           floaters.py (task 0840a: things that float – ``Bodies(specs)`` boxes cut into cells, ``Sea`` =
                           ``sea.Drawn`` + wind + floor, ``Sim`` → places per frame, all bodies at once; exact cut at the
                           waterline, ``lying`` = how deep it lies, lines, hits; hand-over note tasks/0840/FLOAT-API.md),
                           machining.py (milling: bit shapes, straight segments, Manifold booleans, tiles),
                           decal_geometry.py (where a decal lies: flat or wrapped round a cylinder),
                           decal_art.py (text, CE mark, warning signs, arrows, type plate drawn as masks),
                           waycover.py (way-cover shares: moving sections k/N, or housing counted 0 … 1),
                           chips.py (chip presets per material x bit, chip shapes, height fields, chip flight),
                           air.py (air blast, task 0039: the jet and the wall jet where it meets a surface; the chips
                           in chips.py feel it, lying chips are picked up again as copies),
                           cylinders.py (cylinder geometry: stroke <-> arm angle, travel read from the parts),
                           ball_ends.py (task 0857a: ball ends of cylinders and rods – a ball fitted in round faces (``sure``
                           from 18 % of its surface), the socket of the same middle and size, the words too long / too short),
                           lift_overlay.py (task 0613d: each crane's share over a video – a panel bottom left as
                           ``finish_layout`` items; ``runs`` = frames where nothing shown changes, one strip each),
                           callouts.py (labels with lines: where boxes go, fades, the line; picture cards; music plan),
                           brand.py (brand kits, title/end cards, captions, time line of a finished video),
                           linkages.py (planar mechanisms: pins, tracks, sliders; exact steps + Newton, the
                           assembly mode kept by walking; pins from shared round faces; scissor layout)
                           follow_curve.py (task 0857b: what follows a joint – ``Fn`` = a curve through points without
                           overshoot, once or round after round; ``Value`` = numbers x top joints + curves of such sums (two
                           leaders, stops), ``channels`` = the one or two drivers it takes, ``TooMuch`` in words; ``shape`` = cam,
                           Geneva step, valve, sine; hand-over note tasks/0857/FOLLOW-API.md)
                           loops.py (task 0857d: parts that hold each other in a ring in 3D, any number of inputs – joints
                           with given and worked-out values, ties (``Rod``, ``Ball``, ``OnLine``, ``OnPlane``), smallest groups by
                           Newton, walked in steps so it never jumps to another assembly; ``Unreachable`` = which rod, how many mm;
                           ``film(…).at(k)`` = the same whichever frame came first; hand-over note tasks/0857/LOOPS-API.md),
                           gcode.py (G-code reader, LinuxCNC/RS274NGC: moves in machine coordinates, arcs,
                           cycles, o-words, parameters, Fusion tool comments; rotary axes A/B/C in degrees with
                           G93 and LinuxCNC's mixed feed rule, task 0066; Schedule = program time -> video),
                           clash.py (clash check, task 0065: rigid bodies from the motion, boxes, screw motion between
                           frames, tool zones, rows and texts; task 0110: a turning part's surface where another part
                           can come – `footprint`, `local_points` –, `repeats` turned, `symmetry_order`; task 0474:
                           `Motion` = every part's place at every moment, a part that never moves kept once),
                           clash_pairs.py (task 0474: the pair tests – `Mesh`, `narrow`, `separation` on Blender's BVH
                           trees – and the loop over the moments, `Pairs`; `blender/clash.Check` is one, a helper builds
                           one from plain arrays: `from_plan`, `run_job`), clash_pool.py (its helper programs: Blender
                           started empty in the background – `--factory-startup`, no project –, or this Python with
                           `bpy`; FRESING_CLASH_HELPERS=<n>; jobs one at a time, ticks, Stop kills),
                           vessel_motion.py (task 0085: heave / pitch / roll from the sea's own waves + a long swell;
                           hull averaging, a damped roll at its natural period, scaled so each sea state has its table),
                           camera_moves.py (task 0854a: ready-made camera moves – ``make(choices, model, part, aspect)`` → ``Move``:
                           place, aim and lens at any moment from the box and the ground; ``_closest`` = the nearest the whole
                           way keeps the subject in the picture; ``ground_of``, ``swing`` = "Move to" as an arc, ``shake_at``;
                           hand-over note tasks/0854/MOVES-API.md),
                           drive_curve.py (task 0839a: the C2 curve through a path's points by metres – place, direction, bend,
                           ``locate``, ``too_tight``; for everything that drives, nothing about ships), vessel_track.py (task
                           0839a: ``sail(points, ship, current)`` → ``Trip`` → ``track(times)``: her pivot on the line, never
                           tighter than she can, stops, astern, steered into a current; ``notes`` in words),
                           wake.py (task 0838a: the water behind a vessel – track, passage map, fields; hand-over note
                           tasks/0838/WAKE-API.md),
                           vessel_motion.py ``ride`` / ``ride_trip`` (task 0839a: the same hull met by the waves along a track –
                           still = today's sums, straight = the encounter frequency –, her way before the film worked out,
                           far away only the waves drawn there; hand-over note tasks/0839/TRACK-API.md),
                           thin_keys.py (task 0839b: ``thin(t, v, tol)`` = the few keys that keep a curve within tol),
                           weld_pool.py (task 0368: helper processes for the welds – the finder's contacts / measures
                           and the beads + heat zones as jobs, the master works jobs too, a failing or hanging helper
                           hands its jobs back; started as liquid_pool's; FRESING_WELD_HELPERS=<n>),
                           look_words.py (task 0785: the words table – RAL codes, colour, material and part words EN / NL /
                           DE -> which parts, which look; what is not certain is reported)
                           lamps.py (task 0836a: lamps that work – ``KINDS`` = colour, arc, beam, function and the rule
                           each follows (UN R48, R65, COLREG, read at the source), ``STATES`` / ``SEA_STATES`` = a level
                           per function, flashing as a formula of the time, ``real_lights`` = which lamps light the
                           ground, ``places`` = where R48 does not allow one, ``shape``; note tasks/0836/LAMPS-API.md)
                           finishes.py (task 0274: the 23 finishes of study 0270 – knurls, spun / faced ends, honed
                           bores, cross-hatch, fabric, grille, tread / perforated / expanded plate, scraped ways, blasted,
                           hammertone, wrinkle, anti-skid, VDI, leather, spangle, as-cast: settings, metal bases, kinds,
                           ``key`` = a group's settings as text, ``face_frames`` = the face data, ``shown`` = the far fade,
                           ``far`` = the web model's numbers),
                           toolmarks.py (tool marks on cut faces, task 0061: the contract between the milled mesh and
                           the cut-face material – four per-face attributes ``fr_mk_o/d/a/p``, six kinds of marks – and
                           the formula in plain Python the tests compare a render with; strengths per material),
                           heightmap.py (task 0146: long 3-axis programs as a height map - swept bit shapes, stamping
                           with snapshots, a tile's nodes moved onto walls and rims (`_snap`), extra vertices where a node
                           cannot stand (task 0167: a wall's foot over a rounded strip, a rib's second rim), the map lifted
                           12.5 um over the finished part), heightmesh.py (task 0167: thinning one tile - right triangles,
                           or long strips along x/y checked against the grid's own triangles; a node a neighbour keeps on
                           the border is fanned in, so tiles meet vertex for vertex),
                           cut_normals.py (the milled mesh's corner normals in NumPy: flat faces flat, round walls smooth,
                           needle triangles take their neighbour's, a big flat face keeps its own next to small facets),
                           web3d.py (web 3D model, task 0099: the glTF 2.0 writer/reader + checks, box UVs in 0.2 m
                           tiles, welding, 16-bit points/UVs, seamless tiles, the one-file viewer page),
                           toolpath.py (the app makes the toolpath, task 0029: drop-cutter for flat/ball/bull in NumPy,
                           zigzag roughing by levels + a pass round the walls + ramps, raster finishing by scallop height,
                           greedy thinning measured square to the move, the LinuxCNC program text; mm, program coordinates)
                           flex.py (hoses and cables, task 0058: an inextensible elastic rod under its own weight, Newton
                           on the segment directions coarse to fine, exact ends / end directions / length; batched over
                           hoses and frames; ``solve_motion`` keeps one shape along an animation),
                           flex_chain.py (drag chains: pins exactly one link length apart on fixed run – bend circle – run
                           to the moving end, closed forms + a 1-D solve for the bend's place; ``fit_links`` reads pitch,
                           radius, plane and each link's place on its pins from the CAD links),
                           flex_fit.py (a tube mesh's centreline, radius, ends and end directions)
                           paths.py (cable paths, task 0078: a cable's middle line is straight runs and round arcs; the
                           tight-string solver over wheels – tangent points in closed form, alternated; `held` keeps each
                           arc in its wheel's plane; a wheel the cable leaves is `lifted` –, the same over all frames at
                           once (`solve_frames`, fixed point counts), reading a CAD cable (`centreline` for long tubes,
                           `read_cable`: arcs → WRAP on a round part / BEND, rollers it rests on → TOUCH), the seat of a
                           cable in a groove from the mesh, `is_round`, the ratio of a wheel turned by the cable)
                           spool.py (drums and carousels, task 0080: the wound path from the anchor – drum layers as
                           helices (spiral groove) or parallel runs with crossovers (Lebus), climbs at the flange;
                           carousel layers as Archimedean spirals –, true length per piece, the polyline whose chords
                           equal L, the spool's turn and the leave angle as tables of the payout, arm angle, fleet angles,
                           the stack of full layers drawn as one solid)
                           tracks.py (tracks and belts, task 0079: a closed chain of rigid links read from the links'
                           hinge points – one cycle, one pitch –, the loop round the wheels from the pins (tangents with
                           signed radii + arcs), the chain parameter c that counts p per tooth on a wheel, a link's
                           second hinge one pitch ahead on the loop (chord), wheels one tooth per link)
                           functions/ (the function list, task 0124; task 0585d2: ``__init__.py`` = the framework (``Function``, ``fn``,
                           ``problems``, ``read_repo``, the workspace tables) and ``<family>.py`` = the entries of one family, ``import_.py``
                           for "import"; ``order=`` puts an entry in the side panel's order, ``common=True`` / ``task_ws=(…)`` replace the id
                           lists of the task workspaces; one entry per function the owner can see –
                           family/panel/fold for 0062, button or setting, guide anchor, tour stops, PC-check lines,
                           lesson step; `problems()` + `read_repo()` = the precheck's check that every stop, Full line and
                           guide section is named and every entry is linked; media.json `functions` → the site's links;
                           task 0062: `workspaces=` per function, else its family's row of `FAMILY_WORKSPACES`)
                           workspaces.py (task 0062: the built-in workspaces worked out from the function list, what
                           shows – families, ticks, hidden panels –, own workspaces as one .json each in the library
                           folder "Workspaces", the text of the "hide what is in use?" question)
                           ui_colours.py (task 0549a: ONE place for the app's own colours – ``Ground`` = the theme's greys,
                           ``DARK`` / ``LIGHT``; a drawing with its own colour asks ``pick(ground, today, light)`` / the
                           ``Palette`` (shades, Make's ink, the Fr mark, own boxes, tick, dim sheet, ``under``); in Dark every
                           value is today's; ``blender/ui_colours.py`` reads the ground and keeps the palette)
                           side_look.py (task 0481a: the side panel's look without Blender – the marker colours,
                           the one-pass search ``find_all``, ``plan`` = the bars / rows / frame line / dashes to draw, the
                           shades as amounts on the theme's ground ``look``, ``one_open``)
                           places.py (task 0062: ONE table of where each side-panel panel sits – sections, sub-panels in
                           the order they show, `where("labels")` = "6 Animation > Labels"; texts that name a place ask
                           it; `tests/test_places.py` compares it with the registered panels)
                           props_detail.py (props for scale in detail, task 0155: the person – a skeleton posed by joint
                           angles, lofted skin, face without a likeness, hands, shoes, outfits; heights 1.65/1.75/1.85, put
                           on the floor after posing – and the detailed container, pallet, barrier, IBC, gas rack, tool
                           trolley; every prop in DETAILED and LIGHT; ``Loft`` shape in surroundings.py)
                           lifting.py (lifting plans, task 0182: the checks C1–C9 of study 0180 – crane use at the
                           chart's next longer radius, sling legs 2-leg / 3–4-leg rigid, WLLs, outriggers + mats, crawler
                           tracks, forklift load centre, offshore DAF, upending – each a `Result` with inputs, formula,
                           status ok / amber / red / not_checked; load charts: lookup, validation, units; `Limits`
                           75 % / 90 % / 90 %; the plan's words, never "safe"; SI inside: kg, m, N, Pa)
                           lifting_hook.py (task 0813: what hangs IN the hook – ``measure`` = the hook's steel from its mesh, ``arrange``
                           -> ``Plan`` (eye / link / quad / horns / hole, ``drop`` = the hook point to where the legs' length
                           starts, the words of a link too small), ``hang_on`` = links, legs, shackles near + far;
                           blender/lifting_inhook.py = the same in the scene, blender/lifting_multi_gear.py = more than one crane)
                           lifting_path.py (task 0348: the checks at one moment of a lift – `Checks.at(values)`: C1, C10,
                           Set-up (beams, jacks), C5 / C6 from the file's masses + CoGs (`Supports`), backward stability
                           above the chart's counterweight, C2–C4 from the hang –; `search` = keys + grid + golden
                           section → each check's worst moment, `every` = frame by frame; `propose` = the lift's steps)
                           lifting_ship.py (task 0858a: a crane on a ship's deck, NumPy, no Blender – ``Deck`` = how a point on her moves
                           (``still`` / ``sailing`` / ``fixed``), ``active`` / ``passive`` = the winch and the gas-spring unit worked
                           out in time (never assumed to keep up), ``swing_lead``, ``Slewing`` = range + no-go areas over 360°;
                           ``work_out(lift)`` → ``Numbers``, ``rows(lift, …)`` → the rows C11–C16 of ``lifting.py``; a missing
                           input is "not checked"; hand-over note tasks/0858/SHIP-API.md)
                           lifting_pictures.py (task 0544: the gear pictures – `key_of` = the settings that change a
                           picture, `parts_of` = the shapes + colours (steel greys; only a round sling has its EN 1492-2
                           colour), the view and lights, `raster` = a NumPy drawer for a Blender without graphics,
                           SIZES 128 (node) / 256 (gear strip), `SHAPES_VERSION` = raise it when a shape changes, PNG
                           read / write, `own_hash` of an own item's model, `mesh_from_cache`)
                           locations.py (task 0272: the kinds of folders the app reads – STEP models … lifting
                           equipment –, levels Company / Department / Mine, the set-up file ``.frsetup`` (a zip:
                           setup.json + content per kind; checks with plain-word refusals, Windows names included),
                           merging with badges (same names kept), ``Reach`` = folders looked at in helper threads, never
                           waited for, export places, the migration of the old Shared library, "different from standard")
                           usage.py (task 0181: the usage tracker's rules – the file ``<config>/fresing_usage.json``,
                           a click counts for ONE function (``BY_PROP`` kind, the panel it was in, ``ALSO``), active
                           time per stage with 2 min idle left out (``Clock``), the bar sorted at a start only + pins,
                           the declutter question's rules, time saved from ``manual_estimate`` (always "an estimate"),
                           profiles; no network import – tested)
                           learning.py (task 0208: the learning list and the quiet "next to learn" – the part ``learning`` of the
                           usage file: list, use days, turned-down ids, rules; no network import – tested)
                           liquid.py (task 0255: coolant liquid as a shallow-liquid height field (task 0346: ``wave_depth`` caps the
                           faces' depth for the waves – fewer sub-steps; outflow over a step up limited by the head over
                           the crest) – charts riding on their
                           carriers, effective gravity per cell, open edges / walls / drains, drops between charts, pours,
                           the spinning tool (thrown drops at ωR, a swirl), a push per cell (air later), velocities out
                           (chips later); tiles: dry ones skipped exactly, still ones held; element-wise windows, so the
                           result is the same bit for bit with any helper count), liquid_pool.py (its helper processes on
                           shared memory, started as the STEP reader's), liquid_cache.py (the bake on disk: 8-bit steps of
                           0.05 mm where wet, random access, a fingerprint)
                           lead_motions.py (task 0309: one slider per machine function – rows of joint · value at 0 % /
                           100 % · window start–end % · easing · stage; ``values`` at a slider position, stage windows,
                           rows from two states, "moved by", play-throughs, the step's values, plain data for the page)
                           compat.py (task 0352: the project format number `FORMAT`, `BASELINE_FORMAT`, the upgrade
                           chain `STEPS` – plain data, `plan` / `run` / `chain_problems` –, the newer-project message,
                           `FAMILY_DATA`, the test projects' `compare` and `NOT_CHOICES`)
                           guide_source.py (task 0537b: the guide's source is docs/guide/ – `text(root)` joins the files in
                           order (the one reader: build_guide, the function list's anchors, tests), `split` cuts a whole guide
                           into pieces by its anchors, `write`, `keys_of`; tools/guide_carry.py uses it)
                           settings_pages.py (task 0585f: the Fresing Settings window's ``Page`` (key, title, icon,
                           order, gap) and ``Section`` (page, key, order, draw(layout, context, prefs), gap), ``ordered``,
                           ``problems`` = two keys / one order twice / an unknown page / a bad gap in plain words)
                           geo.py / sun.py (task 0801: a real place – ``read_place`` (a pasted link / typed coordinates → ok,
                           "ask" or a refusal, never a guess), ``Local`` = lat / lon ↔ the scene's metres (+y true north);
                           the sun for a date, clock time and place; tasks/0801/PLACE-API.md)
                           place_sun.py (task 0863e: the real sun by the clock there – ``RealSun`` (place, date, zone: UTC moment, height
                           and side of the sun at an hour), ``zone_for`` = the clock a place most likely has, ``Run`` = the clock along
                           a film, ``read_clock``, the words; on geo.py + sun.py, no network)
                           mapdata.py + real_place.py (task 0863a: a real place from map data – ``mapdata.read`` = Overpass JSON /
                           ``.osm`` → ``Thing``s, ``MapError`` in words; ``real_place.make(map, lat, lon, width, ground=, cover=)`` →
                           ``Place``: the Outdoor tab's OWN data (terrain with road / water / building stamps, scatter, workshop),
                           plus crossings, bridges, tunnels, ``left_out``, ``facts`` = where each number comes from; real_tables.py =
                           the class tables, real_shapes.py = outlines and masks in NumPy, real_roads / _water / _houses.py = the
                           parts; no network; samples: tools/make_test_places.py, any place's faults: tests/map_faults.py;
                           hand-over note tasks/0863/PLACE-DATA.md)
                           place_store.py (task 0863b: a fetched real place – ``SOURCES`` = the ONE table of what is asked of whom
                           (the question, docs/COMPANY-USE.md, the credits and the check on every address read it), ``Square``,
                           the map's question, file names, ``policy`` = the set-up files' off / ask / on + own servers; the folder
                           ``<project>_place/``: ``write`` (whole or not at all), ``load`` → ``Kept.make()`` without a network,
                           ``from_files``; hand-over note tasks/0863/FETCH-API.md)
                           guide_search.py (task 0537a: the user guide's own search – words, tiers, typo gate, the index
                           of every anchor; the page runs the same rules in tools/guide_search.js, a test proves they agree;
                           the app's search (0537c) calls it; `read_page_index` reads the built guide's index)
                           shore.py (task 0842a: the sea's waves on the terrain's own coast, no Blender – ``make(t, level, spec)`` /
                           ``steps`` (in pieces) → ``Maps``: per group of the sea's rows the phase and height (rays over the
                           depth, round islands and breakwaters by Fresnel's knife edge), breaking, white water, run-up, the
                           fade into the open sea; ``Maps.height`` = what the scene must draw, ``save`` / ``load`` = the cache
                           file, ``key`` = its name; hand-over note tasks/0842/SHORE-API.md)
                           place_nl.py (task 0873b: the real Dutch coast – ``plan`` = what to fetch and how many MB, ``to_rd`` / ``from_rd`` = the
                           Dutch grid, ``TIDES`` / ``tide_at`` = average water levels of 33 gauges, ``join`` = land every 0.5 m and
                           sea bed every 20 m as one ground (walls upright, gaps filled and said, ``Coast.sea``), ``make`` → a ``Place``;
                           no network; hand-over note tasks/0873/COAST-NL.md, invented sheets: tools/make_test_coast.py)
                           soil.py (task 0861a: the live ground that moving parts cut, push and heap, no Blender – ``Field`` (soil, cell,
                           hard ground, "falls in again") in tiles that come as a tool goes, never changed in place, ``Tool``
                           (any mesh; ``press``, ``takes``), ``Sim.step(places, dt)``, ``amount()`` = the soil's books (0),
                           ``Film`` = a jump gives what playing gives, to the bit; looks right, is no calculation;
                           hand-over note tasks/0861/SOIL-API.md; pictures: tasks/0861/make_sheet.py; task 0869a: ``Slot`` = a
                           part that digs a deep, narrow slot: walls that stand, shut behind it by metres (never by time), heaps;
                           ``Field.walls`` = where to draw them, ``Field.profile`` = bottom, walls, disturbed soil, also when shut)
                           workshop.py (task 0618: the workshop maker's geometry – a workshop is ONE settings dict
                           (corners, walls, rooms' settings, openings, columns; ``to_data`` / ``from_data``, ``FORMAT``);
                           rooms = the closed faces of the wall graph (``sync_rooms``), mitred corners, walls cut round
                           openings, a shared wall as high as the higher room, gables, flat / pitched / mono roofs with
                           roof lights, floors, columns, lamps, still door leaves; ``parts(ws, detail="simple" | "full",
                           only=)`` → ``Part`` (per face: points, UVs in metres, a surface kind ``KINDS``, a material
                           choice; ``arrays()`` for foreach_set), ``changes`` = the parts a change touches, ``check`` =
                           problems in plain words; hand-over note tasks/0618/WORKSHOP-API.md)
                           workshop_trace.py (task 0618: plan lines ``(layer, x0, y0, x1, y1)`` → walls: pairs of parallel
                           lines 0.08–0.6 m apart, gaps = openings, T-joints no opening, ends into corners;
                           ``Snapper`` = where a click lands (corner, end, crossing, middle, right angle, on a wall /
                           line); ``centre_points`` = the clicked line is the wall's inside / centre / outside)
                           workshop_draw.py (task 0620a: the Workshop tab's rules without Blender – ``Chain`` = Draw
                           walls' clicks → walls (snaps, close, T-joints, side), ``pick`` = what a click picks,
                           ``doors_from_layer`` = door lines along / across a wall on a door layer → openings)
                           bg_workshop.py (task 0639a: the background "Workshop with overhead crane" worked out round a
                           machine – ``plan(lo, hi, choices)`` → an ordinary workshop dict with a runway crane, ``RULES`` =
                           one rule set per ``size``; ``contents`` / ``yard`` = what only the background adds, for any room;
                           the record ``ws.more["background"]`` holds the settings as made: ``touched`` = the user changed it)
                           workshop_gen.py + workshop_kinds.py (task 0860a: a kind, a size and a number → an ordinary workshop –
                           ``make``, ``again`` (everything / looks / things), ``changed`` = what was changed by hand, ``WISHES`` = what the
                           user can fix; **the rules of a version are frozen once on ``main``**: a better rule is a new version
                           beside the old one; the record in ``ws.more["generated"]``, loose things in ``ws.more["things"]``;
                           hand-over note tasks/0860/GEN-API.md)
                           workshop_doors.py (task 0622a: doors that open without Blender – ``door_of`` = an opening's
                           choices in its ``more`` (hand, style, swing, hood), ``frame`` = the door's frame in its wall,
                           ``model`` → empties, pieces (``workshop.Part``s), ONE user joint each (a pair's leaf 2 follows);
                           the roller's roll (``coil``, ``curtain_point``: the curtain winds onto it), the sectional's track
                           (``track``, ``panel_place``) – the same curves 0618's still frame draws; ``problems``)
                           workshop_steel.py / workshop_mezz.py / workshop_marks.py (task 0624a: ``workshop.ADDONS`` –
                           each gives ``plan`` / ``changes`` / ``check`` for parts of its own: a room's roof steel
                           (rafters, trusses, purlins; ``ceiling`` / ``lowest`` = the lowest thing over a place or band –
                           0623's runway and the lamps read it; ``default_steel`` for a new room), mezzanines with straight
                           stairs (EN ISO 14122-2/-3 numbers, the source in the docstring; ``along_wall`` = one put down;
                           ids "m1" …), floor markings (line / walkway / zone / hatch, ids "mk1" …; a walkway is a people
                           lane in ``floor_wear``); the saw-tooth roof itself is ``workshop.py``'s ``ROOFS`` "sawtooth")
                           workshop_sets.py / workshop_fittings.py (task 0820b: seven sets of looks that belong together –
                           ``apply(ws, set, number, rooms)`` writes the ordinary choices; what has no choice of its own (steel,
                           frame, lamp colour, ceiling, one building's age) goes into ``Room.more["looks"]``; ``number`` =
                           Shuffle, pinned: never change a table or ``_step`` without a new way to read old numbers; fittings =
                           the parts "rails <wall>" and "solar <room>" two looks bring; in Blender ``maker_looks.put_set`` /
                           ``shuffle_set``, the recipes in ``maker_looks_more_walls / _roofs / _floors``)
                           ground_catch.py + ground_place.py (task 0797: a thing dragged over the background – ``ground_catch`` = faces and
                           edges that catch, typed distances, 0756's rules for any outline; ``ground_place`` = put
                           down on what is under it: ``Underside`` (feet + hull), ``settle`` upright or leaning on ≥ 3
                           contacts with the heading kept, largest gap, the words; metres, no Blender)
                           shot_rules.py (task 0784, study 0596: the rules of a good picture S1–S9 as numbers – ``propose`` = three
                           ``Shot``s for a ``Model``, ``check`` / ``check_framing`` = the broken rules, ``differ`` = two views
                           alike or not, ``Taste``, pacing; no AI)
                           geotiff.py (task 0802: heights and land cover of a real place from big free files – ``Request`` says which
                           bytes it needs (``needs`` / ``feed``, never the network itself), ``Heights`` / ``Cover`` = the pieces on an
                           ``Area``'s points without seams, holes filled and counted, ``put_on`` a terrain; PNG height tiles; every
                           other kind of file refused in words; hand-over note tasks/0802/HEIGHT-API.md; its test files are
                           written by rasterio: tools/make_test_geotiff.py, by hand)
                           condition.py (task 0848: New / Slightly worn / Worn out – ``role_of(name, look)`` → ``ROLES`` = how much of each kind of
                           wear a part gets, the names of the numbers a part carries (``PROPS``), an even tone for the 3D page)
                           bodies.py (task 0760: a part of several bodies split into parts – which parts split
                           (``wanted``), the mesh cut by the body of each face (``fr_body_faces``), names (the file's,
                           else "NAME body 1" biggest first, loose faces "NAME surfaces", past ``LIMIT`` "NAME small
                           pieces"), the counts for the Import settings)
                           drive_car.py / drive_trailer.py (task 0846b: how each kind drives – a vehicle = a list of ``Axle``s
                           (place, how far it steers, driven), ``Wheeled`` (car, truck, forklift, crane + crab), ``Tracked``;
                           ``wheels(model, track)`` = every wheel's angle and rolling from its own way, ``from_rig`` = 0847's text as a
                           model, ``PRESETS``; trailers: ``behind(model, track, trailers)``, ``Follower`` step by step, a largest angle
                           per hitch, "folds too far" in words; sizes and their links: tasks/0846/CORE-API.md)
                           drive.py + drive_controls.py / drive_fit.py / drive_plan.py / drive_models.py (the drive tool's core, task
                           0846a; hand-over note tasks/0846/CORE-API.md: ``Recorder`` = driving with any timer (30 rows a second kept),
                           ``Drive`` = pieces with few points + speed / heading keys, ``fit`` = a take → a Drive (an
                           unedited piece keeps its recording and is played by its own clock), ``Planner`` = one row per
                           frame in steps that can be stopped, "exact" / "piloted" / ``towed``, ``redrive`` = a stretch
                           again; a kind of vehicle = a ``Model`` + ``drive_models.register``)
                           land_lay.py (task 0870a: cables on land – ``lay(poses, cables, guide, ground, depth)`` → ``Lay`` / ``Laid``: 1–8
                           cables from the ground over a driving machine through one guide into its slot, still in the world
                           (``at(f)``, ``mark(metres)``, ``turn``, ``drawn``, ``tightest``), ``stiff_line`` = a cable on a bottom with
                           corners, ``lanes`` = the places in the guide; looks right, no forces; hand-over note
                           tasks/0870/LAY-API.md)
                           moving_water.py + moving_water_things.py (task 0862a: water that moves round things in the app's rivers and
                           ponds – ``lay`` = a ``Patch`` of shallow water whose border lies on the river's own mesh, asleep = the
                           river; ``Thing`` = a mesh, how much of every cell it takes up; ``picture`` = height, foam, cloud, spray;
                           ``Film`` = the same film from the same input, jumps, a memory limit; its twin on the graphics card
                           blender/moving_water_gpu.py – change both; hand-over note tasks/0862/WATER-API.md)
                           free_way.py + joint_ways.py (task 0852j: how far a slide or a turn goes each way until something touches,
                           from the shapes – corners on faces and edges on edges solved for the moment they meet, an end is where
                           the clash check would call it a clash; ``joint_ways`` = the words, the limits, the end of the rail,
                           a cutter through its workpiece, what gives way), loose_parts.py (task 0852j: the finder's parts that touch
                           nothing go with the nearest part up to 5 cm off; a pair of sliding doors as a guess)
                           swing.py (task 0803a: loads that swing on the hook – a pendulum in real time under a moving point:
                           ``solve`` (the rope's direction per frame from where it hangs and its length), ``STYLES`` Calm 3° /
                           Lively 8° with a soft limit, ``guided`` = held by hand in the last metre at the ground, ``turn``)
                           float_body.py (task 0840b: a part, sub-assembly or prop as a body for ``floaters`` – weight, buoyant
                           volume, centre of gravity from its shapes and materials or the ``PROPS`` table; ``thin`` = the
                           film's keys to 1 mm / 0.1°; how deep it lies, in words),
                           hull_read.py + vessel_kinds.py (task 0839c: ``Hull(points, triangles)`` = a hull read by signed rays –
                           solids that touch or overlap count once, a hollow hull is filled – → ``Water``: waterline, weight,
                           the body's draught and what hangs ``below``, KB, BM, two hulls; ``KINDS`` = nine typical vessels
                           whose weight is the water they push away, ``gm`` stored and the roll period worked out, ``ship`` →
                           ``vessel_track.Ship``, ``from_model`` = the nearest kinds, own kinds ``.frvessel`` in Locations >
                           Vessels; sources and hand-over note tasks/0839/KINDS-API.md),
                           key_states.py (task 0856a: things put on the time line at a moment, pose to pose – ``Span`` per step
                           (STATE / PLAY / MARK, track, what it covers), ``drop`` / ``move`` / ``remove`` → ``Plan`` in Build's
                           whole frames, ``settle`` = which "Starts" / "Lasts" rules give way; hand-over note
                           tasks/0856/KEYS-API.md)
                           cable_lift.py (task 0870c: a thick cable lifted from a rack and laid over a quadrant – ``Film(line, radius,
                           supports, lifts, over=path)`` → ``points(k)`` / ``work(k, budget)``: keeps its length, never faster than
                           1.4 x the hook, ends exactly on ``paths.py``'s path; ``Support`` (box, ``Drum``, ``groove``, ``Rope`` =
                           another cable, ``Ground``, a mesh), ``Lift``, ``way``; ``words()`` = what cannot be; hand-over note
                           tasks/0870/LIFT-API.md)
                           sequence.py (assembly sequence, task 0100: order – fasteners first, outside in, a part waits
                           while another blocks its way –, direction, distance, stacking so nothing flies through a part
                           already out, staggered times; put together = the exact reverse)
                           chain_make.py (task 0868b: tracks and digging chains made from two wheels or a plain block – ``Spec`` →
                           ``solve`` / ``solve_block`` → ``Made`` (whole links, whole teeth), ``shapes`` = one mesh per kind of
                           link, ``stations`` = the loop as a table over the boom's length, ``solid`` = the whole chain in plain
                           Python (what the tests compare the drawing with), ``hull`` for the soil)
                           parts/ (task 0859a: the parts library, mm – a **kind** (beam, bolt, pipe, wheel, gears) = one file with a line
                           ``KINDS =``, found by name; ``__init__`` = the contract (``Field``, ``Kind.read / fix / parts / arrows / joints``),
                           ``shapes`` = ``Turn, Plate, Bend, bar, Copies`` → mesh with round faces known, ``step`` = the same as solids,
                           ``check`` = what is wrong with a kind; how to write one: tasks/0859/PARTS-API.md)
  importer/                STEP reader (OpenCascade via OCP) and the runner that starts it as a subprocess
    step_reader.py         reads STEP -> tree.json + meshes.npz cache; meshes on all cores with helper processes;
                           facets by size (task 0074, `FACETS`): big parts capped in mm, small standard parts lighter
    packed.py              task 0848: the app's own STEP files shipped packed (``KB-20.step.gz``); everything says ``KB-20.step``, who opens it
                           or looks whether it is there asks here (``isfile``, ``on_disk``, ``read_bytes``, ``copy`` = plain for the user)
    runner.py              ImportJob: starts the reader with Blender's own Python, follows its progress
  blender/                 bpy code
    build.py               builds objects from the cache (one mesh per unique part)
    logic.py               sorting rules, groups, structure, exclusion
    joints.py states.py    joints (drivers), stacks, couplings and motors; poses, visibility sets, saved scenes
    ops_follow.py ui_follow.py follow_example.py  task 0857b: the rows of 4 Motion > Joints for how a joint follows (ratio or
                           curve, Also follows, Stops at its limits) and their buttons; the work is ``joints.set_curve / set_second /
                           set_hold``. **A follower may have two tops and a curve:** ask ``joints.tops``, ``value_of``, ``played``
                           (its value per frame from the tops' keys), ``reach_of``, ``leader_words`` – never ``chain_affine`` or
                           ``j.follows`` alone; follow_example = test_cams.step set up + ``test_errors`` (tour "cams", PC check)
    cylinders.py           cylinders: barrel aims at the rod pin, rod eye on its pin (constraints), drive mode,
                           telescopic stages; ops_cylinders.py; panel 4 Motion > Cylinders in ui_motion.py
                           Task 0857a: ``FRCylinder.ends`` BALLS = two DAMPED_TRACK (the second takes the first one's rounding
                           away; the shortest turn from the drawn line, no spin), ``one_part`` = a rod without a stroke;
                           ``reach_problem`` / ``after_build`` = too long / short in words; blender/ball_pick.py = what a click
                           on an end means (BALL / PIN / UNSURE = it asks), ``rod_ends`` = a rod's two sockets by themselves,
                           the test model's set-up (test_ball_ends_a/_b.step from tools/make_test_ball_ends.py)
    vehicle_rig.py ops_vehicle_rig.py ui_vehicle_rig.py  task 0847a: **vehicles on their wheels** – core/vehicle_find.py
                           (wheels, axles, arms from the shapes alone: ``find`` → ``spec``; ``again`` / ``carry`` for a
                           change or a model update), core/vehicle_rig.py (the ONE text of a vehicle, checks in words, the
                           plan = joints + followers "by table", ``drive`` = the exact way of the body for a steering
                           angle; no Blender) and here the joints (tag ``fr_rig`` = the job, ``by table`` only: nothing runs
                           while playing), Forward / Steer / wheel sliders, "moved by", copy, update, remove; a wheel's own
                           joint of the user's is used (``fr_rig_own``); what 0836 / 0846 / 0847 read and write:
                           tasks/0847/RIG-API.md; ``ops_vehicle_rig.example`` = tests, tour set "vehicles", PC check;
                           test models tools/make_test_vehicles.py; 4 Motion > Vehicles on their wheels, Set-up window
    track_ride.py ops_track_ride.py ui_track_ride.py  task 0868a: **machines on track sets** – core/track_ride.py (the sets on the
                           ground, the frame on its pivots, the way of every track; no Blender), core/track_sets.py (the ONE text of a
                           machine, which tracks make a set, checks and results in words) and here the joints (tag ``fr_tset``: per set
                           up/down → tilt → side, per track a run joint its track Follows), Try it, the drive's hooks
                           (``drive.PLACES``, ``MEASURES``, ``BAKE_HOOKS["*"]``), a machine on a joint of its own (``bake_joints``: keys on
                           the joint's motion, nothing runs while playing), another ground = ``GROUNDS`` (0861b);
                           ``ops_track_ride.set_up_test`` = tour set "tracksets", PC check; test model
                           tools/make_test_tracksets.py; what others read: tasks/0868/TRACKSET-API.md
    linkages.py            mechanisms (task 0014): a frame on the base, one empty per link it moves (keys when
                           built, a depsgraph handler while posing), the input is a normal joint; ops_linkages.py;
                           panel 4 Motion > Mechanisms in ui_motion.py
    animation.py           animation steps baked to keyframes (the bake's frame; each kind's own keys in steps/)
    steps/                 task 0585g: the 17 animation step kinds, one file each (`joint.py` … `xview.py`): a `Kind`
                           (id, saved number, label, icon, flags – motion, picks a joint, a target, how its length is
                           set) and its hooks – `label_of`, `bake(k, b, f0, f1)` (k = `animation.Bake`: the keys, states
                           and shared moves of one bake), `draw` / `draw_motion` (its box in 6 Animation), `add`,
                           `duplicate`, `picked`; `__init__.py` = the registry (found by a line `KINDS =`, like
                           registry.py), `props.BLOCK_KINDS` and the Add step menu are built from it; `_common.py` = the
                           target row and easing row several kinds draw. A kind file imports only the registry,
                           `_common` and the standard library at its top (props.py imports the registry)
    reimport.py            model update to a new STEP revision, keeping all work
    render.py world.py cameras.py materials.py   (cameras.py: views, blur, sharp spot, turntable camera)
    outdoor_looks.py       task 0638: the materials of the open ground, the ship and the quay in use (KEYS), the haze (a node
                           group: Cycles sends the ray on with Ray Portal, EEVEE has a twin), POROUS for the wet look;
                           ``surroundings.wanted`` = "GROUND" under Sky / a 360° photo not picked, ``env_look`` Real / Plain
                           (unset = an older project = plain; ``props._background_changed`` sets Real with a click)
    surroundings.py        surroundings and props: meshes, procedural materials (hall cut-away), sea waves, photo ground
    turntable.py           one-click turntable: camera, saved scene and animation "Turntable"
    sea_settings.py ui_sea.py ops_sea.py  task 0402: ``scene.fresing.sea`` (``props.FRSea``: ocean type + controls;
                           Custom = the older ``sea_state``, drawn as before), a type switch rebuilds only the sea's own
                           objects (``surroundings._sea_only`` / ``_rebuild_sea``); the rows in Background & surroundings,
                           the fold More, Sea presets (Locations kind ``sea_presets``)
    wake.py                task 0838b: ``core/wake.py`` in the water's material – ONE group node (``fr_wake_node``) that shows one of
                           three small trees: none (still) / straight (one speed: live from the speed channel) / map (a film in
                           which her speed changes: pictures in ``<cache_root>/wake`` + keys ``fr_wk_…`` made at Build, derived,
                           made again at load when missing); Trail = ``fr_wk_less``, no Build; ``TRACKS`` = where a vessel that
                           sails (0839) puts her track in; the nodes = the core's numbers (``tests/num_nodes.py``: change both)
    queue.py               render queue: background Blender runs queue_runner.py; a job's paint scheme is set only in
                           the background copy (task 0074, ops_queue_schemes.py: 7 Render queue > Every paint scheme)
    project_lock.py        "in use by" lock for shared projects
    machining.py           milling: set-up, bits' path read per frame, frame handler (workpiece shows its cut)
                           Task 0061: every cutter solid has a Manifold id -> ``Timeline.moves`` (one row per straight
                           move: start, axis, feed per tooth / per turn, step-down) -> per cut triangle the move that made
                           it last -> the attributes of core/toolmarks.py written with the mesh; ``gcode.feeds`` (F and S
                           per frame, stored at Build); quick normals while the frame changes, exact ones when it stands
                           still and in renders (``refresh(quick=)``, ``make_fine``)
    condition.py ops_condition.py  task 0848: **Condition** – the numbers of ``core/condition.py`` on each part (``set_machine`` / ``follow``;
                           ``fr_condition`` on the machine's top), ONE shared node group "FR condition" behind the look of the
                           materials worn parts use (``wire``, from ``materials.build_nodes``; a part without the numbers looks as before),
                           places as the machine was drawn (nothing runs per frame), the drawn hoist rope by its metres; raise ``VERSION`` when
                           the nodes change; ``web3d.py`` bakes the look under it (``before``) and tones each part (``web_tone``)
    place_sun.py           task 0863e: **Real sun for this place** (Background & surroundings; ``scene.fresing.weather.real_…``) – Weather &
                           time's sky lit by ``core/place_sun.RealSun`` (``weather.state().real``): ask ``weather.sun_of(state)`` /
                           the ``fr_wx_*`` channels, never ``w.hour``; ``set_place(scene, lat, lon)`` for 0863c; the north arrow = a
                           ``drive_view`` Source; unticked = the weather and sun of before
    ops_looks_words.py     task 0785: "Describe the looks" in 3 Looks and in the import settings window (preview, Apply,
                           the last words in <config>/fresing_look_words.json)
    finishes.py            task 0274: the finishes' shader nodes (``apply`` from ``materials.build_nodes`` for a library
                           material with ``finish``); face data ``fr_fx_o/d/r/k`` (FACE attributes, written by
                           ``materials.assign`` when the mesh's ``signature`` changed); the far fade reads the scene's
                           ``fr_pixel_angle`` (Attribute node, View Layer) kept up by ``cameras.update_pixel_angle``
                           (render_init / depsgraph / load handlers); a group's settings ``fin_size/angle/amount/base/kind``
    lamps.py lamps_bench.py  task 0836a: a lamp's state = the object property ``fr_lamp_<function>`` (read by the
                           materials, also from an instance), real lights + beams in mist by simple-expression drivers,
                           the distance from the empty "FR lamp eye"; ``after_weather`` keeps the beams in front of the
                           fog (pass ``fr_lamp_air``); lamps_bench.py = truck, trailer, van, ship of plain boxes
                           (``set_up_test`` = tour stop, PC check)
    toolmarks.py           the node group "FR tool marks" (shader nodes only: reads the attributes, draws the marks as a
                           lean of the normal + the anisotropic tangent; inputs Size, Strength, Pixel angle), wired into a
                           material by ``materials.build_nodes`` when its spec has ``toolmarks``
    idprops.py             store_array: arrays into ID properties safely (task 0038)
    panel_cache.py         task 0482: what the side panel asks at every redraw, kept per file state (object count + `logic`'s tree
                           generation; `drop()` on house changes): `model_roots`, `part_count` (2 Structure header), the house
                           walk, `explodes_target` (the "Explodes:" line on `logic.cached_tree`); never a pass over the scene
                           per redraw (`tests/test_panel_cache.py`, Stress line `stress.panel`)
    live_made.py           task 0810: what a live update (frame handler, timer) makes, kept safe from undo – ``with updating():``
                           round the live update, ``made(kind, idb)`` round every ``.new()`` in it; just before an undo / redo
                           loads those are taken out (``take_out``), right after it every ``draw_again_after_undo(fn)`` draws
                           them anew; ``undoing()`` = write nothing now; used by machining, chips, coolant, liquid
    own_chain.py           task 0488a: `cad_pose(scene, objs)` = 0488's `joints.cad_pose(objs=)` for the callers outside joints.py
                           (cylinders, mechanisms, Place, copy, the crane set-up) – `objs` names every object read (parts, not
                           only the sub-assembly above them: `parts_below`); hidden parts on the chains are woken; `ensure_bases`
                           once per project
    gear_pictures.py       task 0544: the gear pictures for the canvas (0545) and the window (0546) – `texture` / `icon_id` /
                           `ready` / `stand_in` / `on_ready`; made in a timer step on the graphics card (never blocks the UI),
                           PNGs in `<cache_root>/gear_pictures/v<SHAPES_VERSION>/`, an own item's model read by the import's
                           reader in its own process (`ImportJob`, draft) and keyed by its content hash
    gear_rating.py         task 0833a: the ONE input of a set's rating – ``of(load)`` (mass × contingency, the hang's angles
                           and pulls at rest or on the hook, hitches, side pull, own top slings) for the window
                           (`gear_nodes.solve`), the sheet's gear list (`lifting_plan.gear_of`) and Put on; ``verdict`` = the
                           summary line + its state (a tick only when nothing is assumed or not checked), ``beside`` = the hook's own WLL and
                           the CoG beside the middle of 3+ legs (`lifting_set.most_shares`); results kept under
                           ``key`` (what they were made from), ``fresh`` / ``again`` / ``settle`` = never an old number; a new
                           thing that changes a rating goes into ``of`` AND ``key``. By hand: tests/gear_hand_0833a.py
    gear_window.py         task 0546: the **Lifting gear window** (mark `fr_gear`, made like an output window): four areas –
    ops_gear.py ui_gear.py the cards strip (toolbar region of a 3D view, `ui_gear.FRESING_PT_gear_cards`), 0545's canvas
                           (`gear_nodes`), the words under it and the load's own 3D view (`parts(win)`); picking lifting
                           points there (`look` = hover.look + `_through_hole` for a ray along a hole's axis, `pick_ray`, one
                           undo step per point, markers drawn by a POST_VIEW handler, refusals beside the mouse); `put_on` =
                           the set read as Rigging's gear (`core/gear_points.as_gear`) and hung on its points; `set_up_example`
                           = the IBC on "Hoist + 2 legs" (tour stop lifting_gear, PC check lifting.gear_window); ops_gear.py =
                           its buttons (cards, Load a saved set, Save, Use once, Put on / Take off, Remove); core/gear_points.py
                           = a round hole's centre / Ø / plate from its face, the points' numbers, which node a click goes to
    maker_workshop.py      task 0620a: the workshop in the scene – its settings ONE JSON text (`maker.workshop`, 0618's
                           dict) + `maker.detail`; one object per part in the collection "FR workshop" (tag `fr_ws_part`),
                           rebuilt in place (`changes`), slots for every surface kind from the start (a slot rewrite costs
                           ~1.5 s at 25k objects), the lamps one point cloud instancing a light; the change calls
                           (`move_corner`, `set_room` …, `apply_chain`, `from_layer`, `doors_from_layer`, `place_machine`),
                           `problems` in words; hooks `LOOKS` / `LOOK_CHOICES` (0621), `LEAF_HOOKS` (0622), `AFTER` (0623),
                           `PROBLEMS` (0622a); the picked item's page fields are get / set on `FRMaker` (never `update=`); task 0624a: `add_/set_/remove_mezzanine`, `_stair`, `_marking` (no button
                           yet; a walkway change remakes the floor's wear map, `maker_looks_floors.walkways`)
    bg_workshop.py         task 0639a: that background in the scene – ONE hall, the maker's own; the background's root
                           carries the hall's id (``fr_bg_hall``): ``leave`` takes an unchanged hall away with its crane, doors
                           and Lift and move, a changed or used one stays; ``after`` (the maker changed something: contents
                           follow in place), ``dressed`` = the camera's side cut away: the group "FR hall cut-away" at the
                           end of each look, on only for objects with ``fr_hall_c`` / ``fr_hall_r``
    maker_scatter.py       task 0628b: plants on the terrain (core/scatter.py's layers) – the collection "FR plants" (its
    ops_maker_scatter.py   JSON in `fr_scatter`), one point object per layer (tag `fr_scatter_layer`, points written only
                           for the layers whose tiles changed: `maker_terrain.AFTER_UPDATE` → `on_tiles`), the "FR
                           scatter" Geometry Nodes (camera culling + reach, a ring for shadows, Far, LOD, view shapes,
                           Cull in view / Full in view) and "FR grass" (per tile near the camera, 15–45 m thinning, a
                           hash of the place: no shimmer); point meshes emptied in `save_pre`, refilled after; a picker
                           prop as a layer's source; task 0814: the shapes are grown by core/plant_shapes.py
                           (every leaf on a twig) – a changed shape or material = raise `SHAPES_VERSION` / `MAT_VERSION`:
                           `renew_shapes` gives an older file the new ones, places kept; the travel check's grey box / leave out (`travel_check.GREY_HOOKS`);
                           `set_up_test` = tour stop outdoor_plants, PC check scene.plants; task 0818a: a **region** of the
                           world (`set_region`) gives every plant layer its plants (core/plant_regions.py: `region_at(lat,
                           lon)` from data/plant_regions.npz, no network; `mix`, `pick` = what a map says), grown by
                           core/plant_ways.py (16 ways as rows of numbers, `MOST` = what a shape may cost) from the rows in
                           core/plant_sets/<set>.py (found by name); versions switch by size in the picture; how to add a
                           kind: tasks/0818/PLANT-API.md; look: tools/plant_sheet.py; the grid: tools/make_plant_regions.py
    ground_looks.py        task 0800: the terrain's grounds and how they meet. core/ground_looks.py = the rules without Blender:
    ground_pieces.py       a ground stands at ``base + rise x order`` (its picture's alpha), the highest shows; ``levels`` = the
    ground_view.py         painted share, spread and frayed (made ground keeps its painted edge but beside loose ground), worked
                           out once per terrain point (``fr_tz0/1``, ``fr_tt``, ``fr_tv``: derived; the paint is never changed).
                           The shader takes ONE ground per sample by a toss; no Principled BSDF in it (Cycles counts the parts of
                           all eight: 64 is the limit). ground_pieces.py (+ core/) = tufts, short grass, stones, clods and true
                           relief near the camera as Geometry Nodes, made just before the app's renders (``ready``), taken out before a
                           save and an undo (``plain``). ground_view.py = the solid view's border. The pictures in data/ground/
                           (< 15 MB) come from tools/make_ground_tiles.py – numbers, no photos; they are never packed into a
                           project, only into a copy that leaves the PC (``ground_looks.taken_along``)
    maker_terrain_overlay.py  task 0732: when a terrain stroke is written – ``Writing``: at every mouse point, or (a write
                           with its scene update takes 60 ms or more: ~11,000 parts and up) when the mouse rests 0.25 s and at
                           the end, with ``Skin`` drawn over the maker's view until then (numbers only, nothing in bpy.data); an
                           undo during a stroke puts the ground back first (``_undo_pre``)
    maker_doors.py         task 0622a: the doors that open – the leaf hook: one model root "Workshop doors" (tag
                           `fr_ws_doors`, out of the clash check, Place the machine and the sorting), a sub-assembly per
                           door, its joint(s) made for every door of one change in ONE batch (`finish`, first in `AFTER`;
                           `joints.batch_made`); a change of the workshop moves / resizes a door in place (joints, names,
                           values kept, limits follow), a new shape (kind, gate style, hand) makes it again; roller curtain
                           and sectional panels move by Geometry Nodes ("FR door roll" / "FR door panels") from ONE
                           simple-expression driver on the joint; `set_choices` = the page's hand / style / swing / hood
    ops_maker_roads.py     task 0629c: the Outdoor tab's step 6 Roads (core/roads.py + maker_roads.py's ribbons) – the plain
    ui_maker_roads.py      functions the page, tour, PC check and tests share (`draw`, `extend`, `shift` = one drag worked out
    maker_roads_view.py    from a `snapshot`, so only its end counts; `toggle_pin`, `delete_point` …), Add road's modal, the Map's
                           shapes; `maker_roads_view` = editing with no button first (hover, drag, X, right click: `point_under` is
                           asked by the app's own X and right-click menu too); a ribbon keeps what it was written from on itself
                           (`fr_road_key`), so undo brings it back and nothing is written while a page draws
                           **Crossings and roundabouts (task 0629d):** ``core/road_junctions.py`` = one stamp each (order 35, after
                           the roads): its roads are those with a point exactly on its middle, its surface is ONE plane that every
                           road blends into (``Road.nodes``) = no step at a seam, its outline exact arcs (``Geo.field``), its ribbon
                           ``mesh``; every change goes through ``roads._change`` (settings written, the ground worked out once,
                           refused = as it was), ``roads.state`` / ``restore``; the page's functions in ops_maker_roads.py
                           ``core/road_look.py`` = how a junction looks per country (``COUNTRIES``: one row of values each; the
                           page's Country row, ``J.dress``): cycle paths, zebras, islands, lorry strip, signs, lamps, flowers
    maker_site.py          task 0630b: buildings and yards on the terrain (core/workshop_site.py's numbers; all in the ONE
    ops_maker_site.py      workshop): `after` (in `maker_workshop.AFTER`) = the "building" / "yard" stamps synced + the dirty
    ui_maker_site.py       tiles; `add / move / place / fit / set_level / remove / draw_yard`; the machine's building has its floor
                           at the machine's feet (``machine_floor``) and takes the machine along; `set_up_test` = tour set outdoor_buildings, PC checks maker.buildings +
                           heavy.move_building; the page = Outdoor's step 8 Buildings; aprons' and yards' looks in
                           maker_looks_yards.py (`maker_workshop.PART_LOOKS`: a part's own look BEFORE its object stands – a
                           slot added later costs a second whole update, ~1.6 s at 25k objects)
    machine_floor.py       task 0834c: the ONE place that knows the height a machine stands on – ``heights`` (its lowest shown
                           point), ``level_at`` / ``on_ray`` (the floor of a building at a place, under a click), ``settle`` (a
                           building that newly holds a machine gets its floor there; an older project is left alone, ``off_floor``
                           says it), ``carry`` = a building's move takes the machines along through ``place.move`` (joints, hoses,
                           cables, vessel motion; a built animation goes off) and ``with film(scene) as f:`` = the words for that. Never
                           take 0 for a machine's or a building's floor: ask it
    maker_site_view.py     task 0630b: a building moved by hand with no button first (tasks/0756/MOVE.md): hover outline
                           (`frmaker.hover`, Window keymap), press-drag (`frmaker.grab`, 3D View) → `Hold` = the light form only
                           (core/site_move.py: catching, typed numbers, red on overlap), R turns, the release = `maker_site.move`,
                           one undo step; the Workshop tab's Pick holds a whole building through the same `Hold`
    registry.py            task 0585e: which modules' classes are registered – every module here whose source has a line
                           `CLASSES =` (or `PANELS =`), found by name (no list in `__init__.py`); `REGISTERS_ITSELF = True`
                           opts out; order = the old chain (`BEFORE_0585E`, never added to) then by name;
                           `tests/test_registration_0585e.py` holds 0.2.451's order
    ui_settings.py prefs.py  task 0585f: Fresing Settings' pages and sections are FOUND BY NAME – a module with a line
                           `SETTINGS_SECTIONS =` / `SETTINGS_PAGES =` (`registry.declaring`: the texts of blender/ read once a
                           start, shared with the CLASSES scan); `draw_page` draws a page's sections in order with its gap;
                           `TABS` / `KEYS` / `tab()` / `draw_all` / `draw_general` / `draw_colours` / `draw_joint_arrows` /
                           `ARROW_SETTINGS` stay as views. A module's `PREFS = {name: bpy.props …}` is put on
                           `FRESING_AP_prefs` by `prefs.gather()` (end of `registry.classes()`, before registration; `OWN` =
                           prefs.py's own names, `FROM` = name → module); the settings file keeps every name.
                           `tools/settings_rows.py` = every row of every tab as text (a move's proof)
    tree_maps.py           task 0431: one parent -> children and one object -> collections map per operation (`Maps()`,
                           or `with tree_maps.operation():` + `tree_maps.children(ob)`); never `ob.children`,
                           `children_recursive` or `users_collection` per part (`tests/test_tree_maps.py` counts them)
    rebake.py              the re-bake after a sea / vessel / water change after Build (task 0160): one long job
                           (``fresing.rebake`` in ops_paths.py) for hoses and sea cables – the pass through the frames
                           in steps (``flex.read_steps``), then the solves from what was read (``_motion_bake(kept=)``);
                           progress + Cancel in 4 Motion > Cables and paths; Cancel takes the Build off. Background: at once
    longjob.py             the long modal jobs (web 3D export, House bake, clash check) swallow Ctrl+Z while they run
                           (task 0120); queue.busy_job: the queue waits / refuses / a save warns while one runs
    waycover.py            way covers (task 0034): sections are slide joints that follow one axis joint with
                           k/N of its travel (coupling ratios + limits); several covers per project in
                           scene.fresing.waycovers (task 0035; the old single cover was dropped in task 0350a), the last section
                           may be the carriage (no joint); ops_waycover.py, ui_waycover.py
                           (4 Motion > Way covers); core/waycover.py has the shares
    chips.py               chips: inputs from the milling set-up, catch areas (rays down), bake, two point
                           clouds + a Geometry Nodes instancer (4 Motion > Milling > Chips)
    air.py                 air blast (task 0039): the nozzle (through the spindle = the bit's path, or a part read
                           per frame by machining.sample), the air frames each G-code step writes at Build
                           (cnc["fr_air"]), "Show air" cone; settings in 4 Motion > CNC machine > Air blast
    ops_*.py               operators (ops_surroundings.py: props, put on floor; ops_scene.py: light looks, sharp
                           spot, turntable);  ui.py ui_motion.py  side panel (1-8)
    panels.py              task 0062: every panel of the Fresing tab draws its own title row (registered `HIDE_HEADER`;
                           `install()` runs over the classes before they are registered and puts a `draw` and a `poll`
                           round each: a panel file only says `draw_header`, `draw_header_preset`, `draw`). The open set
                           is the app's (`is_open`, `set_open`, `open_to`, `show_only` for tests and pictures): sections
                           start folded at every start and load, Ctrl+click keeps one open, the section tabs All · 1…7.
                           It also puts the lock's `poll` on every `fresing.*` operator
    side_look.py           task 0481a: the side panel's look – a POST_PIXEL handler on the UI region reads the left strip
                           ONCE a draw, finds the markers `panels.draw_title` / `ui.fold` put in the green arrows (in-memory
                           icons) and draws step bars, function rows, the open function's green line, the fold's dashes;
                           hands the same read to the lesson highlight (`highlight.draw_shared`); any error or two misses
                           = `off()` (one console line, the fallback boxes); Settings > Side panel: One function open at a
                           time, Lines and shaded rows; the theme's box outline via `app_colour.EXTRA_FIELDS`
    client_pin.py          task 0733: the optional PIN on the Client view – in memory only (a salted hash, core/client_pin.py), set by
                           ``fresing.client_pin_set`` (Workspace list, under Client view), asked by Unlock… (``lock.py``), cleared when
                           the lock goes off; it keeps a visitor in the Client view and protects no data (list of the ways out in its docstring)
    workspaces.py lock.py  task 0062: the project's workspace (`ws_name`, `ws_data`, `ws_ticks`), what a project uses
                           (`in_use`), switching, own-workspace files; lock.py = the Client view's lock (operators
                           refused except `ALLOWED`, objects unclickable + locked and put back, keys swallowed, Outliner
                           replaced) and Blender's own workspace tabs hidden outside Full access; task 0253: Blender's
                           harmful keys outside Full access (`BLENDER_KEYS` -> `fresing.blender_key`, poll `keys_quiet`),
                           F12 / Ctrl+F12 = the app's render (`APP_KEYS`, `fresing.key_render`), all keys in `_add_keys`
    ui_top.py ops_workspace.py  the top of the Fresing tab: Workspace switcher + family ticks, What's next card,
                           section tabs, Make (each output's own settings panel as a popover; also in the 3D view's
                           header)
    ui_setup.py ops_setup.py  task 0062: the Set-up window – a second window with a tab "Set-up": CNC mill and
                           mechanism one step at a time (`SETUPS`), the step kept in the project
    highlight.py           task 0062: what a lesson points with – a button, a folded section, a part (six looks behind
                           Preferences > Lesson highlight); nothing runs unless something is pointed at
                           ui_machining.py: 4 Motion > Milling (ops_machining.py)
    gcode.py               CNC machine (task 0026): X/Y/Z joints + spindle, tool, work zero (marker), bake of the
                           Run G-code program step (keys on move ends + along arcs), tool copies at M6, the
                           toolpath (Geometry Nodes tubes); ops_gcode.py; ui_gcode.py (4 Motion > CNC machine,
                           the step's settings in 6 Animation)
    rotary.py              rotary axes A/B/C (task 0066): which rotate joint is which axis, the turn back to A0 B0 C0
                           when the machine is worked out, Plain (angles only) or TCP (X/Y/Z follow the turning part:
                           centres K and directions u in machine mm), Check, the toolpath on the part; the two test
                           models' programs and set-up (test_4axis.step / test_5axis.step from tools/make_test_4axis.py,
                           make_test_5axis.py); panel 4 Motion > CNC machine > Rotary axes in ui_gcode.py
    toolchange.py          tool changes (task 0041): manual (change position, pause, the app-made gloved hand) or ATC
                           (pockets on parts, carousel joint turned the shortest way, stations worked out from the
                           pockets); pocket copies, the hand's keys, captions; core/toolchange.py plans each change
                           as timed phases (no Blender); panel 4 Motion > CNC machine > Tool changes
    doublearm.py           double-arm tool changer (task 0064): the arm's two joints and the pots' tip joints made by
                           the app (tagged ``fr_atc``, never an axis or the spindle), Check, the bake (a tool copy per
                           holder: spindle, arm, pot; hand-overs worked out from the joints' frames with
                           ``world_at``); random pockets and Tn pre-indexing are planned in core/toolchange.py +
                           core/gcode.py Schedule; ops_doublearm.py; the shared set-up of the test model
                           (``set_up_test_model``, test_atc.step from tools/make_test_atc.py)
    decals.py              logos, text and stickers on parts (task 0024): settings on the part's mesh (every copy)
                           or object (one copy), a decal object per copy (child of the part, hidden with it by
                           MAX drivers), packed pictures, model update + templates; ops_decals.py, ui_decals.py
    moving_water_gpu.py    task 0862a: the graphics card's twin of core/moving_water.py – ``CardPatch`` (Blender's own compute
                           shaders, no CUDA), ``patch_class()`` = the card's or the processor's; any fault on the card goes
                           on with the processor from where the water stood (``trouble`` says why); not tried on a real card
    liquid.py ops_liquid.py  coolant liquid on the machine (task 0346, solver core/liquid.py): two charts made by rays –
                           "table" riding with the workpiece's mover (riding parts + the cut block, the block's top read
                           again from the milling timeline where the tools went, ``_Cut``; changes kept in ``Beds``) and
                           "tray" of the still parts (``COOLANT DRAIN``'s hole = orifice cells); pours at the tool while
                           flood flows, the spinning tool; ``steps`` = the bake as a generator (modal job with Cancel in
                           ops_liquid.py, ``bake_now`` in the background / queue via ``machining.prepare``); cache
                           ``<project>_liquid/<scene>.frliquid`` + ``.beds.npz`` keyed by ``fingerprint`` (parts' places on
                           their movers, never the frame's); drawing ``show`` (sheets + drops, own frame_change_pre
                           handler), material with a Cycles and an EEVEE output (``liquid_eevee``); ``set_up_test_model``
                           = tests, PC check, tour set "liquid". Task 0347: the charts come from the chain of movers
                           (``machining.sample`` stores ``fr_chain`` / ``fr_chain_m``; ``_levels`` = the workpiece's mover up
                           to the first that only slides): a top-down chart per level ("table", "carrier 1" …), and on a
                           4th axis (the workpiece turning about a lying line, ``_bar_axis``) four charts round the bar
                           ("bar 1" … "bar 4", ``_bar_charts``, rays in each chart's own frame, ``Plan.C``); every chart's
                           sheet follows its object (``Beds.place`` / ``follow``); ``set_up_test_rotary`` = the 4th axis /
                           trunnion test set-up (tour sets "liquid4", "liquid5", Heavy ``heavy.liquid4``).
                           liquid_lab.py + core/liquid_lab.py (task 0347): 0251's six stand-alone checks as rigs with their
                           own bakes and frame handler (tour set "liquid_lab"; ``tests/liquid_scenes.py`` uses them)
    video_lift.py          task 0613d: each crane's share over the video of a multi-crane lift – the slider's % per frame from
                           the keys Build wrote on its joint, the rows from the lift's table (made again in the queue's
                           Blender); ``track`` (MP4), ``now`` (camera view), ``add_strips``; the tick ``FRAnimation.fin_lift``
    callouts.py            labels pointing at parts (task 0025): point on a part, projected per frame, boxes placed;
                           ops_callouts.py, ui_callouts.py (5 Scene & Render > Labels, 6 Animation > Pictures, Music);
                           the strips for labels, picture cards and music are made in video.py
    files.py               open a file / show it in Explorer
    updates.py             in-app updates: start-up check, "Update available" panel, Update now, template refresh
    clash.py               clash check (task 0065): reads every part's place per frame (and G-code corners), groups
                           rigid bodies, checks pairs that move against each other (boxes, then BVH: depth = deepest
                           surface point inside the other, long faces split), between frames where a pair moves fast;
                           rows + markers + fingerprint of the built keys in scene.fresing.clash; red overlay (gpu draw
                           handler); HOOKS for later tasks (hoses); ops_clash.py, ui_clash.py (6 Animation > Clash
                           check). Task 0092: parts that turn in place and are round (rollers, sheaves, drums, a coil)
                           are held still on their carrier (`_hold_still`); a turning part that is not round (a spoked
                           sheave) and a part resting on it outside the room its features sweep are checked once per
                           turn (`_still_pairs`); big parts first look for a gap (box trees, `separation`). Task 0110: every
                           pair looks for a gap first (`_gap_worth`; small parts a few mm apart are tested instead), a
                           pair whose part turns against the other and is round where the other comes is left for the
                           rest of the turn (`_maybe_window`, `_pair_spins`, `_near_points`), one that repeats after a
                           step of angle (a rim fence's posts) once that step was checked with no clash (`_period_done`);
                           a hit closes such a window (`_hit`)
    toolpath.py            the app makes the toolpath (task 0029): inputs from the milling set-up (block, finished part)
                           and the CNC machine (work zero), the program next to the project, its "Run G-code program"
                           step (tagged ``fr_toolpath``, replaced when made again), the result line, the test model's
                           set-up (``set_up_test_model``, test_toolpath.step from tools/make_test_toolpath.py);
                           ops_toolpath.py (Make toolpath: progress + Cancel); panel 4 Motion > Milling > Make a toolpath
                           in ui_machining.py
    auto_joints.py         task 0754: **Find joints…** – ``core/find_joints.py`` = rows, ticks, alternatives, what is there
    ops_auto_joints.py     already, arrow lines (no Blender); ``blender/auto_joints.py`` = the model read for the finder
    ui_auto_joints.py      (``core/auto_joints.find``, in a thread with Stop; a built animation is never taken off by looking),
                           arrows (draw handlers), ``make`` = joints / cylinders / mechanisms through their own create
                           functions in one undo step + a review run "app:find joints"; nothing is saved for the proposals;
                           task 0852j: ``way`` = how far each row goes (worked out in the same thread; Make sets it as limits),
                           ``loose`` = the parts that touch nothing
    free_way.py ops_free_way.py  task 0852j: **Find the limits** of a joint that exists: ``Reading`` (main thread: what rides on
                           the joint by its real parents, what gives way left out) → ``work`` (thread, no bpy) → ``apply``
    hover.py               hover highlight while picking an axis (task 0088): ``look`` = the work of one mouse move
                           (``scene.ray_cast`` + ``decals.through`` = ``cast``, the CAD face from ``fr_face_starts``,
                           ``joints.axis_from_hit``), ``start``/``on_event``/``prompt``/``pick``/``end`` for a click
                           picker's modal; two draw handlers (POST_VIEW face + axis, POST_PIXEL text), nothing in
                           bpy.data; used by ops_motion (Add joint / Set axis), ops_cylinders, ops_doublearm
    place_fetch.py         task 0863b: **the only file that fetches a real place** (map, heights, land cover) – ``question`` /
                           ``agree`` (nothing is sent before a yes), ``start`` → ``Job`` (a thread; ``cancel`` closes the connection),
                           ``_once`` = the one request, refuses an address outside ``place_store.SOURCES``; ``folder`` / ``kept`` /
                           ``missing_words`` / ``credits``; the scene's ``fr_real_place``; Save As takes the folder along. A new file that
                           reaches the network: ``tests/test_place_store.py`` ``MAY`` + a row in docs/COMPANY-USE.md; its test
                           server: tests/place_server.py
    vessel_sail.py         several vessels, each on its line (task 0839b; tasks/0839/SCENE-API.md): the list ``scene.fresing.vessel.ships``
                           (empty = vessel_motion's one vessel, untouched), who goes along (``assign``: given, else what she
                           carries), a rig per vessel – sines before Build, thinned keys after (``bake``, ``refine`` = far from the
                           camera only the waves drawn there) –, ``problems`` = what cannot follow, said before Build; ask
                           ``vessel_motion.rig_of(ob)`` which rig moves an object, never ``rig("pivot")`` alone
    vessel_motion.py       vessel motion at sea (task 0085): a rig of empties ("FR Vessel", "FR Vessel pivot") whose
                           channels are a driver giving the time in seconds + built-in sine modifiers (no Python, any
                           fps); model roots, deck objects and props get a Child Of "FR vessel motion" (set_inverse_pending
                           off!); "Still"/"Level" parts a Child Of on the inverse rig; ``at_rest`` mutes it all while the
                           surroundings or a model update measure world places; ops_vessel_motion.py, ui_vessel_motion.py
                           (5 Scene & Render > Vessel motion); the swell goes into the sea only while it is on
    floaters.py            things that float (task 0840b): ``scene.fresing.floating`` (``FRFloater``); per thing a rig – an empty at
    float_wet.py           its centre of gravity (live: lying on the water; Build: ``core.floaters.Sim``, keyed thinned) and a
    float_example.py       constraint "FR float" on the thing, so its own place, joints and steps stay; let go = the constraint
                           comes on; a live update writes places only (``sync`` makes and clears up, from a button or
                           Build); float_wet.py = foam ring + wet band (looked through by hover / pattern rays, none above 20
                           things); float_example.py = the set-up tour, PC check and tests share (test_float.step)
    flex.py                hoses, cables and drag chains that follow the motion (task 0058): the hose part itself gets
                           a Geometry Nodes modifier "FR flex" that draws a tube in its place, each CAD chain link one
                           that moves its own geometry (so looks, visibility and selection stay the part's); all shapes
                           live in one hidden mesh "FR flex shapes" (frames x points, world coordinates; the modifiers
                           pick the frame's slice with Scene Time -> Sample Index). Live: a depsgraph handler solves when
                           an end moved (one frame); Build animation reads the ends at every frame and solves them all at
                           once (``bake``; nothing runs in Python while playing or rendering; the pass through the
                           frames, ``read_places``, is shared with the cables and works out only what the places read
                           depend on, task 0159). Ends sit on the parts
                           they touch in the CAD pose; flex parts are left out of the clash check (clash.HOOKS);
                           ``set_up_test_hoses`` / ``set_up_test_chains`` (test_flex_*.step from tools/make_test_flex.py);
                           ops_flex.py, ui_flex.py (4 Motion > Hoses and drag chains)
    paths.py               cables and paths (task 0078): a cable item = its CAD part + a slide joint whose value is the
                           metres paid out ("Cable <name>", moves nothing) + the contacts in order (SHEAVE / ROLLER /
                           CHUTE / BEND, each with a carrier whose coordinates hold its axis). The cable part gets a
                           Geometry Nodes modifier "FR cable" that draws a tube through the points of its own hidden mesh
                           "FR cable shapes <name>" (in the cable part's coordinates; a still tree without Scene Time, a
                           moving one that picks the frame's slice); rollers and sheaves follow the cable joint (own
                           joints kept, app-made ones tagged ``fr_cable``); live handler, ``bake`` at Build after
                           ``flex.bake``; the look's group ("Power cables" / "Wire ropes"); ``set_up_test_model``
                           (test_paths_a.step from tools/make_test_paths.py); ops_paths.py, ui_paths.py
                           (4 Motion > Cables and paths)
    cable_looks.py         the two cable looks (materials ``cable_power``, ``wire_rope``; hook in
                           ``materials.build_nodes``): shader nodes that read the tube's point attribute ``fr_cable``
                           = (cos φ, sin φ, length along the cable) and the object's ``fr_cable_pay`` (metres paid out
                           + 2.0, a simple-expression driver on the cable joint) and ``fr_cable_look``; ``pattern`` =
                           the same formula in plain Python for the tests
    winch.py ops_winch.py  task 0845b: which parts turn with a drum – ``look`` = the round parts on the clicked part's axis
                           that touch (sure / unsure with a guess / still, by shape, place and name), ``take`` = they go on ONE
                           joint (the drum's own is kept, the cable's gives way), ``Undo``; the window "What turns with the
                           drum?" (``fresing.drum_turns``, asked from a timer); ``say_old`` = an older Build's split winch said
                           once; ``spool.add`` puts everything back when it fails (``spool._Before``); test_winch.step from
                           tools/make_test_winch.py
    spool.py               drums and carousels (task 0080): a cable of paths.py starts on a spool (``a_kind`` SPOOL); the
                           spool's joint and its layer followers (level wind ACROSS, loading arm ARM, guide swivel ALONG)
                           follow the cable joint "by table" (``joints.set_table``); the rope on it is an object of its
                           own ("FR spool <name>", child of the clicked part) whose Geometry Nodes trim the wound path by
                           driven lengths, the full layers below one solid scaled by a step table; ``starts`` gives
                           paths.py the leave point per moment (live slots: the spool's motion empty, the cable joint's
                           arrow and motion); the CAD coil hidden by an empty modifier; ``set_up_test_model``
                           (test_spool.step from tools/make_test_spool.py); ops_spool.py, ui_spool.py (4 Motion > Drums
                           and carousels)
    flex_avoid.py          hoses that avoid other parts (task 0298): which parts (shown, near, not its fittings), their
                           meshes as bodies for core/flex_avoid.py (BVH + clash.Mesh's inside test); flex_route.py = via
                           points (clips with ``via`` on, carried between the two end parts by a share of the screw);
                           ops_route.py = Shape the route (modal: drag dots, click the line, X); flex.clash_rows =
                           clash.ROW_HOOKS ("Check hoses": every hose since task 0529 – the check's own motion picks
                           the parts near it, its end parts left out, `flex.clash_skip`); core/flex_avoid.py = the field
                           (boxes, balls, any body), core/flex.py ``avoid=`` = a contact penalty on the fine level
    tracks.py              tracks and belts (task 0079): wheels clicked, one link (its copies by name), pads/plates
                           riding on the nearest link; per track a hidden table "FR track loop <name>" (the loop every
                           2 mm, carrier coordinates = the first wheel's joint arrow) and a run object "FR track run
                           <name>" (one point per part: phase ``fr_c0``, local matrix ``fr_local``; its Geometry Nodes
                           work out every part's world matrix ``fr_m`` at once from ONE simple-expression driver on the
                           speed joint); each part a modifier "FR track" (10 nodes) that moves its own geometry to its
                           ``fr_m``; wheels' joints coupled one tooth per link; default speed = the nearest cable;
                           ``set_up_test_model`` (test_tracks.step from tools/make_test_tracks.py); ops_tracks.py
                           (Add track: wheels, Enter, a link, pads, Enter), ui_tracks.py (4 Motion > Tracks and belts)
    review_marks.py ui_review.py ops_review.py  task 0779: **Review** (left panel) – the motions' list, the card over the
                           3D view (core/review_bar.py = where its pieces lie, what a click hits, typed values; tested without
                           Blender), test move (``Move``: puts the pose back, also before a save / undo / load), a try from the
                           card (review_try), marks that fall with their reason (never while a try is open), Check all as a
                           job. ``S`` = this session only; nothing is saved in the project, marks lie in the review folder. A
                           card button that changes the project runs through ``ops_review.later`` (its own undo step); the
                           Client view: list, card and test move only
    helper.py review_proposals.py  task 0780: the helper's tools (core/helper_tools.py, 0774) on the open project –
                           ``helper.session(scene, run)`` + ``helper.call(ses, tool, args)`` is the ONE door (0781's link uses it;
                           lock and AI level read at every call, faults said in words). A changing tool writes nothing: ``Sink.propose``
                           makes ONE card per call (its records in 0776's store with ``before`` / ``parts`` / checks), a refusal of
                           the app (``_not_movable``) comes before the card. ``accept`` = the card whole or not at all, one undo
                           step, values read back; the scene stamp ``fr_rv_accepted`` lets undo / redo move the card along; a value
                           changed meanwhile is said, not written; ``example`` = three cards for the tour, PC check and pictures.
                           The list "Proposed" is in ui_review.py, the card's layout ``core/review_bar.proposal_layout``. A new
                           field a tool may change = ``target`` / ``read`` / ``words`` / ``_set`` there
    bodies.py ops_bodies.py  task 0760: Split into its bodies / One part again – the choice on the model root's import
                           settings (``split``, ``split_names``), applied by a model update on the same cache
                           (``reimport.update_model``: ``_split_pairs`` pairs the part with its new sub-assembly);
                           ``carry_over`` moves painted faces, decals and labels to the body they sit on (or back),
                           ``losses`` = what cannot come along, named in the window before OK; test model
                           test_bodies_a/_b.step from tools/make_test_bodies.py
    shot_proposals.py      task 0784: Propose three shots under the camera list – ``Reading`` (parts, paint, use, the whole
                           motion: ``motion_points``), ``propose`` / ``replace``, Three others / More / Less, the light row;
                           what is a proposal is session memory only (``MADE``), the taste is the user's
                           (``<config>/fresing_taste.json``); nothing new is stored in the project but cameras
                           Task 0852e: each shot has a purpose (``Shot.purpose``); the close one is judged with the machine open (``Motion``
                           = the moments of the film, ``_closest``); ``to_film`` = Use these in the film (``shot_rules.cuts``)
    drive.py drive_view.py drive_dots.py ops_drive.py ui_drive.py  task 0846c: things that go along a path over the ground
                           (``scene.fresing.drives``; 4 Motion > Drive along a path; the step kind ``steps/drive.py``): ``drive.py`` =
                           the thing (its feet's middle follows the path), the ground walked along the way (``Underfoot``), the
                           plan → a key per frame at Build, its own place kept in ``FRDrive.home`` for Stop, hooks for kinds of
                           vehicles; ``drive_view.py`` = lines and dots in the view with no button first, for ANY lane (a
                           ``Source``: hover, press-drag, wheel, X, right click, one undo step per edit); ``drive_dots.py`` = the
                           drives' ``Source``. Hand-over note tasks/0846/APP-API.md
    ground_drag.py ops_ground_drag.py  task 0797: Drag over the ground – ``what_moves`` (the top of what is selected; a locked
                           part offers its machine), ``Ground`` = everything shown it can stand on (terrain heights + one BVH
                           per mesh, only what the drag passes), ``Drag`` (``put`` = one mouse step, nothing written before
                           ``release``, which goes through ``place.move``), the choice + what it stands on per thing in ONE
                           property ``fr_ground`` (JSON), ``changed`` / ``stand_again``; ops: the press-and-drag (CLICK_DRAG
                           in the select tools' keymaps; passes on what is not its own), ``Hold`` = the plain Python state the
                           drawing reads (Blender frees an operator by itself), ``set_up_test`` = tour + PC check
    anim_bars.py           the steps on the time line (task 0480d Moves; task 0856c States = keys): core/anim_bars.py places, hits and
    ops_anim_bars.py       previews them, ``anim_bars`` draws, ``ops_anim_bars`` has the mouse (``KeyDrag`` writes once, at the release);
    name_sheet.py          the ghost bar for a drag from elsewhere: tasks/0856/BARS-API.md; ``name_sheet`` = many names in one draw call
                           (``blf.draw`` costs 0.14 ms a name without a graphics card)
    parts.py               task 0859a: a library part in the scene = a model root with its choices only (``fr_part``: kind, version,
                           settings): ``make / change / attach / let_go / turn / to_step``; a resize writes the SAME mesh under a new name
                           (a new mesh = 1.6 s at 25k parts): keep per-mesh results under ``build.mesh_id(me)``, never ``session_uid``
                           alone; fixed to a machine = the constraint ``build.HOLD``: walk up with ``build.above(ob)``, not ``ob.parent``
    parts_drives.py        task 0859f: parts put on each other's shafts – ``put`` (placed key on key by the kinds' ``ports(s)``, sized, held, coupled),
                           ``run`` / ``stop`` a chain or toothed belt (``tracks.add``), ``cylinder`` (-> cylinders.py), ``change`` in place of
                           ``parts.change``; core/parts: drives, bearings, hydraulics, chains.py (links on ``core/tracks.Loop``, the centre
                           distance from a whole number of links); tasks/0859/DRIVES-API.md
    same_setup.py          task 0769: Use this set-up on… – ``find`` = the sub-assemblies the same as one (shapes by mesh
                           points / faces / size to 0.1 mm, places by the CAD matrices; the odd one named), ``apply`` =
                           the source's joints, cylinders, mechanisms, way covers, hoses, cables + drums onto each, placed
                           by T = target @ source⁻¹ (a follower of a joint outside keeps its leader, its ratio's sign
                           turned when its axis points back); the window ``fresing.use_setup_on`` in ops_copy.py;
                           test model test_same_parts.step from tools/make_test_same_parts.py (``set_up_test_model``)
    swing.py               loads that swing on the hook (task 0803a): ``FRJoint.swing`` / ``swing_top`` on a hoist joint; Build
                           writes keys on ONE object, the hoist joint's frame (its delta rotation + location; the joint, its
                           value and its limits stay as they are), after the parts' keys and before the camera, hoses and
                           cables; where the rope hangs from comes from the joints' keys (``_from_keys``), or from a pass
                           through the frames when a ship, a mechanism or a cylinder moves the crane; ``straight`` = the
                           loads hang straight for a moment (the 3D page's sliders)
    key_states.py          task 0856a: ``drop(scene, anim, thing, t)``, ``move``, ``remove``, their previews, ``keys`` = the bars –
                           ordinary steps, nothing new saved, no undo step of its own (the button's); a kind says what it is
                           with ``steps.OnTimeLine``
    sequence.py            Assembly sequence step (task 0100): the parts of a subassembly (hoses, chain links left
                           out; parts a joint puts on another part ride along), their places at the step's start
                           (``_WorldAt`` sets the earlier steps' joints and moves for a moment), keys as Go to pose writes
                           them, hide/fade, a trail line per part (``FRTrail.seq_owner``), rays for a blocked way
                           (``Rays``), the Preview slider; settings ``FRAnimBlock.seq_*``, the box in ui_motion.py
    marine_looks.py        the marine looks (task 0116): ``paint_marine_growth`` (growth below the waterline, splash zone
                           with rust streaks above it) and ``paint_marine_streaks``; the waterline is the scene property
                           ``fr_waterline_z`` (world z, m; ``sync`` copies the surroundings' sea into it; none = 0), read
                           by an Attribute node: no driver; ``growth``/``splash`` = the band in plain Python for the tests
    props_scale.py         props for scale in detail (task 0155): one mesh per prop holding both levels (face attribute
                           ``fr_lod`` 1/2), the Geometry Nodes modifier "FR prop detail" keeps one by the distance to the
                           active camera or the scene's ``props_detail``; a person's ``Object.fresing_person`` settings
                           rebuild its mesh in place (task 0350a: no load-time upgrade of older projects' props);
                           ``line_up`` / ``check_line_up`` shared by the tour stop "props" and the PC check's scene.props
    usage.py ops_usage.py ui_usage.py  task 0181: counting (``panels.install`` wraps every ``fresing.*`` operator's
                           invoke/execute via ``usage.wrap``; the panel a click came from is ``context.fr_panel``, set
                           by ``panels`` with ``context_string_set``), the session at start, personal hides handed to
                           ``workspaces.PERSONAL`` (on top of every workspace but Full access, never what the project
                           uses), the favourites bar + declutter question (``FRESING_PT_favourites`` under Workspace),
                           My usage (Fresing menu, Help menu), profile export / import. Not counted: background runs,
                           FRESING_NO_USAGE, simulated events unless FRESING_USAGE_TEST
    about.py ext_sync.py   task 0206: About Fresing Render (Fresing + Help menu; version, © Fresing, GPL, buttons Licence /
                           Third-party licences / Using it in a company / Licence texts folder – a copy with the ending
                           .txt is opened, Windows has no program for `LICENSE` or `.md`; works offline; core/about.py
                           finds the files); ext_sync.py = Blender's own extension repositories do not sync at start (the
                           installer sets it, an older install gets it ONCE at its first start – `fresing_ext_sync.json`
                           remembers it, a user who turns it on again keeps it)
    learning.py ops_learning.py  task 0208: learn as you go – the declutter question also teaches (guide, test tour, "Add to
                           my learning list"), My learning list (Fresing menu), a right-click "Add to my learning list"
                           on any button of a function (``UI_MT_button_context_menu``), What's new adds the new
                           functions, one "Next to learn" line a session on the What's next card; the use days are
                           counted in ``usage.record``
    ui_left.py ops_make.py  task 0260: two panels – the **left panel** is the 3D view's toolbar region (TOOLS): Live
                           preview + Build & play (also in the folded strip), update notice, Workspace, Learning hub
                           (View | Show me | Build it yourself, `hub_state`, `fresing.hub_mode`), its stops, Lesson,
                           Favourites, What's next (panels with `LeftPanel`; `panels.LEFT`, `panels.side_window`); its
                           width is written into Blender's stored region width (`sizex_address`, found and checked by its
                           neighbours; `set_width`, `ensure` at every load); Blender's tool buttons are swapped out by
                           `quiet._no_tools` outside Full access. The right panel keeps Make (one row of icons or the
                           list, `prefs.make_open`), the tabs, Set-up window…, 1 … 8. ops_make.py = an **output window**
                           per Make output (`fresing.make_window`, made by `ops_setup.open_window(mark="fr_output")`, tab
                           "Make"); `winplace.py` (Windows, ctypes) brings it to the front and puts it where it was
    locations.py ops_locations.py ui_locations.py  task 0272: the user's folders per kind, set-ups (copied / linked,
                           updated by id), export places in ``<config>/fresing_locations.json`` (+ ``fresing_setups/``);
                           the readers ask ``folders/paths/items/save_choices`` (rule sets, workspaces, decals, brand
                           kits, lifting, templates, HDRI, STEP) and every output ``render.default_output_dir(scene)``;
                           Settings > Locations / Exports, Save to, the .frsetup file handler, STEP folders in Import's
                           file browser. ``library_path`` is read only once, by the migration
    ops_settings.py ui_settings.py  task 0271: **Fresing Settings** – one window (made like an output window, screen mark
                           ``fr_settings``; the page in the copy's TOOLBAR region – no tab strip there –, made as wide as
                           the window with ``ui_left.fit_width``; side panel, header, overlays off; Blender's tool buttons
                           hidden there by a ``poll``, ``ops_settings.quiet_panels``) with tabs along
                           its top (``ui_settings.TABS``: General, Side panel, Lessons, Backups, Updates, My usage, About;
                           ``LATER`` = 0272/0273's pages); last tab in ``prefs.settings_tab``; the properties stay in
                           prefs.py (the Add-ons page only has Open Fresing Settings). ``FRESING_OT_presence`` in the
                           add-on keymap "Window" (mouse move / click / wheel, PASS_THROUGH) is the usage tracker's only
                           sign of the user besides clicks and panel openings (``usage.presence``)
    quick_look.py          task 0852c: Quick look = ``Job.steps`` (one picture a step, run by ``fresing.make_quick_look``'s modal):
                           drawn with ``GPUOffScreen.draw_view3d`` into one buffer kept for the job; the look (Solid without a
                           graphics card, `window_kind`), progress, the Solid offer; words + pace in core/quick_look.py;
                           `make` = in one go (tour, PC check: ``background=True`` after ``gpu.init()``)
    last_picture.py        task 0822: what became of the last picture, per scene, in memory (Ctrl+Z does not take it back):
                           saved / not saved and why / stopped – the picture window's header, the line under Render image,
                           Save picture… (`fresing.save_picture`) and Show in folder read it; `<config>/fresing_pictures.log`;
                           the save itself: `ops_main._poll`, started again by `tend` (a draw) or `look_after` (mouse, keys)
    ops_render_view.py     task 0308: **Render this view** (`fresing.render_view`, under Make and in the header's Make
                           list): a temporary camera at the main 3D view's eye, as wide as the view (core/view_camera.py:
                           the angle read from `RegionView3D.window_matrix`, the Picture's shape fitted round the view),
                           Render image's work (`ops_main.RenderStill`, a mixin: subclassing a registered operator class
                           broke the base's registration), then the camera deleted and the scene's put back – after the
                           render, a cancel, an error; camera view renders that camera; `stand_in` = a view's matrices
                           from a camera (PC check, tests). make_icons.py + core/make_icons.py: Make's large icons, drawn
                           as triangles (geometry icons, `bpy.app.icons.new_triangles`); ops_make.py: the outputs strip
    lead_motions.py ops_lead_motions.py ui_lead_motions.py  task 0309: **lead motions** – ``scene.fresing.lead_motions``
                           (``FRLeadMotion``: rows, ``position`` = the slider, its update sets the rows' joints through
                           ``joints.set_value``; mechanisms / hoses / cables follow by their own live handlers, in the
                           background ``apply`` refreshes them), "moved by …" (``status``, ``lead_last``), from two poses /
                           Record / a picked joint, stages, the Lead motion step (``bake_step``: a key per frame, the
                           slider's own values); the top bar's **Lead motions ▾** is a popover (``TOPBAR_PT_fresing_lead``)
                           drawn by ``ui_topbar`` after the Fresing menu – every workspace, the Client view (▶, Back to
                           start, Keep open: ``fr_client_view`` on their classes); the editor and Keep open are function windows
    compat.py              task 0352: the format stamp on every save (`save_pre`, first), the upgrade chain on load
                           (`load_post`, FIRST – put back in front at every `load_pre`), a project from a newer app look-only
                           (`blocked()`: the app's Save, backups, the queue and a model update ask it; Blender's own save
                           of the newer file keeps it aside as "<name> (Fresing Render 0.2.X).blend"), `summary` /
                           `picture` for the test projects (tools/make_compat_project.py, tests/data/compat/)
    form_window.py         task 0282: **function windows** – a function's form (Make a crane, Save as my own workspace,
                           the PC check …) in a window of its own instead of a dialog: ``invoke`` ends in
                           ``form_window.open(self, context, width=, height=, title=, confirm=)`` (``confirm=None``: only
                           Close). The values are a property group made from the operator's own properties on the window
                           manager (``make_group``), its ``draw`` draws them (``_Self`` / ``_Layout`` hand Blender the
                           group), Make = ``fresing.form_ok`` runs ``execute`` in the main window with its undo step
                           (refused / failed: the window stays and says why); the window is 0271's kind (mark ``fr_form`` =
                           the operator id, ``ops_setup.PAGE_MARKS``); size + place in the settings file
                           (``prefs.window_places``, ``ops_make.remember`` / ``kept_size``); Esc / Return over it;
                           another project closes them. ``WINDOWS`` / ``POPUPS`` = the inventory, built at register from
                           each operator's ``fr_form`` (task 0585c; ``tests/test_form_window.py``)
    areas.py page_fit.py   task 0821: ``areas`` = the ONE place that splits and closes areas (never while a panel in them may
                           slide: Blender stops; ``set_regions`` = the ONE way to switch a side region or header; ``split_off`` a piece for a window, ``close`` / ``close_all`` rest first);
                           ``page_fit`` = every app window's page (and the lead motions' strip) follows a resize; checked with
                           ``tools/panel_slides.py`` (reads Blender 5.2.3's memory: slides that point at a panel that is gone)
    app_layout.py          task 0563: the app's own Blender started without its layout (Blender's Restart): Open Fresing Render;
                           task 0821: right after a crash it does so by itself, once per crash (``<config>/fresing_crash_start.json``)
    editors.py             task 0221: Blender's right-hand column (Outliner + Properties next to the main 3D view) closed on
                           every load the app tidies, Fresing > Show / Hide Blender's editors, the choice in
                           `<config>/fresing_layout.json` (default hidden; always hidden in the Client view: `lock.apply`
                           asks `editors.request`), Region Overlap off once (the solid side panel); screens are changed
                           only from a timer and nothing sets a 3D view's settings until it was drawn (`settled()`)
    quiet.py               task 0241: a quiet window outside Full access – the 3D view header (View, gizmos, overlays,
                           X-ray, shading + Make; Blender's own in any mode but Object Mode), no tool header row (from a
                           timer after `editors.settled`), the top bar's right part without Scene / View Layer, the splash
                           with Fresing's lines, File > New / Ctrl+N = New project; switched by `lock.blender_ui`; only
                           Blender's own entry of a class's `draw._draw_funcs` is swapped (`swap`), so appended items stay;
                           Fresing > Show all of Blender / Back to the Fresing window (`fresing.blender_all`, scene["fr_ws_before_all"]); task 0332: Edit / F4 menus without Rename and Preferences, a render's image-editor header in the app's words, no
                           redo panel, the main window back on the app's Blender workspace (`LOUD_WS`, "Layout") when it
                           turns quiet; ops_settings.quiet_main hides Blender's side-panel tabs in the main view
    context_menu.py        task 0253: the right-click menu in the 3D view outside Full access – ``fresing.view_menu`` (right
                           mouse / Menu key, lock.APP_KEYS) picks the part under the mouse (``HIT``), selects it as a left
                           click would and opens Blender's object menu with its own draw swapped (``quiet.swap``) for
                           ``_draw``: Zoom to it, Show in 2 Structure, Hide, Show only this, Show all, Add a label here,
                           Add joint here… (``fresing.ctx_*``); Client view: viewing entries only, hides in the view only
                           (``CV_HIDE``, shown again when the lock goes off)
    welcome.py ui_topbar.py  task 0199: the welcome of a new user and What's new after an update (the start file
                           `<config>/fresing_start.json`, logic in core/start.py; in Blender's splash, else a window
                           once the project is open; never with FRESING_NO_WELCOME or simulated events) and the
                           "Fresing" menu after Help (appended to TOPBAR_MT_editor_menus, which lock.py's drawing calls too)
    lesson.py lessons/     lessons (task 0230): Show me / Build it yourself on a learning set – a lesson = steps (function
                           id, texts, parts, ``do`` = the button's own call, ``done`` = a check on the scene, ``show``);
                           where it is = the first step not done (undo, Back, reopen land right); points through
                           highlight.py, a card beside the parts (``place_card``), a timer only while a lesson runs;
                           ``run`` = View's recipe (the crane hub's and the mill set's builds run it first); one module
                           per lesson in lessons/ (crane.py, mill.py); ui_lesson.py = the Lesson panel; the Learn window
                           (Fresing > Learn…, View / Show me / Build it yourself per set) in ops_learning.py
    tour.py                test tour (task 0059): the framework – `Stop`, `stop(...)`, `@tour_set`, the build, Go
    tour_sets/             (`apply`), OK / Problem results (JSON next to the tour), helpers several sets share; task
                           0585d3: each set (one small project per test model) in `tour_sets/<set>.py` with its build,
                           its stops and the helpers only it uses, `order=` = the place in the tour (read without
                           Blender by `core/tour_files.py`); ops_tour.py (Help > Make / Open test tour project, Go, marks, Copy results);
                           ui_tour.py (the Test tour panel, only in a tour project, on top of the Fresing tab)
    chain_make.py          task 0868b: **Make a track / Make a digging chain** – a ``FRTrack`` with ``make.on``: ONE object whose
                           Geometry Nodes put the links on the loop from two numbers (metres run, the boom's slide joint:
                           simple-expression drivers), no Python per frame; the settings draw it anew (``rebuild``; refused =
                           as it was + ``make.problem``), ``read_again`` / ``refresh`` when the wheels' joints changed, the
                           block it stands for hidden by an empty modifier, ``off_formula`` = drawn against core, ``hull_of``
                           (tasks/0861/CHAIN-HULLS.md); ``set_up_test_model`` (test_chains.step from tools/make_test_chains.py)
    web3d.py               web 3D model (task 0099): the visible parts -> one .glb; each Principled input that is fed
                           by nodes is baked once per node signature as a 0.2 m tile (one bake object, one atlas; a
                           48 px look first drops inputs that are one number), decals on their own UVs; the bake scene
                           is a COPY of a Cycles scene (switching an engine froze the real app); ops_web3d.py (Export…,
                           progress, Cancel), ui_web3d.py (5 Scene & Render > Web 3D model); viewer: fresing_render/web/
                           (model-viewer 4.4.0, Apache-2.0); site: "Turn it yourself" -> model/index.html.
                           **The app's own objects on the page (task 0735):** a module says ``WEB_PARTS = web_objects`` (``fn(scene)``
                           -> its mesh objects; hidden ones are dropped by ``web3d.objects``) and, for what cannot go along,
                           ``WEB_LEFT = web_left_out`` (-> texts for the line under Export…) – found by name, no list to edit;
                           a mesh with two levels of detail (``fr_lod``) goes along as one level (``web3d_drawn.one_level``)
                           web3d_size.py (task 0737, with core/web3d_size.py): a look that repeats at a **size of its own** – a
                           picture material (``fr_texture``), the workshop's looks – is baked over that size: ``find`` (which looks),
                           ``bake`` (one look, laid as it lies in the hall), ``corner_uv``; core = ``workshop_rule`` (a new
                           workshop recipe adds its line there, else it is a 20 cm square), ``plan`` (repeat or once, px per
                           metre), ``Tile.transform`` = its KHR_texture_transform; tests/web3d_look.py = what the page shows at a spot
                           web3d_film.py (task 0252): the **Film** – the built Animation camera read in `Job._motion`'s
                           pass through the frames (place, turn, fov from `calc_matrix_camera`), the video's cuts, and
                           with the export's tick boxes its captions, labels (point in its part's glTF node) and title /
                           end card -> the page's `ST.films[0]`; core/web3d_film.py = pose in three's world, thinning
                           between cuts, delta-int JSON, `sample` = what fr_page.js plays; the Film button and the
                           overlays in fr_player.js; `set_up_test` (crane: ride, path, cut, aim) for tests + PC check
                           **the project's own ocean type on the page (task 0407)**: core/web3d_sea.py = its numbers
                           (`block`: 64 rows with their own periods, crest push, white caps, colours) and the short waves'
                           loop (`detail`); its twin web/fr_sea.js (change both) draws them; fr_page.js lines marked
                           `// [sea]` go only into a page that has `sea.rows` – such a page is format 2, any other stays
                           byte for byte
                           web3d_doors.py (task 0736): the **workshop on the page** (its parts = `maker_workshop.WEB_PARTS`) – a roller
                           curtain, a sectional's panels and an overhead crane's hoist rope are ONE mesh each that the page bends
                           itself (`_FR_DOOR` per point; formula in core/web3d_doors.py, its twin web/fr_doors.js – change both);
                           fr_page.js lines marked `// [hall]` / `// [bent]` go only into a page that needs them
                           (`web3d_env.page_script`), so any other page stays byte for byte; `page` / `worst` = the check of tour + PC check
                           web3d_ride.py (task 0866a): **what the page moves with the ship** – the one rule at its top: a thing, and every
                           point of a wire, cable, hose or chain, goes with what carries it in the app (``carried``, ``added``; never asked
                           from its kind); one between two that move apart takes its shares along (``rw``); core/web3d_ride.py = the
                           sums without Blender, its twin web/fr_ride.js (change both); fr_page.js lines marked `// [ride]` go only into a
                           page with ``st["ride"]``; tests/ride_page.py = where the page has a line, against the app
                           web3d_rope.py (task 0613c): the **hoist rope** – "FR rope <crane>"'s line split by its vertex groups
                           (drum / head / block), each point in the coordinates of a page node that rides on the same joint (`_best`;
                           none shown = left out, the result says so) -> `ST.ropes`; core/web3d_rope.py = the entry + `points`, the
                           twin of fr_page.js `updateRope` (the tube is drawn again after every `leadPose`, also in the Film)
    demo.py                task 0228: **demo kits** – `build_project(kit=…)` sets the app's own stages aside and runs only
                           the kit's maker (stage `kit_model`, `core/demo_kit_run.py`) and the stages its module registers;
                           `core/demo_kits.py` checks / unpacks / lists kit zips (kit.json), the app is `fresing_app` inside
                           a kit; Help > Make demo project…'s list + Add a demo kit… / Remove in ops_demo.py; `PUBLIC`
                           (the app's own demo in the list); test kit tests/data/demo_kit_test (zip in fresing_render/data)
                           task 0769: a kit's stage `demo.queue_films` puts its film in the project's queue; the build
                           hands every waiting job to this PC's render queue (`queue.films_of` -> `scene["fr_queue_films"]`,
                           `queue.hand_in` after Make and at open; `queue_store.hand_in`: once per job id, made again = the
                           old waiting film gives way)
    demo.py                demo project "Vessel in a wind park" (task 0077; task 0247: the ship alone – the cable-lay
                           equipment is a private demo kit): Help > Make demo project; a background Blender runs the
                           model maker, imports, makes the ship's 13 joints, the crane's hoist wire on its drum (the hook
                           follows the wire), sea + quay scenes, cameras and the animation "What it can do today" (~1 min)
                           as a list of named **stages** (``@stage``); demo_park.py = the park's stages (placed by the
                           route sheet's ``place``, left out of the clash check by ``clash.NO_CLASH``); ops_demo.py (Make,
                           Cancel = kill the build's program tree + delete the folder, Open)
  lifting_model/           the built-in cranes of the Lifting lane (task 0191), no Blender: classes.py (12 invented classes
                           AT-40…500 / CC-100…1600 / KB-20…200, their layout, joints and the hook's kinematics), charts.py
                           (SAMPLE charts), equipment.py (the equipment file), common.py + mobile.py, crawler.py, knuckle.py
                           (OpenCascade: the STEP), make.py; task 0807a: hooks.py (hooks, hook blocks, ball), details.py (the
                           shared kit: cab, ladder, winch, tyre, hoses, plates; near + light; tasks/0807/KIT-API.md), cogs.py
                           (the 12 classes' centres of gravity as fixed numbers), task 0807d: truck.py (the truck under the KB cranes, all from one
                           ``T``), knuckle_mass.py (the old plain solids, only to weigh a made KB crane: its charts stay), mobile_carrier.py + mobile_upper.py
                           (0807b), lattice.py (0807c: a lattice boom's pieces), gear a crane carries: stowed.py, extras.py, truck_gear.py, stored_gear.py;
                           step_small.py (0848: the ONE STEP writer of the cranes); the files in data/lifting/<class>/ (tools/make_lifting_cranes.py)
  demo_model/              the model maker of the demo (tasks 0076, 0153, 0166; task 0247: the bare ship), no Blender:
                           params.py (``ShipParams``, ``ParkParams``), route.py (shared route geometry: lines, arcs, rope
                           routes), geom.py shapes + scene tree + STEP writer (the library of every test model and
                           lifting_model/ too – keep it as it is), vessel.py (the ship with her deck crane, a plain deck),
                           deck.py (the quay), park.py + turbine*.py + substation.py + occ.py (the wind park and the cable
                           on its seabed), layout.py (files demo_vessel / demo_park / demo_quay.step, sheets
                           demo_route.json, demo_joints.json), make.py = the command line, run as its own program
  core/updates.py          versions, update listing (index.json), changelog.json, checked downloads (no Blender)
  update_helper.py         installs a downloaded update while Blender is closed, starts the app again
  queue_runner.py          runs queued renders inside a background Blender
  selftest.py              installation self-test (report on the Desktop)
  pccheck/                 PC check (task 0032): every main function tested on the owner's PC after an update;
                           checks.py = the shared helpers + test-model paths + the `line` decorator, loads `lines/<area>.py` (task 0585d1: the
                           lines, one file per area – app, importing, looks, lifting, scene, motion, milling, animation, web3d,
                           workspaces –, sorted by `order=`), core.py (no Blender: history, speed and
                           picture flags, text block, HTML report), runner.py, launcher.py (Start-menu shortcuts,
                           Help > Fresing Render PC check…, Cancel), ops.py (Heavy shortcuts, Cancel);
                           heavy.py (task 0033: the Heavy lines, sizes, peak memory) + heavy_scene.py (writes the big
                           invented machine at run time with OpenCascade; nothing of it is in the repository);
                           tour.py (task 0059: mode Tour = the automatic test tour, a picture per stop)
                           stress.py + stress_scene.py (task 0315: mode Stress on the invented ~11,000-part topside);
                           stress_ship.py (task 0659c: study 0465's invented work vessel, sizes tiny / 25k / 100k;
                           FRESING_PCCHECK_STRESS_MODEL=ship-25k | ship-100k, made once and kept in the import cache
                           folder's pccheck_models/ by the makers' hash, run key stress+ship-…; neutral names only)
  data/                    test models that ship with the extension (copies of tests/data, checked by a test)
  blender_manifest.toml    extension manifest (version, bundled wheels)
app_template/fresing_render/   app template: layout, units, switches the extension on
site/                      the landing page https://fresing-nl.github.io/CAD-render-animation/ (task 0047): index.html +
                           style.css (Fresing palette A, IBM Plex Sans + Mono in fonts/; task 0267: picture / video / 3D
                           model rows that scroll sideways from media.json, one inline script for their arrows; the page
                           how-it-works/index.html; tools.json = the header's tool switcher), brand/ (Fresing logos), media/ (pictures,
                           video, media.json: captions + credits), CREDITS.md; render_kit/ (the owner's Windows kit: "Make site
                           pictures.bat" + make_site_pictures.py + models.ini; task 0112: projects.py makes a model that moves
                           from its sheet projects/<model>.json – joints, cylinders, poses, the loop – with the app's own
                           functions; video = turntable | product | animation, weather per model, the expected time, start
                           later, one result zip site_pictures_<date>.zip; task 0268: a section with `jobs =` is a run
                           choice – a start-window row that makes only the stills / clips it names, e.g. [Redo 21 Nov] –,
                           a camera stored exactly (`camera_at`, `camera_turn`), `crop`, `names`, `views = none`). tools/build_site.py builds it into dist/site
                           (--take <zip or folder>: the kit's result in); .github/workflows/pages.yml publishes it (after
                           each release, on site-only pushes to main, by hand). The kit itself: .github/workflows/
                           site-kit.yml builds it (tools/make_site_projects.py --kit) and puts it on the DRAFT release
                           "site-kit" (on main when the kit or its makers change; by hand)
installer/                 Install.bat / Install-FresingRender.ps1 (Windows, no admin rights, portable Blender), Uninstall.bat /
                           Uninstall-FresingRender.ps1 (task 0265: also what Settings > Apps > Installed apps runs – the install
                           folder's Tools\ keeps a copy, started from %TEMP%; a byte copy ships in fresing_render/installer_files/,
                           `tests/test_installed_apps.py` says when they differ: change both; the per-user key is written by the
                           installer, by core/installed_apps.py at the app's start and by update_helper.py after Update now)
changes/                   task 0584c: the What's new text of tasks not yet landed, one `<task>.md` each (`# <title>`, then the
                           lines; README.md = the form); the merge train (`stamps.stamp`) turns it into the CHANGELOG section
tools/                     shared_lists.py (task 0792: the ONE list of the files every task writes again – ``LISTS``: written
                           again by a command, or merged row by row – and "nothing lost": ``expected_records`` / ``compare``,
                           ``Expected`` = one merge or a train's; used by merge_train.py, stamps.py --land, ci_precheck.py),
                           task_list.py (task 0853: `TASKS.md` read as tables of rows – ``merge``, ``lost``, ``landed`` = a
                           landed task's one row under Done with its version),
                           merge_train.py (task 0584a: the counts merge driver; task 0584d: the merge train – `--queue`,
                           `--step` run by .github/workflows/merge-train.yml with the GitHub App "Fresing merge train",
                           waiting list tasks/TRAIN.md; the way every task merges since task 0584e: `--queue`
                           after the report push, `--queued` for the lead; it watches main's own run (M2); task 0835j:
                           lost races tried again, stopped pieces, ``judge`` = the tasks' fault or main's),
                           stamps.py (task 0584c: `stamp` = what the train writes; `--land` = the same after a claim
                           (the claim path, the fallback) – merge main, write every version number,
                           `"next"` stamps, tour sets' `changed=`, changes/ → CHANGELOG, one commit + push; `--check`,
                           `--to-next`), build_release.py, release_tools.py (release job), release_folder.py (task 0790: one release's files into a folder for `-UpdateUrl`), test-model makers (task 0122: details from
                           model_details.py – chamfers, outlines, ISO bolts/screws/nuts – and machine_parts.py – rails,
                           guide blocks, servo motors, clamps; task 0249: rails/blocks in any direction, way-cover
                           sections, sliding doors, a BT40 holder – each part one solid; the test mill is a VMC since
                           task 0249: make_test_mill.py (+ _cabinet = in its enclosure, + toolpath), its Y way covers set
                           up by blender/waycover.set_up_test_mill), real-app tests,
                           screenshot tool, ci_*.py / ci_windows_install.ps1 (automatic tests; ci_precheck.py first
                           job, ci_groups.py + ci_times.json parallel groups),
                           ci_update_test.py + update_test_blender.py (in-app update), requirements-dev.txt;
                           make_site_web_models.py (task 0111): the landing page's moving 3D models (test mill tool
                           changes, Thor) exported with Soft light and put on the page by build_site.py --web-model;
                           make_site_projects.py + site_projects/ (task 0112): the site's moving models from their own
                           sources (cloned at pinned commits; the IEA 15 MW turbine of task 0116 from the owner's STEP on
                           the draft release site-kit: iea15_source.py reads + measures it in the turbine frame, iea15.py
                           converts it – tower | monopile, mirrored blades, joints from round faces, loop, decals,
                           cameras –, turbine_parts.py makes the invented parts, occ.py OCP helpers): thor.py reads Thor's FreeCAD Assembly4 files (a4.py) – the
                           joints from the attachment frames, checked by round faces on both sides of each hinge, the
                           gears coupled by their tooth counts; ceb.py splits the brick press's fused cylinders into
                           barrel and rod and fixes the source's faults; stepout.py writes the STEP with the moving bodies
                           as nested sub-assemblies; each model's sheet goes to site/render_kit/projects/
                           inventor/ (task 0104, not part of the app): draft Inventor iLogic rule + Fusion script that
                           write <assembly>.fresing.json (constraints, joints, places), README with the owner's steps,
                           prototype/ = the app side worked out and tried in Blender (motion_plan.py, try_in_blender.py)
tests/                     pytest suite (pure Python + Blender as a Python module)
.github/workflows/tests.yml  automatic tests on GitHub (section 5)
LICENSE, THIRD-PARTY-NOTICES.md, SECURITY.md, CONTRIBUTING.md, .github/ISSUE_TEMPLATE/   (task 0205: GPL-3.0-or-later; what
                           others made and under which licence; private reports; no outside code for now; issue forms)
fresing_render/licenses/   task 0206: LICENSE, THIRD-PARTY-NOTICES.md, COMPANY-USE.md (byte copies of the root / docs files –
                           `tests/test_about.py` says when they differ: change both) and third-party/ (the licence texts of the
                           libraries inside the OpenCascade wheel etc., SOURCES.txt says where each came from). Ship in the
                           extension zip (so an update brings them) and at the top of the Windows zip (`build_release.py`)
docs/                      README-install.txt (shipped to the owner), DEVELOPMENT.md, UPDATES.md (how updates work),
                           COMPANY-USE.md (task 0205: for a company's IT/legal reader – what reaches the network, one approved
                           version from a network folder, the licence in plain words; keep it true when the network use changes),
                           guide/ (task 0537b: the user guide's source – README.md = the notes for the chats and the tooltip
                           style guide; one file per chapter `NNN-<anchor>.md`, 4 Motion and 5 Scene & Render a folder of one
                           file per section; numbers in steps of 10, a new piece between its neighbours; pictures `img/…`
                           as seen from docs/), img/ (its pictures), SEARCH-WORDS.md, TOOLTIPS-TODO.md (tooltips still to do),
                           SURROUNDINGS.md (surroundings, props, free 360° photos and how to add them)
```

`docs/DEVELOPMENT.md` explains how an import works and has measured timings.

## 4. Setting up a fresh chat machine (Linux)

The chat machine is empty at the start. Python 3.13 is there; pip works; most other websites
are blocked.

**Claude Code on the web (task 0031).** The owner's environment **"CAD-render-animation"** (claude.ai/code, Network
access Limited with `download.blender.org` allowed) runs `tools/web_setup.sh` as its setup script; the result is
stored for later sessions (about 7 days, only if the script ends within 5 minutes – since task 0471 it takes about
0.5–1.5 minutes from nothing, 0 s when everything is there: Blender, apt and the venv run side by side). What is there at the start of a session:

| What | Where |
| --- | --- |
| Python venv with the pinned packages (`tools/requirements-dev.txt`, incl. `bpy`) | `~/venv` (`~/venv/bin/python`) |
| Real Blender 5.2.3, Linux, sha256 checked | `~/blender-5.2.3/blender-5.2.3-linux-x64/blender` |
| Linux OpenCascade + manifold + pypdfium2 wheels for the packaged test | `~/linux-wheels` |
| xvfb, ImageMagick (`import`, `convert`) and Blender's system libraries | system |

**Limits (task 0471):** a download that stalls (below 100 kB/s for 20 s) or does not connect (15 s) fails and is retried 3×,
pip has `--timeout 30 --retries 5`, apt 20 s × 3, every part ends after 300 s as `[FAIL] <part> … timed out` – the
script never hangs. **When the stored set-up is gone (the environment was changed, ~7 days passed, or
`tools/web_setup.sh` changed on `main`), start one session first and let it reach "ready" before starting more –
several sessions at once all download ~0.8 GB. More than 15 min in "Running setup script" = stuck: stop that session
and start a new one.**

Check with `ls ~/venv ~/blender-5.2.3 ~/linux-wheels`; when something is missing (stored set-up expired, or a session in
another environment) run `bash tools/web_setup.sh` – it skips what is there and prints one line per part and
"ready in N s". It needs `download.blender.org`; if that is refused, the session is not in the environment above:
tell the owner. For guide pictures make the settings folder once: `~/venv/bin/python tools/web_install_app.py`
(creates `~/fr_user`; then use `BLENDER_USER_RESOURCES=~/fr_user`, see the docstring of `tools/guide_screens.py`).
The set-up script is read from the checked-out repository (default branch): a change to it only reaches the stored
set-up once it is on `main`. `tests/test_web_setup.py` checks its versions against the installer, the workflow
and `requirements-dev.txt`.

By hand (a chat, or no stored set-up): `python3.13 -m venv ~/venv && ~/venv/bin/pip install -r tools/requirements-dev.txt`,
then `~/venv/bin/python -m pytest tests/ -q` (about 6 minutes, all must pass).

## 5. Tests – what to run when

| What | Command | When |
| --- | --- | --- |
| Full suite (1,360+ tests) | `~/venv/bin/python -m pytest tests/ -q` | every change |
| Packaged install + self-test (Linux build of the zip) | `FRESING_SELFTEST_NO_GPU=1 BLENDER_USER_RESOURCES=/tmp/fr_user python tools/test_install_linux.py <linux wheels dir>` | packaging, importer, self-test changes |
| Real app, simulated clicks + accented paths + in-app update (installs the extension and app template into a fresh settings folder itself) | `~/venv/bin/python tools/ci_real_app.py --blender <blender> --wheels <linux wheels dir> --out <dir>` (some: `--only ui1,surroundings,update`; `UITEST_QUICK=1` skips ui1's renders) | UI, operators, before a release. **Runs locally in a web session** (`--blender ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --wheels ~/linux-wheels`; waycover test 27 s on 4 cores) |
| In-app update against the real GitHub release (check + download) | `~/venv/bin/python tools/ci_update_test.py --github --expect <version> --blender <blender> --wheels <dir> --out <dir>` | after a release |
| Side-panel screenshots | `tools/ui_screens.py` (see its docstring) | every UI change: look at the result |
| **All of the above except the screenshots, plus a Windows install** | automatic on GitHub at every push | read the run: below |
| User guide pictures | `tools/guide_screens.py` (modes panels / window / render, see its docstring) | your panels changed: replace their pictures in `docs/img/`. **Runs locally in a web session** (settings folder first: `tools/web_install_app.py`; the decals picture took ~1 min) |
| User guide page | `~/venv/bin/python tools/build_guide.py`, open `dist/guide/user_guide.html` | guide or pictures changed |
| Tooltip check | `~/venv/bin/python tools/tooltip_report.py` (`--all`, `--markdown`) | buttons or settings added or changed |
| PC check Heavy, scaled down (`FRESING_PCCHECK_HEAVY_SMALL=1`: ~300 parts, 14 frames, 540 px; real Blender under xvfb) | `FRESING_PCCHECK_HEAVY_SMALL=1 ~/venv/bin/python tools/ci_real_app.py --only pccheckheavy …` | you changed `pccheck/heavy.py` |
| Test tour: build, Go + check of every stop, buttons, the automatic run for a few stops | `~/venv/bin/python -m pytest tests/test_tour.py tests/test_tour_go_*.py -q` (several minutes); the whole automatic run: `--only tour,tourui` of `ci_real_app.py` | you added or changed a tour stop or a function a stop shows |
| PC check, your lines (bpy module, no graphics card) | `FRESING_SELFTEST_NO_GPU=1 FRESING_PCCHECK_DIR=/tmp/pc FRESING_PCCHECK_ONLY=<line ids> ~/venv/bin/python -c "…runner.run('full', '/tmp/pc', open_report=False)"` (see `tests/test_pccheck.py` for the set-up) | you added or changed a PC-check line |
| Help menu opens the guide (real app, guide inside the installed extension) | `xvfb-run -a -s "-screen 0 1920x1200x24" blender -p 0 0 1920 1200 --app-template fresing_render --enable-event-simulate --python tools/guide_test_app.py` | app template, packaging |

Linux wheels for the packaged test: `pip download cadquery-ocp-novtk==8.0.1.1.0
cadquery-ocp-proxy==8.0.1.1.0 manifold3d==3.5.4 pypdfium2==5.15.2 --no-deps --only-binary=:all: --platform manylinux_2_28_x86_64 --platform manylinux_2_17_x86_64
--python-version 3.13 -d <dir>`.

### Automatic tests on GitHub

`.github/workflows/tests.yml` runs at every push (any branch) and pull request – except a push that
changes only the task list (`TASKS.md`, `tasks/`): that starts no run, and `ci_status.py` says so –, on GitHub's
free runners (4 cores, no graphics card). A newer push to the same branch cancels the older
run; runs on `main` always finish. **Since task 0583d (10 Dec 2026) a full run is ~125 short jobs ("pieces") that
all start at once** – GitHub Enterprise gives the organization 500 jobs at a time – and takes about 11 minutes (10.7–10.8 measured, ~8 planned): as
long as its longest piece plus the precheck (~1 min) and the verdict, on whatever runner that piece draws (task 0583a: ~50
jobs, ~16 min). The planner `tools/ci_layout.py` (run inside the precheck) packs
every piece up to `TARGET_MIN` (7 since task 0903b, 6.5 since task 0848; 12 in task 0583a) minutes of plan from `tools/ci_times.json` and `tools/ci_layout_times.json`: pytest
files (with pytest-xdist, `-n 4 --dist loadfile`; a file longer than the target is cut by test with the `ci_shard`
plugin), real-app tests, the PC check Full and Heavy and the test tour cut into pieces of lines / stops (each tour piece
builds only the sets its stops use; a line that `requires=` another runs with it), and the Windows parts. Every matrix
starts with its longest piece; every job's timeout is 15 minutes (20 in task 0583a; or 1.5 x a longer piece's plan; a real-app test 10; a Windows part
+ 15 minutes, as it may wait that long for the build). `python3
tools/ci_layout.py --table` shows the plan at several targets; `python3 tools/ci_precheck.py` lists the jobs.
Before 0583a (task 0487, 4 Dec 2026): 25–34 min in ~24 longer jobs, the same job ~1.4 x longer on an AMD EPYC 7763
runner than on an Intel Xeon 6975P – the planner allows 1.5 x for that in the timeouts. **The runner sets the wall
time** (task 0583d): the same real-app test took 194–407 s and ui1 173–293 s on different runs, so among ~125 jobs a
few always draw a slow runner; the times file keeps each item's slowest of its last 3 runs. A target below 5 planned
no shorter run (7.3 min planned at 5, 4.5 and 4: the Windows install part and single tests of ~5 min set it).
**A run has more than 100 jobs:** read its jobs page by page, 50 a page (`ci_precheck.run_jobs`; 100 a page gave
"HTTP 502" for such a run). **A test longer than the
target sets the run's length:** split it (by test file; or as the old demo's clash check did: windows of frames in 4
processes at once – `tests/clash_windows_child.py`, proved in `tests/test_clash_windows.py`; tasks 0583c / 0583d). The
first job, `precheck`, picks the **mode** of the run (`ci_status.py` prints it):

- **full** – every job below.
- **docs** – the push changes only `docs/`, `site/`, `tools/build_site.py`, `tests/test_site.py`, `CHANGELOG.md`,
  `CLAUDE.md`, `README.md`, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `SECURITY.md`, `CONTRIBUTING.md`,
  `.github/ISSUE_TEMPLATE/`, `TASKS.md`, `tasks/` and at most the version line of the two version files, compared with
  a commit whose run is proven green (build + verdict green; a reuse run proves nothing by itself): only precheck,
  build, tooltip check, guide build and their tests (`test_user_guide.py`, `test_updates.py`, `test_ci_tools.py`,
  `test_site.py`). The commits looked at (task 0170): every commit the push brings, all parents (so a branch's green
  commit under "merge main + report"), then the old head and its first parents; a docs run of such a commit still
  going is waited for up to 6 min, a full one is not. `python3 tools/ci_replay_mode.py <run id>` replays the
  decision of a past run.
- **reuse** – a push to `main` whose git tree already has a green run (the fast-forward of section 2): no tests;
  the release jobs take that run's installer files after `release_tools.py verify-run` checked it again.
- **lane** (task 0171) – a branch push whose version equals the version where it left `main` (still being built),
  without `[full run]` / `[release rehearsal]` in its commit message: `tools/ci_groups.py` `lane_plan` maps the files
  changed since `main` to the tests that name them (a test file or real-app script naming the module's file name as a
  word; `ops_x` / `ui_x` also pick the tests of `x`), packed by the same planner; the build + Windows parts u / i / p
  only for Windows code (`WINDOWS_FILES`, `ctypes`, `sys.platform` …), the packaged self-test only for `selftest.py`.
  The PC check and the test tour never run in a lane run. Shared files (`FULL_FILES`, `FULL_PREFIXES`) or a file no
  test names → full. The verdict job is called "Tests - verdict (lane run - not a release check)", and such a run is
  never the green basis of a docs or reuse run. Try a mapping: `python3 tools/ci_groups.py --lane <file> …`.
- **catchup** (task 0383) – a branch push (not `[full run]`) whose nearest branch commit G with a proven run (full,
  or a catch-up / docs run on one) is followed only by a merge of `main` + version lines / stamps / documents:
  `git merge-tree G main` equals the pushed tree apart from those (conflicts only in documents allowed – and,
  task 0792, in the lists of `tools/shared_lists.py` when they hold what both sides have: their own tests then run too). Runs
  `ci_groups.catchup_plan`: the lane plan of what `main` brought since `merge-base(G, main)` (less its own version
  lines and stamps; `ci_groups.CATCHUP_REGISTRY`: the function list → `test_functions.py`, `tour.py` → the tour tests +
  the real-app tour, `pccheck/` → `test_pccheck.py` + the real-app PC check (heavy: pccheckheavy),
  `tools/ci_*` / `.github/` → `test_ci_tools.py`; any other shared file → full), plus the test files and real-app
  tests the branch changed, plus the build
  with the documentation checks and `test_tour_versions.py`, **plus always the PC check and the test tour (all their
  pieces)** on the merged code (task 0386, `ci_groups.CATCHUP_ALWAYS`, looked up by test name: the owner often
  installs only every 4–10 updates); Windows parts u / i / p only when `main` brought Windows code. The
  verdict is "Tests - verdict (catch-up)"; such a run **proves its tree** (docs and reuse runs may stand on it), so
  `main`'s fast-forward is a reuse. What it can miss: a test that reaches a module `main` changed only indirectly
  (it does not name it) and fails only with the branch's change – the same blind spot as lane runs, accepted because
  both sides ran every test green on their own (G's full run, and `main`'s own full or catch-up run). The PC check
  Heavy (scaled down) runs with the PC check's pieces; the Windows PC check runs on the combination only when `main`
  brought Windows code.
- **stale** (task 0383) – a branch run whose branch on GitHub has moved on to a commit that changes more than the task
  list (that push has its own run): the precheck cancels its own run (`actions: write` on that job only) before any test
  job starts. Measured over 300 runs (24–28 Nov): `cancel-in-progress` already stopped every older branch run once the
  newer one existed; this closes the gap of the first seconds. `main` is never stopped (a main run publishes its
  version).

**Width (task 0400; 500 slots since task 0583a):** the precheck also gives each matrix its `max-parallel` (output
`par`): the merge path (`main`, the claim holder's catch-up or full run (task 0466), a run started by hand) runs every
job at once; a work-in-progress run too when its jobs fit in the slots free beyond a reserve (`MERGE_RESERVE` 55 while a
claim is held – one merge run plus main's chain –, else `IDLE_RESERVE` 30), else what is free, at least `WIP_MIN` 60
(task 0752, chosen by replaying 15 Dec's evening, `tasks/0752/replay.py`: at 10 a run that started narrow crawled ~110
min; `ci_precheck.share`). `job_census` = `open_runs` (the API) + `census_of` (the count): busy = the organization's
jobs on a runner or waiting for GitHub outside this run; a work-in-progress run's matrix job queued over `WAIT_SEEN_S` is
**held back by us** (GitHub lists it `queued`) – not busy, not evidence. **Task 0653:** the slots are not taken as 500
blindly – every precheck measures them: jobs that nothing of ours holds back (`never_held`: single jobs, main, by hand,
the claim holder's push run, other repositories) waiting over `WAIT_SEEN_S` (60 s) while others run make the number
running the ceiling seen (`slots_seen`: at least `CEILING_FLOOR` 60, never above `SLOTS`); none waiting = `SLOTS`. Never stored or carried to the next run, so a lifted limit shows at once; the merge path is
never narrowed (it is our standing test of the limit). The summary line "Jobs at once" (a notice when a ceiling is
seen) says apart what is on a runner, waiting for GitHub and held back by us, and this run's width. Its warnings (a second `[full
run]`, a catch-up without the claim, a claim sitting after a green run) show in the run summary and as annotations;
they never fail a run. **Helper runs** (task 0466: a second run on the same commit that took a narrow run's held-back
groups, `tools/ci_helper.py`, twin steps in every job) existed until task 0583a; with 500 slots they were removed.
The precheck still refuses an old helper run as the green basis of a docs or reuse run (`HELPER_MARK`).

**A failed piece** (task 0583a): the verdict's summary lists every piece (failed first, minutes and planned minutes,
`ci_status.py --pieces`). Re-running ONE failed job is enough (the run's page → the job → Re-run this job, or "Re-run
failed jobs"): the verdict runs again and, on `main`, the release jobs follow. A piece that is red because of the
change is fixed and pushed as always.

When the precheck fails, nothing else starts. On `main` with a new version, three release jobs follow (below):

| Job | What it does | Time (run 42261621440) |
| --- | --- | --- |
| Precheck | `tools/ci_precheck.py`: the two version files agree; a branch that raised the version is newer than `main` and every release and has its CHANGELOG heading (else "someone took your version number: merge main and renumber to …"); every real-app script's `META` reads and has a key of its own, no PC-check line / tour stop gone since the branch left `main` unless `tools/pccheck_removed.txt` names it (task 0585a); every test file, real-app test, Full / Heavy line and tour stop in exactly one piece (the cover check, task 0583a); `TASKS.md` tables parse; picks the mode, plans the pieces (`ci_layout.plan`) and prints them with their planned minutes (`PLAN_MINUTES`); task 0584c: on `main` and a push that raised the version no `"next"` stamp and no `changes/<task>.md` (`check_next`, with a backstop over all of `fresing_render/`) | 0.1 min |
| Linux - test suite 1 … N (task 0583d: ~50 pieces; 0583a: ~11) | pytest with pytest-xdist (`-n 4 --dist loadfile`; files that fail under it run plain: `ci_layout.XDIST_PLAIN`, each with its reason – mostly time boxes; a file or piece whose one-core time x `XDIST_SLOWDOWN` (2.4: four workers share four cores) would not fit the target runs plain too), the `tests/test_*.py` files packed into pieces of ≤ `TARGET_MIN` minutes by `tools/ci_layout.py` from `tools/ci_times.json` (the slowest of each file's last 3 recorded runs, a new file joins by itself); a file longer than the target is cut by test (`tools/ci_shard.py`, single tests' times in `ci_layout_times.json` `pytest_big`); one piece also runs the packaged self-test (`test_install_linux.py`). A venv cache (by the hash of `tools/requirements-dev.txt`) saves the package install | ≤ ~5.3 planned each (0583a: ~11.5; before it 10 groups of 16–33 min, task 0487) |
| Linux - test suite demo 1 | task 0145: the files that open the made demo project (they import `tests/demo_made.py`: `test_demo_project*.py`; task 0247: one group) run in a piece of their own (`ci_layout.DEMO_MAKE`). Each demo job first makes the demo (`python tests/demo_made.py <dir>`, ~1.5 min) and sets `FRESING_DEMO_MADE` (task 0383: the separate make job and its artifact were one more job for one group). On a chat machine the first demo file of a pytest session makes it, the others reuse it. A new demo check: a `test_demo_project_<topic>.py` with `from demo_made import made`, not a longer file | ~4 min (make ~1.5 + checks; the cable-lay demo took 3.7 + 4 x 6–10) |
| Linux - real app r1 … rN (task 0583d: ~45 pieces; 0583a: ~20) | `tools/ci_real_app.py --only <tests> --pcc <pieces>`: whole real-app tests (`TESTS`, `MIN_CHECKS`, read from each script's `META`, task 0585a) packed by `tools/ci_layout.py` from `tools/ci_layout_times.json` `real_app`, and pieces of the PC check Full, the PC check Heavy (scaled down, task 0033) and the automatic test tour (mode Tour, task 0059): each piece runs its lines (`FRESING_PCCHECK_ONLY`, plus the lines they `requires=`), a tour piece builds only its stops' sets (`FRESING_TOUR_SETS`), judged by `tools/ci_check_pccheck.py`: every line id of the piece must be in the report (a whole run: every id the code declares, task 0585a) (`ci_layout_times.json` `pcc_linux` = each line's seconds). The precheck's cover check: every test, Full / Heavy line and tour stop in exactly one piece. Blender 5.2.3 under xvfb, each piece installs the extension itself; no pip cache (only `markdown` is installed) | ≤ ~5.3 planned (task 0583d: the queued videos of ui1, callouts, surroundings and video render in small frames – `tools/ui_queue_small.py`, the queue's `scale`; surroundings and start are two tests each; 0583a: ~11–13.7, ui1 alone the longest) |
| Build the Windows installer zip | `tools/build_release.py`, as for a release, plus an "old" build (`--version-as 0.0.1 --template-from tests/data/old_app_template`); installer, old installer and the update listing go to the Windows job; mode docs: also `tooltip_report.py --strict`, `build_guide.py` and the documentation tests | 0.6 min |
| Windows - install u / i / p1…pN / b1…bN (task 0583a; `-Part` of `tools/ci_windows_install.ps1`) | Each part starts with the precheck, prepares (checkout, Python, Blender's zip from the cache) while the build runs, then waits for the build (`tools/ci_wait_build.py`) and takes its artifacts: every part tests the one zip the build made. **u:** the old build installed with `Install.bat -UpdateUrl` (local listing in a folder with a space and an accent) updates itself in the app (`update_test_blender.py`: check, Update now, helper, restart). **i:** the current zip unzipped into a folder with a space and an accent, `LOCALAPPDATA` with a space and an accent, `Install.bat` unattended (install, then repair), files, shortcuts, icons, the toolbox, the self-test from its Start-menu shortcut, then `Uninstall.bat`. **p1…:** install once + the pack, then a piece of the Windows lines of the PC check Full from its shortcut (`-PcCheckOnly`). **b1…:** install once, a piece of the PC check Heavy (scaled down). Parts a / b / all of the script still work by hand.
**Which PC-check lines run where (task 0063):** Linux runs all Full lines (in pieces); Windows runs all Full lines except `video.labels`, `video.multi_lift`, `queue.time_test`, `queue.video`, `scene.turntable`, `tour.make_1` … `tour.make_6` (task 0583d: the Learning hub's line in six), `looks.materials`, `milling.coolant`, `milling.toolpath`, `motion.fade` (task 0108) (long renders of the app's own code, `WINDOWS_SKIPS` in `tools/ci_pccheck_lines.py`) – the Windows-specific parts (install, start, import, CPU render, the queue's background Blender, update check, the launch from the shortcut, the report) stay | u ~2, i ~5, p / b ≤ ~5 planned each (task 0583a: ~7–12; before it A and B ~12 min each, after the build) |
| Tests - verdict | sums up: full = every job above green, docs = build green, reuse = precheck green, lane / catchup = every planned job green (catchup: and the build); stale fails; the release jobs need it. Its summary lists every piece (task 0583a) | < 0.1 min |
| Publish the release (only `main` with a new version, all tests green) | `tools/release_tools.py`: tag `v<version>`, installer, extension, `index.json` (names the zip beside it, task 0790), `changelog.json`, CHANGELOG section as text; not "latest" yet. The creation stays this job's LAST step: run again, it finds the release and publishes nothing | < 1 min |
| Fetch the published files back into a folder (task 0790) | `tools/release_folder.py` with the job's key; a rehearsal also shows that the address answers 404 without one | < 1 min |
| Windows - an installed old version updates itself from the release | the old build, update address = a folder with the release's own files (fetched back with the key), must find and install it | 2-3 min |
| Offer the release to the apps | only after that check: marks it "latest", the address every installed app asks; `release_tools.py offered` checks it with the key | < 1 min |
| Delete the rehearsal draft | only after a `[release rehearsal]` branch push (docs/UPDATES.md) | < 1 min |
| Landing page (GitHub Pages) | after "Offer the release": `.github/workflows/pages.yml` builds `site/` with `tools/build_site.py` (newest release, its What's new, the guide) and publishes it; the same workflow runs on a push to `main` that changes `site/` or `tools/build_site.py`, and by hand (Actions → Landing page → Run workflow) | ~1 min |
| Site kit (`.github/workflows/site-kit.yml`, task 0112) | on a push to `main` that changes `site/render_kit/`, `tools/site_projects/` or `tools/make_site_projects.py`, and by hand: clones Thor and the CEB press, writes their STEP files, checks the shipped joint sheets still match the sources, packs the render kit and puts it on the **draft** release `site-kit` (replacing only the kit zip; the owner's uploads stay). Drafts are invisible to the apps and the version checks | ~2 min |

Blender is downloaded once per version (checked against its SHA-256) and kept in GitHub's
cache; the version comes from `installer/Install-FresingRender.ps1`, so raising it there is
enough. On the runners `FRESING_SELFTEST_NO_GPU=1` turns the two graphics-card checks of the
self-test into "skipped: no graphics card"; every other self-test line must be OK
(`tools/ci_check_selftest.py`).

**Reading the results from a chat** (the `gh` command works through the chat's proxy):

```bash
python3 tools/ci_status.py --wait              # run of the current commit (HEAD); waits ≤ 9 min, exit 2 = call again
python3 tools/ci_status.py --branch main --wait  # run of the newest commit on main
python3 tools/ci_status.py --run <id> --log "Windows"   # whole log of the jobs matching "Windows"
python3 tools/ci_status.py --run <id> --record   # a green run's times -> tools/ci_times.json (balances groups)
python3 tools/ci_precheck.py                   # the precheck's checks, on a chat machine (before pushing)
python3 tools/merge_train.py --queue --task NNNN   # after the green [full run] AND the report push: queue, end the turn
python3 tools/merge_train.py --settle          # task 0792: in YOUR merge that git stopped – the lists every task writes again
python3 tools/merge_train.py --queued          # the merge train (tasks/TRAIN.md): waiting, on the train, left, main red
python3 tools/merge_train.py --red <run id>    # a red run's failing tests, as the train reads them (task 0823)
python3 tools/merge_train.py --step --dry --branches <a>,<b>   # build a train of these green branches, push train/dry-<time>
python3 tools/stamps.py --check                 # "next" stamps and changes/ files in this tree
python3 tools/ci_status.py --claimed            # the version claim on main and its age (task 0383) – the train's too
# the claim path (the fallback, section 2 "One merge at a time"):
python3 tools/ci_status.py --claim / --unclaim  # take / give back the claim
python3 tools/ci_status.py --claim --when-free --wait-min 110   # task 0584b: queue + take the claim in turn (background)
python3 tools/stamps.py --land                  # task 0584c: after the claim – merge main, write the numbers, commit, push
python3 tools/ci_status.py --check              # do I still hold the claim? exit 3 = lost (task 0438) – before the fast-forward
python3 tools/ci_usage.py --since 2026-11-29T16:00   # task 0400: where the job slots went (modes, waits, per task, claims)
```

It only shows the run of exactly that commit (never an older one), prints its mode (full / docs / reuse),
lists every job with its time (flagged SLOW above 1.5 x its time in `tools/ci_times.json`), the total and, for a failed job, the failing step, the error lines and the log up to the error. Each job also prints its verdict as a table (which test, which self-test line)
in the log and on the run page ("Summary"). The chats can read runs, jobs, logs and
annotations through the GitHub API, but **cannot download the run's files** (artifacts:
screenshots, self-test reports, logs) - their storage is blocked by the proxy; the owner can
download them on the run page. A chat may push files under `.github/workflows/`, but cannot
delete branches on GitHub (refused, like tag pushes): name leftover branches in the report so
the owner can delete them on github.com (Code → branches → bin icon).

Big test model: the "EGR line" STEP (78 MB, 2,789 placed / 584 unique parts, 4.2 M triangles)
is a public model from GrabCAD, **not** the owner's or his clients' design. It is not in the
repository (its maker's rights: do not redistribute it). Ask the owner to attach it when a task
needs it. Its part names follow its maker's conventions, not the owner's: for sorting coverage
on the owner's own naming, ask him for one of his own models (attached in the chat only). Small test models are in `tests/data/` (made by `tools/make_test_step.py` and
`tools/make_test_crane.py`).

### Assets pack checks (task 0356)

One set of pack checks, all in this repository – **zero private CI** (owner's pick 12, study 0344 1.6–1.7, section 6):
`tools/assets_check.py <pack folder | FresingAssets-<v>.zip>` – pack.json read by the app's own `core/assets_pack.py`
with no note, every file with its size + sha256 and nothing unlisted or not data, `LICENSE-ASSETS.txt`, a code twin (or
`fallback`) for every id, 256 px picker pictures, 1k / 2k / 4k sizes (2k always there, 4k only for 360° photos), set
budgets (the ~300 MB total is a warning), each look's `cost` ≤ 1.3 x or `approved_slower`; then in Blender 5.2.3 (the
venv's bpy, or `--blender`) every `.blend` is **data only** (no Text, no Python driver, no OSL Script node, no link to
another file, pictures as relative files of the pack), keeps its kind's contract, appends into an empty project, and a
small render of every item shows no pink and no black. OK / one line per problem, exit code 1. Tests:
`tests/test_assets_check.py` (the test pack passes, one broken copy per check, ~35 s).

| Where | What runs |
| --- | --- |
| A worker's session, **before it uploads** a pack | `~/venv/bin/python tools/assets_check.py "dist/Fresing Assets"` and on the zip, then `FRESING_ASSETS_REAL="<folder>" ~/venv/bin/python -m pytest tests/real_pack -q` |
| **"Check an assets pack"** (`assets-check.yml`, by hand: Actions → the workflow → Run workflow → `assets-1.0.0`) | downloads that release's zip (it must be a pre-release with `LICENSE-ASSETS.txt` beside the zip; `assets.json`, when there, must name its size + sha256), `assets_check.py`, `tests/real_pack/` – **before** a branch moves the pin |
| **"Release an assets pack"** (`assets-release.yml`, by hand from main: version + one line on what is new) | **the upload** – a session may not create a release itself (its safety check refused the 1 MB test, task 0356): the workflow clones `fresing-assets-src` with a read-only deploy key (secret `ASSETS_SRC_DEPLOY_KEY`; the owner's steps in `docs/ASSETS-RELEASE.md`), runs its `tools/build_pack.py` (0365), the checks above, and publishes the pre-release with zip, licence and `assets.json` (`assets_check.py --listing`); no working file in a log or artifact |
| Every full run once `installer/assets_pin.json` exists (0358); a lane run that changes the pack code | job **"Linux - real assets pack"**: the pinned zip from GitHub's cache (`assets-<version>-<sha256>`) or the release (`curl` + `sha256sum -c`, as Blender's zip), `assets_check.py`, `tests/real_pack/`. Skipped while there is no pin |

- `tests/real_pack/` = the app's with-pack tests on a REAL pack (`FRESING_ASSETS_REAL`); in no pytest group, skipped
  without the variable. A plug-in task (0360 …) adds its real-pack checks there.
- A pack's release: tag `assets-<version>`, **always a pre-release** (the precheck fails on any release whose tag does
  not start with `v` and is not one), files `FresingAssets-<version>.zip`, `LICENSE-ASSETS.txt`, `assets.json`. An
  `assets-*` tag starts no test run (`tests.yml` `push: branches: ["**"], tags-ignore: ["assets-*"]` – GitHub applies
  no paths filter to a tag push, and a tags filter alone would stop the branch runs).

## 6. Rules for changes

- **The repository is public.** Never commit the owner's STEP files, part-name lists, renders
  or screenshots of his (or his clients') machines. Generic examples only; numbers in reports.
  Exception: a file the owner has said is generic and may be committed as a test model (so far: the
  way-cover sub-assembly, task 0034, 6 Nov 2026) – only after checking it holds nothing of a client's.
  Also the owner's own renders and his milling video on the landing page (`site/media/`, task 0047, owner's
  choice 8 Nov 2026) – only what he sends for the page.
- **House Planner is private** (owner, 13 Nov 2026): Fresing Render workers **never attach or clone
  `smholte/house-planner-dev`** – it holds the owner's own house. The House lane works only from the public format
  repository `Fresing-nl/house-scene-format`, and its tests use only that repository's made-up sample packages.
- **The cable-lay vessel's equipment is private** (owner, 19–20 Nov 2026; study 0226, tasks 0228 → 0229 → 0247 the cut
  → pictures). **Public stays:** the **ship with its own deck crane** (`demo_model/vessel.py`; a plain deck – no
  carousel well, the bulwark closed all round), the **wind park** (turbines, substation, the cable on the seabed), the
  sea, seabed and quay, and the public demo **"Vessel in a wind park"** (owner 20 Nov 17:02: "the windpark and the ship
  with the crane stays").
  **Private:** everything else on or hanging from the ship (carousel, tensioners, chute, A-frame / quadrant, ROV, deck
  machines, wires, the spread's layout) and the **complete cable-lay demo project** – the private repository
  **`Fresing-nl/fresing-render-vessel`** keeps the whole project as a self-contained **demo kit** (its own copies of the
  ship, environment, equipment and animations; owner 20 Nov 16:55). The public app knows only "demo kits", never this
  one. Since the cut (task 0247, 0.2.188) none of the equipment's code, files or pictures is on `main` (the report
  pictures in `tasks/img/` go with package 4): **never add equipment to the public ship, the public demo, a test model,
  a tour set, a picture, a web page or a report** (`tests/test_demo_project.py` fails on an equipment word in the
  demo's files, parts and objects). Never copy anything from the private repository into this one – also not as a
  "test model". The full demo is the owner's private demo for a
  company, not part of the learning environment. Old task texts and CHANGELOG lines that describe it stay; no history
  rewrite (owner 20 Nov).
- **Who may attach the private vessel repository:** the lead (to read its runs) and only tasks whose file header says
  **"Private vessel: yes"**; the lead's start sentence then names the repository. Such a task follows the private
  repository's own `CLAUDE.md`, reports in numbers only, and its public part (the kit hook) goes through this repository
  as usual. **The private repository's GitHub minutes are the owner's (Free plan, shared with his other private
  projects):** no scheduled runs – push and by hand only, Linux only, one job of about 10 minutes, superseded runs
  cancelled, artifacts kept a few days at most.
- **A cable / spool / track / sea task without that line** tests on the public test models (`test_spool`, `test_tracks`,
  `test_paths_a`, `test_sea`, `test_moving`, `test_swivel`, `test_thrusters`) and the public demo. If a change may break
  the full demo (a renamed function the kit uses – `kit.json` `uses` –, a changed `@stage`, the kit hook), say so in the
  report: the lead asks the owner to run the private workflow by hand.
- **The Fresing 400 is not public yet** (owner, 12 Nov 2026): it is not ready to be shown in full. Its milling video
  on the landing page shows only a basic interior. Never put the Fresing 400 or any part of it on the site, in a web 3D
  model, a test model, a guide picture or a report, unless the owner releases it explicitly.
- New behaviour gets a test. A bug fix gets a test that failed before.
- **A new setting of the project, the maker, a joint or a step goes in the feature's own module, never in `props.py`** (task
  0880b): `SCENE_PROPS` / `MAKER_PROPS` / `JOINT_PROPS` / `STEP_PROPS = {"name": …Property(…)}`; how: `blender/module_props.py`.
- Speed claims are measured, with the model and machine named. Before/after numbers in the
  task report.
- **Windows-only code** (ctypes calls, subprocess flags, PowerShell installer, paths) cannot
  run here. Have it reviewed independently (a helper agent or review chat that did not write
  it) before a release, and add a self-test line when the owner's PC can confirm it.
- Do not change the cache format or saved-project data silently: bump `CACHE_VERSION` in
  `importer/step_reader.py` when the cache changes.
- **Old projects – the baseline (owner 25 Nov 2026 22:4x).** There are no real user projects yet. **Full backward
  compatibility starts at the baseline: the first version that has the Fresing assets pack's groundwork in it** (0344's
  invisible groundwork – pack format, the asset registry with code fallback, looks copied into projects). The lead
  writes that version number here when it is released. Until then:
  - a project from an older version only has to **open without a crash**; where something cannot be carried over, say
    so in one plain line ("Made with an early test version – re-import the model to get <what>"), never a traceback;
  - do **not** add new upgrade / conversion code or new old-project tests for projects older than the baseline, and
    don't keep an old path alive only for old projects – a brief's "old project opens / builds the same" item means
    "opens without a crash" until the baseline;
  - old upgrade code and old-project tests are removed **per lane, by small cleanup tasks (0350a, b …) when the lane is
    free** – never as a side job in another task;
  - unchanged: a project never changes its look by itself, the app runs without the pack, a project opens on a
    client's PC – these are user-friendliness rules, not backward compatibility.
  From the baseline on, every saved project must keep opening and keep its look in every later version.
  **Before the baseline** (owner 25 Nov 22:5x) – whatever changes what a project stores: the import lane 0340 → 0342 →
  0341 → 0287; **0345** (parts keep their identity through a model update); **0352** compatibility kit; **0353**
  format number on outputs; 0344's groundwork; the build tasks of **0305** (animation panel, exploded views) and
  **0286** (libraries) after the owner's picks. New features that only add data may come after the baseline.
- **A new saved field** (a setting of a property group on a saved datablock, or an `fr_` key written in code; task
  0416a): `python3 tools/compat_fields.py --record` (the venv's Python), then mark it in `tests/data/compat/fields.json`
  as choice / derived / stamp / name – before your `[full run]`. The file also freezes every enum's item numbers (Blender
  stores the number) and every default (Blender does not store one): new items only at the end; a changed number or
  default is re-recorded before the baseline and needs a chain step after it (`tests/test_compat_fields.py`).
- **Keep saved data small (owner 25 Nov 22:5x).** A project stores the user's choices and work (model link, joints,
  keys, looks picked, settings); everything that can be worked out again – bakes, caches, meshes made by the app,
  liquid, cable shapes, baked lights – is rebuilt from those choices, never upgraded. New saved data gets a name in the
  project's format list (0352) and an upgrade step when it changes; derived data gets none.
- **Project format and the upgrade chain (task 0352).** Every save stamps each local scene with `fr_format`
  (`core/compat.FORMAT`) and `fr_app_version` (the app version; `fr_saved_by` before task 0416a, still read) – plain custom
  properties, readable by any version.
  **From the baseline on:** a change in what a project stores (a new, renamed or re-meant choice) = raise `FORMAT` by
  one + ONE step in `core/compat.STEPS` (from the old number to the new one; it runs once per file with the scenes
  below it, touches shared data once, is safe to run again – the chain stops at a failing step and retries at the next
  open –; `changes=` names the summary paths it changes on purpose) + the test project of the new number
  (`tools/make_compat_project.py`, section 7). Derived data never gets a step. **No new load-time upgrade outside the
  chain** once the baseline is set – the chain runs first in `load_post` (`blender/compat.py`), before every other
  Fresing load handler. A project from a newer app opens look-only (`compat.blocked()`): anything new that writes the
  project or a copy of it (a save path, an export that saves, a background job) asks `blocked()` first. A new function
  family says in `core/compat.FAMILY_DATA` whether a project stores its choices; one that does must be in the test
  project's sets (`COMPAT_SETS`; a test says so). `BASELINE_FORMAT` is None until the lead writes the baseline here.
- **The Fresing assets pack (0344; owner's picks 25 Nov 23:17; tasks 0354–0365, Assets lane).** Fresing's own looks
  move step by step into a pack – a folder `Fresing Assets` beside the app with its own licence – and today's code
  looks stay as the free fallback **under the same ids**: never remove or rename a code look id, and a look only the
  pack has gets a code twin. A project takes its own **copy** of every pack item it uses (append, pictures packed
  inside at 2k) – **never a link** to the pack. A project changes to pack looks or a newer pack version only through
  "Use the new Fresing looks" (0359) – never through `LOOK_VERSION`, `MAT_VERSION`, `fr_prop_ver` or another
  load-time stamp. **The app must run without the pack** (GPL fallback, a client's PC, CI); tests make the test pack
  at test time (no pack binary in the repository). No "without assets" option for users anywhere (owner 23:12) –
  the Settings switch (0357) is for a slow PC or testing. The pack's working files live in a private repository with
  no CI; the finished pack is a public pre-release download (`assets-<version>`), checked by the public CI (0356).
- UI follows the layout rules at the top of `blender/ui.py`: steps top to bottom, choices
  above their button, details of the selected list item under the list, no cut-off labels at the
  default side-panel width, rarely used settings in folds, a state in every panel header (sub-panels
  too). Since task 0062 also: a `gap()` between the steps of a panel; the numbered how-to is
  `steps(..., key="fr_how_<panel>", used=<the project has one>)` (a fold "How it works"); hints grey
  (`hint()`), red only for a problem; **one blue button per section** (`primary()`: Import STEP…, Sort
  parts into groups, Render image, Build & play, Start queue) – a sub-panel's main button is `big()`;
  `missing()` when the thing a panel needs is not there; one word per action (Remove / Clear / Delete,
  Show in folder, Add / Use as, Back to …, Find, Set-up). Check with `tools/ui_screens.py`
  (`UISHOT_TAB=4` shows one section).
- **A colour of the app's own** (task 0549a): a drawing that picks its own colour (gpu / blf, an icon made in memory, a
  box, a sheet) keeps today's value as the dark one and asks `ui_colours` – `pick(ground, today, light)` or
  `ui_colours.palette()` (once per draw, never stored across draws). `tools/colour_inventory.py` /
  `tests/test_colour_inventory.py` fail on a file with its own colour that has no row: classify it (asks ui_colours / fine /
  out of scope).
- **The panel stays still** (owner, 23 Nov 2026): a warning or state that comes and goes does not push the rows under it
  down. Put it on a row that is always there (next to the value it is about, e.g. "Distance: −17.2 mm  ⚠ Beyond
  limits", the longer text as its tooltip), or keep its line drawn when there is nothing to say. Only when neither is
  possible may it add a line – then at the bottom of the box, never between the value and the settings under it.
- **A new panel** (task 0062): the class says `draw_header` (icon), `draw_header_preset` (state) and
  `draw` (body) – never its own title row, `bl_options` only `DEFAULT_CLOSED` or nothing (`panels.py`
  draws the title and keeps what is open). Add it to `core/places.py` (parent, title, at its place in
  the order: sub-panels show in that order) and name it in a `core/functions.py` entry with the right
  `family` – and `workspaces=` when it belongs to some kinds of work only. A text that names a place in
  the side panel asks `places.where()` / `ui.where()`. Real-app tests and pictures open panels with `panels.open_to()` /
  `panels.show_only()`, never by registering a class again.
- **A new module's classes** (task 0585e): give the module a `CLASSES` tuple (panels of the Fresing tab may go in
  `CLASSES` or `PANELS`) – `blender/registry.py` finds it; never edit `fresing_render/__init__.py`'s class list (there
  is none). Where a panel shows is `core/places.py`'s (Fresing tab) or the left panel's order, not the module's. A module
  whose own `register()` registers its classes says `REGISTERS_ITSELF = True`. Its `register()` hooks (handlers, keys)
  are still called from `__init__.register()` by hand.
- **A new Settings section or preference** (task 0585f): never edit `prefs.py` or `ui_settings.py` for it. A section =
  one line in the feature's OWN module, `SETTINGS_SECTIONS = (Section("general", "<key>", <order>, draw_settings),)`
  (`from ..core.settings_pages import Section`; `draw_settings(layout, context, p)`), with a free order number between
  its neighbours on that page (10, 20, 30 …; `ui_settings.py` names today's numbers); a new tab = a `Page` in a module's
  `SETTINGS_PAGES` (its key is kept in the settings file: never rename one). A preference = an entry in the module's
  `PREFS = {"<name>": BoolProperty(...)}` – its update function defined ABOVE the dict, and never `from . import prefs`
  at that module's top (`prefs.gather` imports it; a name declared twice or a `PREFS` line without a dict stops the start
  with a sentence). `tests/test_settings_sections.py` checks pages, orders and names, and a lane run of a declaring module
  runs it (`ci_groups.LANE_MARKS`). A later move of rows: `~/venv/bin/python tools/settings_rows.py <file>` on `main` and on
  the branch must give the same text (`diff`); say so in the report.
- **A new step kind** (task 0585g) = one file in `fresing_render/blender/steps/` with `KINDS = (Kind(...),)` and its
  hooks, the next free number – never a renumber (Blender stores the number; `tests/data/compat/fields.json` holds them).
  It says with `time_line=OnTimeLine(role, track, …)` what it is on the time line (task 0856a: a state, something that
  plays, a mark; without it `blender/key_states.py` refuses it in words).
  Its fields still go at the end of `FRAnimBlock` in `props.py`. No `kind ==` branch in `animation.py`, `ui_motion.py`
  or `ops_motion.py`; ask the kind (`steps.get(b.kind)`) or a flag (`steps.ids(motion=True)`).
- **A button that changes the project has an undo step** (task 0722): `bl_options` with `UNDO` (`{"UNDO", "INTERNAL"}`
  for a button without a redo box), or a push of its own (`ops_panels.undo_step`), or Ctrl+Z kept away while a job runs
  (`longjob.swallow_undo`). `tests/test_undo_rule.py` reads every `fresing.*` operator and fails on one that can add or
  remove a datablock, bake or clear keys without a step; a button that only makes something for a moment says why in
  its `EXCEPTIONS` (a stale line fails too). `python3 tests/test_undo_rule.py` prints the path it found.
- **Declared on the operator's class** (task 0585c; never a list in `lock.py` or `form_window.py`): an operator that
  must still work in the Client view says why in its own class body, `fr_client_view = "<why it is safe>"` (no line =
  refused there, as before; `lock.ALLOWED` is built from them at register, `ALLOWED_PREFIXES` stays); a dialog says
  `fr_form = "window"` (its `invoke` ends in `form_window.open`) or `fr_form = "popup"` with the reason in a comment
  (`form_window.WINDOWS` / `POPUPS` are built from them). Any other value fails `tests/test_client_view_frozen.py`;
  that test also holds today's Client view list frozen – a new allowed operator is added to its list too, on purpose.
- **Tooltips:** every button and setting has one (operator docstring/`description`, property
  `description`): first what it does, then how to use it or what happens next, in plain words
  ("Puts the ticked parts in a new group named after your search. Then pick its material
  below."). Style guide: `docs/guide/README.md`. Check with
  `tools/tooltip_report.py`; `docs/TOOLTIPS-TODO.md` lists what each lane still has to do, with
  suggested texts (delete your rows when done).
- **PC check line** (owner's rule, task 0032): a task that adds something the owner can see adds its line to
  `fresing_render/pccheck/lines/<area>.py` in the same task (task 0585d1: the area's own file – a new area, a new
  file; a helper two areas use goes into `pccheck/checks.py`) – `@line("area.name", "Title", "next", (F,), order=<a free number between its neighbours: the lines are numbered 10, 20, 30 … in run order>)` (the third
  argument is its `since`: `"next"`, the land step writes the number – task 0584c), testing the feature on a test model in `fresing_render/data/` the way a user would,
  raising with a plain reason when it does not work; a render adds `ctx.picture(...)`, a speed `ctx.metric(...)`.
  No count to raise (task 0585a): the judge wants every line id the code declares. A feature whose speed depends on
  load (big models, long animations, 4K, memory) also gets a **Heavy** line in `pccheck/heavy.py` (`modes=(H,)`, with
  `expected`, `shows`, `not_shown`; sizes from `heavy.sizes()` so the scaled-down form works). **Taking a line out
  on purpose** (or renaming it): add its old id to `tools/pccheck_removed.txt` (append only, with the task in a
  comment) – the precheck refuses a Full / Heavy line or tour stop that is gone since the branch left `main` otherwise. The owner runs the check after each update and sends
  back its text block; GitHub runs it at every push.
- **Test tour stop** (owner's rule, task 0059): a task that adds a function the owner can see adds its stop to the
  test tour in the same task – one `stop(...)` entry in its set's file `fresing_render/blender/tour_sets/<set>.py`
  (title, "what you should see", where in the side panel, the set it lives in, `shot` or `animation`, a number `check`,
  `order=` a free number between the stops it goes between – task 0585d3), set up in that set's build function
  (another test model: a new `@tour_set(..., order=)` in a new file `tour_sets/<set>.py`; a helper two sets use goes
  into the framework `fresing_render/blender/tour.py`). No count to raise (task 0585a); a stop taken out goes into
  `tools/pccheck_removed.txt` as `tour.<stop id>`; `tests/test_tour_go_*.py` run its Go and check.
  **Every tour animation gives 0 clashes** (task 0067): `tests/test_tour_clash*.py` (one test per set, task 0127)
  builds and checks every animation of every set by itself (only the clash model keeps its 6.0 mm). A new set that
  fails it has a fault in its test model or its set-up (a part left standing that the motion runs through, a shape
  in the way): fix that, do not loosen the test.
  **Version fields** (task 0199, What's new after an update; task 0584c): a new `stop(...)` says `since="next"` (and
  `changed="next"` when what it shows changed), a new `@tour_set(...)` `added="next"`. A set whose build, stops, own
  helpers or test model changed needs **nothing by hand**: the merge train (`stamps.stamp`; `tools/stamps.py --land` on
  the claim path) finds it by its fingerprint and
  writes its `changed=` and `tests/data/tour_versions.json` (no `--record` on a branch; the precheck's note says which
  sets it will stamp). A function entry says `since="next"` (and `changed="next"` when it got visibly better).
- **Function list and guide anchor** (task 0124): a task that adds a function the owner can see adds its entry in
  `fresing_render/core/functions/<family>.py` (task 0585d2: the file of its `family=`, `import_.py` for "import"; `order=` a free
  number between its neighbours – the entries are numbered 10, 20, 30 …; `common=True` / `task_ws=("sales", …)` put it in the
  task workspaces' lists, never a line in `__init__.py`; a new family is a new file + a key in `FAMILIES`) (id, title, family, panel, fold, button or setting, guide anchor, tour stops,
  PC-check lines, `since="next"` – task 0584c) and `<a id="…"></a>` above its guide section, in the same task. The precheck refuses a tour
  stop, Full PC-check line or guide section no entry names, and an entry whose anchor, panel, fold, button, setting, stop
  or line does not exist (its message says what to fix). A picture, video or 3D model on the site names its functions
  in `site/media/media.json` (`"functions": [...]`): the page links them to the guide. (The lesson rule follows with the
  lessons task, study 0123.)
- **Lesson step** (owner's wish, study 0123, task 0230): a task that adds a function the owner can see on a learning set
  that has a lesson (`fresing_render/blender/lessons/<set>.py`: today `crane`, `mill`) adds its step(s) to that lesson
  in the same task: `Step("<function id>", title, say, more=, parts=, select=, do=, done=, show=)` – `do` = the
  button's own call (`bpy.ops.fresing.…`), or for a click on the model the function the click ends in; `done` = a
  check on the scene that is **false on the plain import and true however the user did it** (compare with the import:
  it already makes a camera); the set's build in `tour.py` runs `lesson.run(scene, "<set>")` first, so View, Show me
  and Build it yourself make the same project (`tests/test_lessons.py` compares them) – and every existing stop's
  check must give the same numbers. Link it: `lesson="<set>:<step>"` on the function's entry. Run it once in Show me.
  The precheck refuses a `lesson=` that names no step or another function's step, and a step whose function is not in
  the list. A new lesson: a module in `blender/lessons/`, imported in its `__init__.py`.
- **Licence and third parties** (task 0205): the app is GPL-3.0-or-later (`LICENSE`). A new library, font, picture, model
  or sound from someone else goes into `THIRD-PARTY-NOTICES.md` in the same task, with its licence **checked at its
  source** (not from memory); one whose licence does not allow a public repository or shipping is flagged to the owner,
  not committed. A task that adds something that reaches the network updates `docs/COMPANY-USE.md` (its network table
  names file and line).
- **Counts** in labels and messages: `core/words.plural(n, "part")` gives "1 part" / "3 parts"
  (`verb()` for the verb that goes with it): never "1 parts".
- **User guide:** a task that changes what the owner sees updates its file in `docs/guide/` (its chapter;
  in 4 Motion and 5 Scene its section's file – task 0537b) in the same commit; a new chapter or section is a new file
  named after its anchor, numbered between its neighbours (`docs/guide/README.md`), and replaces the pictures of its panels
  (`tools/guide_screens.py`, test crane only). The guide is built into the release by
  `tools/build_release.py` (needs `markdown`); it opens from Help > Fresing Render user guide.
  **Its search (task 0537a):** a new section whose everyday word is not in its title adds a line to
  `docs/SEARCH-WORDS.md`; a new function adds a question to `tests/data/guide_questions.json` (it must come in the top 3).
- Commit messages say what changed and why, in plain words, and end with the attribution
  lines the chat's instructions give.

## 7. Release procedure (the merge train; the worker chat queues)

GitHub publishes the release itself (task 0020, `docs/UPDATES.md`): the merge train gives the version and merges
(task 0584e); every installed app (0.2.16 and newer) then offers the update at its next start.

1. The version is the train's: never typed by hand, never claimed by a session (the claim path – section 2's
   fallback – writes it with `python3 tools/stamps.py --land`).
2. What's new: `changes/<task>.md` while building (plain words, for the owner: first line `# <short title>`, then the
   lines; `changes/README.md`). The train turns all fragments of a train into ONE CHANGELOG.md section
   `## <version> – <date> – <title> (NNNN) · <title> (NNNN)` at the top: the app shows this text under "What's new",
   the release page too.
3. Locally the tests of what you changed ("Saving usage", section 2); the GitHub run of the branch's `[full run]`
   must be green (section 5): it runs the full suite, the real app and the Windows install. Then the report push and
   `--queue` (section 2).
4. The train fast-forwards `main`; GitHub tests `main` once more (a reuse run), then publishes the release, checks on
   Windows that an installed old version updates itself to it, and offers it to the apps. A session does not wait for
   this: **the train looks at `main`'s run** – red, its failed jobs are re-run once; still red, no new train until it
   is green (section 2, step 5). On the claim path the worker waits for it: `python3 tools/ci_status.py --branch main
   --wait` – every job green, including "Publish the release", "Windows - an installed old version updates itself from
   the release" and "Offer the release to the apps".
5. The release link (`https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v<version>`; the version is in
   `tasks/TRAIN.md`'s "landed" line – the lead gives it to the owner):
   installed PCs (0.2.16 and newer) get it with **Update now**; new PCs use the installer zip on that
   page. (Only when the owner asks for an installer in the chat – see "Saving usage" in section 2 –
   build it with `~/venv/bin/python tools/build_release.py` and send
   `dist/FresingRender-<version>-windows.zip` with short numbered steps.)
6. The project progress note `claude/render-app-progress.md`: the lead adds the entry (a worker chat cannot reach it).

**A release that raises `FORMAT`** (from the baseline on, task 0352): add its step to `core/compat.STEPS`, run
`~/venv/bin/python tools/make_compat_project.py tests/data/compat` in that version and commit `tests/data/compat/format_<n>/`
(the projects, `summary.json`, the pictures) in the same push – the precheck fails without them. Before the baseline
nothing is kept.

To try the release path before merging (only when the release machinery itself changed): push the
branch with `[release rehearsal]` in the newest commit message; GitHub makes a draft release (404 without a
key, task 0790), checks it and deletes it again. A release that went wrong: the owner can delete it on github.com (Releases →
the release → Delete); the next run on `main` publishes it again.

## 8. Things learned the hard way

- PowerShell: `$Name:` inside a double-quoted here-string is a scope-qualified variable and a
  parse error -> write `${Name}`. Every installer before 0.2.2 failed on this.
- `.bat` / `.ps1` need CRLF line endings (`.gitattributes`).
- Child processes on Windows: `CREATE_NO_WINDOW`, or every one pops up a console window.
  Python's multiprocessing cannot pass that flag, so the STEP reader starts its own helpers.
- Blender keeps a separate add-on list per app template: the template switches the extension
  on in a `load_post` handler.
- Assigning a render setting to the value it already has stops a running viewport preview:
  set only on change (`render._set`).
- `layout.panel()` folds need the full panel width (not inside a box).
- Cycles denoises on the processor by default (`denoising_use_gpu` is False): set it.
- Joint values: always through `joints.set_value` (drivers need the update tag).
- float32 rounding made ~2,000 parts look "moved" after an import: compare with `MOVE_EPS`.
- `logic.Tree(scene)` walks the whole scene: make it once per operation, never inside a loop
  (one per tree row cost 4.6 s on the EGR model). In `UIList.filter_items` and other code that
  runs at every redraw, read collection columns with `foreach_get`, not row by row.
- Part-library keywords are whole words in English, Dutch and German at once: "LINKS" is "left"
  in German and Dutch ("Abdeckung links"), "PALLET" in an automation line is a workpiece carrier,
  not wood. Check a new keyword against all three languages and the example lists in
  `tests/test_part_types.py`; measure on the EGR model which parts change group.
- OpenCascade orders some internal maps by memory address: meshing a binary copy of a part
  can give another triangle order (same triangles). Compare meshes by counts and positions,
  not byte for byte.
- Operator tooltips: `bpy.types.X_OT_y.bl_rna.description` is empty; ask
  `bpy.ops.x.y.get_rna_type().description`. A property group that defines its own `name` has two
  `name` properties in `bl_rna.properties`; the UI uses its own (the last one).
- Real-app screenshots: switch `preferences.system.use_region_overlap` off, or the side panel is
  see-through. A panel's open/closed state is kept per panel name once drawn; to picture it in
  another state, register a copy under a new name (`tools/guide_screens.py` does this).
- Blender's own Python has numpy but no Pillow: real-app tools crop and save pictures with numpy
  and ImageMagick.
- Real-app tests: `event_simulate` only queues events. An Esc sent in the same step as a modal
  operator reaches that operator (it cancelled the import); give it a step of its own. A click
  "somewhere in the side panel" lands on whatever button the layout puts there (an open
  drop-down then eats the next click): click a fixed spot such as a section's title row.
  These only showed up on GitHub because its runners start with an empty import cache.
- Windows PowerShell 5.1 started from PowerShell 7 inherits PowerShell 7's `PSModulePath` and can
  load the wrong modules: clear it for the child (`tools/ci_windows_install.ps1` does).
- GitHub caches made on a branch are only seen by that branch; caches made on `main` are seen
  by all branches. The first run of a new branch may download Blender again (about 1 minute).
- Python references to items of a collection property (`scene.fresing.joints[i]`) become
  invalid when that collection grows or shrinks: keep names (or the joint's Objects) and look
  the item up again; compare items with `==` or by name, never with `is`.
- A joint axis made from a point + direction leaves the arrow's turn about its own axis open
  (and unstable for a vertical axis). Joints riding on it (stacks, task 0011) depend on that
  turn: when rebuilding, pass the whole frame matrix (`joints.create(frame_world=...)`).
- A flat panel's visible side follows the right-hand rule of its corners: hall walls were drawn
  facing out, so a hall looked solid grey from outside and see-through from inside. Test the
  normals (`tests/test_surroundings.py`), and always look at renders from several camera spots.
- Cycles stops a ray after 8 transparent steps by default and shows black: see-through walls
  and cut-away beams need more (`scene.cycles.transparent_max_bounces`).
- 16-bit PNGs load as linear values in Blender, 8-bit PNGs as screen values: compare pictures
  of the same bit depth in tests.
- An animation without steps lasts 1 s (26 frames): a test video needs one short step.
- Blender clamps keyed and driven values of a custom property to the property's min/max
  (`id_properties_ui`): a motor needs a wide range, a follower too (its limits only warn).
- Files must work with "Auto Run Python Scripts" off: drivers are AVERAGE or *simple expressions*
  (`driver.is_simple_expression`, e.g. `a * 0.0008 + 0.1`). Blender as a Python module runs every
  Python driver anyway, and real Blender with `-Y` still runs "safe-looking" Python (`len()`,
  `max()`): to prove scripts were off, a control driver needs an attribute lookup
  (`bpy.app.version`) – see `tools/coupling_check_noscripts.py`.
- Blender runs drivers on several threads and does not always finish a *driven* value before
  another driver reads it (a follower one frame behind, 1–3 % of updates on 2 cores). A driver
  reads only plain or keyed values: each follower reads the top joint of its chain directly. The
  copy a driver writes into a custom property can be stale too: compute it (`joints.get_value`).
- Blender keeps the line breaks of an operator's docstring in its tooltip, so a docstring wrapped in
  the source showed a sentence broken in the middle. `register()` joins the lines (test:
  `test_tooltips_have_no_line_breaks`); a `description()` should return one line too.
- In-app updates: a panel's place in the side panel follows `bl_order` and, for equal numbers, the order
  of registration; a negative `bl_order` does not put it on top (the update notice is registered first).
- `wm.quit_blender` in a background Blender only closes it when the running script ends.
- An extension that reaches the network declares `network` under `[permissions]` in its manifest and
  checks `bpy.app.online_access` first.
- Blender resolves a relative `archive_url` in index.json against the address it asked (not the one
  GitHub redirected to): after "latest" moved on, that zip is gone (404). Since task 0790 the list is relative all the
  same (it works from any folder or server) and the app asks for the version's own release (`updates.package_url`).
- manifold3d only accepts writable NumPy arrays: arrays read back from a Manifold (`to_mesh()`) are
  read-only, so copy them (`np.array(x)`) before building a new `Mesh`.
- Milling keeps everything it needs in the project, but writes the workpiece mesh on every frame
  change (frame handler): never hold a Python reference to that mesh across frames; look it up
  through `scene.fresing.milling` each time (undo replaces the datablocks).
- "Build animation" remembers how things looked when it was first built (visibility, camera) and the
  render queue builds again: hide parts and set the camera *before* building, or the queue shows them.
- A child object is not hidden with its parent. Decals (task 0024) hide through plain MAX drivers on
  their part's `hide_render` (work with scripts off, in animations and in the queue), and `logic.Tree`
  leaves them out, so hiding a subassembly never hides a decal on its own in the view.
- Writing a small mesh with `from_pydata` + `normals_split_custom_set_from_vertices` took ~0.15 s even
  for 1,600 triangles; `foreach_set` + a `custom_normal` point attribute (as `build._new_mesh`) is
  many times faster – it matters when a mesh is rebuilt while the mouse moves.
- Real-app tests: a mouse-wheel step is one PRESS event (no release); a modal operator should act on
  `event.value == "PRESS"` for the wheel, or a simulated PRESS+RELEASE counts twice.
- Property definitions (`update=`, `get=`, `set=`) in a file with `from __future__ import annotations`: Blender
  evaluates them while the file is read, so the function must be defined *above* the class. A lambda calling a
  function defined further down raised NameError ("Show joint arrows", 0.2.19; test
  `test_show_joint_arrows_toggle`).
- A new or newly parented object has no world matrix until the next update (`matrix_world` is still the
  identity): when building a chain of new empties, pass the parent's world matrix yourself
  (`cylinders._place(..., parent_world)`); the rod's empty first landed twice as far out.
- Undo/redo after "Build animation" called from a script (no undo step of its own) crashes Blender
  5.2.3 (also without milling, found 5 Nov 2026). Real-app tests call operators like a button
  (`"EXEC_DEFAULT", True`), which pushes the undo step.
- Building an animation again (task 0852b): a camera made active after the last Build is the user's choice and the film
  uses it – Build notes the camera it left active (`animation.LEFT_CAMERA`), so its own cuts and rides are no choice and
  nothing drifts. A film with Camera steps still starts from the camera it remembered at its first Build, one with a
  start scene from that scene's: to give a built film with Camera steps another start camera, `animation.clear_keys(scene)`
  first, then set the camera, then build. Ask `animation.film_camera(scene, a)`, never `scene.camera`, which one it is.
- Blender as a Python module draws no text strips after `read_factory_settings()` once it has drawn some (found
  in 0018, 0025): a pytest that draws text (sequencer text strips) runs in a process of its own
  (`fresh_process` in `tests/test_video_labels.py`). Animated sound volume (keyframes) IS honoured in an MP4's
  audio, animated strip opacity is not.
- A text strip draws its own box, so a label's box is as wide as its text: only the box's centre is certain, the
  line ends under the box. Blender has 128 sequencer channels (`video.CH_*`).
- Geometry Nodes "Collection Info" with Separate Children orders the children by name: chips pick their
  shape by instance index, so the shape objects are named "FR chip 000", "FR chip 001" … in that order.
- Transforms set in a `depsgraph_update_post` handler (mechanisms) are evaluated at the *next* update, and nothing
  asks for one: the view lagged a step behind until the mouse moved (found by `ui_test_linkage.py` on GitHub). The
  handler starts a one-shot timer that updates and redraws the 3D views. A script or test that reads `matrix_world`
  must update twice (`tests/test_linkages.py` `update()`), or call `linkages.refresh_all` first (poses do).
- Two-answer formulas (a circle meets a circle or a line) keep their branch by prediction from the last two
  steps: scale the prediction to the step size (a half step during a bisection otherwise jumped to the folded
  scissor), and with fewer than two steps of history keep the same side – near-flat scissor arms move further per
  step than the two answers lie apart.
- A line left after a `return` inside an `if` is never run: 0.2.25 lost two checks of `joints.check_members` that
  way (no test failed). New checks get their own test.
- Way covers (0034): a section's slide joint is created in a loop that grows `scene.fresing.joints`, which
  invalidates any `JointItem` held across it (`make` kept the axis item and lost its frame): keep the joint's
  name or the objects, look it up again. Ratio and limit comparisons use 1e-6: Blender stores them in float32,
  and a changed value calls `set_follows`, which takes a built animation off.
- Inventor adds a version to part names ("Section 1 v8"): match test-model parts by name or `name + " v"`.
- Blender 5.2.3 writes 0 instead of a driver's result when that result is a small positive number (below about
  1e-4: a slide joint 0.05 mm from its CAD position sat exactly at it; found by task 0026). Joint motion drivers
  never give a small number: they work out value + `joints.BIAS` and a generator modifier takes it off again
  (`joints._add_driver`, `_write_one`; task 0350a took the load-time fix of older projects out). Any new driver
  whose result can be near 0 needs the same.
- G-code keys sit at fractional frames (every move's start and end): a step's last key can land inside the frame
  after its rounded end; `animation.bake` stretches `frame_end` to it.
- Chips are worked out from the bits' paths, never by stepping through frames: the bake must not call
  `frame_set` (it also runs inside the frame handler). The workpiece's place at every frame is read
  along with the paths (`machining.sample` stores it as `fr_wp_m`).
- GitHub Actions skips a job when any job further up its `needs` chain was skipped, even if its own `needs` are
  green, unless its `if:` uses `!cancelled()` (or `always()`) and names the results it wants. The release check
  was skipped after a docs-mode run that way (task 0036). A job behind the verdict needs
  `!cancelled() && needs.<job>.result == 'success'`.
- Blender 5.2.3 corrupts its memory when an array ID property gets a NumPy array of **another length**
  (`ob["x"] = np.zeros(250)`, later `ob["x"] = np.zeros(2000)`): "free(): invalid size" or a segfault a little later,
  wherever the next big allocation happens (milling crashed this way, 0037/0038). Store arrays only with
  `blender/idprops.store_array` (deletes the key first); `tests/test_idprops.py` refuses `["…"] = np.` in `blender/`.
- In a background script nothing reads the milling path after Build (`machining.mark_stale` only schedules a
  re-read in the UI): call `machining.sample(scene)` yourself after building or changing the motion (0037).
- A tool's tip read from its mesh can lie a few hundredths of a mm beside the axis its spindle turns about (fluted
  points are not round; a joint is made on another face). Turning, it went round in a circle and left the program by
  up to twice that (0.065 mm in 0037/0048). `machining.on_turning_axis` puts the tip on the turning joint's axis
  (`gcode._rest_tip`, `detect`, `sample`); test with a spindle joint 0.06 mm off (task 0049).
- An object hidden in the viewport (``hide_viewport``, as tool copies are between their keys) is not evaluated:
  its ``matrix_world`` is stale. A test that compares a hidden copy with a visible one works its world matrix out
  from the parent's: ``parent.matrix_world @ matrix_parent_inverse @ matrix_basis`` (task 0064).
- `actions/download-artifact` with `run-id` + `github-token` (and `actions: read`) takes another run's files: a
  reuse release ships exactly the installer that was tested. Job-level `permissions` replace the workflow's.
- Blender's `BVHTree.find_nearest` / `find_nearest_range` are millimetres off on long thin triangles (draft meshes have
  faces 1 m long and 2.5 mm wide; a point lying on one was reported 0.7 mm away, and the range search skipped the face
  at 2 mm). Cut long faces into short ones before a nearest-point tree (`core/clash.split_long`), and build the tree
  round the mesh's own centre (32-bit numbers; parts drawn metres from their origin lost the micrometres a ray needs).
- The app-made tool copies (task 0040) are meshes of several pieces with faces turned both ways: an inside/outside
  test that trusts the face normals goes wrong on them (`clash.Mesh._orient` turns them right).
- "Build animation" first puts back the visibility (and pose) it saved at the *previous* Build: a part hidden after
  that Build shows again. Clear the keys, then hide, then build (found in the clash tests).
- A copy of a part (`ob.copy()`) keeps `fr_cad_basis`/`fr_rest_basis`: a pose or a start scene puts it back on the
  original's place. Give it its own basis when a test moves it.
- `FCurve.update()` merges keys less than 0.01 frame apart (the later value lands on the earlier time). A G-code
  program squeezed into a short video has moves that short: a lift, a move over and the way down became one straight
  cut through the part (found by task 0029). `animation._write` sorts and recalculates handles instead
  (`keyframe_points.sort()`, `.handles_recalc()`); test `test_keys_close_together_are_kept`.
- Geometry Nodes objects that are only drawn (the toolpath tubes, chips, coolant) are worked out again at every
  `frame_set`: reading the milling path of a 7,000-move program took 67 s, 1.2 s with them hidden while it reads
  (`machining.sample` does that).
- An inside test that trusts the nearest face's normal fails beside a sharp outer edge: the face whose edge is nearest
  can point away from the point (the cut end of a U-shaped claw), so a point 15 mm *outside* read 15–60 mm inside
  (task 0067: 18 of the double arm's 27 rows). `clash.Mesh._inside` decides by the normal only when the point lies
  straight below the face (`FACING` 0.999), else by rays (`tests/test_clash.py`, a knife-edge wedge).
- The clash check found that the test tour's "Boom up" turned the boom down through the base (the joint axis from
  `axis_from_hit` pointed along +Y): fixed in 0065. Run it on a new tour set's animations.
- A STEP part whose shape is several solids (a compound of boxes) came back from the importer **without its colour**
  (OpenCascade's writer puts the colour on each solid, the reader on sub-shapes): its frames rendered in the group's
  default colour (task 0076). Task 0759 fixed it for every file (`step_reader._face_colours_of`: a body's colour goes
  to its faces – face > shell > solid > part, all one colour = one coloured part; `step_meta.scan` the same); our own
  test models still make every part one solid (`fuse`, a pipe swept along a route) and
  `fresing_render/demo_model/geom.write_step` still refuses anything else. Supplier-style files:
  `tools/make_test_composite.py` → `test_composite.step` (bodies, surfaces, inside-out patches, a curves-only part).
- Loose patches (faces outside any solid) are put one way by the reader (task 0759, `step_reader._open_sides`): faces
  that meet along an edge (matched by points, `EDGE_ROUND_MM`, so patches with their own edges count) must run that
  edge opposite ways; a closed set goes outwards, an open sheet the way most of its area points. A part whose faces are
  all in solids is never looked at (one `TopExp_Explorer(…, FACE, SOLID)`).
- A Child Of constraint made with `constraints.new("CHILD_OF")` sets its inverse to the target's place at its first
  evaluation (`set_inverse_pending` is on): the model stayed where it was at that frame and moved only by the
  difference (task 0085). Switch `set_inverse_pending` off and keep `inverse_matrix` the identity.
- A ruled loft between hull stations meshes light (0.3 M triangles at Normal); a smooth loft of the same stations gave
  1.4 M, because Normal caps the facet gap at 0.5 mm on big parts (task 0074).
- `cameras.add_camera` sets the camera's rotation mode to quaternions: setting `rotation_euler` afterwards does nothing
  (the demo's saved cameras looked away from the vessel). Place a camera with `matrix_world` (task 0077).
- `clash.split_long` cut every face longer than 25 mm by halving it at its longest edge: a sliver 60 m long became
  3^10 pieces, a vessel's deck and hull billions, and the clash check ran out of memory. Since task 0077 a long thin
  face is cut into a strip (about 2 x length / 25 mm pieces), a wide face stays whole, and a mesh past
  `MESH_BUDGET` is cut coarser.
- `joints.create` and `joints.set_follows` each updated the whole scene once, even inside `joints._batch`: 0.1 s per
  call on the 1,250-part demo vessel, 67 s for its 415 joints. Since task 0093 a batch updates once on the way in
  and once on the way out (2 s); inside it, read places with `joints.world_of(scene, ob)`, never `matrix_world` of a
  joint empty made in the same batch (still the identity: a stacked joint landed metres off).
- A model's **root** is never a free move (task 0093): `joints.free_moves` / `apply_free_moves` skip it, so a model
  (or a second copy) moved or turned by its root keeps that place through Build, poses, saved scenes and updates.
- The clash check's step between two frames (`core/clash.screw_between`) reads the turn of a body from float32
  matrices with `acos`: when a body turns very slowly while it moves a lot (a slide on a vessel whose sway is at a
  turning point, a cylinder whose angle stands still) that turn is off by ~1e-4 rad and the in-between place by up to
  centimetres: false rows of 1–2 mm (task 0091). The demo's test checks with the sea at rest (`vessel_motion.at_rest`),
  and a cylinder's base pin nearer its hinge than its rod pin keeps its angle moving (clash lane open point).
- A part that rides on something travelling far (the D-quadrant onto its handler) must ride on the thing that will
  carry it later: the travel rides on the handler's tilt, so once on the handler it tilts with it (task 0091).
- With vessel motion on, everything moves: a roller turns in place against the *deck*, not the world. The clash check
  looks for a turning part's carrier among the biggest bodies its box meets too; sorted smallest first, the deck's
  body was cut off and no roller was held (task 0092).
- Geometry Nodes in Blender 5.2 (task 0058, first seen in the 0075 study): a modifier input is
  `mod.properties.inputs.<identifier>.value` (not `mod["Socket_1"]`), the identifier comes from
  `node_group.interface.new_socket(...).identifier`. Geometry *made* by nodes has no material slot: it renders white
  until an (empty) Set Material node gives it slot 0, which the object's own slot then fills. Object Info "Relative"
  copies and transforms the whole source mesh for every user (0.37 ms per hose on a 195,000-point shapes mesh): read it
  "Original" and bring only the sampled points into the object's space (Self Object → Object Info → Invert Matrix →
  Transform Point: 0.055 ms). An object hidden in the view that a modifier input points at *is* evaluated.
- A tube through a hose's solved points needs the end direction built in: a 33-point polyline swept as it is shows
  kinks of ~11° and ends tilted ~1°; `flex.py` adds a point on the first and last piece and sweeps a spline (35 drawn
  points, `flex.DRAWN`).
- A slack hose between fittings that are not in one plane often has two shapes (wound left or right). A solver that
  only sees one frame picks the lower energy and so jumps once along a motion; Build solves the whole animation at
  once and keeps one shape (`core/flex.solve_motion`). Live posing still shows the one-frame answer.
- A box tree built from a Z-order (Morton) sort has nodes that jump across the model (a block of the sorted list can
  straddle a big boundary: a node as long as the whole rope). Halving at the median of each node's longest side, all
  nodes of a level at once (one sort per block), gives compact nodes and is just as fast (task 0092).
- The Principled BSDF stretches the highlight **along** its Tangent (measured in 5.2.3: 16 px along, 6 px across at
  Anisotropic 0.8). A milled or brushed face stretches it *across* its grooves: feed the direction across them
  (task 0061; 0046's brushed and ground looks feed the brushing direction – the wrong way round, still open).
- Manifold gives a face that lies on two solids to either of them: a deeper pass along the same wall takes over the
  whole wall (no line where the depths meet – the marks draw it from ``Moves.step``), and a move straight back out
  shares its faces with the move before it (``Moves.owner``).
- Booleans leave needle triangles (three points on one line; 239 of 2,220 on the milled test block). Their own
  direction is rounding noise, and Blender's smooth-by-angle mixes it into the flat faces next to them: dark facets in
  reflections. The milled mesh gets its corner normals from ``core/cut_normals.py`` (a corner-domain ``custom_normal``
  attribute, written with ``foreach_set``).
- A per-face attribute (FACE domain, FLOAT_VECTOR) is read in a material with an Attribute node of type GEOMETRY, in
  Cycles and EEVEE: no image, no driver. ``Mesh.clear_geometry()`` takes the attributes with it.
- Setting a scene's render engine (``scene.render.engine = "CYCLES"``) while a material-preview render runs froze the
  real app: Blender waits for the preview's thread, which needs the Python lock the script holds (task 0099). A
  temporary scene for baking is a copy of a scene that already renders with Cycles (``web3d.Baker``).
- Cycles bakes one object at a time over the whole target image: 8 bake planes into one atlas took 18 s, the same
  quads as one object 3–5 s (task 0099).
- A driver on an **object's custom property** does not make Blender work out that object's Geometry Nodes again
  (measured: a 32,000-point tube, 0 ms per frame), and a material reads the property with an Attribute node of type
  OBJECT, in Cycles and EEVEE: a pattern that must move every frame (the cable's stripes, task 0078) moves by such a
  driver, never by changing the geometry. A node tree with a Scene Time node is worked out at every frame: a shape
  that stands still gets a tree without one.
- Geometry Nodes 5.2: the Capture Attribute node has a ``Selection`` socket at index 1 – address sockets by name
  (``cap.inputs["len"]``), or the value goes into the selection and every point reads 0 or 1 (task 0078).
- `flex_fit.tube_centreline` cuts a tube at most 1,024 times: on a 300 m cable its line was 0.46 m off. Long cables
  are read in overlapping pieces (`core/paths.centreline`); where two pieces meet, drop only the overlap – dropping
  every later point "behind" the seam lost the part of a rope that turns back over a sheave (found by the independent
  tester of task 0078, not by the author's tests).
- "Round all the way" judged from a mesh's corners fails on real parts: a plain cylinder has corners only at its ends,
  so a drum with one anchor hole had a slice with only that hole's rim and counted as "not round". Judge by the
  triangles' share of the turn (`core/paths.is_round`).
- A joint that moves nothing (`joints.create(..., allow_empty=True)`: a cable's speed, the demo's "Cable travel") was
  dropped at a model update ("its moving parts are no longer in the model") with every coupling to it:
  `joints.rebuild_from_specs` keeps a joint whose spec has no members and no riders (task 0078).
- GitHub's test machines cannot start EEVEE (no GL context): a test that renders with EEVEE checks something else
  there instead of being skipped – each pytest group allows one skipped test (`ci_pytest_summary.py --max-skipped 1`).
- Blender merges the keys of a **driver's** F-curve that lie closer than 0.01 too (not only animation keys): a drum's
  climb pieces 7.7 mm of payout apart lost 60 of 250 keys and the drum came out 2° off (task 0080). A table coupling reads
  its leader x 1000 when keys lie closer than 0.02 (``joints.table_keys``).
- Geometry made by nodes brings its own empty material slot: a material on the object's own *mesh* (slot link DATA) is
  then lost and the shape renders white. Link the slot to the OBJECT and put the material there (``spool._materials``),
  as the CAD parts have it.
- A Geometry Nodes modifier costs per object even when it does next to nothing (task 0079, 4-core web machine): a
  pass-through modifier ~0.007 ms per object per frame, moving the object's own geometry (positions, custom normals,
  bounds) about as much again. 146 track parts: +2.3 ms; the demo's 432: +7 ms. A per-part tree of 45 nodes cost
  hardly more than one of 10: work out what all parts of a track share once, on one object (fields over one point
  per part), and let each part only pick up its matrix (``Sample Index`` of a FLOAT4X4 attribute).
- A FLOAT4X4 attribute is written column by column (``attributes.new(n, "FLOAT4X4", "POINT")``, ``foreach_set`` of
  ``M.T``). FloatProperty is 32 bits: a loop length of 2.2 m reads back 2.1999998 (compare with 1e-6).
- A sprocket turns one tooth per link of chain, θt / p radians per metre (θt = 2·asin(p / 2R)), not 1 / R: 2.6 % apart
  on 8 teeth, so the teeth drift through the links (task 0079). With rigid links kept one pitch apart on the loop, the
  next link's pin lies a fraction of a mm off where a link straddles a run and a wheel (polygon effect; 0.4 mm on 10
  teeth of 100 mm). Joint values are 32-bit: ~1 mm at 10 km of cable, 2 mm at 28.8 km.
- A part turned by a small angle lands near itself whatever its shape: a roller with a flat or a wheel 2 mm off its
  centre, turned by 1/720 turn, landed within 0.25 mm and was taken for a part that repeats – their clashes were
  missed (found by `tests/test_clash_turning.py`, task 0110). A turned point must land within a share (2 %) of how far
  the turn moved it (`core/clash.repeats(rel=)`), and the symmetry is read from the sharp corners only
  (`symmetry_order`): round faces fit any small turn.
- Looking for a gap (`separation`) costs 5–25 ms; testing two small parts point by point 0.2–2 ms. A search for every
  pair made the PC check's Heavy machine (3,000 tiny parts) 7 x slower, and the demo's drop cradles (frames a few mm
  apart) slower too. Small parts look for a gap only once their tests have cost `SEP_AFTER` faces since the last
  search (counted in faces, not seconds: the same scene must give the same rows), task 0110.
- A grid seen along an axis (`unround_band`, 64 cells, points 1/60 of the part's size apart) is far too coarse for a
  part 24 m across: every drive part beside the demo's rim fence looked close to its posts. Look only at the part's
  surface where the other part can come, a few mm apart (`local_points`, task 0110).
- A carousel's joint may turn about an axis that points down: "layers grow along +z" then needs the spool's frame turned
  over (``FRSpool.zsign``), else the coil is read upside down (683 m instead of 28.8 km on the demo's carousel).
- The demo's checks grew to one file of 35 min on GitHub (a job near the 40-minute limit; task 0145), each check
  paying for the ~5 min make of a file that held them all, and the clash check making it again. Make a shared,
  expensive set-up once per run and hand it to the jobs (`tests/demo_made.py`, an artifact between jobs); split the
  checks into files by topic. A saved project may hold absolute paths (its model files, its cache): unpack such a
  hand-over at the same path it was made at.
- A test that is longer than the others sets the length of every run. Task 0108 split the demo's clash check (13 min on
  one core) into windows of frames in 4 processes (`tests/clash_windows_child.py`). Each window must take the whole
  check's decisions: start overlaps at the animation's first frame, which parts turn in place (held still) and which
  pairs are checked once per turn. A window that decided these alone from its own frames was still right but three
  times slower (it tested a spoked sheave against its rope at every moment). GitHub's 4-vCPU runner gives about 2x for
  4 busy processes, not 4x: share the set-up (read once, hand it over in a file) rather than repeat it per process.
- Open-source CAD was not drawn to move (task 0112). Thor's Assembly4 frames say where two sub-assemblies meet, but
  which of a frame's axes is the hinge differs between its sub-assemblies (the elbow's is Y, the others Z): a joint
  axis read from CAD is checked by round faces on **both** sides of the hinge (the forearm's own round body made the
  wrong vertical elbow axis look right from one side). The CEB press's drawer is 1.6 mm wider than its way, the
  plates above reach 3.4 mm into it, its cylinder sits 1° off level and the main cylinder 11 mm off the chamber: run
  the clash check on a converted model before trusting it, and slide a part along its rails, never along a tilted
  cylinder that pushes it (it sank 2.3 mm into the frame). A one-piece toothed belt cannot run round a turning
  pulley: a belt inside the machine is hidden for good (the app's "excluded"), and said so.
- An animation's start scene (its saved shot) stores the light look, surroundings and weather; Build puts them back.
  Set the look first, then save the shot (the render kit saves it again after setting the weather, task 0112).
- The product video re-times an Assembly sequence step from its parts (``sequence.prepare``): to shorten one, scale
  ``seq_part_time`` too, not only start and duration.
- Blender's matrices are float32: 136 m up (a wind turbine's rotor, task 0116) two parts of one rigid body differed by
  3e-5 m, more than the clash check's 2e-5 m rigid tolerance, and the shaft and generator of one body were checked
  against each other (1.5 mm "clashes" where their faceted round faces touch). `core/clash.rigid_groups(reach=)` allows
  4 float32 steps of the parts' distance from the origin.
- The IEA 15 MW turbine's CAD blades are drawn for a rotor that turns anticlockwise seen from the front (the leading
  edge, found as the thick end of the chord, points that way); real turbines turn clockwise: `iea15.py` mirrors them.
  Three blades share one shape: name each occurrence (`stepout` sixth item) or the importer calls all three "BLADE 1".
- A queued render in a test costs the app's work per frame (milling, chips, air: 12–17 s per frame for a 270 px draft
  whose picture alone takes 4 s), and the same test takes 290–630 s on different runs: a smaller picture saves little.
- Faces on one axis line share ONE axis with the line's largest radius (`fr_axes`, what joints / paths / tracks read);
  a face's OWN radius is `fr_axis_radii` (one per `fr_axis_faces` triple, `core/axis_radii.py`): read that for a size
  shown to the user (a padeye's Ø76 bore on its R120 end's line read "Ø240" before task 0608).
- The PC check had its own boom joint without the tour's axis flip: +30° turned the crane's boom DOWN (older than 0122;
  with the new luffing cylinder it pulled the rod out of its barrel – found by the independent tester). It now uses
  `tour._boom_joint`. Share such set-up helpers instead of copying them.
- A real-app click lands on a whole pixel: on a face seen at a low angle one pixel spans more than 2 mm. Compare with
  the ray through the clicked pixel (`ui_test_app2.py` stack check), not with the ideal 3D point.
- The STEP writer is not byte-stable (time stamp, entity order): re-running a maker changes the file; copy it to both
  `tests/data/` and `fresing_render/data/` every time (the copy check is byte for byte).
- When a value is set from Python and a follower's motion has two drivers (its value copy `["fr_value"]` and its turn),
  Blender 5.2.3 now and then leaves the driver-written **custom property** one step behind – in the evaluated copy and
  sometimes in the original – while the turn is right (task 0127: 11 of 40 runs of `test_table_moves_the_follower`'s
  loop; a bare case of two objects, the leader with a driver on itself, 17 of 3,000; keyed values played as frames: 0).
  Never test or read a follower's `motion["fr_value"]`: read `joints.get_value` or what moves the part. The panel still
  shows that copy for a follower (Motion lane open point).
- A test that is near its time box on a 4-core machine times out on a busy GitHub runner: give each piece its own box
  (`tests/test_tour_clash.py`: one test per tour set, each builds only its own project, task 0127).
- **Why tests failed at random (task 0791, 914 runs of 11–21 Dec 2026).** (1) A real-app test's step timer counts from
  the step's START: a slow screenshot ate the whole wait and the check ran before the window was drawn. Wait for the
  thing itself: the step returns "again" while `ui_wait.more("what", ready)` (`tools/ui_wait.py`; a wait
  that runs out fails the test by itself – a slide that never came to rest passed every check). (2) A new project opened inside a save handler (`save_post`) stopped Blender (exit 139, 10 of 20 runners): the
  scene being saved was freed under it. What must follow a save runs from a timer, or after the save call in a
  background run (`project_name.go_on_pending`). (3) A test that sets an environment variable takes it away again: the
  next file in the same worker fails. (4) Made-up data with a fixed date grows old (the inbox drops jobs after 30 days).
  (5) Random salt in a check "holds no digits" fails by chance: fix the salt. (6) A test waits for a queued render with
  `tests/queue_wait.py`: its limit fits the 15-minute job and the renderer's log says where it stood; every pytest
  piece prints where its threads are 90 s before the job's limit (`tools/ci_shard.py`). (7) The first start of a browser
  on a fresh machine takes 2–42 s, every later page at most 6 s (`web3d_env.wake`). (8) A window or editor known by its
  memory address (`as_pointer()`) is taken for the closed one that stood there: add its screen's `session_uid`
  (`project_name._key`; a user's second Save window kept "Untitled").
  (9) `scene.render.engine = "CYCLES"` on a scene that has it already still waits for a running material preview, and a
  Cycles preview waits for the Python lock: a second import froze the app. Always `render._set` (`tests/test_ci_waits.py`).
- Never key a cache that outlives a project on a datablock's memory address (`as_pointer()`): after a project is opened,
  a new mesh of the same size often gets the old one's address. `gcode._rest_tip` did, and the PC check's 4-axis tool
  got the 5-axis tool's tip (same name, mesh name and point count, 40 mm apart): the bar was left uncut on 3 GitHub runs
  (task 0127). Key on the content (`gcode._shape_sig`) and drop such caches in `load_post` (`gcode.forget`). Tests that
  clear a module's cache by hand before each model hide this: the PC check opens many projects in one Blender.
- A pass through the frames that reads a few objects' places (`flex.read_places`: Build's pass for hoses and cables)
  paid for the whole scene: ~12 ms a frame on the demo, 54 s for its 3,806 frames. Blender works out a hidden object
  only when something shown depends on it, so the pass hides everything the read objects do not depend on
  (`flex.depends_on`: parents, constraint targets, the objects drivers read) – and mutes its visibility keys meanwhile:
  Build keys `hide_viewport` for Show / Hide / Fade, and a key showed a hidden object again at every frame (task 0159:
  31 s, the places bit for bit the same). What is left (~7 ms a frame even with every object hidden) is Blender's own
  update of the scene's ~400 datablocks.
- NumPy costs ~1–2 µs per call however small the array: a bisection of 64–128 rounds on arrays of ONE moment (posing a
  cable into the sea solves one moment, many times per step) took 2.8 ms a catenary, the same on plain floats 0.4 ms
  (`core/catenary.SMALL`, task 0159). Keep the array form for many moments (Build) and give one moment plain numbers.
- A carousel's layers alternate: layer 1 is wound from the core outwards, layer 2 from the rim inwards … The demo's route
  leaves the partly paid-out top layer at its innermost turn, so that layer must be an even one (an odd number of full
  layers): with 24 full layers the top layer ran the other way, paying out moved the cable towards the core and it left
  the arch's guide-cage rollers (found by the demo's joint-sheet check, task 0159).
- Everything a re-bake after Build reads must be read as Build reads it – from the animation's first frame (task 0160):
  the cables were (`flex.at_first_frame`), but the sea itself, made again when its state changed, measured the model at
  the frame shown (0.24 m lower waterline and other wave phases at the demo's last frame). `world.apply` makes a built
  animation's surroundings at its first frame. A solver warm-started from the LAST Build's numbers (`paths_sea._hang_of`
  `prev`) made two Builds differ: along an animation each moment starts from the moment before
  (`core/catenary.hang_off_steady`), never from an earlier Build.
- A `name` that other settings refer to needs an update callback that tells them (task 0160: a renamed cable left its
  drum without a cable). Blender gives no old value: keep it in a hidden property (`FRCable.name_was`).
- A push to `main` that changes only `TASKS.md` / `tasks/` starts no run, and a run started by hand (workflow_dispatch)
  tests but never publishes a release (task 0173: the fast-forward's run failed on a TASKS.md table row, the fix was a
  task-list-only push, so no release followed). Check `python3 tools/ci_precheck.py` before pushing to `main`; to get a
  release after such a fix, push a documents change on top of the green commit (a docs run, then the release jobs).
- A label's or caption's place: shot 8's captions cover the lower ~20 % of the picture, and the sea surface outside the
  cut-away hides what lies on the camera's side of a cable under water (task 0173 framed the ROV on the far side).
- Two surfaces that lie within micrometres of each other, joined by a boolean, make a mass of slivers: the height map
  over "Finish at the CAD part" gave 34,000 extra triangles on the toolpath test model (task 0167). Keep one of them
  clearly on one side (the map is lifted 12.5 µm over the part where it came down onto it, `HeightMap._lift`); a face
  lying in the block's own top plane likewise got slivers of the top named after a move.
- A test that fails "at random" on GitHub but always at the same frame is not a race: it is the processor (task 0184).
  GitHub's runners are a mix (AMD EPYC 7763 / 9V45 / 9V74, several Xeons); the tour's spool stop failed on every EPYC
  7763 and nowhere else. A direction taken from a straight of length nothing (a guide touching the coil) is rounding
  noise and differs per CPU; take it from what has a length (the arc). Find such a case with a temporary workflow that
  runs the case on many runners at once and prints `lscpu` with the numbers (task 0184's branch history), not by
  repeating it locally – here no load, thread count or hash seed changed one bit.
- Blender keeps a panel's open / closed state per panel name once drawn, and an add-on cannot set it (task 0062):
  "sections start folded at every start", "a tab opens its section" and "a lesson opens the fold" are only possible
  with the app's own title rows (`HIDE_HEADER` panels; sub-panels of such a panel work, three levels deep). A `poll`
  put on a panel class after it was registered is ignored: put it on before (`panels.install`).
- A side-panel panel shown with `layout.popover(panel=...)` is asked its `poll` like in the side panel: a panel that
  hides when its section is folded would grey out its popover button. The Make list has small popover panels of its
  own that draw the settings panel's body (`panels.body_of`), with `ui.popover_width()` so texts wrap at the
  popover's width.
- Replacing `TOPBAR_HT_upper_bar.draw_left` (or a menu's `draw`) changes Blender's own UI without deleting anything;
  the top bar is no area of the screen, so it redraws only at the next window redraw. A key in an add-on keymap whose
  operator's `poll` is False passes on to Blender's own key – a lock can swallow Delete / Tab only while it is on.
  Simulated keys reach nothing while the splash screen is open: send Esc first.
- A header row's state is right-aligned only when the label sits directly in a row with `alignment = "RIGHT"`
  (`header_status` sets it on its own row): a default row nested in a right-aligned one is drawn left.
- Blender saves changed preferences when it closes. A real-app test that switches `use_region_overlap` off (or
  changes the UI scale) and does not put it back changes the NEXT test in the same settings folder: its clicks in
  the view, worked out with the overlap on, missed (task 0062: the cables test failed only when it ran after the
  highlight test). Put preferences back in the last step.
- The app's own projects (test tour, demo, PC check, self-test, site kit) start with `read_homefile` and so take the
  user's preferences: the default template (set aside there since long) and, since 0062, the default workspace – a
  user who starts in the Client view would get a locked PC check. They call `workspaces.use_all(scene)`.
- An object made while the Client view's lock is on gets its lock mark at the next scene update – before the code
  that made it has set its own `hide_select` / `lock_*` (an import locks its parts in place a little later). The
  unlock puts such objects (`lock.NEW`) as the app itself leaves them, not as they were at that moment.
- A browser without a window with `--virtual-time-budget` (`core/web3d_env.read_page`) jumps its clock ahead whenever
  the page waits for something nothing holds (work off the main thread, the graphics process starting) and then writes
  the page out as "loading": the PC check's `web3d.small` failed 5 of 6 times on a web machine (task 0062), and on
  GitHub's Windows now and then (5 tasks; the whole line took 5–6 s for a 20 s clock). A `fetch` under way holds that
  clock (busy work still uses it, 1:1, and each fetch a few ms). Task 0242's stage marks (a copy of the page writing
  `data-fr-stages` on `<html>`) showed that on Windows 0.5–3.7 s of the clock went by before the hold started – it sat
  at the end of `fr_page.js` – and the hold stopped at "ready", before the first picture the checks read. The hold is
  now the page's **first script** (`_HOLD` in `web3d_env.py`) and lasts until the first picture is drawn (self-test:
  both answers); `read_page` opens a page still "loading" once more with a 60 s clock (`tries`, `tries_note`). A page
  waiting on a read that never ends (a stream) keeps the clock stopped for ever: a time-out, not "loading".
- A mesh can be closer to the exact surface and look worse: vertices put halfway along a rounded strip, at different
  distances from the wall on straight and diagonal edges, drew a saw-tooth in the shading, and a vertex put into a long
  strip triangle made a fan that leaned across it (task 0167). Look at a small render of a changed surface, not only at
  distances.
- Real-app tests under xvfb: the first click into the side panel after the app started is eaten (it only gives the
  region focus); the click after it works (task 0181: the favourites bar's button was never pressed until the test
  clicked the panel's empty top edge first). A direct operator call worked all along – compare with one when a
  simulated click seems to do nothing.
- Web page handles dragged on the 3D view (task 0218's slices): a capture-phase `pointerdown` listener on the canvas with
  `stopImmediatePropagation` runs before OrbitControls' own listener on the same element, so the view does not turn and
  no click is counted; tests drag them at their screen points (`partTools.handles()`) in a window wide enough that the
  tool panel (top left) does not cover them.
- A script cannot set a region's width (`Region.width` is read-only; task 0260). The 3D view's toolbar region keeps
  its width in `ARegion.sizex` (16 bits, px at UI scale 1): `ui_left.sizex_address` finds it next to the region's own
  width and height, type 5 (TOOLS) and alignment 3 (LEFT), checks it against the width on screen, and only then writes
  it; switching `show_region_toolbar` off and on makes Blender take it at once. A panel drawn by a base class
  (`VIEW3D_PT_tools_active` draws with `ToolSelectPanelHelper.draw`) is found in its draw list by the base's name
  (`quiet._own`).
- Windows PowerShell 5.1 reads a `.ps1` without a byte-order mark in the PC's code page: one "–" in a message of the
  uninstaller became "â€“", whose last byte is a typographic quote that ends a PowerShell string, and the whole script
  failed to parse (task 0217). Installer files stay plain ASCII (`tests/test_toolbox.py`
  `test_the_installer_files_are_plain_ascii`); `tools/ci_windows_install.ps1` runs in PowerShell 7 and may hold accents.
- Blender 5.2.3 crashes (segfault) when a 3D view's settings are SET (`show_region_toolbar`) after an area beside it
  was closed with `screen.area_close` and before the window was drawn again – also when the window had been drawn
  before, also after `wm.redraw_timer`; reading is safe. Closing areas inside a `load_post` handler crashed too (task
  0221). Change screens from a timer, and set nothing on a 3D view until a draw handler has run (`editors.settled()`):
  every timer that tidies the view after a load waits for `editors.busy()` (`ui_header._tab`, the test tour's
  `ops_tour._go_pending` – it crashed `ui_test_tour.py` on GitHub –, the Set-up window's split, which otherwise measured
  the view before the column was closed). Closing the column makes BOTH the 3D view and the timeline under it grow.
- Replacing a menu's or header's `draw` (`cls.draw = f`) drops every function other add-ons appended or prepended:
  Blender keeps them in a list on the wrapped draw (`cls.draw._draw_funcs`, made by `cls._dyn_ui_initialize()`), with
  the class's own draw as one entry. To redraw Blender's part only, swap that one entry (`quiet.swap`, task 0241). A
  splash open at the start (the app shows it) swallows simulated keys: send Esc first (Ctrl+N did nothing until then).
- Setting `$env:USERPROFILE` to another folder makes Windows answer "" for the Desktop and other known folders
  (`[Environment]::GetFolderPath`): the installer stopped at its shortcuts (task 0217; an independent review had judged
  it safe). Change it only for one child process (`ci_windows_install.ps1` does for `ci_toolbox_windows.py`).
- A file Windows has just deleted can keep its name for a moment while something still holds it (a virus scan of a
  program that was started a second ago): a rename onto that name is refused, a rename of it finds no file (WinError 2;
  the app-icon test made `Fresing Render.exe` again right after taking it out of use, task 0242). `winexe.swap_in` tries
  again for up to 3 s; `take_out` waits up to 0.5 s for the name to go.
- The toolbox format's W2 / W3 on GitHub's Windows (task 0245, `tools/ci_toolbox_w2w3.py`, Blender's Python 3.13 and
  Python 3.11): a junction's reparse tag is 0xA0000003 and `is_link` sees it on both (3.11 has no `os.path.isjunction`);
  nothing is taken, followed or deleted through it. `os.replace` onto a `status.json` another process holds open is
  refused for as long as it is held (22–36 refusals in 40 s with a reader holding it 0.5 s, the longest 0.3–0.5 s; a
  reader that opens, reads and closes caused none): a retry of 5 x 50 ms is too short for such a reader – keep the
  write and do it at the next look (`Inbox._later`).
- A person at a machine (task 0249, `core/tc_person.py`) stands its `WORK_ROOM` (0.25 m) off the frontmost thing in
  front of it – a door handle – and reaches ~0.52 m (1.75 m tall) plus its lean: the spindle can be at most ~0.7 m
  from where it stands. A VMC's doors must clear its table at the front end of Y, so they stand 0.4–0.5 m in front of
  the spindle: the test mill's Y travel reaches 140 mm past the table's front edge, the lean goes to 65°, and the floor
  map keeps a door's closed place only for walking (it is open while the person leans in). A smaller `WORK_ROOM` let
  the belly touch the closed doors. Measure a new machine with the 1.65 m person too (it reaches 4 cm less).
- Chips (task 0249): a cross table's saddle is the chips' *carrier*; a chip off its footprint went over to world space
  only below the carrier's lowest top – a skirt lower than the fixed way covers beside it – so it came in *under* the
  covers and fell for ever. A chip now goes over as soon as the next space's surface is a step below it
  (`_Sim._lands_next`), and a chip under a surface stops on the floor.
- Closing an app window (``wm.window_close``) and switching the workspace to or from the Client view in the same
  timer step crashed Blender 5.2.3 (segfault; task 0271's real-app test) – the lock changes the main window's areas
  while the closed window is still being freed. Give each its own step. Measured there too: playing an animation (9 s)
  fired ``depsgraph_update_post`` once and a Cycles Live preview not at all – neither is a sign of the user.
- A sidebar (UI region) always draws a tab strip in Blender 5.2.3 – Blender's Tool / View / Animation beside ours in a 3D
  view, "Text" in a Text editor, and even ONE tab ("Misc") for a single panel without a category (task 0271). A region
  without tabs: the 3D view's toolbar region. A region whose stored width (times Blender's DPI factor, not only the UI
  scale) does not fit its area is hidden as "too small" – it is laid out and its draw runs, but nothing shows: fit it by
  the measured ratio of its pixels to its stored width (``ui_left.fit_width``). A ``poll`` for one of Blender's own
  panels must take exactly (cls, context) – no default arguments – and needs the class registered again.
- A behaviour added by code that registers itself (a clash-check hook in `clash.HOOKS`) works only while that code is
  loaded: a demo kit's stages are loaded only while the kit is built, so its ROV was checked again in the reopened
  project (task 0228's open point). What a project must keep doing is stored in the project – a custom property on the
  object (`clash.NO_CLASH` on a model root, task 0247), which a save, a reopen and a model update keep.
- **Blender 5.2.3 does not keep an extension's own preferences over a restart while the app template is on** (task
  0278, measured: a value saved with Save Preferences read back as its default at the next start with
  `--app-template fresing_render`, and as saved without it – Blender takes a template's add-on list, with each
  add-on's preferences, from its defaults when the template folder has no `userpref.blend` of its own). Every
  `FRESING_AP_prefs` setting is affected, not only the left panel's (0260's `left_folded` too). A per-user choice that
  must survive a restart goes into a small file in `bpy.utils.user_resource("CONFIG")` (`fresing_layout.json`,
  `fresing_usage.json`, `fresing_left.json` = the left panel's folds, `ui_left.store`). Test a restart for real: a
  second app in the same settings folder (`tools/ui_test_left_restart.py`, started by `ui_test_left.py`).
- In a 3D view's toolbar region (the page of Fresing Settings and of the function windows) Blender's "Frames" keymap takes
  Esc first (`screen.animation_cancel`, whose poll is always true): an Esc in the add-on's "Window" keymap, or in "3D View
  Generic", never ran (task 0282). The add-on's Esc sits in "Frames" with `head=True`; its poll lets it pass elsewhere.
  Return in "Window" works.
- Blender 5.2.3 draws every ordinary icon at 16 px whatever the button's size (`scale_y`, `scale_x`, picture icons from
  `bpy.utils.previews`, expanded enum rows: measured, task 0308); only a **geometry icon** (`bpy.app.icons.new_triangles`,
  as Blender's toolbar uses) is drawn larger – twice as large, but started where a 16 px icon starts, so in a button
  without text it sticks out to the right. With `text=" "` the icon goes to the button's left edge and shows whole
  (`blender/make_icons.icon_button`); the `range` argument changes nothing. A side panel whose stored width does not fit
  beside a toolbar region is squeezed AND drawn empty (no tabs, no panels) – leave ~12 px (`ops_setup.STRIP_GAP`).
- Subclassing a registered operator class (`class B(A)` where `A` is a registered `bpy.types.Operator`) breaks `A`:
  "unable to get Python class for RNA struct" and its execute no longer did its work (task 0308). Share the code as a
  mixin (`ops_main.RenderStill`) that both classes take with `bpy.types.Operator`.
- An operator called through `bpy.ops` from inside another operator pushes no undo step of its own, even with the undo
  argument True (Blender counts the outer call): a function window's Return first called `bpy.ops.fresing.form_ok`, and
  the pose it saved could not be undone. Both the button and the key call one plain function (`form_window.press_ok`),
  which calls the function's operator once, at the top. In Blender as a Python module the undo argument crashes (no
  undo stack): pass it only when not `bpy.app.background`.
- An operator's ``bl_rna.properties`` are the Operator struct's own (``properties``, ``layout`` …), not the operator's
  settings: read those from ``bpy.ops.<cat>.<name>.get_rna_type().properties``. String annotations (``from __future__
  import annotations``) of a new class are evaluated by Blender at registration in the class's ``__module__`` – a
  property group made from an operator's annotations needs the operator's module (``form_window.make_group``).
- `os.access(folder, os.W_OK)` on Windows says yes to every folder (it reads only a FILE's read-only flag, never a
  share's or NTFS rights): a read-only company share counted as writable (task 0272, found by its independent
  reviewer). Try for real – make and delete a small file (`core/locations.writable`) – and cache the answer.
- The top bar keeps its last drawing: tagging areas, ``wm.redraw_timer`` and toggling the status bar did not make it
  draw a changed button in a real-app test (task 0309). A mouse move over one of its menus (File) and off again does.
  Its Lead motions button is found by drawing the top bar with and without it and comparing the pixels
  (``tools/ui_test_lead_motions.py``); a click on it needed a second click after a workspace switch (the first only
  focused the bar).
- A bare `ob.update_tag()` tells Blender 5.2.3 that *everything* of the object changed, its shading too, and Blender then
  goes over every object of the scene again: on the 11,228-part stress model a joint drag step cost 75–82 ms with it,
  15 ms with `update_tag(refresh={"OBJECT", "DATA"})` (what Blender's own slider tags; task 0326) – whatever the
  joint's size. Any scene update there costs ~15 ms by itself (a lone empty moved costs the same): Blender's floor for
  that many objects. On a per-move path tag only what changed (`joints.tag_moved`); followers, mechanisms, cables and
  hoses follow just the same.
- The clash check's memory on a big model went into things made for every part "just in case" (task 0327, stress
  model 11,228 parts): a float64 ``Mesh`` with its orientation – which builds a BVH tree – for every unique mesh at the
  set-up (2.3 GB, 12 s), and the whole motion (P, T, 4, 4) worked out and copied several times to find the rigid bodies
  (1.5 GB). Only a few hundred parts ever reach a test: meshes wait as Blender's float32 / int32 numbers
  (``clash._Meshes``) and the motion is grouped a chunk of parts at a time (``core.rigid_groups_of``): 3.8 → 1.0 GB
  extra, same rows. Make per-part work lazy when most parts are standing.
- Setting a 3D view's `show_region_hud` (the "Adjust Last Operation" box) back to True from a timer crashed Blender 5.2.3
  (segfault, also in a plain Blender with --factory-startup; task 0332); False worked. Its update needs the area in the
  context: set it inside `context.temp_override(window=, screen=, area=, region=)` (`quiet._set_hud`). A finished
  render's "Frame / Time / Mem" text is the image editor's `overlay.show_text_info`, not its header.
- `tools/guide_screens.py` draws blank side-panel pictures unless `FRESING_WORKSPACE_START="All functions"` is set in
  the command (its own `setdefault` comes after the app has picked the start workspace; task 0348).
- **Parts the app hides are "disabled in viewports"** (task 0381a: `logic.set_visible_flags` sets `hide_viewport` with
  the eye; study 0381: half of 11,500 objects hidden = 19.4 ms per update with the eye, 8.4 ms disabled). A disabled
  object's `matrix_world` is NOT updated when its joint or parent moves (unless a shown child needs it): read a hidden
  part's place with `logic.world(ob)`, or run a batch read inside `with logic.awake(scene):` (`@logic.reads_hidden`;
  `joints.cad_pose` and `machining.sample` already do, so joint edits, copies, model updates and a hidden spindle
  head that still cuts are right – the last one found by `test_air.py` on GitHub). A driver on a child that reads a
  disabled part (decals' hide) is not re-run by itself: `set_visible_flags` tags such children – found from one map
  of the file per Hide (`logic._driven_children`), never `ob.children` (~2.5 ms a call on 11,000 objects: 20 s to hide
  4,876 bolts; task 0415 V2), and code that gives a child a driver calls `logic.drop_driven()`. A part hidden by hand
  in Blender keeps only its eye; animation keys (`fr_anim_hide`) own `hide_viewport` while a Build stands.
- **Hiding many parts: `logic.set_visible_flags_many` / `set_hidden_many` / `set_eyes`, never a loop** (task 0811). Every
  `hide_set`, `hide_render =` and `hide_viewport =` makes Blender 5.2.3 go over all objects of the scene (3 ms for the three
  together at 25,000 objects without a window, ~11 ms in the app): 11,000 parts took 35–137 s, now ~3 s. `foreach_set` on
  `bpy.data.objects` tells Blender nothing: write one switch the normal way afterwards, and `o.pass_index = o.pass_index` per
  object, or drivers read the old value. The eyes go through Blender's own Hide / Show hidden, which want a 3D view of a
  window that shows THIS scene (with a window on another scene – a crane being put down – Blender crashed) and run the
  live handlers half-way (`handlers.pause_live`). `hide_view_clear` opens every eye of the scene, so the others are shut
  again. One by one stays cheaper up to ~100 parts. `tests/test_hide_in_one_go.py` compares both ways part by part.
- `ci_status.py --wait` judges a commit by its OWN change: for a commit that changes only `TASKS.md` / `tasks/` (a
  report, or a merge of the lead's task files) it prints "No test run for this commit" – even when GitHub DID start a
  run for the push because the push brought code (task 0289: the fast-forward of report + merge to `main` ran in docs
  mode and published the release while `ci_status.py` said no run). Check the push's runs on GitHub
  (`gh api "repos/Fresing-nl/CAD-render-animation/actions/runs?branch=main&per_page=5"`) before pushing anything to
  "start" one.
- A pool of helper processes that writes jobs to a helper in the master's own thread blocks when a job is bigger than
  the pipe (about 4 KB on Windows, 64 KB on Linux) and the helper is still busy – with a hung helper for ever; and
  answers of a call that ended in an error were taken by the next call (task 0368's independent reviewer, all
  reproduced). `core/weld_pool.py`: a writer thread per helper, one answer queue, every job tagged with its call,
  timed from when it was sent. The real-app guide pictures of a sub-panel came out empty when the project's workspace
  hid it (`tools/guide_screens.py` welds modes call `workspaces.use_all`; other per-panel modes still do not).
- The coolant liquid's height field on a turning bar (task 0347): a flat chart turned on its side has no gravity
  pressing its liquid onto it – the critical-flow cap (by pressing gravity) let nothing run along it and the liquid
  stood in columns of 3–4 cm. The cap now takes the sliding gravity where that is larger, and the bar's charts drip
  off when steeper than 60° (`Chart.drip_below`). Cells whose middle lies on a part's end face read that face seen
  edge on (a 13 mm step): a chart over a part's length keeps only whole cells. Drops are 64 % of a bake on disk.
- A sum of sines is a spectrum of lines (task 0401): its Tp read from a periodogram's highest peak wanders ±10 % round
  a broad peak (gamma ~1), and a current's Doppler shifts each row by its own random direction (±8 % at 0.6 m/s). Read Tp
  from the periodogram smoothed over 6 % of the frequency, by buoys drifting with the current, against the typed
  spectrum read the same way (`core/sea.measure`, `expected_tp`); give each row its band's whole energy and put it in
  the band's middle – then 64 rows measure back within 3 %. Swells need their own narrow bands (0.7–2.5 x their peak).
- A crest push limit from samples is not a bound: 300,000 other points went 33 % past the largest of 20,000 (Lake),
  and the surface came within 0.04 of folding. `core/sea.chop_limit` takes the larger of the sample's largest and its
  mean + 6.5 standard deviations.
- Blender's `nodes.new` slows as a tree grows (6 ms a node at ~2,000 nodes): the hull foam's three steps to its rest
  point written out took 36–43 s to build. One node group called four times (`surroundings._surface_group`) took 10.
- A `depsgraph_update_post` handler that reads `u.id` of `depsgraph.updates` can segfault: after
  `bpy.data.objects.remove` / `meshes.remove` and a `view_layer.update()` (a model update's weld carry-over) the list
  still names the freed meshes (task 0475's first run: two crashes on GitHub, none on the web machine). A handler that
  only needs "something changed" asks `depsgraph.id_type_updated("MESH")` etc., never the single IDs.
- A joint edit needs only the CAD pose of the chains it touches (task 0488): `joints.cad_pose(scene, objs=…)` checks
  their parents and CAD parents (`chain_reason`: a joint not at 0 or following, a free move, a mechanism link, a
  cylinder, a constraint below a model's top, keys or a built animation send it the old whole-model way) and then
  changes and updates nothing – read places with `joints._place` (Blender's own evaluated place, `logic.world`) there,
  never `matrix_world` after a re-parent. Places multiplied up the chain by hand (`chain_world`) differ from Blender's by
  float32 noise (~1 µm at 75 mm: two tool-change tests failed); they only guard that the chain was evaluated
  (`_evaluated`, else the old way). A new empty answers `matrix_world` before any update when you set `ob.matrix_world = W` and then
  `ob.matrix_basis = B` again (`joints._settle`; the setter alone works the numbers out from a parent's stale place).
  The part tree needs nothing from a joint (it follows CAD parents), but `handlers.py` drops it at every transform
  update anyway (0.08 / 0.3 s at 25k / 100k for the next click).
- What a depsgraph update says (Blender 5.2.3, measured in task 0488a): a re-parent, a new / removed / linked object and
  a hide update the SCENE and its COLLECTIONs (`depsgraph.id_type_updated`) – Blender rebuilds its relations and lists
  every object, without flags; a move lists only objects, each with `is_updated_transform` (a dragged joint: all its
  parts, ~3 ms a pass over 10,000); a rename lists its object with no flag; a custom property set lists nothing. The kept
  part tree goes by these (`handlers._keep_or_drop`) and never reads `u.id`.
- `ob.children`, `ob.children_recursive`, `ob.users_collection` and `scene.objects.get(name)` each search the whole file
  (or scene) at every call: 2.5 / 2.5 / 0.7 / 0.6 ms on the 11,228-part stress model. Asked per part, a cut on the
  whole model took 34 s before every render, X-ray on every part 23 s, a mechanism on the whole model 23 s (task 0431:
  0.2 / 0.5 / 0.03 s with one map per operation, `blender/tree_maps.py`; a name map built in the loop that already
  walks `scene.objects`).
- **Blender 5.2.3's undo takes the project in memory to be exactly its last undo step** (task 0565: Ctrl+Z after Paint
  faces stopped the owner's app). Memfile undo keeps an object that is the same in the step it leaves and the step it
  loads AS IT IS IN MEMORY – so a part changed after the last step (painted inside a modal whose one step comes only at
  its end) kept its new material slot, pointing at a material that undo had just removed; the next Ctrl+Z read that
  pointer: a crash in `object_foreach_id` (shortest sequence: paint a face, New group, paint, New group, paint, Ctrl+Z
  twice). Rule: a modal that changes the project on its own clicks and lets keys pass (`PASS_THROUGH`) pushes an undo
  step after every change (`ops_panels.undo_step`) and has no `UNDO` flag of its own (its step at the end came after
  an undo made while it ran and wiped the redo). Twelve other modals still change IDs while passing Ctrl+Z through
  (task 0565's report lists them). A project just opened in a background Blender has an empty undo history: Undo
  needs two pushed steps before `ed.undo.poll()` is true.
- Blender 5.2.3 floors on a big model (task 0498, ship test models, bpy module, 4 cores): a Scene / property-group
  property with `update=` makes Blender re-evaluate the whole scene at every set (~150 ms at 25k objects, ~0.7 s at
  100k), even with an empty callback; the same property with `get=` / `set=` costs nothing (the lead slider and the
  Structure row index use get / set). Any change of the depsgraph's relations – a new object, an action assigned or
  removed, `hide_viewport` toggled – costs ~1.7 s at 25k and ~7–8 s at 100k, and any selection change 0.17 / ~0.85 s.
  Build keeps a record of the objects it tagged (`animation.BUILT`) so Stop and Build again touch only those.
- `bpy.data.temp_data()` + `libraries.load` into it aborts or segfaults Blender 5.2.3 whenever another Python thread
  runs (the app's helper threads do; reproduced without the app too; task 0551c). Never use `temp_data`: read another
  project by linking (`libraries.load(link=True)`) and taking the library away again (`bpy.data.libraries.remove`),
  or append a small datablock into this file and remove it. An append leaves its (empty) library behind: remove it too.
- Bringing objects in from another project (task 0551c): link its scene, copy only the chosen objects (`o.copy()`),
  make local copies of the linked meshes / materials / pictures the copies use (`user_map(subset=…)`, then set the
  pointers yourself – `ID.user_remap` costs ~14 ms per datablock at 30k objects), then remove the library. Linked
  objects' names count in `bpy.data.objects.keys()`: pick new names from the LOCAL ones. Linking objects into a
  collection the scene already shows costs ~2.4 ms each at 25k objects: fill a new collection first, then link it
  into the scene. `libraries.remove` of a big link costs 3 s at 25k, 13 s at 100k objects in this project.
- `bpy.ops.wm.redraw_timer` draws only the regions that are tagged: a timing loop that does not call
  `region.tag_redraw()` before each redraw measures nothing (study 0481: the side panel's "1 ms" was no draw at all). The
  same for a test that redraws to read pixels (`tools/side_look_shots.py`, the PC check's `panel.side_look`).
- An icon made in memory (`bpy.utils.previews` + `icon_pixels_float`) is drawn as **premultiplied** colour: write
  rgb × alpha, or its soft edges come out too light (a bright fringe round the side panel's green arrows, study 0481;
  `side_look.arrow`).
- **Every selection change made the hover / click ray's boxes stale** (task 0553d): `hover._on_update` staled them at
  any depsgraph update, so after each click the next ray went to Blender's whole-scene ray (13 ms on stress, ~117 ms on
  the 100k ship) instead of the boxes (0.5 / 3 ms). A selection-only update cannot be told from an eye-hide (both: the
  scene alone, one update, no flag), so the app's click says so first (`hover.own_selection`, one update, 2 s). To read
  what a click may select use `context.selectable_objects` once (~2 ms at 11,500 objects, right straight after a hide)
  – `visible_get()` + `hide_select` per object cost ~20 ms; set operations (`selectable.intersection(members)`, `wanted
  - before`) run in C. `select_set` itself is ~0.9 µs an object: ~95 ms for 100,000, the floor of a whole-model click.
- **Git merges two equal raises of a count silently into one** (task 0584a, found by study 0584): two tasks that both
  raise `MIN_LINES_FULL` 240 → 241 merge with no conflict to 241 – the floor stays one too low. The counts merge driver
  (`tools/merge_train.py`, `.gitattributes` `merge=frcounts` on `ci_check_pccheck.py`, `ci_real_app.py`, the package's
  `__init__.py`, `tour.py`, `pccheck/checks.py`, `core/functions.py`; installed in `.git/config` by `--install-driver`)
  adds them (242) in the two count files; `--recount` does the same after a merge made without the driver. Two
  insertions at one place keep both, version lines take the higher, anything else stays a real conflict. A clone
  without the driver merges as git always did.
- **A new object handed to `joints.create` inside a joint batch has no place in Blender yet** (task 0622a): the
  prototype's doors were made, parented and placed in Python, their joints made in one batch, and every moving leaf and
  bar landed at the world's origin – `_attach` read the member's `matrix_world` (still the identity) while the joint
  frames were right; the prototype's tests checked only the door empties. Tell the batch with `joints.batch_made(scene,
  objs)` – `create` then works a told member's place out from its parents (`world_of`) – and test the moving parts'
  world places, not only their parents'.
- **A task number with more than one letter or digit after its four digits broke the version claim** (11 Dec 2026, task
  0654): the claim line read task numbers as `\d{4}[a-z]?`, so "0585d3"'s claim read as free and task 0600 claimed the
  same version under it. Every tool now reads task numbers with ONE pattern (`ci_status.TASK_NO`); a line that only looks
  like a claim counts as held; `--claim` reads `main` again after its push and takes its line back out when another
  stands beside it. Any new kind of task number must pass the claim tests in `tests/test_ci_tools.py` first.
- **Measure where the parts are, not at the world's origin** (task 0835i): the gap between two faces a hair out of
  parallel, taken from their planes' distances to the origin, was wrong by that hair x the model's distance – at 5 m a
  2.0 mm gap read 1.89 and Find joints… gave other rows. A size drawn exactly at a limit is decided by the places' 32-bit
  rounding: give a limit a named slack, and work in the model's own coordinates (`auto_joints.Reading.local`: the file's
  places, 64 bits). A test of "the same everywhere" also turns the model: a turn finds what a move does not.
- **A live update (a depsgraph or frame handler) runs after the last undo step: it never gives an object a NEW
  datablock** (task 0682, crash hunt 0670 C3 / C4). The hoses' and cables' live update made a new shapes mesh whenever
  the number of points changed (a Build, Stop, a via point): undo kept the shapes object as it was in memory, pointing
  at that mesh, freed it, and the next read stopped Blender ("Mesh … is outside of main database", then exit 139).
  Rewrite a mesh the app owns in place (`flex.fit_points`: `clear_geometry` + `vertices.add` on the same mesh – undo
  keeps or reads a mesh whole, so its own numbers may change), write nothing between `undo_pre` and `undo_post`
  (`flex.undoing()`), and a datablock a live update must MAKE gets an undo step right after it (`flex._made_live`).
- **Taking a datablock out in a live update and making it again is the same crash** (task 0810, crash hunt 0724 F7): the
  milling's timer (0.3 s after a model update) removed the "FR chip" shapes and made them new; Ctrl+Z twice + a redo kept
  their collection as it was in memory, pointing at the freed objects. Write into the ones that are there
  (``chips._ensure_shapes``); what a live update has to make goes through ``live_made.made`` – taken out just before an
  undo loads, drawn anew after it. An undo step of its own does not work there: after a Ctrl+Z the live update makes it
  again and adds a step again, so the user never gets further back and loses redo. Such a case is found by checking,
  after each undo, that every object pointer – also ``collection.objects`` – is one of ``bpy.data.objects``.
- Two real-app tests that import the same model in one piece share the import cache: the second import comes from
  the cache and leaves no undo step of its own, so a Ctrl+Z count that was right went back past the import
  (`ui_test_faces.py` after `ui_test_paint_undo.py`, task 0403's catch-up). A real-app test that counts undo steps
  pushes its own `ed.undo_push(message="Ready")` after its set-up.
- Never write `[skip ci]` in a commit you fast-forward `main` to: GitHub then starts no run for that push, so no
  release follows (task 0403's merge of a queue-only `main`). Recover as for a task-list-only push: a documents change
  on top (a docs run, then the release jobs).
- **GitHub lists a matrix job held back by its run's `max-parallel` as `queued`** (task 0752): created when the matrix
  opens, `started_at` = `created_at`, no runner – indistinguishable in the API from a job waiting for a runner. The
  width rule took those as "GitHub makes jobs wait" and as busy slots, so each narrow run made the next one narrow
  (15 Dec 2026 evening: branch runs 75 – 110 min while `main`'s 145 jobs started within seconds). Judge GitHub's limit
  only by jobs nothing of ours holds back (`ci_precheck.never_held`, single jobs). Jobs waiting on `needs` are not
  listed at all until their needs are done.
- **A menu opened from a modal operator on the mouse button going DOWN is answered by the same click going up** (task
  0857a, seen only in the real app): the release lands on the menu's row under the mouse. Keep the modal running and open
  the menu at the RELEASE (`ops_cylinders.button_up`). And in a real-app test never move the view in the step that sends
  a click: the click is worked off after the step, in the new view.
- `cameras.add_camera` fits a camera's far clip to the machine (at least 100 m): on the maker's terrain a small machine's
  camera cut buildings off behind a slanting line (task 0630b; it looked like broken walls). `surroundings.fix_clip` now
  counts the terrain; it runs when a camera is added and when a terrain is made or grown.
- **A speed check is written steady (task 0745).** A test piece runs four pytest workers (and their helper programs) on
  four cores of a runner that may be a slower processor, so the clock time of the same work swung 2 x: `main` went red
  on the drum's wind speed (1.64 s against 1.5 s) while the code was as quick as on 4 Dec (0.84 s), and a plan's 0.46 ms
  against 5 % of a step that was mostly a fixed 8 ms sleep. Write a speed check as: (1) count the work where you can
  (passes, calls, points – `liftdrawing` counts passes step by step against the app's own rule); else (2) processor
  time (`time.process_time`; `time.thread_time` in Blender, whose worker threads spin), (3) the best of several tries,
  never one or the median, (4) scaled by the yardstick of `tests/steady.py` (`steady.best`, `steady.scaled`: the
  limit stays seconds on the web machine), and never compare processor work with a sleep's clock time. A real-app wait
  waits for the thing itself with a generous end, not a fixed time. Prove it twice: it still fails with the app made
  slow on purpose, and passes 30 times beside four busy processes. Task 0745b: in Blender time this thread
  (`clock=time.thread_time`, or `steady.own_cpu` = this thread + child programs that ended, e.g. an import's reader) –
  Blender's idle worker threads spin and counted ~1.9 x the clock for a workshop made among 25,000 objects; one-shot work:
  `t0 = steady.start(...)` … `steady.since(t0)`; long work on Blender's threads (a tour set, a clash check): the clock
  on the yardstick (`steady.scaled(clock, steady.yard())`); a ~1 ms effect inside a threaded update cannot be clocked
  steadily – count what makes it cheap instead (the sea view cut). A check that something is *never waited for* keeps
  the clock.
- **A key over the main 3D view goes in the keymap "Frames"** (task 0779, measured in the real app): Blender looks there
  before "3D View Generic" (where the app swallows T) and "3D View"; the arrows, Esc and T registered in "3D View" never
  arrived, Enter did. ``part_show``'s Esc sits there too: whoever needs Esc first adds a function to
  ``part_show.ESC_FIRST``. And a window-manager property with ``update=`` updates the whole scene at every set: a list
  that is read again after an update then reads itself again for ever – use ``get=`` / ``set=``.
- **A CLICK_DRAG event stands where the mouse is NOW, not where it was pressed** (task 0797): after a quick flick that is
  metres past a small thing. Pick with ``event.mouse_prev_press_x / _y``. And ``hover.pick`` / ``hover.cast`` answer for a
  machine's parts only: a prop reads as "nothing" – use ``hover.ray`` when anything may be under the mouse. A drawing
  handler never reads a modal operator's ``self`` (Blender frees it on an error, an undo, another project – "StructRNA …
  has been removed" at every redraw): keep the state in a plain Python object. ``self.name`` of an operator is read-only.
- **Look at a changed ground on the test sites of others too** (task 0800): six pairs of grounds were looked at for five
  rounds on one site; the tour's terrain showed a black spot at once. Two grounds' borders, each pushed by its own noise,
  can both draw back at one point and leave nothing there: `core/ground_looks.levels` lifts them alike. And a Principled
  BSDF inside eight mixed shaders came past Cycles' 64 closures although only one of them is used at a time.
- **Writing a mesh at every frame: only `vertices.foreach_set("co")` and UV layers** (task 0862b, Blender 5.2.3, measured): a
  write to any other attribute (`attributes[…].data.foreach_set`), also "position", or `mesh.update()` tags the mesh as changed
  in every way and Blender goes over all objects of the scene: 11,500 objects = 95 – 125 ms a picture, "co" and
  `uv_layers[…].uv` 25 – 31 ms (as moving one object). Put a material's numbers on a UV layer, two a layer, and read it with an
  Attribute node's Vector.
- **Never make objects or node trees in a `render_init` handler** (task 0800): Blender 5.2.3 has not taken them in yet when
  its render reads the scene, and stops (segfault; only in a render started by Blender itself on the main thread, so in a
  background run: `tests/test_compat_projects.py`). Make them before the render is started, as `section.sync_for_render`'s
  callers do.
- **GitHub's `schedule` is no clock** (task 0584e): the merge train's `cron: "4,19,34,49 * * * *"` (every 15 min) ran 26
  times from 16 to 21 Dec 2026, 2.5 – 10 h apart, every one green – and none in its first ~34 h on `main`, which a
  session took for "the timer never runs" (wrong). Anything that must happen soon after an event is woken by events
  (`push`, `workflow_run`); a timer is only a last net.
- **GitHub's list of a run's jobs has only the last attempt** (task 0835j; `filter=latest` is its default): what an
  earlier attempt did is under `runs/<id>/attempts/<n>/jobs`. And a job stopped at its time limit is "cancelled", not
  "failure" – its log holds the threads' places of `tools/ci_shard.py`, which look like tracebacks and blame nobody.
- **Never open a window in the same call that adds joints (or any list rows)** (task 0779): the side panel's buttons
  still point at the rows as they lay before the list grew, and opening a window before they are drawn again stopped
  Blender every time (Ctrl+V with 4 Motion > Joints open, on `main` since 0293). Open it from a timer
  (`first_interval=0.2`), as ``ops_copy._open_place`` and "Add model from project" do.
- **Blender's Cycles modifier with "Repeat with Offset" is now and then a whole round wrong exactly at its seam** (task 0857b,
  found by the independent tester: a Geneva wheel stood 90° off for one frame at 10, 26, 50 turns of a 60 rpm motor): draw a
  repeat that goes on as a curve that comes back ("Repeat") + an even slope somewhere else (a second channel). A generator
  after a Cycles modifier reads the wrapped place, not the real one. And an F-curve takes a place within 1e-4 of a key for the
  key: a driver that reads metres sticks to a key within 0.1 mm – read it x 1000 (``joints._part_driver``).
- **A file a brief calls "new" may exist already** (task 0863a: the brief named `core/place.py`, which is 2 Structure > Place;
  writing the new module there replaced it, seen only in `git diff --stat` before the commit): `git ls-files` first.
- **A terrain's stamps are asked tile by tile, never all for every tile** (task 0863a: a village's 300 building pads made opening
  it 61 s, now 1.7 s, the same ground bit for bit). A new kind of stamp says in `areas()` where it works (small boxes along
  a line, not one round it all) and `keep_near = True` when it keeps plants off only near those boxes.
- **Never merge in a clone without its file contents** (`git clone --filter=blob:none`; task 0792): git fetches the
  missing files in the middle of the merge, in one request with files that exist only in the train's own merges; GitHub
  refuses the whole request ("upload-pack: not our ref"), the merge never starts and no file is in conflict. On 22 Dec
  2026 merge train steps died so for hours, at the third or the sixth task. Fetching
  the rest afterwards is no cure: `git fetch --refetch` takes only the branches that moved since the clone, when any did
  (the second train died of that). The train's checkout has no filter (~15 s more), and a merge git gives up on sends
  nobody back.
- **Never close an area whose panels may slide** (task 0821, the owner's crash of 22 Dec: `ui::handler_panel`, an access
  violation at the next mouse move). When a function opens, closes or changes height, the panels under it slide for 0.3 s;
  the slide hangs on the *window*, and Blender 5.2.3 stops only the slides of an area's top panels when it closes – a
  sliding **sub-panel** is freed with the area. The app closed such an area at every window it opened (a piece bigger than
  half of the view is the user's own view: Blender makes the smaller half new). **`blender/areas.py` is the only file that
  may split or close an area** (`split`, `split_off`, `close`, `close_all`; `tests/test_areas.py` refuses the operators
  elsewhere). Reduce Motion is no cure: with it on a slide still lives until the next timer tick. `tools/panel_slides.py`
  sees a slide left behind without needing the crash. In the same way a tooltip's timer (0.5 s) points at the region the
  mouse rested in: a piece has its gizmos off and rests 0.6 s when it was the user's view.
- **Never set `show_region_*` directly** (task 0821, found by its independent tester): a timer sometimes runs while
  `bpy.context.window` is None, and switching a side panel, toolbar or header then stops Blender 5.2.3 (5 of 5 runs with a
  1000 x 700 main window). `areas.set_regions(area, show_region_ui=True)` names the area's own window; `tests/test_areas.py`
  refuses the direct way. Give `temp_override` the window and area, never `screen=` (refused while an area is full screen).
- **A load does not always bring new windows** (task 0821): with Blender's *Load UI* off the windows, screens and areas stay
  at their addresses (only the screens' `session_uid` changes), and every timer that is not `persistent` is gone – what was
  half done stayed so. Keep an `areas.Place`, make the timer persistent, and clear what is known of areas in `load_post`,
  not `load_pre` (a file that cannot be opened runs `load_pre` too).
- **A page as wide as its area is drawn empty** (task 0821): Blender squeezes a toolbar region that no longer fits to the
  area's edge (556 px in an area of 556) and shows nothing; the page wants 4 px less. `blender/page_fit.py` fits every app
  window's page again after a resize – a new window with a page adds its mark to `page_fit.wanted`.
- **The status bar is no area of the screen either** (task 0822): words appended to it stayed after the render ended;
  `screen.show_statusbar = …` does not draw it again. Keep `context.area` from its own draw and tag that
  (`ops_main._BARS`), only while its window is open. And `render_complete` handlers run on the render's own thread.
- **A cable drawn in the app stands in the world; the wheels it runs over ride on the ship** (task 0845a). No joint lies
  between them, so `flex._movers` gave both the same empty answer and Build took them as one body: wheels were "touched" in
  60 – 67 % of the frames and turned that much too little. Whoever compares two places while a vessel moves asks
  `vessel_motion.ride(ob)` for both and compares in the ship's own frame. A machine that drives along a path carries its parts the
  same way, with no joint in between: `ride` names it too while an animation is built (task 0846c). A test at sea runs at least 10 s: in the first
  5 s the ship hardly moves and the old code passed. And a cable's reading may start at either end: the payout happens at
  its first point, so a wire drawn from a winch is read from the click (`read_cad(starts=)`).
- **The 3D view's drawing, picture by picture** (task 0852c): `render.opengl` called once per frame starts EEVEE anew each
  time (Material preview without a graphics card: 5.5 s a picture against 1.9). Keep ONE `gpu.types.GPUOffScreen` and call
  `draw_view3d` with the camera's matrices: its engine lives as long as the buffer, and the view's shading, overlays and
  camera view need switching only round that call. It also draws in a background Blender after `gpu.init()`. Timing such
  a drawing: change the frame first – the same frame drawn again costs a fraction (0.6 s said for 3 s on 11,500 parts).
- **A modal operator hears only its own window** (task 0852c): Esc and Ctrl+Z pressed in the Make window never reached a
  job started in the main one. Quick look puts a small listener in every other window (`fresing.quick_look_keys`), and
  ends itself when Undo is picked in the Edit menu (`undo_pre`: the old scene references are dead).
- **NumPy's `@` on big arrays starts threads that wait for each other when several programs calculate at once** (task 0861a,
  the pytest workers: a 25 ms picture took seconds). Many points times one small matrix: write the three products out
  (`core/soil._along`), or run with `OPENBLAS_NUM_THREADS=1`.
- **A film with markers: Blender asks the keymap "Markers" before "Dopesheet" in the lower ~40 px of the time line** (task
  0856c, found by its independent tester): Build makes a marker per step, so a press on the second row of bars never
  arrived and X asked "Delete selected markers?". A key over the time line goes in both keymaps. And a modal operator's
  event handler clears its own state in every way out, errors too, and only when that state is still its own (another
  window's drag may have begun).
