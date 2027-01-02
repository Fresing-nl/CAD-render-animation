#!/usr/bin/env python3
"""Every place where Fresing picks or draws a colour itself – the checklist of the light / own modes (task 0549a; made
from study 0549's ``tasks/0549/inventory.py``).

Run from the repo root:  python3 tools/colour_inventory.py [--write <folder>] [--strict]
Prints the table; ``--write`` also writes inventory.md / inventory.csv there. Exits 1 when the scan finds a file that is
not classified in PLACES / GROUPS / OUT_OF_SCOPE, a test / tool not in TESTS, a row whose file is gone, or a row marked
``ASKS`` whose file does not ask ``ui_colours``; with ``--strict`` also while a row still needs its fix (``TO_DO``).
``tests/test_colour_inventory.py`` runs the same checks: a new drawing with its own colour fails it until its row is
added – and a row may only say "fine as is" / "asks ui_colours" when that is true.
Part 1 scans; part 2 is HAND-KEPT (6 Dec 2026, study 0549; the newer files 10 Dec 2026, prep 0549a).
"""
from __future__ import annotations

import csv
import fnmatch
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# ---------------------------------------------------------------------------------------------------------------
# 1. THE SCAN
# ---------------------------------------------------------------------------------------------------------------
_NAME = r"(?:[A-Z][A-Z0-9_]*_)?(?:RED|GREEN|BLUE|YELLOW|ORANGE|MAGENTA|GREY|GRAY|DARK|LIGHT|BLACK|WHITE|COL[A-Z_0-9]*|COLOU?R|BG|EDGE|TEXT|LINE|ARROW|ACCENT|INK|PENDING|AXES|CHARCOAL|BTN[A-Z_]*|BAR|RGBA?|FILL|GROUND|BACKGROUND|STEEL|GALV|COPPER|HEAD|MEAN|RGB)(?:_[A-Z0-9_]+)?"
_F = r"[01](?:\.\d+)?"
SCAN = {   # category -> regex (applied to code lines; full-line comments are skipped)
    "gpu/blf drawing": r"gpu\.shader|gpu_extras|blf\.(?:color|draw|size|position)|uniform_float\(",
    "framebuffer pixel read": r"read_color\(",
    "colour constant": r"^\s{0,4}" + _NAME + r"\s*=\s*\(\s*" + _F + r"\s*,\s*" + _F + r"\s*,\s*" + _F + r"\s*(?:,\s*" + _F + r"\s*)?\)",
    "colour constant (hex)": r"[\"']#[0-9A-Fa-f]{6}[\"']",
    "theme fields": r"\.themes\b|theme_colour|wcol_\w+|\.inner_sel",
    "icon / picture made in memory": r"bpy\.utils\.previews|import previews|previews\.new|icon_pixels|image_pixels|new_triangles|\.pixels\b|foreach_set\(px",
    "alert (theme red)": r"\.alert\s*=|alert=True",
    "fixed dark ground": r"colours\.(?:PANEL|ROW_DARK)|\bC\.(?:PANEL|ROW_DARK)\b",
}
APP_DIRS = ("fresing_render",)
TEST_SCAN = {   # tests/ + tools/: what compares pixels or theme fields
    "theme fields": r"themes\[0\]|theme_colour|\.wcol_\w+",
    "marker colours / pixel finder": r"\bMARKERS\b|find_marks|highlight\.(?:MARKS|locate)|greyed_like|near_marker",
    "fixed panel grey": r"\bGROUND\s*=\s*\(48|colours\.(?:PANEL|ROW_DARK)|\bC\.(?:PANEL|ROW_DARK)\b|#303030|#262626",
    "reads pixels": r"read_color|ppm:-|rgb:-|\"-compose\", \"difference\"|\.pixels\.foreach_get",
    "app colour shades / contrast": r"app_colour|\bshades\(|\bcontrast\(",
}


def _files(base: str) -> list:
    out = []
    for d, _dirs, names in os.walk(os.path.join(ROOT, base)):
        if "__pycache__" in d or os.sep + "data" + os.sep in d:
            continue
        out += [os.path.relpath(os.path.join(d, n), ROOT) for n in names if n.endswith(".py")]
    return sorted(out)


def scan(bases, table) -> dict:
    """path -> {category: [line numbers]}"""
    found: dict = {}
    pats = {k: re.compile(v) for k, v in table.items()}
    for base in bases:
        for rel in _files(base):
            with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as fh:
                for n, line in enumerate(fh, 1):
                    if line.lstrip().startswith("#"):
                        continue
                    for cat, rx in pats.items():
                        if rx.search(line):
                            found.setdefault(rel, {}).setdefault(cat, []).append(n)
    return found


# ---------------------------------------------------------------------------------------------------------------
# 2. THE HAND-KEPT CLASSIFICATION  (what = what it draws, ground, assumes_dark, fix, note)
# ---------------------------------------------------------------------------------------------------------------
TAKE, LIGHT, FINE, OUT_ = "take the ground from the theme", "a light variant", "fine as is", "out of scope"
ASKS = "asks ui_colours"              # fixed: its colours come from core/ui_colours (a palette or pick())
TO_DO_KINDS = (TAKE, LIGHT)
B = "fresing_render/blender/"
K = "fresing_render/core/"


def row(what, ground, dark, fix, note=""):
    return dict(what=what, ground=ground, assumes_dark=dark, fix=fix, note=note)


PLACES = {
    # --- the app colour and the theme -------------------------------------------------------------------------------
    K + "colours.py": row("The app colour's shades; fixed PANEL #303030 + ROW_DARK #262626 (line 51-52); MARKERS; MEANING",
        "on the side panel", "yes", FINE,
        "Prep 0549a: stays the DARK rule; ui_colours.shades(c, ground) wraps it (Dark = these numbers). Was: " "shades(): `line` is lightened until >= 6:1 against ROW_DARK, `icon` until >= 4.5:1 against PANEL (l.~222-229), "
        "`fill` darkened until white text reads. On a light panel these shades are too light: they need the ground as an "
        "argument (panel + row colours read from the theme) and 'darker until it reads'. notes() says 'Dark on the dark panel'."),
    B + "app_colour.py": row("Writes the app colour into 21 theme fields (accent #4772B3 fields); theme_colour() reads one",
        "theme accent only", "partly", ASKS,
        "Task 0549a P0: shades() and apply() ask ui_colours (the ground is in apply's key). Was: " "set_theme() only touches the accent fields, so a light preset keeps its greys. Needs the light preset's accent "
        "fields checked (inner_sel / wcol_* text on the accent = white: `fill` already guarantees 4.5:1 with white). "
        "Quit writes the theme into the install's plain Blender prefs (l.12): a light user theme must not be overwritten."),
    # --- 3D-view overlays (gpu) ------------------------------------------------------------------------------------
    B + "clash.py": row("Red clash overlay RED (1,0.08,0.05,0.5) drawn over the clashing parts (l.46, 1323)", "on the 3D view",
        "no", FINE, "A meaning colour (clash red), half see-through: reads on dark and light views. Table `clash red` in MEANING."),
    B + "cable_mark.py": row("Red ring RED (0.95,0.12,0.1) round a cable's tightest bend (task 0532d, l.23, 127)",
        "on the 3D view", "no", FINE, "A meaning colour (a problem: red), a thin ring: reads on dark and light views."),
    B + "joint_show.py": row("Joint highlight GREEN (app colour), riders LIGHT (0.62,0.85,0.55), ARROW warm yellow (l.38-42, 441)",
        "on the 3D view", "partly", FINE,
        "Since 0502 every line and shape has the dark EDGE and the label its LABEL_BOX: fine on any view (prep 0549a). Was: " "Yellow ARROW (1,0.78,0.1) and pale-green LIGHT riders (alpha 0.25) have low contrast on a light 3D background; "
        "the arrow has no dark under-outline (hover.py / measure.py do)."),
    B + "auto_joints.py": row("Find joints… arrows + row numbers: ticked green, doubt amber, not ticked red (COLOURS); dark HALO under them",
        "on the 3D view", "yes", FINE,
        "Task 0754: every line has the dark under-line, so it reads on a light and on a dark view (looked at both in the real app)."),
    B + "hover.py": row("Picking highlight COLOUR magenta (l.52), NO red (l.54), DARK under-outline (0.05,.., 0.85) + dark label (l.56, 786-789)",
        "on the 3D view", "no", FINE,
        "Meaning colours plus a dark under-outline: 'read on any paint'. Label text colour = COLOUR/NO on DARK box: fine on light too."),
    B + "ui_pattern.py": row("Pattern… (task 0798): the copies' outlines and arrows in the app's line colour, a left-out copy OUT_DARK / "
        "OUT_LIGHT red", "on the 3D view", "no", ASKS, "palette().app.line and pick(ground, dark, light), asked once per draw."),
    B + "measure.py": row("Measure lines LINE blue, PENDING magenta, DARK, AXES (l.43-46); labels `_box` dark bg (0.05) with white/red text (l.825)",
        "on the 3D view", "partly", FINE,
        "Lines have a DARK under-line; the label boxes carry their own dark ground (_box bg/fg, l.743-759), so they read on a light view. "
        "Only the thin blue line without under-line on a very light view is weaker."),
    B + "ops_screen_shape.py": row("Screen Shape handles: outline + squares in the app's highlight colour, the hot square and "
        "the snap ring white (task 0579c)", "on the 3D view", "no", FINE,
        "Every line and square is drawn on its own dark edge (black 50-70 %), so it reads on dark and light views."),
    B + "ops_route.py": row("Hose route: white line (1,1,1,0.55), grey dots (0.6), white via dots, orange hot dot (l.92-110)",
        "on the 3D view", "yes", ASKS,
        "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: White 55 % line and white via dots vanish on a light 3D background; grey 0.6 dots too. Needs a ground-aware pair "
        "(dark on light view) or a dark under-line."),
    B + "ops_drawn.py": row("Draw cable route's words in the view (task 0715): a dark box (0.05, 0.05, 0.05, 0.82) with white ink, "
        "red (1, 0.45, 0.4) for a refusal (_draw_banner)", "on the 3D view", "no", FINE,
        "Its own dark box carries the ink, so it reads on a light view too."),
    B + "ops_welds.py": row("Weld picking: COL_A blue, COL_B orange, COL_SEAM green, COL_OFF grey (l.23-26), 45 % fills + 2 px outline",
        "on the 3D view", "no", FINE, "Saturated colours with alpha on the parts; fine on a light view (COL_OFF grey 0.55 a little weak)."),
    B + "weld_symbols.py": row("Weld symbols: box in the brand kit's card colour (alpha 0.88) + WHITE ink and text (_colours, l.177-184)",
        "on the 3D view", "partly", FINE,
        "Own coloured box carries the white ink, so it reads on any view as long as the brand card colour is dark. A user brand colour that is "
        "light would make white-on-light (same as the videos): not a theme issue."),
    B + "lifting.py": row("CoG symbol: black/white quarters + ring, label 'CoG' in WHITE text with no backing (l.1462-1471)",
        "on the 3D view", "yes", ASKS,
        "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: The label text is pure white on whatever the view shows: vanishes on a light 3D view (the symbol itself is black+white: fine)."),
    B + "lifting_path.py": row("Crane-use bar: dark box (0.05/0.2) with coloured fill, white 'limit' tick; text beside it WHITE no backing (l.712, 763); set-down marker orange MARK_RGB",
        "on the 3D view", "partly", ASKS,
        "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: The bar sits on its own dark box (fine); the text '78 % · words' to its right (blf.color 1,1,1, l.763) and the orange marker label "
        "(l.712) have no backing: white text on a light view vanishes. OK/AMBER/RED bar colours are meaning colours."),
    B + "lift_readout.py": row("Beside the mouse while a crane is placed (task 0852o): a dark box (0.08, 0.92) with white ink and "
        "the use in lifting_path's BAR_RGB; the reach circle in MARK_RGB over palette().under", "on the 3D view", "no", FINE,
        "Its own dark box carries the ink, so it reads on a light view too."),
    B + "lifting_zones.py": row("Reach / zone / footprint fills RGBA ok-green / amber / red with alpha 0.55-0.7 (l.593) + loop lines (l.629-637)",
        "on the 3D view", "no", FINE, "Meaning colours with alpha on the ground plane; fine on light. Check amber on a light ground."),
    B + "people.py": row("Person path: yellow line (1,0.75,0.1,0.9) + yellow numbers (1,0.85,0.2) with no backing (l.901, 910)",
        "on the 3D view", "yes", ASKS, "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: Yellow on a light 3D background has very low contrast (about 1.5:1); add a dark under-line / box."),
    B + "tint_draw.py": row("Tints parts in a colour with a depth-tested shader (lesson 'Glow', hover); colour passed in", "on the 3D view",
        "no", FINE, "Draws in the colour the caller gives (app / highlight colour); no grey of its own."),
    B + "lesson.py": row("Lesson card: DARK box (0.07,0.08,0.09,0.9), accent bar, texts 0.95 / 0.82,0.86,0.92 / 0.62 grey / red (l.1060-1104)",
        "draws its own dark box", "partly", FINE,
        "Floating card over the 3D view with its own dark ground: readable on any theme. Might look heavy on Light; the hint grey 0.62 on 0.07 is the weakest line."),
    B + "highlight.py": row("Lesson highlight: reads the side panel's PIXELS (fb.read_color l.882) for marker colours "
        "(255,0,255 / 255,255,0 / 0,255,255 / 0,0,255 / 0,255,0, l.64), covers them with the pixel 3 px to their left (_cover l.743), "
        "draws GREEN/app glow + arrow, dims with CHARCOAL #1A2027 (l.50, 783); marker icons made as PNGs (l.516-545)",
        "on the side panel", "partly", ASKS,
        "Task 0549a P1: the dim sheet asks palette().dim; the finder is tested on a light ground (#B3B3B3). Was: Marker finding is independent of the panel grey (full/empty channels, NEAR bits), and _cover copies the ground left of it, so it works on any grey. "
        "Risks on Light: (1) greyed-button test ('two channels within 6, 40 above the third') matches blends of a marker with a LIGHT grey and "
        "light blue/cyan/yellow parts of a light theme; colours.greyed_like() was tuned on the dark grey; (2) the CHARCOAL dim sheet over a light panel "
        "reads as a dark curtain (alpha) - acceptable but should be checked; (3) a light theme's own pure-ish yellow/cyan icons could match 'field'/'header' markers. "
        "tests/test_highlight.py hard-codes GROUND (48,48,48)."),
    B + "hub_progress.py": row("Learning-hub progress card: own dark box BG (0.12) / EDGE / TEXT 0.92 / GREY / BAR_BG / BTN / BTN_MAIN blue / RED (l.31-40)",
        "draws its own dark box", "yes", ASKS,
        "Task 0549a P1: palette().box(...) – the theme's menu greys on a light ground. Was: Window-sized card drawn with gpu+blf over the app: a dark box on a light UI looks foreign and its blue buttons are fixed "
        "(BAR (0.20,0.52,0.92), BTN_MAIN) instead of the app colour. Take BG/EDGE/TEXT from the theme (or a light variant)."),
    B + "shore_maps.py": row("One line at the foot of the 3D view while the waves on the shore are worked out (task 0842b)",
        "draws its own dark box", "yes", ASKS, "palette().box(...) once per draw, as the hub's card."),
    B + "place_popups.py": row("Unlock / Lock-again popups: own dark box BG (0.12) / EDGE / TEXT 0.93 / GREY / BTN / BTN_MAIN (l.42-49)",
        "draws its own dark box", "yes", ASKS,
        "Task 0549a P1: palette().box(...). Was: Same family as hub_progress.py; BTN_MAIN follows the app colour (main_colours), BG/EDGE/TEXT/BTN/GREY fixed dark."),
    B + "review_remarks.py": row("Film review reads rendered frame pixels for exposure", "n/a", "no", OUT_,
        "Measures the film's light and dark areas independently of the app theme."),
    B + "ui_review_film.py": row("Film notes and the time line marks", "time line", "no", ASKS,
        "Marks use the palette. The arrow and ring use both black and white against any film picture."),
    B + "ui_world_ai.py": row("Place proposals and comparison labels (task 1021b)",
        "on the 3D view", "yes", FINE, "Uses ui_review._colours() for text, highlight and shadow. The pictures show the place itself."),
    B + "ui_review.py": row("The review's card over the 3D view (task 0779): place_popups' card colours; buttons, slider and marks in the app colour",
        "draws its own dark box", "yes", ASKS,
        "palette().box(...) once per draw, main_colours() for what is pressed or on; tones for a problem / a remark by the ground."),
    B + "pick_list.py": row("Pick from list (Alt+click): own box by the pointer – place_popups' card colours, the hovered row in the app colour",
        "draws its own dark box", "yes", ASKS,
        "Task 0553c: place_popups._box() = palette().box(...) once per draw; the hover bar is main_colours() (the app colour)."),
    B + "callouts.py": row("Label boxes for renders/videos: measures text with blf (l.263-270); colours come from the brand kit", "n/a", "no", OUT_,
        "Burned into renders and videos (brand look). The 3D-view preview of labels is not drawn with gpu here."),
    B + "print_model.py": row("Model for 3D printing (task 0871): the logo's pixels read as black and white for the base plate",
                              "n/a", "no", OUT_, "Reads a picture, draws nothing on screen."),
    B + "video_lift.py": row("Each crane's share over a video (task 0613d): measures text with blf; the panel's colours are core/lift_overlay.py's",
        "draws its own dark box", "no", OUT_, "The video's look: burned into the MP4; the camera view shows the same."),
    B + "make_icons.py": row("Registers Make's large icons (bpy.app.icons.new_triangles) from core/make_icons.py; accent = app colour's `icon` shade",
        "icon/picture", "yes", ASKS,
        "Task 0549a P0: accent + ink from ui_colours.palette(). Was: " "See core/make_icons.py: the non-coloured parts are INK 225 grey."),
    K + "make_icons.py": row("Make's icons drawn as triangles: INK (225,225,225) for every non-coloured part (l.20) + one ACCENT detail (l.21)",
        "icon/picture", "yes", ASKS,
        "Task 0549a P0: icon(key, accent, ink). Was: " "INK is Blender's dark-theme icon grey: light grey/white shapes vanish on a ~#C8C8C8-#E0E0E0 panel. Needs a dark INK (e.g. ~#202020) "
        "and the accent `icon` shade darkened for a light ground; icons are made once at register: remake them when the theme changes "
        "(make_icons.remake exists for the accent)."),
    B + "ui_settings.py": row("Colour swatches (16 px previews: colour + 0.08 near-black edge, l.182) and the Colours page (presets, own colour pickers)",
        "icon/picture", "partly", FINE,
        "Swatches carry their own dark edge: read on both. The page's text comes from the theme; MEANING_LINE text only. The Settings tab list is theme."),
    B + "ui_setup.py": row("Set-up window's tick icon: GREEN (0.36,0.74,0.22) 'a little lighter: it has to read on the dark panel' (l.42), made as a preview (l.62-78)",
        "icon/picture", "yes", ASKS, "Task 0549a P1: palette().tick, the preview made again when it changes. Was: Light green tick on a light panel is weak; darken for Light (~0.2,0.55,0.12) or use the app colour's `line`."),
    B + "ui_topbar.py": row("Top bar's Fr mark = brand/fresing-render-mark_reversed_128px.png ('reversed mark that reads on the dark top bar', l.100-120)",
        "icon/picture", "yes", ASKS,
        "Task 0549a P0: palette().mark picks the reversed or the colour mark. Was: " "The reversed mark is a near-white picture (mean ~0.95 on white flatten): invisible on a light top bar. Needs the normal (dark) mark file for Light."),
    B + "about.py": row("About window logo = fresing-logo_full_colour_2400px.png (l.51) + a red box for problems", "icon/picture", "partly", FINE,
        "The full-colour logo is dark (charcoal + green, mean ~0.05) and has transparency: it is the one that fits a LIGHT ground and is weak on the dark panel today."),
    B + "ui_weather.py": row("Weather preset thumbnails (rendered pictures, previews)", "icon/picture", "no", FINE, "Photo-like pictures with their own colours."),
    B + "ui_lifting.py": row("Lifting item pictures (previews of files); status icons STRIP_COLOR_01/02/04/09; row.alert", "icon/picture", "no", FINE,
        "Blender's own coloured strip icons; the item pictures are rendered pictures (drawing sheets, white/light paper)."),
    B + "ops_main.py": row("Photo (HDRI) picker icons from pack pictures (previews)", "icon/picture", "no", FINE, "Pictures of skies; own colours."),
    B + "ops_assets.py": row("Assets window pictures (previews of pack looks)", "icon/picture", "no", FINE, "Rendered pictures."),
    B + "material_picker.py": row("Material picker: pictures as previews + `_swatch_icon` plain colour squares of an entry's RGB (l.67-)",
        "icon/picture", "no", FINE, "Content colours of the looks; no UI grey."),
    B + "ui.py": row("Layout helpers: hint() = grey text via layout `active = False` (l.99-103), red only for a problem (`alert`, l.86-91, 270, 552, 701 ...), "
        "wrap(icon='INFO')", "on the side panel", "no", FINE,
        "All colours come from Blender's theme (text, inactive grey, alert red, icons): they follow the preset by themselves. Only the layout rules say 'blue button' etc. "
        "(primary() = Blender's accent = the app colour)."),
    B + "ui_left.py": row("Left panel (TOOLS region) layout; `col.alert` for an ERROR line (l.438)", "on the side panel", "no", FINE,
        "Theme-driven. Its width / region tricks are not colour."),
    B + "ui_floaters.py": row("Let it float (task 0840b): `alert` on the line that says a thing sinks or cannot float", "on the side panel",
        "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "ui_cable_lift.py": row("Lift a cable over (task 0870d): `alert` on the line that says why the step cannot run",
        "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "quick_crane.py": row("Hook and folding crane picks (task 1044b) show a refused pick in the view",
        "on the picker's line", "no", FINE, "Uses the same theme alert as Draw cable route."),
    B + "ops_cable_lift.py": row("Lift a cable over (task 0870d): the picker's line of text turns alert red when a click is refused",
        "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "ui_paths_ground.py": row("From / into the ground (task 0870b): `alert` on the line that says why the cables cannot be laid",
        "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "ops_paths_ground.py": row("Cable from the ground… (task 0870b): the picker's line of text turns alert red when a click is refused",
        "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "ui_follow.py": row("How a joint follows (task 0857b): `wrap(alert=True)` for what is wrong with its curve, its second joint",
        "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "ops_follow.py": row("The Ready shape window (task 0857b): `wrap(alert=True)` when a Geneva step is picked for a sliding joint",
        "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "client_pin.py": row("The PIN dialogs (task 0733): `row.alert` for the one-line note 'That is not the PIN.' / 'The two PINs are not the same'",
        "on the side panel", "no", FINE,
        "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "first_setup.py": row("First-start steps; ui.wrap(alert=True) for problems (l.642-806)", "on the side panel", "no", FINE,
        "Theme-driven text and alert. Mentions 'theme' only as a Blender choice it writes (blender_choices)."),
    B + "floor_looks.py": row("The workshop floors' wear map (task 0621e): a picture of numbers – traffic, dust, stains",
                              "n/a", "no", OUT_, "Render content: data read by a material, never shown."),
    B + "close_looks.py": row("Materials of the Close-up forms: paint, zinc, steel, rubber (task 0918)", "n/a", "no", OUT_, "Render content."),
    B + "surroundings.py": row("Surroundings meshes and procedural materials (3 hex strings)", "n/a", "no", OUT_, "Render content."),
    B + "showroom_looks.py": row("Task 0643: the exhibition stand's logo picture and looks", "n/a", "no", OUT_, "Render content."),
    "fresing_render/core/ocean_floor.py": row("Task 0805: the ocean floors' ground colours and the light at a depth", "n/a", "no",
        OUT_, "Render content."),
    B + "flex.py": row("Hose/cable looks (one hex string)", "n/a", "no", OUT_, "Render content (model colour)."),
    B + "demo.py": row("Demo project maker (a hex string / colour constant)", "n/a", "no", OUT_, "Model/render content."),
    B + "material_sheet.py": row("Material sheet picture generator (a hex string)", "n/a", "no", OUT_, "Pictures of looks; own colours."),
    B + "fade.py": row("DEFAULT_COLOR light blue for faded parts (linear)", "on the 3D view", "no", OUT_, "Render/animation look of a part, not a UI colour."),
    B + "steps/camera_move.py": row("Ready-made move's box (task 0854b): `row.alert` on the row that says how the move comes out, "
        "only for a problem", "on the side panel", "no", FINE, "Theme-driven alert red, as every problem line; no colour of its own."),
    B + "ops_camera_moves.py": row("Ready-made move tiles (task 0854c): PNG pictures read as previews – grey crane, orange "
        "way, a blue part, a dark rim, no background", "icon/picture", "no", FINE, "Pictures with their own colours, "
        "looked at on the light and the dark ground."),
    B + "sequence.py": row("TRAIL_COLOR blue trail lines of the assembly sequence step (objects, rendered)", "on the 3D view", "no", OUT_,
        "Scene objects: shown in renders too; blue reads on light and dark."),
    B + "rust.py": row("Rust paint colours (MEAN, WHITE)", "n/a", "no", OUT_, "Render look."),
    B + "weather_sky.py": row("Sky / light colours", "n/a", "no", OUT_, "Render look."),
    K + "lifting_zones.py": row("Lifting plan SVG drawing: fixed hex strokes/fills (#4caf50, #c62828, #1565c0 ... l.905-1037) on a light sheet",
        "n/a", "no", OUT_, "A document/picture (white paper). Light by design: stays as is; check nothing of the mode leaks in."),
    K + "brand.py": row("Brand kits: DEFAULT_COLOR_1/2 hex, title/end cards", "n/a", "no", OUT_, "Videos and renders: brand look."),
    K + "decal_art.py": row("Decal art (text, signs) drawn as masks, a few hex defaults", "n/a", "no", OUT_, "Render content."),
    K + "instructions_sheet.py": row("Assembly instructions PDF (task 0534): GREY / LINE / HEAD / GREEN text and table colours on white paper",
        "n/a", "no", OUT_, "A document (white paper). Light by design: stays as is."),
    B + "instructions.py": row("Assembly instructions (task 0534): reads its rendered pictures' pixels for the PDF", "n/a", "no", OUT_,
        "Render pictures for a document, not a UI colour."),
    K + "web3d_env.py": row("Web page reader (headless browser) colour constant", "n/a", "no", OUT_, "Web 3D page."),
    B + "web3d.py": row("Web 3D export: bakes, glTF colours", "n/a", "no", OUT_, "Web 3D page."),
    B + "web3d_around.py": row("Web 3D export: the ground's picture, looks in their middle colour", "n/a", "no", OUT_, "Web 3D page."),
    B + "web3d_size.py": row("Web 3D export: looks baked at their own size", "n/a", "no", OUT_, "Web 3D page."),
    B + "web3d_env.py": row("Web page environment", "n/a", "no", OUT_, "Web 3D page."),
    B + "soil.py": row("Task 0861b: the live ground's numbers written into its tiles' pictures (heights, slopes)", "n/a", "no", OUT_,
                       "numbers, no colour of the app's own"),
    B + "soil_draw.py": row("Task 0861b: the live ground's pictures hold numbers (heights, slopes); its materials are the soil's own "
                            "look in the scene", "n/a", "no", OUT_, "numbers and a scene material, nothing of the window"),
    B + "ui_soil.py": row("Why no ground could be made, in 4 Motion > Live ground (task 0861b)", "panel", "no", FINE,
                          "Blender's own alert red."),
    B + "ui_cable_run.py": row("What is too tight for the machine, its tool or its cables, in 4 Motion > Cable run (task 0879b)", "panel", "no",
                               FINE, "Blender's own alert red."),
    B + "web3d_film.py": row("Web 3D film", "n/a", "no", OUT_, "Web 3D page."),
    B + "video.py": row("Video strips: labels, cards, text strips and image pixels for the render", "n/a", "no", OUT_, "Videos: brand look."),
    B + "render.py": row("Render setup (image pixels read for speed tests, gpu settings)", "n/a", "no", OUT_, "Renders."),
    B + "world.py": row("World / sky nodes and pixel reads", "n/a", "no", OUT_, "Renders."),
    B + "lightbake.py": row("Light bake images", "n/a", "no", OUT_, "Renders."),
    B + "house_bake.py": row("House bake images", "n/a", "no", OUT_, "Renders."),
    B + "decals.py": row("Decal pictures on parts (image pixels)", "n/a", "no", OUT_, "Render content."),
    B + "compat.py": row("Project format stamp; `.pixels` in a summary/picture helper for the test projects", "n/a", "no", OUT_, "Not UI."),
    B + "lifting_foundation.py": row("Foundation sheet uses the theme alert for a load over sample capacity", "form", "no", FINE),
    B + "lifting_plan.py": row("Lifting plan page picture generator (pixels)", "n/a", "no", OUT_, "A document picture on white paper."),
    "fresing_render/selftest.py": row("Install self-test (gpu platform info, test render pixels)", "n/a", "no", OUT_, "Not UI."),
    "fresing_render/pccheck/runner.py": row("PC check runner (pixels of pictures)", "n/a", "no", OUT_, "Test content."),
    "fresing_render/pccheck/orbit_child.py": row("Stress orbit: reads ONE framebuffer pixel (fb.read_color, l.87) only to make the card finish drawing; plain bpy/gpu",
        "n/a", "no", FINE, "The pixel's value is never judged: not theme dependent."),
    "fresing_render/blender/moving_water_gpu.py": row("Task 0862a: numbers worked out by compute shaders (water); nothing is drawn",
                                                       "n/a", "no", OUT_,
                                                       "numbers, no colour of the app's own"),
    B + "moving_water_seen.py": row("Task 0862c: \"Show what the water sees\": the closed cells red, the raised bed amber, thin parts blue over the water",
                                    "on the 3D view", "no", FINE, "Filled boxes with their own edges over river and ground, off by default."),
    "fresing_render/blender/quick_look.py": row("Quick look's pictures, read back from the 3D view", "n/a", "no", OUT_,
                                                "The film's own picture: no colour of the app's own."),
    "fresing_render/blender/film_check.py": row("The clash check before a render: the question's row (alert)", "n/a", "no", FINE,
                                                "The theme's own red."),
    "fresing_render/pccheck/stress_scene.py": row("Stress scene part colours (STEEL, GREY ... RED)", "n/a", "no", OUT_, "Model colours."),
    "fresing_render/pccheck/stress_ship.py": row("Stress ship part colours (HULL, WHITE, WOOD, RUBBER)", "n/a", "no", OUT_, "Model colours."),
    "fresing_render/pccheck/heavy_welds.py": row("Heavy welds scene colours", "n/a", "no", OUT_, "Model colours."),
    "fresing_render/pccheck/assets_test_pack.py": row("Test pack pixels", "n/a", "no", OUT_, "Test content."),
    # --- prep 0549a, 10 Dec 2026: files that came after the study ------------------------------------------------------
    K + "ui_colours.py": row("THE place: the ground, shades(c, ground), pick(), Box, the palette, the check", "all", "no", ASKS,
        "Task 0549a's helper: every other drawing asks it."),
    B + "ui_colours.py": row("Reads the ground from the theme (9 fields), keeps the palette", "all", "no", ASKS, "Task 0549a."),
    # --- task 0549b: the looks (Dark / Fresing Light / Follow Windows) ------------------------------------------------------
    K + "modes.py": row("The looks' theme tables (Dark, Blender Light, Fresing Light: black text, side panel #C4C4C4) and "
        "ground(mode) for ui_colours", "all", "no", ASKS, "Task 0549b: the grounds themselves – every drawing asks ui_colours."),
    K + "modes_themes.py": row("Blender's Dark and Light theme values (generated by tools/make_modes_table.py)", "all", "no",
        FINE, "Task 0549b: Blender's own numbers, set as a whole look."),
    B + "modes.py": row("Puts a look's theme table on, then the app colour (app_colour.apply)", "all", "no", ASKS,
        "Task 0549b."),
    B + "ops_ground_drag.py": row("Drag over the ground (task 0797): outline and contact dots in the highlight's line colour, "
        "the box beside the mouse in the app's line colour, both over ui_colours' dark under-line", "on the 3D view", "no",
        ASKS, "Asks ui_colours.palette() at every draw; the hover pick's dark box."),
    B + "soil_example.py": row("Task 0861c: reads the live ground's own number pictures back for tour and PC check", "n/a", "no", OUT_,
                               "numbers, no colour of the app's own"),
    B + "soil_bits.py": row("Task 0861c: the places and sizes of the live ground's crumbs written into a picture", "n/a", "no", OUT_,
                            "numbers, no colour of the app's own"),
    B + "soil_finds.py": row("Task 0861c: how the live ground lies under pebbles and shells, written into a picture", "n/a", "no", OUT_,
                             "numbers, no colour of the app's own"),
    B + "soil_air.py": row("Task 0861c: the colour of dust and cloud per kind of soil; their thickness as numbers in a picture", "in the scene",
                           "no", OUT_, "a scene material and numbers, nothing of the window"),
    B + "ops_parts.py": row("A library part on the mouse (task 0859b): its shape see-through in the app's line colour, shaded by its own light, "
        "with its edges", "on the 3D view", "no", FINE, "Takes its colour from drive_view._c (ui_colours) at every draw."),
    B + "parts_arrows.py": row("The green arrows of a library part (task 0859b): the app's line colour with a black under-line, the highlight's "
        "colour under the mouse, the new size's edges in it", "on the 3D view", "no", FINE, "Takes its colours from drive_view._c (ui_colours) at every draw."),
    B + "ui_parts.py": row("The box of a library part (task 0859b): one alert line for a part of a newer app", "side panel", "no", FINE,
        "The theme's own red."),
    B + "ui_jets.py": row("Sprays water (task 0898c): one alert line for a nozzle whose part is gone", "side panel", "no", FINE,
        "The theme's own red."),
    B + "vehicle_hold.py": row("The vehicle on the mouse (task 0836g): its own paint, its box, the bays' outlines and its words", "on the 3D view", "no", FINE,
        "Lines and words from drive_view (ui_colours) at every draw; the vehicle in its own paint."),
    B + "vehicle_marks.py": row("The words on a vehicle written into a picture in memory (white shape, task 0905b); the own logo in the brand kit's "
        "colours", "none", "no", OUT_, "Content on the vehicle in the 3D scene, in its own paint's colours."),
    B + "vehicle_pictures.py": row("Pictures of vehicles made in memory (task 0836g), see-through round the vehicle", "icon/picture", "no", OUT_,
        "Content colours: the vehicle's own paint."),
    "fresing_render/core/vehicles/page.py": row("The words for a colour that is not known name one as an example (#1A2B3C, task 0836g)", "none", "no", OUT_,
        "A text, nothing is drawn."),
    B + "ground_cut_styles.py": row("Pictures of the ready-made grounds and styles of marks (task 0869b, bpy.utils.previews)", "icon/picture",
                                    "no", OUT_, "Rendered pictures of content (tools/make_ground_tiles.py): read on both panels."),
    B + "ui_ground_cut.py": row("Why nothing is cut, in 4 Motion > Look into the ground (task 0869b)", "panel", "no", FINE,
                                "Blender's own alert red."),
    B + "drive_view.py": row("Paths in the view (task 0846c): the line and its points in the app's line colour, what the mouse is over in the "
        "highlight's, the real way orange, speed / turn / stop dots green / yellow / red, white texts on the hover pick's "
        "dark box", "on the 3D view", "no", ASKS, "Asks ui_colours.palette() and pick() at every draw."),
    B + "devices.py": row("Settings > Controllers (task 0846e): `wrap(alert=True)` when the own settings file cannot be read or written",
        "Settings window", "no", FINE, "Theme-driven alert red, as every problem line; the moving bars are Blender's own."),
    B + "ops_drive_live.py": row("Drive it yourself (task 0846d): the keys, speed and words on the hover pick's dark box in white / grey, a pressed key in "
        "the highlight's line colour with dark ink, a refusal amber", "on the 3D view", "no", ASKS,
        "Asks ui_colours.palette() at every draw."),
    B + "ops_rail_drive.py": row("Send a train along the track (task 0905e2): the way, stops and turnouts in the view; `V.pixels` are screen places, no picture",
        "on the 3D view", "no", FINE, "drive_view.py draws it and asks ui_colours.palette() at every draw."),
    B + "drive_live.py": row("The stand-in of a big machine that is driven: its parts in their own material's colour, shaded",
        "on the 3D view", "no", FINE, "Task 0846d: the model's colours, not the app's."),
    B + "test_drive.py": row("Test drive (task 0916a): the paint, cones and planks of the drive ground, the far land's plain colours; the "
        "window's pictures of vehicles and grounds", "3D model, a window", "no", OUT_, "Colours of things in the project, and rendered pictures."),
    B + "name_sheet.py": row("The names on the time line's bars, drawn from one white sheet (task 0856c)", "on the time line", "no",
        FINE, "Takes its colour from the caller (anim_bars.ink)."),
    B + "anim_bars.py": row("Step bars on the time line: GREY (0.52,0.52,0.52,0.50) l.33, selected = app base 0.70 (l.217-220), "
        "hover outline white 0.9 (l.265), handles white 0.55 / 0.30 (l.262), names white 0.95 (l.292), hint 0.85 grey (l.307)",
        "on the time line", "yes", ASKS,
        "Task 0549a P3: asks ui_colours (Dark unchanged). Was: Half see-through grey bars come out light on a light time line and the white names on them fail; the hint has no "
        "backing. Text / handles / outline from the ground (dark on light), bars on the time line's own grey. Task 0856c: "
        "States' track colours asked with pick(ground, TRACK_DARK, TRACK_LIGHT)."),
    B + "lead_strip.py": row("Lead motion bars in Edit lead motions… (0572c): bars grey 0.40 / 0.50, picked = app base, "
        "red when two fight; on the ground: hint / scale text 0.80 / 0.75, outline white 0.35, pauses white 0.05",
        "on the Text editor's ground", "no", ASKS,
        "Task 0572c: ink() asks ui_colours (on_ground_text on the theme's text_editor back; Dark unchanged); the names "
        "are drawn on the bars' own grey."),
    B + "multi_strip.py": row("Multi-crane lift window's strip (0611): the cranes' colours (orange / blue / green) for their "
        "curves, bars and gutter numbers, the events orange, the hand-over band orange 0.18, Now red; texts and the ruler "
        "from lead_strip.ink()", "on the Text editor's ground", "no", ASKS,
        "Task 0611: the texts, ruler and outline ask ui_colours through lead_strip.ink() (as 0572c's strip); the crane, "
        "event and Now colours are content (which crane), the same on both grounds."),
    B + "steps/joint.py": row("The Move joint step's line when it passes through a crane's no-go area: `alert` (theme red)", "on the page",
                              "no", FINE, "Task 0858b: Blender's theme colours only."),
    B + "ui_lifting_deck.py": row("A deck crane's line in a no-go area, the note after a change of vessel: `alert` (theme red)", "on the page",
                                  "no", FINE, "Task 0858b: Blender's theme colours only."),
    B + "ops_multi_window.py": row("Multi-crane lift window's page: a problem line `alert` (theme red)", "on the page",
        "no", FINE, "Task 0611: Blender's theme colours only."),
    B + "multi_window.py": row("Multi-crane lift window's ghost of the load at the pose handle: see-through blue (0.35, 0.75, "
        "1.0, 0.35)", "on the 3D view", "no", FINE, "Task 0611: a see-through shape in the scene, read on any ground."),
    B + "ship.py": row("Reads the logo picture's see-through border (pixels, task 0837b); draws nothing", "none", "no", FINE,
        "The logo is a picture on the ship in the 3D scene, the user's own file."),
    B + "film_stamp.py": row("Reads the pixels of a picture the app made in memory, to see whether it changed (task 0937); draws "
        "nothing", "none", "no", FINE, "Nothing is drawn."),
    B + "asset_pictures.py": row("Icons of Fresing's own props made in memory (icon_pixels_float l.278)", "icon/picture", "no",
        OUT_, "Pictures of content with a dark rim (core/lifting_pictures.RIM): read on both panels."),
    B + "finish_view.py": row("Finishing overlay in the camera view: label / caption boxes, logo, title card from the brand kit",
        "draws its own dark box", "no", OUT_, "Shows what the video will hold: never follows the theme."),
    B + "gear_nodes.py": row("Gear canvas: node body / text / line read from the theme (_theme l.806-815); DOT, AMBER, RED as text "
        "(l.~820, 1231); tip boxes (0.10,0.10,0.11,0.94) l.1266 and tooltip (0.08,0.08,0.09,0.95) l.1432 with white text",
        "node canvas + own dark boxes", "partly", ASKS,
        "Task 0709: the strip's text (strip_text) asks the side panel's ground, not the node canvas. Task 0549a P3: asks ui_colours (Dark unchanged). Was: AMBER / RED text on a light node body needs ui_colours.meaning(); the two dark tip boxes: palette().box(...)."),
    B + "support_picture.py": row("Carry my model: the small picture from above in the panel (bed, wheel pairs, load, centre of gravity)", "a picture of its own, clear ground", "yes", "fine"),
    B + "support_tags.py": row("Carry my model: the tonnes beside each support in the view (white on a dark plate, blue = selected, red = too much)", "plates of its own over the view", "yes", "fine"),
    B + "gear_pictures.py": row("Gear icons and node pictures drawn off screen (read_color l.313, icon_pixels_float l.489)",
        "icon/picture", "no", OUT_, "Pictures of content with a dark rim."),
    B + "ui_joint_sets.py": row("The six pictures of More kinds… (PNG previews from data/joint_kinds, task 0857c)",
        "icon/picture", "no", OUT_, "Rendered pictures of content on a clear background, mid-tone parts: read on light and dark."),
    B + "item_window.py": row("Item windows' picture made in memory (icon_pixels_float, task 0579b2): BACK grey round the "
        "item in the square picture", "icon/picture", "no", OUT_, "A picture of content (what a screen shows) with a dark rim."),
    B + "ui_screens_window.py": row("Screens window: the picture of a screen (OFF_GLASS = a dark screen, icon_pixels_float "
        "via item_window); a lost screen's line uses the theme's alert", "icon/picture", "no", OUT_,
        "A picture of content: what the screen shows, never the theme."),
    B + "gear_window.py": row("Load window overlay: hover magenta / red with hover.DARK under-line, blue point discs with a DARK ring + "
        "white digits, the mouse-words box DARK (l.1080-1145)", "on the 3D view", "no", FINE,
        "Every colour has its own dark ring or box."),
    B + "ops_camera_path.py": row("Camera path: line white (1,1,1,0.55) l.83, dots white l.88, hot dot orange l.94", "on the 3D view",
        "yes", ASKS, "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: No dark edge (white 55 % on #646464 ~2.6 : 1): palette().under, as hover.DARK."),
    B + "ops_from_project.py": row("Project-file thumbnails (previews, l.65-78)", "icon/picture", "no", OUT_, "Pictures of content."),
    B + "pick_header.py": row("The level row in the 3D view's header; blf only measures text widths (task 0553b)", "on the header", "no", FINE, "Theme-driven: Blender's own buttons draw the row."),
    B + "panels.py": row("Panel title rows; blf only measures text (l.400)", "on the side panel", "no", FINE, "Theme-driven."),
    B + "part_show.py": row("A row's parts: edges with a dark halo, label box #1A2027, 'Rest faded' SHEET (0.23,0.24,0.25,0.68) l.718",
        "on the 3D view", "partly", ASKS,
        "Task 0549a P3: asks ui_colours (Dark unchanged). Was: Edges and label read on any view; SHEET is the dark view's grey: on a light view it darkens instead of fading – take "
        "the 3D view's ground (palette().ground.view3d)."),
    B + "render_pace.py": row("alert only (l.574)", "theme accent only", "no", FINE),
    B + "sea_detail.py": row("EXR bake tiles (pixels.foreach_set l.194)", "n/a", "no", OUT_, "Data."),
    B + "search_window.py": row("alert only (l.297)", "theme accent only", "no", FINE),
    B + "side_look.py": row("The side panel's look (0481a): ground from regions.sidebars.back, bar / row / frame / dash relative to it; "
        "the green line = app_colour.shades().line (l.139-144)", "on the side panel", "partly", FINE,
        "Its line comes from app_colour.shades(), which asks ui_colours (prep 0549a). Was: " "Light-ready except the line shade: app_colour.shades() -> ui_colours (P0 changes app_colour, so this row turns ASKS "
        "with it); colours.PANEL only as the fallback."),
    B + "travel_check.py": row("GREY stand-in material / picture / world of a sent file (l.33, 249-269)", "n/a", "no", OUT_,
        "Content of the sent file."),
    B + "ui_asset_picker.py": row("Picture strips + alert", "icon/picture", "no", FINE),
    B + "ops_add_drag.py": row("Marks of exact colours beside the rows, read back and painted over with the pixels beside them; the "
                               "tick beside a mark in the theme's text colour, the \"!\" red (230,90,80)", "any (the panel's own)", "no",
                               FINE),
    B + "ui_add_list.py": row("alert only (what came of a click that was refused)", "theme accent only", "no", FINE),
    B + "ui_gear.py": row("alert only (l.107-134)", "theme accent only", "no", FINE),
    B + "ui_moving_water.py": row("Moving water (task 0862b): alert (theme red) on a part that cannot move the water and on a stop", "theme accent only", "no", FINE),
    B + "ui_sling_tables.py": row("Table window (task 0657c): alert (theme red) on a refused line; the row colour is a colour property", "theme accent only", "no", FINE),
    B + "xview_client.py": row("Stand boxes, 1.5 px lines in the highlight colour 0.9 (l.325)", "on the 3D view", "partly", ASKS,
        "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: No dark edge (green on #646464 ~1.9 : 1): palette().under / joint_show.EDGE."),
    B + "xview_trails.py": row("Trail lines in the user's own trail colour (l.301)", "on the 3D view", "no", FINE,
        "The user's pick; the render copy is content."),
    B + "xviews.py": row("Stand boxes in the highlight colour (l.1041), tint, joint axis in joint_show.ARROW (l.1058)", "on the 3D view",
        "partly", ASKS, "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: As xview_client: a dark edge under the boxes and the axis."),
    K + "asset_pictures.py": row("Flat colour table of the prop pictures (l.26-76)", "icon/picture", "no", OUT_, "Content colours."),
    K + "finish_layout.py": row("CAPTION_BOX (0,0,0,0.45), brand label colours", "draws its own dark box", "no", OUT_, "The video's look."),
    K + "joint_arrows.py": row("Arrow geometry only; colours in joint_show.py (ARROW, EDGE under every line, LABEL_BOX)",
        "on the 3D view", "no", FINE, "Dark edge and label box."),
    K + "sling_standard.py": row("A sling's colour code: NAMES = the EN 1492 colours as #RRGGBB (task 0657a)",
        "content", "no", OUT_, "Content: the colour of a sling in the 3D view and its gear picture, not the UI."),
    K + "lifting_pictures.py": row("Gear picture drawing, RIM (0.08,0.08,0.09) l.50", "icon/picture", "no", OUT_, "Content."),
    K + "part_show.py": row("EDGE_HALO / LABEL_BOX #1A2027, LABEL_TEXT 0.95, SHEET (0.23,0.24,0.25,0.68) l.269", "on the 3D view",
        "partly", FINE, "Task 0549a P3: SHEET stays the dark value; blender/part_show.py asks U.sheet. Was: SHEET: see blender/part_show.py."),
    # --- task 0549a, 11 Dec 2026: files that came after the prep ------------------------------------------------------
    B + "maker_window.py": row("Workshop maker's click help on the 3D view: orange line / rings, cyan snap ring, white label words "
        "without a backing (l.~249-270); the help text in a dark box", "on the 3D view", "partly", ASKS,
        "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: White words without a backing: palette().under, as P2's other 3D texts."),
    B + "maker_workshop_draw.py": row("Workshop maker's lines on the 3D view: plan WHITE 0.9, outline / clicks ORANGE, picks CYAN / "
        "RED (l.21-24)", "on the 3D view", "partly", ASKS, "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: No dark edge: palette().under under every line."),
    B + "own_gear_view.py": row("Own lifting item's view: point discs with a dark ring, white labels and the grey / red message "
        "without a backing (l.~370-390)", "on the 3D view", "partly", ASKS,
        "Task 0549a P2: palette().under under its lines and texts (none in Dark / Blender Light). Was: The discs have their dark ring; the texts need palette().under."),
    B + "ui_maker_generate.py": row("The kinds' pictures on the Generate… page (preview) + alert", "icon/picture", "no", OUT_, "Pictures of content."),
    B + "ui_maker_area.py": row("The kinds' pictures on the Outdoor tab's Generate page (preview) + alert", "icon/picture", "no", OUT_,
        "Task 0860h: pictures of content; the problem line in the theme's own red."),
    B + "ops_maker_area.py": row("Clicks on the 3D view (a surface, quay, fence, gate): drawn by ops_maker_water's own colours",
        "on the 3D view", "no", FINE, "Task 0860h: as ops_maker_water.py."),
    B + "ops_maker_presets.py": row("A ready-made hall's picture from above (preview) + alert", "icon/picture", "no", OUT_, "Pictures of content."),
    B + "maker_cleanup.py": row("Checks generated image pixels for edits before cleanup", "n/a", "no", OUT_,
        "Task 1006i. Reads image data without drawing anything in the interface."),
    B + "maker_plan.py": row("The workshop's plan picture (image pixels)", "icon/picture", "no", OUT_, "Content: a picture of the plan."),
    B + "own_gear.py": row("Previews of an own lifting item (icon_pixels_float)", "icon/picture", "no", OUT_, "Pictures of content."),
    B + "workshop_crane.py": row("Workshop crane picture (image pixels)", "icon/picture", "no", OUT_, "Content."),
    # --- task 0549a, 12 Dec 2026: files main brought at the merge for the claim ---------------------------------------
    B + "ops_maker_terrain.py": row("The terrain brush's ring on the 3D view: a black 0.6 line 4 px wide under the ground kind's "
        "colour 2 px (l.~470-475)", "on the 3D view", "no", FINE,
        "Already carries its own dark under-line, as palette().under gives P2's lines: readable on a light 3D view too."),
    B + "maker_terrain_overlay.py": row("Task 0732: the terrain stroke not yet written on a big model – a see-through skin in the "
        "brush's colour, or the ground kinds' own colours for paint", "on the 3D view", "no", FINE,
        "Lies on the ground, not on the theme's grey; the brush colours are the ring's, the ground kinds' are content."),
    B + "ops_maker_scatter.py": row("Task 0628c: the Plants brush's ring on the 3D view (black under-line, the layer's colour "
        "over it) and each layer's dots on the Map (a black dot under a dot of the layer's kind colour)", "on the 3D view",
        "no", FINE, "Carries its own dark under-line / dot like the terrain brush's ring: readable on a light 3D view too; "
        "the kind colours are content."),
    B + "maker_map.py": row("The terrain's Map view: hill shading, contour lines and the slots' colours as a texture over "
        "the terrain (RGBA picture)", "icon/picture", "no", OUT_, "Content: a picture of the ground."),
    B + "screens.py": row("Screens: a video's frames as picture pixels, the screen materials' Solid-view colours",
        "icon/picture", "no", OUT_, "Content and render looks."),
    B + "ops_screen_video.py": row("Screens on the web 3D page: the first frame's still as a picture for the bake, the "
        "dark glass of a screen that is off", "icon/picture", "no", OUT_, "Web 3D page (content)."),
    B + "ui_maker_outdoor.py": row("Outdoor tab: a ground kind's swatch as a button icon (its own colour) + alert",
        "icon/picture", "no", FINE, "The swatch is the ground kind's own colour (content); the rest is the theme."),
    # --- task 0631c, 15 Dec 2026 -------------------------------------------------------------------------------------
    B + "ops_maker_water.py": row("Water tools' clicks on the 3D view: a black 0.6 line 5 px wide under the body's blue 2.5 px, "
        "white dots under blue ones (l.~378-396)", "on the 3D view", "no", FINE,
        "Carries its own dark under-line, as the terrain brush's ring: readable on a light 3D view too."),
    # --- task 0630b, 21 Dec 2026 --------------------------------------------------------------------------------------
    B + "maker_site_view.py": row("A building taken hold of in the 3D view: outline, light form, ring + arrows blue (red where it "
        "cannot stand, orange catch line), each over a dark under-line; the distance beside the mouse white with a dark shadow",
        "on the 3D view", "no", FINE, "Every line carries its own dark under-line: readable on a light 3D view too."),
    B + "ops_maker_site.py": row("Tools' clicks on the 3D view (Draw yard's corners, the new building's form): drawn by "
        "maker_site_view / ops_maker_water's own colours", "on the 3D view", "no", FINE, "As ops_maker_water.py."),
    # --- task 0863c, 24 Dec 2026 --------------------------------------------------------------------------------------
    B + "place_far.py": row("The far land's colour picture (land cover or photo, put on its ground) and its plain colours in the solid "
        "3D view: a landscape in the model, no text or icon on it", "in the 3D view", "no", FINE, "Task 0863d."),
    B + "place_map_view.py": row("Map controls and outline", "on the map", "yes", ASKS,
        "The theme palette supplies control colours. A white border separates the accent line from the map."),
    B + "ops_real_place.py": row("Real place's check picture over the 3D view: a paper-light map of its own (core/place_picture.py), "
        "the square's green line and white handles, dark words with a light shadow", "on the 3D view", "no", FINE,
        "The map fills the view behind the lines, so the theme's ground is never under them."),
    B + "ui_real_place.py": row("Refusals in the theme's alert red; the map's colours as swatches", "panel", "yes", FINE,
        "The theme's own colour."),
    # --- task 0629c, 22 Dec 2026 --------------------------------------------------------------------------------------
    B + "maker_roads_view.py": row("A road's points in the 3D view: middle line and light form blue (red where it cannot be), "
        "points blue / yellow (pinned) / orange (under the mouse), each over a dark one", "on the 3D view", "no", FINE,
        "Every line and point carries its own dark under-line: readable on a light 3D view too."),
    B + "maker_falls_view.py": row("The marks where a river drops: blue (the picked one orange, its height white with a dark "
        "shadow), each over a dark edge; maker_site_view's own colours", "on the 3D view", "no", FINE,
        "Task 0850b: every mark carries its own dark edge: readable on a light 3D view too."),
    B + "maker_roads.py": row("The lines, cycle paths, setts, verges of roads and junctions (materials' colours)", "n/a", "no", OUT_,
        "Task 0629d: render content."),
    K + "road_look.py": row("Road signs, bollards, lamps and flower beds of a junction (their colours in the render)", "n/a", "no",
        OUT_, "Task 0629d: render content."),
    B + "ops_maker_roads.py": row("The roads on the Map picture: a colour per kind of road, dark edges", "on the 3D view",
        "no", FINE, "A map's legend colours over the map's own picture (content)."),
    B + "ui_maker_site.py": row("The problem row in the theme's alert red", "panel", "yes", FINE, "The theme's own colour."),
    B + "maker_car_park.py": row("Car parks: ground, lines, concrete, cars (materials' colours)", "n/a", "no", OUT_, "Task 0895c: render content."),
    B + "ops_maker_falls.py": row("Make a drop's dot on the river: drawn by ops_maker_water's own colours; its .pixels() is a "
        "distance, no picture", "on the 3D view", "no", FINE, "As ops_maker_water.py."),
    B + "ops_maker_car_park.py": row("Clicks on the 3D view (an outline, a surface): drawn by ops_maker_water's own colours; its .pixels() is a "
        "distance, no picture", "on the 3D view", "no", FINE, "As ops_maker_water.py."),
    # --- task 0904c, 30 Dec 2026 --------------------------------------------------------------------------------------
    B + "maker_rails_view.py": row("A track taken hold of in the 3D view: its line blue (red where it does not fit), points blue / yellow (picked) / "
        "orange (under the mouse), each over a dark one; the bend's radius and the problem's words white with a dark shadow", "on the 3D view", "no", FINE,
        "Every line, point and word carries its own dark under-line or shadow: readable on a light 3D view too."),
    B + "ops_maker_rails.py": row("The light form while drawing (blue, red); the tracks on the Map picture", "on the 3D view", "no", FINE, "As maker_rails_view.py."),
    B + "ui_maker_rails.py": row("The problem row in the theme's alert red", "panel", "yes", FINE, "The theme's own colour."),
    B + "ui_rail_works.py": row("The problem row of a bridge or tunnel in the theme's alert red", "panel", "yes", FINE, "The theme's own colour."),   # task 0904g
    B + "ui_maker_car_park.py": row("The problem row in the theme's alert red", "panel", "yes", FINE, "The theme's own colour."),
}

# Files that only use Blender's theme (red alert / grey inactive text): one row for all of them.
ALERT_ONLY = [B + n for n in (
    "assets_install form_window gpu_choice keys ops_locations ops_material_picker ops_rule_sets prefs project_name setup_crane "
    "ui_assets ui_callouts ui_clash ui_coolant ui_decals ui_flex ui_gcode ui_house ui_lead_motions ui_lesson ui_lifting_make "
    "ui_locations ui_loops ui_machining ui_material_picker ui_measure ui_motion ui_paths ui_people ui_spool ui_tracks ui_track_ride ui_transporter ui_vehicle_supports ui_ship_moves ui_platforms ui_vehicle_combos ui_vehicle_rig ui_video "
    "ui_drive ui_rail_drive ui_waycover ui_welds updates ui_lifting_multi ui_maker_workshop ui_maker_mezz ui_own_gear ui_screens ui_maker_water ui_maker_roads "
    "steps/cylinder steps/mechanism ops_screen_steps ui_swashplate "
    "ops_lay_window ui_lay_window").split()]   # task 0585g: their step boxes moved out of ui_motion
ALERT_ONLY = [p if p.endswith(".py") else p + ".py" for p in ALERT_ONLY]
GROUPS = {
    "alert-only files (layout.alert / alert=True)": (ALERT_ONLY, row(
        "Only `alert = True` / `ui.wrap(alert=True)` and the grey `active = False` hint: Blender draws them from the theme",
        "theme accent only", "no", FINE,
        "The theme's alert red/pink is chosen per preset (Blender Light has its own). No colour of ours. gpu_choice.py also reads the card's name through `gpu.platform` (not drawing).")),
}

# Content colours of models, materials, renders, videos, the web 3D page and documents: out of scope for the theme,
# but check that nothing of the mode leaks in (a light theme must not change a render, a video, a web page or a picture).
OUT_OF_SCOPE = [
    ("fresing_render/core/shot_rules.py", "backgrounds of proposed pictures (hex)"),
    ("fresing_render/core/ral.py", "RAL table (216 hex): paint colours of renders"),
    ("fresing_render/update_window.py", "task 0662: the update's own window – its own program while Blender is closed "
     "(no theme to read); Fresing's brand colours on its own dark ground, as the app icon"),
    ("fresing_render/core/flex_kinds.py", "hose / cable looks (22 hex): render colours"),
    ("fresing_render/core/rail_wire_parts.py", "paint, zinc and plates of the masts (linear): render colours"),      # task 0904f2
    ("fresing_render/core/rail_side_parts.py", "paint of signals, cabinets, fences and platforms (linear): render colours"),
    ("fresing_render/core/lamps.py", "the colours of vehicles' and ships' lamps (linear): render colours"),
    ("fresing_render/core/vehicles/paint.py", "vehicles' paint and number plates: render colours"),
    ("fresing_render/core/vehicles/looks/cab_materials.py", "cab upholstery and trim: render colours"),
    ("fresing_render/blender/ship_water.py", "first wet frame per deck plate, stored as a data texture for the ship's paint"),
    ("fresing_render/blender/water_contact.py", "sea height and wet film stored in a data texture for the hull shader"),
    ("fresing_render/blender/water_look.py", "water colour and depth fields for renders"),
    ("fresing_render/blender/vehicles.py", "the pictures of a vehicle's far shape and of the plates' letters: render pictures"),
    ("fresing_render/core/building_pieces/*.py", "drawn buildings' look words as colours (hex): render colours"),
    ("fresing_render/blender/buildings.py", "drawn buildings' cloth, leaves and panels (hex): render colours"),
    ("fresing_render/core/workshop_looks.py", "the workshop maker's looks (hex): render colours"),
    ("fresing_render/core/building_looks.py", "the looks of houses (hex): render colours"),
    ("fresing_render/core/real_parts.py", "mapped facade and roof finishes in renders"),
    ("fresing_render/core/building_kinds_worship.py", "metalwork and planting at places of worship in renders"),
    ("fresing_render/core/workshop_sets.py", "the workshop maker's sets of looks (hex): render colours"),
    ("fresing_render/core/garden_things/base.py", "garden objects' shared material palette"),
    ("fresing_render/core/garden_things/bikes.py", "bicycle parts and accessories in renders"),
    ("fresing_render/core/garden_things/buildings.py", "brick, roof and timber colours of garden buildings"),
    ("fresing_render/core/garden_things/children.py", "toys, nets and play equipment in renders"),
    ("fresing_render/core/garden_things/living.py", "garden furniture, fabrics and tableware in renders"),
    ("fresing_render/core/garden_things/mess.py", "bin bodies and lids by country and other garden objects"),
    ("fresing_render/core/garden_things/work.py", "washing, tools and garden equipment in renders"),
    ("fresing_render/core/yard_things/base.py", "quay and yard objects' shared material palette"),
    ("fresing_render/core/yard_things/looks.py", "paint, metal and masonry colours on yard objects"),
    ("fresing_render/blender/yard_looks.py", "rust, dust and faded paint in rendered yard materials"),
    ("fresing_render/core/screens.py", "the standby picture's colours (linear): a picture shown on a screen in a render"),
    ("fresing_render/core/cad_materials.py", "CAD material colours"),
    ("fresing_render/core/colour_words.py", "colour words -> hex for sorting rules"),
    ("fresing_render/core/helper_tools.py", "an example hex colour in the helper's set_look description (task 0774)"),
    ("fresing_render/core/import_options.py", "CAD metal colours (Inventor / Fusion) for the importer"),
    ("fresing_render/core/material_files.py", "material file defaults"),
    ("fresing_render/core/part_types_data.py", "part-library default colours"),
    ("fresing_render/core/section.py", "section-cap colour (red) in renders"),
    ("fresing_render/core/start.py", "TEXT_SIZES false hit: not a colour"),
    ("fresing_render/core/template.py", "app template default colour string"),
    ("fresing_render/core/look_adjust.py", "dirt colour of a look"),
    ("fresing_render/core/underwater.py", "the water seen from inside (task 0841): absorption and haze colours of renders"),
    ("fresing_render/blender/ground_photo.py", "task 0632: a photo ground's mean colour (the solid view) and the made-up "
     "test texture's pictures: render colours"),
    ("fresing_render/core/house_snow.py", "snow colour of a house scene"),
    ("fresing_render/core/world_looks.py", "wall and roof colours of the houses of a real place (task 1021a), as words"),
    ("fresing_render/core/garden_things/*.py", "garden objects and their paints in renders"),
    ("fresing_render/core/land_things/*.py", "farm objects and seasonal plant colours in renders"),
    ("fresing_render/core/lifting_sheet.py", "lifting plan sheet colours: a document on white paper (GREEN, GREY, HEAD)"),
    ("fresing_render/core/lifting_multi_sheet.py", "multi-crane plan sheet colours: a document on white paper (the cranes' lines, the band, red above a limit)"),
    ("fresing_render/core/weather_thumbs.py", "weather preset thumbnail pictures (rendered)"),
    ("fresing_render/importer/step_meta.py", "STEP colour reader"),
    ("fresing_render/demo_model/*.py", "demo model parts' colours (ship, park, deck)"),
    ("fresing_render/blender/lifting_wrap.py", "the edge pads' material colour (a render look)"),
    ("fresing_render/blender/tour_sets/*.py", "test tour sets: paint colours of test projects, a check of the accent field"),
    ("fresing_render/pccheck/lines/*.py", "PC check lines: test content colours, picture checks, a check of the accent fields"),
    ("fresing_render/lifting_model/*.py", "built-in crane models' colours and the lifting picture's paper BACKGROUND (0.86,0.88,0.90)"),
]

TESTS = {   # tests/ + tools/: what compares pixels or theme fields  (file -> what it does, what a light theme changes)
    "tests/test_gear_nodes.py": "Checks that _theme() does not change node_backdrop: theme neutral.",
    "tools/ui_test_sling_table.py": "Counts clearly blue pixels of the gear canvas (a company sling's picture): the "
                                    "sling colour itself, the same on a light theme.",
    "tests/test_add_drag.py": "the rows' marks found in made-up panels, on a dark and a light ground: light-aware.",
    "tests/test_side_look.py": "look(ground) on dark, light (#EBEBEB) and mid grounds: already light-aware.",
    "tools/colour_inventory.py": "This checklist (its own patterns name every kind it looks for).",
    "tests/test_ui_colours.py": "The palette on Dark / Light / mid / light-3D-view grounds; Dark = today's numbers.",
    "tests/test_modes.py": "Task 0549b: the looks' tables, a switch both ways, the palette on each ground.",
    "tools/make_modes_table.py": "Task 0549b: writes Blender's Dark / Light theme values into core/modes_themes.py.",
    "tools/ui_test_look.py": "REAL APP (task 0549b): switches the look from the menu and the tab, reads theme fields back.",
    "tools/side_look_shots.py": "Pictures and timings of the side-panel look: theme neutral.",
    "tools/ui_test_anim_bars.py": "REAL APP: mean pixel < 65 = 'the time line's own grey' (l.462): assumes Dark.",
    "tools/ui_test_joint_arrows.py": "REAL APP: the label's own dark box counts as dark (l.303, 382): fine.",
    "tools/ui_test_soil.py": "REAL APP (task 0861b): reads the live ground's own pictures back (heights, no colours): theme neutral.",
    "tools/ui_test_part_show.py": "REAL APP: the Rest-faded sheet found from median pixels: relative, fine.",
    "tools/ui_test_side_look.py": "REAL APP: wcol_box.outline vs side_look.current().frame: theme driven.",
    "tools/ui_test_xviews.py": "REAL APP: pixels moved towards the highlight, flat shading: relative.",
    "tools/ui_test_lift_drawing.py": "REAL APP: the exclusion zone's red counted with the drawing on vs off: relative.",
    "tests/test_highlight.py": "Fake side panel pixels with GROUND (48,48,48) and TEXT (230,230,230) (l.19-22) for the marker finder; "
                               "pure numpy. Needs a second light GROUND/TEXT run once the finder is theme-aware.",
    "tests/test_colours.py": "Contrast of every shade against fixed C.PANEL / C.ROW_DARK (l.19-21, 38-39) and the marker-nudge rules (C.MARKERS). "
                             "A ground-aware shades() needs the same tests per ground.",
    "tests/test_app_colour.py": "App colour -> theme field table (FIELDS), `shades` contrast; no pixels. Changes with the light accent fields.",
    "tests/test_stress.py": "Only checks that orbit_child.py's source contains read_color and POST_PIXEL (l.307): not theme dependent.",
    "tools/ui_test_colours.py": "REAL APP: theme_colour() of 21 accent fields (l.172); picks a colour, screenshots the side panel (import -window), counts "
                                "pixels of the button shade (`count`, TOL) and finds markers with highlight.find_marks (l.246). Assumes the accent fill, "
                                "the dark panel and the 3D view's dark background (l.410 'away from the background').",
    "tools/ui_test_highlight.py": "REAL APP: lesson-highlight looks judged by the side panel's pixels before/after (_S['shot']) and WCAG luminance "
                                  "`lum` of areas (l.162-297): 'dimmed' = darker than before: assumes a dark panel gets darker, a light one needs 'changed' not 'darker'.",
    "tools/ui_test_first_setup.py": "REAL APP: reads theme wcol_tool.inner_sel (l.139) and finds the lowest blue (pressed-in) button by pixel colour on the set-up page (l.128).",
    "tools/ui_test_setup.py": "REAL APP: theme wcol_tool.inner_sel (l.179) compared with the pixels of the Set-up window's buttons.",
    "tools/ui_test_paths.py": "REAL APP: theme wcol_list_item.inner_sel (l.140) vs the picked row's pixels.",
    "tools/ui_test_spool.py": "REAL APP: theme wcol_list_item.inner_sel (l.143) vs the picked row's pixels.",
    "tools/ui_test_lead_strip.py": "REAL APP: a picked bar is drawn in the app colour's base (the strip's probe, read from colours.shades): theme neutral.",
    "tools/ui_test_lay_window.py": "REAL APP: finds a button of the Lay line window by drawing it red (ui_lay_window.MARK) and comparing the page with and without it (task 0532e): theme neutral.",
    "tools/ui_test_screens_window.py": "REAL APP: finds a button of the Screens window's When by drawing it red (ops_screen_steps.MARK) and comparing the page with and without it (task 0579d): theme neutral.",
    "tools/ui_test_lead_first.py": "REAL APP: finds each + button by greying it and comparing screenshots (task 0695): theme neutral.",
    "tools/ui_test_find_joints.py": "REAL APP: counts green arrow pixels over the model (task 0754), with the dark and with the light theme.",
    "tools/ui_test_lead_plus.py": "REAL APP: finds the + button by greying it and comparing screenshots (task 0786): theme neutral.",
    "tools/ui_test_maker_stands.py": "REAL APP: finds the big Add crane button by the theme's own accent colour, read from the theme (task 0626b): theme neutral.",
    "tools/ui_test_small_cranes.py": "REAL APP: finds the big Add crane button by the theme's own accent colour, read from the theme (task 0831b): theme neutral.",
    "tools/ui_test_maker_cranes.py": "REAL APP: finds the big Add crane button by the theme's own accent colour, read from the theme (task 0623d): theme neutral.",
    "tools/ui_test_lead_motions.py": "REAL APP: finds the top bar's Lead motions button by drawing the bar with and without it and comparing pixels (l.121-147): theme neutral.",
    "tools/ui_test_measure.py": "REAL APP: same trick for the Measure drop-down (l.133-146): theme neutral.",
    "tools/ui_test_lesson.py": "REAL APP: screenshot difference (convert -compose difference, l.197) to find the Learn window; theme neutral.",
    "tools/ui_test_quiet.py": "REAL APP: counts GREEN pixels at the top bar's left (l.88-93, 767-772) to prove the Fr mark is drawn / not drawn, and analyses the 3D "
                              "header strip's pixels (l.136-146). The mark is the reversed (near-white) picture with green: still green, but the check "
                              "threshold (g > r + 0.12) must be re-tried with the dark mark on a light bar.",
    "tools/ui_test_callouts.py": "REAL APP: crops the side panel to a picture (convert, l.80) and makes test pictures for label cards (pixels foreach_set, l.96-116): theme neutral except the crop.",
    "tools/ui_test_switch.py": "REAL APP: reads the top bar's pixels to find the Blender / Fresing switch and its filled half (task 0647): compares pictures of the same theme; a light top bar needs its thresholds re-tried.",
    "tools/guide_screens.py": "Makes the user guide's side-panel pictures (dark theme) with `import -window`: a light theme means new pictures (or a picture set per theme).",
}


# ---------------------------------------------------------------------------------------------------------------
# 3. THE REPORT
# ---------------------------------------------------------------------------------------------------------------
def _out_reason(path):
    for pat, why in OUT_OF_SCOPE:
        if fnmatch.fnmatch(path, pat):
            return why
    return None


# tests / tools that read the pixels of a RENDER or a picture file (not the app's window): out of scope
RENDER_TOOLS = ("tools/assets_check.py", "tools/fit_page_tone.py", "tools/measure_page_light.py",
                "tools/ui_test_surroundings.py", "tools/ui_test_video.py")
TESTS_OUT: list = []


def _test_out(path, cats):
    return set(cats) <= {"reads pixels", "app colour shades / contrast"} and (path.startswith("tests/") or path in RENDER_TOOLS)


def _group_of(path):
    for title, (files, rec) in GROUPS.items():
        if path in files:
            return title
    return None


def build():
    app, tst = scan(APP_DIRS, SCAN), scan(("tests", "tools"), TEST_SCAN)
    rows, unclassified, covered = [], [], set()
    for path in sorted(app):
        cats = ", ".join(sorted(app[path]))
        if path in PLACES:
            covered.add(path)
        elif _group_of(path) or _out_reason(path):
            covered.add(path)
        else:
            unclassified.append((path, cats))
    for path in sorted(PLACES):
        r = PLACES[path]
        rows.append((path, r["what"], r["ground"], r["assumes_dark"], r["fix"], r["note"]))
    for title, (files, r) in GROUPS.items():
        hit = [f for f in files if f in app]
        rows.append((f"{title}: {len(hit)} files", r["what"], r["ground"], r["assumes_dark"], r["fix"],
                     r["note"] + " Files: " + ", ".join(os.path.basename(f) for f in hit)))
    outs = sorted(p for p in app if _out_reason(p) and p not in PLACES)
    out_note = "; ".join(f"{p.replace('fresing_render/', '')} ({_out_reason(p)})" for p in outs)
    rows.append((f"out-of-scope content colours: {len(outs)} files", "Colours of models, materials, renders, videos, documents and the web 3D page",
                 "n/a", "no", OUT_, "Renders, videos and the web 3D page keep the brand look - check nothing of the mode leaks in. " + out_note))
    stale = [p for p in PLACES if p not in app]
    stale += [f for _t, (files, _r) in GROUPS.items() for f in files if f not in app]
    untested = [(p, ", ".join(sorted(tst[p]))) for p in sorted(tst) if p not in TESTS and not _test_out(p, tst[p])]
    out_tests = sorted(p for p in tst if p not in TESTS and _test_out(p, tst[p]))
    TESTS_OUT.extend(out_tests)
    stale_t = [p for p in TESTS if p not in tst]
    return rows, unclassified, stale, untested, stale_t, app


def asks_problems() -> list:
    """Rows marked ASKS whose file never names ui_colours (a row may only say so when it is true)."""
    out = []
    for path, r in PLACES.items():
        if r["fix"] != ASKS or not os.path.isfile(os.path.join(ROOT, path)):
            continue
        with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
            if "ui_colours" not in fh.read() and not path.endswith("ui_colours.py"):
                out.append(path)
    return out


def to_do() -> list:
    """Rows that still need their fix (the strict check: empty once every piece of 0549a is in)."""
    return sorted(p for p, r in PLACES.items() if r["fix"] in TO_DO_KINDS)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    strict = "--strict" in argv
    out_dir = argv[argv.index("--write") + 1] if "--write" in argv else None
    rows, unclassified, stale, untested, stale_t, app = build()
    head = ("file", "what it draws", "ground", "assumes dark?", "fix kind", "note")
    md = ["# Where Fresing picks its own colours (inventory)", "",
          "Made by `python3 tools/colour_inventory.py` (scan + hand-kept classification).", "",
          "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        md.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in r) + " |")
    counts = {}
    for r in rows:
        n = int(re.search(r": (\d+) files", r[0]).group(1)) if re.search(r": (\d+) files", r[0]) else 1
        counts[r[4]] = counts.get(r[4], 0) + n
    md += ["", "## Counts per fix kind (files)", ""] + [f"- {k}: {v}" for k, v in sorted(counts.items())]
    md += ["", "## Tests and tools that compare pixels or theme fields", ""]
    md += [f"- `{p}`: {w}" for p, w in TESTS.items()]
    md += ["", "## NOT CLASSIFIED (add a row to PLACES / GROUPS / OUT_OF_SCOPE)", ""]
    md += [f"- {p} ({c})" for p, c in unclassified] or ["- none"]
    md += ["", "## Tests / tools not classified (add to TESTS)", ""] + ([f"- {p} ({c})" for p, c in untested] or ["- none"])
    md += ["", "## Classified but no longer found by the scan", ""] + ([f"- {p}" for p in stale + stale_t] or ["- none"])
    bad_asks = asks_problems()
    md += ["", "## Marked 'asks ui_colours' but it does not", ""] + ([f"- {p}" for p in bad_asks] or ["- none"])
    md += ["", "## Still to fix (TO_DO)", ""] + ([f"- {p}" for p in to_do()] or ["- none"])
    text = "\n".join(md) + "\n"
    if out_dir:
        with open(os.path.join(out_dir, "inventory.md"), "w", encoding="utf-8") as fh:
            fh.write(text)
        with open(os.path.join(out_dir, "inventory.csv"), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(head)
            w.writerows(rows)
    print(text)
    bad = bool(unclassified or untested or stale or stale_t or bad_asks or (strict and to_do()))
    print("EXIT 1: see the lists above" if bad else "OK: everything classified")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
