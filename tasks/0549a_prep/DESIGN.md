# Prep 0549a – Modes M1: one place for the app's colours – DESIGN

**Prep session, 10 Dec 2026** (Claude Code on the web, CLAUDE.md section 2 "Prep sessions"). Read: study 0549 (report +
the owner's picks 7 Dec, all ★), study 0562 (nothing new for M1: "the same fix", its rows 119 / 122), study 0585's worked
example 2 (the cut of M1 + M2), the code on `main` at `e4b0781`. **Prototype:** branch `prep/0549a-colours` (commit
`b40656d`) – never merged; the real task takes from it what is named below.

Everything measured on the 4-core web machine: Blender 5.2.3 as a module and the real app under xvfb (software drawing),
test crane. Not on the owner's PC.

## In short

- **One rule makes "nothing changes in Dark" true by construction:** every drawing keeps the colour it has today and
  asks `ui_colours.pick(ground, dark=<today's>, light=<rule>)` – on a dark ground it gets today's value back, untouched.
  The app colour's shades on the dark ground are `colours.shades(c)` itself (tested for the 4 presets + 60 random
  colours).
- **The ground is read from the theme** (9 fields, ~37 µs; the palette behind it is worked out only when the ground or
  a colour changed, ~0.7 ms, then ~48 µs per ask). Dark reads back exactly as `DARK`, Blender Light exactly as `LIGHT`
  (`measure_ground.py`).
- **Light, worked out (no hand-picked colours):** the line / icon shades darker until 3 : 1 (Fresing Green line #2D631A,
  icon #408B25 – same hue); Make's ink #1A1A1A; the colour Fr mark on a light top bar; own boxes take the theme's menu
  greys; the meaning colours as text = exactly study 0549's light variants (#C00900, #845203 …, a test compares).
- **Proved in the real app** (prototype, `img/make_and_mark_dark_light.png`): Make's six icons and the Fr mark in Dark
  (unchanged) and in Blender Light (dark ink, darker green detail, the colour mark).
- **The checklist** (`tools/colour_inventory.py` + `tests/test_colour_inventory.py`) – 0549's scan made a test: a drawing
  with its own colour that is not classified fails it; a row may say "asks ui_colours" only when its file does; the 25
  files that came after the study are classified (a Sonnet subagent read them, checked here). **15 places are left to
  fix** after P0, split into 3 pieces that share no file.
- **4 pieces:** P0 (API + Make + Fr mark, ready on the prep branch) first; then **P1 ∥ P2 ∥ P3** at once.

## Files

| File | Who | What |
| --- | --- | --- |
| `fresing_render/core/ui_colours.py` (new) | P0 | `Ground` (+ `FIELDS`, `DARK`, `LIGHT`, `MID`, `LIGHT_VIEW`), `pick`, `shades(c, ground)`, `darker_until` / `lighter_until`, `meaning(name, ground)`, `Box` / `box`, `sheet`, `on_ground_text`, `Palette` / `palette`, `problems` |
| `fresing_render/blender/ui_colours.py` (new) | P0 | `read()` / `ground()` (theme → `Ground`), `palette()` (kept by key), `shades()`, `changed()` |
| `fresing_render/blender/app_colour.py` | P0 | `shades()` asks `ui_colours`; `apply()`'s key holds the ground, calls `ui_colours.changed()`, hands `palette().ink` to Make's icons |
| `fresing_render/core/make_icons.py`, `blender/make_icons.py` | P0 | `icon(key, accent, ink)`; `register(accent, ink)` / `remake(accent, ink)` from the palette |
| `fresing_render/blender/ui_topbar.py` (only `MARK_FILES` + `mark_icon`) | P0 | `palette().mark`: reversed or colour mark |
| `fresing_render/brand/fresing-render-mark_colour_128px.png` (new) | P0 | made from `site/brand/fresing-render/fresing-render-mark_colour_1024px.png` (ImageMagick, Lanczos, 128 × 128 transparent) |
| `tools/colour_inventory.py` (new; from `tasks/0549/inventory.py`) | P0, each piece its own rows | the checklist |
| `tests/test_ui_colours.py`, `tests/test_colour_inventory.py` (new) | P0 | 150 tests, 3 s |
| `blender/hub_progress.py`, `place_popups.py`, `ui_setup.py`, `highlight.py` (dim only) | P1 | own boxes, Set-up tick, dim sheet |
| `blender/lifting.py`, `lifting_path.py`, `people.py`, `ops_route.py`, `ops_camera_path.py`, `xview_client.py`, `xviews.py` | P2 | 3D texts / lines: `palette().under` |
| `blender/anim_bars.py`, `blender/part_show.py`, `core/part_show.py`, `blender/gear_nodes.py` | P3 | time-line text, fading sheet, the gear canvas's amber / red text and tip boxes |

Shared files: **none** between P1, P2, P3 except their own rows in `tools/colour_inventory.py` (one row each, apart in
the dict – a conflict there is one line: keep both). No open branch touches any of these files (checked 10 Dec,
`git for-each-ref` of every branch). No `props.py`, `ui.py`, `prefs.py`, `ui_settings.py`, Fresing menu – M1 does not
wait for 0525 / 0536b / 0585f. No saved field, no project data: nothing for `fields.json`.

## Interfaces (P0 – what P1 … P3 call)

```python
from ..core import ui_colours as U          # no Blender
from . import ui_colours                    # blender/: the ground in use

g = ui_colours.ground()                     # U.Ground – read from the theme (~37 µs); DARK without a theme
p = ui_colours.palette()                    # U.Palette for g + the app / highlight colours (kept; ~48 µs per ask)

U.pick(g, dark=TODAY, light=value_or_fn)    # THE rule: TODAY on a dark ground (side panel's text lighter than its ground)
p.app / p.highlight                         # colours.Shades on this ground (dark ground: colours.shades(c) exactly)
p.ink        # Make's ink, RGBA 0…255         p.mark   # "reversed" | "colour"
p.tick       # Set-up tick, RGB 0…1           p.dim    # the lesson's dim sheet, RGB 0…1 (alpha stays the drawing's)
p.under      # RGBA under-line / box for 3D texts and lines, None = not needed (Dark and Blender Light: None)
p.meaning[name]                             # a meaning colour as TEXT / icon on the panel (dark ground: itself)
p.box(Box(bg, edge, text, grey, btn, btn_hover), alpha)   # an own box: its own constants on dark, menu greys on light
U.sheet(g, today_rgba, where="view3d")      # a fading sheet: today's on a dark view, the view's own grey on a lighter one
U.on_ground_text(g, today_rgba, "timeline") # text without a backing: today's while it reads >= 4.5 : 1, else black / white
U.problems(p)                               # plain lines where something does not read (tests; M3's check later)
```

`Ground` fields and the theme field each is read from (`U.FIELDS`): panel `regions.sidebars.back`, text
`user_interface.wcol_regular.text`, button `wcol_tool.inner`, menu / menu_edge `wcol_menu_back.inner / outline`,
menu_text `wcol_menu_item.text`, topbar `topbar.space.header`, view3d `view_3d.space.gradients.high_gradient`, timeline
`dopesheet_editor.space.back`. **Light or dark** is decided by the theme itself: the panel's text darker than the panel
= light (a mid grey goes the way its maker's text says; with a luminance threshold the study's mid-grey theme went the
wrong way – white-ish shades on #727272).

Rules for every piece: ask the palette **once per draw call** (not per label or per vertex); never store a colour from it
across draws (the ground can change); the drawing's today's constants stay in its file as the `dark` value.

## Measured (prototype)

| What | Number |
| --- | --- |
| `read()` (9 theme fields) | 37 µs (bpy module, 4-core web machine) |
| `palette()` kept / worked out | 48 µs / 0.7 ms |
| Dark: `shades(c, DARK) == colours.shades(c)` | 64 of 64 colours (4 presets + 60 random) |
| Light: line ≥ 3 : 1 on panel #B3B3B3 and row #A9A9A9, icon ≥ 3 : 1 on button #DBDBDB, every shade marker-safe | 64 of 64 |
| Fresing Green on Light: line / icon | #2D631A (3.4 : 1) / #408B25 (3.1 : 1 on the button) |
| Meaning colours as text on Light | the study's 6 light variants exactly |
| Existing tests of the touched files (`test_app_colour`, `test_colours`, `test_highlight`, `test_hub_progress`, `test_place_popups`, `test_side_look`, `test_render_view` …) | 304 passed, 1 skipped – unchanged |
| GitHub, the prototype branch (it ran **full** by itself – it edits shared drawing files; no `[full run]` asked) | run 48598656785: **green**, 61 jobs, 22.5 min – Dark unchanged everywhere the suite, the real-app tests, the PC check and Windows look |
| Real app, Make + Fr mark | `img/make_and_mark_dark_light.png` (top: Dark; then Blender Light; the two top bars) |

## The pieces

Layer 1: **P0** alone (the API everyone calls). Layer 2: **P1 ∥ P2 ∥ P3** (3 at once – no shared file). Each piece is a
normal task (own branch, version, release). "Nothing changes in Dark" per piece: its unit tests call it with `DARK` and
get today's constants back (`is` the same object where `pick` returns it), and its existing real-app test is unchanged.

| Piece | What | Files | Needs | Model · effort |
| --- | --- | --- | --- | --- |
| **P0** | the API + Make's icons + the Fr mark (the prototype, reviewed and finished) | see "Files" | – | Opus · Medium |
| **P1** | own boxes (Learning-hub progress, Place lock popups), Set-up tick, lesson dim sheet | `hub_progress.py`, `place_popups.py`, `ui_setup.py`, `highlight.py` | P0 | Sonnet · Medium |
| **P2** | 3D-view texts and lines get `p.under` where they have no backing | `lifting.py`, `lifting_path.py`, `people.py`, `ops_route.py`, `ops_camera_path.py`, `xview_client.py`, `xviews.py` | P0 | Sonnet · Medium |
| **P3** | time-line text (`on_ground_text`), "Rest faded" sheet (`sheet`), the gear canvas's amber / red text (darker on a light node body) and its two tip boxes (`p.box`) | `anim_bars.py`, `blender/part_show.py`, `core/part_show.py`, `gear_nodes.py` | P0 | Sonnet · Medium |

The last of P1–P3 to merge takes its files out of `planned` in `tests/test_colour_inventory.py`; when that set is empty
the test is strict (`to_do()` empty) – the "checklist test that fails when a drawing picks its own colour" of the row.

Not in M1 (it is M2 / M3): the mode list, Settings > Look, the Fresing menu, Follow Windows, loading a theme, `.frmode`;
`colours.notes()`' words "Dark on the dark panel" (Settings > Colours – M2 rewrites that tab); the PC-check line, tour
stop, function entry and guide chapter (M2 – M1 shows nothing new in Dark).

## After the owner's 0585 picks (10 Dec 17:57, landed while this prep ran)

Pick 3: features are cut into pieces **only once Wave 0 (0585a–e) is in**; until then one task per feature. So the lead
has two ways, same files and same order:

- **Before Wave 0:** one task 0549a (Opus · Medium) that does P0, then P1, P2, P3 in that order on one branch – one
  `[full run]`, one claim. ~1 session (P0 is ready on the prep branch; P1–P3 are small, ~15 files of drawing constants).
- **After Wave 0:** the four pieces of BRIEF-DRAFT.md (P0, then P1 ∥ P2 ∥ P3).

M1 adds no counter, stamp, tour stop, PC-check line, function entry or Settings tab – none of Wave 0's hotspots – so it
is a good candidate to run **before** Wave 0 as one task without adding to the conflicts Wave 0 is meant to remove.

## Risks

- **A user's own theme change in Full access** (Preferences > Themes) does not call `app_colour.apply`: Make's icons
  keep the old ink until the next start or colour change. The per-draw asks (mark, boxes, under-lines) follow at once.
  M2's mode switch calls `apply(force=True)`. Accepted for M1 (no one switches themes before M2).
- `set_theme` still writes the app colour into Blender Light's 21 accent fields – as today in Dark (`fill` keeps white
  text ≥ 4.5 : 1 on both).
- The colour mark is 98 px tall in its 128 px square, the reversed one 104 px (the two 1024 px sources differ a
  little): the Fr in Light is ~6 % smaller. P0 may crop both the same way if the owner minds.
- `ui_colours.palette()` is ~48 µs: fine once per draw, not per item (a label loop in `people.py` draws dozens).
- Real-app tests that assume Dark (`tools/ui_test_anim_bars.py` l.462 "mean < 65", `ui_test_highlight.py` "dimmed =
  darker", `test_highlight.py`'s ground 48) keep running in Dark – they need a Light case only when M2 can switch.

## Questions for the owner (the brief's ★ is the default if he does not answer)

1. **The lesson's dim sheet on a light panel:** ★ a light veil (the rest of the panel goes paler) · keep the charcoal
   curtain (the rest goes darker, as in Dark).
2. **The two own boxes in Light** (Learning-hub progress card, Place lock popups): ★ light grey like Blender's own
   menus in Light · keep them dark cards in every mode (like the lesson card, which stays dark – study 0549).
3. **The Fr mark on a light top bar:** ★ the colour mark (dark Fr, green bar) · the charcoal mono mark.

**Owner's answers (10 Dec 2026 23:4x, lead chat box): all ★** – 1 a light veil · 2 light grey like Blender's menus · 3 the colour Fr mark.
