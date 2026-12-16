# 0746 – Surroundings first, the machine later

**Who:** worker · **Status:** running (branch `claude/charming-clarke-nmw4k1`) · **Branch:** `task/0746-surroundings-first` or the session's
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

_Not started._
