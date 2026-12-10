# Prep 0549a – BRIEF DRAFT (draft – lead review)

Four task files as the lead would write them, from `tasks/TEMPLATE.md`. Design, numbers and the owner's questions:
`DESIGN.md` beside this file. Prototype: branch `prep/0549a-colours` (commit `b40656d`). Proposed numbers 0549a1 … a4 –
the lead names them. **Owner's 0585 pick 3 (10 Dec):** until Wave 0 is in, run them as ONE task 0549a (Opus · Medium,
the four briefs' Do lists in order on one branch) – DESIGN.md, "After the owner's 0585 picks".

---

# 0549a1 – Modes M1 P0: one place for the app's colours (+ Make's icons and the Fr mark)

**Who:** worker · **Status:** open · **Branch:** `task/0549a1-ui-colours`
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

**Who:** worker · **Status:** open (after 0549a1) · **Branch:** `task/0549a2-boxes`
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

**Who:** worker · **Status:** open (after 0549a1; beside 0549a2 / a4) · **Branch:** `task/0549a3-under-lines`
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

**Who:** worker · **Status:** open (after 0549a1; beside 0549a2 / a3) · **Branch:** `task/0549a4-timeline-sheets`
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

## Start sentences (lead – when they can start)

> **Claude Code on the web · Opus · effort Medium**
> Read CLAUDE.md and TASKS.md in github.com/Fresing-nl/CAD-render-animation and do task 0549a1. You have my permission
> to push to main: merge after a green GitHub run without asking me, then check that main really contains your commit.

Then 0549a2, a3, a4 the same with **Sonnet · effort Medium**, all three at once once 0549a1 is merged.
