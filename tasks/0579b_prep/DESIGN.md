# Prep 0579b – Screens S2: a screen on a face + the Screens window – design

**Prep session, 10 Dec 2026** (Claude Code on the web, Opus · High). Made from: study 0579 (report + the owner's 16
picks and the Screens window note), 0579a's core (`core/screens.py`, its "For 0579b"), study 0580 (the shared window),
study 0585 (how to cut a feature), and the code on `main` at `c69c58e1`.
**Prototype:** branch `prep/0579b-screens-s2` (never merged) – `blender/screens.py` (prototype), additions to
`core/screens.py` and `core/view_nav.py`, `tests/test_screens_prep.py` (6 tests, ~12 s). **Measurements:**
`measure.py` + `results/measure.json` here.

## In short

- **Everything S2 needs works in Blender 5.2.3, scripts off** (proved on the prep branch): a screen on the decal test
  panel plays, pauses and goes on (6 / 6 frames read back from Cycles renders by the video's frame code); the project
  is saved, the cache emptied, opened again – `load_post` writes the video out of its carrier (27–30 ms) and the screen
  plays the right frame again.
- **Three things the study had not found, now proved:**
  1. **One frame as a picture without a render:** a helper IMAGE texture with `image_user.frame_current = f + 1`,
     `evaluate()` → `Image.pixels` holds exactly frame f (5 / 5 exact, 17–48 ms at 720p). For the Screens window's
     picture, the 3D page's still and the PC check. (`Image.gl_load(frame=)` segfaults without a GPU; a compositor
     render works only with a `frame_set` first and replaces the user's Render Result.)
  2. **A video's frame rate:** `Image` has none; a MovieClip loaded for a moment gives fps, frames and size (18–20 ms).
  3. **"Make a lighter copy" by Blender itself:** the video editor in a scene of its own (strip scaled, Standard
     view, H.264, no sound): 300 frames 720p → 640 px in 1.6–1.9 s, every checked frame exact.
- **The 100 MB carrier is cheap** (web machine, cached disk): save 0.02–0.03 s, open 0.07 s, write-out 0.17 s, same
  bytes; memory +~100 MB per copy held. Every save and every backup writes it (that is pick 1's price).
- **Brightness without touching any material:** a scene property `fr_screen_light` (= the light class's strength) read
  by an Attribute node of type VIEW_LAYER – the pattern of the finishes' `fr_pixel_angle` – times the object's slider
  `fr_screen_bright`. Day 0.314 → night 0.156 mean picture on the same standby screen; off = dark glass (0.080, it still
  mirrors the studio).
- **The window** is a function window with only Close (`form_window.open(confirm=None)`), list on top, the picked
  screen below – the Exploded-views pattern; it makes **`blender/item_window.py`** (0580's W0) for both.
  **View** = new `core/view_nav.in_front(centre, normal, up, w, h, tan_x, tan_y, fill)` (tested on the prep branch).
- **Cut (study 0585):** P0 API → P1 screen on a face ∥ P2 Screens window ∥ P3 the video's file → P4 integration. Five
  briefs in `BRIEF-DRAFT.md` (draft – lead review).

## What the owner's picks ask of S2 (from the study's table)

Pick 1 inside ≤ 100 MB, beside above · 2 the file as it is, "Make a lighter copy" above 1920 px · 3 six glass types ·
4 glass by kind (a face: matt) · 5 brightness = light look × slider · 6 click a face → the largest rectangle (the
corner drag is 0579c) · 7 fit with black bars · 12 a calm standby picture made by the app · 14 the 3D page: a still ·
**the note:** the Screens window – click through the screens, what each plays, glass, brightness, start state; **View**
in front of it; "when" is 0579d. **In pictures:** a picture outside the animation shows what that frame shows.

## Files

| File | New / shared | What | Piece |
| --- | --- | --- | --- |
| `core/screens.py` | own (0579a) | + `outline_loops`, `face_outline` (ordered outline + holes), `loop_area`, `light_class`, `holes=` in `rect_in` / `fit_in`; `standby_art` (pick 12, decal_art's shapes) | P0 |
| `core/view_nav.py` | shared (0564) | + `q_from_matrix`, `in_front` – additive, at the end | P0 |
| `blender/screens.py` | **new** | `FRScreen` group, carrier, write-out, `video_info`, `frame_pixels`, `lighter_copy`, material, light, the quad, `sync`, keys from the row, `items` / `all_screens` / `find`, `carry_over`, its own handlers | P0 |
| `blender/decals.py` | shared (Looks) | five helpers made public and generic (below) – behaviour unchanged, decals' tests the guard | P0 |
| `fresing_render/__init__.py` | core shared | the classes + `screens.register()` – additive | P0 |
| `tests/data/compat/fields.json` | shared list | the new fields marked | P0 |
| `blender/ops_screens.py` | **new** | Add screen… (click a face), Remove, Turn 90°, the row's buttons | P1 |
| `blender/ui_screens.py` | **new** | 5 Scene & Render > **Screens** (list + the picked screen's row, "Screens…" opens the window) | P1 |
| `core/places.py` | shared table | `FRESING_PT_screens` under `FRESING_PT_scene` (after Props for scale) | P1 |
| `blender/reimport.py` | core shared | one call after `decals.carry_over` (l. 1583) + its rollback flag | P1 |
| `logic.py`, `section.py`, `fade.py`, `remove.py`, `weather_look.py` | shared | `"screen"` added to the "stuck on a part" kind tuples (one word each) | P1 |
| `blender/item_window.py` | **new** (0580 W0) | the list-and-picked-item window on `form_window` | P2 |
| `blender/ops_screens_window.py`, `ui_screens_window.py` | **new** | `fresing.screens_window`, `fresing.screen_pick`, `fresing.screen_view`, the page | P2 |
| `form_window.py` (`WINDOWS`), `lock.py` (`ALLOWED`) | shared lists | one line each | P2 |
| `blender/ops_screen_video.py` | **new** | Add video… / Use another, Keep it beside the project, Make a lighter copy, the codec refusal | P3 |
| `blender/travel_check.py`, `core/travel_check.py` | Library lane | "videos": a video kept beside the project and missing is named | P3 |
| `blender/web3d.py` | Web 3D lane | the screen's movie node baked as the still of the Film's start (hook) | P3 |
| `blender/tour.py`, `pccheck/checks.py`, `core/functions.py`, `docs/USER-GUIDE.md` + `docs/img/`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py`, test video in `tests/data/` + `fresing_render/data/`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json` | shared | the visible bits (Wave 0 of 0585 is not built: one integration piece) | P4 |

## Interfaces (fixed in P0 – the others only call them)

### Saved data – `FRScreen` (on `Mesh.fresing_screens` = every copy, `Object.fresing_screens` = one copy, as decals)

| Field | Type | kind in `fields.json` | Note |
| --- | --- | --- | --- |
| `key` | String | choice | `"s-" + uuid4().hex[:10]` – the window's and the steps' (0579d) handle |
| `name` | String | choice | "Screen", "Screen 2" … (per part, as `decals.unique_name`) |
| `face`, `anchor`, `normal`, `up` | Int, Float×3 | choice | decals' anchoring, part coordinates |
| `rect` | Float×4, LENGTH | choice | x0, y0, x1, y1 in the anchor's face frame (m) – 0579c drags it |
| `shape` | Enum `W16_9 0 · W16_10 1 · W4_3 2 · W21_9 3 · OWN 4` | choice | `core.ASPECTS`; explicit numbers |
| `own_w`, `own_h` | Float | choice | OWN only |
| `turned` | Bool | choice | Turn 90° (a portrait screen) |
| `fit` | Enum `FIT 0 · FILL 1 · STRETCH 2` | choice | pick 7 |
| `glass` | Enum `MATT 0 · GLOSSY 1 · FILM 2 · RUGGED 3 · DARK 4 · BARE 5` | choice | pick 3 / 4 |
| `brightness` | Float 0.25 – 4, default 1 | choice | pick 5's slider; written to the object's `fr_screen_bright` |
| `start` | Enum `OFF 0 · STANDBY 1 · VIDEO 2 · PICTURE 3` | choice | the state when the animation starts (`core.OFF…`) |
| `start_at` | Float (s) | choice | where the video starts (shown m:ss) |
| `loop` | Bool, default True | choice | |
| `speed` | Float 0.25 – 4 | choice | |
| `video` | Pointer Image | choice | **the carrier** (inside) – None when beside |
| `video_beside` | String (FILE_PATH, relative) | choice | above 100 MB: `//<project> screens/<file>` |
| `hidden` | Bool | choice | Off switch → `fr_off` (decals' drivers) |
| `lost` | Bool | derived | the face is gone after a model update |
| `mesh`, `material`, `movie`, `standby` | Pointer | derived | made again from the choices |

Scene: `Scene.fresing_screen` (`FRScreenSettings`: `placing` state, `count` – derived). Window state:
`WindowManager.fresing_screens_win` (`picked` key string) – never saved, never undone (0580's rule). Object custom
properties `fr_kind = "screen"`, `fr_screen` (= key), `fr_off`, `fr_screen_state` (keyed), `fr_screen_bright` – derived.
Image custom properties `fr_video_sha`, `fr_video_ext`, `fr_video_name` (carrier: the bytes' identity – derived
stamps of a choice), `fr_screen_video` (movie Image → its carrier) – derived. Scene `fr_screen_light` – derived.
**Family:** `"scene"` (5 Scene & Render) – already in `FAMILY_DATA` and covered by `COMPAT_SETS`; the baseline note
(new fields only, no chain step) holds. Recording: `tools/compat_fields.py --record`, then mark as above.

### `blender/screens.py` (P0) – the calls P1–P4 use

```
carry(path) -> Image                      # the carrier (made once per sha256), raises ValueError above INSIDE_MAX
write_out(carrier) -> str                 # <cache>/screens/<sha>.<ext>, written once (".part" + os.replace)
relink() -> int                           # every movie Image at its carrier's file; reload when it was just written
video_info(path) -> (fps, frames, w, h)   # MovieClip for a moment; frames 0 -> "cannot read" (P3's words)
frame_pixels(path, frame) -> ndarray      # (h, w, 4) top row first – helper Image + texture.evaluate
lighter_copy(src, out, width=1920) -> str # the video editor, H.264, same fps / frames
video_path(item) -> str                   # where the item's video is now (cache or beside), "" when missing
light_class(scene) / update_light(scene)  # fr_screen_light from Lighting / Background / Weather (set on change)
add(part, face, point, normal, *, only_copy=False, view_up=None, video=None) -> FRScreen
                                          # refuses a round face ("Screens go on flat faces") and a face without an
                                          # outline; fits the largest 16:9 rectangle clear of holes (FACE_MARGIN)
rebuild(item); sync(parts); sync_item(item)        # the quad + material + object per copy (decals' pattern)
write_keys(item)                          # Plan(Event(0, start, start_at, speed), loop) -> plan_keys -> keys
plan_of(scene, item) -> core.Plan         # 0579d adds the steps' events here
shows(scene, item, frame) -> core.Shown   # = core.shows_at(plan_of(…), frame): the window's picture, the page still
items_of(part); all_screens(scene) -> [(part, item)]; find(key) -> (part, item); objects_of(item)
remove(item); carry_over(pairs, old_objects) -> notes   # through decals' generic carry_over
KIND = "screen"; PROP_KEY = "fr_screen"; INSIDE_MAX = 100 MiB; operator ids below
```

Operator ids fixed in P0 (so P1 / P2 / P3 can draw each other's buttons by name): `fresing.screen_add`,
`fresing.screen_remove`, `fresing.screen_turn` (P1) · `fresing.screens_window`, `fresing.screen_pick`,
`fresing.screen_view` (P2) · `fresing.screen_video`, `fresing.screen_beside`, `fresing.screen_lighter` (P3).

### `decals.py` helpers made shared (P0; decals' own behaviour unchanged)

1. `_add_hide_driver` → public `hide_with_part(ob, part)` (both `hide_render` and `hide_viewport`).
2. `_new_object(item, part)` → `new_child(part, mesh, name, kind, key_prop, key, off)` (decals call it with theirs).
3. `relocate(item, me)` → `locate_face(me, anchor, normal) -> face | -1` (decals' `relocate` uses it; it writes through
   its own `_set_quiet`, which does not quiet a screen's callbacks).
4. `make_upright` → `upright_up(part, normal, view_up) -> tuple` (decals keep their own rebuild).
5. `carry_over(pairs, old_objects)` → `carry_over_items(pairs, old_objects, attr, kind, copy, relocate, rebuild, sync,
   word)` – the subtle rules (task 0324 `old.data == new.data`, 0345 `old == new`, `done_meshes`, objects left on old
   parts, `gone_names`) stay in ONE place.
6. `surface_hit` / `through`: a ray that hits a **screen** object goes to its part as a decal hit does (store the face
   on the object, `ob["fr_on_face"]`, so no item lookup is needed) – else a second screen on a face with a screen says
   "Click on a part of the model".

### Material and light (proved)

Principled: base near black (0.004), roughness / Specular IOR Level / coat / coat tint from `core.GLASS[glass]`;
emission colour = mix(standby, video, `fr_screen_state` == VIDEO); emission strength = (`fr_screen_state` > 0.5) ×
`fr_screen_light` (Attribute VIEW_LAYER) × `fr_screen_bright` (Attribute OBJECT). The video's Image Texture: UV from
the quad (fit / fill / stretch = `core.video_uv`), extension CLIP (black bars), Linear, `use_auto_refresh`. **One
movie Image and one material per screen item** (EEVEE: one Image per screen; per part = every copy shows the same
frame, which is right). The standby picture: one packed Image per project, drawn by the app (`core.standby_art` with
`decal_art` shapes + Blender's font through decals' glyph source – no download, no licence entry). RUGGED's cover
pane: a second quad `cover_gap_mm` in front (transmission) – P0 makes it, so the six glass types are complete. Solid
view: the material's viewport colour = near black (the app's Solid colours are material colours).
`update_light(scene)` is not called from `world.apply` (`world.py` is the Scene lane's file): screens registers its
own `depsgraph_update_post` handler that reads three settings and sets `fr_screen_light` only on change
(the handler asks `depsgraph.id_type_updated("SCENE")` first – CLAUDE.md §8, never `u.id`), plus `load_post` and
`render_init` (the queue, Make).

### Keys (S2: the row only; 0579d adds steps)

`write_keys(item)` writes `core.plan_keys(Plan(..., events=[Event(0, start, start_at, speed)]))` on the movie node's
`image_user.frame_offset` (material's node tree action) and the object's `fr_screen_state`, CONSTANT / LINEAR as the
plan says. **To prove in P0:** LINEAR extrapolation on the offset curve after the last key, so a longer film needs
no rewrite. A change of fps or the film's first frame: the same handler compares a stamp `(fps, frame_start)` on the
scene and writes the keys of every screen again (only screens' own curves; Build's record never contains them –
checked: `animation.clear_keys` only drops actions of objects tagged by Build).

### The Screens window (P2, the owner's note; 0580's W0)

`item_window.py` – one pattern for Screens now, Cameras (0580 C1) next:
`Page(id, title, items(scene) -> [(group, key, label, note, icon)], draw_picked(layout, context, key), picture(scene,
key) -> ndarray | None, go(context, key))`, `open(op, context, page)` = `form_window.open(confirm=None, width=460,
height=900)`; the picked key in `WindowManager` (not saved, not undone); rows are buttons (`depress=` the picked one),
grouped; a **picture of the picked item only**, made in a timer step after the click has drawn (`bpy.utils.previews`,
`icon_pixels_float`, 256 px) – for a screen `frame_pixels(video_path, shows(...).video_frame)` or the standby / black
by state, so the picture shows what that frame shows (the owner's "In pictures"); remade when the frame changes and
stands still ~0.3 s. **View** (`fresing.screen_view`): `in_front(...)` on `ops_setup.main_view(context)`'s area –
never the window's own view –, `view_nav.free` first (a camera view is left; a locked view says so), `clip_near`,
fill 0.8, no undo step, in `lock.ALLOWED`. The rows of a screen: what it plays (video name · size · m:ss, Add video… /
Use another, Make a lighter copy when > 1920 px), shape, fit, glass, brightness, start state + start at, loop, speed,
Off, Remove; "when" is 0579d's (a line "Steps: come with the Screen step" until then). Client view: View only; the rest
greyed (`layout.enabled = False`, as Exploded views). Opens from 5 Scene & Render > Screens ("Screens…") and from the
Fresing menu (`panel="TOPBAR_MT_fresing"`, as `poses.exploded_views`).
**Never** set `scene.camera` or select objects on a click (0580: 0.8 s / 7.9 s per click at 11k / 99k parts).

### The video's file (P3)

Add video… → `video_info` (0 frames: "Fresing Render cannot read this video (<file>). Save it as MP4 (H.264) – most
screen recorders and phones do." – nothing added) → ≤ 100 MB: `carry`; above: a question "Keep it beside the project"
(a folder `<project> screens/` beside the .blend, a relative path; File > Save As / Save Copy copies it – the
travel check names it when missing) → wider than 1920 px: "Make a lighter copy" offered (`lighter_copy` as a modal job
with Cancel – a 4K minute is ~1500 frames; measure in P3). A still picture is a video of one frame (pick 2's rule; the
study's "still = packed as decals"): `PICTURE` state shows the standby slot's own picture – **question below**. The 3D
page: `web3d.py` skips `image_user` (l. 52); P3 adds a hook so a screen's movie node is baked from the still of the
Film's first frame (`frame_pixels` → a packed PNG Image swapped in for the bake only).

## The split (0585 rules: API first, one owner per file, ≤ ~8 existing files)

```
P0 API ──┬── P1 screen on a face (Add, side-panel box, model update, kind tuples)
         ├── P2 Screens window + item_window (0580 W0) + View          (P1 ∥ P2 ∥ P3)
         └── P3 the video's file (beside, lighter copy, codecs, travel check, 3D page still)
                    └──────────── P4 integration: tour stop, PC-check line, guide, function entries, test video
```
P2 may start before P1 is merged (its tests make a screen with P0's `add`). P4 after P1–P3. 0579c (corners) and 0579e
(ready-made screens) after P1; 0579d (Screen step) after P4 and 0585g (step kinds).

## Risks

- **`frame_pixels` relies on the texture's acquire setting the Image's last frame** (Blender's `lastframe`): proved in
  5.2.3, undocumented. P0 test: frame codes read back; the PC check line reads one on Windows.
- **A render while the user's viewport renders** is avoided on purpose (no compositor route): the picture never touches
  Render Result.
- **The carrier in every backup:** 100 MB × the backups kept. P3 says it in the Add video question ("it goes into
  every save and backup") – or the owner lowers the limit.
- **Memory:** the carrier's bytes stay in RAM while the project is open (+100 MB at the limit); the cache file is read
  by FFmpeg separately.
- **EEVEE in the 3D view with many screens** (one Image each, decode per frame): 88 ms per 1080p screen in Cycles here;
  the owner's PC measures the live view (PC check metric).
- **Cache cleaning:** `<cache>/screens/` grows with every video ever added; the app's cache cleaning (if any) must know
  it – P0 checks `ops_import` / Settings for one.
- **`hover.cast` and screens:** without helper 6 a click on a screen falls through as "not a part" (decals had the same
  gap fixed by `through`).
- **Shared files in P1** (five kind tuples) are one-word additive edits in five lanes' files – lane runs only, but a
  merge order. A constant (`build.ON_PART_KINDS`) would be cleaner – a 0585 Wave-0-style cleanup, not this task.

## Questions for the owner (with the default the draft uses)

1. **Where the screens' box lives:** ★ 5 Scene & Render > **Screens** (next to Props for scale; the window opens from
   it) – or 3 Looks next to Logos & stickers.
2. **A new screen on a part used several times:** ★ on every copy (as the study's ★ and decals' default) – "Only this
   copy" ticked for one.
3. **Overcast sky** counts as ★ **day** (strength 2.5) – sun outdoors is 6, a dark studio 1.
4. **"Show a picture"** (state PICTURE): ★ the user picks one still picture per screen (packed, as a decal's) – or the
   video's frame at "start at" held. (S2 needs it only as a start state; 0579d's step uses the same picture.)
5. **Above 100 MB** ★ "Keep it beside the project" in a folder `<project> screens/` – or refuse and offer the lighter
   copy only.
