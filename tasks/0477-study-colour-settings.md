# 0477 – Study: the user picks the app's colour (side panel / menus) and the highlight colours in Settings – Fresing Green by default

**Who:** worker · **Status:** open – can start · **Branch:** the session's own (e.g. `task/0477-study-colour-settings`)
**Started by:** lead, 3 Dec 2026 (owner 17:33) · **Model:** Opus · effort Medium
**Area:** findings only – `tasks/0477-study-colour-settings.md` (this file's report), `tasks/0477/` (prototype code,
pictures) and `tasks/0477_page/` (the pick page) on your branch. No change to `fresing_render/`, `tools/`, `tests/` or
workflows on `main`. Every push `[skip ci]`.

## Why

The owner (3 Dec): check **whether the menu colour can be user selectable from the Settings – the green standard, but
the user may pick another – and the same for the highlight colours.** Research first; the owner reviews the side-panel
look page (0244) after this.

What is known:
- **0244** (prototype, findings, page published 29 Nov, waits for picks): the side panel's look – lighter step bars,
  darker function rows, **green arrows (★ light #8cc46f, or brand #479B29)**, the open function framed with a green line.
  Its report: **Blender's theme cannot colour single rows** (panel colours are global, one `wcol_box` colour); the green
  parts are drawn by an **overlay that reads the side panel's pixels** (marker colours, like `highlight.py`), ~1–2 ms a
  redraw, with a fallback "Without" look. Branch `claude/peaceful-cray-57hntp`, page `tasks/0244_page/`.
- Highlight colours today, each set in code: lesson highlight `lesson_colour` (already in Settings > Lessons,
  `prefs.py`), `joint_show.py` `GREEN` + `LIGHT` riders + yellow `ARROW`, `hover.py` magenta, Blender's own selection
  outline (theme), the icons' blue `ACCENT` (`core/make_icons.py`), the web 3D page's `--accent` (`core/web3d.py`).
- **Study 0476 runs beside you:** a click on a list row (paint group, joint, weld …) shows its parts in the 3D view. It
  uses "the highlight colour" and tells you which shades it needs – you design how the colour is set.

## Read first

- CLAUDE.md sections 2, 6 (rules for changes; projects keep choices, not looks of the app), 8
- `tasks/0244-side-panel-look-prototype.md` (report, all of it) and its prototype on branch `claude/peaceful-cray-57hntp`
- `blender/prefs.py`, `blender/ui_settings.py` (`TABS`: the Settings window's tabs), `blender/highlight.py`,
  `blender/joint_show.py`, `blender/hover.py`, `core/make_icons.py`, how the app sets Blender's theme today (search
  `themes`, `user_interface`, `wcol_`), the company set-up file `.frsetup` (0286's "company switch" idea)
- `tasks/0168-highlight-looks-2.md` (6 colours already tried for the lesson highlight; owner picked Fresing Green)

## Do

1. **List every app colour a user sees** (file:line): side panel (0244's planned green, today's buttons / "one blue
   button per section" from 0062 / title rows), top bar and Fr menu, the app's windows (Settings, Set-up, Import settings,
   Learn / Make), icons, the 3D view's highlights (lesson, joint show, hover, selection, clash, cut cap, measure, labels),
   the web 3D page. Mark each: **brand / menu colour**, **highlight colour**, **meaning colour** (red = clash / warning –
   should stay fixed?), or Blender's own.
2. **Can each be changed while the app runs, and at what cost?** Blender theme fields (global for the app's own
   Blender – are they saved into Blender's user preferences, and how are they put back?), the pixel overlay (any colour
   – does a user colour break finding the marker colours?), icons drawn in a fixed colour (recolour at start, made per
   colour, or left as they are), GPU draw handlers (a uniform – free). Prototype the side panel in 3–4 colours with
   0244's overlay and the lesson / joint highlight in the same colours, in real Blender.
3. **Settings design** (propose, with mock-ups): where (a new Settings tab "Colours" or inside "Side panel"), what the
   user sets (one app colour + one highlight colour, or more?), presets (Fresing Green ★ + a few) and a free colour
   picker, a "Back to Fresing Green" button; shades worked out from one colour (light for arrows on the dark panel, the
   riders' lighter shade); **a contrast check** against the dark panel greys and a warning or automatic lighter shade
   when it reads badly; colour-blind-safe presets; whether `lesson_colour` folds into the one highlight colour; a
   company default in `.frsetup`; stored per user (settings), never in projects; never in renders, videos or the web
   page (unless you propose otherwise – say why).
4. **What it means for 0244's build** (briefed after the owner's picks) and for 0476's future build: what they must read
   instead of a fixed green, tests needed (each preset found again by the overlay, contrast), PC-check / guide / tooltip
   lines.

## Done when

- [ ] Report at the bottom of this file: **In short** (5–8 plain lines for the owner: yes / no / partly, per colour),
  the colour table, what can change and how (measured where it costs time), the proposed Settings design, open points,
  and **proposed build tasks grouped by file set** (two tasks never share a file; name 0244's build and 0476 where they
  meet)
- [ ] **A pick page** in `tasks/0477_page/` (`index.html` + `img/`): each choice with **Pick if / Leave empty if /
  Why ★**, the ★ default first; pictures of the side panel and a highlight in each preset, **2560 px wide plus 100 %
  crops**, and a mock-up of the Settings tab. Invented models only (never the Fresing 400). The lead reads and publishes
  it.
- [ ] Prototypes in `tasks/0477/` on your branch
- [ ] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [ ] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 17:xx):** 0475 owns `blender/hover.py` + new `core/boxes.py`; 0345 (Import: model
update), 0467 (Render this view settings), 0402 (Sea S2), 0453 (merging), **0476 (show a row's parts – findings only)**.
You change no shared file.

---

## Report (filled in by the chat that did the task)
