# 0562 – Study: built-in modes that feel like the CAD program a user comes from (findings + pick page)

**Who:** worker · **Status:** done – findings (7 Dec 2026; pick page `tasks/0562_page/`) · **Branch:** the web session's own
**Started by:** lead, 7 Dec 2026 (owner 15:59, after picking 0549 – all ★) · **Model:** Opus · effort Medium
**Area:** findings only: `tasks/0562-study-cad-like-modes.md` (report), `tasks/0562/` (scripts, measurements,
pictures), a pick page `tasks/0562_page/` (index.html + img/). Every push `[skip ci]`, touching only these and the
TASKS.md row. **No change to `fresing_render/`.**
**Not:** mouse navigation, a view cube or view keys like a CAD program (owner 7 Dec: maybe a separate settings menu
later – its own study then); renders, videos and the web 3D page (they keep the brand kit's look); the Fresing 400 or a
model of its size class; the owner's files.

## The owner's words (7 Dec 2026, lead chat)

> "could we maybe start another research task to test a few other colour schemes, to make it similar feel from the cad
> programs user come from."

His click-box answers: the three CAD programs he named (**Autodesk Inventor, SolidWorks, Autodesk Fusion**); scope =
**the panels + the 3D view's background (gradient, floor / grid)** and **the selection and hover highlight**. Mouse
navigation, view cube and keys: later, a separate study.

## Names – the owner asked whether these programs may be named publicly

**Lead's rule for this study (not legal advice):** the names may stand in **this report's research notes** as a plain
comparison (as study 0553 did), with the vendor's own help page and the date it was read. They **never** go into the
app: no mode named after a program or vendor, not in a tooltip, the guide, the PC check, the site or a picture. Modes
get neutral names (e.g. "Blue-grey gradient", "Cool grey"). **Copy nothing of theirs:** no screenshots, logos, icons,
theme or colour files of these programs in the repository – colours are written as values with their source; where a
value is read from a public picture, say so and round it. The pick page (`tasks/0562_page/`, public repository) uses
the neutral names only; the lead adds "resembles …" lines in the private published copy for the owner.

## What 0549 decided (the owner's picks, 7 Dec 15:59 – read `tasks/0549-study-light-dark-own-modes.md`)

- Settings tab Colours becomes **Look**, + Fresing menu > Look ▸; **Dark** stays the default; **Fresing Light** = Blender
  Light + black text + side panel #C4C4C4; Follow Windows (start + every 10 s); **own modes** made from a base with
  **seven colours** (background, side panel, text, buttons, 3D-view background, app colour, highlight colour) + "All of
  Blender's theme…" in Full access; `.frmode` files, company modes in the `.frsetup`, Blender theme `.xml` in; the
  check (text 4.5 : 1, hints / lines 3 : 1) → "Keep anyway".
- Planned builds (rows **0549a M1** → **0549b M2** → **0549c M3**, after the side-panel look 0481a): `core/ui_colours.py`,
  `core/modes.py` (mode tables over Blender's 572 theme fields), `blender/modes.py`. **None of it exists yet** – your
  prototypes apply theme fields at run time, as `tasks/0549/modes_proto.py` does (reuse it, and `contrast549.py` for
  the check).
- The 3D view stays mid grey (#646464) in Blender Light today; the meaning colours (clash red, warning amber, picking
  magenta, measuring blue, the joint's yellow arrow; `core/colours.MARKERS`) never change with a mode.

## Do

1. **Research the three programs' looks** (their current versions; the default theme and, where they have one, their
   light / dark choice): panel / ribbon / browser colours, the 3D view's background (one colour or a gradient – which
   colours, which direction), floor / grid, the **selected** part (outline, tint or both – which colour), the
   **preselection / hover** highlight, edges shown on shaded parts. Vendor help pages first, quoted with the date; a
   value you could not find from a source: say so. Notes in `tasks/0562/others.md`.
2. **What Blender's theme can carry:** the 3D view's gradient background (look up the theme fields in Blender 5.2.3 –
   e.g. `view_3d.space.gradients` with its background type and two colours: check the names), the grid / floor colours,
   `object_selected` / `object_active` outline colours, the outline width; and what the app draws itself (0476a's show
   looks, 0477a's highlight colour, the hover). Name what a CAD look needs that 0549's **seven colours** do not cover
   (a second background colour for the gradient? a selection colour?) and propose the smallest addition to M3.
3. **Draft one mode per program** (+ a light and a dark variant where the program has both): a base (Fresing Light /
   Dark) + the 0549 colours + what step 2 adds – as data, the way 0549's mode tables are planned.
4. **Prototype in the real app** (scripts in `tasks/0562/`, never in `fresing_render/`): apply each draft on the test
   crane and the Stress model; pictures **2560 px wide + 100 % crops** of the whole window, the side panel, a selected
   part, the hover on a part, a joint shown (0476a's look), a measurement and a clash (the meaning colours).
5. **Check each draft:** 0549's contrast check (text, hints, lines, labels in the 3D view); **no clash with the meaning
   colours** (a blue selection next to the measuring blue, a green hover next to Fresing Green – 0477a's `safe()` rules);
   the side-panel look of 0481a (lighter / darker rows from the ground – `core/side_look.py` when it has merged, else its
   brief `tasks/0481a-side-panel-look.md`); the app colour on the new ground. Switching cost on the Stress model (0549
   measured 2.4 ms + one redraw for Light – confirm a gradient changes nothing in that).
6. **Recommendation:** which modes ship built-in (neutral names), what M2 / M3 need for them, and where they go in the
   chain – inside M3, or a small task right after it (say which files). Keep the app simple: say if two programs' looks
   are close enough to share one mode.
7. **A pick page** `tasks/0562_page/index.html`: the modes side by side with pictures (click-to-zoom), an explanation
   per choice, **radios with ★ on your recommendation and a Copy bar** (`0562 pick: …`), fixed light colours
   (`:root{color-scheme:light}`), checked at 1280 and 390 px. Neutral names only (see "Names").

## Done when

- [x] the three programs' looks with sources and dates; what Blender's theme carries; the drafts as data
- [x] pictures of every draft, the contrast and meaning-colour checks, the switching cost
- [x] recommendation + where it goes in M2 / M3; the pick page with radios + Copy bar
- [x] TASKS.md: this row "done – findings (pick page …)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

**Running beside it:** nothing in the way – a findings study touches only its own `tasks/` files. 0549a–c are not built
yet (they wait for 0481a); don't touch their rows.

---

## Report (filled in by the chat that did the task)

**Done – findings only** (7 Dec 2026, Claude Code on the web). No app file changed. Pick page:
`tasks/0562_page/index.html` (radios with ★ + Copy bar, `0562 pick: …`; checked at 1280 and 390 px, no console error,
no sideways scroll). Everything measured on the 4-core web machine, real Blender 5.2.3 under xvfb (software drawing), the
test crane and the Stress model (11,542 objects) – not on the owner's PC. Neutral names only; the programs are named in
`tasks/0562/others.md` (research notes) and here only.

### In short
- **The research is thin:** help.autodesk.com and help.solidworks.com cannot be reached from the web machine; only search
  summaries of their pages were read (addresses in `others.md`). **No colour value of any program was found.** What the
  three share (light UI by default, a soft gradient behind the model, a blue selection, a preselection highlight, edges on
  shaded parts) is described, not measured. So the drafts are **Fresing's own values** in that spirit – nothing copied.
- **Blender 5.2.3 carries it:** `theme.view_3d.space.gradients` (`background_type` SINGLE_COLOR / LINEAR / RADIAL,
  `high_gradient` = the top / the outside, `gradient` = the bottom / the middle – checked in pictures), `view_3d.grid` /
  `grid_major`, `view_3d.object_selected` / `object_active`, `view_3d.outline_width` (1–5). All set at run time like 0549's
  modes. **Not in the theme:** a tint on selected faces, a hover on parts outside the app's pickers, edges on shaded parts.
- **Drafts** (`tasks/0562/cad_modes.py`, as 0549's mode tables + the additions): **Cool light** (Light base, Fresing
  Light text, side panel #CDD3DA, 3D LINEAR #B7C4D3 top → #F4F6F9 bottom, selection #1F5FD1 2 px), **Soft light** (Fresing
  Light, 3D LINEAR #FBFBFC → #D3D6DA, same selection), **Cool dark** (Dark base, 3D LINEAR #4A5563 → #1E2329, selection
  #6FA8FF 2 px). Rules: the grid from the background (a step darker on light, lighter on dark), the active part darker than
  the selection on a light 3D view and lighter on a dark one (a lighter blue on near-white hardly showed – first picture),
  3D text black on light / #E6E6E6 on dark.
- **Checks** (0549's contrast check + this study's 3D lines, `test_cad_modes.py` 4 passed): all three drafts 0 red lines –
  side-panel text 10.6–13.9, hints 3.5–3.9, 3D text 6.1–14.4 (worse gradient end), selection on the 3D view 3.1–4.0, the
  blue selection ΔE 30–60 from measuring blue, ≥ 74 from magenta, ≥ 98 from clash red / amber also for red-green colour
  blindness; all marker-safe (`colours.is_safe`).
- **Found on the way:** today's **Blender orange selection is near the clash red** – ΔE 23–24, and **2–11 for red-green
  colour blindness** (Dark and Fresing Light); on Blender Light's mid grey it reads only 1.7 : 1. A blue selection fixes
  both. And a blue selection comes near the app colours **Blue (ΔE 13–23), Violet (23–31), Blender blue (23–31)** – the
  Look page needs a line for it (like 0477a's meaning-colour warnings).
- **Meaning colours on a light gradient:** measuring blue, warning amber and the joint's yellow arrow are 1.1–1.4 : 1 on
  the near-white end – they read by their dark outline (the arrow and the measure labels have one, pictures); the measure
  *line* needs 0549 M1's dark under-line. Clash red / magenta 1.9–2.9. Nothing new for M1.
- **0481a's side look:** its rows are amounts relative to the ground (brief, 6 Dec addition) – works on #CDD3DA as on
  Light; the cool tint shows only in the panel ground (the step rows keep Blender Light's grey – picture). The app
  colour's `line` / `icon` shades are 1.3–1.9 : 1 on the light panels: 0549 M1's `shades(c, ground)`, the same fix.
- **Switching cost, Stress model:** 12 switches between the five modes – **0 depsgraph updates, 0 IDs updated**; the
  mode's table 4.4–11.3 ms here (resolving field paths in a script; 0549's 2.4 ms for all 572 fields stands for a built
  table), the preset XML read 19–134 ms (the build uses tables, not XML), the app colour 1–2 ms; one redraw 186–961 ms
  (software drawing; the first six while the scene was still settling). **Gradient vs flat:** redraw of the same view
  SINGLE_COLOR 178–188 ms, LINEAR 185–204, RADIAL 199–206 (3 each): within the noise of software drawing; nothing to
  measure on a graphics card here. `is_dirty` could not be judged (the saved project was already dirty right after the
  save in this run); 0549's module measurement (a theme change leaves the project clean) stands.
- ★ **Recommendation:** two built-in modes, **Cool light** and **Cool dark**; Soft light is too close to Cool light (the
  notes give no confirmed difference between two of the programs either). Blue 2 px selection in them. M3 gets **two more
  settings**: the gradient (second 3D colour + Flat / Top to bottom / Round) and a **selection colour** – nine colours and
  one choice; grid, active part and outline width by rule. Built **inside M3 (0549c)**. Hover on parts + edges on shaded
  parts: **later**, with the mouse / view-cube study (they are drawings, not colours).

### What was made (`tasks/0562/`)
| File | What |
| --- | --- |
| `others.md` | the three programs' looks: what was found, where, how sure (vendor page via search summary · forum · commonly reported) |
| `cad_modes.py` → `cad_modes_result.json` | the drafts as data on 0549's `modes_proto.py`, the rules, the check (0549's lines + 3D text / selection on both ends, selection vs meaning colours, app colour, colour blindness, markers, grid) |
| `test_cad_modes.py` | 4 tests (drafts pass; today's orange flagged; gradient fields and rules; the `.frmode` shape) |
| `shots562.py` | the real-app driver: a draft applied at run time (base preset + table + app colour), pictures (window, step 4, selected, hover while picking, joint shown, measure + clash), the switch timings (`P562_TIME=1`) |
| `page_pictures.py` | the page's pictures: windows 2560 px JPEG, 100 % crops PNG |
| `stress_timing.json`, `stress_timing_log.txt` | the Stress run's numbers |

Subagents: one (Sonnet) did the web research; its report is `others.md` after my rewrite. Pictures: 5 modes x 6 shots on
the crane + Stress; the joint shot was taken again after fixing the driver (the joint's panel was folded, so the show
ended at once).

### What M3 (0549c) gets – where and which files
| What | Where |
| --- | --- |
| keys `view3d_top`, `gradient` (SINGLE_COLOR / LINEAR / RADIAL), `selection`; rules (grid, active, outline 2 px when a selection colour is set); the two built-in tables; `.frmode` `format` 2 (a format-1 file reads as before) | `core/modes.py` |
| check lines: 3D text and selection on both gradient ends (3 : 1), selection ΔE ≥ 25 from the meaning colours (selection orange left out – the mode replaces it), from the app colour (a grey note: "looks like your app colour"), red-green ΔE ≥ 22 from clash red / amber | `core/modes.py` (on `core/colours.py`'s `contrast`, `delta_e`, `cvd`) |
| setting `view_3d.space.gradients.*`, `grid`, `grid_major`, `object_selected`, `object_active`, `outline_width` | `blender/modes.py` |
| the editor: "3D view background" becomes two swatches + Flat / Top to bottom / Round; "Selection" swatch | `ui_settings.py` (Look tab) |
| guide: two lines in the Look chapter; PC check `look.modes` also switches to Cool light; tour stop as M3's | M3's own files |
| M2 (0549b): nothing extra – only its mode table keeps the three keys free | – |

Option on the page: the two modes as fixed tables in M2 already (M2 a little bigger), or a small task right after M3
(the same files as above).

### Open points
- No colour of the programs measured; if the owner wants closer matches, read them on a PC from each program's own colour
  dialog and write them in `others.md` as rounded numbers (never a screenshot).
- The private published copy of the page: the lead adds "resembles …" lines (study rule).
- Hover on parts, edges on shaded parts, a tinted selection (0476a's "Tint + edges" could serve): later study.
- Blender Light's step rows stay grey under a tinted panel ground; a tinted mode would also tint `buttons` – a detail
  for M3's editor.
- Runs: none on GitHub (findings only, `[skip ci]` pushes).
