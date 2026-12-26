# 0601 – Study: drag things onto the time line, pose to pose for every kind, better animations (findings only)

**PICKED by the owner, 23 Dec 2026: all ★ → 0856.**

**Who:** worker · **Status:** done – findings (10 Dec 2026); waits for the owner's picks · **Branch:** the session's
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

**Chat / date:** Claude Code on the web, branch `ccr-3a0a568e-aitenm`, 10 Dec 2026.

**What changed:** nothing in the app – findings only. On `main`:

- `tasks/0601/FINDINGS.md` – everything: today's walk (§1), every kind that could be dropped (§2), the pose-to-pose
  design (§3), the drag routes with verdicts (§4), the ranked "better animations" list (§5), big models (§6), the
  build-task table (§7).
- `tasks/0601_page/index.html` – the pick page (13 picks, ★ = suggested, Copy line `0601 pick: …`), 10 pictures from
  the real app + 4 drawings; made by `tasks/0601/make_page.py`. Also published privately for the owner:
  https://claude.ai/artifact/9jGB2Re7mBF3w5jX23Bhz4
- `tasks/0601/ROUTES-MEASURED.md` (each route check, one line), `WALK.md` + `ledger_crane / mill / lead.json` +
  `walk.py` + `walk_timelines.png` (the walk), `keystates.py` (the pose-to-pose prototype), `measure_big.py` +
  `big_stress / ship25k / ship100k.json` + `big/` (how the big projects were set up), `server.py`, `drive.py`,
  `p1.py` … `p4.py`, `dd.py`, `setup_demo.py` (the drag prototypes and their harness: real mouse and key input through
  the X server, not simulated events).
- No prototype branch was needed: every prototype ran from these scripts on top of the unchanged app (0.2.449).

**The answers in short:**

1. **Pose to pose = today's steps, no new saved field, none re-meant.** A dropped state is an ordinary step whose
   *end* is the drop time; drop / drag / remove write the start and length of that step and its neighbour on the same
   track (motion · camera · one per exploded view). Real speed, the "Machine" motion and a Starts item that keeps a
   chain when a length is typed in the step list are additions only (piece K3).
2. **Drag routes:** (a) Blender's own drag-and-drop – no drop targets for an add-on, only the asset shelf starts a
   drag (works, not recommended: stand-in datablocks in the project); (b) our own press-drag-release – **works and is
   safe** by five rules, best started from a list row; (c) from a function window – works when the handler sits in
   the pressed window, **gets 0 events when handed to the other window (0600's shape)**; (d) no palette region in the
   time line, a header drop-down works, a taller time line by script works (98 → 281 px); (e) Add at the playhead +
   right-click "Add here ▸" – works, no risk, **build first**.
3. **Seven build pieces:** K1 rules (API, can start) → D1 Add at the playhead + Add here → K2 keys on the bars → D2
   the drag with the ghost bar → K3 real speed + Machine → D3 More rows → D4 more kinds (after 0585g). Files, model ·
   effort and waits in FINDINGS §7.

**Tested and measured** (all on the 4-core web machine, no graphics card; app 0.2.449, Blender 5.2.3):

- **Real app** on a virtual 2560 × 1440 screen with **real mouse / key input** (XTEST), test crane:
  - drags: from a list row 5 of 5, from a grip 7 of 7 (after the fix; 3 of 6 before – Blender keeps a pressed toggle
    "waiting for a drag"), out of a drop-down, from the asset shelf 5 of 5, from a second window onto the main time
    line (handler in the pressed window); handler in the other window: 0 events while the button is held. Own cost per
    mouse move 0.06–0.08 ms (max 0.75 ms).
  - key states: 4 poses + 2 cameras dragged to 0 / 3 / 6 / 8 / 10 s → after Build the joints stand on the saved poses
    (error 0.0); a key moved, removed, replaced → right again; one Ctrl+Z = one drop (7 → 6 steps, redo 7). Drop
    0.7–1.3 ms + Build 14–38 ms.
  - 200 % UI scale: left panel 501 px, the time line's drawing area 39 px (ruler only, no bars).
  - after a Build the time line shows frames −0.6 … 102.7 of a 101-frame film – no room past the end (4 of the first 6
    drops missed for that reason).
  - a taller time line by script (split, retype, close the old strip): 101 → 281 px in 1.2 s, no crash; a panel in the
    time line's side region does not show in time-line mode; `DOPESHEET_HT_header.append` and
    `DOPESHEET_MT_context_menu.append` work; `DEPENDS_ON_CURSOR` works but shows nothing while waiting.
- **Today's walk** (real app under xvfb, operators / fields behind every button; crane, gantry mill, crane with a lead
  motion): 60 / 67 / 37 actions, of which 33 / 31 / 11 are putting the things into the film and timing them; times are
  a keystroke-model estimate (172 / 205 / 108 s), not a person.
- **Big models** (Blender as a module; stress model 11,547 objects, ship test models of study 0465 with 24,918 and
  101,787 objects, Draft): a drop 0.3–0.5 ms of its own at every size; Blender's update after any step change 0.07–0.10
  / 0.17–0.22 / 0.67–0.76 s; Build of 3 key states 1.1–2.2 / 2.6–4.1 / 11.1–21.2 s, the same for 1 key as for 8; a
  playhead move on the built film 15–25 / 69 / 267 ms, without a Build (prototype) 41–83 / 117 / 664 ms. Stress run
  three times (ranges), the ships once.
- **Not measured, said so in the findings:** anything on Windows (mouse capture outside the window, two monitors with
  different scale, pen / touch – only the owner's PC shows these); the drag in a real window beside a big model; real
  speed's default speeds (20 °/s, 250 mm/s are the study's guess); the Machine curve's numbers are worked out, not
  measured; "about 8 actions with drops" for the crane film is counted from the tables, not walked.
- **Subagents:** three read-only readers at the start (earlier animation studies; the coming work 0572c / 0579 /
  0580 / 0585 / 0598 / 0600; the code map), one that walked and counted today's way (`walk.py`, `WALK.md`), one that
  made the three big projects (stress, 25k, 100k). The routes, the key-state prototype, the big-model timings and all
  texts are the worker's own. Nothing was re-done after them.
- **GitHub runs:** none – every push touched only `tasks/` and the TASKS.md row (`[skip ci]`).

**Open points / follow-up tasks:**

- **The owner's picks** (page above). Picks 1, 3, 4 decide K1 + D1; the lead can write K1's brief now (new files only).
- **For 0600's worker / reviewer:** the measured cause – a drag handed to another window's handler gets no events
  while the button is held (ROUTES-MEASURED c1 / c2) – and the five rules in FINDINGS §4.
- **For 0585g's brief:** K1's table (step kind → state / play / mark, and its track) is what the step-kinds registry
  should carry; 0579d's Screen and the Drive step then register themselves as droppable.
- **For the briefs of 0572c, the Cameras window builds (0580) and the Exploded views window:** a button "Add at the
  playhead" that calls K1; no drag out of those windows until 0600's fix is proven on the owner's PC.
- **Small faults met on the walk (not fixed, not in this study's area):** a new Camera step is filled with the camera
  the film already starts with, so it "moves" to itself and Build says nothing; the first lead motion of a project is
  named "Lead motion 2" (`lead_motions.py:441`); closing the Exploded views window leaves the parts apart on screen
  until a Build; the time line fits the film exactly after Build (no room to add after the end).
- **Blender facts worth a line in CLAUDE.md §8 when K-/D-pieces are built** (all in ROUTES-MEASURED): an ordinary
  button fires at the release, a toggle and a list row at the press; a pressed toggle swallows every second press
  unless it is redrawn as a label during the drag; with `--enable-event-simulate` Blender ignores real input;
  `window.y` was wrong once right after a move + resize; a modal in window B gets no events for a press held in
  window A.
- The ship test-model maker stays on its study branch (`claude/study-whole-ship-cad-hwl39x`); nothing of it is in
  `tasks/0601/`.
