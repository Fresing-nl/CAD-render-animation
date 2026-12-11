# 0585c – Wave 0: the Client view's allowed list and the window kind declared on each operator

**Who:** worker · **Status:** done (0.2.451, 10 Dec) · **Branch:** `task/0585c-declared-on-class`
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

- [x] the built sets equal today's exactly (test by the independent agent); the Client view behaves as before
- [x] lane run, `[full run]` green; merged the same day it is green (it touches many `ops_*.py` files); report + paste line

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026 (Opus · Medium) + one independent test agent.

**What changed:**
- Every operator that works in the Client view says why on its own class: `fr_client_view = "<why it is safe>"`
  (103 classes in 37 files, the reasons taken from the old list's comments). `lock.ALLOWED` is now built by
  `lock.collect()` from the classes' own bodies (never inherited) – at `panels.install` (before the polls are put on),
  at `lock.register()` and at the PC check's register (its two classes come later). `lock.allowed()` also asks a class
  registered after the last collect itself (the app template's `fresing.user_guide`). `ALLOWED_PREFIXES` unchanged.
  `lock.REASONS` = id → why, `lock.PROBLEMS` = classes with a bad value (refused).
- Every dialog says `fr_form = "window"` (44) or `fr_form = "popup"` with its reason as a comment (23);
  `form_window.WINDOWS` / `POPUPS` are sets built by `form_window.collect()` at its register (and the PC check's).
  Any other value (`"windwo"`) goes into `form_window.PROBLEMS` and in neither set.
- `view_nav.py` no longer adds to `lock.ALLOWED` at import; its three classes declare it.
- CLAUDE.md section 6: one rule "Declared on the operator's class"; the "goes into `lock.ALLOWED`" sentence and the
  `WINDOWS / POPUPS` inventory wording in section 3 changed. `__init__.py` untouched.

**Tested and measured:**
- `tests/test_client_view_frozen.py`, written by an independent agent that did not see the change: today's lists
  frozen from `main` 4e7033c as literals (ALLOWED 103 = the literal 100 + view_nav's 3, WINDOWS 44, POPUPS 23), checked
  by it against the registered add-on on `main`. Built sets equal them exactly; every allowed id has a reason (the list
  is printed); for all fresing operators (>500) `lock.allowed` is true exactly as before; broken copies (`""`, `5`,
  `None`, no attribute, an inherited value, `"windwo"`) fail or are refused. 7/7 pass on the change (5 failed on `main`
  only because `collect` did not exist).
- Locally: the tests of the lists' users (`test_form_window`, `test_workspaces`, `test_editors`, `test_about_blender`,
  `test_part_show`, `test_libraries`, `test_gear_window`, `test_render_view`, `test_assets_light`,
  `test_first_start_view`, `test_app_search`, `test_assets_use`, `test_view_nav`).

**Open points / follow-up tasks:**
- **Paste line for open branches** that still add to the old lists, when they merge `main`: *"0585c moved `lock.ALLOWED`
  and `form_window.WINDOWS / POPUPS` onto the classes: drop your line from the old list and put
  `fr_client_view = "<why it is safe>"` (or `fr_form = "window"` / `"popup"  # why`) on your operator's class, right
  under its `bl_idname`; a new Client-view operator also goes into `FROZEN_ALLOWED` in
  `tests/test_client_view_frozen.py` (on purpose – the safety gate)."*
- The independent agent flagged ids that change the project yet are allowed today (all intended by earlier tasks,
  unchanged here): `turntable` (makes a camera, a saved scene and an animation), `import_step` / `import_mesh`,
  `rebake`, `camera_add` / `shot_save` / `save`, `light_look` / `pick_hdri` / `asset_use_photo` / `queue_*`,
  `lead_*`, `ctx_hide` / `ctx_only` / `ctx_show_all`. For the lead to weigh; `turntable` is the largest.
- GitHub runs: `[full run]` 1 red (2 real faults: `fr_client_view` not marked in `fields.json`; `test_start` asked
  `lock.allowed("fresing.user_guide")` without the app template loaded – the frozen test now covers it), `[full run]` 2
  green after re-running one piece (`test_lifting_path_app` drag timing, 0.452 ms over a 0.450 ms limit, unrelated);
  catch-up after the claim ran full (main brought shared files), green; a docs merge before the fast-forward. The
  claim waited ~1 h 50 min behind 0548 (GitHub's runners were slow tonight: a full run took 55–108 min).
- Leftover local branch only (never pushed): the agent's worktree branch.
