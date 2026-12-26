# 0477 – Study: the user picks the app's colour (side panel / menus) and the highlight colours in Settings – Fresing Green by default

**Who:** worker · **Status:** done – findings (3 Dec 2026) · **Branch:** `ccr-da2146a4-13tbso` (prototype + pick page)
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

- [x] Report at the bottom of this file: **In short** (5–8 plain lines for the owner: yes / no / partly, per colour),
  the colour table, what can change and how (measured where it costs time), the proposed Settings design, open points,
  and **proposed build tasks grouped by file set** (two tasks never share a file; name 0244's build and 0476 where they
  meet)
- [x] **A pick page** in `tasks/0477_page/` (`index.html` + `img/`): each choice with **Pick if / Leave empty if /
  Why ★**, the ★ default first; pictures of the side panel and a highlight in each preset, **2560 px wide plus 100 %
  crops**, and a mock-up of the Settings tab. Invented models only (never the Fresing 400). The lead reads and publishes
  it.
- [x] Prototypes in `tasks/0477/` on your branch
- [x] Report copied to `main` (`tasks/`-only push, `[skip ci]`); TASKS.md row → done – findings
- [x] Nothing outside `tasks/` changed on `main`

**Running beside it (lead 3 Dec 17:xx):** 0475 owns `blender/hover.py` + new `core/boxes.py`; 0345 (Import: model
update), 0467 (Render this view settings), 0402 (Sea S2), 0453 (merging), **0476 (show a row's parts – findings only)**.
You change no shared file.

---

## Report (filled in by the chat that did the task)

**Owner's picks (4 Dec 2026 16:44, all ★):** `0477 pick: presets green+blue+violet+blender · highlight same · where tab · lesson colour fold · company colour yes · Make icons follow` → build task **0477a** (with the joint display's stripes fixed – the owner's screenshot of this study's view picture, 16:38).


**Chat / date:** Claude Code on the web, 3 Dec 2026. Branch `ccr-da2146a4-13tbso` (every push `[skip ci]`, nothing of
`fresing_render/` changed – the prototype loads into the installed app from `tasks/0477/`). Pick page
`tasks/0477_page/` (28 pictures in `img/`). Subagents: none. GitHub runs: none.

### In short (for the owner)

- **Yes – the app colour (menus, main buttons, ticked boxes, the picked list row, section tabs) can be your choice**,
  Fresing Green by default. It is Blender's own blue, held in 21 of Blender's colour settings; the app sets them all at
  once (0.12 ms) at every start and whenever the colour changes. Pictures: green, blue, violet and Blender's blue.
- **Yes – the side panel's arrows and lines (0244's new look)** take the same colour: a lighter shade of it is worked
  out so it reads on the dark panel. Cost per colour: the same as 0244 measured (1.4–3.0 ms a redraw on this machine).
- **Yes – the highlight colour** (a joint's parts, the lesson highlight, 0476's "show a row's parts"): free to change
  while the app runs. ★ "Highlight in the app colour" on, with its own colour as an option.
- **Partly – the Make icons' blue detail** follows only if the icons are made again on a change (~0.1 s, once).
- **No (on purpose) – colours that mean something stay fixed:** clash red, warning amber / red (lifting), the picking
  magenta, the measuring blue, the joint's yellow arrow, weld colours, Blender's orange selection outline.
- **Not in renders, videos or the web 3D page** – those keep their own brand-kit colours. A project stores no app colour.
- **One finding to weigh:** for people with red-green colour blindness, Fresing Green comes close to clash red (20
  apart, where < 20 is easily confused). The presets therefore include **Blue (colour-blind safe)**.
- A company can set its colour for every PC in its set-up file (`.frsetup`), like the other settings.

### 1. Every app colour a user sees

Kind: **app** = brand / menu colour (proposed: follows the app colour) · **hl** = highlight colour (proposed: follows the
highlight colour) · **meaning** = stays fixed · **Blender** = Blender's own, left as it is.

| Where | Colour today | File:line | Kind |
| --- | --- | --- | --- |
| Main button of a section (`ui.primary`, `depress=True`), sub-panel toggles, section tabs All · 1 … 8, ticked boxes, picked list row, drop-down / menu hover, sliders, progress bars, the Settings window's tabs | Blender's accent #4772B3 (theme `user_interface.wcol_tool/radio/option/toggle/list_item/menu_item/menu/menu_back/pie_menu/regular/toolbar_item/tooltip/progress .inner_sel`, `wcol_num/numslider .item`, `panel_active` – 17 fields) | `blender/ui.py:221` (`primary`), theme only | **app** |
| Same accent in Blender's other editors: timeline playhead, file browser's picked file, search matches in Properties / Preferences | #4772B3 (`common.anim.playhead`, `file_browser.selected_file`, `properties.match`, `preferences.match`) | theme only | **app** (4 more fields) |
| Side panel title rows (step / function), today | grey boxes, Blender's white arrows (no colour) | `blender/panels.py:351` (`draw_title`) | – |
| Side panel after 0244: arrows, step bar edge, open function's line | Fresing Green (★ #8cc46f light) – planned | 0244 `look244.py` `GREEN`, `LIGHT` | **app** (its `line` shade) |
| Lesson highlight (button bar / tint / outline, folded-section title, part glow, the lesson card's edge) | `lesson_colour` #479B29 (Settings > Lessons) | `blender/prefs.py:83`, `blender/highlight.py:49` + `:292`, `blender/lesson.py:897` (done = fixed green 0.35, 0.85, 0.4) | **hl** (done-green: meaning) |
| Joint / mechanism shown in the 3D view (moved parts, riders) | #479B29 at 45 %, riders light green at 25 % | `blender/joint_show.py:36–37` | **hl** |
| Joint's direction arrow | yellow #FFC71A | `blender/joint_show.py:40` | meaning |
| 0476: a list row's parts | "the highlight colour" (its study) | – | **hl** |
| Hover while picking (face + axis) / refused | magenta #FF1ACC / red | `blender/hover.py:45`, `:47` | meaning |
| Measure: line / unfinished clicks / X Y Z | sky #1AC7FF / magenta / Blender's axis colours | `blender/measure.py:43–46` | meaning |
| Clash overlay | red #FF1408 at 50 % | `blender/clash.py:44` | meaning |
| Lifting zones and the path bar: ok / near limit / over | green / amber / red | `blender/lifting_zones.py:561`, `blender/lifting_path.py:577` | meaning |
| Weld picking: part A / part B / seam / off | blue / orange / green / grey | `blender/ops_welds.py:23–26` | meaning |
| Route editing: the dot under the mouse | orange | `blender/ops_route.py:110` | meaning |
| Person's handle | yellow | `blender/people.py:856` | meaning |
| The app's own drawn windows: learning-hub progress, place pop-ups – main button and bar | blue (0.18, 0.46, 0.84) / (0.20, 0.52, 0.92) | `blender/hub_progress.py:36`, `:39`; `blender/place_popups.py:48–49` | **app** (`fill` shade) |
| Make's large icons: the one coloured detail | blue (98, 160, 230) | `core/make_icons.py:21` | **app** (`icon` shade), needs the icons made again |
| Weld symbols / video labels | brand kit's colour 1 | `blender/weld_symbols.py:177` | brand kit (renders) – stays |
| Slice cap colour | per slice, in the project | `blender/section.py` | project choice – stays |
| Selection outline in the 3D view | Blender's orange (`view_3d.object_selected` #ED5700, `object_active` #FFA028) | theme only | Blender (could follow later – not proposed) |
| Web 3D page | `--accent` #2F6A1B, slider accent #F2A900 | `core/web3d.py:1008`, `web/fr_player.js:119`, `web/fr_tools.js:65` | brand of the page – stays (a viewer on another PC has no app colour) |
| Key sheet (HTML) | #479B29 | `core/keys.py:238` | brand – stays |
| Marker colours the overlays look for (never seen: painted over) | magenta, yellow, cyan, blue, green (lesson); (255,0,128), (0,128,255), (128,255,0) (0244) | `blender/highlight.py:64`, 0244 `look244.py` | internal – must never equal the app colour |

No Fresing code sets Blender's theme today (searched `themes`, `user_interface`, `wcol_`: none outside 0244's branch).

### 2. What can change while the app runs, and the cost

Measured on the 4-core web machine, real Blender 5.2.3 under xvfb (software drawing), 2560 × 1440, UI scale 100 %,
test crane (`tests/data/test_crane_a.step`) with the tour's boom joint, 2 rounds (`tasks/0477/times_2560.json`).

| What | How it changes | Cost (measured) |
| --- | --- | --- |
| Blender's accent (theme fields) | set the fields; every editor shows it at its next redraw | **0.12 ms** for the 17 fields of the prototype (50 switches; the build adds the 4 of the other editors); 0.14–0.25 ms in a colour change |
| 0244's arrows (icons) | 4 PNG icons per colour (2 arrows × closed/open, with the marker bar), `bpy.utils.previews` | **15–30 ms an icon** in plain Python (60–110 ms per new colour, once; 0.01 ms when made) – the build can draw them with NumPy |
| 0244's overlay (step bar, green line) | the colour is a shader uniform | the same for every colour: overlay **1.4–3.0 ms**, redraw 3.0–4.2 ms (0244: 1.3–1.9 / 2.0–2.2 ms at 2560); found its 3 markers in every preset |
| Joint show, lesson highlight, 0476 | module colour read at every draw (`joint_show.GREEN`, `highlight.set_colour`) | **0.4–0.8 ms** for both; nothing per frame |
| Make icons' detail | `bpy.app.icons.new_triangles` again with the new colour (8 icons, pure Python triangles) | not timed; the same kind of work as at start – once per change |

**The theme is not kept by Blender and leaks into plain Blender** (measured, `tasks/0477/theme_probe.py`): with the app
template on, Blender starts from its default theme every time (like the app's own preferences, task 0278); but when
the app quits it writes its changed preferences – the theme too – into `config/userpref.blend`, which **plain Blender
of the same install** (started without `--app-template`) then reads (it came up green; `ui_scale` 1.3 leaked the same
way). An `atexit` hook runs too late to put it back. On the owner's PCs this only reaches someone who starts the
portable install's `blender.exe` by hand (the installer's Blender is portable, `installer/Install-FresingRender.ps1:174`,
separate from any other Blender); the app already leaks `use_region_overlap` the same way. So: **the app sets the
accent at every start from its own settings file** (`fresing_settings.json`, task 0283) – nothing to put back for the
app itself; the leak to the install's own plain Blender is accepted and named in the guide.

**Does a user colour break the overlays that find marker colours?** Measured with `tasks/0477/marker_check.py` on every
finished side-panel picture: the four presets, Red and today's look leave **no false marker spot**; the accent set
straight to magenta #FF00FF gives **5 false "lesson button" spots** (the All tab, the picked joint row …) – a lesson would
point at the wrong button. Rule for the build: every shade is nudged off the marker colours before use (`colour477.safe`:
a few counts of one channel, not visible), also off the lesson's **greyed** marker test (two channels within 6 and 40
above the third – a teal like #1E9C9F would be taken for the cyan header marker).

### 3. The proposed Settings design (mock-up: `settings_colours*.jpg`)

- **A new Settings tab "Colours"** after "Side panel" (`ui_settings.TABS`). Two parts:
  - **App colour** – four presets as buttons with a swatch: **Fresing Green ★**, **Blue (colour-blind safe)**, **Violet**,
    **Blender blue** (today's look), and **Own colour** with Blender's colour picker. A grey line shows the colour in use
    and its two shades.
  - **Highlight colour** – "Highlight in the app colour" ★ ticked; unticked shows the same presets + own colour.
    `lesson_colour` folds into it (its saved value moves once; the Lessons tab keeps a line pointing here).
  - **Back to Fresing Green** (or to the company's colour when a set-up gives one).
  - A grey line: "Clash red, warnings, the picking magenta and the joint's yellow arrow keep their colours: they mean
    something."
- **Shades from one colour** (`colour477.shades`): `fill` (Blender's accent, white text on it ≥ 4.5 : 1, darkened when
  needed: Fresing Green → #3C8323, 4.7 : 1), `line` (arrows and lines on the dark panel ≥ 6 : 1 against 0244's darker
  rows: Fresing Green → #91C37F, close to 0244's ★ #8cc46f), `rider` (a stack's riders), `icon` (Make icons' detail).
  So **any colour reads**: the contrast check is built in, not a warning. The page warns (red) only where a colour
  looks like a meaning colour (ΔE < 25: Red → "looks like the error red") and notes (grey) colour-blind closeness
  (Machado 2009 simulation, ΔE < 22 to clash red / warning amber). The mock-up showed a too-dark colour also as a red
  line – in the build that is a grey note ("arrows use a lighter shade"), not a warning.
- **Stored per user** in `fresing_settings.json` (three values: `app_colour`, `highlight_same`, `highlight_colour`), never
  in a project; **a company default** through the set-up file's `settings` (`core/locations.py:279` already carries
  named settings) – the user may still change it, "Back to …" returns to the company's.
- **Never in renders, videos, the web 3D page or the key sheet** (they are seen on other PCs and in the customer's
  hands: the brand kit decides there).

| Preset | Colour | fill (white text) | line (on #262626) | on the panel | ΔE to clash red: normal / deuteranopia / protanopia |
| --- | --- | --- | --- | --- | --- |
| Fresing Green ★ | #479B29 | #3C8323 (4.7) | #91C37F (7.4) | 3.8 | 126 / **20** / **21** |
| Blue (colour-blind safe) | #3D8BEB | #1773E3 (4.6) | #8BB9F3 (7.5) | 3.8 | 140 / 123 / 103 |
| Violet | #8E6FD1 | #8563CD (4.5) | #BBA9E3 (7.1) | 3.4 | 121 / 111 / 98 |
| Blender blue | #4772B3 | #4772B3 (4.9) | #91AAD1 (6.4) | 2.7 | 128 / 107 / 86 |
| (test) Red – not offered | #D93A2B | #D93A2B (4.6) | #E98D84 (6.2) | 2.9 | 27 / 15 / 15 |

Also seen in the pictures: a highlight colour must stand out from the model's paint – Fresing Green over the test
crane's yellow boom reads weaker than Blue or Violet (`preset_*_view100.jpg`). An argument for the separate highlight
colour.

### 4. What it means for 0244's build and 0476's build

- **0244's build** (`panels.py`, `ui.fold`, new `side_look.py`, `highlight.py`): draw the arrows and lines in
  `colours.shades(app).line`, made again when the colour changes (listen to the colour's update); the markers stay fixed
  colours and every user shade goes through `colours.safe`. The theme field 0244 sets (`wcol_box.outline`) and the 21
  accent fields are set in **one** place (`app_colour.py`, below) at every start. Tests: each preset found again by the
  overlay (markers found, none left in the picture), the marker check on a magenta / teal own colour.
- **0476's build:** reads `colours.highlight()` (base + `rider`) instead of a fixed green; gets its shades from
  `shades()`; never a meaning colour.
- **Tests for the colour task:** shades / contrast / guards (pure Python); the accent set at start and after a change
  (real app); `lesson_colour` moved once; settings file round trip; a set-up file's `app_colour`.
- **PC check line** `settings.colours` (set each preset, read a theme field and a side-panel pixel of the picked list row
  back); **tour stop** "Colours" in the Settings set; **function list** entry `settings.colours` + guide section
  "Colours" (Settings chapter) + tooltips; `tests/data/compat/fields.json` untouched (no project data).

### Open points

- The owner's picks on the page: the presets (★ the four shown), one colour or two (★ highlight = app colour, own
  colour optional), Settings tab (★ "Colours").
- Not tried: the menus' hover in a real open menu picture (the same `wcol_menu_item` field as the list row seen in the
  pictures); Blender's selection orange as part of the highlight (left as Blender's); a light Blender theme (the app uses
  the dark one only).
- Prototype limits: the lesson pictures show today's side panel (the 0244 overlay and the lesson both read the panel's
  pixels – 0244's plan already says they share one read); the 0244 look is drawn for step 4 only.
- For CLAUDE.md section 8 (lead): with the app template on, Blender starts from default preferences, but on quit it
  writes the app's changed preferences (theme, UI scale, region overlap) into `config/userpref.blend`, which plain Blender
  of the same install reads – measured with `tasks/0477/theme_probe.py`; `atexit` runs too late to put them back. A
  dynamic `EnumProperty` items callback must keep its list alive (else the labels come out garbled – seen here).

### Proposed build tasks (grouped by file set; no two share a file)

1. **0477a – App and highlight colour in Settings** (Opus · Medium; before 0244's build and 0476's build). New
   `core/colours.py` (from `tasks/0477/colour477.py`), new `blender/app_colour.py` (the 21 accent fields at start + on a
   change; icons asked to remake), `prefs.py` (additive: `app_colour`, `highlight_same`, `highlight_colour`;
   `lesson_colour` kept as the stored highlight colour, so `highlight.py` stays untouched), `ui_settings.py` (tab
   "Colours"), `core/make_icons.py` + `blender/make_icons.py` (accent as an argument), `blender/hub_progress.py`,
   `blender/place_popups.py` (`BTN_MAIN`, `BAR` from `fill`), `blender/joint_show.py` (`GREEN`, `LIGHT` from the
   highlight colour – two lines), `settings_store.py` (the lesson colour's move), PC-check line, tour stop, function
   entry, guide, tests.
2. **0244's build** (after 0477a; plan in 0244's report): arrows / lines in the `line` shade, `colours.safe` on every shade
   it draws, its theme field moved into `app_colour.py`'s one place (a hand-over: 0477a leaves a hook `EXTRA_FIELDS` that
   0244's build fills from `side_look.py`).
3. **0476's build** (after 0477a, may run beside 0244's build): the shared "show these parts" piece reads
   `colours.highlight()`.
