# Prep 0579d – the Screen step on 0585g's registry: design

**Prep session, 13–14 Dec 2026, Claude Code on the web (4 cores, no graphics card).** Draft for the lead; nothing here
changes the order of tasks or the owner's picks (0579 picks 10 and 13).

## Results first

- **The design works on 0585g's registry with one small addition:** three optional hooks on `steps.Kind` –
  `after(scene, anim, blocks, warnings)` (once per Build, after the markers), `cleared(scene)` (Stop) and
  `retimed(scene, b)` (a step's time changed while built). The registry had no place for "keys made once from all
  steps of a kind" (Weather and Vessel work still do that by name in `animation._bake`). 9 lines in `animation.py`.
- **Prototype on two branches (never merged):**
  - `prep/0579d-on-0585g` (from 0585g's branch, 8bd73c3cc; 0585g has since moved only `tools/colour_inventory.py`) –
    the shape the real task should take: `blender/steps/screen.py` (kind `SCREEN`, number 17) +
    `blender/ops_screen_steps.py` (the window's "When"). **This is the one to take from.**
  - `prep/0579d-screen-step` (from `main` fccccf3b5) – the same work before 0585g, with `kind ==` branches; kept only
    as a record.
- **Tests (bpy module, web machine):** `tests/test_screen_step_prep.py` 11 / 11 – among them a **Cycles render read-back
  of the test video's frame code on 7 / 7 frames** (13, 20, 38, 50, 63, 64, 80: play, pause, go on, the frames right
  at a step) and every frame 1 … end compared with a hand-worked expectation from the markers. With the kind added,
  0585g's own `test_step_kinds_0585g.py` 8 / 8 (three of its freeze checks needed the new kind written in – below),
  **its dump of the 17 old kinds is unchanged** (settings, labels, list rows, step boxes, Build's warnings and keys on
  16 tour sets); `test_screens.py`, `test_screens_window.py`, `test_screens_core.py`, `test_compat_fields.py`:
  85 / 85.
- **Costs (web machine, bpy module, `measure.py` → `numbers.json`):** Build's extra work for 8 screens × 60 steps
  0.13 s (keys 0.10 s); 1 screen × 10 steps 0.009 s. Stop ≤ 0.015 s. One "what does it show at frame f" 0.03–1.9 ms.
  A step's label on a 100,000-object file: 0.008 ms with a kept name map (a pass over the file's screens: 227 ms –
  never per redraw).
- **One trap found:** 2,329 of 30,005 typed start times (0.00 … 60.00 s in 0.01 s steps × 24 / 25 / 30 / 50 / 60 fps) land one frame
  apart between Build's marker (`animation.frame_of` = `1 + round(s × fps)`, Python's banker's rounding) and the core's
  own `frame_of` (`floor(x + 0.5)`). The screen would change one frame after its marker. **The step's event time is
  made from Build's frame** (`(frame_of(anim, b.start) − 1) / fps`), so the core lands on the marker exactly
  (test `test_the_screen_changes_on_the_markers_frame_not_one_later`).
- **0579f is possible without new keys:** a hold of all screens = a simple-expression driver on each screen's offset
  (`"<held offset + first> - frame"`), which wins over the keys and goes away without touching them (proved in
  `test_a_hold_over_the_keys_for_0579f`: frame 29 held at frames 30 and 70, back to 69 when removed, keys the same).

## What the step does (as built in the prototype)

- **Settings** (one step, no length): which screen · **Does**: Play from mm:ss · Pause · Go on · Show a picture ·
  Standby · Off · for Play: **From** (mm:ss) and **Speed** (0.25 – 4). It is instant (`instant_always`, Lasts row
  hidden, `new_duration` 0); one grey line in the box always ("Plays until the screen's next step", or the problem –
  the panel stays still).
- **The plan of a screen** = its start state (the row's Start, as 0579b) as the first event, then the steps of the
  **built** animation that name it, in time order (`screens.plan_of(scene, item, anim=<built>)`). Nothing built: the
  start alone (as today). So the Screens window's picture, a still render and the keys always agree.
- **Build** (`after` hook, after the markers): every screen's keys written once from its whole plan (`screens.write_keys`
  → `write_plan_keys`, 0579b0's), plus warnings: a step whose screen is gone, Play / Go on with no video ("shows its
  standby picture"), Show a picture with no still ("shows its standby picture"), Play from past the video's end.
  The event for Play / Go on without a video and Picture without a picture is written as Standby – the render shows
  what the warning says.
- **Stop** (`cleared` hook): every screen's keys from its start alone again.
- **A step changed while built** (Does, From, Speed, the screen, its start, on / off): its screen's keys are written
  again at once (`retimed` hook + the fields' `update=`), so the view shows the change without a new Build. *Today a
  time change sets the animation STALE as well (unchanged) – question L1.*
- **A new step** (`add` hook / "Add a step here"): starts at the playhead's time (start rule At); picks the screen
  the window shows (or the first); **Does** guesses the useful one: the screen plays there → Pause; paused there →
  Go on; else Play from 0:00.
- **Label** (list row, time-line marker): `<screen name>: play from 0:03 × 2` · `: pause` · `: go on` · `: picture` ·
  `: standby` · `: off`; `Screen ?: …` when its screen is gone. The name comes from a kept key → name map
  (stamp = screens count, a generation raised on rename, `len(bpy.data.meshes)`; forgotten on undo / redo / load).
- **The Screens window's "When"** (replaces 0579b2's grey line): "When – in '<built or active animation>'", "0:00 At
  the start: <start state>", then one row per step: a time button that jumps there (frame + selects the step in
  6 Animation), its words, a remove X; the open step's fields under its row; "Add a step at m:ss"; "N more in other
  animations"; a hint when nothing is built ("Build & play to see the steps on the screen"). Text dump of the box and
  the window: `box_text.txt`.

## Files

| File | Change | Shared? |
| --- | --- | --- |
| `fresing_render/blender/steps/__init__.py` | 3 optional fields on `Kind` + their lines in the docstring | **0585g's registry** – after 0585g is merged |
| `fresing_render/blender/animation.py` | `_bake`: after the markers, `kind.after(...)` for every kind that has one; `clear_keys`: `kind.cleared(scene)` when it was built; `timing_changed`: `kind.retimed(scene, b)` after the `_BAKING` check (9 lines) | **core shared → full run** |
| `fresing_render/blender/steps/screen.py` | **new** – the kind (`KINDS =`), plan events, label, box, add, after / cleared / retimed, the name map. Imports only the registry at its top (`core/screens` through a small lazy proxy, `bpy` inside functions) | own |
| `fresing_render/blender/ops_screen_steps.py` | **new** – `fresing.screen_step_add`, `_jump`, `_remove`; `draw_when` for the window; `CLASSES` (found by 0585e's registry) | own |
| `fresing_render/blender/props.py` | **appended** to `FRAnimBlock` (after its last field): `scr_key`, `scr_pick`, `scr_do`, `scr_at`, `scr_speed`; their `update=` / get / set functions defined above the class (CLAUDE.md §8) | shared, additions only (lane) |
| `fresing_render/blender/screens.py` | `plan_of(scene, item, anim=<built>)` adds the step events; `write_keys(..., anim=, built=)`; the name map forgotten on rename / undo / redo / load | Screens lane |
| `fresing_render/blender/ui_screens_window.py` | the "When" grey line → `ops_screen_steps.draw_when` | Screens lane |
| `tests/data/compat/fields.json` | `SCREEN: 17` in `FRAnimBlock.kind`; the five fields recorded and marked | shared (record + mark) |
| `tests/test_step_kinds_0585g.py` | 15 → 16 kind files; `SCREEN` instant and `new_duration` 0; "every kind bakes" → `bake or after`; the dump test compares the 17 kinds it holds and only the settings its file has (the new fields are appended) | 0585g's test |
| `tests/test_screen_step_prep.py` → `tests/test_screen_step.py` | the 11 tests | new |
| visible (P2): `tour_sets/operator.py`, `pccheck/lines/scene.py`, `core/functions/animation.py` (+ `scene.screens_window`'s entry), `docs/guide/110-animation.md`, `docs/guide/100-scene/140-props.md`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`, `tests/test_client_view_frozen.py` (only if the jump stays allowed in the Client view – L3) | see the brief | append-files |

## Saved fields (`fields.json` kinds)

| Field | Type | Kind | Note |
| --- | --- | --- | --- |
| `FRAnimBlock.kind` item `SCREEN` | enum number **17** | choice | next free; never renumbered |
| `FRAnimBlock.scr_key` | String | choice | the screen's own key (0579b0's `FRScreen.key`), not its name |
| `FRAnimBlock.scr_pick` | Enum, get / set | derived | the drop-down over `scr_key`; stores nothing |
| `FRAnimBlock.scr_do` | Enum PLAY 0 · PAUSE 1 · GO_ON 2 · PICTURE 3 · STANDBY 4 · OFF 5, default PLAY | choice | the ids are `core.screens`' own action words |
| `FRAnimBlock.scr_at` | Float, TIME_ABSOLUTE, ≥ 0 | choice | Play from (s) |
| `FRAnimBlock.scr_speed` | Float 0.25 – 4, default 1 | choice | |

No `FORMAT` raise (before the baseline; only additions). No load-time upgrade. The keys themselves are derived (written
at Build, again at Stop, again at load by 0579b's `KEYS_STAMP` handler when fps / first frame changed – it now writes
from the built animation's plan by default, so it keeps the steps).

## Interfaces

```python
# blender/steps/__init__.py (0585g) – three new optional hooks
after:   Optional[Callable] = None   # after(scene, anim, blocks, warnings): once per Build, after the markers; blocks =
                                     # this kind's steps that are on (also an empty list); append warning strings
cleared: Optional[Callable] = None   # cleared(scene): Stop / Build's own clear of a built animation
retimed: Optional[Callable] = None   # retimed(scene, b): a step of this kind got another start or was switched on / off

# blender/steps/screen.py
KINDS = (Kind("SCREEN", 17, "Screen", "<tooltip>", "FILE_MOVIE", instant_always=True, new_duration=0.0,
              label_of=label, draw=_draw, add=_add, after=bake_all, cleared=after_clear, retimed=changed),)
events(scene, anim, item) -> list[core.Event]   # the steps of `anim` naming `item`, at Build's frames
built_anim(scene) -> FRAnimation | None          # the animation whose keys stand (scene.fresing.anim_baked)
screen_of(b) -> (part, FRScreen) | (None, None)
name_of(key, scene) -> str                       # kept map; forget() drops it
init(scene, anim, b, at=None, key="")            # a new step's guesses (see above)
problem(b) -> str                                # "" or the one line the box shows
steps_of(scene, anim, key) -> [(index, b)]       # the window's rows, in time order
changed(scene, b)                                # a field's update: its screen's keys again when built

# blender/screens.py (0579b0's API, two arguments more)
plan_of(scene, item, anim=<built>) -> core.Plan  # start event + events(scene, anim, item)
write_keys(item, scene=None, anim=<built>, built=True)   # built=False: the start alone (Stop)

# blender/ops_screen_steps.py
fresing.screen_step_add(key)          # a Screen step at the playhead in the active animation
fresing.screen_step_jump(anim, index, key)   # frame_set to the step's frame, selects it in 6 Animation
fresing.screen_step_remove(anim, index)
draw_when(layout, context, item)      # the window's "When"
```

## Split into pieces

The task is small (prototype: ~550 lines of app code, ~330 of tests). The study's "API first, then 3–5 pieces" fits
as **one worker task with three pieces**, P1 and P2 running side by side after P0 (subagents in one session, one owner
per file), or two tasks if the lead prefers (P0 + P1 = 0579d, P2 = a Sonnet task after it):

| Piece | Files (owner) | Model · effort |
| --- | --- | --- |
| **P0 – the step** (API) | `steps/__init__.py` (hooks), `animation.py` (3 call sites), `steps/screen.py`, `props.py` (fields), `screens.py` (plan / keys / map), `fields.json`, `test_step_kinds_0585g.py`, `tests/test_screen_step.py` | Opus · High |
| **P1 – the window's "When"** | `ops_screen_steps.py`, `ui_screens_window.py`, its tests in `tests/test_screen_step_window.py` | Opus · Medium |
| **P2 – visible** | tour stop, PC-check line, function entry, guide sections, search words, guide question, tooltips | Sonnet · Medium |

An independent tester (did not write the code) on P0 is worth it: Build / Stop / live edits / renamed and removed
screens / two animations / fps changes after Build / the render queue's background copy.

## Risks

1. **The registry hooks are 0585g's file.** If 0585g merges with another hook design, adapt; if 0585g is still
   running when 0579d starts, 0579d waits (TASKS.md already says "after 0585g").
2. **Full run.** `animation.py` is a core shared file: P0's `[full run]` is unavoidable; P1 / P2 are lane runs.
3. **Item references.** `FRScreen` items live in a collection on the mesh (or object): never hold one across an add
   (CLAUDE.md §8 – the measuring script crashed Blender twice in `movie_info` until it kept keys instead). The step
   stores the key and looks the item up each time.
4. **Big files.** `screens.all_screens` costs 44 ms at 25,000 objects, 227 ms at 100,000; `screens.find` 24 / 109 ms.
   Nothing per redraw may call them: the label goes through the kept map (0.008 ms). Build calls `all_screens` once.
   *Screens-lane finding outside 0579d:* `ui_screens.rows` / `_signature` cost ~15 ms per redraw at 100,000 objects
   (`len(bpy.data.objects)` 2.6 ms, `objects.get` 9.7 ms) – a follow-up for the lane.
5. **Rounding** – solved as above; any new code that turns a step time into a frame uses `animation.frame_of`.
6. **0585g's freeze tests** must take the new kind (four small edits, listed in Files); its dump file stays as it is.
7. **The KEYS_STAMP handler** (0579b) rewrites keys when fps / the first frame changes; with `plan_of`'s default it now
   writes the built animation's steps too (tested in the prototype only indirectly – P0 adds a test).
8. **The render queue** builds again in its background copy: the `after` hook runs there the same way (Build is
   Build). P0's independent tester should run one queued still through `tests/screens_queue_child.py`'s pattern.
9. **Model update:** the step keeps `scr_key`; 0579b0's carry-over keeps a screen's key – P0 adds a test that a step's
   screen survives a model update.

## Questions

**For the owner** (the lead asks; the prototype's answer in brackets):

- **O1 – Show a picture:** one still per screen (the screen's own picture, 0579b3), or a picture per step? [one per
  screen – the step says "picture", the window sets it; a picture per step is an addition later]
- **O2 – Not built:** when nothing is built, should the screens already follow the *active* animation's Screen steps
  in the view and in a still render? [no – only a built animation's steps; the start state otherwise. Simpler, and the
  same as joints' keys]

**For the lead:**

- **L1 – Stale:** a Screen step's time edited after Build moves the screen at once (live keys) – should it still mark
  the animation stale ("Build again")? [the prototype leaves 0585g's / today's behaviour: stale on a time change, not on
  Does / From / Speed]
- **L2 – Hooks:** take the three hooks into 0585g's registry in 0579d (as here), or as a tiny task before it?
  Weather and Vessel work could move onto `after` later (not in 0579d).
- **L3 – Client view:** the prototype marks `screen_step_jump` `fr_client_view` (it only moves the time line). The
  window is not shown in the Client view today, so drop it (no change to `test_client_view_frozen.py`) unless 0579f
  wants it.

## What 0579f needs from 0579d

- Nothing new in the keys: **Pause screens** = for every screen a simple-expression driver on
  `nodes["Video"].image_user.frame_offset` (`"<offset at the held frame + first> - frame"`), removed to go on. Never
  saved: remove the drivers in `save_pre` (and put them back in `save_post`) and at `load_post`; a Build or Stop while
  held removes them first.
- `fresing.screen_pause_all` with `fr_client_view = "..."` in its class (0585c) and its line in
  `test_client_view_frozen.py`.
- `screens.plan_of(scene, item)` / `shows(scene, item, frame)` already give the held frame's picture for the window.

## Measurements and files here

- `measure.py` → `numbers.json`: Build / keys / one "shows" / Stop for 1 × 0, 1 × 10, 1 × 60, 8 × 10, 8 × 60 screens ×
  steps (test_decals_a, draft; bpy module, web machine, 4 cores).
- `measure_lookup.py` → `numbers_lookup.json`: `all_screens` / `find` on 25,000 and 100,000 objects (empties + the
  test model) and the label with the kept map.
- `box_text.py` → `box_text.txt`: the step box and the window's "When" as text (5 steps on one screen).
- `rounding.py`: 0.00 … 60.00 s at 24 / 25 / 30 / 50 / 60 fps, 2,329 of 30,005 one frame apart (plain Python).
