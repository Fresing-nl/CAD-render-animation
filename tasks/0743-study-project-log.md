# 0743 – Study: a project log – hours and notes per project: in Fresing Render, in ToolBox, or both (findings only)

**Who:** worker · **Status:** done – findings (15 Dec) · **Branch:** the session's branch
**Started by:** lead, 15 Dec 2026 (owner 13:1x: a place to log his hours per project and per kind of task, see where the
time goes and where the app can be improved, keep notes, "a nice UI" to fill it in, and get notes + hours easily into an
AI chat; 13:16: "I think we should do a study task to cover both options") · **Model:** Opus · effort High ·
**Place:** Claude Code on the web, environment "CAD-render-animation"
**Area:** findings only. Pushes to `main` touch only `tasks/0743-study-project-log.md`, `tasks/0743/`, `tasks/0743_page/`
and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only (`tasks/0743/proto/`). No version, no
claim, no app code on `main`.
**Read, never push:** `Fresing-nl/ToolBox` and `Fresing-nl/toolbox-format` (both public: a plain `git clone --depth 1` into
a folder outside this repository). ToolBox has its own lead: this study proposes, the lead passes it on.
**Not:** building anything into either app; any real project, customer, company or hours in a sample, picture or text –
invented ones only ("Pump skid video", "Test gantry"); other makers' product names outside the research notes.
**Running beside it:** study 0744 (a hung load split in two) and app tasks – no shared files.

## Goal

The owner can choose, on one page with clickable mock-ups, where his project log lives and what it does: **A** a window
inside Fresing Render, **B** a tool of ToolBox, **C** both together (Fresing Render measures, ToolBox collects) – each
with what it fills in by itself, what he still types, what it costs in worker tasks, and what can go wrong.

## Background – checked in the code on 15 Dec (the lead; check again)

- **What the app measures today is less than it sounds.** `core/usage.py` `Clock` adds active time (a gap over 2 min
  without input is left out, `IDLE`) to **one running total per stage** (`STAGES`: Import & structure, Looks, Motion &
  rigging, Scene & surroundings, Animation, Render & export) for this Windows user in `<config>/fresing_usage.json`.
  **No project and no date is kept**, so hours per project or per week cannot be read from it: that part is new. The
  time goes to the stage of the last used function (a guess). Shown in Fresing Settings > My usage (task 0181).
- **Renders:** the queue's status file holds when a queue started and finished (`queue_runner.py`); a job knows its project
  (`queue.project_ident` = the file's path, a made-up key while it is unsaved). Bakes, web 3D exports and clash checks are
  long jobs (`longjob.py`). Find out which of these times are kept today and which are lost when the window closes.
  **Machine time is not the owner's time**: keep the two apart everywhere.
- **ToolBox** (0.5.0, MIT, Electron, Windows): a tray icon that can start with Windows, a window with Fresing's tools as
  tiles, Settings, a profile. Tools hand files over as jobs through `C:\Users\<name>\Toolbox` (`toolbox-format` 0.2;
  our side: `core/toolbox.py`).
- The lead told the owner that a separate tool "can't measure anything by itself". **Check that**: a tray program on Windows
  can read which program is in front and how long ago the last input was, so it might count CAD hours too – say what
  that takes, what it sees (window titles hold file names) and whether it is wanted.
- Where a window like this would live in the app: function windows (`form_window.py`), output windows, Fresing Settings.

## Do

1. **What he needs to get out of it** – work back from the questions: hours per project and per kind of task; per week;
   the owner's hours and the PC's hours per **finished second of video**, per still, per 3D page (the base for a later
   price); which step of the app costs the most time; which notes are wishes for the app. List the fewest fields that answer them.
   Propose the kinds of task: the app's six stages + CAD preparation, meetings, waiting for a render, changes after
   feedback, fixing the app, other – his own kinds can be added.
2. **What is "a project"?** One job can have several project files, versions and copies, and a file gets renamed or
   moved; work starts before the first save; two app windows can be open. Propose a project name the user picks once
   (suggested from the file's name) and how a file finds it again. Try the awkward cases in a small pure-Python
   prototype with played time: rename, Save as, unsaved, two windows at once (no double hours), midnight, the PC
   asleep, a crash (what is lost at most), a long render while he works in another program.
3. **Option A – inside Fresing Render:** what fills in by itself (editing time per project, day and stage; render and
   bake time), what he types, how a wrong entry is corrected (a measured time he changes keeps both numbers), where the
   window opens, one-line notes without leaving the work (a key or a button), a note tagged "wish for the app" that
   takes along the app version and the stage.
4. **Option B – a tool of ToolBox:** the same log for all his work; typing, a start / stop timer, and – if you find it
   sound – the program in front. How it fits ToolBox's window and tray icon; what Electron brings. Which files it would touch there.
5. **Option C – both:** Fresing Render writes its measured hours in a small open file (or as a job of the toolbox format);
   ToolBox collects these, adds typed hours and shows all projects. What is the smallest useful first step, does A
   still work alone for a user without ToolBox, and can A be built first so that C only adds to it?
   Also an honest **option D: an existing tool** – compare 4 or 5 (open source and paid: what it costs, offline or cloud,
   automatic or typed, export), each fact at its source with a date. If one does most of it, say so.
6. **Into an AI chat:** "Copy for AI" = one block of plain markdown – project, period, table of hours per kind, notes by
   date, wishes for the app. Draft it for an invented project, with a choice of project + period and a size that fits a
   chat. He sees exactly what will be copied before it is copied; a tick replaces project names with "Project 1", "Project
   2". Next to it a CSV for a spreadsheet (decimal sign and date as the app's units settings, 0536). A separate copy for
   the wishes alone, ready for his lead chat.
7. **Where it is kept, and who sees it.** Rules to work out, not to question: it stays on the user's PC, nothing is sent;
   **hours and notes never sit in the project file or beside it where they travel along** – a project, customer folder
   (0516), 3D page or backup that goes to a client must not carry them (say where it goes instead, and how it moves to a
   new PC). Other users: in a company, a program that counts an employee's hours is a sensitive thing – read what Dutch
   and EU rules say about staff monitoring (the source, the date, "not legal advice") and propose the default: off until
   the user turns it on, only his own view, nothing a manager can open. Say what `docs/COMPANY-USE.md` would need.
8. **Cost:** what counting per project does to a redraw and to the file (today a click costs ~0.01 ms, 0181); a year of
   log in kB; one file per month or one for all; what happens when two windows write at once.
9. **The pick page** `tasks/0743_page/index.html` (one offline file, readable at 1280 and 390 px; radios with ★, a short
   explanation per choice, a Copy bar with `0743 pick: 1 … · 2 … ·`). **Clickable mock-ups of A, B and C**, filled with two
   invented projects over three weeks: the list of hours, adding an entry, a note, the overview (where did the time
   go), Copy for AI. Plain words, Fresing's look (dark; `ui_colours.py` / ToolBox's `brand/`). Choices at least: where it
   lives (A / B / C / D), what is measured, the kinds of task, how a project is recognised, notes, the AI copy, the default
   for other users, what is built first.

## Done when

- [x] The options A – D compared in one table: fills in by itself / he types / works without the other app / tasks / risks
- [x] The prototype's awkward cases run, with what came out per case
- [x] The "Copy for AI" block and the CSV of an invented project in `tasks/0743/`
- [x] The pick page with the three clickable mock-ups on `main`, checked in a browser at both widths, its Copy line tested
- [x] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (which repository, files, model ·
      effort, size, lane, after what), For the ToolBox lead (what B or C asks of them), Open points; the TASKS.md row
      "done – findings"

## Not in this task

Invoices, VAT, rates and money amounts (hours only; a price is the owner's own sum); a calendar or planning tool; syncing
between PCs; sending anything anywhere; changes to 0181's tracker.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 15 Dec 2026, on `main` after 0.2.531. Findings: `tasks/0743/FINDINGS.md`;
the prototype's cases: `tasks/0743/CASES.md`; the invented sample: `tasks/0743/copy-for-ai.md`,
`copy-for-ai-anonymous.md`, `wishes-for-the-app.md`, `hours.csv`, `sample.json`; pick page `tasks/0743_page/index.html`.
The prototype (`tasks/0743/proto/`: `projlog.py`, `cases.py`, `make_sample.py`) is on the branch
`claude/dreamy-hypatia-6icosg` only. One helper agent did the web research; this machine's network refused the vendors',
the Dutch government's and the EU's sites, so those facts are marked **[snippet]** (a search summary, not the page) and
must be read at the source before anything quotes them.

### In short

- **Today the app cannot answer "hours per project"** (read in the code): 0181's `Clock` keeps one total per stage, no
  project, no date. Two app windows: the one that saves `fresing_usage.json` last wins (the other's counts of that
  session are lost) and each adds its own gaps (played: 1 h 02 for one real hour). The render queue keeps no time per
  job (only a run's start and end, newest 20 runs); bakes, 3D page exports and clash checks keep none.
- **Inside the app everything of the app can be measured** with one more call where the clock already ticks: own time per
  project, day and stage, and the PC's busy time per output with the seconds of finished video (invented sample: own 44 min
  and PC 25 min per finished second). Time outside the app is typed – or later counted by ToolBox.
- **A tray program can measure** (Windows tells which window is in front and how long since the last input; Electron has
  the idle call built in, since 6) – but sees every window title. Sound only as an opt-in keeping the program and the
  project, never the titles; not first.
- **Recommended: C built as A first** – A1 recording into `%LOCALAPPDATA%\Fresing\Project log\` (not the app's
  `config\`: `Uninstall.bat` deletes it), A2 the window, A3 Copy for AI / CSV; ToolBox later reads the same folder. No
  toolbox-format change. D: no existing tool does most of it (cloud ones send data away; local automatic ones log every
  title and know nothing of the app's stages or renders); ActivityWatch is the honest free choice for "all programs".
- **The prototype's 22 checks all came out right:** rename, Save as (version / other job), unsaved work, two windows (no
  double hours: the span that started later wins while it lasts), midnight, the clocks going forward, the PC asleep, the
  clock set back, a crash (≤ 60 s lost), a render while he works in CAD (busy seconds, not clock), corrections that keep
  both numbers, three processes writing at once (no loss). A mark costs 2.1 µs; a played year 240 kB in 13 files, read
  and added up in 11–17 ms.
- **Default:** off until the user turns it on; his own view only; a company's set-up file can switch it off, never on.

### Choices for the owner (★ = recommended; the pick page has them with explanations)

1. Where it lives: ★ C – both, built as A first · A only · B only · D an existing tool
2. What is measured: ★ the app's time per project and stage + the PC's renders / bakes / exports · + the program in front via ToolBox (later, opt-in) · nothing, typed only
3. Kinds of task: ★ the six stages (measured) + six typed kinds, own ones can be added · fewer ("In Fresing Render" as one) · only own kinds
4. How a file finds its project: ★ a random key in the file + path and name in the log · path and name only · ask at every new file
5. Notes: ★ one line from the top bar or a key, tick "Wish for the app" (version + stage) · only in the window · none
6. Into an AI chat: ★ Copy for AI with preview, project + period, "Project 1, 2…", wishes copy, CSV · CSV only
7. Where it is kept: ★ `%LOCALAPPDATA%\Fresing\Project log`, a file a month · the app's settings folder · Documents
8. Default for other users: ★ off until turned on, own view only, a company can only switch it off · on for a one-person install
9. What first: ★ A1 recording → A2 window → A3 copy, ToolBox later · the window with typed hours first · ToolBox first

### Proposed tasks (new lane "Project log"; all after the owner's picks; each adds its function entry, guide section,
PC-check line and tour stop as section 6 asks)

| # | Repository · files | Model · effort | Size | After |
| --- | --- | --- | --- | --- |
| **A1 – recording** | this repo: new `core/project_log.py` (store, lock, spans, reading, project recognition – from the prototype, with its cases as tests), new `blender/project_log.py` (a call from `usage.activity` / `presence`; the project key as a scene property – `compat_fields.py --record`, kind stamp; recovery at start; the Settings section by `SETTINGS_SECTIONS` + `PREFS`, off by default), `queue.py` (the key into each job), `queue_runner.py` (a PC line at each job's end: busy = the frames' times, seconds of video, final / draft), the long jobs' ends (web 3D, bakes, clash, liquid); `docs/PROJECT-LOG.md` (the folder's format), `docs/COMPANY-USE.md` (section + files table); a test that a saved project, backup and 3D page hold no log text, and that the module imports no network library | Opus · High | medium (~1 day of worker) | the picks |
| **A2 – the window** | new `blender/ops_project_log.py`, `ui_project_log.py`: Fresing > Project log… (a window like Fresing Settings: Hours · Overview · Notes · Copy), the top bar's line + popover (Note…, Not this project…) after Lead motions, a note key (checked against `lock.APP_KEYS`), Add hours, timer, change / move / merge, "Save a copy of my log" / "Read a log copy" | Opus · Medium | medium | A1 |
| **A3 – out** | Copy for AI (preview, period, projects, "Project 1, 2…" in notes too, wishes only), CSV through `core/csv_out.py`; `Uninstall.bat` / `.ps1` leave the log folder and say so (Windows-only: independent review) | Sonnet · Medium | small | A2 |
| **T1 – ToolBox page** (for ToolBox's lead) | `Fresing-nl/ToolBox`: a Project log page in the window (reads / writes the folder by `docs/PROJECT-LOG.md` and its lock), typed hours, timer, tray entries | their pick (Opus · Medium suggested) | medium | A1 merged, the format reviewed by their lead |
| **T2 – program in front** (optional) | ToolBox: `powerMonitor.getSystemIdleTime()` + `get-windows` or `koffi`; keeps program + matched project, never titles; off by default | Opus · High + independent review | medium | T1, the owner's pick 2 |
| (follow-up, other lane) | 0181's usage file: merge instead of overwrite with two windows; one count across windows | Sonnet · Medium | small | owner's wish |

### For the ToolBox lead (through the lead post, if the owner picks C or B)

- C asks nothing of the toolbox format: the hours do not travel as jobs. It asks ToolBox to read (and append to)
  `%LOCALAPPDATA%\Fresing\Project log\` by a short written format (`docs/PROJECT-LOG.md` of A1) and its lock rule
  (exclusive-create `.lock`, stale after 30 s, a refused write kept and tried a minute later), lines marked
  `"src": "toolbox"`; their lead reviews that document before ToolBox writes to the folder.
- It must be the window's own page (main process), not a web tool in a tab: Chrome refuses AppData to a page.
- B / T2's program-in-front is Windows-only native code (`get-windows` MIT with a prebuilt N-API module, or `koffi` – MIT
  only from 2.3.9) and a privacy question: off by default, no titles kept, one line saying what is kept.

### Open points

- Facts marked [snippet] in FINDINGS.md (vendor prices, the AP pages, the WOR wording, GDPR text) are not read at their
  source; read them before `docs/COMPANY-USE.md` or a page quotes them.
- Pick 4: without a key in the file, a rename to an unrelated name is a new project merged by hand.
- 0181's two-window loss and double count are real today (read in the code; the double count played) – outside this task.
- The note key and the program-in-front matching rules were not tried.
- Runs: none (findings only; pushes `[skip ci]`).
