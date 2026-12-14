# 0668 – area B + C: the guide, the app's search, colours, Light mode, side panel (0537a–d, 0476a–c, 0481a, 0549a–b)
Measured on: the 4-core web machine; bpy module and the real app (Blender 5.2.3 under xvfb, 1920 × 1200, own settings
folder, model `test_loads.step`); no graphics card (software GL). Reviewed by a helper agent that did not write the code;
the worker wrote this file and ran `probe_go_there_saves.py` again itself. The worker's own guide checks (every function
found by the guide's search, titles too long for What's new) are in `../B_guide/FINDINGS.md`. Contrast = the WCAG ratio
of the text pixel against the commonest colour of a small crop (4.5:1 is the usual floor for small text).

## 0549a / 0549b Look: Dark · Fresing Light · Follow Windows (0.2.476, 0.2.513)
Each app window was opened in Fresing Light and photographed (`light_windows.py`, `light_windows2.py` → `*.log`,
`light_windows_stats.json`; the big pictures stayed in the scratch folder, a small one is here).
1. **W** `blender/gear_nodes.py:1774` (strip titles), `:1793` (strip labels): the **Lifting gear window's strip** takes its
   text colour from `_theme()` (l.1021–1028), which decides by the node editor's `node_backdrop` – still dark (#666666) in
   Fresing Light – but the strip is drawn on the toolbar ground, #C4C4C4 in Light. Labels "Crane hook", "Hoist hook",
   "Master link", "Quad set": #EBEBEB on #C4C4C4 = **1.46:1**; titles "Hooks and fixed points" ≤ 2.01:1. Proven:
   `light_windows2.py` (card "Hoist + 2 legs" put on), `gear_window_light_small.png`. `tools/colour_inventory.py:257` calls
   the file "node canvas + own dark boxes", so the strip's ground was never classified. Fix idea: the strip's text from
   the region's own ground (`ui_colours`). Still on main: yes.
2. **W** `core/modes_themes.py` / `core/modes.py:93–100` (FRESING_LIGHT): the node editor's header is #B3B3B3 but its
   `header_text` stays #EEEEEE = **1.81:1** – the gear canvas's message line ("Start from a card, or add a crane hook.",
   "'Hoist + 2 legs': now click the 2 holes …") and every node editor's header. Blender 5.2.3's own Light preset has
   this pair; the app's rule only darkens DARK texts (l.99). Suspected too: `header_text_hi` #FFFFFF on light headers in
   20 editors (2.10–2.85:1, `probe_light_table_contrast.py`). Fix idea: `tools/make_modes_table.py` also moves a light text
   on a light ground. Still on main: yes.
3. **K** `core/modes.py:96–100`: the same rule darkens dark texts whatever their ground – the Video editor's text goes from
   #747474 to #5A5A5A on its dark #353535: 2.62 → **1.78:1**. Fix idea: shift a text only when its own ground is light.
4. **K** Learn window (Fresing > Learn…): the grey description under each lesson is #424242 on #A2A2A2 = 3.94–4.00:1
   (side-panel hints 5.6–6.9:1). Fix idea: full text colour, or a lighter box in Light.
- Checked and fine in Fresing Light: the main window (top bar, 3D header, left panel, side panel with Make, tabs, step
  bars), Fresing Settings, an output window (Make › Picture), the Set-up window, the Assets window, Learn, My learning
  list, the Surroundings maker, the first-start Set-up – panel #C4C4C4 with black text, hints 5.6–6.9:1. The gear canvas
  stays dark (Blender Light's own node editor) and its nodes read fine; hover text has its own dark box; the Blender
  switch follows the theme. **The Look survives a restart** (`tools/ui_test_look.py` 22/22 here; it lives in the settings
  file, not the add-on preferences). Follow Windows on Linux = Dark. `colour_inventory.py`: all classified (see 1).
  Not looked at: the update window, the lead-motion strip, a lesson's highlight, What's next / What's new in Light.

## 0537c One search inside the app (0.2.428)
5. **W** `blender/usage.py:309–312`, from `search_window.go_there` (l.166–184) and Return on the first row (`first_action`
   l.208): for the 77 functions whose panel is a menu, "Go there" RUNS the button – and explanation rows run something
   else: `help.newer_project`, `help.save_in_use`, `help.project_names` → **`fresing.save`**; `help.blender_keys` → the F12
   render; `help.update_window` → **Update now**; `help.travel_check` → Save Copy. Proven: `probe_go_there_saves.py` → the
   saved project rewritten for all three rows, no message (full list: `list_menu_buttons.py`). Fix idea: Go there opens
   the menu (or offers only Guide) for a menu function. Still on main: yes.
6. **S** `blender/search_window.py:227–230` `_typed` → `ops_setup.redraw_all()`: every keystroke (and ↑ ↓) tags every area
   of every window – 1 main 3D-view redraw and 1 depsgraph update per key (`probe_search_redraws.py`); the update is
   1.1 ms at 25k objects, the 3D view's redraw on a big model was not measured on a graphics card (suspected cost).
   Fix idea: tag only the search window's own areas.
7. **K** `search_window.index()`: made at the first keystroke – 171 ms for "t", then 0.2–8.8 ms a key. Fix idea: make it
   when the window opens.
8. **K** `core/guide_search` (page and app): one letter ("e", "é", "x") gives 12 unrelated rows; the Dutch "kabel" finds
   no cable function (`probe_search.py`, `probe_search_accent.py`). Fix idea: no rows below 2 letters; Dutch / German
   words in `docs/SEARCH-WORDS.md`.
- Checked and fine: "Nothing found for …"; 300 characters 1 ms; typos "turntabel", "rendering a vidoe" found; worst
  8.1 ms a keystroke; Client view: 81 of 348 functions shown, Go there on a hidden one opens nothing, all 42 menu buttons
  it can run there are allowed, Show me refused.

## 0537b The guide's source in one file per chapter (0.2.516)
9. **K / T** `tests/test_user_guide.py:251`: 5 Scene's contents is one row under the "fits one screen" limit – one section
   added in a scratch clone gave 1033 px against 1032: the next task that adds a 5 Scene section fails
   `test_the_box_and_the_contents_in_a_browser` (`guide_carry_case.sh`). Fix idea: fold 5 Scene's contents in two
   groups, or raise the limit on purpose.
- Checked and fine: the split guide at v0.2.516 equals `docs/USER-GUIDE.md` of v0.2.515 byte for byte (771,922
  characters, 343 anchors, 231 headings); `tools/guide_carry.py` on a branch from v0.2.515 merged with v0.2.523 carried a
  chapter edit, a 4 Motion section edit and a README edit, placed a new section between its neighbours, deleted a
  removed one, and left a line both sides changed as a listed conflict.

## 0476a / b / c A clicked list row shows its parts (0.2.404, 0.2.416, 0.2.445)
10. **C** (light) `blender/part_show.py:147–160` `_valid`: the held parts are checked by the object count and only 3 of
    them (first, middle, last); a freed part in between with the count unchanged keeps the stale list – every redraw
    prints "StructRNA of type Object has been removed" and the highlight stops updating (`active()` raises it uncaught).
    Proven: `probe_part_show_stale.py`; the path in a session (a model update or undo that frees one part and makes
    another while a row is shown) is suspected. Fix idea: on ReferenceError take the parts again by name.
11. **S** (low) `part_show.py:335–341` `_sel_sig` at every draw of every 3D view: `len(context.selected_objects)` – 7.3 ms
    (worst 17.9) at 100k objects all selected, 0.06 ms with none (`probe_sel_sig.py`). Fix idea: a selection counter.
- Checked and fine: the depsgraph handler only sets a flag; lists resolved by names; cleared on load; the zoom icon on the
  active row only.

## 0481a A calmer side panel (0.2.440)
- Checked and fine (real app, `light_sidelook.py`): 1.2–1.6 ms per side-panel draw; markers found at 100 / 125 / 150 % in
  Dark and Fresing Light; bars right in Light. Note: after one exception the overlay is off for the session (by design).

## Summary
- W 3 (+1 suspected), C 1 (light), S 2, K 4, K/T 1.
- Worst: 1 (the gear strip's labels 1.46:1 in Fresing Light); 2 (node-editor header 1.81:1 – the gear canvas's message
  line); 5 (Search's "Go there" saves the project, renders or starts Update now on explanation rows).
- Files: `blender/gear_nodes.py` + `tools/colour_inventory.py` (1); `tools/make_modes_table.py` → `core/modes_themes.py`
  / `core/modes.py` (2, 3); Learn's text in `ops_learning.py` (4); `blender/search_window.py` + `blender/usage.py` (5–7);
  `core/guide_search.py` + `docs/SEARCH-WORDS.md` (8); `docs/guide/100-scene/` or `tests/test_user_guide.py` (9);
  `blender/part_show.py` (10, 11).
