# 0549 – Study: light mode, dark mode, follow Windows, and your own modes

**Who:** worker · **Status:** done – findings (6 Dec 2026); **picked 7 Dec 15:59 – all ★** → 0549a–c · **Branch:** the web session's own
**Started by:** lead, 6 Dec 2026 01:1x (owner 00:58 + his box answers) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0549-study-light-dark-own-modes.md` (report), `tasks/0549/` (scripts, pictures), a pick
page `tasks/0549_page/` (index.html + img/, radios with the ★ ticked + a Copy bar). No change to `fresing_render/`.
**Not:** any code in the app; the build tasks (the lead briefs them after the owner's picks); renders, videos and the web
3D page (they keep the brand kit's look – check that nothing of the mode leaks into them); the Fresing 400 or a model of
its size class; the owner's own files.

## Owner's picks on the study page (7 Dec 2026 15:59) – read this first

Pasted line: `0549 pick: 1 look-tab+menu · 2 dark · 3 fresing-light · 4 start+10s · 5 seven+all · 6 file+setup+xml · 7 red+keep-anyway · 8 dark+one · 9 accept · note: 8 · Guide pictures----posibly later if the app becomes a succes.` – **every pick ★**, plus a note on 8. Page:
https://claude.ai/artifact/LG1DEbhXpsrn4cUTb4jH1q (private to the owner – this table is what you read).

| # | Asked | Pick | In words | Task |
| --- | --- | --- | --- | --- |
| 1 | Where the choice lives | look-tab+menu ★ | Settings tab "Colours" becomes "Look" (mode + app colour + highlight) + Fresing menu > Look ▸ | 0549b |
| 2 | What a new user starts with | dark ★ | Dark, as today | 0549b |
| 3 | Fresing's Light | fresing-light ★ | Blender Light + black text + side panel #C4C4C4 | 0549b |
| 4 | Follow Windows while the app runs | start+10s ★ | at start, and a look every 10 s while Follow Windows is picked | 0549b |
| 5 | Colours of an own mode | seven+all ★ | the seven + "All of Blender's theme…" in Full access | 0549c |
| 6 | Sharing modes | file+setup+xml ★ | `.frmode` files, company / department modes in the set-up file, Blender theme `.xml` read in | 0549c |
| 7 | A mode with unreadable text | red+keep-anyway ★ | red lines, Keep becomes "Keep anyway", Back to Dark always in the Fresing menu | 0549c |
| 8 | Guide pictures and the PC check | dark+one ★ | Dark only + one Light picture in the Look chapter; the PC check in Dark with one line that switches modes. **Owner's note: both modes everywhere "possibly later if the app becomes a success" – LATER, not now** | 0549b |
| 9 | Plain Blender of the same install | accept ★ | as today, named in the guide | 0549b |

**Also asked the same minute (lead chat):** a study of colour modes that feel like the CAD programs users come from →
**0562** (panels + 3D background + selection / hover; neutral names in the app). Its picks may add colours to M3 (0549c)
– brief M3 after them. Mouse navigation, view cube and view keys like a CAD program: a separate settings menu and study
LATER (owner 7 Dec).

## Owner's wish (6 Dec 2026 00:58) and his answers (01:0x)

"Will it be possible to have a light mode of the app? And more adjustability for the user?" – asked what he meant, he
answered in a click box:

1. **Settings offers Light / Dark / Follow Windows** (★ as the lead suggested; Follow Windows = the app matches
   Windows' own light / dark setting).
2. **A study now, the build after the side-panel look (0481a)** – so both are done right; 0481a's brief got a lead's
   addition (6 Dec) to take its greys from the theme instead of fixed dark values.
3. **"More adjustability" = personal modes:** "personal adjustability to light and dark mode + custom: a user can make
   one from the basis of an existing mode". So: a user makes his own mode by starting from Light, Dark (or a company's
   mode) and changing it – and keeps it as his.

## Today (lead's check on `main`, 6 Dec 01:1x – re-check before you rely on it)

- **The app always starts in Blender's default dark theme** (the app template: Blender starts from its default theme at
  every start; `blender/app_colour.py` docstring). `first_setup.py` skips Blender's own first-start window (keys,
  theme, language).
- **The app colour (0477a)** is painted into 21 of Blender's theme fields (`app_colour.FIELDS`) at every start and every
  change (0.12 ms), plus `EXTRA_FIELDS` (0481a will fill it). Blender writes the changed theme into the install's own
  plain Blender preferences on quit (study 0477). A company's colour comes from a `.frsetup` (`locations.apply_settings`,
  0272's levels Company / Department / Mine). Settings > Colours (`ui_settings.draw_colours`) holds the app colour, the
  highlight colour and "Back to …".
- **Fixed dark values:** `core/colours.py` `PANEL = "#303030"`, `ROW_DARK = "#262626"` ("Blender 5.2.3's dark theme,
  measured"); `MEANING` colours (clash red, warning amber, error red, Blender's selection orange, picking magenta,
  measuring blue, joint arrow yellow) were chosen against dark; `MARKERS` are pixel colours the side-panel overlays look
  for (the lesson highlight `highlight.py` reads the panel's pixels; 0481a adds its own markers and shares the read).
- **Fresing draws a lot itself:** 19 files in `fresing_render/blender/` use `gpu`, 10 use `blf` (labels, tints, arrows,
  boxes, hover, measure, clash, joint display, lesson highlight, part show later); icons made in memory (`make_icons`,
  0481a's arrows); preview pictures.
- **Already light-aware:** 0503's study drew its gear pictures on dark AND Blender Light's node grey (a dark rim so they
  read on both); 0544 (running) keeps that rim; 0545 (running) draws the gear canvas in a calm look that **never touches
  the user's theme** – check how it looks in light.
- **Guide pictures:** all dark today (`tools/guide_screens.py`; ~91 side-panel pictures will be remade by 0481b).
- Blender 5.2.3 ships a light theme preset ("Blender Light", under its `scripts/presets/interface_theme/` – check) and
  a full theme editor (Preferences > Themes, reachable in Full access).

## Do

1. **Inventory (script in `tasks/0549/`, kept so the builds can re-run it as a checklist):** every place Fresing picks
   or draws a colour itself – overlays (`gpu` / `blf`), icons, hint / alert texts, form windows, previews, the Learning
   hub, the Client view, lessons, the PC check's pictures, tests that compare pixels or theme fields. Per place: file,
   what it draws, whether it assumes a dark ground, and the fix kind (take the ground from the theme · a light variant ·
   fine as is). One table in the report.
2. **Light today, measured:** start the real app with Blender Light (and a mid-grey test theme) on the test crane,
   Heavy and Stress. Pictures of every step open, the left panel, Settings (every tab), the function windows, the
   Learning hub, a lesson, the Client view, and the 3D-view overlays (joint display, hover, measure, clash, part show if
   merged). What breaks or looks wrong: unreadable text, invisible arrows, the lesson highlight missing its row, markers
   left on screen, dark boxes. **Contrast numbers** (WCAG ratio) for text, the 4 app-colour presets and every `MEANING`
   colour on the light ground; propose light variants only where they fail, same hue.
3. **Follow Windows:** how the app reads Windows' light / dark setting (e.g. the `AppsUseLightTheme` value under the
   user's Personalize key – confirm) at start; whether following a change while the app runs is worth it (a light timer?
   its cost) or "at start + a button"; what Blender 5.2 does by itself; what Linux (CI) does (falls back to Dark).
4. **Own modes (the owner's "custom from an existing mode"):** design how a user makes, names, saves, switches and
   deletes his own modes, always starting from Light, Dark or a company's mode:
   - **which colours to offer** – a short simple list (e.g. ground, panels, text, buttons, 3D-view background, the app
     colour, the highlight colour) with the rest following by rule, plus "All of Blender's theme…" for experts (opens
     Blender's own theme editor? what it costs to keep that in step);
   - **where it lives:** per user, never in a project (like Colours and 0536's unit presets); a company / department
     mode in the `.frsetup` (read-only, "Copy to mine"); a mode file to send to a colleague; whether Blender's own theme
     `.xml` can be read in;
   - **the safe way back:** "Back to Dark" always reachable, a mode that makes text unreadable is warned about
     (contrast check) before it is kept;
   - **plain Blender untouched:** today Blender writes the theme into the install's plain Blender preferences on quit –
     say what a light / own mode does there and how to keep it out if it should;
   - **the same shape as 0536's presets** (Settings > Units: Metric · Imperial · Company / Department · Mine · Save as…)
     where it fits, so the app has one way of doing presets.
5. **One place for Fresing's colours:** a design for a helper (no Blender, pytest) every Fresing drawing asks for the
   ground, text and shade colours of the mode in use, instead of fixed values; how 0477a's shades, 0481a's lighter /
   darker rows, the lesson / side-look markers and the meaning colours fit it. Name every new file / setting name and
   check it is free on `main`.
6. **Big models (owner 1 Dec):** a mode switch changes theme fields and redraws – it must never touch parts. Measure a
   switch on Stress (ms, depsgraph updates).
7. **Guide pictures and the PC check:** dark only, both, or the user's mode? Cost of each (runs of `guide_screens.py`).
8. **A clickable mock-up** of where the choice lives (Settings > Colours grows, or a new "Look" tab – propose), the mode
   list (Light · Dark · Follow Windows · company · mine · New from…) and the own-mode editor – an HTML page in
   `tasks/0549_page/`; pictures 2560 px wide + 100 % crops (invented models only).
9. **The pick page** for the owner: one card per choice with an explanation, ★ on your recommendation, radios + a Copy
   bar (with a select-the-line fallback; pictures click-to-zoom); it ends with the proposed build tasks – file sets,
   order, which lanes wait. **They come after 0481a** (`prefs.py`, `ui_settings.py`, `app_colour.py` – the Colours
   chain 0502 → 0476a → 0481a); 0536b (Units) joins the same chain – propose the order. Say what stays LATER.

## Done when

- [ ] report (In short · inventory table · light today with pictures · Follow Windows · own modes · one place for
      colours · speed · routes · recommendation · proposed tasks · open points) + mock-up + pick page + scripts on the
      branch; TASKS.md row → "done – findings"; push the report, the page and the row to `main` (`[skip ci]`)

**Running beside it now:** findings only – touches no app file. Read `tasks/MERGING.md` and `git branch -r` only to know
which tasks are moving the files your proposed tasks would use: the Colours chain **0502** (green, waiting for the claim)
→ **0476a** → **0481a** (`prefs.py`, `ui_settings.py`, `app_colour.py`, `core/colours.py`, `highlight.py`); **0544 /
0545** (gear pictures and canvas, running); **0536a** (units helper, running).

---

## Report (filled in by the chat that did the task)

**Done – findings only** (6 Dec 2026, Claude Code on the web, branch `claude/confident-keller-4hqqv4`). No app file
changed. Pick page: `tasks/0549_page/index.html` (+ `mockup.html`, the clickable mock-up). Everything measured on the
4-core web machine, real Blender 5.2.3 under xvfb (software drawing, llvmpipe), test crane and the Stress model
(11,542 objects) – not on the owner's PC.

### In short

- **A light mode works today almost by itself.** Loading Blender's own "Blender Light" into the running app: every
  step, the left panel, Settings, the function windows, the Learning hub, a lesson and the Client view take Blender's
  greys and stay usable; the lesson highlight still finds its row (Dark, Light and a mid-grey theme: the row lit in all
  three – its markers are pure colours, not greys).
- **What breaks in Light (measured):** Make's six icons nearly vanish (light-grey ink #E1E1E1 on #DBDBDB buttons:
  1.1 : 1); the top bar's white Fr mark (1.9 : 1); the app colour's `line` and `icon` shades, made lighter for the dark
  panel, read 1.0–2.1 : 1 on the light panel (all four presets); the grey hints read **2.7 : 1** (Blender Light's own
  greyed text – Dark is 3.7–3.8); two of the app's own boxes (Learning-hub progress card, the Place lock popups) stay
  dark boxes; Settings > Colours' notes speak of "the dark panel".
- **What does not break:** Blender Light keeps the 3D view mid grey (#646464, Dark #303030), so the 3D overlays (joint
  display, hover magenta, measure blue, clash red, labels with their dark box) read as before; white 3D texts and the
  hose route still reach 5.9 : 1. They only need care in an own mode with a *light* 3D view (a dark under-line /
  box, as hover and measure already have).
- **A switch is cheap and never touches parts:** 0 depsgraph updates, the project is not marked changed (only the
  preferences are), setting all 572 theme fields from a table 2.3–2.4 ms (crane and Stress alike); then one window
  redraw (130–230 ms on the crane, 480–600 ms on Stress – software drawing; a redraw of the same scene costs that
  anyway).
- **Follow Windows:** read `AppsUseLightTheme` (HKCU `…\CurrentVersion\Themes\Personalize`, 1 = light) – confirmed in
  Blender 5.2.3's own source: Blender reads exactly this value, but only to make the **window frame** light or dark
  (and refreshes it when Windows sends "ImmersiveColorSet"); its theme never follows Windows. Linux / CI: no value →
  Dark.
- **Own modes:** a prototype (`modes_proto.py`, 5 tests) makes a full theme from a base + seven colours; each of
  Blender's 572 colour fields follows one of them (188) or stays as the base has it (384). Its check catches an
  unreadable mode (a mid-grey side panel: 3 red lines) and passes Dark, Light and a proposed **Fresing Light**
  (Blender Light + black text + side panel #C4C4C4 → hints 3.5 : 1, no red line).
- ★ Recommended: Settings tab Colours becomes **Look** (mode list + app colour + highlight colour), **Fresing menu >
  Look ▸**, Dark stays the default, Follow Windows at start + a quiet look every 10 s, own modes in 0536's preset shape,
  the guide and PC check stay Dark with one Light picture / line. **3 build tasks after 0481a**, the first beside 0536b.

### What was made (`tasks/0549/`)

| File | What |
| --- | --- |
| `inventory.py` → `inventory.md`, `inventory.csv` | every place Fresing picks or draws a colour itself (scan + hand-kept classification); exits 1 when a new file with its own colours is not classified – the builds' checklist (written by a subagent, checked here) |
| `theme_probe.py` → `theme_values.json` | every colour field of Blender 5.2.3's theme: Dark (default), Blender Light, Dark again (= default exactly) |
| `shots549.py` | the real-app driver: a theme loaded as a user would (Blender's preset), the app colour painted over it as at every start, 21 pictures (closed, step 1–8, 3D overlays, lesson, hub progress, hover, Settings tabs, a function window, the Learn window, the Client view), the switch timings |
| `contrast549.py` → `contrast.md` | WCAG numbers from the theme values and from the pictures' pixels, light variants (same hue) where a colour fails |
| `modes_proto.py`, `test_modes_proto.py`, `modes_proto_result.txt` | the own-mode prototype + its tests (`~/venv/bin/python -m pytest -q tasks/0549/test_modes_proto.py`: 5 passed) |
| `mockup_shots.js` | the mock-up's pictures (2560 px) |

Subagent: one (Sonnet) wrote the inventory scanner and its classification from the code; I checked its table
against the pictures and corrected one conclusion (3D overlays: it assumed a light 3D view – Blender Light's is mid
grey, measured).

### Inventory (summary – the full table: `tasks/0549/inventory.md`, 114 lines)

| Fix kind | Files | The ones that matter |
| --- | --- | --- |
| take the ground from the theme | 3 | `hub_progress.py`, `place_popups.py` (own dark boxes: take the theme's menu colours), `app_colour.py` (shades worked out against the mode's ground) |
| a light variant | 11 | `core/make_icons.py` INK (225,225,225) · `core/colours.py` `PANEL` / `ROW_DARK` fixed, `shades()` lighter-only · `ui_topbar.py` reversed Fr mark · `ui_setup.py` tick green "lighter for the dark panel" · `joint_show.py` riders + arrow · 3D texts / lines without a box: `lifting.py` CoG, `lifting_path.py`, `people.py`, `ops_route.py` (pass in Blender Light, fail only with a light 3D view: give them the dark under-line hover already has) · `highlight.py` dim sheet CHARCOAL (a dark curtain on a light panel) |
| fine as is | 53 | `layout.alert`, `hint()`, Blender's own widgets (36 files), the meaning colours with their dark outlines, the lesson card, weld symbols, swatches |
| out of scope | 53 | renders, videos, the web 3D page, documents, RAL / model colours – none reads the theme (only `app_colour.py`, `first_setup.py` and one PC-check line touch it): the mode cannot leak into them |

Tests / tools that assume Dark: `tests/test_highlight.py` (fake ground 48,48,48), `tests/test_colours.py` (contrast
against `PANEL` / `ROW_DARK`), `tools/ui_test_colours.py`, `ui_test_highlight.py` ("dimmed" = darker),
`ui_test_quiet.py` (the Fr mark's green pixels), the accent readers of `ui_test_first_setup.py`, `_setup`, `_paths`,
`_spool`. They keep running in Dark (CI has no Windows setting → Dark); the build adds Light cases beside them.

### Light today, measured (pictures on the page)

| Where | Dark | Blender Light | Mid grey (Light's grounds halfway to Dark) |
| --- | --- | --- | --- |
| side-panel ground / text (theme) | #303030 / #E6E6E6: 10.6 | #B3B3B3 / #1A1A1A: 8.3 | #727272 / #1A1A1A: 3.6 ✗ |
| grey hint "Ctrl+click a title…" (pixels) | 3.7 | **2.7 ✗** | 2.0 ✗ |
| step title "2 Structure" (pixels) | 11.9 | 6.0 | 2.8 ✗ |
| What's next text (pixels) | 12.0 | 4.4 ✗ (Blender's box) | 2.0 ✗ |
| Make icon ink on a button | 5.8 | **1.1 ✗** | 2.2 ✗ |
| Fr mark on the top bar | 15.9 | **1.9 ✗** | 5.1 |
| Fresing Green `line` / `icon` shade | 6.5 / 3.0 | **1.0 ✗ / 1.8 ✗** | 2.4 ✗ / 1.2 ✗ |
| Blue · Violet · Blender blue `line` | 6.5 · 6.2 · 5.6 | 1.0 · 1.0 · 1.1 ✗ | 2.4 · 2.3 · 2.0 ✗ |
| `fill` (Blender's accent, white text on it) | 4.5–4.9 | the same – unchanged | the same |
| 3D view ground | #303030 | #646464 | #4A4A4A |

Light variants (same hue, darker until 3 : 1 on the Light side panel): Fresing Green line **#406931**, icon
**#52873F**; Blue #135CB8 / #1F79E8; Violet #6C45C2 / #8969CE; Blender blue #3E6095 / #547DB9. Rule for the build:
`shades(c, ground)` – lighter on a dark ground (today), darker on a light one.

**Meaning colours** (clash red, warning amber, error red, selection orange, picking magenta, measuring blue, joint
yellow) – they are drawn on parts in the 3D view, with dark outlines: keep their hue in every mode (Blender's own
selection orange sits at 1.7 : 1 against Light's 3D ground too). Only where one is used as text or an icon **on a light
panel** it needs its light variant: clash red #C00900, warning amber #845203, error red #BD1918, magenta #B3008B,
measuring blue #006585, joint yellow #765900 (all 3.0–3.1 : 1 on #B3B3B3; `contrast.md`).

Not captured: the hover picture (the simulated mouse did not land on the boom; hover's magenta + dark under-line are
meaning colours drawn on parts – the same in every mode); part show (0476a not merged).

### Follow Windows

- **The value:** `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize`, DWORD
  `AppsUseLightTheme` (1 = light apps, 0 = dark; missing on Windows 10 before 1809 → Dark). Python's `winreg` in
  Blender's Python, no ctypes. Confirmed in Blender 5.2.3's source (`intern/ghost/intern/GHOST_WindowWin32.cc`
  `ThemeRefresh`, called from `GHOST_SystemWin32.cc` on `WM_SETTINGCHANGE` "ImmersiveColorSet") – Blender uses it only
  for the frame (`DWMWA_USE_IMMERSIVE_DARK_MODE`), and colours the title bar from the theme
  (`wm_window.cc` `wm_window_decoration_style_set_from_theme`): so in Light the frame follows by itself.
- **While the app runs:** ★ at start + a timer every 10 s **only while Follow Windows is picked** (one registry read,
  expected well under 1 ms – not measurable here, no Windows; a change = the 2.4 ms switch + one redraw). Alternatives:
  "at start + Look again" (simplest), or a thread waiting on `RegNotifyChangeKeyValue` (instant, but Windows-only
  thread code in ctypes – needs an independent review, not worth it for a setting changed twice a day).
- **Linux / CI:** no value → Dark, so every test and the PC check keep running in Dark.

### Own modes (design – the mock-up shows it)

- **Made from an existing mode only:** New from "Light" / "Dark" / a company's mode → a copy named "My light mode",
  the seven colours below change it live, Keep / Cancel. The base is kept in the mode (it says "made from Light").
- **Seven colours** (owner's "ground, panels, text, buttons, 3D-view background, the app colour, the highlight colour"):
  background of the editors (40 theme fields follow), side panel (4), text (79), buttons (42), 3D view background (2),
  app colour (the 21 accent fields, as today), highlight colour (the app's own drawing). A changed colour moves its
  group by its lightness step, greys stay grey; the other 384 fields stay as the base has them.
- **"All of Blender's theme…"** (Full access only): opens Blender's own Preferences > Themes; on "Keep" the mode stores
  every field that differs from its base (a table of ≤ 572 numbers). Keeping it in step costs nothing at run time –
  the mode is applied from that table at every start.
- **Where it lives:** per user, never in a project – `fresing_modes.json` in the settings folder (like
  `fresing_units.json`, 0536b) and the picked mode in `fresing_settings.json`. A company / department mode comes in
  the `.frsetup` (its `settings` carry it, as today's `app_colour`; read-only, "Copy to mine"). A mode file to send to
  a colleague: Export / Import `<name>.frmode` (JSON: `kind: "fresing-mode"`, format, name, base, changed colours; a bad
  file never stops anything, it says what was left out). **Blender's own theme `.xml` can be read in** ("Make a mode
  from a Blender theme…"): Blender's own `rna_xml` reads it; the mode keeps what differs from the nearer base.
- **The safe way back:** the check under the colours (text on the side panel and buttons 4.5 : 1, grey hints and lines
  3 : 1, labels in the 3D view) turns red lines on live; with a red line Keep becomes "Keep anyway". **Back to Dark**
  is in the Fresing menu > Look whatever the colours (menus use the mode's colours, but the menu entry is always
  there), and on the Look tab.
- **Plain Blender:** as today (study 0477) – Blender writes the theme into the install's own `userpref.blend` on quit,
  so the install's own plain Blender shows the last mode; the app sets its mode at every start anyway (Blender starts
  from its default theme with the app template). Accepted and named in the guide; an `atexit` hook runs too late
  (0477).
- **The same shape as 0536's presets** (`core/units.Preset`: name, level builtin / company / department / mine,
  `to_dict` with a format number, `from_dict` never raises) – the prototype's `Mode` copies it.

### One place for Fresing's colours

New, no Blender: **`core/ui_colours.py`** – `Ground` (side panel, button, box, menu, 3D view, text, hint – read from the
theme in use) and `palette(ground, app, highlight)` → every colour a Fresing drawing asks for: `shades` (0477a's,
lighter or darker by the ground), the own boxes' ground / edge / text / button (the theme's menu colours), the 3D
texts' under-line, Make's icon ink (the theme's text colour), the meaning colours with their light-panel variants,
0481a's lighter / darker rows (0481a's `core/side_look.py` takes this `Ground`), the dim sheet. `MARKERS` stay where
they are (pure colours: they never depend on the mode; `safe()` keeps nudging shades off them – checked: every proposed light variant and Light's greys are `is_safe`; Blender Light's widget colours have 2 that look like a
greyed lesson marker – the keyed-field yellows – where Dark has 4 of the same kind today: nothing new). **`blender/ui_colours.py`** reads the theme once per theme change (a key of ~10 fields,
cached) – nothing per redraw. **`core/modes.py`** (modes: Dark / Light / Fresing Light tables, own modes, the check,
files) and **`blender/modes.py`** (apply at start, Follow Windows, the menu). All four names are free on `main` and on
every branch (checked 6 Dec), and `look_mode`, `fresing_modes.json`, `.frmode` are used nowhere.

### Big models

Stress (11,542 objects, light theme): switching Dark ↔ Light ↔ mid grey six times – **0 depsgraph updates, 0 IDs
updated**, preset read + set 17–78 ms (the XML read; from a table 2.4 ms for all 572 fields), one window redraw
480–600 ms (software drawing; the crane 130–230 ms). In real Blender as a module: a theme change leaves
`bpy.data.is_dirty` False (the project is not marked changed) and sets `preferences.is_dirty`.

### Guide pictures and the PC check

The guide has 160 PNG pictures (`docs/img`), all Dark. ★ **Dark only, plus one Light picture in the new Look
chapter**; the PC check runs in Dark (CI has no Windows setting) and gets ONE line `look.modes` (Dark → Light → an own
mode → Dark: the theme fields, the check, a side-panel picture in Light, the switch time). Both modes everywhere would
remake ~160 pictures (each needs the real app; a full window picture took ~5 s in my driver, a guide mode with its
set-up ~1 min – 2–3 h of worker time and every later guide task twice) and double the repository's pictures. Following
the user's mode makes the owner's PC-check pictures differ from GitHub's – no.

### Routes

- **A ★ – modes on top of 0481a's one-place colours:** core/ui_colours.py first (nothing visible in Dark), then Light /
  Dark / Follow Windows, then own modes. Every Fresing drawing asks one place; a later high-contrast mode is just
  another table.
- **B – only Blender's theme:** load Blender Light, nothing else. Cheapest, but Make's icons, the Fr mark, the green
  lines and the hints stay broken (measured above).
- **C – a Fresing-only light look** (keep Blender dark, lighten only Fresing's panels): impossible – Blender's own
  widgets in the same panel follow its theme.

### Proposed build tasks (after 0481a – it moves `prefs.py`, `ui_settings.py`, `app_colour.py`, `core/colours.py`,
`highlight.py`)

| # | What | Files | Waits for | Model |
| --- | --- | --- | --- | --- |
| **M1** | One place for the colours: `core/ui_colours.py` + `blender/ui_colours.py`; the 14 inventory places ask it (Make's icons, the Fr mark dark / reversed by the ground, the own boxes, 3D texts' under-line, the dim sheet, `shades(c, ground)`); `inventory.py` → `tools/colour_inventory.py` + a test that fails on an unclassified file; pytest with Dark / Light / mid grounds. **Nothing visible changes in Dark** (pictures the same). | `core/colours.py`, `app_colour.py`, `core/make_icons.py`, `make_icons.py`, `ui_topbar.py`, `hub_progress.py`, `place_popups.py`, `ui_setup.py`, `joint_show.py`, `highlight.py`, `lifting.py`, `lifting_path.py`, `people.py`, `ops_route.py`, + the light-mode Fr mark picture | 0481a (and 0502 / 0476a: `joint_show.py`, the tint) – **can run beside 0536b** (no shared file) | Opus · Medium |
| **M2** | Light · Dark · Follow Windows: Settings tab Colours → **Look**, Fresing menu > Look ▸, `core/modes.py` tables (Dark, Blender Light, Fresing Light), applied at every start, Follow Windows (winreg + 10 s timer while picked; independent review of the Windows lines), Settings > Colours' notes in words for any ground, PC-check line `look.modes`, tour stop, function entry, guide chapter + one Light picture | `prefs.py`, `ui_settings.py`, `ops_settings.py`, `ui_topbar.py` (Fresing menu), new `core/modes.py`, `blender/modes.py`, `settings_store` | M1 **and 0536b** (same `prefs.py` / `ui_settings.py` / Fresing menu) | Opus · Medium |
| **M3** | Own modes: New from…, the seven colours, the check + Keep anyway, rename / delete, `fresing_modes.json`, Export / Import `.frmode`, company / department modes in the `.frsetup` (Copy to mine), Blender theme `.xml` in, "All of Blender's theme…" (Full access) | `core/modes.py`, `blender/modes.py`, `ui_settings.py`, `locations.py` (the set-up's modes) | M2 | Opus · High |

Order in the Colours chain: **0502 → 0476a → 0481a → (0536b ∥ M1) → M2 → M3**. Lanes that wait: the Modes lane
only; 0544 / 0545 (gear pictures and canvas: their rim and calm node look already read on Light's node grey – 0503's
pictures) need nothing; 0481b's guide pictures stay Dark.

**LATER:** a high-contrast mode (one more table), following Windows' accent colour, a mode per workspace (e.g. the
Client view always Light for a customer), keeping the install's plain Blender theme clean, the landing site / web 3D
page in light (out of this app's scope).

### Open points

- Nothing measured on the owner's PC or on Windows: the registry read's time, the frame following Light, a GPU's
  redraw time after a switch.
- Blender Light's own "What's next" box text (#333333 on #999999, 4.4 : 1) and its 3D-view text (black on #646464,
  3.5 : 1) are Blender's – Fresing Light changes only the panel text and side panel; the box stays Blender's.
- The mid-grey test theme is deliberately poor (it shows the check working), not a proposal.
- Runs: none on GitHub (findings only, `[skip ci]` pushes).
