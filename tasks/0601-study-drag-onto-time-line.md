# 0601 – Study: drag things onto the time line, pose to pose for every kind, better animations (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 10 Dec 2026 (owner 19:55: "research how to improve the animations and drag and drop different
kinds from the app side bar into the bottom animation bar – like adding exploded views and going from one pose to a new
pose and having the animation play, and such for all kinds of parts in the app") · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0601-study-drag-onto-time-line.md`, `tasks/0601/`,
`tasks/0601_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only (app code may change
there to prove a route; lane runs fine, no `[full run]`, no version, no claim, never merged).
**Not:** building; re-meaning saved fields (study 0416 (b): `start` / `duration` / `explode_*` keep their meaning); the
Fresing 400; the owner's models; real makes' logos.
**Running beside it (10 Dec 20:0x):** **0600** (the Exploded views drag – `ops_xviews.py`, `ui_xviews.py`) · 0583d (CI
files) · 0585c (one line per operator class) · 0585d3 (tour sets) · 0525 (Settings) · studies 0594–0599.

## Goal

Today an animation is a list of steps in 6 Animation (the + and its kinds, Starts / Lasts) shown as bars on the time
line at the bottom (0480d). The owner wants to **build it by dragging**: take a thing from the app – a pose, an exploded
view, a lead motion, a camera, a saved scene … – from the left / side panel or its window and drop it on the time line
at a moment; the machine then **goes from one pose to the next and the animation plays** – for every kind of thing the
app has. This study finds what that should be, what Blender 5.2.3 allows, and what else makes the animations better,
and ends in a pick page and ranked build tasks.

## Read first

- The animation's history: study **0305** (animation panel A–L, KeyShot / Inventor Presentations / Composer / Blender
  compared) and **0480** (A–L re-run on 0.2.339; the owner's picks 4 Dec), **0480b** (Starts / Lasts), **0480d**
  (`core/anim_bars.py`, `blender/anim_bars.py`, `ops_anim_bars.py` – the bars; its report: the time line is 98 px, ~2–3
  rows of bars, nothing left at 200 % UI scale, a script cannot make the area taller), **0480e** ready-made steps,
  **0480f** Explode to <view>, **0527** hand keys, **0528** camera curve, **0558** animator round, **0550** B10's
  Animator rows.
- What is coming that drops must fit: **0572** lead motions of lead motions (picks: bars on a strip, stops; 0572c's
  prep `tasks/0572c_prep/`), **0580** the Cameras window (page + report), **0579d** the Screen step and the Screens
  window's "when", **0585** rows J (step kinds registry – **0585g**, a new step kind waits for it) and H (panel slots),
  0597 / 0598 (drives and paths – a "Drive" step).
- Today's bug **0600**: a drag started in one window and run in another trapped the owner's mouse. Any drag you design
  must never grab the OS cursor and must keep every other button alive – say for each route how it stays safe.
- CLAUDE.md rules that bind the design: the big-model rule (touch only what a drop affects; 100k ship), the Client view
  (look only – no drops), one Ctrl+Z per action, saved data small and only added before the baseline (`fields.json`),
  the panel stays still, the owner tests on Windows 11 at his PC.

## Do

1. **Today as a new user.** On three test sets (the crane, the mill, one with an exploded view + a lead motion) make a
   30–45 s animation with today's app: crane lifts, part comes apart, camera moves, back together. Count clicks and
   time; note where you got lost. One table: kind of thing → how it gets into the animation today (step kind, button,
   window) → clicks → what a drop could save.
2. **Every kind that could be dropped.** Inventory: poses, visibility sets, saved scenes / Start scenes, exploded views
   (at a %), lead motions (a position, a stop, 0572's composites), a joint value, cylinders / mechanisms (through their
   joints), cameras + camera curves, turntable, labels and picture cards, music, screens (0579), looks / paint schemes,
   weather and time of day, sea state and vessel motion, cable payout, hoses, G-code programs and toolpaths, the
   assembly sequence, lifting plan steps, people walks, drives (0597 / 0598), and a part or sub-assembly itself (drop =
   move / fade / take apart?). Per kind: what a drop means, its default length, what happens between two drops of the
   same kind, and which kinds simply do not fit (say so).
3. **Pose to pose ("key states").** Design the owner's "go from one pose to a new pose and it plays": a dropped state is
   a key at a moment, and between two keys of the same kind the app moves (machine pose, exploded %, camera, lead-motion
   position; visibility as a fade; looks, weather, sea as a blend where that is honest – else a cut). Compare with
   today's steps: can it be steps underneath (a Go to pose whose start follows from the key before) without re-meaning
   saved fields? Easing between keys (ease in / out, linear, **by real speed** – mm/s and °/s from the joint, so a slow
   crane looks slow), holds, kinds that overlap, what Build does, what the 3D web page and the Client view play.
4. **The drag in Blender 5.2.3 – prototype the routes on the real app (xvfb) and say what only the owner's PC shows:**
   (a) Blender's own drag-and-drop (ID drags, the asset shelf / asset drags, `FileHandler`; what Python can and cannot
   register in 5.2 – custom drop targets?); (b) the app's own press-drag-release from a list row / button to the time
   line in the **same window** (how a row starts a drag – a UIList row, a button, a popover such as Lead motions ▾ that
   closes when the mouse leaves it); (c) from a **function window** to the main window's time line (after 0600: is it
   ever safe? measure it); (d) a **palette inside the animation area** – things listed beside a bigger time line so the
   drag never leaves one region (a time-line window or a taller Animation area with a track per kind: camera, machine,
   exploded, looks, screens, sound); (e) no drag – "Add at the playhead" on every row and window + the time line's
   right-click "Add here ▸ …". For each: what the drop target shows (a ghost bar, the time under the mouse, snap to
   other bars' ends – Shift free), dropping on an existing bar (replace / after / with), removing (drag off, Delete,
   right-click), several at once, copy, undo, 200 % UI scale, the 98 px time line, speed on the 100k ship.
5. **Better animations in general** (owner: "improve the animations"): what a new user feels most in the result –
   easing presets per step, holds, speeds in real units, camera moves that follow / aim and cut or blend between
   cameras, a preview of a pose while hovering (a ghost), a thumbnail per bar, chapters / markers, music beats, Build
   time, playing without Build. A short ranked list with a picture or a measured number each – not a wish list.
6. **Big models:** drops and pose-to-pose Build on the stress model and 0465's 25k / 100k ships – only what a drop
   touches is worked on; numbers before / after on the web machine.
7. **Build tasks:** a ranked table – each with its files (one owner per file), model · effort, what it waits for
   (0585g step kinds, 0572b / 0572c, 0579d, the 0580 builds, 0600), and how it splits into 3–6 pieces that can run side
   by side (study 0585's way). Mark which need the baseline rule's "only adds" data.
8. **Pick page** `tasks/0601_page/` the way 0572's and 0580's were made: 2560 px pictures from the real app and
   mock-ups, ★ radios with the lead's suggested default, a Copy line `0601 pick: …`. Plain words; numbers say where
   they were measured.

## Done when

- [ ] today's walk (1) and the inventory (2) as tables
- [ ] the pose-to-pose design (3) with its answer on steps underneath and saved fields
- [ ] each drag route (4) tried on the real app, measured, safe or not and why (0600's lesson)
- [ ] the ranked "better animations" list (5) and the big-model numbers (6)
- [ ] the build-task table (7) and the pick page (8) on `main`; report filled in; TASKS.md row → "done – findings"

## Not in this task

Building any of it; changing the step data; the Exploded views drag (0600); the Cameras / Screens windows themselves
(0580 / 0579 – only how drops reach them).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
