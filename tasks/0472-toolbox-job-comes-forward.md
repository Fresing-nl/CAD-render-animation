# 0472 – A job from Fresing ToolBox brings the app forward, with its box in view

**Who:** worker · **Status:** done (0.2.326) · **Branch:** `task/0472-toolbox-job-forward`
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

- [x] Points 1–5 done, or a report line saying why not
- [x] Tests of your area locally; one `[full run]` green; version claim; merged; report filled in

**Owner's check:** Fresing Render open but behind a browser (then once minimised); drop a STEP on Fresing ToolBox and
choose Fresing Render → the window comes forward (or its taskbar button flashes) with the box in the middle; Import
now imports it. Until ToolBox's router hands on the right, expect the flash rather than the jump.

## Report (filled in by the chat that did the task)

**Done in 0.2.326.**

What changed:
- `toolbox_inbox.come_forward` (run at every look of the inbox's timer): once per job that waits in this copy and was
  made less than `FRESH` = 120 s ago (job.json's `created`), not in the Client view, not while this copy is busy
  (`busy()`, a Toolbox bake or import): `bring_forward()` – Windows: `winplace.raise_window(main, MAIN)` (restores a
  minimised window), when `SetForegroundWindow` says no `winplace.flash(main, MAIN)` (new: `FlashWindowEx`,
  `FLASHW_TRAY | FLASHW_TIMERNOFG`). Older jobs (found at the start, or still waiting after 2 min) only show as before.
  A job that arrives while the app is busy comes forward if the work ends within the 2 minutes.
- The box: `fresing.toolbox_arrived` (`invoke_popup`, 360 px) draws `ui_house.draw_job` – the same function the side
  panel's box uses now. It opens once, only when the main window is in front (Windows: `winplace.is_front`) and no modal
  operator runs in it (`Window.modal_operators`: a grab, a box select … – the popup waits so it takes no keys). The mouse
  is put where the popup's middle lands on the window's middle (a popup opens at the mouse; on Windows the mouse is
  moved only when the window is in front). If no popup opens, the side panel opens on the Fresing tab at the House
  panel (`ui_header.show_panel`, `panels.open_to`). Its buttons are the side panel's own operators (same tooltips).
  Listed in `form_window.POPUPS`.
- `winplace`: `MAIN` key, `handle()` (also the process's only window when the main window is minimised and its client
  area matches nothing), `flash()`, `is_front()`; the handle is kept from every look while the window is on screen.
- Independent review of the Windows code (a helper agent that did not write it): ctypes types, FLASHWINFO, flags, HWND
  compare all right; two gaps fixed – a raise Windows says yes to but the window stays behind flashes once after 3 s,
  and a main window Windows never finds gets its box after 30 s without moving the mouse.

Tested: `tests/test_toolbox_forward.py` (12, winplace stubbed: raised once per job with the main window's key, flashed
when refused, the box waits for the window in front and for a modal tool to end, not for an old job, not in the Client
view, not while a bake runs, Linux = no raise but the box, the two review cases, the popup and the side panel draw the
same rows, Import now from the popup's button imports the STEP file – status done, objects in). Real app
(`ui_test_toolbox.py`, 21/21 locally on 4 cores): the popup opened once, in the middle of the window (looked at the
picture), with no modal operator running in the app (so the wait for one is not always on). The real `SetForegroundWindow`
/ flash on Windows is the owner's check (no Windows desktop here).

Measured: nothing slower – a look with no job does one list of waiting jobs; on Windows one `IsWindow` per look once the
handle is known.

Format 0.3 (asked by the lead): instead of the 2-minute guess I would read a job field such as `"attended": true` (set
by ToolBox when a person sent it by hand and waits; false for a batch / scheduled send), maybe with `"sent_by_click":
<ISO time>` so a copy started later can still tell a just-clicked job; and ToolBox's router calling
`AllowSetForegroundWindow` right after the click: with ASFW_ANY (-1) today, or with our process id if 0.3 adds a `pid`
field to `alive.json` (0.2's alive.json has none).

Runs: 4. A `[full run]` cancelled by my own fix push after the review (~5 min in); the second `[full run]` green; the
catch-up after the merge ran full and one real-app check of task 0444 (Blender's own render stops on Esc within 3 s:
3.48 s, the job took 30 min instead of 11 on a busy runner – no Toolbox job in that test) failed; the failed job was
re-run.

Open: the owner's check on Windows. Until ToolBox's router hands on the foreground right, expect the flash.

