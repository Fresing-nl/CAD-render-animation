# CLAUDE.md – how the AI works on Fresing Render

Read this first in every chat that works on this repository, then your task's row in `TASKS.md` and its brief. What was
learned about the part you work on is **not** here: section 3 says which file in `docs/dev/` to read, or
`python3 tools/notes.py <file or word>` prints one note.
Keep this file current and short (task 0880a, aim: under 90 KB): a **rule everybody needs** changes here, in the same
commit. Notes on modules and lessons go into `tasks/layout/<task>.md` (section 3), never here.

## 1. The project and the owner

**Fresing Render** is an in-house app for photo-realistic renders and animations of large
STEP assemblies (offshore wind / cable-laying machines, CNC mills; up to thousands of parts).
It is a Blender 5.2.3 LTS extension plus an app template ("Fresing Render" on the Desktop),
rendered with Cycles. Windows only for users; development and tests run on Linux.

**Owner: Sebastian (Fresing).** Designs machines in Autodesk Inventor Professional 2027 and
Fusion. Not a programmer. He tests on his own PC: Windows 11, AMD 24 cores,
NVIDIA RTX 3090. No chat and no GitHub test machine has a graphics card. GitHub tests the
Windows install, the self-test and the in-app update on a Windows machine in every full run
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
> 0013 – Drag chains.
> Read CLAUDE.md and TASKS.md in github.com/Fresing-nl/CAD-render-animation and do task 0013. You have my permission
> to push to main: the task list and the merge train's queue, without asking me. When your full run is green, push your
> report to your branch, queue for the merge train and end your turn.

**Every task chat's name starts with its task number** (owner, 26 Dec 2026: he could not find 0854c's chat): the start
sentence begins with "NNNN – short name.", and the chat is called that. When a chat has to go on, the lead gives its **link**
with the number: the `Claude-Session:` line in the commits of the task's branch.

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
  4 cores, and GitHub is connected once instead of a push approval per chat.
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
  `main` right away – every push of the task list with **`python3 tools/push_tasks.py TASKS.md -m "…"`** (edit, do not commit;
  only the named files go, never `git commit -a` in a second worktree: task 0914). When it finishes, it moves the task to "Done" and sets the next task in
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

Big tasks may split their work over **subagents** (Claude Code's Agent tool). The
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
  Windows install in your `[full run]` – read its result instead of repeating it locally.
- **Pictures cost a lot:** look only at the screenshots of the panel you changed, cropped small.
- **The merge train merges `main` for you:** merge it into your branch yourself only when you need something from it or the
  train sent you back.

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

GitHub's minutes are free (public repository); the owner's *waiting time* and AI usage are not. A full run is ~150 short
jobs, all started at once: about 11 minutes when GitHub has runners for all of them, much longer when it is short of them. Every
wasted full run costs every other task's waiting time. How a run works, job by job: `docs/dev/github-runs.md`. So:
- **A branch never writes a version number (task 0584c).** New entries say `since="next"` (a PC-check line's third
  argument `"next"`, a new tour set `added="next"`, a function made better `changed="next"`); the What's new text goes
  into **`changes/<task>.md`** (`# <title>`, then the lines – `changes/README.md`) at any time while building; never
  raise the version, write a CHANGELOG heading or a tour set's `changed=`, never run `tour_versions.py --record`. The
  merge train writes every number when it takes the task.
- **Push when the work is ready, not after every edit.** A newer push to the same branch cancels the running run. Run the
  tests of your area locally first; push once with code, tests and guide together, then **wait for that run**
  (`ci_status.py --wait`) before the next code push. Reports, `TASKS.md` and `tasks/` files go in a **separate last
  push** that touches only those (no run starts).
- **Lane runs while you build (task 0171).** A branch push without `[full run]` runs only the tests that name the files
  your branch changed (the precheck lists what it picked and why); a change to a shared file (`reimport.py`,
  `animation.py`, `handlers.py`, `build.py`, `importer/`, packaging, `installer/`, an edit – not an addition – of `props.py` /
  `ui.py` / `__init__.py`) runs in full. A lane run is **not a release check** and proves nothing.
- **ONE `[full run]` per task (task 0400).** When the branch is finished, its last code push carries **`[full run]`** in
  the commit message. A second one only after a red one or when the train sent the task back and you changed code. A
  merge of `main` alone, on a green full run, needs none: that push is a **catch-up** run (`docs/dev/merge-train.md`).
- **A red piece for a reason outside your change** (a runner lost, a known flaky stop): re-run only that job – the run's
  page → that job → **Re-run this job** (or "Re-run failed jobs"). No new push, no new full run.
- **A red run because of your change:** read the failing step with `ci_status.py`. Run **the failing groups locally**, fix
  everything you find and push **once**, never one fix at a time. A run that fails in `precheck` is a version / changelog /
  list problem (its message says what to change).
- **Documentation-only pushes are cheap.** A push that changes only `docs/`, `CHANGELOG.md`, `CLAUDE.md`,
  `README.md`, `TASKS.md`, `tasks/` on top of a commit whose run is green runs mode **docs**: a few minutes.
- **Use the waiting time.** While the run goes: write the report, check the guide, prepare the next step. Do
  not poll in a loop; use `python3 tools/ci_status.py --wait` once and read the result (exit 2 = still running: call it again).
- **Where the job slots went:** `python3 tools/ci_usage.py --since <time>`; every run's summary has a line "Jobs at once".
- **One merge at a time – the merge train (task 0584e).** **A brief that still says
  `--claim --when-free` / `stamps.py --land` means the merge train.** A session queues and ends its turn; the train
  (`tools/merge_train.py`, workflow "Merge train") merges, writes the version and releases. The order:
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
  5. **The train** takes up to 6 waiting tasks, merges them onto `main`, writes ONE version for all of them, tests that,
     fast-forwards `main` when it is green; `main`'s run then publishes the release. No new train while `main` is red.
     In a merge of your own that git stopped: settle code, guide text and questions first, `git add` them, then
     **`python3 tools/merge_train.py --settle`** does the lists every task writes again; then commit. `TASKS.md` is
     merged row by row: never fill or move a landed row by hand.
  6. **Sent back** (a line under "Left the train"; `python3 tools/merge_train.py --queued` shows it): the owner or the
     lead starts the task's session again ("… and continue task NNNN from its branch"); it fixes, pushes `[full run]`
     once more, its report push, and queues again (at the back). A conflict in **`CLAUDE.md`**: take `main`'s version
     (`git checkout --theirs CLAUDE.md` in your merge of `main`); your notes go into `tasks/layout/<task>.md` (section 3).

  **The lead:** its status check reads `python3 tools/merge_train.py --queued` first.
  **While a train rides, push only `TASKS.md` / `tasks/` to `main`**; anything else (`CLAUDE.md` too) makes the train
  merge `main` again and wait for a new run. A start sentence still carries the permission to push to `main`. What each line of `--queued` means and how to start a step by hand: `docs/dev/merge-train.md`.

  **The claim path stays the fallback** – for the lead, for the fix of a red `main` while the train waits, and for a
  brief that says "claim path" in so many words. Its steps (`tasks/QUEUE.md`, `ci_status.py --claim --when-free`,
  `stamps.py --land`, `ci_status.py --check`, `--unclaim`) are in **`docs/dev/merge-train.md`: read them before the first one**.
  A worker never ends its turn while it holds the version claim, unless its last line starts **"WAITING FOR YOU:"**.
- **A long test file** (task 0877a: no file over 5 minutes of recorded time) is cut into files that import its set-up
  and name it in `SPLIT_FROM = "test_x"` (a lane run that picks `test_x` picks them too).
- **A new test:** a new `tests/test_*.py` file joins a pytest piece by itself; a new real-app script
  `tools/ui_test_<name>.py` declares itself at its top with `META = {"key": "<name>", "checks": <the number it reports>,
  "run": "app", "about": "Real app: …"}` – nothing else to edit. Traps: `docs/dev/testing.md`.
- **Say in the report** how many runs the task needed and why (version clash, real failure).
- **No installer per task:** the merge train writes the version and the changelog, merges and releases.
  Build and send the installer only when the owner asks for one (GitHub publishes releases by itself).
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

## 3. Repository layout – a map

**Before you change something, read the notes of its area** (one or two files of the table below), not all of them.
**`python3 tools/notes.py <file or word>`** prints every note on a module or a subject (`notes.py core/liquid.py`,
`notes.py undo`), **`notes.py --area <area>`** one area with the notes of newer tasks, **`notes.py`** alone the areas.

**A task adds a file, never a line in a shared one:** notes on new modules and what was learned the hard way go into
**`tasks/layout/<task>.md`** (form: its `README.md`). Nothing to put together by hand: `notes.py` reads them with the area
files. A note that is no longer true is corrected where it stands. A branch that conflicts in `CLAUDE.md` takes `main`'s
version of it and moves its own lines there.

| Area (`docs/dev/<area>.md`) | Read it for |
| --- | --- |
| [`model`](docs/dev/model.md) | STEP import and its cache, 2 Structure, sorting and groups, copies, model update, parts split into bodies, the parts library, Use this set-up on…, the project lock, saved-project format |
| [`joints`](docs/dev/joints.md) | joints, stacks, couplings, cylinders and rods, mechanisms, loops, way covers, Find joints…, limits |
| [`vehicles`](docs/dev/vehicles.md) | vehicles on their wheels, machines on track sets, driving along a path, trailers |
| [`cables`](docs/dev/cables.md) | hoses, drag chains, cables over wheels, winches and drums, cables laid or lifted, tracks and belts, the re-bake |
| [`sea`](docs/dev/sea.md) | the sea and its types, shore waves, wake, vessel motion, vessels that sail, floating things, moving water |
| [`lifting`](docs/dev/lifting.md) | lifting plans and checks, the gear window and pictures, loads that swing, the built-in cranes |
| [`workshop`](docs/dev/workshop.md) | the Workshop tab: walls, rooms, roofs, doors, steel, sets of looks, the hall as a background |
| [`outdoors`](docs/dev/outdoors.md) | terrain, grounds, plants, roads, buildings and yards, soil that is dug, real places from map data, backgrounds, props, Drag over the ground |
| [`milling`](docs/dev/milling.md) | milling, tool marks, G-code, rotary axes, tool changes, the app's own toolpath, chips, air, coolant liquid |
| [`film`](docs/dev/film.md) | animation steps and Build, the bars on the time line, lead motions, assembly sequence, labels, captions, brand, music |
| [`clash`](docs/dev/clash.md) | the clash check, its pair tests and helper programs |
| [`looks`](docs/dev/looks.md) | materials, finishes, words to looks, wear, decals, lamps, welds, marine looks |
| [`render`](docs/dev/render.md) | light looks, cameras, camera moves, proposed shots, Render image, Render this view, Quick look, the queue |
| [`web`](docs/dev/web.md) | the 3D web page and its film, the landing page and its render kit, demo project and demo kits |
| [`app`](docs/dev/app.md) | side panel, left panel, windows, areas, workspaces, Client view, keys, menus, picking in the view |
| [`settings`](docs/dev/settings.md) | Fresing Settings and preferences, the user's folders and set-ups, the usage tracker, About, welcome and What's new |
| [`review`](docs/dev/review.md) | the Review list and card, marks, the helper's tools and its proposals |
| [`learning`](docs/dev/learning.md) | function list, user guide and its search, learning list, lessons, test tour, PC check |
| [`blender`](docs/dev/blender.md) | undo, handlers, stale places, big models, node trees – for everybody who writes `blender/` code |
| [`testing`](docs/dev/testing.md) | real-app tests, speed checks, tests that failed at random |
| [`ci`](docs/dev/ci.md) | the tools behind the runs and the merges |
| [`release`](docs/dev/release.md) | installer, uninstaller, in-app update, licences in the app, Windows and PowerShell traps |
| [`github-runs`](docs/dev/github-runs.md) | how a GitHub run works: modes, jobs, width, a failed piece |
| [`merge-train`](docs/dev/merge-train.md) | the merge train in full, catch-up runs, the claim path |
| [`new-function`](docs/dev/new-function.md) | what a new function brings along: panel, settings, step kind, PC check, tour, lesson, guide |
| [`project-format`](docs/dev/project-format.md) | saved fields, the format number, the upgrade chain |
| [`assets-pack`](docs/dev/assets-pack.md) | the assets pack's checks and its release |

```
fresing_render/            the Blender extension (Python package)
  core/                    no Blender: every rule, geometry and solver, tested by itself -> the area's file
    functions/             the function list, one file per family -> learning
    parts/                 the parts library, one file per kind -> model
  importer/                STEP reader (OpenCascade via OCP), started as a program of its own -> model
  blender/                 bpy code: <x>.py = the work, ops_<x>.py = its buttons, ui_<x>.py = its panel -> the area's file
    steps/                 the animation step kinds, one file each -> film
    tour_sets/, lessons/   test tour sets, lessons, one file each -> learning
  lifting_model/           makes the built-in cranes -> lifting
  demo_model/              makes the demo's ship, park, quay -> web
  pccheck/                 PC check, its lines one file per area in lines/ -> learning
  web/                     the 3D web page's files -> web
  data/                    test models that ship with the extension (copies of tests/data, checked by a test)
app_template/              app template: layout, units, switches the extension on -> release
installer/                 Install.bat, Uninstall.bat and their PowerShell -> release
site/                      the landing page and its render kit -> web
changes/                   What's new of tasks not yet landed, one <task>.md each
tools/                     builds, test-model makers (make_test_*.py), real-app tests (ui_test_*.py), pictures, CI -> ci, testing
tests/                     pytest suite (pure Python + Blender as a Python module)
.github/workflows/         tests.yml = the automatic tests, merge-train.yml, pages.yml, site-kit.yml, assets-*.yml -> github-runs
docs/                      guide/ = the user guide's source, dev/ = these notes, UPDATES.md, COMPANY-USE.md … -> learning
tasks/                     briefs and reports; <task>/ = hand-over notes (*-API.md); layout/ = notes of new modules
```

`docs/DEVELOPMENT.md` explains how an import works and has measured timings.

## 4. Setting up a fresh chat machine (Linux)

The chat machine is empty at the start. Python 3.13 is there; pip works; most other websites
are blocked.

**Claude Code on the web (task 0031).** The owner's environment **"CAD-render-animation"** (claude.ai/code, Network
access Limited with `download.blender.org` allowed) runs `tools/web_setup.sh` as its setup script; the result is
stored for later sessions (about 7 days, only if the script ends within 5 minutes;
about 1 minute from nothing). What is there at the start of a session:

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
| Full suite (1,360+ tests) | `~/venv/bin/python -m pytest tests/ -q` | GitHub's `[full run]` does it; locally only the files of your area |
| Packaged install + self-test (Linux build of the zip) | `FRESING_SELFTEST_NO_GPU=1 BLENDER_USER_RESOURCES=/tmp/fr_user python tools/test_install_linux.py <linux wheels dir>` | packaging, importer, self-test changes |
| Real app, simulated clicks + accented paths + in-app update (installs the extension and app template into a fresh settings folder itself) | `~/venv/bin/python tools/ci_real_app.py --blender <blender> --wheels <linux wheels dir> --out <dir>` (some: `--only ui1,surroundings,update`; `UITEST_QUICK=1` skips ui1's renders) | UI, operators, before a release. **Runs locally in a web session** (`--blender ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --wheels ~/linux-wheels`; waycover test 27 s on 4 cores) |
| In-app update against the real GitHub release (check + download) | `~/venv/bin/python tools/ci_update_test.py --github --expect <version> --blender <blender> --wheels <dir> --out <dir>` | after a release |
| Side-panel screenshots | `tools/ui_screens.py` (see its docstring) | every UI change: look at the result |
| **All of the above except the screenshots, plus a Windows install** | automatic on GitHub in a full run | read the run: below |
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

`.github/workflows/tests.yml` runs at every push (any branch), except one that changes only `TASKS.md` / `tasks/`. A newer
push to the same branch cancels the older run. Its first job, the **precheck**, checks the versions, the lists and the
tables and picks the run's mode: **full**, **lane** (only the tests of what you changed), **docs**, **catch-up** (a merge of
`main` on a green full run) or **reuse** (this tree already ran green). The last one, **Tests - verdict**, lists every piece.
On `main` with a new version the release jobs follow. All of it, job by job: `docs/dev/github-runs.md`.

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
python3 tools/ci_usage.py --since 2026-11-29T16:00   # where the job slots went
```

The claim path's commands: `docs/dev/merge-train.md`. A chat reads runs, jobs, logs and annotations through the GitHub API,
but **cannot download the run's files** (screenshots, reports); the owner can, on the run page. It cannot delete branches or
push tags: name leftover branches in the report.


Big test model: the "EGR line" STEP (78 MB, 2,789 placed / 584 unique parts, 4.2 M triangles)
is a public model from GrabCAD, **not** the owner's or his clients' design. It is not in the
repository (its maker's rights: do not redistribute it). Ask the owner to attach it when a task
needs it. Its part names follow its maker's conventions, not the owner's: for sorting coverage
on the owner's own naming, ask him for one of his own models (attached in the chat only). Small test models are in `tests/data/` (made by `tools/make_test_step.py` and
`tools/make_test_crane.py`).

**The assets pack** has checks and a release of its own: `docs/dev/assets-pack.md`.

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
- **Old projects (owner 25 Nov 2026).** There are no real user projects yet. Full backward compatibility starts at the
  **baseline**, the first version with the assets pack's groundwork; the lead writes that version number here when it is
  released. Until then an older project only has to **open without a crash**, with one plain line where something cannot be
  carried over; no new upgrade code and no old-project tests. From the baseline on, every saved project keeps opening and
  keeps its look.
- **A task that changes what a project stores** (a new saved field, a renamed or re-meant one, a default, an enum) reads
  `docs/dev/project-format.md` first. In short: `python3 tools/compat_fields.py --record` and mark the new field in
  `tests/data/compat/fields.json` before your `[full run]`; new enum items only at the end; store the user's choices, never
  what can be worked out again; anything new that writes a project asks `compat.blocked()` first; no load-time upgrade
  outside the chain in `core/compat.STEPS`.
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
- **What a new function brings along**: read `docs/dev/new-function.md` for those your task needs. The checklist:
  - **The screen:** the layout rules at the top of `blender/ui.py`; **the panel stays still** (a warning that comes and goes
    moves no row); one blue button per section; colours through `ui_colours`; a new panel goes into `core/places.py`; a
    module's `CLASSES`, `SETTINGS_SECTIONS`, `PREFS` and a step's `KINDS` are **found by name** – never edit a central list,
    `prefs.py` or `ui_settings.py` for them.
  - **A button that changes the project has an undo step** (`tests/test_undo_rule.py`); what works in the Client view or
    opens a window says so on its class (`fr_client_view`, `fr_form`).
  - **Tooltip** on every button and setting: first what it does, then what happens next (`docs/guide/README.md`).
  - **PC check line** in `fresing_render/pccheck/lines/<area>.py`, `"next"`, tested as a user would; one whose speed
    depends on load also gets a Heavy line.
  - **Test tour stop**: one `stop(...)` in `fresing_render/blender/tour_sets/<set>.py` (framework:
    `fresing_render/blender/tour.py`); every tour animation gives 0 clashes.
  - **Function list entry** in `fresing_render/core/functions/<family>.py` and `<a id="…"></a>` above its guide section.
  - **Lesson step** when its learning set has a lesson (`fresing_render/blender/lessons/<set>.py`).
  - **User guide**: its file in `docs/guide/` in the same commit, its panels' pictures, a question in
    `tests/data/guide_questions.json`.
  - A line, stop or test taken out on purpose: its old id into `tools/pccheck_removed.txt`.
- **Licence and third parties** (task 0205): the app is GPL-3.0-or-later (`LICENSE`). A new library, font, picture, model
  or sound from someone else goes into `THIRD-PARTY-NOTICES.md` in the same task, with its licence **checked at its
  source** (not from memory); one whose licence does not allow a public repository or shipping is flagged to the owner,
  not committed. A task that adds something that reaches the network updates `docs/COMPANY-USE.md` (its network table
  names file and line).
- **Counts** in labels and messages: `core/words.plural(n, "part")`, never "1 parts".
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

**A release that raises `FORMAT`:** `docs/dev/project-format.md`.

To try the release path before merging (only when the release machinery itself changed): push the
branch with `[release rehearsal]` in the newest commit message; GitHub makes a draft release (404 without a
key, task 0790), checks it and deletes it again. A release that went wrong: the owner can delete it on github.com (Releases →
the release → Delete); the next run on `main` publishes it again.

## 8. Things learned the hard way

What goes wrong in every area, one line each; the whole story with its task is in the file named behind it (or
`python3 tools/notes.py <word>`). The other ~200 lessons stand in the area files. A new one goes into your `tasks/layout/<task>.md`.

**These stop Blender 5.2.3 (a crash on the owner's PC)** – `blender`, `app`:
- Undo takes the project in memory to be exactly its last undo step: a modal that changes the project pushes a step after
  **every** change; a depsgraph / frame handler or timer never makes, removes or swaps a datablock except through
  `live_made.made` / `flex._made_live`, and writes nothing between `undo_pre` and `undo_post`.
- Only `blender/areas.py` splits or closes areas and switches side regions (`areas.set_regions`, never `show_region_*`).
  Change screens from a timer; close a window and switch the workspace in two steps.
- Never open a window in the same call that adds joints or other list rows: from a timer, 0.2 s later.
- Never make objects or node trees in a `render_init` handler. Set render settings with `render._set` only.
- Arrays into ID properties only with `idprops.store_array`. Never `bpy.data.temp_data()`. Never read `u.id` of
  `depsgraph.updates`.
- An item of a collection property (`scene.fresing.joints[i]`) is dead once the list grows: keep the name, look it up again.
- Never key a cache that outlives a project on `as_pointer()`.

**Places that are not up to date** – `blender`, `joints`:
- A new or newly parented object has no `matrix_world` until the next update; a hidden part's place is stale: read it with
  `logic.world(ob)` or inside `logic.awake(scene)`.
- Joint values only through `joints.set_value`; read them with `joints.get_value`, never a follower's `fr_value`.
- Drivers must work with scripts off: AVERAGE or simple expressions, no Python; never a result near 0 (`joints.BIAS`).
- Places are float32: compare with `MOVE_EPS`, measure where the parts are, not at the world's origin.

**Speed on big models (25,000–100,000 parts)** – `blender`:
- One pass over the scene per operation: one `logic.Tree`, `tree_maps` for children and collections (never `ob.children`,
  `users_collection`, `scene.objects.get` per part), nothing over the scene in a `draw`.
- Hide many parts with `logic.set_visible_flags_many` / `set_hidden_many`. Tag only what changed (`joints.tag_moved`).
- A property with `update=` makes Blender work the whole scene out at every set: use `get=` / `set=` where you can.

**Tests** – `testing`:
- Real app: an Esc or a view change gets a step of its own, the first click into a region only focuses it, wait for the
  thing itself (`ui_wait.more`), put preferences and environment variables back.
- A speed check is written steady (`tests/steady.py`: count the work, else processor time on the yardstick).
- The author's own tests all pass and the thing is still wrong: have it tried by someone who did not write it where the
  brief says so. The STEP writer is not byte-stable: copy a made model to `tests/data/` and `fresing_render/data/` together.

**Windows** – `release`:
- Child programs with `CREATE_NO_WINDOW`; `.bat` / `.ps1` plain ASCII with CRLF; `os.access` says yes to every folder: try
  (`core/locations.writable`); a file just closed or deleted may be refused for up to ~0.5 s: try again.

**Git and GitHub** – `ci`:
- A push of only `TASKS.md` / `tasks/` starts no run and no release. Never `[skip ci]` in a commit `main` is
  fast-forwarded to. Never merge in a clone made with `--filter=blob:none`.
- A file a brief calls "new" may exist already: `git ls-files` first.
