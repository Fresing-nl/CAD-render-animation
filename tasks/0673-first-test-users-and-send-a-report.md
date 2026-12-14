# 0673 – Study: ready for the first test users – Send a report round 2 and the tester kit (findings only)

**Who:** worker · **Status:** done – findings (14 Dec; pick page `tasks/0673_page/`) · **Branch:** `task/0673-first-test-users-and-send-a-report`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0673-first-test-users-and-send-a-report.md`, `tasks/0673/`, `tasks/0673_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

**0288** (`tasks/0288-study-user-feedback-data.md`, page on branch `task/0288-study-feedback-data` – never published)
studied learning from users on 0.2.2xx. Redo it on today's app and widen it to **the first test users** (owner 8 Dec:
after the baseline; no public release until it can be sold; never collect data for selling – "Send a report" first,
opt-in statistics later):
1. What the app already has: backups (0246), crash recovery (0563), the PC check, the update notice, logs, the Learning
   hub. What a tester hits that we would never hear about.
2. "Send a report": what it holds (version, PC, the log tail, the last crash log, a screenshot the user sees, the
   project only when he ticks it), how it is sent without a server of our own (e-mail draft, a GitHub issue form, a zip
   to attach – cost and privacy of each), what never goes in (CLAUDE.md, 0288's list).
3. The tester kit: who (a handful – the owner's colleagues? a student?), the installer route, a short "first hour"
   task list, what we ask them, how their findings become rows. Licence / company questions → name them, not legal advice.
4. A prototype of the report window on the task branch; **pick page** (radios ★, Copy line).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0673/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0673/`
- [x] TASKS.md row "done – findings (pick page `tasks/0673_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 13–14 Dec 2026, on 0.2.523. Prototype on branch
`claude/task-0673-findings-bvlg1o` (never merged; the session's branch name stands in for `task/0673-…`). Pick page:
`tasks/0673_page/index.html`. Scripts, pictures and samples: `tasks/0673/`.

### In short

1. **Today a tester's faults mostly never reach us.** A Python error in a button, a timer or a handler goes only to
   `Fresing Render console.log` next to the program – and that file is **started afresh at every start**
   (`winexe.output_to_file`, mode `"w"`), so after a crash and a restart the evidence is gone. Nothing reads Blender's
   crash file. After a crash the app says something only when a backup is newer than the saved project.
2. **"Send a report" can be built with no server at all**: the app makes a zip (the report text + optional picture /
   project) in `Documents\Fresing Render\Reports`, shows it in Explorer and opens a short e-mail draft – the tester
   drags the zip in and presses Send. A prototype of the window works in the real app (Linux, 10/10 checks).
3. **Measured:** Blender 5.2.3 prints the Python errors of buttons, timers and handlers through Python's `sys.stderr`,
   so the app can keep **its own log** that survives a crash (prototype: `fresing_log.txt`, ≤ 400 KB, never sent by
   itself). The report scrubs paths and names out of it – no made-up name or folder was left (35 tests + the real app).
4. **The tester kit is small:** the normal installer, a one-page "first hour" list (8 steps, ~60–90 min), the existing
   Help > Test the app – OK / Problem…, and Send a report at the end. 3–5 known CAD users are enough for the first round.
5. **Before the first tester:** the baseline (not set yet – `BASELINE_FORMAT = None`), 0670's crash fixes, task R1
   (report + log) and R2 (crash notice). Four questions for the owner below; none is legal advice.

### 1. What the app already has – and what a tester hits that we never hear about

Read in the code (0.2.523; two read-only helper agents mapped it, I checked the key places):

| Already there | Where | Good for testers? |
| --- | --- | --- |
| Backups every 5 min, keep 5 + one a day for 7 days (0246) | `core/backups.py`, `blender/backups.py` | yes – lost work is rare |
| Start question after an unclean end, **only if a backup is newer than the saved project** (0448 / 0525) | `backups.crash_offer`, session marker `ended` in `fresing_backups.json` | half: a crash with no newer backup is silent |
| "Started without the Fresing Render layout" after Blender's crash box Restart (0563) | `blender/app_layout.py` | yes, but it does not say a crash happened |
| PC check (Quick ~3 min / Full ~15 min), text block in `fresing_pccheck/last_run.txt`, scrubbed reasons | `pccheck/` | yes – its text block is safe to send |
| Self-test report on the Desktop | `selftest.py` | **not safe to send as is**: computer name, install path (holds the Windows user name), raw tracebacks |
| PC check HTML report | `pccheck/core.py` | **not safe as is**: raw reasons + full tracebacks under "Details for the developer" |
| Update notice + Update now; Help > Check for updates | `updates.py` | yes; a failed check shows only on Settings > Updates |
| Help > Test the app – OK / Problem… (0521): OK / Problem / note per hub stop, Copy results | `ops_tour.py`, `tour.results_text` | yes – the tester's checklist already exists |
| Usage counts (My usage), local only | `core/usage.py` | not needed for a report (0288's step 2 is later) |
| Issue forms with a required "no confidential models" tick; private reports via the Security tab | `.github/ISSUE_TEMPLATE/`, `SECURITY.md` | for public bugs only; needs a GitHub account |

**What a tester hits that we would never hear about:**

| # | What happens | What the tester sees | What we get today |
| --- | --- | --- | --- |
| N1 | A Python error in a Fresing button | Blender's red line in the status bar | nothing: the trace is in `console.log`, wiped at the next start |
| N2 | An error in a timer / handler / panel draw | nothing, or a panel that stops drawing | nothing (same file) |
| N3 | Blender crashes (0565's class) | the crash box; Restart → "layout missing" | nothing: no code reads `blender.crash.txt` |
| N4 | Crash with backups off or no newer backup | no question at all | nothing |
| N5 | A clash-check helper dies | a slower check | nothing (`clash_pool` stderr → DEVNULL) |
| N6 | Update check fails (proxy, offline) | nothing at start | only on Settings > Updates |
| N7 | A render-queue job fails | "failed" + 6 log lines | the full trace stays in `fresing_queue/runs/<time>/log.txt` |
| N8 | Something is just confusing | – | nothing, unless he writes |
| N9 | SmartScreen / Smart App Control (unsigned installer and program) | "Windows protected your PC" (README says More info > Run anyway); "safe start" fallback | nothing |

Also counted: about 1,318 `except Exception` in `blender/`, about 424 of them followed by `pass` – most are right (a
UI must not fall over), but each hides a fault from us. R1's log gives the worst of them one line each (R4).

### 2. "Send a report"

**What it holds** (prototype `fresing_render/core/report.py`, each part a tick; the real-app sample is
`tasks/0673/sample_report_real_app.txt`):

| Part | Ticked at the start | Reduced to |
| --- | --- | --- |
| What happened (his own words) | – (a text field) | kept as typed, but known names → `<name>` |
| App and PC | yes | version; Windows release name; processor family, cores in steps, memory size, GPU family, driver main number (0288's buckets) |
| The last errors of the app (≤ 5) | yes | traces from the app's log: own frames kept (public code), other files → `<other file>`, messages scrubbed |
| The last crash | yes | Blender's crash file: frames with folders taken off, "Loaded modules" left out, Python frames as above |
| End of the app's log (60 lines) | yes | scrubbed line by line |
| Backups | yes | on / off, every N min, time of the last backup |
| The last PC check | yes | its own text block (already scrubbed), PC line left out |
| Learning hub marks | yes | Copy results' text |
| A picture of the window | **no** | PNG in the zip; he sees it first (build task) |
| The project | **no** | a compressed copy in the zip, with its size; only he can tick it |

**Never:** names of parts, files, folders, projects, the user, the computer or the company; paths; anything not ticked.
How: the secrets of this PC are the Windows user, the computer, the home folder, the open project's file / folder name
and every object and collection name of the project (`core.report.secrets_here`); then 0288's three scrub rules.
`leaks()` looks for what is left; the tests and the real-app run want nothing (an apostrophe is no quote – fixed after
the first real-app run).

**How it is sent – compared** (no server of ours in any of them):

| Route | Attachment (zip, picture, project) | Account | Private | Cost | Verdict |
| --- | --- | --- | --- | --- | --- |
| **A ★ zip + short e-mail draft** (`mailto:` with a ≤ 1,500-character body; Explorer shows the zip; he drags it in) | yes, by hand | no | yes (his mail → Fresing's mailbox) | 0 | works with every mail program; one drag |
| B Simple MAPI draft with the zip attached | yes, automatic | no | yes | 0 | classic Outlook / Thunderbird only; **new Outlook for Windows does not support MAPI** (search, Microsoft Q&A, community answers – to check on the owner's PC). Later, as an extra |
| C GitHub issue form (link with version / Windows / GPU filled in) | drag into the browser | GitHub | **public** | 0 | public bugs only, never the zip |
| D A shared folder (OneDrive / Teams link from the owner) | yes | the owner's | yes | 0 | fine for big projects; one more thing to explain |
| E Upload to a Fresing server | yes | no | yes | a server | 0288's step 2 – not for the first testers |

Facts: `mailto:` has no attachments (RFC 6068 defines headers and `body` only – search snippet of rfc-editor.org);
long `mailto:` links are said to fail silently in Outlook above ~2,000 characters (a vendor guide, search snippet –
not measured). So the body stays short and the report travels in the zip. The prototype's link for a typical note is
well under 2,000 characters (test).

### 3. The tester kit

**Who:** 3–5 people who use Inventor or Fusion (or another CAD program) on Windows 11 and have their own assemblies:
ideally two from different companies, one student, one with a weak laptop GPU. A handful is enough to find the faults
that block everyone; more people bring the same faults twice.

**The installer route** (unchanged, read in `docs/README-install.txt` and the installer): the release zip →
`Install.bat` (no admin rights; it downloads Blender ~400 MB and the assets pack up to ~300 MB) → SmartScreen's
"More info > Run anyway" (the installer is not signed – COMPANY-USE.md). Updates come by themselves (Update now).
A tester can be held on one version with `Install.bat -UpdateUrl <folder>` (COMPANY-USE "Holding one approved
version") – not needed: the report always names the version.

**The first hour** (draft for `docs/TESTERS.md`, the owner's words to replace mine):
1. Install (10–20 min, mostly the download). Note anything Windows asked.
2. The first-start set-up: answer it, run "Your PC".
3. Help > PC check… > Quick (3 min).
4. Help > Test the app – OK / Problem…: go through 5–10 stops of the Learning hub, OK / Problem each.
5. Import one of your own STEP assemblies (never send it).
6. Make one picture (Render image) and one short animation (a joint moving, Build & play).
7. Close the app and open the project again.
8. Help > Send a report… – **also when everything went well**: tick what you like, write two lines, send the zip.

**What we ask them** (five questions, in the e-mail draft): what did you try to do; where did you get stuck; what
looked wrong; what was slow (rough seconds); would you use it for your work – why / why not.

**How findings become rows:** every zip goes into one place the lead reads (outside this public repository – the zips
are not committed, even scrubbed); the lead writes one row per distinct problem in a findings file
(`tasks/testers/round-1.md`: tester letter A–E, version, what, severity crash > lost work > error > confusing > slow),
then fix rows by file set as usual. Tester names never appear in the repository.

**Licence / company questions to name (not legal advice – for the owner's advisor):**
- The app is GPL-3.0-or-later: a tester who gets the installer may pass it on, and an NDA cannot forbid that (GPL
  section 10, "no further restrictions"). The release page is public already. Is that fine for "no public release until
  it can be sold"? (Likely yes: "release" = announcing it, not the files.)
- The assets pack's own licence (0343 / 0344: companies pay) – testers in a company use it before any shop exists: a
  one-line "free for testers until <date>" in the tester note?
- A tester who ticks "the project" sends his company's design: a short written note on how Fresing keeps and deletes
  it (e.g. deleted when the fault is fixed, at most 3 months), and whether his employer allows that.
- Reports carry the tester's e-mail address (his mail program adds it): personal data under the GDPR – how long kept.
- Testers who are colleagues: whether their company's IT rules allow installing a portable, unsigned program.

### 4. The prototype (branch only)

- `fresing_render/core/report.py` – no Blender, no network import: buckets, scrubbing (from 0288), the app's log
  (`Log`: a tee for stdout / stderr, a time per line, cut to its newer half past 400 KB, a failing write is dropped),
  `errors_in` (tracebacks in the log), `crash_files` / `strip_crash`, `report_text`, `bundle` (zip, temporary name
  first), `mail_body` / `mailto`.
- `fresing_render/blender/ops_report.py` – Help > Send a report… as a function window (0282 pattern): the note, ticks,
  **Make the zip and an e-mail**, **Copy the text**, **Show the folder**, the report word for word under them; the log
  starts at register (after `winexe.output_to_file`); a screenshot of the main window and a compressed copy of the
  project when ticked. One added call in `fresing_render/__init__.py`.
- `tests/test_report_0673.py` – 35 tests with the socket blocked: every part, unticked parts left out, the note kept but
  scrubbed, the log tee (lines, cut, an unwritable folder), crash files newer than a time, a Windows-like and a measured
  Linux crash file, the zip and the mail link, 20 random traces, no network import.
- `tasks/0673/ui_proto_report.py` – real app under xvfb at 2560 × 1440: imports the test crane, renames a part like a
  client's, saves it in "Klant Acme\Pump skid rev4.blend", raises an error in a button and in a timer, opens the window,
  makes the zip.

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3; nothing on Windows or the owner's PC):
- `pytest tests/test_report_0673.py`: 35 passed, 0.2 s.
- Real app: **10 / 10 checks** – the log catches the button's and the timer's errors (and the previous run's error
  survived the restart), the window opens, the zip holds `report.txt` + `window.png`, no made-up name / folder / path
  in it, the note kept with the part name as `<name>`. Report 4 KB, zip 2–50 KB without a project.
- `tasks/0673/stderr_capture_test.py` (background Blender): a handler's and an operator's trace pass through
  `sys.stderr`; Blender's own C log lines (`bpy.rna | ERROR …`) do not – they are not needed (the trace is there).
- Blender's crash file on Linux: `/tmp/blender.crash.txt` (system temp folder, `blender.crash.txt` when no project is
  saved) – a forced crash (`ctypes.string_at(0)`); 2,617 bytes, 1,275 after `strip_crash`
  (`tasks/0673/crash_file_linux_stripped.txt`). Python frames there read `line 548 in string_at` (no comma).
- **The window picture came out black** under xvfb (`screen.screenshot` with software OpenGL). Expected to work on a
  real graphics card – R1 checks it on the owner's PC, else takes the picture another way.
- Not measured: Windows' crash-file place (Blender's manual: the temporary directory), `mailto:` in Outlook classic /
  new Outlook / Mail, MAPI.

Pictures: `tasks/0673/img/01_report_window_whole_screen_2560.png` (whole screen, 2560 px),
`02_report_window_100pct.png` (the window at 100 %). Test crane only.

**Subagents:** two read-only Explore agents mapped (1) errors, logs, crashes and background jobs, (2) the install
route, updates, first start, network table, licence and the baseline. Their key claims (`winexe.output_to_file` mode
"w", no crash-file reader, `crash_offer` only with a newer backup) were checked in the code. No independent review of
the prototype (findings only; R1's real code should get one, with R2's Windows parts).

### Choices for the owner (pick page `tasks/0673_page/`)

- **Q1 How a report travels:** **★ A zip + a short e-mail draft** (works with every mail program, nothing of ours in
  between) · B also attach automatically for classic Outlook (later) · C GitHub issue form · D a shared folder.
- **Q2 Who tests first:** **★ 3–5 CAD users you know** (two companies, one student, one weak laptop) · B one company's
  team · C an open call on the site.
- **Q3 When:** **★ after the baseline, 0670's crash fixes and R1 + R2** (very stable, and every fault reaches us) ·
  B now with Help > Test the app and e-mail only · C after R1 only.
- **Q4 The app's own log:** **★ always on, on the PC only (≤ 400 KB), sent only inside a report** · B only after a
  "tester" switch in Settings · C no log, the report reads the console file.

Also needed from the owner: the receiving address (a separate one on Fresing's domain is easiest to share and filter).

### For the lead – proposed tasks (number left blank)

| Title | Files owned | Waits for | Model · effort |
| --- | --- | --- | --- |
| **R1 Send a report + the app's own log** – the prototype made real: window, ticks, zip, mail draft, Copy; picture shown before it goes in; the log tee; function entry (`core/functions/help.py`), guide section, tour stop, PC-check line `help.report` (builds the report from the PC's real files, fails on any leak), COMPANY-USE line (nothing reaches the network), CHANGELOG | new `core/report.py`, `blender/ops_report.py`, `tests/test_report.py`, `tools/ui_test_report.py`; `__init__.py` one added call (adds only) | owner Q1, Q4, the address | Opus · Medium |
| **R2 Crash notice at start** – Blender's crash file newer than the last clean start (the backups' session marker): one start question "Fresing Render closed unexpectedly … Send a report… / Not now" also when no backup is newer (merged with the backup question when there is one); keep the previous console log (`Fresing Render console previous.log`) instead of wiping it; Windows crash-file place measured on the owner's PC; independent Windows review | `core/backups.py`, `blender/backups.py`, `blender/ops_backups.py`, `winexe.py`, `blender/app_layout.py` (its line says "after a crash") | R1 | Opus · Medium |
| **R3 Safe to send: self-test and PC check HTML** – scrub the self-test text (computer name, install path, traces) and the HTML report's reasons / developer details with `pccheck.core.scrub`; a leak test on both | `selftest.py`, `pccheck/core.py`, `pccheck/runner.py` | – (beside R1) | Sonnet · Medium |
| **R4 Quiet faults get one log line** – the ten swallowing places of section 1 (queue start, update check, start question, compat stamp, clash helpers' stderr into the log …) print one plain line; `clash_pool` stderr to the log, not DEVNULL | `blender/handlers.py`, `blender/updates.py`, `blender/compat.py`, `core/clash_pool.py`, `queue_runner.py` | R1 (the log) | Sonnet · Medium |
| **R5 Tester kit** – `docs/TESTERS.md` (first hour, the five questions, how reports are kept and deleted), a tester note for the e-mail, `tasks/testers/` findings template (no names), README-install link | `docs/TESTERS.md`, `docs/README-install.txt`, `tasks/testers/` | owner Q2, Q3; the advisor's answers to section 3's questions | Sonnet · Low |
| R6 (later) automatic attachment via Simple MAPI for classic Outlook, after measuring on the owner's PC | `blender/ops_report.py`, new `winmail.py` | R1, owner's measurement | Opus · Medium |

Running tasks touched: none of these files belong to 0585g / 0621f. **0670** (crash hunt) finds the crashes R2 will
report – R2 should start after 0670's fix rows, so its test uses a real crash sequence. R3 touches `pccheck/` (shared,
"everybody appends") only in `core.py` / `runner.py`, not the lines. 0288's step 2 (opt-in statistics) stays later.

**Open points:**
1. Windows: the crash file's place, `mailto:` with Outlook classic / new Outlook / Mail, the window picture on a real
   GPU – R1 / R2 measure them on the owner's PC (numbered steps in their briefs).
2. Search facts (MAPI in new Outlook, `mailto:` limits, RFC 6068) are snippets, not pages read.
3. Leftover branch for the owner to delete later: `claude/task-0673-findings-bvlg1o` (the prototype).
