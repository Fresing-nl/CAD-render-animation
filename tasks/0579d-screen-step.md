# 0579d – Screens S4: the Screen step + the Screens window's "When"

**Who:** worker · **Status:** done (14 Dec, 0.2.526) · **Branch:** `claude/pensive-wright-3n40c2`
**Started by:** lead, 14 Dec 2026 (study 0579 pick 10; prep `tasks/0579d_prep/`; prototype on `prep/0579d-on-0585g`)
**Model:** Opus · effort High – **one session**: P0 yourself first, then P1 (Opus · Medium) and P2 (Sonnet · Medium) as
subagents (CLAUDE.md section 2 "Subagents"), one owner per file as listed below
**Area:** `blender/steps/screen.py` (new), `blender/ops_screen_steps.py` (new), `blender/steps/__init__.py` (three
optional hooks), `blender/animation.py` (three call sites), `blender/props.py` (fields appended to `FRAnimBlock`),
`blender/screens.py`, `blender/ui_screens_window.py`, `tests/data/compat/fields.json`, `tests/test_step_kinds_0585g.py`;
P2: the tour set "operator", `pccheck/lines/scene.py`, `core/functions/animation.py`, two guide files, search words

## Lead's review (14 Dec 2026)

- **The owner (14 Dec, ★):** O1 – one still picture per screen (a picture per step later, if he asks); O2 – only a
  **built** animation's Screen steps move the screens; not built = the start state.
- **L1:** keep today's rule – a step's time change marks the animation stale ("Build again"); Does / From / Speed do
  not. **L2:** the three hooks go into 0585g's registry in this task. **L3:** no `fr_client_view` on
  `screen_step_jump` (the window is not in the Client view; 0579f may add it).
- The prototype read 0585g at 8bd73c3cc; 0585g merged as 0.2.524 (14 Dec 09:29) – re-check every name against `main`.

**Running beside it (14 Dec) – the four app tasks of this wave:** 0579d (`blender/steps/`, `animation.py`, `props.py` `FRAnimBlock`, screens), 0584c (merge tools: `tools/stamps.py`, `ci_precheck.py`, `tour_versions.py`, CLAUDE.md), 0585f (`prefs.py`, `ui_settings.py`, the General / Look pages' feature modules), 0621f (`ui_maker_looks.py`, `pccheck/lines/scene.py`, `core/functions/scene.py`, the dumps) – no shared code file between them; the shared dumps (`tests/data/*dump*.json`, `tour_versions.json`, `guide_questions.json`): whoever merges second merges `main` and records them again. **If 0584c merges before your claim, follow the paste line in its report** (`since="next"`, `tools/stamps.py --land`). Findings only beside it: 0669, 0670, 0676, 0679, 0680.


## Goal

A **Screen step** in 6 Animation: at a moment of the video a screen on the model plays from a time in its video,
pauses, goes on, shows its picture, goes to standby or off. Build writes every screen's keys from all its steps;
Stop puts the screens back to their start. The Screens window shows each screen's steps under "When" – jump to one,
change it, remove it, add one at the playhead.

## Background

- Study 0579 §6 and pick 10 ("a Screen step now: play from, pause, go on, picture, standby, off"); the screen and its
  keys are 0579b0's (`blender/screens.py`: `plan_of`, `write_plan_keys`, `write_keys`, `shows`; `core/screens.py`:
  `Plan`, `Event`, `plan_keys`). The owner's answer 4 of 0579b: one still picture per screen.
- **0585g** made the step kinds a registry: one file per kind in `blender/steps/` with `KINDS = (Kind(...),)`, the
  next free number, fields appended to `FRAnimBlock`, no `kind ==` branch in `animation.py` / `ui_motion.py` /
  `ops_motion.py`, a kind file imports only the registry at its top.
- **The prototype** (`prep/0579d-on-0585g`, read with `git show origin/prep/0579d-on-0585g:<file>`, never merge it)
  has all of P0 and P1 working on 0585g's branch, with 11 tests (a Cycles read-back of the frame code 7 / 7). Take
  from it: `fresing_render/blender/steps/screen.py`, `fresing_render/blender/ops_screen_steps.py`, the diffs of
  `steps/__init__.py`, `animation.py`, `props.py`, `screens.py`, `ui_screens_window.py`, `tests/data/compat/fields.json`,
  `tests/test_step_kinds_0585g.py`, and `tests/test_screen_step_prep.py` (rename it `tests/test_screen_step.py`).
  Re-check every name against `main` first – the prototype read 0585g at 8bd73c3cc and `main` at fccccf3b5.
- DESIGN.md has the rules (start state = the first event; events at **Build's** frame, `(animation.frame_of(anim,
  b.start) − 1) / fps` – the core's own rounding lands 1 frame late on 2,329 of 30,005 typed times; the built
  animation's steps only; live keys when a step changes while built; the kept name map), the saved fields with their
  `fields.json` kinds, the costs and the risks.

## The pieces

```
P0 the step (alone) ──► P1 the window's "When" ∥ P2 visible
```

### P0 – the step (Opus · High)

Owns: `steps/__init__.py`, `animation.py`, `steps/screen.py`, `props.py`, `screens.py`, `fields.json`,
`test_step_kinds_0585g.py`, `tests/test_screen_step.py`.

- Three optional hooks on `steps.Kind`: `after(scene, anim, blocks, warnings)` – once per Build after the markers,
  with this kind's steps that are on (also an empty list); `cleared(scene)` – Stop / Build's own clear of a built
  animation; `retimed(scene, b)` – a step of this kind got another start or was switched on / off. Their call sites in
  `animation._bake`, `clear_keys` (inside `if was_baked`), `timing_changed` (after the `_BAKING` check). (L2: or a tiny
  task before.)
- `steps/screen.py`: kind `SCREEN`, **number 17**, icon `FILE_MOVIE`, instant, `new_duration` 0; label
  `<screen name>: play from 0:03 × 2` · `: pause` · `: go on` · `: picture` · `: standby` · `: off`, `Screen ?: …` when
  the screen is gone; the box: Screen, Does, (Play:) From and Speed, one grey line always (the panel stays still), a
  "Screens…" button; a new step's guesses (start at the playhead; the screen plays there → Pause, paused → Go on, else
  Play from 0:00); Build's warnings (screen gone, no video, no still picture, From past the video's end).
- Fields at the end of `FRAnimBlock`: `scr_key` (choice), `scr_pick` (get / set, derived), `scr_do` (PLAY 0 … OFF 5,
  choice), `scr_at` (choice), `scr_speed` 0.25–4 (choice); `update=` functions above the class.
  `tools/compat_fields.py --record`, then mark them – before the claim.
- `screens.plan_of(scene, item, anim=<built>)`, `write_keys(item, scene, anim=, built=)`; the label's name map
  forgotten on rename / undo / redo / load. Nothing that runs at a redraw calls `screens.all_screens` / `find`
  (227 / 109 ms at 100,000 objects).
- 0585g's freeze tests take the new kind: 16 kind files, `SCREEN` instant, `new_duration` 0, "every kind bakes" →
  `bake or after`, the dump test compares the 17 kinds its file holds and only the settings in the file (its dump file
  is not recorded again).
- Tests (from the prototype + new): kind 17 and the old numbers; every frame against the markers; the change on the
  marker's frame; Stop; live edits; screen gone; a new step's guesses; the Cycles read-back; the label after rename /
  remove; **new:** an fps change after Build keeps the steps (0579b's KEYS_STAMP handler); a step's screen kept through
  a model update; two animations – only the built one's steps; the render queue's background copy renders a step
  (as `tests/screens_queue_child.py`).
- An **independent tester** (did not write it) on P0: Build, Stop, Undo after an edit, a screen removed and added
  again, two screens on one part used twice.

### P1 – the window's "When" (Opus · Medium)

Owns: `ops_screen_steps.py`, `ui_screens_window.py`, `tests/test_screen_step_window.py`.

- `fresing.screen_step_add(key)` (a step at the playhead in the active animation), `fresing.screen_step_jump(anim,
  index, key)` (frame of the step, selects it in 6 Animation), `fresing.screen_step_remove(anim, index)`; `CLASSES`.
  Tooltips in the style guide. L3: no `fr_client_view` unless 0579f wants it.
- `draw_when(layout, context, item)` replaces 0579b2's grey line: "When – in '<animation>'", "0:00 At the start: …",
  a row per step (jump button m:ss, words, remove X), the open step's fields under its row, "Add a step at m:ss",
  "N more in other animations", a hint when nothing is built.
- Real-app check: `tools/ui_test_screens_window.py` gets the "When" rows (a click on a time moves the playhead).
  Picture of the window for the guide (`tools/guide_screens.py`, `FRESING_WORKSPACE_START="All functions"`).

### P2 – visible (Sonnet · Medium)

Owns: `blender/tour_sets/operator.py`, `pccheck/lines/scene.py`, `core/functions/animation.py`, `docs/guide/110-animation.md`,
`docs/guide/100-scene/140-props.md`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`.

- Tour stop `screen_step` in the set "operator" (after `screen`, `order=` between): the panel's screen plays from 0:03
  at 1 s, pauses at 2 s; "what you should see" names the frame code at two frames; `check` = the frame code read from
  the keys. Version fields (`since=`, the set's `changed=`, `tools/tour_versions.py --record`).
- PC-check line `scene.screen_step` (`modes=(F,)`): Build an animation with Play / Pause / Off steps on the test panel,
  a small render at two frames, `ctx.picture`; raise with a plain reason when the frame code is wrong.
- Function entry `animation.screen_step` (family animation, panel `FRESING_PT_animation`, button
  `fresing.block_add`, guide `screen-step`, tour, PC-check line, `since=`); `scene.screens_window` gets the "When"
  in its title / `changed=`.
- Guide: section `<a id="screen-step"></a>` in 6 Animation (what each Does means, "it lasts until the screen's next
  step", Build & play to see it); the Screens window section gets "When". A search-words line ("play / pause the
  video on the screen"); a question in `guide_questions.json` (top 3).
- Lesson: none (screens are not on the crane or mill sets).

## Design (worker, 14 Dec – the split for the subagents)

- **P0 done by the worker** (commit `fd775ca` on `claude/pensive-wright-3n40c2`): the prototype taken onto `main` as
  0.2.524 (every name checked), `fields.json` recorded + marked, 4 new tests (fps change, model update, two animations,
  the queue's copy – `tests/screen_step_queue_child.py`). Interface as DESIGN.md "Interfaces".
- **P1 (subagent, Opus)** owns `blender/ops_screen_steps.py`, `blender/ui_screens_window.py`,
  `tests/test_screen_step_window.py`, `tools/ui_test_screens_window.py`, the window's guide picture in `docs/img/`.
  L3: no `fr_client_view` on `screen_step_jump`.
- **P2 (subagent, Sonnet)** owns `blender/tour_sets/operator.py`, `pccheck/lines/scene.py`,
  `core/functions/animation.py` + `core/functions/scene.py` (only `scene.screens_window`'s entry),
  `docs/guide/110-animation.md`, `docs/guide/100-scene/140-props.md`, `docs/SEARCH-WORDS.md`,
  `tests/data/guide_questions.json`. Version stamps `since=` / `changed=` = "next" placeholder `0.2.999`, set by the
  worker at the claim.
- **Independent tester (subagent, did not write it)** writes `tests/test_screen_step_independent.py` only.
- The worker keeps `steps/screen.py`, `animation.py`, `props.py`, `screens.py`, `steps/__init__.py`, TASKS.md,
  versions, CHANGELOG, `tour_versions.json`.

## Done when

- [ ] A Screen step in 6 Animation (kind 17), its six actions, its box and label; Build keys every screen from all its
      steps, Stop puts them back; a change while built moves the screen at once
- [ ] The Screens window's "When": rows, jump, remove, add at the playhead
- [ ] The old 17 step kinds unchanged (0585g's dump test green); `fields.json` recorded and marked
- [ ] Tests added (P0, P1); the independent tester's findings fixed or listed
- [ ] (UI) screenshots of the step box and the window checked
- [ ] Tour stop, PC-check line, function entry, guide sections, search words (P2); version fields
- [ ] One `[full run]` green (P0 edits `animation.py`), then the claim, catch-up, merge, release
- [ ] Report below filled in

## Not in this task

- Client view Pause screens (0579f – DESIGN.md "What 0579f needs" has the hold), lead-motion pages per stop (later),
  the 3D page's video (0579g).
- A picture per step (O1 – later, if the owner wants it).
- Weather / Vessel work onto the `after` hook (a cleanup later).
- The Screens panel's ~15 ms per redraw at 100,000 objects (`ui_screens.rows`) – a Screens-lane follow-up.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker, one session with 3 subagents), 14 Dec 2026.

**What changed:**
- **The Screen step** (`blender/steps/screen.py`, kind `SCREEN` number 17, instant): Play from m:ss (Speed) · Pause ·
  Go on · Show a picture · Standby · Off; its box (Screen, Does, From / Speed, one grey line always, Screens…), its
  label (`<screen>: play from 0:03 × 2`, `Screen ?: …`), a new step's guesses. Fields appended to `FRAnimBlock`
  (`scr_key`, `scr_pick` derived, `scr_do`, `scr_at`, `scr_speed`), recorded and marked in `fields.json`.
- **Registry hooks** (`steps/__init__.py`, L2): `after` (Build, after the markers), `cleared` (Stop), `retimed`.
  **Changed from the brief:** `retimed(scene, a)` takes the animation, not the step, and is called by the new
  `animation.steps_changed(scene, a)` from `timing_changed` (once, not inside `resolve_times`), Remove step and Move
  step (`ops_motion.py`, 2 lines, no `kind ==`): a removed or moved step's screen follows at once (tester finding 3).
- `screens.plan_of(..., anim=<built>)`, `write_keys(..., anim=, built=)`; events on the frame of Build's marker,
  counted from the scene's first frame at its frame rate (tester finding 4: a first frame changed after Build put
  every step 4 frames late).
- **Keys rewritten in place** (`screens._rewrite_curve`): the action and curves are kept and only the points written
  again. Every change used to make a new action, and Ctrl+Z after two edits **crashed** (memfile undo, as task 0565).
  This also crashed 0579b0's own row edits, 2 times in 4.
- **A loop wraps in its keys** (`core/screens._wrap_bounds`, `use_cyclic` off): Blender adds the offset after its own
  wrap, so a looping video past its end stood on its last frame (0579b0's too; seen in a Cycles read-back).
- The kept name map is dropped on add / remove of a screen (tester finding 2) and on rename / undo / redo / load.
- **The Screens window's "When"** (P1, `ops_screen_steps.py`): rows, jump (no `fr_client_view`, L3), remove, add at
  the playhead, the open step's fields, "N more in other animations", the hints; picture `docs/img/screens_window.png`.
- **Visible** (P2): tour stop `screen_step` (set operator), PC-check line `scene.screen_step` (Cycles read-back at two
  frames + Off dark), function entry `animation.screen_step`, `scene.screens_window` "when", guide sections
  `screen-step` and the window's When, a search-words line and a guide question.
- **Found by the full run, fixed:** `blender/screen_models._items` held `coll[0]` while `coll.add()` grew the list – a
  segfault in `copy_settings` on GitHub (CLAUDE.md §8; 0579e's code).
- Dumps written again: `functions_dump.json`, `pccheck_dump_0585d1.json`, `tour_dump_0585d3.json`; 0585g's step dump
  unchanged (its test compares the 17 old kinds).

**Tested and measured** (web machine, 4 cores, bpy module, test_decals_a + the test video):
- `test_screen_step.py` 15, `test_screen_step_window.py` 16, `test_screen_step_independent.py` 26 – all pass, among
  them Cycles read-backs of the frame code (7 frames; past the end with and without loop; the queue's background copy
  building and rendering a step) and undo in a child process.
- 0585g's `test_step_kinds_0585g.py` 8 / 8 (dump of the 17 old kinds unchanged); the screens, guide, functions, tour and
  compat tests 152 / 152.
- Real app `screens_window` 34 / 34 (here and on GitHub).
- **Subagents:** P1 (Opus) wrote the window part and its tests; P2 (Sonnet) wrote the tour, PC check, function and
  guide parts; the independent tester (Opus) wrote 26 tests and found 5 faults, 7 tests red. The worker fixed all of
  them: P0's files, `core/screens.py` and one line of the tester's loop case (its frame lay past the film's end).
- **Screenshots:** the window's picture was looked at. The step box was checked as text (the prep's `box_text.txt` and
  the window tests' recording layout), not as a real-app picture.
- **Runs:** two `[full run]`s, then the landing run of 0.2.526 (after 0584c's `stamps.py --land`; mode full, as `main`
  brought core files). It went green after 3 "re-run failed jobs" of one piece: the known flakes
  `test_drag_is_no_slower_with_the_plan` twice (0.466 / 0.455 ms against a 5 % limit of 0.457 / 0.447 ms; passes
  locally) and `test_lead_bars` once.
- **Done-when items:** all met except the step box's real-app screenshot (checked as text only, see above).
- **Earlier runs:** The first was red on 8 pieces: tour title length, version stamps above 0.2.524, order
  2310 used twice, three dumps, colour inventory rows, a ':' in a picture's name, and the screen_models segfault.

**Open points / follow-up tasks:**
- 0579f (Client view Pause screens) can start: DESIGN.md "What 0579f needs" still holds.
- Leftover worktree branches `worktree-agent-*` are local only (never pushed).
- Past the film's end a looping screen holds its last frame (the keys wrap only inside the film).
- A live change of Does / From / Speed renames the step but not Build's marker on the time line, until the next Build.
- The Screens panel's ~15 ms per redraw at 100,000 objects (`ui_screens.rows`) – unchanged, a Screens-lane follow-up.
- `tooltip_report.py` does not scan `ops_screen_steps.py` (its `UI_FILES`); a test checks the three tooltips instead.
