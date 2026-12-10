# 0585c – Wave 0: the Client view's allowed list and the window kind declared on each operator

**Who:** worker · **Status:** open – can start · **Branch:** `task/0585c-declared-on-class`
**Started by:** lead, 10 Dec 2026 (owner's 0585 picks 17:57, all ★) · **Model:** Opus · effort Medium + **an independent
test agent** (a subagent that did not write the change writes the safety test)
**Area:** `fresing_render/blender/lock.py`, `fresing_render/blender/form_window.py`, one class attribute line in each
operator class concerned in `blender/ops_*.py` (~167 lines, mechanical), their tests, CLAUDE.md section 6 (where it
tells a task to add to `lock.ALLOWED` / `form_window.WINDOWS`).
**Not:** `__init__.py` / registration order (0585e, after this one); what any operator does.
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0585 row D: `lock.ALLOWED` (+ its counter) and `form_window.WINDOWS / POPUPS` are one-line lists every new
operator edits. After this task an operator says it on its own class – `fr_client_view = "<why it is safe>"`,
`fr_form = "window"` or `"popup"` – and the sets are built when the add-on registers.

## Do

1. Read `tasks/0585-study-many-small-tasks.md` section 2 row D. Build the sets from the registered classes in
   `lock.py` / `form_window.py` themselves (their own register step) – leave `__init__.py` alone.
2. **The Client view's safety must not move by one operator:** the independent agent first freezes today's
   `lock.ALLOWED` and `WINDOWS` / `POPUPS` from `main` into the test as literal lists; the built sets must equal them
   exactly. The old counter test becomes "every allowed operator says why" + the list printed in the test log.
3. A wrong attribute value (a typo like `"windwo"`) fails a test; an operator with no attribute is not allowed in the
   Client view (as today).
4. CLAUDE.md section 6: the new rule in one place; the old "add your line to …" sentences removed. Report: the paste
   line for open branches that still add to the old lists (they move their line onto their class when they merge
   `main`).
5. No visible change: version per CLAUDE.md, CHANGELOG "inner change – no difference for the user".

## Done when

- [ ] the built sets equal today's exactly (test by the independent agent); the Client view behaves as before
- [ ] lane run, `[full run]` green; merged the same day it is green (it touches many `ops_*.py` files); report + paste line

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
