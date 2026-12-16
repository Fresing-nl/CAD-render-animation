# 0733 – A PIN on the Client view

**Who:** worker · **Status:** open – can start · **Branch:** `task/0733-client-view-pin` or the session's
**Started by:** lead, 15 Dec 2026 (0663 choice 2 ★, owner 14 Dec; how long it holds: owner 15 Dec 22:30) · **Model:** Sonnet · effort Medium
**Area (files you own):** new `fresing_render/core/client_pin.py`, new `fresing_render/blender/client_pin.py`; `blender/lock.py`
(`FRESING_OT_client_unlock` and one call in `apply`); `blender/ops_workspace.py` (one row in the Workspace list, the `leave=True`
path), `blender/ui_topbar.py` (one row); `docs/guide/010-layout.md` ("Client view" only); additive: `core/functions/`, one PC-check line
in `pccheck/lines/app.py`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`; new `tests/test_client_pin.py`
**Waits for:** nothing (0700 merged 15 Dec, 0.2.568)

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Goal

You hand your laptop to a customer in the Client view. With a 4-digit PIN set, he cannot leave it by **Fresing > Unlock… > Leave
it**; you can.

## Decided

- **Optional.** Workspace > **Client view** stays one click and asks nothing (as today).
- **It holds until the app closes (owner, 15 Dec).** Kept in memory for the running app only: nothing in the project, nothing in
  the settings folder, no new saved field. Start the app again and there is no PIN. So a forgotten PIN never locks him out of his
  own work.
- **It keeps a visitor in the Client view; it protects no data.** Say exactly that in the guide and the tooltip. Never call
  it "secure", "protected" or "encrypted".

## Do

1. Read `tasks/0663-ai-user-tests-b11-sales-newcomer.md` row 21 and choice 2, `lock.py`'s header, 0449's and 0569's reports.
2. **Setting it:** a row **"Client view with a PIN…"** directly under Client view in the Workspace list (wherever that list is
   drawn; not shown in the Client view itself). A small dialog: the PIN twice, exactly 4 digits, shown as dots; a wrong second entry
   says so and stays open. OK switches to the Client view with the PIN on. Cancel changes nothing.
3. **Leaving:** Unlock… asks for the PIN in today's dialog (same title, same sentence about the workspace it goes back to). Wrong:
   "That is not the PIN." and the Client view stays. After 5 wrong tries in a row it waits 30 seconds and says how long is left –
   the window is never blocked while it waits. Leaving clears the PIN.
4. **Every way out asks.** List them from the code first (Unlock… in three places, the Workspace list, `ops_workspace.pick(…,
   leave=True)`, a workspace key, search, the Learning hub, a project opened over it, `Recover`, undo past the switch, the app's own
   "Open with the app's layout"). A person at the screen meets the PIN at each, or the way is shut as it is today. Scripts, tests and the PC
   check that call `pick(…, leave=True)` keep working: the PIN is asked by the buttons, not inside `apply`.
   **Opening another project** is not possible from the Client view today – keep it so; a PIN belongs to the running app, not to one
   project.
5. **What cannot be closed, say in the guide:** closing the window with its X and starting the app again.
6. The stored value is a salted hash (Python's own `hashlib`), never the digits; the digits never reach the console, a log, the
   report file or Blender's operator history (`SKIP_SAVE` + `HIDDEN`, no `REGISTER`; check `wm.operators` and the Info area).
7. CLAUDE.md §6: tooltips, guide paragraph (anchor `client-pin`), function entry `since="next"`, PC-check line `app.client_pin`
   (set, wrong PIN stays, right PIN leaves), search words ("password", "code", "lock"), a guide question. No tour stop needed: say so.

## Done when

- the row, the dialogs and the wait work in the real app (a new `tools/ui_test_client_pin.py` with `META`, or cases in the Client
  view's own real-app test): set → Unlock with a wrong PIN stays locked → the right PIN leaves → no PIN after a restart
- the plain Client view and Unlock… without a PIN behave exactly as before (their tests unchanged and green)
- the list of ways out in the report, each with what happens now
- `tests/data/compat/fields.json` unchanged (nothing saved); `changes/0733.md`
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

_Not started._
