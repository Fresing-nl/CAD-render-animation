# 0668 – area F + G: screens and asset libraries (0579a, 0579b1, 0579b, 0579c, 0579e, 0364, 0508, 0509, 0510, 0511)
Measured on: the 4-core web machine; bpy module (Blender 5.2.3 as a Python module). No real-app run (the corner drag's
Ctrl+Z is covered by `tools/ui_test_screen_shape.py`). Reviewed by a helper agent that did not write the code; the worker
wrote this file and ran `download_timer_on_load.py` again itself. Scripts here, each `~/venv/bin/python <script>`.
No later merge fixed any of these (`git log v0.2.522..main` on the files).

## 0509 Poly Haven; own texture folders as materials (0.2.433)
1. **W/C** `blender/libraries.py:619`: `download()` hands the end of every download (Poly Haven, ambientCG) to
   `bpy.app.timers.register(_run_done, …)` **without `persistent=True`**, so Blender drops the timer when another project
   is opened. A download that ends after the open stays "finishing" – `download()` refuses the item again for the rest of
   the session – and its `done` (which runs `asset_use.use(bpy.context, …)`) waits until the next download registers the
   timer, then **puts the old item into whatever project is open then**. Proven: `download_timer_on_load.py` → timer
   registered True; after `read_homefile` False; after the thread ends "finishing", done not called, 1 pending; the same
   item downloads again: False. Fix idea: `persistent=True` + stamp each pending call with the file (or a load
   generation) and drop its "use" when the project changed. Still on main: yes.
- Checked and fine: `allowed()` asks Blender's online access and the company switch before every request; files fetched
  to `<dest>.<pid>.part`, size + MD5 checked, then renamed; a failed / cancelled download writes no mark; only Poly
  Haven's three hosts; the COMPANY-USE row 10 file-and-line references are right. Licence checked at the source today:
  CC0.

## 0579a / b1 / b Screens: a video on a display (0.2.431, 0.2.498, 0.2.515)
2. **W** `blender/screens.py:481` `_movie_for`, `:672` `update_material`, `ops_screen_video.py:214` `repoint`: a video
   kept beside the project (over 100 MB) that is missing where the project opens – a client's PC, the "<project> screens"
   folder not sent – stays a movie Image with no file, and Cycles draws the screen **pink**. The travel check names the
   missing video before sending, but the project shows bright pink in every render. Proven: `missing_beside_video.py`
   → video there: centre pixel rgb [0.2, 0.26, 0.33]; missing: [0.89, 0.66, 0.89]; `movie.has_data` False. Fix idea: a
   movie whose file is missing is taken off the Video node at load / render_init (standby glass), and the row says
   "video missing". Still on main: yes.
3. **W** `screens.py:1190` `_keep_up`, `:1106` `write_keys`: a screen's keys live on its own material and objects (shared
   by every scene that shows the part), but the "keys written for" stamp is per scene. A second scene with another frame
   rate gets the stamp without its keys, so the video plays at the wrong speed there. Proven: `two_scenes_fps.py` →
   25 fps scene: wanted [0, 50, 100], keyed [0, 50, 100]; 50 fps scene: wanted [0, 25, 50], keyed [0, 50, 100] (twice
   too fast). Fix idea: the stamp on the material, and `on_render` writes the keys for the scene rendered. Still on main:
   yes.
4. **K/W** (suspected, reading) `screens.py:196` `FRScreenSettings.placing`, `ops_screens.py:121`: "Add screen…"'s on/off
   is a saved scene property set while the modal passes keys through – a Ctrl+S while placing saves it on, and the
   reopened project's first Add screen only switches it off. Same pattern as `FRDecalSettings.placing`. Fix idea: a
   window-manager property, or cleared in `load_post`.
- Checked and fine: the carrier inside the project is written atomically to the cache and found again on another PC;
  beside videos travel with Save As / Save Copy and a renamed folder; the queue's copies keep a full path; `fields.json`
  in step (`tests/test_compat_fields.py`: 17 passed); the Screens window greyed in the Client view, its three allowed
  operators change nothing; add / turn / remove carry UNDO; adding a screen is about one pass over the file.

## 0579c Shape a screen: drag its corners (0.2.521)
5. **S** `ops_screen_shape.py:454` `modal`, `:217` `_draw_pixel` → `screens.py:294` `find` → `:249` `users`: every mouse
   event of the running Shape and every redraw of every 3D view look the screen up with `find(key)`, which for a screen
   on every copy walks every object of the file. Proven: `perf_find.py` → 0.0 ms with 8 objects, **22.7 ms with 25,008**
   – about 45 ms per mouse move from the lookups alone, on top of the 59 ms preview step 0579c measured. Fix idea: keep
   the owner's name in the modal and look it up by name. Still on main: yes.
6. **C** (suspected) `ops_screen_shape.py:344`: no `cancel()` – when Blender ends the modal itself (another project
   opened), `stop_drawing()` never runs; the POST_PIXEL handler stays for the session doing a full `find()` per redraw.
   Fix idea: `cancel()` calls `_end`.
- Checked and fine: Ctrl+Z swallowed while a handle is held, one undo step per finished drag and per F (0565's rule);
  only the screen's own objects move; Esc puts the drag back.

## 0579e Ready-made screens (0.2.520)
- Checked and fine: size / turn / remove have UNDO and no `fr_client_view`; `tests/test_screen_models.py` covers a big
  file and save / reopen.

## 0508 One Assets window (0.2.425)
7. **W/S** `blender/ui_asset_picker.py:165` `_grid` + `:72` `picture_icon`, `lib_polyhaven.py:228`, `lib_ambientcg.py:242`
   `picture`: the grid draws every item of the filtered list (no paging) and each tile asks its source for its picture,
   which queues a thumbnail download – one draw of the 360° photos tab (Source "All") queues every Poly Haven /
   ambientCG item's thumbnail, not "only of the tiles shown" as `docs/COMPANY-USE.md` rows 10 and 11 say (ambientCG's row
   promises to be gentle with a one-person server). Proven: `grid_thumbs.py` (stand-in layout, nothing fetched) → 800
   items: **800 thumbnails queued by one draw**, 5,604 layout calls. Fix idea: page the grid (~60 tiles + "More…"),
   pictures of the drawn page only – or correct COMPANY-USE. Still on main: yes.
- Checked and fine: the search runs over cached lists; colours through the theme; prop pictures have no light fringe
  (`icon_premul.py`: 0 of 1,781 / 1,056 soft-edge pixels too bright); a 360° photo, appended props / environments and
  library materials are packed into the project (never linked); "Use" is one undo step.

## 0364 A 3D web page never carries a full-size pack file (0.2.407)
8. **S** (small) `blender/web3d_env.py:318` `caps_line` (drawn by `ui_web3d.py:185` at every redraw of the Web 3D
   panel and its output window): at Texture size 2048 it walks every object's material slots. Proven: `perf_caps_line.py`
   → 25,000 objects: 1.2 ms at 1024, **21.2 ms per redraw at 2048**. Fix idea: from `bpy.data.materials` once per file
   state (`panel_cache`). Still on main: yes.
- Checked and fine: sky photo, baked looks, decals and own-baked parts are capped when they are pack items; nothing else.

## 0511 Blendkit: Get… / Open (0.2.437)
9. **S** `blender/lib_blendkit.py:137` `read_meta`: to read a download's licence it links the file into the OPEN project
   and removes the library again, one file per timer step while the window lists Blendkit. Proven:
   `perf_blendkit_meta.py` → empty project 4–6 ms per file; **25,000 objects 1.33–1.59 s per file** (the window stutters
   once per unread download; cached afterwards). Fix idea: read the metadata in a helper Blender (`--factory-startup`,
   as the clash helpers do). Still on main: yes.
10. **M** `core/functions/scene.py:209` (`scene.blendkit`) and `:202` (`scene.ambientcg`): no tour stop (0510's own
    report says so). Fix idea: stops with stand-in answers (recorded ambientCG files, a made-up Blendkit folder).
- Checked and fine: no request goes to Blendkit (Get… opens the browser); Open refused in the Client view.

## 0510 ambientCG (0.2.522)
11. **K** `lib_ambientcg.py:410` `fresing.ambientcg_resolution`, `lib_polyhaven.py:383` `fresing.polyhaven_resolution`,
    `ambientcg_credit`: they only set the download size / copy to the clipboard but have no `fr_client_view`, while
    "Use 360° photo" is allowed there – a client can use a photo but not pick its size. Fix idea: `fr_client_view` +
    the frozen list in `tests/test_client_view_frozen.py`.
- Checked and fine: one request at a time with back-off; the zip size-checked, unpacked, deleted; the mark written
  last; COMPANY-USE row 11 references right; licence checked at the source today: CC0 1.0 (previews too). Not checked:
  ambientCG's request-rate terms. **X** not testable: Windows path lengths of the download folders, non-ASCII video
  names under Windows' ffmpeg.

## Summary
- W 4 (+1 K/W suspected), C 1 suspected, S 4, M 1, K 1, X 1. Proven by a script: 1, 2, 3, 5, 7, 8, 9, 10.
- Worst: 1 (a download ending after another project is opened is used later in the wrong project); 2 (a missing
  beside-video renders pink on a client's PC); 7 (one draw queues every thumbnail of a source, against COMPANY-USE).
- Files: screens – `blender/screens.py`, `ops_screen_video.py`, `ops_screen_shape.py`, `ops_screens.py` (2–6); assets –
  `blender/libraries.py` (1), `ui_asset_picker.py` + `lib_polyhaven.py` + `lib_ambientcg.py` + `docs/COMPANY-USE.md`
  (+ `fresing_render/licenses/` copy) (7), `lib_blendkit.py` (9), `tests/test_client_view_frozen.py` (11); web 3D –
  `web3d_env.py` / `ui_web3d.py` (8); tour – `blender/tour_sets/<new>.py`, `core/functions/scene.py` (10).
