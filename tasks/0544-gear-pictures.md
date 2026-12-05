# 0544 – Lifting G2p: the gear pictures – the app draws a picture of every piece of gear

**Who:** worker · **Status:** open – can start (waits for nothing; runs beside 0545) · **Branch:** `task/0544-gear-pictures`
**Started by:** lead, 6 Dec 2026 (study 0503 picked 5 Dec 17:17 – all ★ + notes a–c) · **Model:** Opus · effort Medium
**Area:** new `fresing_render/core/lifting_pictures.py` (no Blender: which settings change a picture – `key_of(kind,
node)` –, the camera / light set-up per kind, the picture sizes), new `fresing_render/blender/gear_pictures.py` (the
off-screen drawing, `bpy.utils.previews`, GPU textures, the PNG cache, your own items), **`core/lifting_shapes.py` – add
only** (the shapes G1 does not have yet), new `tests/test_gear_pictures.py`, `tests/test_lifting_shapes.py` (add),
`__init__.py` module line (add).
**Not:** the canvas, its nodes and the gear strip (0545); the window, the cards and the load view (0546); the set's
format (`core/lifting_set.py` – 0545); the Fresing 400 or a model of its size class; a maker's catalogue picture or
product photo (pictures are drawn from the app's own shapes only); `prefs.py` / `ui_settings.py` (the Colours chain).

## Owner's picks (study 0503, 5 Dec 2026 17:17)

`0503 pick: 1 compact · 2 click-strip · 3 app · 4 fold` **+ his notes:**
- **(a)** "the menu to select the lifting gear in preview is not large enough" → the gear strip gets **bigger pictures**
  and its own width (0545 builds the strip; **this task makes pictures big enough for it**). The nodes stay compact.
- **(b)** "not a fan of all the colours for the nodes" → one calm node look, colour only where it means something
  (0545). For you: the pictures themselves stay plain metal / steel greys; the round sling keeps its WLL colour (EN
  1492-2 – it means something), nothing else gets a colour of its own.
- **(c)** lifting points picked in the window's small 3D preview (0546).
- **Pick 3 = "app":** the app draws the pictures on the user's PC the first time and keeps them in a cache – one way for
  the built-in gear and for the user's own items.

## Read first

- CLAUDE.md sections 2, 3 (the `core/` / `blender/` split), 6, 8
- `tasks/0503-study-gear-nodes-top-down.md` – the report, step 4 "the pictures" above all; the prototype on `main`:
  **`tasks/0503/pictures.py`** (start from it), `make_own_frame.py` (the invented spreader frame), and the pictures
  `tasks/0503_page/img/i_pictures_*` (what the study made, dark / light, 100 % / 200 %)
- G1 (0479, 0.2.342): `core/lifting_shapes.py` (the shapes made from numbers), `core/lifting_set.py` (`KINDS`,
  `TITLES`, a node's settings), `core/lifting_gear.py` (`list_catalogue`, `find_in_catalogue`, user items),
  `core/lifting_library.py` (a 1.1 item and where its model lives), `tasks/0479-lifting-g1-gear-core.md`
- Pictures already in the app: `blender/about.py` (`bpy.utils.previews` + `template_icon`), `blender/make_icons.py`

## Do

1. **The shapes G1 has no shape for yet** (the study drew stand-ins from `tube` / `box` / `cyl`): crane hook block, fixed
   point (beam + padeye), in-line swivel, wire rope leg with thimble eyes, round sling, spreader beam with padeyes (2 / 4
   / any count of eyes), welded padeye, a group (a quad set with short legs). Add them to `core/lifting_shapes.py` **as
   real shapes from numbers** (sizes from the item's WLL like G1's others) – G3 will show them in 3D too. Fix what the
   study saw: the hoist's hand chain too thin at 34 px; the hook block too small beside its hook.
2. **`key_of(kind, node)`** – the settings that change a picture: shackle bow / D, hook clevis / eye, hoist chain /
   lever, spreader eyes 2 / 4 / n, round sling colour by WLL (violet 1 t, green 2 t, yellow 3 t, grey 4 t, red 5 t …,
   EN 1492-2 – check the colour table at its source and quote it), lift point padeye / eye bolt / swivel point. Same
   key → same picture (one picture per key, not per node).
3. **Drawing:** the study's way – flat-shaded, two lights, `gpu.GPUOffScreen` with 4 × 4 samples, a dark rim so it
   reads on Blender's light theme too, transparent background. **Sizes:** a 128 px source for the node (shown at
   ~34 px at 100 %, 68 px at 200 %) **and a 256 px source for the gear strip** (note a: 0545 shows the strip's pictures
   at ~72–96 px at 100 %, double at 200 %) – check both are sharp at 100 % and 200 % UI scale.
4. **Interface for 0545 / 0546** (write it in your report and keep it): `gear_pictures.texture(kind, node, size)` →
   a `gpu.types.GPUTexture` (the canvas draws it in its own layer), `gear_pictures.icon_id(kind, node, size)` → a
   previews icon id (for `template_icon` / `layout.label(icon_value=)`), `gear_pictures.ready(kind, node)`, and
   `gear_pictures.stand_in(...)` for a picture still being made. Nothing blocks the UI: a picture not made yet shows the
   stand-in and is made in the next timer step.
5. **Cache:** PNGs (~5 KB each) in the app's cache folder (find how the app names its cache folders – the STEP reader's
   cache, `web3d`, `heavy` – and use the same place), keyed by `key_of` + a shapes version number (raise it when a
   shape changes, so old pictures are made again); never inside the project; a folder that cannot be written → kept in
   memory only, one line in the System Console, no error for the user.
6. **Your own items** (owner 4 Dec: his own spreader frame from his STEP): a library item that has a model gets its
   picture from that model, keyed by the model file's content hash (a changed file → a new picture). Find how a 1.1
   item points at its model (`core/lifting_library.py`); read it the app's way (no OpenCascade inside Blender's main
   process if the app avoids it today – check `importer/runner.py`), in the background, the stand-in until it is ready.
   Measure it on the study's invented frame (`tasks/0503/make_own_frame.py`; target ~1 s).
7. **A group** (a saved set used as one node, 0478): its picture = the set drawn small (the study's "4-leg 10 mm").
8. **Measure** on the web machine: all built-in pictures at first open (study: 23 in 0.44 s), one own item, the cache
   hit. Put a contact sheet of every picture, dark + light, 100 % + 200 %, both sizes, in `tasks/img/0544_*` and look at
   it yourself first – name what looks wrong.

## Done when

- [ ] every kind and every look-changing setting has a picture at 128 and 256 px; the 8 new shapes in
      `core/lifting_shapes.py` with tests (triangle counts, sizes from WLL, closed / no NaN); the two study faults fixed
- [ ] `texture` / `icon_id` / `ready` / `stand_in` as above; nothing blocks the UI; the cache with its version number;
      your own item by content hash; a group's picture
- [ ] `tests/test_gear_pictures.py` (bpy module where it can: keys, cache hit / miss, a changed shapes version, an own
      item's hash, a folder that cannot be written); times in the report
- [ ] contact sheet in `tasks/img/0544_*`; no owner's OK needed before the claim (he judges the pictures in 0545's and
      0546's window pictures) – but name in the report what looks wrong
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
      ("nothing to see yet – the pictures show in the gear window (0546)")
- [ ] TASKS.md: this row done; the Lifting lane line updated (0546 starts when 0545 has merged too)

**Running beside it now (lead 6 Dec 01:0x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.378): **0515** `lock.py`, `props.py`, `quiet.py`, `queue.py`, `ui_motion.py`
- green, waiting for the claim: **0502** `prefs.py`, `ui_settings.py`, `joint_show.py`, `core/joint_arrows.py` ·
  **0523** `form_window.py`, `props.py` · **0514** `props.py`, `queue.py`, `video.py`, new `finish_view.py` · **0480c**
  `form_window.py`, `props.py` (waits for the owner's OK on its pictures)
- full runs: **0526**, **0527** (`lock.py`), **0528**, **0531** (`paths.py`, `kinds.py`, …), **0507** (`form_window.py`),
  **0536a** (new `core/units.py`; one-line `_mm()` changes in several files, `blender/lifting.py` among them)
- **0532a** (from 6 Dec 00:18): `flex.py`, `joints.py`, `tracks.py`, `spool.py`
- **None of them touches** `core/lifting_set.py`, `core/lifting_shapes.py`, `core/lifting_snap.py`,
  `core/lifting_library.py`, `blender/lifting_rig.py`, `ui_lifting.py`, `lifting_plan.py` or any `gear_*` file (6 Dec 01:0x).
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py` `TESTS` / `MIN_CHECKS` / `GROUPS`, `__init__.py` module lines, `props.py`
  additions, `lock.ALLOWED`, `blender/tour.py` new stops): add only; whoever merges second adds one more to the counts.
- **0544 / 0545 / 0546 (this lane):** 0544 and 0545 run beside each other – 0544 owns `core/lifting_shapes.py` (add only)
  and the picture files, 0545 owns `core/lifting_set.py` and the canvas files; 0546 starts after both have merged.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Owner's check:**

**Open points / follow-up tasks:**
