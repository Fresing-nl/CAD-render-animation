# 0670 – Crash hunt: undo, redo, file open / save and windows in the real app (findings only)

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0670-crash-hunt-undo`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0670-crash-hunt-undo.md`, `tasks/0670/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner's 7 Dec crash (0565: Ctrl+Z after Paint faces → access violation in a memfile undo) was found by hand.
Before first test users (after the baseline) the app must be very stable. **Hunt systematically in the real app** (the
way the real-app tests start Blender on Linux, with a window – `tools/ui_test_*.py`):
1. List every Fresing operator (`bpy.ops.fresing.*`, ~800) and every function window / modal (`form_window.WINDOWS`,
   the modals 0565 listed). Sort by risk: changes data blocks, runs modal, adds / removes objects, uses handlers / timers.
2. For each (as many as the night allows, highest risk first): run it on the test-tour project it belongs to, then
   **undo, redo, undo twice, undo past its start**, File > Revert, File > Open another project while its window is open,
   New project, quit with "Don't save". Watch for: a crash (`blender.crash.txt`), Python errors in the log, a window
   that keeps drawing on freed data, lost work (the backup offers it?), a stuck modal.
3. Every crash: the shortest sequence that crashes (a script that does it every time), the crash log's top frames, and
   which Fresing code was last on the stack. Python errors: the traceback.
4. Fuzz once: 30 min of random operator + undo sequences on the crane and the ship project (seeded, the seed in the
   report). Then group into fix rows by file set (severity: crash > data loss > error > drawing).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0670/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0670/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Interim (14 Dec, work in progress – the full report follows in this section).** First crash found: **Quick look →
Ctrl+Z → Ctrl+Shift+Z stops Blender** (exit 139, 2 of 3 tries) on the Learning hub's crane, in the real app on Linux.
Repro: `tasks/0670/repro/quick_look_undo_redo.json` (run with `tasks/0670/hunt_run.py`). Harness and scripts in
`tasks/0670/`.
