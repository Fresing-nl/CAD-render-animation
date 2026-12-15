# 0743 – Study: a project log – hours and notes per project: in Fresing Render, in ToolBox, or both (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's branch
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

- [ ] The options A – D compared in one table: fills in by itself / he types / works without the other app / tasks / risks
- [ ] The prototype's awkward cases run, with what came out per case
- [ ] The "Copy for AI" block and the CSV of an invented project in `tasks/0743/`
- [ ] The pick page with the three clickable mock-ups on `main`, checked in a browser at both widths, its Copy line tested
- [ ] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (which repository, files, model ·
      effort, size, lane, after what), For the ToolBox lead (what B or C asks of them), Open points; the TASKS.md row
      "done – findings"

## Not in this task

Invoices, VAT, rates and money amounts (hours only; a price is the owner's own sum); a calendar or planning tool; syncing
between PCs; sending anything anywhere; changes to 0181's tracker.

---

## Report (filled in by the chat that did the task)

**Chat / date:**
