# 0549 – Study: light mode, dark mode, follow Windows, and your own modes

**Who:** worker · **Status:** open – can start (findings only, `[skip ci]`) · **Branch:** the web session's own
**Started by:** lead, 6 Dec 2026 01:1x (owner 00:58 + his box answers) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0549-study-light-dark-own-modes.md` (report), `tasks/0549/` (scripts, pictures), a pick
page `tasks/0549_page/` (index.html + img/, radios with the ★ ticked + a Copy bar). No change to `fresing_render/`.
**Not:** any code in the app; the build tasks (the lead briefs them after the owner's picks); renders, videos and the web
3D page (they keep the brand kit's look – check that nothing of the mode leaks into them); the Fresing 400 or a model of
its size class; the owner's own files.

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
