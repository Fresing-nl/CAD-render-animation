# Prep 0606 – the "Make lifting gear" window: design

**Prep session, 10 Dec 2026.** Read: TASKS.md rows 0605–0608 and P0606, study 0505 (report, picks
`1 both · 2 proposed · 3 use-once · 4 four · 5 model-or-plate` and the owner's note), 0505's prototype page
(`tasks/0505/proto_app.py`), 0605's hand-over `tasks/0605/OWN-GEAR-API.md` and its core on branch
`claude/nifty-gates-ratmxy` (head `cbd1625`, not on `main` yet), the 0546 window (`blender/gear_window.py`,
`ui_gear.py`, `ops_gear.py`), `ops_setup.open_window`, `ops_make.remember`, `panels.SIDE_MARKS`, `ui_left.fit_width`,
`gear_pictures.draw`, `importer/runner.ImportJob`, `lifting_library.write_item`, `locations.save_folder`, `prefs.py`,
`settings_store.py`, `ui_settings.py`.

**Prototype:** branch `prep/0606-own-gear-window` (main of 10 Dec 22:xx + 0605's branch merged in). It works end to end
in the real app (Blender 5.2.3 under xvfb, 4-core web machine, 0605's invented test gear): `tools/ui_test_own_gear.py`
**32 of 32 checks pass**. Numbers in `numbers.json`, pictures in `img/`.

## 1. What the owner gets (from the picks)

A window **Make lifting gear** (8 Lifting plan > Equipment > *Make lifting gear…*, and on the gear window's cards
strip later). Left a page of six steps, right the gear's **own 3D view** (only the gear, never the project):

| Step | What | Done when |
| --- | --- | --- |
| 1 The model | **Pick a STEP file…** (door 1) or **Use the selected parts** (door 2) – pick 1 *both* | parts read |
| 2 What it is | the kind (0605's guess, changeable; one line saying what it means) | a kind |
| 3 Where it hangs, where loads hang | the points **proposed** and ticked (pick 2), green top / blue bottom; a click in the view ticks / unticks a point or adds a round hole; for an adjustable spreader the **positions** (4 m / 3 m / 2 m …) | ≥ 1 top and ≥ 1 bottom |
| 4 WLL and mass | the WLL – **one per hole position** (owner's note) – typed, never guessed (red until typed); own mass from the model, mass on the plate; **top sling angle limit** (from the plumb / from level) | WLL typed |
| 5 Name and picture | name, the picture made from the model | a name |
| 6 Keep it | **always in view** (the page's footer): red / amber lines (≤ 2 + 2), **Use once** and **Save to my library**; the default first and blue (pick 3: Use once), **which one is the default: Fresing Settings > General > Own lifting gear** | – |

Steps 1–5 fold, **one open at a time**, and the page opens the first step not done by itself (after the file is read it
jumps to 4 WLL – the only thing the app cannot propose). That is what makes it **fit a 1080p screen**.

Click count, door 1, the H-frame: *Make lifting gear…* · *Pick a STEP file…* · the file · the WLL field · *Use once* =
**5 clicks + typing the WLL** (study 0505 counted 9 for the old side-panel flow).

## 2. Measured (prototype, 4-core web machine, real Blender 5.2.3 under xvfb, UI scale 1)

| What | Number |
| --- | --- |
| Window | **1505 × 936 px** with its title bar (SIZE 1440 × 900 px at UI scale 1) – fits 1920 × 1080 with the taskbar |
| Tallest open step (adjustable beam: 2 top, 6 bottom, 3 positions) | ~830 of 936 px; more than ~8 points in one list needs a scrolling list (UIList) |
| Open + lay out the window | 1.85 s (three timer steps, `editors.settled`) |
| H-frame STEP read (draft, import cache warm) + points found | 0.12 s; `LO.make` alone 0.018 s |
| Picture from the model (`gear_pictures.draw`, 256 px) | 0.094 s |
| Door 2: the yoke from the project (selected root + children) | 0.114 s |
| Use once | 0.007 s; the project copy's JSON 835 bytes + one mesh of 6,756 triangles; **no object added** |
| Save to my library | `<name>.json` (format 1.1, positions kept) + the STEP beside it |
| Close + open again | same size and place (`ops_make.remember`) |

## 3. Files

**New (one owner each):**

| File | What |
| --- | --- |
| `blender/own_gear.py` | the window's **state API** (a Python dict + the window manager's `FROwnGearFields`, never saved, never undone): read a file (`ImportJob` draft) / take objects, the merged mesh + BVH + per-triangle axis, its own undo history (snapshots, 50), click → tick / untick / add a hole / refusal, positions, `checks`, `step_done`, `first_open`, `advance`, `use_once`, `save_library`, `picture` |
| `blender/own_gear_view.py` | (prototype: inside `own_gear.py`) the window: open / lay out / close, `fit_size`, the view dressed (every object type off **in that view only**), gpu drawing of the gear (one SMOOTH_COLOR batch), markers + labels (POST_PIXEL), hover, pick, keymaps |
| `blender/ops_own_gear.py` | the operators `fresing.own_gear_open / close / file / selected / step / tick / position / keep`, `frowngear.hover / pick / undo`; `FROwnGearFields`, `FROwnGearPosition` (window-manager property groups: not saved) |
| `blender/ui_own_gear.py` | `FRESING_PT_own_gear_page` (VIEW_3D TOOLS region of the window, `HIDE_HEADER`, poll = the page of this window) |
| `tools/ui_test_own_gear.py` | the real-app test (prototype = 32 checks; `TESTS` + `MIN_CHECKS` in `ci_real_app.py`) |
| `tests/test_own_gear.py` | the state API with `bpy` as a module (no window): doors, clicks, undo, positions, use once, save |

**Shared (the worker of the task keeps them; prototype lines in brackets):**

| File | Change |
| --- | --- |
| `blender/props.py` | `FROwnGear` + `FRLifting.own_gear` collection (+10 lines; **additive**) |
| `blender/ops_setup.py` `PAGE_MARKS`, `panels.py` `SIDE_MARKS`, `ops_make.py` `place_key` | one line each for the mark `fr_own_gear` – see 4.4: better one shared table |
| `blender/prefs.py`, `ui_settings.py` | `own_gear_keep` + its row (0525 is running there; 0585f's sections registry comes after it) |
| `blender/ui_lifting.py` | *Make lifting gear…* under Equipment (the prototype put it there; 0546's cards strip `ui_gear.py` gets a card button too – after 0604, which works in the gear window) |
| `__init__.py` | `own_gear.register()` beside `gear_window`'s |
| `tests/data/compat/fields.json` | the new saved fields (section 5) |
| `core/functions.py`, `core/places.py`, `blender/tour.py`, `pccheck/checks.py`, `docs/USER-GUIDE.md`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py` | the usual rules (section 6 of CLAUDE.md) |

**Not touched:** `blender/gear_window.py`, `ops_gear.py`, `gear_nodes.py` (0604 works there), `core/lifting_own.py` (0605
– the prototype needed **no change** to the core), the importer (0608).

## 4. Interfaces

### 4.1 0605's core used (all on 0605's branch today)

`LO.parts_from_cache`, `LO.Part`, `LO.make`, `LO.picked`, `LO.set_kind`, `LO.KINDS`, `LO.checks` (`LO.RED`, `LO.AMBER`),
`LO.from_level`, `LO.name_points`, `LO.propose_positions`, `LO.is_default_name`, `LO.model_name`, `LO.origin`,
`LO.refuses`, `LO.merged_mesh`, `LO.item_data`, `LO.project_copy`, `LO.OwnError`; `LL.write_item`, `LL.folder_name`;
`LP.DEFAULT_VIEW`, `LP.STEEL`; `gear_pictures.draw`. **The real task waits until 0605 is on `main`** and re-checks
these names against the merged API (0605 may still rename after its review).

### 4.2 The state API (`blender/own_gear.py`)

```
start_file(path) -> str            # ImportJob(path, "draft", cache_root()); a timer polls; nothing enters the project
take_objects(context, objs) -> str # selected objects + their children (tree_maps) -> LO.Part, shared arrays per mesh
click_ray(origin, direction) -> str   # tick / untick (within max(NEAR_M, hole Ø)), add a round hole, or "Not …"
undo() -> bool                     # the window's own Ctrl+Z (snapshots of the gear's points / positions / fields)
checks() -> list                   # LO.checks of the gear as it stands, for the footer
step_done(step) / first_open() / advance()
use_once(scene) -> str             # one FROwnGear row; one undo step (operator with UNDO)
save_library(folder) -> str        # LO.item_data -> LL.write_item + the STEP beside it
picture() -> int                   # a previews icon id from gear_pictures.draw
```

State lives in a module dict (`S`) and on `WindowManager.fr_own_gear_fields` (a PointerProperty of
`FROwnGearFields`: the page's fields; window-manager data is not saved and not on the undo stack – task 0565's undo
rule is kept: the main project changes only in `fresing.own_gear_keep`, one step). **Rename that pointer without the
`fr_` prefix** (e.g. `own_gear_fields`): every `fr_` string is scanned by `tests/test_compat_fields.py`.

### 4.3 The window

`open_window(context)` = `ops_setup.open_window(win, area, mark="fr_own_gear", size=fit_size(SIZE, ui_scale, screen))`,
then a timer lays it out once `editors.settled()`: a vertical split at `PAGE_W` (500 px at 100 %), the left area's 3D
view shows only its TOOLS region (`ui_left.fit_width`) = the page, the right one is the gear's view: header, toolbar and
side panel off, overlays off, **every `show_object_viewport_<type>` and `show_object_select_<type>` off in that view**
(the project is not drawn and cannot be clicked there – measured: none of the crane's 6 objects drawn), view turned to
`VIEW_TURN` and framed on the gear. The gear is drawn by the app (POST_VIEW, one batch, lit per vertex); markers +
labels POST_PIXEL: green top, blue bottom, grey = ticked off, dim blue = a hole of another position, orange = CoG; the
hovered hole lights. Keymaps (add-on keyconfig): Window MOUSEMOVE → `frowngear.hover` (PASS_THROUGH, returns at once
outside the view), Window Ctrl+Z → `frowngear.undo` (poll: only over this window, else Blender's undo), 3D View
LEFTMOUSE PRESS / DOUBLE_CLICK → `frowngear.pick` (poll: only in the gear's view).

### 4.4 One table for app windows (proposal)

A new app window today needs a line in three lists: `ops_setup.PAGE_MARKS` (the page is drawn in the TOOLS region),
`panels.SIDE_MARKS` (else the left panel – Live preview, Learning hub, What's next – draws inside the page: found in the
prototype), `ops_make.place_key` (else its size is not kept). The gear window (0546), Fresing Settings (0271), the
function windows (0282), the output windows and now this one each add to all three. **Proposal: `blender/app_window.py`
with one `KINDS` table** (mark → page in TOOLS, no side panel, place key) that the three read. Small, but a shared-file
edit of three files: the lead decides whether it is 0606a's first step or a separate cleanup (0585 style). The prototype
just adds the three lines.

### 4.5 The Settings default

`prefs.own_gear_keep` (EnumProperty `ONCE` / `SAVE`, default `ONCE` = pick 3) – kept over a restart by
`settings_store` (`fresing_settings.json`) without more code (checked: it stores every `FRESING_AP_prefs` property).
Drawn as one row in Settings > General ("Own lifting gear: keep it with  Use once | Save to my library"). **0525 is
running in `prefs.py` / `ui_settings.py`, and 0585f (a sections registry) follows it**: 0606 adds its row after 0525 is
merged, as a registered section when 0585f is on `main`. The footer orders the two buttons by it (the default first and
blue) and says where to change it.

## 5. Saved fields (`tests/data/compat/fields.json`)

Recorded on the prep branch with `tools/compat_fields.py --record`; kinds as the prototype marks them:

| Field | Kind | Why |
| --- | --- | --- |
| `FRLifting.own_gear` (collection of `FROwnGear`) | choice | the user's own gear, used once in this project |
| `FROwnGear.name` | choice | the name typed |
| `FROwnGear.data` | choice | `LO.project_copy` as JSON: points, WLLs, positions, kind, angle limit, the file it came from |
| `FROwnGear.mesh` | choice | the gear's model (a project copy, never a link – it cannot be made again when the STEP is gone) |
| `FROwnGear.revision` | stamp | raised at each Use once of the same name (0607's "a newer one is in your library") |
| key `fr_own_gear` (the window's screen mark) | derived | like `fr_gear`, `fr_settings` |

`FROwnGearFields` / `FROwnGearPosition` hang on the window manager: not saved, not in the list.

## 6. Split into pieces

The prototype is ~1,400 lines of app code + a 583-line real-app test; the real task takes it as its start
(`git checkout prep/0606-own-gear-window -- <files>`), so most of the work is hardening, the rules' extras and tests.
Two ways:

**A – one task, Opus · High, with subagents (recommended).** The pieces share one state dict and the page reads
everything the view writes; five tasks would each spend a third of their time on the same set-up and wait on
each other's merges. One worker, the API fixed first (this design), subagents for: B the view (`own_gear_view.py`),
C the page + operators, D independent tests written from this design by an agent that did not write the code (CLAUDE.md:
0078 / 0605 found 10–23 faults that way), E guide pictures and texts at the end (Sonnet).

**B – pieces as tasks (if the lane must be cut):**

| Piece | Files (one owner) | Model · effort | Waits for |
| --- | --- | --- | --- |
| 0606a API + window frame | `own_gear.py`, `props.py` (FROwnGear), `fields.json`, the three window lists (or `app_window.py`), `__init__.py`, `tests/test_own_gear.py` | Opus · High | 0605 on `main` |
| 0606b the gear's view | `own_gear_view.py` (drawing, hover, pick, keymaps, dress) | Opus · High | 0606a |
| 0606c the page + operators | `ui_own_gear.py`, `ops_own_gear.py`, `ui_lifting.py` button | Opus · Medium | 0606a |
| 0606d keep it + Settings | `use_once` / `save_library` / `picture` (`own_gear_keep.py`), `prefs.py` + `ui_settings.py` row | Opus · Medium | 0606a, 0525 merged |
| 0606e the rules' extras | `functions.py`, `places.py`, tour stop, PC check `lifting.own_gear`, guide, `tools/ui_test_own_gear.py` in CI | Sonnet · Medium | b, c, d |

## 7. Risks

- **0605 is not on `main` yet**; its API may still change in review. The prototype uses 22 of its names (4.1).
- **Windows display scaling.** At 125 % (common on 1080p laptops) Blender's DPI factor makes the window 1.25 × larger:
  1800 × 1125 does not fit. `fit_size` caps it to the main window; then the open step may need a scroll. The owner's PC
  check should say which scale it ran at. Not measured here (xvfb, scale 1).
- **Hover cost:** a Window-level MOUSEMOVE operator runs on every mouse move in every window; the prototype returns at
  once outside the gear view (no ray). Measure on the owner's PC with the big model open.
- **No GPU in the background**: the PC check and tests in `bpy`-as-a-module must not open the window (the state API is
  testable without it: `tests/test_own_gear.py`).
- **Long point lists** (> ~8 per list) overflow the open step: a UIList with scroll is needed for real gear with many
  holes (none of 0605's test models has that many; the adjustable beam's 6 bottom points is the most).
- **Door 2 + Save to my library:** a gear taken from the project has no STEP file; the prototype saves the JSON only.
  The library item needs its model to be drawn later (0607): write the merged mesh as a `.glb` beside it
  (`core/web3d` can write one) – see question 2.
- **The Mine folder in tests:** `FRESING_LOCATIONS_FILE` alone did not keep *Save to my library* out of the real
  `~/Documents/Fresing Render/Library/Lifting equipment/` in the prototype test; the real test must set the Mine folder
  to a temp folder (the prototype deleted its files after each run).
- A hole read today has the largest radius on its axis line (0608 fixes that): the shackle fit (0505 pick 5) stays
  "not checked" until 0608; the window shows the Ø it read.

## 8. Questions for the owner (through the lead)

1. **Sling angle limit – "from the plumb" or "from level"?** Plates and certificates write both (60° from level =
   30° from the plumb). The prototype offers both in a drop-down beside the number; one is simpler. Which does your
   gear's paperwork use?
2. **Gear made from parts already in the project, then *Save to my library*:** there is no STEP file to copy. OK that
   the library keeps its model as a 3D file the app writes (`.glb`) beside it?
3. **Positions of an adjustable spreader:** the app proposes them from the hole spacing and names them by their width
   (4 m, 3 m, 2 m); you type a WLL for each. Are your spreaders' positions named by width on the plate, or by number
   (position 1, 2, 3)?
4. **Edit later:** should a gear already used once (or saved) open in the same window again from its card
   (*Edit…*), keeping its points? The prototype does not have this yet; it is cheap with 0605's `LO.read`.

## 9. Pictures (`img/`, the prototype on the web machine, 1000 px wide, invented test gear)

| File | Shows |
| --- | --- |
| `0606_01_empty.png` | the window just opened: step 1 open, the gear's view empty |
| `0606_02_hframe_proposed.png` | the H-frame read: 1 top + 4 bottom proposed, the page jumped to 4 WLL (red), footer with the WLL line |
| `0606_04_added.png` | a hole added by a click |
| `0606_05_keep_no_wll.png` / `0606_06_keep_ready.png` | Keep it before / after the WLL is typed |
| `0606_07_yoke_from_project.png` | door 2: the yoke taken from the project |
| `0606_08_adjust_positions_wll.png` / `0606_09_adjust_points.png` | the adjustable beam: three positions, a WLL each; its points (other positions dim) |
| `0606_10_keep_save_first.png` | Settings default = Save to my library: that button first |

`numbers.json` = the real-app test's 32 checks and times.
