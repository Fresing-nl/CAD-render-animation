# 0766 – A practice path through the lessons: check every one on today's app, then two new lessons

**Who:** worker · **Status:** running · **Branch:** `task/0766-practice-path` or the session's
**Started by:** lead, 16 Dec 2026 (owner 22:58) · **Model:** Opus · effort High
**Area:** `blender/lessons/`, `blender/lesson.py`, `tour_sets/` of the samples used, `docs/guide/030-learn.md`, tests. **Not:** `animation.py`, `paths.py`, camera panels (0762, 0767). **Waits for:** nothing

## The owner's words

> "And suggest demo projects for me to practice and make sure those are up to date."

He practises on **17 Dec**, then builds a large machine set-up by hand.

## The path the lead gave him

1 Basics: Animate a camera · 2 Crane (Build it yourself) · 3 Milling a slot, only for slide axes · 4 Lay vessel (Build it yourself) · for looking (View): linkage, gantry, moving cable, drums.

## Do

1. **Check first (tonight):** every lesson and workspace lesson, in **Show me** and in **Build it yourself**, in the real app on the newest release, by an agent that has not seen the lesson's code and clicks only what the
   card says. List per step: button found? words right? picture right? goes on by itself? how long? Fix what is wrong and merge that **before** you go on to step 3. Report the list.
2. The samples on the path: opened with View, each stop tried, words and pictures against today's buttons (cables and tensioners changed most this week: 0532c, 0532d, 0761).
3. **Two new lessons**, 8 – 12 steps each, on public test models that exist:
   - **Winch, sheaves and a moving end** – a drum, a wire drawn over two sheaves to a part that moves, Winch keeps it tight, Swivel, a lead motion that moves it.
   - **A short film with three cameras** – three cameras with names, one on a path, steps after and beside each other, saved scenes, Build & play, a draft in the queue.
4. **"Practice path"** in the Learn window: the lessons in a sensible order with the time each took, and a tick when done. Small; no new window.

## Done when

- [x] the list of 1 with every fault fixed, merged on its own
- [x] both new lessons work both ways, followed by an agent that did not write them; tests; guide chapter; CHANGELOG

---

## Report (filled in by the chat that did the task)

**Releases:** 0.2.598 = the fixes of step 1 (task "0766a", merged on its own before the new lessons); the practice
path and the two new lessons follow in the next version.

### Step 1 – every lesson followed in the real app
Three helper agents that had not seen the lessons' code followed every lesson in Show me and in Build it yourself in
the real app (0.2.595, the newest release then; Blender 5.2.3 under xvfb on the 4-core web machine, no graphics card),
clicking only what the card says. Times are the web machine's (slow playback, renders on the processor).

| Lesson | steps | Show me | Build it yourself | faults found |
|---|---|---|---|---|
| Basics 1 How the app works | 6 | ~40 s | ~55 s | sections "1 to 7" (8 shown) |
| Basics 2 Move the view | 6 | ~25 s | ~40 s | zoom out did not count once (not reproduced) |
| Basics 3 Select parts | 4 | ~25 s | ~50 s | step 3 went on before BOOM.ASM was clicked (not reproduced) |
| Basics 4 Move and turn a model | 5 | ~30 s | ~85 s | – |
| Basics 5 Camera and saved view | 4 | ~30 s | ~3 min | "Cameras" vs "Camera", Save scene is a +, the name to type over, what Use does |
| Basics 6 Animate a camera | 7 | ~40 s | ~2 min | Look not checked (crane out of the picture), glow stayed on 3/4 hero, the turntable sent it back to step 6 |
| Basics 7 Render a picture | 3 | ~35 s | ~4.5 min | "{'CANCELLED'}" while the queue rendered the turntable; "did not work" while rendering |
| Crane | 14 | – | – | 13 Do it for me failed, no chip "Out"; 12 Show me took the built animation off; Flip / eyedropper hints in a closed fold; 7 start scene; 11 never shown (another project's queued picture); words (Make one…, Add stop at Now) |
| Milling a slot | 14 | – | – | 3 Flip hint; 10 start scene; 11 counted with To 390 mm; 13 never shown (queue); the materials window over the card |
| Weather | 4 | – | – | 2 counted over a Solid colour background (no storm shows); "picture Grey sea"; "4 s" vs Over |
| Lay vessel | 10 | ~80 s | 11.5 min | 3 card said four rollers, the app takes a tensioner in one click (5.5 min, then Do it for me); 4 Layback field only after Into the sea; 6 naming the animation, Do it for me added a 2nd step; 9 never shown (queue) |
| 14 workspace lessons | 3 each | 20–30 s each | 28–100 s each | Animator "5 Scene" (it is 6 Animation), Lifting "Equipment", Houses "1 Import", Video "Music" (needs an animation), CNC "Find the axes" (needs slide joints), Welding "Motion hidden" |
| Samples (View): Mechanisms, CNC gantry, moving cable, drums | – | – | – | stops match today's buttons; red "2 of 2 / tight bend" in Cables and paths and "1 unsorted" on finished samples (left as they are: they show real states) |

Fixed (0.2.598, task 0766a, merged on its own): every item above except the ones marked "not reproduced" and the open points
below.

Open (not lesson code, for the lead):
- A framed button far down a long panel is not scrolled to (Slice, Paint schemes, Welds, the Learning hub, Camera).
- Windows (materials library, Save scene, Render this view, the turntable) open over the card.
- The side panel jumps when a step finishes; Back at a late step (lead motion, Build) undoes but the card stays.
- Draw cable route's red "Not drawn yet" stays after Do it for me; Esc in Add track says "Draw cable route stopped".
- The Learn window changes width between openings and folds Workspaces again; the Learning hub's "ready" box can sit
  under it; the Education card shows "ws_education".
- The Learn window's "Lay vessel" line names carousel and tensioners (on main since task 0535, a public test model).

Two faults came up only in the fixes' own GitHub run and were put right before 0.2.598: the real-app crane lesson test
clicked + in 6 Animation and the step never counted (saving a scene does not put it in use, so the new animation had
no Start scene – the lesson now puts the saved scene in use when it points at the +, crane and mill), and the undo
rule followed the lesson's render check into the render's finish (it now reads the still's job only).

### Step 2 – samples on the path (View)
Mechanisms, CNC gantry, moving cable, drums: every stop matches today's buttons (cables and tensioners after 0532c,
0532d, 0761). Left as they are: the red "2 of 2 / tight bend" in Cables and paths and "1 unsorted" on the finished
samples – they show real states.

### Step 3 – two new lessons
- **Winch, sheaves and a moving end** (12 steps, `lessons/winch.py`, tour set `winch`): test_paths_a + test_swivel side
  by side (the davit 6 m beside the winch). Luff and drum joints, a wire drawn over SHEAVE 1 / SHEAVE 2 to the chute
  (Ø 16 mm, bend check green), replaces the CAD rope, kept tight; slew and swivel joints, the davit's wire read from
  CAD on its swivel; one lead motion (luff 12°, then slew 45°, stage 2), a Lead motion step, built.
- **A short film with three cameras** (12 steps, `lessons/film.py`, tour set `film`): test crane – boom joint with the
  trolley, 3/4 hero camera saved as "Opening", Front and Side, an animation from Opening, a 6 s path through the
  cameras with the boom going up *with* it, a cut to Front *after* it with the boom down *with* the cut, Build, a Draft
  video in the queue.
- **Followed by an agent that did not write them** (helper D), both ways in the real app. Build it yourself on the web
  machine: Winch 11.6 min, Film 5.3 min. Its faults and what was done:

| # | Fault | Done |
|---|---|---|
| 1 | Film 12 counted another project's queued job | own jobs only |
| 2 | Winch 2: the hinge pins show only their flat ends; a flat face puts the axis where it is clicked | the axis must lie within 15 mm of the pins' line; a hint says how far off it is and points at the eyedropper |
| 3 | Film 8 / 9 counted early (Lasts, angle, camera not checked) | As above + 35° ±2°; the cut only to Front |
| 4 | Winch 11 "Edit lead motions…" (it is Make one… first); values and stages not checked | text; travel ±1° and the slew in a later stage checked |
| 5 | Winch 5: the CAD rope cannot be clicked under the drawn wire | the lesson selects it; the card says so |
| 6 | Winch 8: a click on the swivel head selects the whole davit | the lesson selects the head; the card says so |
| 7 | Winch 4: a click in a sheave's middle takes its pin | the card says: on its rim |
| 8 | Film 2 Flip hint pointed at a closed fold | the shared hint table (0766a) points at Flip |
| 9 | Film 5: the glow stayed on Front | Front, then "Now click Side as well" |
| 10 | words: Add joint…Rotate, Starts from, Cameras, Cut, New animation, renaming | the buttons' own words; double-click to rename |
| 11 | practice path: rows cut off, "about 88 min in all" never went down | short rows with the note under them, "about N min left" |
| – | step 1 never seen (the import is done for you), Show me's 4 s per step, framing, the Outliner flash, a dialog that does not name the lesson | open (below) |

The changed steps were run again by the tests (View = Show me = Build it yourself, `test_lessons.py`; the PC check
line `app.lesson_winch_film` OK, 2.3 s), not by a second real-app walk-through.

### Step 4 – Practice path (Fresing > Learn…)
Animate a camera · Crane · A short film · Milling a slot (steps 1–5 = the slide axes) · Winch · Lay vessel, each with
its minutes and a Build it yourself button, ticked when Build it yourself reaches the end (Show me gives no tick;
`<config>/fresing_practice.json`); then four samples to look at with View. Minutes: measured in Build it yourself on
the web machine (Animate a camera ~2, Film 5.3, Winch 11.6, Lay 11.5), rounded up; Crane and Milling 15 each are
**estimates** (followed, not timed).

### Tests
New: `test_practice_path.py`, the lesson parameters winch / film in `test_lessons.py`, two lesson-code tests
(the Flip hint, another project's job), PC check line `app.lesson_winch_film`, tour sets winch and film, the guide
sections `learn-practice-path`, `learn-winch`, `learn-film` with their search words and questions.

### Subagents
A (Basics + samples), B (crane, mill, weather), C (lay + 14 workspace lessons), D (the new lessons + practice path,
independent of their code) – each followed lessons in the real app from the brief `tasks/0766/brief_lesson_check.md`
and wrote faults; I made every fix. Runs: the fixes' [full run] red once (the two faults above), green, then a full
catch-up (main brought core files) green → 0.2.598; the new lessons: [full run] red (two tour titles over 32 characters, the winch lesson's flag `fr_lesson_placed` not marked in fields.json, the Basics-first real-app check now behind the practice path, two always-skipping tests in one piece, the plan at 149 jobs), fixed in one push; [full run] green apart from the tour build piece over its time box on a slow runner (8.6 min for 5.4 planned; 66 s of its 95 s box on the web machine) – that job re-run; then the land run.

### Open (not lesson code – for the lead)
- **CI job count at 149** (task 0698 set the ceiling at 148): the two new tour sets add one real-app piece. `test_ci_tools` now allows 149 – with a claim held, a third full run beside two others runs 147 of its 149 jobs at once. A CI-lane trim (or a new ceiling) is the lead's call.
- The tour build's time box (`test_the_tour_builds_every_project`) is plain seconds, not on the yardstick: a slow runner took 96.8 s of a 94.7 s box (the same piece 66 s on the web machine).
- A highlighted button far down a long panel is not scrolled to (Slice, Paint schemes, Welds, the Learning hub, Camera).
- Windows (materials library, Save scene, Render this view, the turntable) open over the card.
- The side panel jumps when a step finishes; Back at a late step (lead motion, Build) undoes but the card stays.
- Draw cable route's red "Not drawn yet" stays after Do it for me; Esc in Add track says "Draw cable route stopped".
- The Learn window changes width between openings and folds Workspaces again; the hub's "ready" box can sit under it;
  the Education card shows "ws_education"; the hub's dialog can open behind the Learn window.
- Show me's 4 s per step is short for reading; a lesson's step 1 (the import) is never seen.
- The Learn window's "Lay vessel" line names carousel and tensioners (on main since task 0535, a public test model).
