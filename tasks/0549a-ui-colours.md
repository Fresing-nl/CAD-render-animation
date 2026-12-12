# 0549a – Modes M1: one place for the app's colours (one task, four parts)

**Started by:** lead, 11 Dec 2026 (study 0549 picked 7 Dec 15:59, all ★; prep P0549a `tasks/0549a_prep/` – DESIGN, BRIEF-DRAFT, `img/`; prototype on `prep/0549a-colours`, commit `b40656d`) · **Model:** Opus · effort Medium · **Branch:** `task/0549a-ui-colours`

## Lead's review (11 Dec 2026) – read first

**The owner's answers (10 Dec 23:4x, DESIGN.md "Questions for the owner" – all ★):** 1 a light veil · 2 light grey
like Blender's menus · 3 the colour Fr mark.

**The lead's decisions:**
- **One task, not four.** The draft below is written as four pieces (0549a1 … a4). Do them **as parts P0 → P1 → P2 → P3
  in that order on one branch**, with one `[full run]` and one claim (DESIGN.md "After the owner's 0585 picks": P1–P3
  are ~15 files of drawing constants). Reason: tonight GitHub gives ~95 jobs at once, so four full runs and four claims
  cost more than they save. Where the draft says "after 0549a1", read "after P0 on this branch". Subagents (CLAUDE.md
  2) may write P1, P2, P3 side by side once P0 is committed – they share no file.
- **0481a merged (.440)** – the wait in the row is lifted; this task may run beside 0536b's prep.
- **Nothing changes in Dark** (the draft's rule): the pixel tests prove it.

**Running beside it (11 Dec 22:4x):**
- `blender/ui_topbar.py` (P0: `MARK_FILES`, `mark_icon` only) – **0647** (the Blender / Fresing switch, queued for its
  merge) changes other functions in it. Whoever merges second merges `main` first.
- `blender/lifting.py` (P2: the CoG label only) – **0604a** (queued) changes the wrap's hooks in it; different functions.
- `blender/gear_nodes.py` (P3) – **0607** (running) changes it. Do P3's colours there last; merge `main` after 0607 has
  merged, or keep your hunks to the drawing colours and let the second to merge resolve it.

**For every piece (lead, 11 Dec):**
- **Wave 0 is in** (0585c .451, 0585d3 .452, 0585e .454, 0585d1 .468; 0585d2 queued 11 Dec 22:04): a tour stop goes
  in its own `blender/tour_sets/<set>.py`; a PC-check line in `pccheck/lines/<area>.py`; function entries in
  `core/functions/<family>.py` once 0585d2 has merged (before that in `core/functions.py`); classes by a `CLASSES` tuple
  (`blender/registry.py` finds the module); a new operator declares `fr_client_view` / `fr_form` on its class (0585c)
  instead of a line in `lock.ALLOWED` / `form_window.WINDOWS`. Where the draft below names `tour.py`,
  `pccheck/checks.py`, `core/functions.py`, `__init__.py`'s module chain or `lock.ALLOWED`, read it as these.
- **Re-check every name on `main` at the start:** the prep read 0.2.448 – 0.2.450; .451 – .468 have merged since.
- **The prep branch** is read with `git show origin/<prep branch>:<file>` – take what the draft names; never merge it.
- **CI (11 Dec, task 0653):** GitHub runs about 90–95 jobs at once (not Enterprise's 500); a full run is ~129 jobs and
  waits behind the others. Work with lane runs; push `[full run]` once, when the work is done.
- **The claim:** `git fetch origin && git merge origin/main` first (so you run the newest `tools/ci_status.py`), then
  `python3 tools/ci_status.py --claim --when-free` – never `--claim` alone (0584b's queue; on 11 Dec a branch older than
  0584b claimed past the queue with its old copy of the tool).
- **Saved data:** before the baseline only new fields under new names, enum items at the end with explicit numbers;
  refresh `tests/data/compat/fields.json` after merging `main` (others add fields too).

---

*Below: the prep's brief, checked by the lead. Where it differs from the review above, the review wins.*

# 0549a1 – Modes M1 P0: one place for the app's colours (+ Make's icons and the Fr mark)

**Who:** worker · **Status:** open · **Branch:** `task/0549a-ui-colours` (one branch for all four parts)
**Started by:** lead (from prep 0549a) · **Model:** Opus · effort Medium
**Area:** new `core/ui_colours.py`, `blender/ui_colours.py`, `tools/colour_inventory.py`, `tests/test_ui_colours.py`,
`tests/test_colour_inventory.py`, `brand/fresing-render-mark_colour_128px.png`; `blender/app_colour.py` (`shades`, `apply`),
`core/make_icons.py`, `blender/make_icons.py`, `blender/ui_topbar.py` (`MARK_FILES`, `mark_icon` only)

## Goal

Every colour Fresing draws itself can ask one place, with the ground it sits on – so a light mode (M2) is one more
ground, not a change in every drawing. Make's icons and the Fr mark already follow it. **Nothing changes in Dark.**

## Background

Study 0549 (owner's picks 7 Dec, all ★), prep 0549a (`tasks/0549a_prep/DESIGN.md`: interfaces, measurements, the cut).
The prototype on `prep/0549a-colours` has all of this piece working: take its files (`git checkout prep/0549a-colours --
<files>`), review them as if someone else wrote them, finish.

## Do

1. Take the prototype's files (Area). Check `shades(c, DARK) == colours.shades(c)`, the Light numbers, the meaning
   colours = study 0549's light variants.
2. `tests/test_colour_inventory.py`: trim `planned` to the 15 files P1–P3 fix (P0's are fixed).
3. Real app: Make and the top bar in Dark and Blender Light (`tasks/0549/shots549.py`, `P549_ONLY=closed`, or a short
   real-app test of its own) – Dark pixel-identical to `main`, Light: dark ink, the colour mark. One picture in the report.
4. `tools/ui_test_quiet.py` (counts the mark's green pixels) and `tools/ui_test_colours.py` still pass in Dark.
5. THIRD-PARTY-NOTICES: nothing new (the mark is Fresing's brand – the brand note covers `fresing_render/brand/`).

## Done when

- [ ] the Area as above; `tests/test_ui_colours.py`, `tests/test_colour_inventory.py`, `test_app_colour.py`,
      `test_colours.py`, `test_render_view.py` pass; Dark unchanged (tests + one real-app picture)
- [ ] `tools/colour_inventory.py` passes; `docs/DEVELOPMENT.md` (or CLAUDE.md section 3) names `ui_colours` in one line:
      "a drawing with its own colour asks `ui_colours` – `pick(ground, today, light)`"; CLAUDE.md section 6 gets the rule
- [ ] no PC-check line, tour stop, function entry or guide change (nothing visible in Dark)
- [ ] Report filled in

## Not in this task

The 15 other places (P1–P3); the mode list, Settings, the Fresing menu (M2).

---

# 0549a2 – Modes M1 P1: the own boxes, the Set-up tick and the lesson's dim sheet ask ui_colours

**Who:** worker · **Status:** open (after 0549a1) · **Branch:** `task/0549a-ui-colours` (one branch for all four parts)
**Model:** Sonnet · effort Medium
**Area:** `blender/hub_progress.py`, `blender/place_popups.py`, `blender/ui_setup.py`, `blender/highlight.py` (the dim sheet
only), their rows in `tools/colour_inventory.py`, `tests/test_hub_progress.py`, `test_place_popups.py`, `test_highlight.py`

## Goal

The Learning hub's progress card and the Place lock popups, the Set-up window's tick and the lesson's dim sheet read on a
light theme. Nothing changes in Dark.

## Do

- Each file keeps today's constants as the dark value: `ui_colours.palette().box(Box(BG, EDGE, TEXT, GREY, BTN,
  BTN_HOVER), alpha)` once per draw; the main button stays `main_colours()` (the app colour's `fill`). The tick:
  `palette().tick` (its preview made again when it changes – it is a picture). The dim sheet: `palette().dim` (owner's
  question 1 in DESIGN.md; ★ a light veil).
- Tests: with `DARK` every value is today's object (`is`); with `LIGHT` text ≥ 4.5 : 1 on the box, tick ≥ 3 : 1 on the
  panel; `test_highlight.py`'s finder also on a light ground (#B3B3B3, text #1A1A1A) – the markers are still found.
- Rows → `ASKS`, take the four files out of `planned`.

## Done when

- [ ] the above; existing tests unchanged in Dark; `tools/colour_inventory.py` passes; Report

---

# 0549a3 – Modes M1 P2: 3D-view texts and lines get a dark under-line where they have no backing

**Who:** worker · **Status:** open (after 0549a1; beside 0549a2 / a4) · **Branch:** `task/0549a-ui-colours` (one branch for all four parts)
**Model:** Sonnet · effort Medium
**Area:** `blender/lifting.py` (CoG label), `lifting_path.py` (the bar's words, the set-down label), `people.py` (path +
numbers), `ops_route.py` (hose route), `ops_camera_path.py` (camera path), `xview_client.py`, `xviews.py` (stand boxes,
axis); their rows; tests of those files

## Goal

White or yellow texts and lines drawn straight on the 3D view stay readable on a light 3D view (an own mode later).
In Dark and in Blender Light (#646464) nothing changes: `palette().under` is None there.

## Do

- Per drawing: when `palette().under` is not None, draw the line / text once more under it in that colour (lines 2 px
  wider each side, text offset 1 px – as `hover.py`'s DARK under-line and `joint_show.EDGE` do). Ask the palette once
  per draw call, never per label.
- Tests: monkeypatch `ui_colours.ground` to `U.LIGHT_VIEW` – each drawing asks for the under-line; with `DARK` / `LIGHT`
  it draws exactly what it drew (count the batches or calls). Lifting and Exploded-views lanes: check no task of theirs
  runs on these files when you start.
- Rows → `ASKS`, take the seven files out of `planned`.

## Done when

- [ ] the above; existing tests unchanged; `tools/colour_inventory.py` passes; Report

---

# 0549a4 – Modes M1 P3: the time line's step bars, the "Rest faded" sheet and the gear canvas ask ui_colours

**Who:** worker · **Status:** open (after 0549a1; beside 0549a2 / a3) · **Branch:** `task/0549a-ui-colours` (one branch for all four parts)
**Model:** Sonnet · effort Medium
**Area:** `blender/anim_bars.py`, `blender/part_show.py`, `core/part_show.py`, `blender/gear_nodes.py`; their rows; their tests

## Goal

Build's step bars on the time line, a row's parts shown with "Rest faded", and the gear canvas's warnings read on a
light theme. Nothing changes in Dark.

## Do

- `anim_bars.py`: names, handles, hover outline and the hint through `U.on_ground_text(ground, today, "timeline")`; the
  bars' grey stays (half see-through, reads on both).
- `part_show.py`: `SHEET` through `U.sheet(ground, SHEET)` (a fade towards the view's own grey, never a darkening).
- `gear_nodes.py`: AMBER / RED as text on a light node body darker until 3 : 1 (`U.darker_until(c, body, 3.0)`, the
  body as `_theme()` reads it); the two tip boxes through `palette().box(...)`.
- Tests with `DARK` (today's values, `is`) and `LIGHT`; `tools/ui_test_anim_bars.py` unchanged (Dark).
- Rows → `ASKS`, take the files out of `planned`. **The last of a2–a4 to merge** leaves `planned` empty: the checklist
  is strict from then on – say so in its report.

## Done when

- [ ] the above; existing tests unchanged; `tools/colour_inventory.py --strict` passes if you merge last; Report

---

## Design (worker, 11 Dec 2026)

P0 is committed first on `claude/quirky-johnson-bh4h99` (the session's branch; tools take `--task 0549a`). Then three
worktree subagents write P1, P2, P3 side by side – one owner per file, interfaces as DESIGN.md "Interfaces (P0)":
- **P1** `hub_progress.py`, `place_popups.py`, `ui_setup.py`, `highlight.py` (dim sheet only) + their tests.
- **P2** `lifting.py` (CoG label only), `lifting_path.py`, `people.py`, `ops_route.py`, `ops_camera_path.py`,
  `xview_client.py`, `xviews.py` **+ three files that came after the prep**: `maker_window.py`, `maker_workshop_draw.py`,
  `own_gear_view.py` (white texts / lines on the 3D view without a backing – the same `palette().under`) + tests.
- **P3** `anim_bars.py`, `blender/part_show.py`, `core/part_show.py`, `gear_nodes.py` + tests.
- The worker keeps `tools/colour_inventory.py`, `tests/test_colour_inventory.py`, CLAUDE.md, TASKS.md and the merges.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, branch `claude/quirky-johnson-bh4h99`, 11–12 Dec 2026.

**What changed:**
- **P0** (from the prep prototype, reviewed): `core/ui_colours.py` (ground, `pick`, shades per ground, `Box` / `box`,
  `sheet`, `on_ground_text`, the palette, `problems`), `blender/ui_colours.py` (ground read from 9 theme fields, palette
  kept by key). `app_colour.shades()` with no argument returns the kept palette's shades (no new work per draw);
  `apply()` keys on the ground. Make's icons take the ground's ink; the top bar's Fr mark is the colour mark on a light
  top bar (`brand/fresing-render-mark_colour_128px.png`). CLAUDE.md section 3 names `ui_colours`, section 6 has the rule.
- **P1** (subagent, Sonnet): Learning-hub progress card and Place lock popups through `palette().box(...)` (main button
  unchanged, white on the app colour); Set-up tick = `palette().tick`, its preview made again when the colour changes;
  the lesson's dim sheet = `palette().dim` (a light veil on a light panel – owner's answer 1).
- **P2** (subagent, Sonnet): `palette().under` (an under-line 2 px wider / text 1 px offset) under the 3D-view texts and
  lines of `lifting.py` (CoG label only), `lifting_path.py`, `people.py`, `ops_route.py`, `ops_camera_path.py`,
  `xview_client.py`, `xviews.py` **and three files that came after the prep** (`maker_window.py`, `maker_workshop_draw.py`,
  `own_gear_view.py`). `under` is None in Dark and in Blender Light: the same draw calls as before.
- **P3** (subagent, Sonnet): time-line names / handles / outline / hint through `on_ground_text`; "Rest faded" sheet through
  `U.sheet` (blender/part_show.py; `core/part_show.SHEET` stays the dark value); gear canvas amber / red darker until 3 : 1
  on a light node body, its two dark tip boxes through `palette().box`.
- **The checklist:** `tools/colour_inventory.py` classifies the 16 files that came since the prep (Wave 0's `tour_sets/`
  and `pccheck/lines/` out of scope, three alert-only panels, three pictures, the three 3D drawings above); every row is
  "asks ui_colours", fine or out of scope – `--strict` passes and `tests/test_colour_inventory.py` is strict from now on
  (a new drawing with its own colour that needs a light variant fails it).

**Tested and measured:**
- Local (4-core web machine): the tests of every touched file + `test_ui_colours*` – 671 passed, 1 skipped; P2's writer
  ran the wider lifting / people / xviews / maker / own-gear suites: 3,384 passed.
- Real app under xvfb (`tasks/0549/shots549.py`, shot "closed", test crane): **Dark on this branch vs Dark on `main`:
  22 of 3.7 M pixels differ, all on the crane's antialiased edges in the 3D view** (viewport noise); side panel, Make
  and top bar identical. Blender Light: Make's icons in dark ink, the colour Fr mark –
  `tasks/0549a/img/make_and_mark_dark_light.png` (top: Dark, bottom: Light).
- Not measured on the owner's PC; nothing visible changes in Dark, so no PC-check line, tour stop, function entry or
  guide change (brief).
- Subagents: P1, P2, P3 wrote their files in worktrees side by side; the worker reviewed each diff, merged, moved the
  comment in `anim_bars.py` back above `KIND_SIGN`, and kept the checklist rows. No independent tester (no Windows code).

**Open points / follow-up tasks:**
- A user's own theme change in Full access (Preferences > Themes) does not remake Make's icons until the next start or
  colour change (prep risk, accepted for M1); M2's switch calls `apply(force=True)`.
- P2's call counts are tested for four drawings (marker, maker window, own-gear view, workshop lines); the other six only
  by "asks `under` once" and the helper.
- The P0 push (`843cb994`) ran a run of its own before the parts were done (it edits shared drawing files).

**Runs (4 + 1 re-run of one job):** the P0 push `843cb994` (a full run of its own: P0 edits shared drawing files; not
waited for); `[full run]` `f6420e38` green (25.2 min, 136 jobs); a second `[full run]` `9ae28585` because main had
brought `lifting_wrap.py`, which the strict checklist did not know – red in one piece on
`test_drag_is_no_slower_with_the_plan` (the plan's own work 0.474 ms against a 0.457 ms limit; `bar_numbers` is not
touched by this task, it passed in `f6420e38`), green after "Re-run failed jobs"; the catch-up `a6bee2d9` (0.2.476; one real-app piece – 26 tour stops + blendkit – stopped at its 15-min limit with no log, green on "Re-run failed jobs" in 5.9 min) after
the claim, with seven more files main brought classified (`ops_maker_terrain` – its ring already has a dark under-line –,
`maker_map`, `screens`, `ui_maker_outdoor`, `core/screens`, `core/workshop_looks`, `tools/ui_test_switch.py`). Two
session restarts while queued; the claim came after ~3 h in the queue. Also on main: TASKS.md row P0611 had a stray
`|` that failed every branch's precheck – fixed (`6a3947ff`, `[skip ci]`).
