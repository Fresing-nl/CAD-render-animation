# 0743 – A project log: hours and notes per project – findings

Study, 15 Dec 2026, on `main` after 0.2.531. Findings only: nothing of this is in either app. Everything named below is
invented ("Pump skid video", "Test gantry"). Prototype: `tasks/0743/proto/` on the branch `claude/dreamy-hypatia-6icosg`
(pure Python, played time); its results are in `CASES.md` here. The pick page is `tasks/0743_page/index.html`.

**Where facts come from.** "Read in the code" = this repository on 15 Dec. "Run" = the prototype on the 4-core web
machine. "[source]" = the publisher's own text, read 15 Dec 2026. "[snippet]" = only a search engine's summary of the
page, read 15 Dec 2026: this session's network refused the vendors', the Dutch government's and the EU's sites, so these
are **not checked at the source** and must be before anything relies on them.

## 1. In short

- **The app measures less than it seems today** (read in the code): `core/usage.py` `Clock` keeps one running total
  per stage, for the Windows user, with no project and no date. Two app windows each keep the file in memory and write
  it whole every 30 s (`blender/usage.py` `save`), so **the window that writes last wins** and the other's counts of
  that session are lost; and each window adds its own gaps, so switching between windows counts the switch twice
  (played: 1 h 02 for one real hour with three switches – up to 2 min per switch). A project log must not build on that
  file.
- **The render queue keeps no time per job.** A run's folder holds `started` / `finished` of the whole run
  (`queue_runner.py` lines 54, 205) and only the newest 20 run folders are kept (`queue.KEEP_RUNS`); the PC's queue file
  keeps each job's status and message, not its time. Bakes, 3D page exports and clash checks keep no time at all. So
  the PC's hours must be **written by whoever runs the job, at its end** – and as *busy* seconds (the frames' own
  times), not clock time, or a PC that slept mid-render counts the night (played: a draft 13 h on the clock, 3 h busy).
- **Everything the brief asks can be measured inside Fresing Render** with one more call where the clock already
  ticks: own time per project, day and stage, and the PC's time per output with the seconds of finished video – which
  gives "own minutes and PC minutes per finished second of video" (in the invented sample: 44 and 25). What the app
  cannot see is time **outside** it: CAD preparation, calls, changes discussed by mail. Those are typed – or, later,
  counted by ToolBox.
- **The lead's line "a separate tool can't measure anything by itself" is not quite right.** A tray program can ask
  Windows which window is in front (`GetForegroundWindow` + `GetWindowTextW` [source]) and how long since the last
  input (Electron's `powerMonitor.getSystemIdleTime()`, since Electron 6 [source]). It would then see every window
  title – file names, mail subjects, web pages. Sound only as an opt-in that keeps the **program and the matched
  project**, never the titles; not in a first step.
- **Recommended: C, built as A first.** A1: Fresing Render records into a small open log folder of its own
  (`%LOCALAPPDATA%\Fresing\Project log\`) – useful alone, with no window yet. A2: the window in the app. A3: Copy for AI
  and CSV. Later, ToolBox reads the same folder, adds typed hours, a timer and (opt-in) the program in front, for all
  his work. No change to the toolbox format is needed for that.
- **Off until the user turns it on**, his own view only, nothing a manager can open; a company's set-up file can switch
  it off for everyone, never on. Never in or beside a project, backup, customer folder or 3D page.

## 2. What he needs to get out of it – and the fewest fields

| Question | What answers it |
| --- | --- |
| Hours per project and per kind of task | own entries: project, day, kind, seconds |
| Per week | the day of each entry |
| Own hours and PC hours per finished second of video, per still, per 3D page | PC entries: project, what (video, still, 3D page, bake, clash, time test), busy seconds, finished (seconds of video / 1), final or draft |
| Which step of the app costs the most time | the kind = the app's stage while measured |
| Which notes are wishes for the app | notes: time, project, text, wish yes/no, and for a wish the app version and stage |

**The fewest fields.** A *project*: a key, his name for it, the files known for it. An *own entry*: project, start and
end (or a day), kind, seconds, source (measured / typed / changed – a change keeps the measured number beside it). A
*PC entry*: as above. A *note*: as above. Nothing else – no rates, no money (not in this task).

**Kinds of task (proposed).** The app's six stages – Import & structure, Looks, Motion & rigging, Scene & surroundings,
Animation, Render & export – measured; and six typed ones – CAD preparation, Meetings & calls, Waiting for a render,
Changes after feedback, Fixing the app, Other. His own kinds can be added (a name, nothing more). "Waiting for a render"
is *his* time when he cannot work on (the PC's time is apart anyway).

## 3. What is "a project"

A job has several files (versions, copies, the files of 0551's "bring in from another project"), files get renamed and
moved, work starts before the first save, and two app windows can be open. Proposed, and played in the prototype:

1. **A random key** (`p` + 10 hex digits) the app keeps in the project file as a scene property – nothing else: no
   name, no hours. A copy that goes to a customer carries 10 meaningless characters. The **name** he picks lives only in
   the log (suggested once from the file name: "Pump_skid_video_v3 final (2).blend" → "Pump skid video").
2. **A file with no key** (older, or from a colleague): found by its path, then by its base name; else a new project
   that the window lists under "New – is this one of yours?" with one-click "Add to …".
3. **Save as** keeps the key. A new *version* (same base name) asks nothing. Another name ("Hoist frame video" from
   "Pump skid video v3") asks once, in the log window, not in a pop-up: "still 'Pump skid video', or a new project?" –
   counted to the old one until he answers; "new" moves the time since the Save as.
4. **Unsaved work** gets a key at its first minute; saved, it keeps its minutes. Never saved: "Not saved yet – <model>
   <date>", to add to a project later.

| Case (played, `CASES.md`) | Came out |
| --- | --- |
| Renamed and moved in Explorer, key in the file | same project, nothing asked |
| Renamed, older file without key ("v2" → "v3 final") | found by its base name |
| Renamed to "PSV.blend", no key | a new project, listed to merge (cannot be guessed) |
| Save as v2 → v3 | same project, nothing asked |
| Save as another job's name | asked once; "new" moved the hour since the Save as |
| 45 min before the first save | stay with the project |
| Two windows, two projects, three switches in an hour | 0 h 30 + 0 h 30 = exactly 1 h (0181's clock: 1 h 02) |
| One project in two windows, switching every 40 s | 1 h 00, counted once |
| 23:00 – 01:30 | Friday 1 h 00, Saturday 1 h 30 |
| The night the clocks go forward, 01:00 – 04:00 on the clock | 2 h 00 (moments are kept, days by local time) |
| PC asleep 17:00 – 08:00 | the night not counted |
| Clock set back 40 s by the time sync | no negative time |
| A crash after 47 min 30 s | 30 s lost (the open span is written every 60 s) |
| A line cut off by a power cut | skipped; the rest reads |
| A 3 h render while he works in CAD | own 0 h 30 (setting it up), PC apart |
| A correction (measured 1 h 40, he sets 1 h 00) | both kept; the overview shows his |
| Two windows and the renderer writing at once (3 real processes x 400 lines) | 1,200 lines, none lost or broken (one lock file) |

**The rule that makes two windows right:** each window writes *spans* (from its first to its last input, no gap over
2 min). Where spans of two windows overlap in time, the one that started later wins while it lasts – the user's input
went to that window. A same-project overlap is then counted once by itself.

## 4. The options

| | **A – a window in Fresing Render** | **B – a tool of ToolBox** | **C – both: the app measures, ToolBox collects** | **D – an existing tool** |
| --- | --- | --- | --- | --- |
| Fills in by itself | own time per project, day, stage; the PC's renders, bakes, exports with finished seconds of video | with the opt-in: time per program in front, matched to a project by rules on the title; idle from Windows | everything of A; with ToolBox, B's program time too | ActivityWatch / ManicTime: the program and title in front, idle [source / snippet]; none knows the app's stage, renders or finished seconds |
| He types | CAD, calls, changes by mail – in the app's window | everything that is not program time; start / stop timer from the tray | outside-the-app hours in ToolBox (or in the app) | projects, tags or rules |
| Works without the other app | yes | yes (no app detail) | A alone yes; ToolBox adds | yes |
| Notes, wish for the app with version and stage | yes, from where he works (top bar, a key) | notes yes; version and stage only by hand | yes (A) | notes yes, wishes by hand |
| Copy for AI, CSV | yes | yes | yes, from either | export (JSON / CSV), the markdown by hand |
| Worker tasks | 3 here (A1 – A3) | 2–3 in ToolBox (its lead) | A1 – A3 + 2 in ToolBox | none; a how-to |
| Risks | the app grows; a window in Blender is plainer than a web page; the log lost at an uninstall if kept in `config\` (section 7) | no app detail; Electron foreground watching = a native module and a privacy question; nothing for a user without ToolBox | two apps write one folder: one written format and one lock rule (both in the prototype) | cloud ones send everything away (against rule 7); the local ones log every window title; no app stages |

**D in detail** – what each would mean for him (prices for one user, before VAT unless said):

| Tool | Licence, price | Where the data is | Automatic? | Export |
| --- | --- | --- | --- | --- |
| ActivityWatch | MPL-2.0, free [source] | on the PC [source] | yes: program + window title, idle from mouse and keyboard [source]; no typed hours, projects only by category rules | JSON, REST API on the PC [source]; CSV [snippet] |
| ManicTime | closed; a free version for one PC, Pro ~US$ 87 once or ~US$ 9 / month in the cloud – sources disagree [snippet] | on the PC, own server, or their cloud [snippet] | yes: programs, documents with paths, websites, away time [snippet] | CSV [snippet] |
| Toggl Track | closed; free plan; Starter ~US$ 9 / month yearly [snippet] | their cloud [snippet] | timer; desktop timeline of programs and titles, idle question [snippet] | reports; CSV per plan not checked |
| Clockify | closed; free plan; from ~US$ 4 / month yearly [snippet] | their cloud; offline mode a paid feature [snippet] | timer; desktop auto tracker of programs over 15 s; idle [snippet] | CSV, Excel, PDF [snippet] |
| Kimai | AGPL-3.0, free self-hosted; cloud from €2.99 / month yearly [source / snippet] | own server (PHP, MariaDB, Docker) or their cloud [source] | no: timer and typed [source] | JSON API [source]; CSV not checked |

None does most of it: the cloud ones break "nothing is sent", the local automatic ones log every title and know nothing
of the app's stages, renders or finished seconds of video; Kimai is a server to run. **ActivityWatch** is the honest
choice if he only wants "where did my PC time go, in all programs" today, for free – beside A, not instead of it.

## 5. Option A – inside Fresing Render

- **What fills in by itself:** 0181's presence marks (a mouse move, click or wheel in an app window, at most one a
  second) extend a span of the open project; the stage of the last used function divides it (as today). The background
  renderer writes a PC entry at each job's end: project key (put into the job at Add), what, busy seconds (its frames'
  render + save times, which `queue.py` already returns per frame), seconds of video, final or draft (`quality`).
  The long jobs (web 3D export, bakes, clash check, liquid) write theirs at their end, in the app.
- **What he types:** hours outside the app (a day, a kind, minutes, a line), or a start / stop timer in the window.
- **Correcting:** a day · project · kind total can be changed (both numbers kept, "measured 1 h 40" beside it); a span
  can be moved to another project; a whole project merged into another.
- **Where it opens:** Fresing menu > **Project log…** – a window of its own, made like Fresing Settings (`ops_setup.
  open_window`, its own mark), tabs Hours · Overview · Notes · Copy. In the **top bar**, after Lead motions: one quiet
  line "⏱ Pump skid video · 1 h 12 today ▾" – its popover has **Note…**, the project's name, and "Not this project…".
- **A note without leaving the work:** the top bar's Note… or a key (to be picked with the lock's `APP_KEYS`), one line,
  Enter. A tick **"Wish for the app"** adds the app version and the stage at that moment.
- **Shown nowhere else:** no panel in the side panel; nothing at a redraw.

## 6. Option B – a tool of ToolBox

- Fits the window as a built-in page (like Settings), not as a web tool: a web tool in a tab cannot read
  `%LOCALAPPDATA%` (Chrome refuses AppData, `toolbox-format/CLAUDE.md`), the window's own page can through its main
  process. The tray menu gets **Start timer · <project> / Stop** and **Note…**.
- **What Electron brings:** `powerMonitor.getSystemIdleTime()` (seconds since the last input, Electron ≥ 6; ToolBox uses
  45.2.3) [source] – idle detection with no native code. The program in front needs a native call: the npm package
  `get-windows` (MIT, Windows 7+, a prebuilt N-API module, returns title, owner name, path, process id) [source], or
  `koffi` (MIT from 2.3.9; older versions AGPL / LGPL) calling `GetForegroundWindow` / `GetWindowTextW` [source].
  Either is Windows-only code: an independent review and a test on GitHub's Windows machine.
- **What it would see:** every title – "Pump skid.iam – Autodesk Inventor", a mail's subject, a web page. Proposed:
  keep only the program and, when a rule matches (a project's file names), the project; drop the title at once; off by
  default; one line in its window says what it keeps.
- **Files it would touch there** (for its lead): `app/window/` (a page `log.html/js/css` or a section of `shell.js`),
  `app/main.js` (tray entries, the idle poll), `app/lang/en.json`, a new `app/log.js` (the folder reader / writer, the
  lock), tests; `package.json` only with the program-in-front step.

## 7. Option C, and where it is kept

- **One folder both apps use:** `%LOCALAPPDATA%\Fresing\Project log\` (the user's own, never roaming, never synced;
  outside both install folders). **Not** the app's `…\portable\config\`: `Uninstall.bat` deletes the install folder with
  it (`installer/Uninstall-FresingRender.ps1` line 241) – fine for settings, not for a year of hours. Not `Documents`:
  often synced to OneDrive by a company.
- Inside: `projects.json`; one `YYYY-MM.jsonl` per month (append only: spans, PC entries, typed hours, changes, notes);
  `open-<window>.json` per running window (rewritten each minute: a crash loses at most a minute); `.lock` (one writer
  at a time: app windows, the renderer, ToolBox). Played year: **240 kB in 13 files**; reading and adding up a whole
  year 11–17 ms (two runs).
- **Smallest useful first step of C = A1:** the app writes the folder, nothing else. ToolBox's part later only reads it
  and adds its own lines (`"src": "toolbox"`). **A works alone** for a user without ToolBox; **C only adds**. No toolbox
  format change: nothing travels as a job. The folder's format is written once (a short `docs/PROJECT-LOG.md` here) and
  ToolBox's lead reviews it before ToolBox writes to it.
- **To a new PC:** the window's "Save a copy of my log…" (one zip) and "Read a log copy…" (lines merged by their ids,
  no doubles). The uninstaller leaves the folder and says so.
- **Never travels:** the project file holds only the random key; backups, the customer folder (0516), 3D pages,
  `Save a copy`, the render queue's copies hold nothing else. A test should prove it (no log text in a saved project).

## 8. Into an AI chat

"Copy for AI" = one block of plain markdown: the period, per project a table of hours per kind (measured or typed), the
PC's hours and what was finished, "per finished second of video", the notes by date, wishes marked. He picks the
project(s) and the period, sees exactly the text, and a tick replaces project names with "Project 1", "Project 2" (in
the notes too). The invented three weeks: **2.1 kB, ~530 tokens** (`copy-for-ai.md`, `copy-for-ai-anonymous.md`); a
year of one busy project stays far below any chat's limit. A separate **Copy the wishes** (`wishes-for-the-app.md`) is
ready for his lead chat: date, version, stage, the line. **CSV** (`hours.csv`): one row per day · project · kind, ISO
dates, the separator and decimal sign from `core/csv_out.py` (here the Dutch ";" and ","), UTF-8 with BOM, Windows line
ends.

## 9. Other users – the rules (not legal advice)

All [snippet] unless marked – read again at the source before `docs/COMPANY-USE.md` quotes any of it:

- **Autoriteit Persoonsgegevens** ("Controle van personeel" / "Monitoring employees"): monitoring must be necessary and
  the least intrusive way; staff are told in advance what, why, when and how; a DPIA first for large-scale or systematic
  monitoring; with a works council, its consent.
- **Wet op de ondernemingsraden art. 27 lid 1 sub l:** the works council's consent for a rule on systems "aimed at or
  suitable for" watching presence, behaviour or performance – "suitable for" means a system that *can* be used is
  already covered (Dirkzwager's reading). A works council is compulsory from about 50 people.
- **GDPR art. 88** (member states may set rules for work data, with safeguards) and **art. 35** (DPIA before likely
  high-risk processing).
- **EU Court C-55/18 (14 May 2019):** employers must have a system that measures each worker's daily working time – a
  different thing: a *company's* time registration, not this.

**Proposed default:** off until the user turns it on (Fresing Settings > Project log, one switch, with a line saying
what is kept and where); only his own view; no export the company can trigger, no network, no folder on a share; the
set-up file of 0272 can say `"project_log": false` (it then cannot be switched on), never `true`. It is a tool for the
person using it, not for an employer – and the app says so.

**`docs/COMPANY-USE.md` would need** a section "The project log": off by default; what it keeps and where (the folder,
the files); that nothing leaves the PC (a test checks the module imports no network library, as 0181's); that the
project file only gets a random key; the switch a company can set; a sentence that a company that *wants* to use it
for staff should ask its works council and privacy officer first; and a line in its "files on the PC" table.

## 10. Cost

- **A redraw:** nothing – the log is never read at a redraw; the top bar's line shows a number worked out once a minute.
- **A mark:** 2.1 µs in the prototype (plain Python, web machine; the app takes at most one a second). 0181 measured
  ~0.01 ms for a click.
- **The disk:** one write a minute while he works (the open span), one line per closed span; a played year 240 kB,
  largest month 35–37 kB. One file per month keeps a damaged file small and a copy for a new PC simple.
- **Two windows at once:** a lock file (exclusive create; stale after 30 s, as `queue_store`'s); a window that finds it
  busy keeps its lines in memory and writes them at the next minute. Played with three processes: no loss.
- **Settings:** two preferences (on, the note key) by `PREFS` in the log's own module; one saved field (the project
  key, a scene property – `tests/data/compat/fields.json` kind "stamp").

## 11. Open points

- The research facts marked [snippet] (prices, the AP pages, WOR wording, GDPR text) must be read at their source
  before anything quotes them; this session could not open those sites.
- Whether the key may sit in the project file is the owner's choice (pick 4); without it a rename to an unrelated name
  is a new project he merges by hand.
- 0181's own two-window loss (last writer wins) and double count are real today, small, and outside this task: a
  follow-up for the usage tracker's lane if the owner wants.
- The note key: which key is free outside Full access must be checked in `lock.APP_KEYS` / Blender's keymap.
- The program-in-front watcher: its matching rules (file names in titles) were not prototyped.
