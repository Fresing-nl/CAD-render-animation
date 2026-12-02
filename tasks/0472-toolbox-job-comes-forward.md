# 0472 – A job from Fresing ToolBox brings the app forward, with its box in view

**Who:** worker · **Status:** open – can start · **Branch:** `task/0472-toolbox-job-forward`
**Started by:** lead, 2 Dec 2026 morning (ToolBox lead's post 1 Dec night: the owner dropped a STEP of his own on
ToolBox 0.4.0, chose Fresing Render, the job arrived – but **the app stayed behind his other windows**; only the
sidebar box changed, low down under other panels; he thought nothing had happened: "it only makes a small popup,
doesn't open the app for you") · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/toolbox_inbox.py` (the look: a new waiting job), `fresing_render/winplace.py` (raise
exists; add a taskbar flash), `fresing_render/blender/ui_house.py` (the job box: draw it from one function the popup
can use too), `fresing_render/blender/ops_toolbox.py` (the popup), their tests (`tests/test_toolbox*.py`, a new
`tests/test_toolbox_forward.py` is fine), `docs/USER-GUIDE.md` (the ToolBox section), `core/functions.py` (additive:
`changed=` on the ToolBox inbox entry), CHANGELOG.
**Not:** `core/toolbox.py`'s format reading / writing (format 0.2 is fixed; 0.3 is ToolBox's), `ui_top.py` (0459, then
0468 T3), `lock.py`, `updates.py`, the router (ToolBox's repository).

**Running beside it now (2 Dec morning):** 0459 (merging: `logic.py`, `ui_top.py`), the merge train 0473 (merges only),
0470 (CI tools), 0471 (`tools/web_setup.sh`), 0447 (`ops_learning.py`, `ops_tour.py`, `ui_tour.py`, `ui_topbar.py`,
`hub_progress.py`), 0463 (`project_name.py`). None of them changes your files.

## Why

A person who sends a file to Fresing Render is waiting for it. Today the timer (every 2 s) takes the job and the box
"From Fresing ToolBox: <file> – Import now / Not now" appears in the sidebar's House area – often scrolled away, the
window behind the browser or minimised. Windows refuses a program that brings itself forward unless it was given the
right; ToolBox will ask its router to hand that right on right after the owner's click (`AllowSetForegroundWindow`,
the same call our own updater makes in `blender/updates.py` `quit_app`). When Windows still refuses, flashing the
taskbar button is the allowed way to say "look here".

## Do

1. **Once per job, when the look first sees it waiting** (only in the copy that took it; not while the Client view
   holds jobs back; not for jobs older than ~2 min found at the app's start – those only show as today): on Windows
   restore the main window if minimised and bring it forward (`winplace.raise_window`); when Windows refuses
   (`SetForegroundWindow` false), **flash the taskbar button** until the window comes forward (`FlashWindowEx`,
   `FLASHW_TRAY | FLASHW_TIMERNOFG`, a new `winplace.flash()`). On Linux / macOS: nothing to raise – step 2 still.
   Never raise again for the same job; never while a render, bake or import of this copy runs (the box waits as today).
2. **The box in view:** show the same box (file name, sender, Import now / Bake now, Not now) as a small popup in the
   middle of the main window (one draw function shared with the sidebar box; a timer-safe way with a window override –
   measure that it opens after a raise and does not steal keys from a modal tool; if no popup can open, open the
   sidebar on the Fresing tab instead). Its buttons do exactly what the sidebar's do; the sidebar box stays.
3. **Format 0.2 has no "a person is waiting" field:** decide from the job's `created` time (step 1's 2 minutes). Write
   in the report what you would read from a format 0.3 field if ToolBox adds one (the lead asked for it) – no code for
   0.3 now.
4. **Tests** (Linux, `winplace` stubbed): raised / flashed once per job; not for an old job; not in the Client view;
   not while a job runs; the popup and the sidebar draw the same rows; Import now from the popup starts the import.
   Windows part: `raise_window` / `flash` called with the main window's handle (a stub that records the calls).
5. **Guide** (ToolBox section: "the window comes forward; if Windows does not allow it, its taskbar button flashes"),
   tooltip of the popup's buttons as the sidebar's, function list `changed=`, CHANGELOG.

## Done when

- [ ] Points 1–5 done, or a report line saying why not
- [ ] Tests of your area locally; one `[full run]` green; version claim; merged; report filled in

**Owner's check:** Fresing Render open but behind a browser (then once minimised); drop a STEP on Fresing ToolBox and
choose Fresing Render → the window comes forward (or its taskbar button flashes) with the box in the middle; Import
now imports it. Until ToolBox's router hands on the right, expect the flash rather than the jump.

## Report (filled in by the chat that did the task)
