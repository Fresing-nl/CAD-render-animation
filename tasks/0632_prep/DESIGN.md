# Prep 0632 – Surroundings O7: a terrain paint layer takes a photo ground from the asset picker

**Prep session** (CLAUDE.md section 2, "Prep sessions"), 13–14 Dec 2026, Claude Code on the web, Opus · Medium.
**Prototype:** branch `prep/0632-photo-grounds` (never merged; pushed `[skip ci]` – its tests ran locally, see §7).
**Read:** study 0571 (picks 22:22: `ground=app`, **O7 = yes**), `tasks/0627/TERRAIN-API.md`, `tasks/0627_prep/DESIGN.md`
§5, `tasks/0628_prep/DESIGN.md` (contract item 3), the code of 0627b (`blender/maker_terrain.py`, `ground_looks.py`,
`ui_maker_outdoor.py`), 0508 – 0510 (`core/asset_picker.py`, `blender/asset_use.py`, `material_picker.py`,
`texture_material.py`, `lib_polyhaven.py`) and 0512's travel check (`blender/travel_check.py`).

## 1 · What the owner gets

In Surroundings maker > Outdoor > **3 Ground**, a swatch (Grass, Gravel …) can take a **photo ground**: More shows
under the slot's kind a row **Look: Grass (the app's) · Pick…**. Pick… opens the Assets window on its Materials tab, its
Use button reading **"Use for Grass (ground)"**. Any texture material works – Poly Haven, ambientCG, a texture folder of
Mine / the company. The swatch then shows the photo's colour and name; the painted area draws the photo at its real
size, with no seam at the terrain's tile borders and no grid of repeats from a crane's height. **The slot's kind stays**
(grip, what grows there, the Map colour). "App look" puts the app's own look back. The project keeps its own copy of the
pictures (it opens on a client's PC), and the travel check names it like any other library item.

Pictures (Cycles, CPU, 640 × 360, Poly Haven CC0 textures `forrest_ground_01`, `gravel_floor_02`, `aerial_rocks_02`
on a 120 m terrain with hills; the textures themselves are not in the repository):

| Picture | What |
| --- | --- |
| `img/01_high_app_plain_breaker_colour.png` | crane's view: app's looks · photo plain (**a grid of repeats shows**) · repeat breaker on every map · on the colour only |
| `img/02_low_app_plain_colour.png` | eye height (1.7 m): app's · photo plain · breaker on the colour |
| `img/03_site_photo_grounds.jpg` | the whole site with three photo grounds (breaker on the colour) |

Not yet "must look real" – that is 0633 (edges where grounds meet, variety, far fade). 0632 only makes the photo
**possible** on a slot, correct (no seams, no grid) and cheap.

## 2 · The design

### 2.1 The id on the slot
`core/terrain.Slot.look` (TERRAIN-API §3) already holds any text, and `set_slot(look=…)` keeps the kind. A photo
ground's id is **the Materials window's entry key**: `own:lib<hash>` (a library material – Poly Haven, ambientCG, a
library by address) or `own:<id>` (Mine / a department / the company). Nothing new is saved: the id travels in the
terrain's settings (JSON on its collection, the store at save – tested), and the material itself in the project's
existing `scene.fresing.project_materials` (0273's `remember`: appended "FRM <name>", fake user, packed pictures,
`fr_lib`). **No change to `core/terrain.py`, no new saved field** (`fields.json` unchanged).

### 2.2 The slot group (`blender/ground_photo.py`, new)
`ground_looks.material` mixes one node group per slot (output "BSDF"). For a photo id, `ground_photo.group(scene, id)`
**copies the material's own tree** into "FR ground photo <name>":
- every node copied as it is (settings, input values, links – generic, so any texture material works);
- **Texture Coordinate's Object / Generated / UV → Geometry › Position (world)**: every tile is an object standing at its
  corner, so object coordinates would start the picture again at every tile border. Box projection stays (a cliff is
  drawn from the side). Measured: no step across a tile border, nor across the picture's own repeat line, at 1 cm a
  pixel (`seam_check.py`);
- Material Output's Surface → the group's BSDF; Displacement / Volume dropped;
- **Metallic unlinked and 0** (ground is never metal). Measured (finding F2): Poly Haven's ARM map feeds Metallic, which
  keeps Cycles from folding the metal closure away – render time **1.5 – 2.1 × the app's looks with it, 1.0 – 1.3 ×
  without it**;
- the **repeat breaker**: the colour picture gets a twin reading it turned 37° and shifted, mixed in by a soft noise
  3.7 pictures across – the grid of repeats is gone from a crane's height (picture 01);
- the material's `fr_lib` stamp goes on the group (one travel-check row, F3); the swatch = the colour picture's mean;
  the real size from the material's `fr_texture` (0509's), else 2 m;
- made once, again when its key changes (`core/ground_photo.group_key`: the material copy's fingerprint – a re-download
  or an Update –, the breaker, `VERSION`). A slot change remakes the material in 0.09 – 0.13 s (three slots: 0.12 – 0.18 s).

A photo id whose material is **not in the project** (removed by hand) draws the kind's app look and says so in one line
(`ground_photo.problem`); the id stays, so picking it again brings it back.

### 2.3 Cost (web machine, 4 cores, Cycles CPU, 640 × 360, 24 samples, two runs; `data/numbers_run*.json`)

| Ground looks | crane's view × app | eye height × app |
| --- | --- | --- |
| photo, Metallic still linked | 1.79 – 2.07 | 1.51 – 1.99 |
| **photo, plain** | 1.00 – 1.18 | 1.02 – 1.30 |
| photo + breaker on every map | 1.57 – 1.81 | 1.62 – 1.68 |
| **photo + breaker on the colour only (recommended)** | 1.26 – 1.34 | 1.31 – 1.32 |

(The app's own looks: 2.9 – 3.8 s / 1.8 – 2.2 s a picture.) The look budget is ≤ 1.3 × (CLAUDE.md 6, 0344). Breaker on
the colour only sits on it; on every map it is over (Q2). EEVEE could not be tried here (no graphics card).

### 2.4 Picking: the Assets window with a target
Today the window's Use gives a material to **the group picked in 3 Looks** (`asset_use.use_material` →
`material_picker.apply`). 0632 adds a **target** to the window's state (`FRMatPickState.target`, on the window manager,
never saved): "" = 3 Looks' group (as today), `terrain:<slot>` = a ground slot. The terrain's Pick… opens
`fresing.materials(tab="MATERIALS", target="terrain:3")`; Use (and the double click) then calls
`maker_terrain.set_photo(scene, slot, entry)` = `remember` + `set_look` – one undo step, the button's own. The target is
cleared when the window closes or 3 Looks' Pick… opens it. An entry that is one of the app's **part** looks (painted
steel …) is refused for a ground slot in words: "Pick a ground photo here – the app's own ground looks are under Kind"
(Q3).

### 2.5 Shared files touched (all additive)

| File | Lane / owner | Change |
| --- | --- | --- |
| `core/ground_photo.py` (new) | 0632 | ids, guess of a kind, size line, breaker numbers, group key |
| `blender/ground_photo.py` (new) | 0632 | the slot group (§2.2) |
| `blender/ground_looks.py` | Surroundings maker (0627b) | `_slot_groups`: a photo id asks `ground_photo.group` first (15 lines; prototype) |
| `blender/maker_terrain.py` | Surroundings maker | `set_photo`; `slot_colour` asks the photo's swatch |
| `blender/ui_maker_outdoor.py`, `ops_maker_terrain.py` | Surroundings maker | the Look row, Pick…, App look (§1) |
| `blender/ui_material_picker.py`, `ops_material_picker.py` | Asset libraries / Looks | `target` on the state, "Use for … (ground)", the branch in `fresing.mat_use` |
| `blender/travel_check.py` | Asset libraries (0512) | the grey stand-in of a shader group keeps its shader outputs (F3; prototype) |
| `core/functions/`, tour set, PC-check line, guide `docs/guide/100-scene/090-outdoor-terrain.md` | worker | the usual (BRIEF-DRAFT) |

### 2.6 What the prototype has (branch `prep/0632-photo-grounds`)
`core/ground_photo.py`, `blender/ground_photo.py`, the hooks in `ground_looks.py`, `maker_terrain.py`
(`set_photo`, `slot_colour`) and `travel_check.py`; `tests/test_ground_photo.py` (12, pure) and
`tests/test_ground_photo_blender.py` (5, bpy: world coordinates, the breaker, one stamped row + grey not black, a missing
copy, save → reopen with the cache's pictures deleted). **Not in it:** the page row, Pick…, the window's target, the
tour stop, the PC-check line, the guide. Take `core/ground_photo.py`, `blender/ground_photo.py` and both test files as
they are (the worker reviews them as someone else's code); the three hooks as written.

## 3 · Findings

- **F1 (low, on `main` today, 0627b): the terrain material exceeds Cycles' 64 closures** – "Maximum number of closures
  exceeded: 96 > 64" at every render, with the app's own 8 looks too (8 Principled BSDFs mixed). Measured harmless where
  ≤ 5 slots overlap: each patch is bit for bit the same with 8 slots as with a material built up to its slot
  (`closures_check.py`) – Cycles runs only the slots with a share. It would drop closures where 6 or more slots meet at
  one point (a rare paint). The real cure – ONE Principled fed by the mixed inputs (colour, roughness, normal) – is also
  what 0633's height-blended edges want; recommended there, not in 0632. (0666, the surroundings review, is running: the
  lead may want to pass this on.)
- **F2: a linked Metallic doubles the render time** of a photo ground (§2.3). The slot group unlinks it. The same holds
  for a Poly Haven / ambientCG material on **parts** today (`texture_material.build` links ARM's blue channel to
  Metallic for every texture): worth a look in the Looks lane – a non-metal texture could leave Metallic unlinked there
  too (not measured on parts).
- **F3: the travel check's grey stand-in for a node group is empty** – a stamped shader group swapped for it draws
  **black** where it was mixed in (a terrain slot under "Grey stand-in" for a client copy). The prototype gives the
  stand-in the original's shader outputs fed by a grey diffuse (tested). Stamping the pictures instead would show four
  rows ("…_diff_1k.jpg", "…_rough_1k.jpg" …) for one ground.
- **F4: a repeat lined up with the view.** At eye height a picture's repeat edge that lies along the camera's axis shows
  as one faint line to the horizon (picture 02, middle). The breaker on the colour only softens it; on every map more.
  Not a seam (measured: none at tile borders or repeat lines).
- **F5: the project grows by the pictures** – 0509's 2k set: about 4 maps × 1 – 3 MB packed per photo ground. That is
  the user's choice and needed on a client's PC; the terrain's "project stays small" rule is about the tiles. The page's
  state line can say it ("3 photo grounds · 21 MB in the project").

## 4 · For the tasks around it

- **0628 plants and rocks** (its contract item 3 suggested a kind `photo`): **no new kind.** A photo is a look; the slot
  keeps its kind, and "grows on" follows the kind (a meadow photo on a Grass slot grows grass). Its `Kind.grows` table
  needs no `photo` row.
- **0633 realistic outdoors:** takes the slot groups as they are (one BSDF output) – the height-blended edges want each
  slot's height too: `ground_photo` can expose the height picture as a second output then (`VERSION` + 1).
- **0634 saved areas:** a preset holds the slot ids; the material copies must go with it (the preset folder keeps each
  photo's material file, or the preset names the library item and downloads on use – a 0634 decision).
- **0636 a real place / 0638 the ground to the horizon:** a horizon ground that should continue a photo slot reads the
  same group (`ground_photo.group(scene, id)`).
- **O8 (the 3D page, later):** the terrain is not on the web page yet; when it is, a photo slot is baked like any
  Principled input (web3d's 0.2 m tiles) – see Q5.

## 5 · Questions for the owner

1. **Q1 – the kind when a photo is picked.** The app keeps the swatch's kind (Grass stays Grass for driving and plants)
   and offers one click when the photo's name suggests another ("Looks like gravel – make this swatch Gravel?",
   `core/ground_photo.guess_kind`). ★ offer, never change by itself · or change it by itself.
2. **Q2 – breaking the repeat.** ★ on the colour picture, always (1.3 × the app's looks; picture 01, right) · on every
   map (1.6 – 1.8 ×, a little cleaner at eye height) · a tick per swatch, off by standard.
3. **Q3 – what the swatch may take.** ★ texture materials only (photo grounds: Poly Haven, ambientCG, Mine) · also the
   app's part looks (concrete, painted steel …) as a ground.
4. **Q4 – the swatch's name.** ★ it takes the photo's name ("Forest ground 01"), App look gives the kind's name back ·
   it keeps "Grass".

## 6 · For the lead

1. **"Tiling at 0.2 m"** in the P0632 row: read here as "the picture at its real size, without a visible grid" (Poly
   Haven grounds are 2 – 4 m across). If it meant the web page's 0.2 m bake tiles (O8) or something else, the brief
   needs a line – Q5.
2. **Q5 (lead):** see 1.
3. F1 to 0666 or to 0633's brief; F2 to the Looks lane; F3 is in the brief (one function in `travel_check.py`, the
   Asset libraries lane's file).
4. Shared files: the Asset libraries lane's `ui_material_picker.py` / `ops_material_picker.py` / `travel_check.py`
   (additive). 0632 can run while no Asset libraries task runs in those files.

## 7 · Runs

No GitHub run: the prototype's tests ran locally (17 new + 74 of terrain, ground looks, travel check, terrain ops –
all green, ~40 s on 4 cores); pushes `[skip ci]`. No `[full run]`, no version, no claim.
