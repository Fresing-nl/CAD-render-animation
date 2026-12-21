# 0746 – Surroundings first, the machine later

**Who:** worker · **Status:** done – 0.2.577 (branch `claude/charming-clarke-nmw4k1`) · **Branch:** `task/0746-surroundings-first` or the session's
**Started by:** lead, 15 Dec 2026 (the owner, 15 Dec 22:42: "Can I make a background map or workshop without a model imported?" – and he did, 23:07) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/maker_simple.py` (`_round_the_model`), `blender/maker_terrain.py` (`pad_off`, `fit_pad`, `make`'s pad), `blender/ui_maker_outdoor.py` (the pad's
line only), `blender/ui_top.py` (what is grey without a model, the header's count), `blender/tree.py` (`model_count`), `blender/ops_make.py` (the "Import a model first" gate), the
after-import step in `blender/ops_import.py`, the refresh call in `blender/maker_cranes.py` / `maker_doors.py`; new `tests/test_surroundings_first.py`
**Not:** `view_nav.py`, `view_whole` (0747); the crane page (0748); saving a workshop or an outdoor area for reuse (0625a – d, 0634)
**Waits for:** nothing

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## Goal

Start with the place: make a workshop or a piece of land in an empty project, render it, and bring the machine in later – it then stands
where it should.

## Today (read in the code of 0.2.568; seen in the owner's pictures where it says so)

- Fresing > Surroundings maker… opens without a model; Make the workshop and Make terrain work.
- **The app contradicts itself (owner's picture):** the side panel says "Import a model first – 1 Import. Then tabs 2–8 light up" with tabs 2 – 8 grey, while the row
  **1 Import says "3 models"**. The three are the workshop's doors and the two cranes: they are model roots (`build.PROP_ROOT`, see
  `maker_workshop.NOT_MACHINE`), but `scene.fresing.model_count` is only written by `tree.rebuild`, which neither the doors nor the cranes call.
  So the cranes' joints and lead motions cannot be reached in 4 and 6 – and "Lift and move" tells him to play it.
- The workshop is drawn from its corner at the origin when there is no model; a model imported later lands in that corner.
- Make terrain without a model makes no pad. After the import `pad_off` returns False without a pad, so the page says
  **"The machine stands on its level pad"** – there is none.
- Make > Picture / Video say "Import a model first".

## Do

1. **One answer to "is there something to work with".** A project with only surroundings is not empty: doors and cranes light up the tabs that can do something with them (4 Motion, 5
   Scene & Render, 6 Animation, 7 Render queue); what needs a machine stays grey with its reason. **1 Import counts machines only** ("no model yet"), never doors or cranes. List
   every `model_count` gate (about 20, `grep model_count fresing_render/blender`) in the report with what it should ask: a machine, or anything at all.
2. **The workshop without a model is made round the origin** (its middle at 0, 0), so a model imported "on the floor, centred" stands inside. A workshop that exists is never moved.
3. **The first machine imported into a project with a terrain gets its pad by itself**, in the import's own undo step; a pad the user has is left alone. The line says what is true: no pad yet / on its pad / moved off it.
4. **After that first import into a project with a workshop** the message says where the machine stands and names **Place the machine** when it is not inside a room.
5. **Picture and Video without a machine:** allowed when there is a workshop, a terrain, a house or a background with something in it. The camera frames that. An empty project keeps today's sentence. The
   other outputs (3D page, instructions, exploded views, product video) keep "Import a model first".
6. The card "What's next" in a project with only surroundings: "Next: 1 Import – bring in the machine, or render the place as it is".

## Done when

- `tests/test_surroundings_first.py`: empty project → workshop → import → the model is inside the hall; empty project → terrain with a hill in the
  middle → import → level pad under the model, Ctrl+Z takes both away; the counts; every gate of point 1
- the real app: the same two ways by clicks, one picture of a workshop alone – look at each picture
- a project with a model behaves exactly as before (its tests unchanged and green)
- the guide (`040-surroundings-maker.md`, `090-outdoor-terrain.md`: "Start with the place"), a guide question ("workshop without a model"), tooltips, function entries `changed="next"`, a PC-check line
  `maker.without_model`, `changes/0746.md`; nothing new saved in projects
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

**What changed.** One answer to "is there something to work with": the new `blender/surroundings_first.py` – a
*machine* is a model root that is not the workshop's doors or cranes (`maker_workshop.NOT_MACHINE`); a *model* is any
model root (doors and cranes count); a *place* is a workshop, a terrain, a house or a background with something in it.
`SECTION_NEEDS`: 2 Structure, 3 Looks, 8 Lifting plan need a machine; 4 Motion, 6 Animation a model (doors and cranes
light them up); 5 Scene & Render and 7 Render queue anything. Make's outputs: Picture, Animation and the queue need
anything, the rest a machine (`output_ok` / `output_why`). 1 Import's state counts machines only ("no model yet"
beside a place). `tree.count_models` keeps `model_count` right when doors / cranes are made or removed. A workshop
made without a machine is drawn round the world's middle (an existing one is never moved). The first machine imported
into a project with a terrain gets the level pad (`after_import` → `maker_terrain.fit_pad`) inside the import's own
undo step; a pad the user already has is left alone and the message names Fit the pad. With a workshop the message
says which room the machine stands in, or names Place the machine. The pad line says: no pad yet (the first machine
gets one) / Fit the pad makes one / on its pad / moved off it / a pad, no machine yet. Without a machine the camera
frames the place (`cameras._points`). The 3D page, product video, turntable, instructions and exploded views stay
"Import a model first". What's next: "Next: 1 Import – bring in the machine, or render the place as it is." Nothing new
is saved in projects (no property added).

**The `model_count` gates** (33 files read; what each asks now):
- changed to *anything*: 5 Scene & Render (`ui.py` poll), 7 Render queue (`ui_motion.py`), Make's strip and header
  (`ui_top.py`), Make's output window (`ops_make.py` → `output_why`), the section tabs (`ui_top._own_poll`).
- changed to *a machine*: 2 Structure and 3 Looks (`ui.py`), the What's next jobs, the Set-up window button
  (`ui_top.py`), 1 Import's state (`ui.py`), product video (`ops_product_video.py`), turntable and its estimate
  (`ops_scene.py` × 2), assembly instructions (`ops_instructions.py`), exploded views (`ops_xviews.py`).
- left as they are (they need a model, doors and cranes are one, or they only act on parts that exist): the lessons'
  done checks (basics, lay, mill, weather, crane), `ops_motion._has_model`, `ops_sales` / `sales.py`, `parts_list`,
  `ops_callouts`, `ops_paths`, `ops_spool`, `ops_panels`, `ops_flex`, `ops_tracks`, `ops_section`, `ops_screens`,
  `ops_decals`, `ops_fade` × 2, `ops_drawn`, `ops_welds` × 2, `vessel_motion`, `handlers.py`, `context_menu.py`,
  `email_clip.py` / `ops_video.py` (the e-mail clip), `ui_screens.py` (tests), `ui.py`'s `_has_model` inside the
  section bodies.

**Tested** (web machine, Intel Xeon 2.1 GHz, 4 cores): `tests/test_surroundings_first.py` 10 tests (workshop → import
inside; outside the hall → Place the machine; terrain with a hill → import → level pad; the user's pad left alone;
doors never get a pad; empty project keeps today's words; the gates of point 1; the camera frames the workshop; REAL
Ctrl+Z in a background Blender takes model and pad away in one step, redo brings both back, the hill stays) – 68 s.
Real app `tools/ui_test_surroundings_first.py` (13 checks, ~95 s): workshop alone, sections, Make, What's next,
picture, import inside; File > New, terrain + hill, import → pad. Pictures looked at: the hall alone round the middle;
the crane standing level on its pad. PC-check line `maker.without_model` 8.3 s (picture: the hall alone, framed).
Expected test changes: `test_maker_simple` (the hall now round the origin), `test_ops_maker_terrain` (the pad line no
longer says "stands on its pad" with no model). Guide: 040 "Start with the place", 090 the pad and a link; search words,
two guide questions.

**Open points.** Edits outside the brief's Area (needed for point 5 and the gates): `ui.py`, `ui_motion.py`,
`cameras.py`, `ops_product_video.py`, `ops_scene.py`, `ops_instructions.py`, `ops_xviews.py`. 8 Lifting plan's
section has no poll of its own: its tab is grey without a machine, its body shows its own "no load" text as before. The
main 3D view is not moved to the new hall (task 0747's view_whole); the real-app test frames it itself for its picture.
The real-app test waits for the old maker window to close after File > New (once it opened no new window).

**Runs:** one `[full run]` (green after the merge of main), the catch-up of 0.2.577 ran full: real-app `switch` (0647)
red – it fails the same way locally on main's own code, red on three attempts, the third "re-run failed jobs" green –
and real-app `from_project` (0625c, merged the same hour) red because of THIS task: its saved workshop's door now
counts as a model; its check now compares machines (`surroundings_first.machine_count`), 24/24 locally; one push,
then green. Main's docs run published 0.2.577.
