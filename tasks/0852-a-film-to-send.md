# 0852 – A film you can send (0852a – o)

**Started by:** lead, 23 Dec 2026, from the reports 0830a (a machine that moves) and 0830b (a lift on a quay) in `tasks/0830-a-customers-film.md`; 0830b's report and pictures are on branch `claude/focused-fermi-xksimk` until its push lands. Four testers set a film up in 15 – 30 minutes and **none of the four could be sent**. The owner makes such films from January.
**Private vessel:** no. Only invented or public models.

| Part | Title | From | Model · effort | Starts |
| --- | --- | --- | --- | --- |
| **a** | The lift's check stays valid after reopening | B rows 7, 8 | Sonnet · Medium | **now** |
| **b** | The film uses the camera you see | B row 4 | Opus · Medium | **now** |
| **c** | Quick look with progress and Cancel | A rows 5, 15 | Opus · Medium | **now** |
| **d** | Everything for a film in the right workspace | A row 9, B row 11 | Sonnet · Medium | **now** |
| **e** | There and back; shots that say what they are for | A rows 12, 14 | Opus · Medium | **now** |
| **f** | Small stops at the start | A row 13, B rows 14, 16 | Sonnet · Medium | **now** |
| **g** | The queue does what you think | A rows 2, 3, 4, 16 | Opus · Medium | his answer 2 · after 0849 and 0851b (same files) |
| **h** | Clashes are seen before the render | A row 1 | Opus · Medium | his answer 1 · after 0851b, c |
| **i** | Cards that read, one font | A rows 6, 11 | Sonnet · Medium | his answer 3 |
| **j** | Find joints says what it left out; the free way | A rows 7, 8 | Opus · High | after 0835i |
| **k** | More words for looks | A row 10 | Sonnet · Medium | **now** (brief at the end) |
| **l** | The clearance check sees the ship | B rows 1, 13 | Opus · Medium | his answer 4 · after a |
| **m** | The lift starts on the ground and ends level | B rows 2, 5, 6 | Opus · High | his answer 6 · after 0813, 0656a |
| **n** | The quay and the ship on the 3D page | B rows 3, 10 | Opus · Medium | his answer 5 · after 0407; together with 0738 |
| **o** | Placing with numbers | B rows 9, 12, the ✕ of 16 | Sonnet · Medium | after l |

**His six choices** (★ = recommended by the testers' reports): 1 the app checks clashes by itself before a render ★ · 2 Stop now stops only the running job ★ · 3 the end card picks light or dark by itself ★ · 4 ship and deck cargo count in the clearance check ★ · 5 quay and ship go along on the 3D page ★ · 6 one field Film length ★. **Answered 23 Dec 2026: all ★.**

**Every part:** repeat the fault first (scripts in `tasks/0830/a/`, `b/`) · a test that failed before · one green `[full run]`, `changes/<part>.md`, guide text where a button changed, report, queued. **j – o are for the lead to write out when they can start**; g – i are complete.

---

# 0852a – The lift's check stays valid after reopening

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/lifting_zones.py` only, its tests. **Not:** `lifting_plan.py` and the sheet (0833a)

1. "Changed since the check: check again" stands there after every reopening (5 of 5), all checks still green below it. Cause, read by the lead too: `_walk` ends in Python's `hash()`, whose result for names is different at each program start, and it is saved in the project. Use a hash that is the same everywhere (`hashlib` over the same numbers); the walk may cost at most 10 % more on the stress model.
2. The same line comes after adding or moving a **camera**: `_walk` counts every object without a parent. Cameras, lights and the app's empties are no obstacles. A moved model root, prop or load still counts.
3. A project saved before this shows the line once, then never again without a reason.
4. Test it for real: check, save, open in a **second** Blender with another `PYTHONHASHSEED`, no line; then move a container, line.
5. Look for other `hash()` results that are saved (`grep`), and list them in the report.

## Report (0852a, 23 Dec 2026)

**Fixed.** A lift project opened again no longer says "Changed since the check".

- **Fault repeated first:** check, save, open in a second program with another `PYTHONHASHSEED`: "changed" (the new test failed before the fix).
- **Cause, as read:** `lifting_zones._walk` ended in Python's `hash()`, saved in the project. Now a `blake2b` digest over the same numbers (-0.0 counts as 0.0).
- **Cameras, lights, empties:** left out, unless a mesh hangs below (a model's root still counts). A moved obstacle, model root or load part still shows the line (tested).
- **Projects saved before:** the line once, then not again after a new check.
- **Test:** `tests/test_lifting_check_reopen.py` (two seeds, each a second program; the app's *Add camera*; Quay surroundings). In the Blender Python module, not the Blender program.
- **Cost of the walk** (web machine, 12,189 made-up objects, not the stress model): 196 ms before, 180 ms after.
- **Other `hash()` results:** none saved. `xviews.py`, `estimate.py`, `review_motions.py`, `review_things.py`, `lifting_plan.py`, `ground_drag.py`, `machining.py`, `round_parts.py` and `maker_plan.py` compare them within one run only.
- **Left open (read in the code, not tried):** the fingerprint also holds the crane file's date (`lifting._key`), so an app update that rewrites the built-in crane files would show the line once after each update. Not in this task's files.
- **Runs:** one `[full run]` (51202948598), green. `test_drag_is_no_slower_with_the_plan` is over its limit on the web machine with old and new code alike (old 2 of 3 runs, new 1 of 3); green on GitHub.
- **Model and effort:** Sonnet, the right choice for this.

---

# 0852b – The film uses the camera you see

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (23 Dec 2026) · **Branch:** the session's
**Area:** `blender/animation.py` (the start camera), `FRESING_OT_anim_fit_camera` in `ops_motion.py`, the words at the Video settings, tests. **Beside it:** 0851a has the camera list and `block_duplicate`; do not touch those

1. **The fault:** the animation is built, he adds a camera and looks through it, the list says "Active: Camera 2", and the film comes from the old one: Build puts back `anim_restore_camera`. *Fit camera to the whole motion* fits the old one too. Both testers rendered the wrong camera.
2. **Wanted:** a film without a Camera step and without a start scene uses the camera that is active when he presses Build, Render animation, Quick look or the time test. A camera he chose after the last Build counts as his choice.
3. A camera only made active by the film itself (a cut, a ride) is **not** his choice: build twice and nothing drifts to the last shot's camera. That is why the old one was put back; keep that.
4. A film with Camera steps or a start scene stays as it is. When another camera is active, one line says it: "The film uses Camera 1 (start scene)".
5. The render queue's own Blender builds again: it must give the same camera. Projects saved before give the same film as before until he picks a camera.
6. Read CLAUDE.md section 8 on "Building an animation again puts back the camera" and correct it.

**Report (23 Dec 2026)**

- **Now:** a camera made active after a Build is the film's: Build & play, Render animation, Quick look, the time test and *Fit camera to the whole motion* use it. Build notes the camera it leaves active (`animation.LEFT_CAMERA`, a derived scene key); any other active camera later is the user's choice, the film's own cut or ride camera never is, so building twice does not drift.
- **Unchanged:** a film with Camera steps keeps the camera it started from, one with a start scene the scene's. The Video box has a line that is always there: "Camera: Camera 2", or "The film uses Camera 1 (start scene)". A project built before gives the same film until a camera is picked (noted at load).
- **Quick look** builds first when the built film has another camera than the one picked.
- **Files near other parts:** one line each in `cameras.look_through` and `ops_main` Make active (0851a: list and `block_duplicate` not touched), one condition in `quick_look.make` (0852c), one row in `ui_motion.py`'s Video box (0851b).
- **Tests:** `tests/test_film_camera_0852b.py` (12; all fail without the change, some only because the new functions are missing); the PC-check line `video.quick_look` checks a camera picked after a Build. The recorded step boxes (`steps_0585g/dump.json.gz`) were written again: the only difference is the new line, every build and key is the same. CLAUDE.md section 8, guide and one guide picture follow.
- **GitHub:** 2 full runs. The first was red on three frozen lists that had to follow (load steps, Camera-step count, step boxes): my local tests had left them out. In the second only `crashstart` failed – its probe closed Blender before the app had looked, which 0832 mended on `main` tonight; that job alone was run again and is green.
- **Not tried:** a real render from the render queue (its set-up on a saved and reopened project is tested), Windows by hand, a graphics card. No test-tour stop was added: the PC-check line covers it.
- **Open:** a film with Camera steps cannot be told to start from another camera by picking one; the line says which one it uses.
- Opus · Medium was right. No subagents; no independent breaker, the second AI's review comes after the merge.

---

# 0852c – Quick look with progress and Cancel

**Who:** worker · **Model:** Opus · effort Medium · **Status:** **done** (23 Dec; report below) · **Branch:** the session's
**Area:** `blender/quick_look.py`, its operator in `ops_video.py`, `draw_quick_look` in `ui_video.py` (that function only: 0851b works in the rest)

1. "Quick look (MP4 in seconds)" is one blocking call: the app stood still for 21 minutes, no progress, no Esc. Make it a job in steps: "Quick look 120 of 526, about 2 min left", Esc or Cancel stops it. What the user must not do meanwhile is kept away as for the other long jobs (`longjob.py`).
2. **The time first:** after the first pictures it knows. Longer than about 2 minutes: it says so and offers the quick way.
3. **Solid when there is no graphics card:** measured 0.29 s against 2.3 s a picture. The button says which look it draws; he can change it.
4. Cancelled: no half film on the disk, the older one still there, view, frame and shading as before.
5. "Fast preview (EEVEE)" is slower than Draft without a graphics card (22 – 31 s against 14 s a picture): its tooltip and row say so there.
6. Times before and after in Solid and Material preview, on a small and a big model. Windows and the graphics card: his PC check line gives the number.

## Report 0852c (23 Dec 2026)

**What changed**
- Quick look is a job in steps: "Quick look 120 of 526, about 2 min left" in its own row, Cancel under it, Esc and Ctrl+Z / Undo in every window of the app. The queue waits and a save warns while it runs (`queue.busy_job`, one line).
- Longer than about 2 minutes: it says so after the first pictures and offers the quick way with its time ("Solid: about 3 min").
- Solid | Material preview beside the button. Without a graphics card it starts on Solid; what the user picks stays for the session.
- Cancelled or failed: no half film, the older film still there; view, frame, shading and overlays as before. The film is written beside the old one and put in its place at the end; when Windows refuses that (the film is open in a player) it gets the next free name.
- "Fast preview (EEVEE)": "Slow here" in its row and the reason in its tooltip when there is no graphics card (video and turntable).
- Why it was slow in Material preview: every picture started EEVEE anew (~3.4 s each). One drawing buffer for the whole job now.
- Outside the brief's area, a line or two each: `queue.py`, `ui_top.py`, `ui_motion.py` (Quality row), `props.py` (tooltips).

**Times, 4-core web machine without a graphics card, seconds a picture**

| Model | Look | Before | After |
| --- | --- | --- | --- |
| Test crane | Solid | 0.20 – 0.23 | 0.13 – 0.15 in one go; ~0.27 as the clicked job (the app draws itself in between) |
| Test crane | Material preview | 2.5 | 2.1 as the clicked job |
| Stress model, 11,543 objects | Solid | 2.9 | ~3.2 as the clicked job |
| Stress model, 11,543 objects | Material preview | 14.0 (3 pictures, start included) | ~11 (worked out from what the app said: 9 min for 49 pictures) |

A 97-picture film of the crane in one go: 15.1 → 12.4 s. As the clicked job, Solid is a little slower than before: that is the price of seeing progress and being able to stop.
**Not measured:** Windows and the graphics card. The PC check line "Quick look" (`video.quick_look`) now gives seconds a picture in Solid and, with a card, in Material preview.

**Tests:** `tests/test_quick_look_job.py` (11, new); the real-app test `ui_test_quick_look.py` with 33 checks (Cancel, Esc, the long offer, Undo from the menu, what is put back) – on the app before this task it passed 15 of its then 23. Two full runs on GitHub: 51207568564 red (one tooltip of mine too short), 51210190408 green after one job was run again (`crashstart`, the random failure 0832 repaired on `main`).

**Left open**
- A view in Wireframe is drawn as Solid.
- Writing the MP4 at the end, and the Build before it, are still one step each without progress.
- Undo from the Edit menu, and keys in another window, still reach the app's *other* long jobs; only Quick look handles both.
- A PC with built-in graphics starts on Solid but gets no "Slow here" (never measured there).
- No Claude reviewer was used (the second AI reviews after the merge).

**Sent back by the train, 23 Dec (conflict with `main`), merged and queued again**
- With 0852b: Quick look goes through the camera you see, also one picked after the Build. When another camera is picked while it draws, it stops and says so: never a film through two cameras (new test in `tests/test_quick_look_job.py`, 12 now).
- Real-app test on the merged code: 33 of 33. The times above were measured before the merge.
- One more full run, 51278592573: red once on `tourui` only ("did not finish within 10 minutes", no check failed), that job run again. **For the lead:** `tourui` is planned at 8.9 min of its 10, and its job took 500 – 680 s in several other runs that day: split it, or it will stop other tasks too.

Opus · Medium was right.

---

# 0852d – Everything for a film in the right workspace

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done (24 Dec 2026) · **Branch:** the session's
**Area:** `core/functions/animation.py`, `video.py`, `web.py`, `core/functions/__init__.py`'s workspace tables, one line in `ui_motion.py`, tests, guide

1. *Animator* and *Video producer* have title card and logo but no **clash check**; *Machine builder* has the check but not the cards. Each of the three gets both.
2. *Essentials* stays short: one grey line in 6 Animation says where title card, logo and clash check are, with a button that switches to that workspace.
3. *Lifting plans* gets the **3D page**, in Make and in 5.
4. Look with the same question at the other workspaces: which function does a film for a customer need that is missing there? A list in the report; build only 1 – 3.
5. Own workspaces he saved do not change.

## Report (0852d, 24 Dec 2026)

**Done, 1 – 3 and 5.**
- **Clash check** is now in *Animator* and *Video producer*; **title card and logo** (with their preview in the camera view) are now in *Machine builder*; *Lifting plans* has the **3D page**, in Make and in 5 (with all the page's options).
- **Essentials:** a grey line at the bottom of 6 Animation, "Title card, logo and clash check are in the Animator workspace", with **Switch to Animator**. It shows only in the built-in Essentials.
- Own saved workspaces are as they were (not changed in code). The workspace descriptions and the guide's table follow.

**4. What else a film for a customer lacks (not built).** Judged from each workspace's function list; Render animation, Quick look and the e-mail clip buttons are drawn in 6 Animation whatever the list says.

| Workspace | Not in its list |
| --- | --- |
| Lifting plans | title card, logo, music, labels – **the biggest gap: a lift film for a customer needs all four** |
| Sales | clash check, labels |
| Machine builder | labels, music, ready-made camera moves, product video, 3D page |
| Reviewer | title card, logo, music, camera moves |
| Education | 3D page |
| CNC, Offshore, Product design, Animator, Video producer | nothing |
| Quick render, Welding, Houses, Client view | no animation at all, on purpose (Houses has no title card or logo) |

My advice: give Lifting plans the four video functions as a next small task.

**Tests:** `tests/test_workspaces_0852d.py` (6; the workspace checks fail without the change). Panel looked at in the app under a virtual screen. `tests/data/functions_dump.json` written again. No new tour stop or PC-check line: nothing new to run, only where existing things show. No guide picture changes.
**GitHub:** one `[full run]` (51670553908). Real-app piece r33 stopped at the 15-minute limit in the track-set test with every check passed up to then; that job alone was run again and is green.
**Also:** I marked the task "running" late, after building instead of before. Sonnet · Medium was right. No subagents.

---

# 0852e – There and back; shots that say what they are for

**Who:** worker · **Model:** Opus · effort Medium · **Status:** **done** (train) · **Branch:** the session's
**Area:** `blender/steps/lead.py`, the + beside a slider in the Lead motions menu, `core/shot_rules.py`, `blender/shot_proposals.py`, tests, guide, one lesson line

1. **"And back again":** one click after the film's steps of one or more lead motions adds the same steps the other way round, in reverse order, starting where the last one ends (*From where it is*, To 0 %). No red "jumps" line. Later edits of the first half do not change the second half; say so in the tooltip.
2. *Make the way back* in the Lead motions window makes a second slider, which nobody looked for: its tooltip points to the new button.
3. **Shots with a purpose:** each of the three proposals says what it is for: "Whole machine", "Close: what moves", "From the side: how far it goes". The close one is judged with the machine **open**, at the moment most of the moving part is seen: in one test the half-open door hid the spindle.
4. **"Use these in the film":** two or three kept shots become Camera steps with cuts at the moments that fit: the whole first, close when the close thing moves. Everything can be changed afterwards. Nothing is added to a film that already has Camera steps without asking.
5. Pictures of the proposals on three models before and after, for the report.

### Report 0852e (23 Dec 2026)

**Faults repeated first** (old code): a film's way back had to be made step by step, and *Make the way back* made a
second slider; the close shot was judged on the machine as it stands – on the test gantry the spindle was cut off at the
picture's edge, on the enclosed mill the doors hid it. The tests of the button, the purposes and the cuts could not be
run on the old code: what they call did not exist; the pictures below are the before.

**What changed**
- **And back again** (`fresing.lead_and_back`): in the Lead motions drop-down and in a Lead motion step's box. The way
  out mirrored in time, each step *from where it is*; what is back already is left out; a second click adds nothing.
  Its tooltip says that later edits of the way out leave the way back; *Make the way back*'s tooltip points here.
- **Shots with a purpose:** "whole machine", "how far it goes" (across the longest travel), "close: what moves"; the full
  sentence is under the camera list (in the list "from the side: how far it goes" was cut off). A machine without
  movements keeps "other side" and "a detail".
- **The close shot** poses the machine at the moments of its film (or its lead motions) and takes the side that sees
  most of the part; what the film moves last goes first. The machine is put back exactly.
- **Use these in the film** (`fresing.shots_to_film`): whole first, close while that part moves, then from the side; no
  shot under 1.5 s. A film with Camera steps asks before it replaces them.
- Tour set "There and back, three shots" (2 stops, 0 clashes), 2 PC-check lines, 2 function entries, guide + 4 pictures,
  one line in the film lesson.

**Pictures** (before left, after right; every lead motion at 100 %): ![](0852/img/e_before_after.jpg)

**Measured (web machine, 4 cores, no graphics card):** Propose on the small test models 0.02–0.08 s → 0.1–0.9 s. On the
invented ship with 24,900 objects: without movements 7.4 → 6.8 s, with four moving joints 26 → 32 s (both timed at
the same moment on one machine, so rough; most of it was there before).

**Runs:** one lane run and two full runs. Lane: the new tour stops stood in the wrong group, and the lead-strip test met a window size left by another test in its job (it now forgets it first). First full run: two frozen lists (the step dump differs from before in the one new button only). Second: green after one re-run of a failed job (`test_local_run`, which measures processor use and has nothing to do with this task).

**Sent back by the train once** (23 Dec, the step dump, against 0851a): `main` merged, the dump and the lists written again; it differs from `main`'s only in the *And back again* button (12 lead steps). One more full run.

**Open**
- A G-code film that is not built yet is not read for the close shot (it is then "a detail"): Build first.
- Propose on a very big moving model is slow (above); three quarters of it is older than this task.
- Not tried by hand on Windows.

**Model/effort:** Opus · Medium was right.

---

# 0852f – Small stops at the start

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/first_setup.py`, `ops_tour.py` (the hub's words), `search_window.py`, `blender/lesson.py`

1. **"Import your first STEP…" at the first start** opened "Making the Learning hub" instead of a file window. The file window comes first. Seen once, by a tester: repeat it before changing anything.
2. The hub says "about 3 minutes", took 10 and did not count down: a time from what is done so far, that goes down.
3. The search window half covers the question "Switch to the workspace …?".
4. A lesson says "Not yet: Not yet:", and its arrow covers the + it asks for.

## Report (0852f, 24 Dec 2026)

Each stop was repeated first in the real app (web machine, 4 cores, simulated clicks).

1. **Import your first STEP… – not repeated, nothing changed.** The file window opened both times: with nothing running, and with the hub being made ("Make it now" in step 5, then Import). One tester saw it once. A likely way there, not proven: *Open the Learning hub* sits just under Import and does start making the hub.
2. **The hub's time – fixed.** Cause: the first guess was a fixed 3 minutes (task 0199, far fewer projects) and the shown time could only go down, so it stood still. Now: guess 12 minutes (measured: 743 s for 110 projects, part of the time with a second app open) or the last build on this PC; then from the projects made so far (the start of the second Blender left out). It goes up only when it was far off (by half and two minutes). Replayed on the logged build: within about 3 minutes of the truth from 1:41 on; with the old 3-minute guess it recovers (2 → 4 → 7 min).
3. **The workspace question – fixed.** Repeated: Blender's one-line question was wider than the search window and was cut off. Now a dialog of 420 px with the words wrapped; the same for Show me's "not saved" question. Seen in the real app.
4. **Lesson – both fixed.** "Not yet:" once. The lesson's mark took the place of a button's icon, so an icon-only + became an arrow; on a + button it is now a + in the lesson's colour (seen on step 9 of the crane lesson).

- **Tests:** `tests/test_small_stops_0852f.py` (question, "Not yet:", +), `tests/test_hub_progress.py` (the estimate). `fresing.search_do` joins the frozen popup list.
- **Not tried:** Windows, a graphics card.
- **GitHub:** one full run (51675944855), green.
- **Model and effort:** Sonnet, right for this.

---

# 0852g – The queue does what you think

**Who:** worker · **Model:** Opus · effort Medium · **Status:** **done** (24 Dec; report below) · **Branch:** the session's
**Area:** `blender/queue.py`, the queue's store and words, `queue_runner.py`, 7 Render queue, `estimate.py`

1. **★ Stop now stops only the running job.** The others stay "waiting". A stopped or failed job stays so until he starts it himself (*Render again* on its row); *Start queue* leaves it out and says "2 stopped jobs are left out". Today it renders them again, before his film, in a night.
2. **A film's first picture says what happens:** "Rendering picture 1, 40 %" instead of "Opening project, 0 %" for minutes.
3. **Time test:** a rough time within a minute from a tiny picture, marked "rough"; the exact one when both pictures are done.
4. **Each film's row shows its expected time** after a time test of that film, and the queue the sum: "ready about 05:40".
5. Lesson jobs: what 0851b found and left, if anything.

### Report 0852g (24 Dec 2026)

**What changed**
- **Stop now** stops only the job that renders; the others stay "waiting". The queue ends there (one renderer), it does not go on by itself: **Start queue** renders the rest. Stopped before anything rendered while it waited for its time: every job stays waiting.
- **Render again:** a round arrow in the row of a stopped or failed job, and a button in its box. It starts only that job; while another renders it waits for the next Start queue. Start queue, Start now and a start at 22:00 leave such jobs out: "2 stopped jobs are left out: Render again on a row renders it". A film goes on from its kept pictures. Works in the Client view for its own project's jobs.
- **First picture:** the row says "picture 1 · 40 %", the box "Rendering picture 1 of 240, 40 %", from Blender's own sample count. EEVEE gives no samples: there it stays "Rendering picture 1 of 240 – reading the model".
- **Time test:** "Rough: about 30 min for 73 frames" from two tiny pictures, then the exact time.
- **Expected time** in every waiting film's row and box after its Time test, also in other projects' lists; **"Ready about 05:40"** under Start queue, with the graphics card's rests. Jobs whose time nobody measured are counted apart in words. A changed step takes the old number away.
- **Lesson jobs (0851b's open point):** closing the app during a lesson takes the lesson's unrendered jobs out of the PC's queue; the user's own stay.
- Also: a renderer that died fails only the job it was on, the rest stay waiting (before, all failed); Stop now waits until the renderer is gone, so Start queue right after it works.

**Measured (4-core web machine, no graphics card, test crane)**
- Rough time after 1.5 – 2.2 s, the exact one after about 45 s. Rough 30 min against an exact 27 min alone; 36 against 18 min with another program calculating beside it. On a big model the first picture has to read the model, so it takes longer; **not measured**.
- A film's first words "picture 1" 2.1 s after Start queue.

**Tested**
- Faults repeated first: the new tests on `main`'s code – Stop now stopped every job, a dead renderer failed the waiting ones, the lesson's job stayed; the rest fail there because the functions are new.
- `tests/test_queue_0852g.py` (14; two with the real renderer), older queue tests changed where they expected the old Stop now, `ui_test_queue_pc.py` in the real app (21 / 21), the new PC check line `queue.stop_one`; `queue.time_test` now also asks for the rough time. Tour stop "queue", guide and its picture follow.
- **GitHub:** 2 full runs. The first (51653085038) was red on two pieces: the count of what the Client view allows (mine: Render again added with its reason; I had left that test out locally) and the speed check in `ui_test_lift_drawing.py` ("a few ms a step": 29 ms on a slow runner, code not touched here – it still reads the clock, CLAUDE.md section 8 "A speed check is written steady"). The second (51659009566) is green, 35 min.
- **Not tried:** Windows by hand, a graphics card, a click on the round arrow in the real app (the operator behind it is tested).

**Left open**
- A lesson project saved and opened again shows its queue step as not done (0851b); the queue's words count the frames that render, without the cards (0851b). Both as before.
- **For 0878a (render on the server):** `queue_store.pending` now means waiting jobs only, and a job may hold `expect` (seconds). Notes: tasks/layout/0852g.md.
- Opus · Medium was right. No subagents; the second AI's review comes after the merge.

---

# 0852h – Clashes are seen before the render

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec 2026) · **Branch:** `claude/adoring-brahmagupta-47tcel`, stands on 0852g
**Area:** `blender/estimate.py`, `clash.py` (called, not changed), `ui_video.py`

1. **★ Render animation and Start queue / Start later check by themselves** when the film was not checked since the last change, with progress and "Render without the check". Clashes: "3 clashes, worst 38 mm: tool in the workpiece – Look / Render anyway". None: it goes on without a click.
2. "Look" opens the list on the worst row and goes to that moment.
3. Longer than about a minute on this model: the check runs beside, the choice is there at once.
4. Accepted clashes (*Render anyway*) are not asked again until something changes. A film without moving parts, a turntable, a Quick look and a time test never ask.

### Report 0852h (25 Dec 2026)

**Fault repeated first** (old code): Render animation on the test film whose arms run 6.0 mm into each other started the render without a word.

**What changed**
- Render animation (also Ctrl+F12), Start queue, Start now and Start later check a film first when it was not checked since its last change. In the button's place: how far the check is, "Render without the check", the cross. Esc stops it and renders nothing.
- Clashes: "3 clashes, worst 38 mm: A in B" with Look, Render anyway, Cancel – at the mouse, and as buttons in the panel when that menu is closed. No clash: it goes on without a click.
- Look goes to the deepest clash in the list and to its moment, both parts red. Render anyway is remembered until a step, a part or the clash depth changes; a check made with "Check for clashes" counts too.
- Expected to take longer than a minute: "Render now, check beside". The check goes on and says afterwards what it found.
- Never asked: a film without moving parts, a turntable, a picture, Quick look, a Time test, the Client view.

**Good to know**
- A film that is not built, or whose settings changed, is built for the check; what was built before stands again when the render starts. The Build itself stops the app for a moment, as Build & play does.
- When a Build would move keys set by hand, nothing is built: the film renders unchecked and one line says so.
- A check that fails never stops a render.

**Files outside the brief's area,** a few lines each: `ops_motion.py`, `lock.py`, `queue.py`, `ops_clash.py`, `ui_motion.py`, `ui_top.py`. The work is in the new `blender/film_check.py` and `core/film_check.py`. `estimate.py` and `clash.py` are unchanged.

**Tested** (4-core web machine and GitHub, no graphics card): `tests/test_film_check_0852h.py` (19, new); the new real-app test `ui_test_film_check.py` (16 checks: Ctrl+F12, the question, Look, Esc, Render anyway, beside the render, Ctrl+Z; the render's start is noted there, not run); a PC-check line and a tour stop. The marks that tell whether a film changed were the same at another frame and after a second Build on 9 films of 9 test sets, but for a cylinder's and a cable's live numbers, now left out.

**Not measured or tried:** Windows, and a model whose check really takes over a minute (the long case was set by hand in the tests).

**Left open**
- Films of other projects in the queue, and Render again on a stopped job, are not checked.
- Start later checks when you click it, not at 22:00.

**Runs:** two `[full run]`s. 51767481126 red: two titles of mine too long (fixed), and three stops that are not from this task (the Set-up window's 3 s wait in `setupcrane`; the PC check Heavy piece that hung after saving its project, as in the train's run 51718346677; `test_studio_cameras.py`'s piece at its 15 minutes). 51770309120 green, after two jobs that hung in GitHub's checkout were run once more.

**For the lead – the train stands still, and `main` is not the cause:** `test_every_setting_of_every_kind_has_a_field` is green on `main`'s code (here and in both runs above). It fails on the kind "handrail", which `main` does not have: it comes with task 0859d, whose setting "more" the test (from 0859b) does not find in the panel. 0859e failed the same test with its own kind ("pipe_line", "points") and is already sent back. 0859d waits at place 1, so every new train takes it along again. It has to leave `tasks/TRAIN.md` and be mended on its own branch; then a step by hand starts the train.
**Effort:** Medium, right for this.

---

# 0852i – Cards that read, one font

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (answer 3: ★) · **Branch:** the session's
**Area:** `core/brand.py`, `blender/video.py`, `blender/finish_view.py`, guide

1. **★ The card picks a light or dark ground by itself** so that logo and text read: judged from the logo's own pixels where it is not see-through. A colour he chose stays; when logo or text would not read on it, a line says so beside the colour.
2. **One font:** without a brand font the preview takes the app's font and the film Blender's typewriter letters. Both take the app's.
3. Pictures: a dark, a light and a two-coloured logo, preview beside film.

## Report 0852i (24 Dec 2026)

**Done.**
- **Cards:** the title and end card pick a white or dark ground (and dark or white words) from the logo's own solid pixels, unless the colour was chosen. A chosen colour stays; the line under Contact in *Brand kit & logo* says "Logo will not read" (or Text) and **Auto** hands the colours back. A saved kit remembers that no colour was chosen. A logo without see-through (a JPG box) gets the ground nearest its border.
- **Font:** without a brand font the film now uses the app's font (Inter), as the camera view does; this also covers captions, labels, watermark and picture captions in the video.
- **Unchanged:** a kit saved before keeps its colours; without a logo the cards are as before; labels, picture cards and the exhibition stand use the colour boxes as they did.

**Pictures** (`img/0852i_cards.jpg`, real Blender 5.2.3 on the web machine, left the camera view's drawing, right the film's frame): dark-lettered logo → white card, light-lettered → dark, green and red → white.

**Tested:** `tests/test_cards_0852i.py` (11 tests), the video and finishing tests, PC check line `video.cards` (new), guide text and `img/panel_6_brand.png`.

**Open:** the colour box still shows the dark default while the app has picked white; the line below says what is drawn. Limits used to judge "reads": contrast 1.8 for the logo, at most 12 % of it lost, 3.0 for the words.

**Model:** Sonnet, effort as given – right for the task.

---

# 0852k – More words for looks

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** (0835g is merged) · **Branch:** the session's
**Area:** `core/look_words.py`, its tests, the guide's word list. **Not:** the import window, `auto_joints.py`

1. **Repeat row 10 of report 0830a first** on its 42 part names, with today's code: 0835g (whole names, "not" words) came after that report and may have mended a part. The report says per sentence: before 0835g, now, after this task.
2. "rails" is not only a hand-rail: LINEAR RAIL and DOOR RAIL are rails too. "door rail" paints the rail and not the doors; "sliding door" the door and not its rail.
3. "steel" and "bare steel" mean a material: unpainted steel. "steel" beside a colour stays the colour's part ("steel frame red").
4. "cabinet" also finds an ENCLOSURE when no part is called a cabinet, and the preview says so in a line.
5. "spindle" paints the part called SPINDLE. Whether its housing and motor go along is said in the preview, never silent.
6. The same words in Dutch and German where they exist (rail / Schiene, blank staal / blanker Stahl, kast / Schrank, spil / Spindel).
7. 20 sentences with what they must and must not paint, beside 0835g's 60; all 60 stay green. A word that is not certain is reported, never guessed.
8. One green `[full run]`, `changes/0852k.md`, report, queued.

## Report (0852k, 23 Dec 2026)

**Fixed.** The words of the testers' mail now paint what the customer meant, on the 51 parts of the test mill.

| Words (row 10 of 0830a) | Before 0835g | Before this task | Now |
| --- | --- | --- | --- |
| rails … | no part is called that | no part is called that | DOOR RAIL and the linear rails |
| bare steel / steel | no colour or material | no colour or material | unpainted steel (*Steel, machined*) |
| cabinet | no part is called that | no part is called that | ENCLOSURE, and the list says so |
| door rail blue / sliding door blue | the sliding doors also took the rail | each its own | each its own |
| doors blue | doors and DOOR RAIL | doors and DOOR RAIL | the doors; the list names DOOR RAIL |
| spindle | housing and motor, not SPINDLE | the same | SPINDLE; the list names housing and motor |

- **0835g had mended** only "door rail" / "sliding door". "Before this task" for the rails was tried on "rails chrome" and on the mail's sentence.
- **Choices made here:** "steel" alone counts as a material only when its piece has no colour or other material, and never with "don't" or "leave". A part called exactly what was written is taken alone. "Spil" and "Spindel" find a part called SPINDLE. SPINDLE was never painted before because the app takes the name for a rod.
- **One file outside the area:** `blender/ops_looks_words.py`, so that the preview line and the message after an import show what was taken instead or left.
- **Tests:** 20 sentences in `tests/data/look_sentences_0852k.json` and ten further checks in `tests/test_look_words.py`; 0835g's 60 stay green unchanged. The 20 sentences were written by the author of the change, not by someone else.
- **Run:** one `[full run]` (51279365544), green, 21 min.
- **Not tried:** the line in the real app by hand. The PC check's `looks.words` line passes on the web machine.
- The "running" line never reached `main`: its push was refused and was not sent again.
- Sonnet · Medium was right. No subagents.

---

# 0852j – Find joints says what it left out; the free way

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** (0835i is merged) · **Branch:** the session's
**Area:** `core/auto_joints.py`, `core/find_joints.py`, `blender/auto_joints.py`, `ops_auto_joints.py`, `ui_auto_joints.py`; new `core/free_way.py`; tests, guide. **Not:** `core/look_words.py` (0852k)

Report 0830a, rows 7 and 8; repeat them first on the test mill.
1. **The window lists what it could not place:** "6 parts touch nothing: Sliding door left …" with a click that shows the part, and what the user can do. Today the finder knows and never says it.
2. **Both sliding doors are proposed:** two parts that touch only each other, mirrored, beside an opening or a rail. A guess is marked as a guess and not ticked.
3. A small part on a moving one goes along (the release button stayed behind when the spindle moved: 55 mm clash).
4. **The free way:** for a slide or a turn, how far it goes each way until something touches, from the shapes. Proposed as its limits, with the part it would hit by name; also a button in the joint's box for joints that exist. A tick for "leave 5 mm". What rides on the joint is taken along.
5. The free way on the stress model in under 2 s; with Stop.

**An independent tester** compares the free way with the clash check on 200 joints.

---

## Report (0852j, 23 Dec 2026)

**What is new.** *Find joints…* says for every row how far the joint goes each way and which parts meet there, and Make sets
that as Min and Max (tick **Leave 5 mm** to stop earlier). Under the list: "5 parts touch nothing" – a click shows the part
and says what it went with. Sliding doors are proposed as a guess, not ticked. In a joint's box: **Find the limits**, for
joints that exist, with Stop. A cylinder that moves the part ends the way at its stroke.

**Repeated first on the test mill in its enclosure (0830a, rows 7 and 8):** RELEASE BUTTON stood 1.7 mm off the spindle housing
and stayed behind; the two doors touch only each other and were not proposed. Now: the button goes along, both doors are there,
Z goes −92 mm (END MILL meets TABLE) … +420 mm (the end of its rail).

**The independent test** (a subagent that did not write the code; its judge = the clash check's own measure, own stepping):
- 201 joints, both ways, on 83 test models: 200 right at first, **201 right now**. Eight ways name another pair of parts than
  the test does: both pairs are in each other's way at once (the test: within 2 mm or 0.1°).
- Made-up boxes and arms: it found ends that came too late (81 of 998 slides, up to 24 mm deep in the other part; 6 of 1,034
  turns). Cause: two edges that cross go into each other beside the point where they met. Now every pair that touched is
  measured whole by the clash check's own test. The same scripts on the final code: slides 0 late of 885 ends, turns 0 of
  4,488, other shapes 0 late in 201 joints with nothing in each other at the start.
  Pairs that touch or overlap by up to 3 mm where they stand: 2 of 98 and 2 of 99 joints still end late – one is a rod through a
  thin plate, where the clash check itself sees no overlap at the start; the other goes about 1.2 – 1.6 mm deep.
- A longer run of its arm script afterwards found one more kind (7 of 3,844): parts that lie exactly against each other and turn
  into each other. Fixed, with a test.
- Its other findings, fixed with a test each: the button went past a cylinder's stroke; limits wrong by the scale when a model
  is scaled after its joints were made; solid parts left out for a word in their name ("WIRE ROPE DRUM"); the answer kept for
  another joint of the same name; a plain cabinet got one door instead of two. Fixed without a test of its own through the
  button: the job ends while another scene is shown.
- Left as it is: parts whose surface is not closed can give an end that is too late.

**Also found on the way:** a joint made to *sit on* a moving sub-assembly did not count as riding along (0° for the guide's boom).

**Times (web machine, 4 cores).** Stress model, 11,228 parts: reading 0.4 – 1.1 s (the window waits), then the work beside the
window: 7 of the 8 joints under 1 s, **the 28 m lattice boom 3.0 s – over the goal of 2 s** (it was 2.4 s before the extra
measuring; correct ends were worth more). Find joints on the same model: 8.1 → 8.8 s on the timed test's scale (limit 10 s), measured before the independent test's
fixes; the timed test passes on the code after them.
On the owner's PC: not measured (PC check, Stress line "how far a joint goes").

**Tests.** `test_free_way.py`, `test_find_joints_ways.py`; the real-app test of Find joints has 6 more checks (19); tour set
"How far a joint goes" with 2 stops (0 clashes); PC-check lines `joints.find_left`, `joints.limits`, Stress `stress.free_way`.

**GitHub runs:** 3. One lane run while building (red: a wrong stop name and a title too long); a
first `[full run]` red through my own faults (the two new PC-check lines did not import their model – not run by themselves
before the push –, the Stress line's version ahead of the app's) and one drawing-time check in the real app (r24, not in this
task's code; green in the next run); the second `[full run]` 51458885875 green after one piece ran again (a browser that did not
start on GitHub's machine).

**Model and effort:** Opus · High, right for this one. One subagent (the independent test).

**Open:** limits hold for how everything else stands now (a second joint moved: click again). Models with many parts already in
touch (ball ends) take 7 – 8 s for 7 joints. The Stress line's version number is set by hand: the land step does not know that
kind of line (`stamps.CALLS`).

# 0852l – The clearance check sees the ship

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** `blender/lifting_zones.py`, the plan and side views of the sheet, `core/lifting_drawing.py`, tests, guide

Report 0830b, rows 1 and 13; answer 4: ship and deck cargo count.
1. Today "nothing within 4.47 m" with a container 1.52 m away. **Quay, hull, rails, house and deck cargo count,** and the vessel deck, a maker workshop, yards, fences, trees and vehicles too. What stands under the load or the crane because it carries it is no obstacle: say the rule.
2. What is not checked stands on the sheet by name. Never green for something not looked at.
3. The plan and side views draw the quay's edge, the ship and her deck; the load no longer seems to stand in the air.
4. "worst: grey" becomes what is missing: "not entered: ground pressure".
5. Older plans: "check again" once, with the reason.
**An independent tester** places 100 random containers and compares the distance by hand.

## Report (0852l, 24 Dec 2026)

**What changed**
- **Everything that stands round the lift counts:** quay, hull, rails, house, deck cargo, vessel deck, workshop, yards, fences, vehicles, trees, placed library props, pipes. New: `core/lifting_around.py`, `blender/lifting_around.py`.
- **The rule** (guide, row and sheet): the ground, a floor or a deck is no obstacle to what is above it. What stands beside the load counts from the start, also at the pick and the set-down. A pallet or cradle does not count for the load as long as the load is not lowered into it.
- **Not looked at is named** in the row and on the sheet: water, grass and small stones, hidden parts, other machines that move in the same film. The tandem sheets say that they do not check the clearance.
- **Plan and side views** draw the quay's edge, the ship, her deck and rails, halls; the side view cuts them in the boom's plane.
- **"worst: grey" is gone:** the panel's title says "missing" (longer words were cut off there), the line under Check along the path says "Not entered: ground pressure."
- **Older plans** say once "Check again: ship and quay count now."

**The fault, before and after** (AT-40 with the 6 t pump skid on Quayside): before amber, 3.45 m to a container, the ship's rail not seen; now red, 0.52 m from the counterweight to the rail.

**Tested** (4-core web machine; nothing on the owner's PC)
- Independent tester (a subagent that did not write the code): 125 random containers on open ground, quay and deck, one crane pose; 125 agreed with its own exact distance. Largest excess 0.9 cm, on large parts 6.1 cm.
- It also found 16 failing cases (wrong green or amber, old answers, false reds, things not named). All 16 are mended and stay as tests: `tests/test_lifting_around_indep.py`.
- Found on the way: a part deep inside a roof read green; it reads 0 m, red.
- Speed: check along the path on Quayside 2.4 s (before this task 5.0 s), in a workshop 3.5 s; plan sheet 20 s (before 22 s).

**For the owner to know:** more lifts will read red. The default "Hoist clear" is 2 m and 3.05 m is needed from a structure, so passing over a rail or a neighbour at the pick can be red. Set the distance needed under Clearance & zones.

**Left open**
- An obstacle that moves in the same film counts as it stands now, not along its way (it is named).
- A user's own object whose name starts with "FR " is taken for one of the app's drawings and is not seen or named.
- Changed settings of a modifier (more copies in a row) do not ask for a new check.
- Tandem lifts have no clearance check.
- Not tried: a driving vehicle, a sailing ship as an obstacle, random containers at several crane poses.

**Runs:** three full runs, no lane run. The first was red on two tests (the undo rule: a new temporary shape needed its reason; the tour dump not written again). I read only the first of the two, so the second run was red on the other one. The third is green (`db203218a`). **Model:** Opus · Medium, right for this part. **Subagents:** one, the tester.

---

# 0852n + 0738 – The quay, the ship and the surroundings on the 3D page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Area:** `blender/web3d_env.py`, `core/web3d_env.py`, `blender/ui_web3d.py`, `props.py` (adds), tests, guide

Report 0830b, rows 3 and 10; answer 5; and 0738 (study 0678 B3, choice 4 ★).
1. **Quay and ship go along** when the scene has them. Today the crane stands on open sea.
2. **Ticks that start off:** Ground (terrain, roads, plants near by), Hall, People and props. Each says what it adds in MB and in seconds before Export.
3. What cannot go along is said **before** Export, in the settings, not after it.
4. **An honest time:** "about 2 min" took 22. Worked out from this PC's own last export; without one, a range.
5. The page stays within its size (say the limit) and draws at 30 pictures a second on a plain laptop's number of triangles; far things in their light form.
6. A page without these ticks stays the same, byte for byte.

## Report 0852n (25 Dec 2026)

**What changed**
- **The fault, repeated:** a crane on the Quayside came out standing on open sea. Now the quay, the ship, the van, the gangway
  and the land behind go along with the tick Sea, as the vessel deck does (`test_the_quay_and_its_ship_go_along_without_a_tick`).
- **Three ticks, off at the start** (also after Take from the project): Ground, Hall, People and props. Each says its MB and
  its time; grey with "none here" when the project has nothing of it.
- **Before Export** two lines under the button: "Export takes …" and "Not on the page: …".
- **The time** comes from this PC's last export from the window (`fresing_web3d_times.json` in the settings folder, light bake
  and the rest apart, processor and graphics card apart). Without one: a range from as worked out to ten times that. The case
  of the report ("about 2 min" that took 22) reads "2 – 22 min". The light bake's line and Export's question say it the same way.
- **The limit:** 400,000 triangles round the machine; the furthest things and plants stay behind first and the result says so.
  The 20 MB is what that comes to, not a separate stop. Trees go in their far form, a big terrain at 1 or 2 m, a wide ground as
  one picture that is fine at the machine. Grass stays behind.
- **Pages without the ticks and without a quay:** compared with `main` in four cases (sky, plain, vessel deck, hall): page and
  model file the same, byte for byte.

**Measured** (web machine, 4 cores, no graphics card, small test crane, Live only, Texture size 1024; some ran side by side)

| What | Triangles | Page | Export |
| --- | --- | --- | --- |
| nothing round it | 7,046 | 1.4 MB | 6 s |
| quay and ship | 56,432 | 2.8 MB | 46 – 56 s |
| open ground | 37,154 | 2.1 MB | 16 s |
| terrain with trees | 214,784 | 4.9 MB | 40 s |
| terrain with roads | 182,544 | 5.4 MB | 56 s |
| showroom / CNC hall | 9,776 / 8,138 | 1.6 / 1.7 MB | 7 / 32 s |

**Not measured:** 30 pictures a second on a plain laptop – no machine here has a graphics card; the limit is an expectation.
The owner can see it on his PC in the page's settings (pictures a second).

**Tests:** all `test_web3d*` files, the new `test_web3d_around*.py`, one PC-check line (`web3d.around`), one tour stop
(`web3d_quay`). `test_web3d_film_blender.py::test_the_page_shows_blenders_camera` fails on the web machine, on `main` with the
same number (0.996° at frame 13); GitHub skips it (no browser there). Not this task's; needs its own look (web lane).

**Left open**
- The ground, quay and hall get the page's live light only: the soft baked light is on the machine, not round it.
- For 0844a: the page's lines for this are marked `// [around]`; the ticks sit in `ui_web3d.draw_around`.

**Runs on GitHub:** two full runs. The first (178 jobs) was red on one thing: the new tour stop's title was longer than its
32 characters. The second is the green one, after one job was
run again: GitHub stopped test suite 80 at its 15 minutes while it was working in `test_studio_cameras.py` (a slow runner,
not this change; the file passes here, 112 tests in 140 s).

**Model and effort:** Opus · Medium, right. No subagents.

---

# 0852o – Placing a crane with numbers beside the mouse (brief 26 Dec, lead)

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – can start (0852l is on `main`) · **Branch:** the session's
**Area:** the operators that place a crane and pick the set-down point (8 Lifting plan), `ui_lifting.py`'s *Place a crane…* row, tests, tour, PC check, guide. **Not:** the checks themselves, `lifting_path.py` (0858b), the lift's end (0852m)

From 0830b's rows 9, 12 and the ✕ of 16 (`tasks/0830-a-customers-film.md`): two testers placed the crane by eye and stood at 94 % and 113 %.

1. **While the crane is placed:** beside the mouse the radius to the load, the capacity there and the use in %, green / amber / red as in the plan, live. Numbers from the plan's own check, not a second sum; when it cannot say (no load yet, no chart), one plain word why.
2. **While the set-down point is picked:** the same, plus the crane's reach as a circle on the ground and "out of reach" outside it.
3. **Place a crane… with none picked:** the row says "Pick a crane first" where the user looks, not in the status bar only.
4. **The ✕ beside a leg's length** removes the lift point though it looks like "clear the number": say so on the button or move it, one undo step either way.
5. At most 5 ms a mouse move beside the 11,500-part model, measured.

**Done when:** a real-app test places a crane at a wanted use with the numbers shown · one green `[full run]`, `changes/0852o.md`, report, queued.

## Report 0852o (26 Dec 2026)

**What changed**
- **Place… and Move…:** beside the mouse the radius to the load, the capacity there and the use in %, green / amber / red.
  It is the plan's own check (C1) at the pose Hook to here would take with the hook above the load.
- **A crane just placed has its outriggers in**, for which no chart exists. The numbers are then for the file's "Set up"
  pose and the line says "outriggers out".
- **Set-down point…:** the same for the point under the mouse, and the crane's reach as a circle on the ground. A crane
  with a limited slew gets only the part it can slew to; an A-frame gets no circle.
- **No number:** "no load yet", "no chart", "out of reach" or "no capacity here".
- **Place a crane…** with none picked: "Pick a crane first" under the button.
- **The ✕** of a lift point stands beside the point's name, not beside its leg length (still one undo step). The guide's
  Rigging picture is made again.

**Measured** (web machine, 4 cores, no graphics card, 11,500 made-up parts, AT-40)
- What a mouse move adds for the numbers: at most 0.11 ms (18 moves).
- The numbers themselves are worked out on a 0.05 s timer, not in the mouse move: median 13 ms, worst 43 ms.
- The reach circle, once at the click of Set-down point: 47 ms.
- The use beside the mouse while placing 60.6 %, the panel after Above the load 60.6 %.
- **Not measured:** the whole mouse move while placing (moving the crane in the project is as before), and large cranes in
  the app (Hook to here alone took up to 26 ms for a KB-200, without Blender).

**Tests:** `tests/test_lift_place.py`, real-app `tools/ui_test_place_numbers.py` (13 checks), PC-check line
`lifting.place_numbers`, two tour stop texts, guide.

**Left open**
- A loader crane whose load hangs on the fixed hook is not treated apart in these numbers; not tried.
- A-frame: tried only off its tilt plane, where it says "out of reach"; no number beside the mouse was seen for one.

**Runs on GitHub:** two full runs. The first was red on two tests (the new drawing file missing from the colour list; a
ship-deck test's stand-in window has no timer). The second, on ddaadec, is green.

**Model and effort:** Sonnet · Medium, right. No subagents.

---

# 0852m – The lift starts on the ground and ends level (brief 28 Dec, lead)

**Who:** worker · **Model:** Opus · effort High (the lift's path and its checks) · **Status:** done, 28 Dec · **Branch:** `claude/determined-knuth-3u878d`
**From:** rows 2, 5 and 6 of 0830b's table in `tasks/0830-a-customers-film.md`; his choice 6: **one field Film length** (★)
**Read first:** 0830b's recipe `tasks/0830/b/RECIPE.md`, 0656a's report, `docs/dev/lifting.md`
**Area:** `core/lifting_path.py`, `blender/lifting_path.py`, `lifting_rig.py`, `ops_lifting.py`, a row in `ui_lifting.py`; tests, tour, PC check, guide. **Not:** the clearance check (0852l), the plan sheet beyond one line, several cranes on one load

1. **Repeat the fault first:** the proposed lift begins with the load in the air (0.49 and 1.62 m) because *Above the load* leaves 2 m and the path starts where the load hangs.
2. **It starts on the ground:** the load stands on what it stood on, slings slack; the hook comes down, the slings go tight, the load comes off, then the hoist. **It ends standing:** set down, slings slack, hook up. The slack slings look right and go through nothing.
3. **Level:** where legs can level the load, the lift offers the lengths 0656a works out with one click. A load that hangs off level on purpose is allowed and said; it touches the ground at its lowest corner first and settles, it never sinks in.
4. **Film length:** one field for the whole lift. The app spreads it over the steps and never drives a crane faster than its own speed; too short a length says the shortest that goes. Empty = as today.
5. The checks see the new start and end: at the moment the load comes off the crane carries all of it. **A lift proposed before this task keeps its film** until the user proposes it again.
6. **With it, from 0656a's report:** `planned_by` for sets with only slings round a part (3 or more, "equalised" / "dnv") leaves the marked rating out of Rigging's row; the gear window has it. Same number in both, with a test.

**Independent tester (yes):** ten lifts from and onto uneven ground, a deck and a trailer, with one to four legs; looks at every tenth picture for a load in the air, in the ground or a sling through a part.
**Done when:** both of 0830b's lifts start and end standing with the same check colours as before or a reason for each that changed · one green `[full run]`, `changes/0852m.md`, report, queued.

## Report 0852m (28 Dec 2026)

**The fault, repeated first.** On 0830b's two lifts the film began with the load 1.75 and 1.48 m in the air, 5.2° and 9.5° off level, and ended
on one corner.

**What changed**
- **A proposed lift starts and ends standing.** The load stands on what is under it (ground, deck, truck bed, slope), its slings hang slack.
  The hook goes up, the slings go tight, the load comes off, then the crane hoists. At the end the same the other way round.
- **A load that hangs off level** turns onto its lowest corner first and settles; it does not go into the ground.
- **Hang it level** (Rigging, and Lift path & checks): one click. A chain gets whole links, so a little tilt can stay.
- **Film length** (Lift path & checks): one number; 0 = the app's own. Too short: "Too short for the crane: 31 s is the shortest."
- **The checks** count from the moment the load is off the ground, with all of it on the crane.
- **A lift proposed before keeps its film** until Propose again. Hung on the hook again after the proposal: Check along the path now says so.
- **Set down** at a frame where the film shows the load standing leaves it there (it tipped up again before).
- **Slings round a part, 3 or more, "Equal share" / "Share x 1.25":** Rigging showed 24.9 % where the Lifting gear window showed 29.8 %. Now both
  show 29.8 %.

**The two lifts of 0830b, before and after** (web machine)

| | Lift 1 | Lift 2 |
| --- | --- | --- |
| Gap under the load at the first and last frame | 1.75 m → 0.000 m | 1.48 m → 0.000 m |
| Off level there | 5.2° → 0.0° | 9.5° → 0.0° |
| Hang it level: off level while it hangs | 5.2° → 0.9° | 9.5° → 0.7° |
| Film, own length / shortest | 47 s / 41 s | 54 s / 42 s |
| Check colours and values | all as before | all as before |

Clearance stays red in both (0.07 and 0.25 m, the crane's counterweight to a ship's rail): a true finding of 0852l's check. With lift 2 hung
level it is 0.00 m: the load then swings through one of the ship's ropes.

**Measured** (web machine, 4 cores, no graphics card): Propose takes 0.3–0.5 s on these lifts. Not measured on a very big model; it looks only at
the parts under the load there.

**Independent tester** (a subagent that did not write the code): 18 lifts from and onto ground, slopes, bumps, decks and narrow beds, with one to
four legs, a spreader and slings round a pipe. 10 of its 19 tests failed on the first version. The worst: a box that sticks out over a narrow
truck bed fell through it, by up to 1.1 m. The faults it found are mended; the peak speeds it noted stand under Left open. Its tests are in `tests/test_lifting_ground_independent.py`, with five of
mine added; all 24 pass. One is a rough sea: the load stands still on a deck that rolls up to 3°.

**Left open**
- **The slings stay on the load.** The brief says "the hook comes down … hook up"; the film shows the hook going from slack to tight and back, not
  the hooking on and off. A question for the owner whether he wants that shown.
- **3D web page:** the slings are drawn straight there all along, so they do not quite meet the load while it stands.
- A load drawn a little inside what it stands on starts as drawn; the app says by how much.
- Without a Real speed, a crane's "usual" speed is the average of a step; the peak is higher (slew 6.3°/s against 4 in the tester's run). As before.
- Not tried: A-frames, a load on a loader's fixed hook, Windows, the owner's own models.

**Tests:** `test_lifting_landing`, `test_lifting_ground_0852m`, `test_lifting_marked_0852m`, `test_lifting_ground_independent`; PC-check line
`lifting.standing`; tour stop `lifting_ground`; guide with two new pictures.

**Runs on GitHub:** the first push ran in full by itself: two lists of functions and PC-check lines were out of date. First `[full run]`:
174 jobs green, one test red because of this change (a stand-in load without a field), and two pieces stopped because GitHub's own download
of the repository hung, so their tests did not run. Second `[full run]`, on 01ab7664 with 0926 merged in: green, 178 jobs, those two pieces too.

**Model and effort:** Opus · High, right: the tester's findings needed new geometry. One subagent (the tester).
