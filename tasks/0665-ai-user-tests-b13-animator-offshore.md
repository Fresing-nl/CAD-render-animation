# 0665 – AI user tests, wave 5, block B13: Animator and offshore (findings only)

**Who:** worker · **Status:** done – findings (14 Dec) · **Branch:** `task/0665-ai-user-tests-b13-animator-offshore`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0665-ai-user-tests-b13-animator-offshore.md`, `tasks/0665/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Run a block the way **0550** did (read `tasks/0550-ai-user-tests-b10.md` "Do" and its report's lessons, `tasks/0436-study-ai-user-tests.md`
"How to run" / "Rules that keep findings real", the helper brief `tasks/0436/brief_template.md`, the driver
`tasks/0436/drive.py` + `fr_drive.py` copied out of the repository). **The version:** the newest `v0.2.*` tag when you
start (0.2.523 at the time of writing) – name it. **No AI tester has used the app since 0.2.389 – 134 versions.**
Write each job in the persona's own words in `tasks/0665/jobs.md` first; never tell a helper where a button is. Helpers
Sonnet · High unless a job needs judgement of looks (Opus). Each row of findings: what the persona wanted, what they did,
what happened, severity, a proof (log line / screenshot crop / a minimal repro), and **"already a row?"** (grep TASKS.md
and the open study pages first – known rows are listed, not re-found).

| helper | persona | jobs (their words) |
|---|---|---|
| 1 | Skilled animator (A), knows Blender | a 60-second film: exploded view played (0480f–j), camera on a curve (0528) with a closed loop (0551d), a screen step (only if 0579d merged – else note it), hand keys kept (0527), Full access to Blender's own tools and back; a workshop background drawn (0620) with real looks (0621) and doors that open (0622); terrain outdoors (0627) |
| 2 | Offshore engineer (O) | the cable-lay line as one cable through carousel, tensioners gripping (0532b/c), chute, quadrant; the vessel on a sea state (0403 – 0405, 0554); a fine-sea still close to the hull (0404); the Lay vessel lesson (0535); a 3D page of the lay |

Also: render each film's middle frame at Final once and say whether it would pass as a real photo (see 0676 for the
full looks audit – only flag, don't duplicate).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0665/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0665/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)


**Chat / date:** Claude Code on the web (Opus · High), 13 Dec 22:5x – 14 Dec 09:xx. Tag **v0.2.523** (`43e94f5`), the
4-core web machine (15 GB, no graphics card), the real app under xvfb at 1920 × 1080. Helpers: **A** Sanne, animator
(Opus), **O** Ingrid, offshore engineer (Sonnet · High), and **O2** = Ingrid again for her second job (Sonnet · High).
Both first helpers stopped after ~10 min on the account's weekly usage limit (23:07) and the container restarted
overnight; both were resumed at 08:03 from a fresh app start. Jobs: `tasks/0665/jobs.md`. The **Screen step (0579d)**
is not in v0.2.523 (brief later, after 0585g): not tested.

### In short (for the owner)

- **No crash, no lost work.** Both "the app was gone" notes were the test driver's own clean quit (`app.log`: "Blender
  quit" after the save). The reboot was handled well: "Work that was never saved – Open the backup" gave back both
  testers' work, the camera path included.
- **The worst: the offshore engineer could not draw the lay line's cable by clicking** – 4 of 4 tries refused with
  texts like "'a bend' and 'a bend' overlap" or "… 77.9 mm beside the cable … a bend has too few points". I repeated it
  (Blender as a module): coil → sheave → both deck rollers → chute (the four rollers inside the tensioners left out, as
  an engineer would) is **refused**; the same with one deck roller is accepted. Nothing says the four hidden tensioner
  rollers are needed, the error is cut to 5 words in the panel, and a click on a flat face ends the route at once.
  In the lesson she got through only with "Do it for me" (3 of 9 steps).
- **The animator's own key does not move with its step:** a key she raised on the trolley (an exploded-view piece) stayed
  on its old frame when she made the explode step shorter – the trolley jumps up while the crane goes back together. The
  tooltip promises "keeps your change, also when a step gets another time" (it does so for joints only – code read).
- **The lay lesson accepts any Run motor step** (not its 12 m/min for 10 s) and shows its **own cable in red** (bend
  R 0.16 m under the MBR 1.2 m).
- **The 3D page of the boat "on its sea" came out on white** – the sea is there, but in a closed fold "Surroundings on
  the page", whose default is "the machine alone".
- **Worked well:** search ("exploded", "keys") found the right functions; "Explode · hold · back" made three steps at
  once; Orbit 360 → Make it a curve → a closed loop; Full access with Blender's whole Graph Editor and back; the hall from
  the DXF ("4 walls and 0 openings found", "1 door found", Open the doors as a step); North Sea → Hs 1.95 m, Tp 7 s and
  "Move with the sea" in seconds; the lay lesson's Into-the-sea numbers (layback, angle, tensions).
- **Would the middle frames pass as photos?** The hall: almost (cladding, downpipes, concrete apron read real; the black
  door opening and too even streaks give it away). The exploded crane in a dark studio and the boat at sea: no (clean
  CG, uniform hull, see-through water at the hull). Final renders in `tasks/0665/` ("Final frames").

### Choices for the owner

1. **Drawing a lay line's cable:** ★ **(a)** fix the click route (F1: plain refusals that name the click, a hint that the
   tensioners' inner rollers belong in the route, a flat face asks before it ends the route) **and** bring the planned
   "Lay line" helper window (0532e, "later") forward – Ingrid's own wish was "let me name the parts in order from a
   list". (b) only F1. Why ★: 4 of 4 click routes failed for an engineer who knows the line.
2. **The lay lesson's red bend warning:** ★ make the lesson's cable pass its own check (rollers / chute large enough
   for the Ø 120 mm cable, or the cable's MBR typed in the lesson) – a lesson must not teach a red warning. (b) a line
   in the lesson that says it is on purpose.
3. **3D page of a project with a sea:** ★ start the page's "Surroundings on the page" as **As the project** when the
   project has a sea or vessel motion (today "the machine alone" in a closed fold). Why: "boat on its sea" came out on
   white and she did not find the fold.
4. **A key set by hand on an exploded-view piece:** ★ it moves with its step like a joint's key (the tooltip already
   promises it). (b) it stays where it is, and the tooltip / Build's note says so.

### Rows, worst first

Helpers filled up to "hurts"; lane, cause and file are the worker's (repeat = done again by the worker; code read =
cause read in the code, not run). "already a row?" = checked against TASKS.md (open rows), the running studies
0663 / 0676 and 0664's report on 14 Dec 09:0x.

| # | who | job | what they did → what happened | should happen | how often | kind | hurts | proof | cause / where | already a row? |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | O | O7 | Draw cable route on her STEP: coil → guide sheave → rollers / deck rollers → stern chute (→ quadrant / Enter) → "The path of 'Cable 1' cannot be read: …" in 4 forms ("'a bend' and 'a bend' overlap: no straight run fits…", "'STERN CHUTE' and 'STERN CHUTE' overlap", "… 247.8 mm beside the cable … a bend has too few points on it to be read, or it is no round bend") | a cable, or a refusal that names her click ("the deck rollers lie in a straight line – click only one, or add the tensioner rollers") | 4 of 4 + O2 1 of 1; **repeat (worker, module): coil, sheave, 2 deck rollers, chute → refused "77.9 mm beside … 24.40 m from its start"; with 1 deck roller → accepted 25.59 m; the lesson's 9 clicks → accepted** (`tasks/0665/repeat_route_clicks.py`) | wrong | 3 | `o1_route_cannot_be_read.jpg` | the route's read-back check (`paths.draw_cable` → `PathError`) refuses a route whose rollers lie on one straight run without the tensioner rollers between them; F2 "a roller in line is lifted" (0532b) does not cover two rollers in line after a free span | no (0532b's F2 is the nearest; 0532e is the list window) |
| 2 | O, O2 | O7, O8 | The tensioners cannot be put in the route: their pads read "Flat face", the four rollers inside them are in dark frames (O2: ~10 min, not found); the route's prompt never names tensioners; they are done later under Tracks and belts | the route says "the rollers between a tensioner's tracks" and lets them be picked (X-ray / a list), or the tensioner is one click | 2 of 2 + 1 | missing feature | 3 | `/root/d_O/s53–s55`, `/root/d_O2/z1` (not kept) | prompt `ops_drawn.FRESING_OT_cable_draw._next_prompt` (code read); the lesson says it in its "More" only | no |
| 3 | O, O2 | O7, O8 | A click on a flat face (a roller's end cap, the sheave's side) **ends the route at once** – a 0.01 m cable and 2 joints left; the hover says "Flat face – axis at right angles to it", never "this ends the cable" | the hover says "ends the cable here", or it asks | 3 of 3 + 2 of 2 | wrong / friction | 3 | `/root/d_O2/c10, c15` | by design in `ops_drawn.FRESING_OT_cable_draw._click` (a non-round face = the end; code read) | no |
| 4 | O | O7 | The route's refusal in the left panel is cut after ~5 words ("cannot be read: The path…"); the whole text only in the tooltip of a small "i"; the names are not hers ("a bend") | whole text, wrapped, naming the click | every refusal | words | 2 | `o2_route_error_cut_short.png` | `ui_paths.py` / the left panel's notice row | no |
| 5 | A | A12 | Raised the trolley's Z key in the Graph Editor (an exploded-view piece, frame 976), shortened "Exploded view 1" 19 → 15 s, Build & play → the key stays on frame 976, now inside "Together from Exploded view 1": the trolley bumps up while the crane closes | the key moves with its step (the tooltip: "keeps your change, also when a step gets another time") | 2 of 2 | wrong | 2 | `a1_hand_key_stays_in_together_step.jpg` | code read: `animation._lay_hand` carries **joints'** hand keys by their steps' windows (`core/hand_keys.carry`); a piece's own keys (`kept_edits` "extra") are kept but never carried | no (0551d / 0527 are done; this case is new) |
| 6 | O2 | O8 | Lesson "Lay vessel", step 6: pressed Add a Run motor step only → done, on to Build & play (10 m/min, 5 s, "0.83 m of cable" – the text says 12 m/min for 10 s, named Lay); step 4 "layback 30 m" also went to done by itself (30 m is the default) | the step waits for its numbers, or the text drops them | 1 of 1, **confirmed (code read)** | wrong | 2 | `/root/d_O2/s57_s.jpg` | `lessons/lay.py`: `done=lambda sc: lay_step(sc) is not None` (any motor step paying out) | no |
| 7 | O2 | O8 | The lesson's own cable shows red: "Bend at 'CABLE ROLLER': R 0.16 m – under the MBR" (MBR 1.2 m = 10 × Ø 120) | a teaching model that passes its own check | 1 of 1 (every lesson run: the model) | wrong | 2 | `/root/d_O2/s54c.png` | `test_lay_lesson.step` rollers Ø 320 mm under a Ø 120 cable; the repository's own test filters it (`tests/test_paths_lay.py`: `paths_sea.without_default_mbr`) | no (0532d = MBR along the whole cable) |
| 8 | O2 | O8 | 3D page of the boat on its sea → the boat on white; "the page has no sea option" | the sea on the page | 1 of 1 | missing (findable) | 3 | `/root/d_O2/web/page_s.png` | code read: the sea **is** there – `ui_web3d.draw_surroundings`, a closed fold "Surroundings on the page", `env_mode` default `NONE` ("the machine alone") | no |
| 9 | A | A13 | After the hall was made, the film camera (closed orbit fitted to the crane) runs above the roof – the middle frame is roof sheets; Fit camera to the whole motion again: the same; no word | keep the camera inside, or say "the camera is above the roof" | 2 of 2 | wrong | 2 | `a3_film_camera_above_hall_roof.jpg` | the orbit's radius from the crane, the hall not looked at (suspected) – `cameras.py` | no |
| 10 | A | A13 | 3/4 hero, low with Whole model framed the hall wall, the crane not in the picture | frame the machine; the hall is surroundings | 1 of 1 | wrong | 1 | `a_job2_middle_frame_hall_preview.jpg` | "Whole model" counts the workshop's parts (suspected) – `cameras.py` | no |
| 11 | A, O2 | A12, O8 | Esc over a render ("Esc over the picture … stops it" / "Esc or X stops it") does nothing; Blender's X in the image header unlinks the result; only the status bar's X / Close stops it | Esc stops it | A 2 of 2, O2 2 of 2 | wrong | 2 | `/root/d_A/r47–r49`, `/root/d_O2/s145_s.jpg` | `ops_main.RenderStill`'s Esc (not read) – check on the owner's PC too | no |
| 12 | A | A13 | The Surroundings maker window has no Close and Esc does nothing; the Fresing / Window / Lead motions menus open **behind** it, Build & play is under it; she left through the menus with the arrow keys | a Close button; menus on top | 3+ | friction | 2 | `/root/d_A/r97, r98` | no window manager here (no title bar X) – the menus behind a window need the owner's PC; Close / Esc: `maker_window.py` | no |
| 13 | A, O2 | A12, O8 | The side panel moves by itself after a number is typed / a scroll; the next click lands on another button: "Cut to" dropped her Orbit step (Ctrl+Z saved it); Ingrid's clicks landed on Make a product video, then Time test (a queued job), and the Assembly instructions window | the panel stays still (CLAUDE.md "The panel stays still") | A 2, O2 3 | wrong / lost work (undone) | 2 | `/root/d_A/s58, s59`, `/root/d_O2/s63, s113` | not found (driver lag on a busy 4-core machine may add to it) – a repeat on the owner's PC first | 0436 pilot row 8 (side panel jumps after a glowing click) – a related row |
| 14 | A, O2 | A12, O8 | Smallest picture size 540p; Final there = 9–10 min, Best 37–41 min on this CPU; Blender's Output % (70) was put back to 100 at F12 | a 50 % size, or keep Blender's % | 2 | friction | 2 | `/root/d_A/r54, r62` | `render.apply_quality` sets `resolution_percentage` (code read) | no |
| 15 | O2 | O8 | The touch-down camera that "Do it for me" made shows a grey wedge and a black line, not the lay; View > Frame All shrank the ship to a dot; the solid view shows no sea | a lesson view that shows ship, cable and seabed | 1 of 1 | wrong | 1 | `/root/d_O2/s115.png` | `lessons/lay.py` `_camera` | no |
| 16 | O2 | O8 | "Render this view" and Picture say "Saved in …/Fresing Render/Renders"; the picture went to "Workboat lay line – for the customer/" | the path shown is the path used | 2 of 2 | wrong / words | 1 | `/root/d_O2/s140_s.jpg` | the line before a save vs `render.dir_for` (suspected) | no |
| 17 | A | A13 | Make terrain switched her Dark studio light look to Outdoor sun, no word | say so, or keep it | 1 of 1 | wrong | 1 | `/root/d_A/r40, r113` | `maker_terrain.py` | no |
| 18 | A | A13 | Doors from layer… with Kind Sectional made "Roller door o1" | a sectional door, or say the layer's kind wins | 1 of 1 (suspected) | wrong | 1 | `/root/d_A/r87` | `maker_workshop.doors_from_layer` | no (0621d is the doors' looks) |
| 19 | A | A13 | Concrete painted on the terrain shows only in Map view, not in the solid 3D view | seen in the 3D view | 2 of 2 | friction | 1 | `/root/d_A/r103–r105` | `maker_terrain.py` | no |
| 20 | O2 | O8 | 3D page panel "1.6 MB", file 2.47 MB | the real size | 1 | words | 1 | `/root/d_O2/s157_s.jpg` | `ui_web3d.py` estimate | no |
| 21 | O | O7 | North Sea: the field Tp 7 s, the line under it "Tp 6.74 s" | one number | 1 of 1 | wrong | 1 | `/root/d_O/r90` | measured vs typed Tp (0401's `measure`) – cf. K9 | K9 = 0550 row 11 (typed values); this is the preset |
| 22 | A | A12 | Words: a step row's tooltip is Blender's "Animation step row / Select List Item."; the Picture window's first line cut ("Best, 960 × 540 – t…hows once it starts"); the plan's file browser starts with "Crane launch.blend" as the file name | plain words, whole text, an empty name | 3 | words | 1 | `/root/d_A/s33, r45, r75` | `ui_motion.py` list, `ops_make.py`, `ops_maker_plan.py` | no |
| 23 | O, O2 | O7, O8 | The pick tool takes the gizmo and the left panel's buttons as "Missed the model"; a View-menu click ends the pick without a word; the route's prompt is only in the status bar | the gizmo and the left panel still work during a pick; the prompt in the view | 2 of 2 | friction | 1 | `/root/d_O2/s10_s.jpg`, `/root/d_O/r14` | `hover.prompt` (status bar + mouse text); `ops_drawn._Picker` | no |

**Known rows met:** K2 (0550 row 3, the view stays shown after Close) 1× – but the film was built **assembled**, so 0551b's
fix holds; K4 (0550 row 7, Show its keys / Back to Previous) **not seen** – fixed; K9 (Hs / Tp behind the fold) 1×, K10
(MBR only for the frame shown, → 0532d) 1×; K3, K11 not met. **Withdrawn:** A's row 13 and O's row 11 ("crash
(suspected)": the driver's stop quits the app cleanly first, then said "nothing to stop") – method.

### What worked well

- **Sanne (A):** the app's search ("exploded", "keys") found the right function at once, and "Your own keys with I – kept by
  Build" taught her the rule; **Explode · hold · back** made three steps in one click; Starts "At a time", Lasts, Constant
  speed "felt like animator controls"; **Orbit 360° → Make it a curve** gave "a curve through 7 points – a closed loop" with
  Closed loop ticked, Edit in the view + Esc "as it was" worked; the status texts "The animation is built: a move now
  would be undone at the next Build…", "That is a Blender key – Fresing > Show all of Blender gives you Blender's keys",
  "Built with your own keys"; **Show all of Blender** gave the whole Graph Editor (N panel, real keys) and Back to
  Previous brought the timeline back (0550's K4 fixed); the **Animator** workspace; the hall from the DXF: Walls from
  layer… "4 walls and 0 openings found", Doors from layer… "1 door found", **Open the doors** as a lead motion she could
  put in the film; roof lights, high-bay lamps, cladding, downpipes and a corrugated roof that read real; Make terrain in
  ~15 s.
- **Ingrid (O, O2):** the set-up's "Offshore & cable laying" tick; a 253-part STEP imported in 2 s with its own names in
  the tree (CAROUSEL, ARM, QUADRANT, TENSIONER :1 / :2); hover names with sizes ("DECK ROLLER Shaft Ø300 mm");
  "Stopped: nothing was drawn" and Backspace = undo the last click; **Ocean type North Sea → Hs 1.95 m, Tp 7 s, Bft 5,
  sea state 4**, and **Move with the sea** at once "roll ±5.6° every 6 s, pitch ±4.7°, heave 0.70 m"; the Learn window's
  Lay vessel with View / Show me / Build it yourself; "Do it for me" drew the whole route (24.97 m, 8 contacts) and set up
  the tensioner tracks; **Into the sea**'s summary (layback 30 m, 60° leaving angle, 3 kN at the seabed, 6.1 kN at the top,
  weight in water) – "the kind of check a cable engineer needs"; Render this view's one window (Quality, Size, Save to);
  the 3D page in 15.8 s with two ready views, clean in the browser (no console errors).
- **Both:** after the overnight reboot, "Work that was never saved, from 13 Dec 23:07 – Open the backup" gave everything
  back.

### Missing features (the personas' words)

| who | wish | jobs |
|---|---|---|
| O, O2 | "Let me pick the tensioner and say the cable is gripped by it." · "Let me draw the cable by naming the parts in order from a list." · "One place that lists the cable's contacts so I can pick the tensioner rollers." (→ 0532e) | O7, O8 |
| O | "Tell me in words which of my clicks broke the cable." · "Show the route as I click, with dots and numbers." | O7 |
| O2 | "The sea and the water on the 3D page for my manager." · "Let me see the whole lay running from the side, the cable going into the sea." · "A bend check for the whole lay, the tightest bend over all moments" (→ 0532d) · "A real MBR for a power cable, typed in." · "Say 'hull close up' for the camera instead of orbiting by hand." | O8 |
| A | "Let my hand keys ride with their step, or let me pin them to the step." · "A camera inside the hall, or a warning when my camera is in the roof." · "A Close button on the Surroundings maker." · "A 50 % render size, or respect Blender's percentage." · "Pick the crane, not the hall, for the hero camera." | A12, A13 |

### Did they finish?

| job | result | file (on the web machine) | verdict |
|---|---|---|---|
| A12 film | **partly** – a 60 s film: explode · hold · back, a closed-loop orbit curve, her key kept through a plain rebuild; not kept through a re-timed step (row 5); not rendered as a film (rule) | `Documents/Crane launch.blend`; middle frame Preview 960 × 540 `…/Crane_launch_Animation_camera_960x540_preview.png` (136 kB) | "Clean orange and black CG parts floating in a black void; the boom and pedestal cut off at the edges" – not a photo |
| A13 hall + outdoors | **partly** – the hall from the DXF (walls, roof lights, lamps, a door that opens in the film), terrain with painted concrete, an outside shot; the camera never inside, the crane not in the hero shot | same project; `…/Crane_launch_3_4_hero_low_960x540_preview.png` (2.3 MB, 3 min 03 s) | "Almost: cladding streaks, downpipes and the concrete apron read real; the pitch-black door opening and an empty scene without the crane give it away" |
| O7 lay line | **partly** – import, North Sea Hs 1.95 m, vessel motion; **no cable** (rows 1–4), so no cable following the sea; the 3D page came in O8 | `Fresing Render/Recovered projects/Workboat.blend` (2.3 MB) | "I would ask a colleague. The cable tool hated me." |
| O8 lesson + tender | **partly** – all 9 lesson steps "Lesson finished", 3 of them by Do it for me and step 6 without its numbers; the lay played; the still is a medium view of the whole boat (Preview); the 3D page without the sea (row 8) | `Fresing Render/Test lay lesson.blend` (1.8 MB); still `…/Workboat_lay_line_View_2026-12-14_084638.png` (2.4 MB, 1:03); page `…/Workboat lay line web 3D.html` (2.47 MB, 180,206 triangles) | the lesson "shows a lay spread, but the MBR is broken by its own rollers and the pick work is hard"; the still "would not pass: a flat uniform dark grey hull, see-through water at the hull with a teal glow, no foam or reflection where hull meets water; the calm sea itself looks good" |

### Final frames (rendered by the worker, alone on the 4 cores, after the helpers)

`tasks/0665/render_final_middle_frame.py` in the installed app (background Blender, the project as the persona saved it,
the app's Final quality = 512 samples, OIDN, AgX, 960 × 540, the film's middle frame). On a real photo: flagged only –
the looks audit is 0676's.

| picture | time | would it pass as a photo? |
|---|---|---|
| `final_a_film_final.jpg` – the crane at 50 % of its explode, Dark studio, the film camera | 75 s | **No** – a clean product render (orange, black, a black void); that is the Dark studio's choice, not a fault. The boom and pedestal touch the frame's edges at mid-film (the orbit is fitted to the assembled crane) |
| `final_a_hall_final.jpg` – the hall from the DXF, 3/4 hero, low | 322 s | **Almost** – cladding, downpipes, plinth and apron read real. Giveaways: the dirt streaks sit at the same place on every panel (a repeat you see at once), the open door is pitch black inside (no interior light), and the machine is not in the shot (row 10) |
| `final_o_hull_final.jpg` – the workboat on the calm Detailed sea, 3/4 hero, low | 149 s | **No** – the sea, its ripples and the sky are good; the hull is one flat dark grey with no paint wear, waterline band or weld lines, a light sheet of foam / water lies flat round the bow and stern, and the water at the hull is see-through with a teal glow and no reflection of the hull |

The app's own estimate for these at Final was ~9–10 min each (row 14 / method note 5): measured 1.3–5.4 min.

### Pictures (`tasks/0665/`, test models only)

`o1_route_cannot_be_read.jpg`, `o2_route_error_cut_short.png` (rows 1, 4) · `a1_hand_key_stays_in_together_step.jpg`
(row 5: the trolley's key at frame ~976 inside "Together from Exploded view 1") · `a3_film_camera_above_hall_roof.jpg`
(row 9) · `a_job1_middle_frame_film_preview.png`, `a_job2_middle_frame_hall_preview.jpg` (the helpers' Preview frames) ·
`final_a_film_final.jpg`, `final_a_hall_final.jpg`, `final_o_hull_final.jpg` (the worker's Final frames) · scripts
`repeat_route_clicks.py` (row 1's repeat), `render_final_middle_frame.py`.

### For the lead – proposed tasks (number left blank; one owner per file set, so they can run side by side)

Files held now (TASKS.md 14 Dec 09:0x): **0585g** (`props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`,
`ops_motion.py`, new `blender/steps/`), **0621f** (the workshop looks tab: `ui_maker_workshop.py`, `maker_looks*.py`),
studies 0663 (sales / newcomer, also the 3D page), 0669, 0670, 0676 (looks with no set-up: the hull and the hall's
looks belong there – only flagged here).

| F | rows | title | files owned | waits for | model · effort |
|---|---|---|---|---|---|
| F1 | 1, 2, 3, 4, 23 | **Cable-lay L1b: a lay route that an engineer can click** – coil → sheave → two rollers in line → chute is read (or refused naming the click and what to do); the prompt names the rollers between a tensioner's tracks and shows in the view, not only the status bar; a flat face says "ends the cable here" before it ends the route; the refusal wrapped in full in the panel; the gizmo / left panel usable during a pick; a test per refusal the helper met (`tasks/0665/repeat_route_clicks.py` as the start) | `blender/ops_drawn.py`, `blender/paths.py` (route read-back only), `blender/drawn.py`, `ui_paths.py` notice row, `tests/test_paths_lay.py` | – (0532d after it, or brief them together) | Opus · High |
| F2 | 6, 7, 15 | **Lay lesson fixes** – step 6 done only at 12 m/min for 10 s named Lay (step 4: the layback typed, not the default), the lesson's cable passes its own MBR (owner's pick 2), the touch-down camera of Do it for me shows ship, cable and seabed, a "show the whole lay" view in the lesson | `blender/lessons/lay.py`, `tools/make_test_lay.py` (lesson model) + its STEP copies, `tour_sets/lay.py` | owner's pick 2 | Sonnet · Medium (Opus if the model changes) |
| F3 | 5 | **Hand keys on a piece ride with its step** – a piece's own keys (exploded-view pieces, `kept_edits` extra) carried like joints' hand keys (`core/hand_keys.carry`), or Build's note says they stayed | `blender/animation.py` (hand-key part), `core/hand_keys.py`, `tests/test_hand_keys*.py` | **0585g** (holds `animation.py`); owner's pick 4 | Opus · High |
| F4 | 9, 10 | **Cameras and surroundings** – "Whole model" / hero shots frame the machine, not the workshop / terrain; an orbit or Fit camera that ends above a roof or inside a wall says so | `blender/cameras.py`, `core/` camera framing | – | Opus · Medium |
| F5 | 11, 14, 16 | **Render window small fixes** – Esc stops a render as the hint says; a size below 540p (or Blender's % kept); "Saved in …" names the folder really used | `blender/ops_main.py` (`RenderStill`), `blender/ops_render_view.py`, `blender/render.py`, `core/presets.py` | – | Sonnet · Medium |
| F6 | 12, 17, 18, 19, 22 (plan browser) | **Makers small** – the Surroundings maker gets Close + Esc; Make terrain keeps (or names) the light look; Doors from layer takes the picked Kind or says why not; painted ground shows in the solid view; the plan's file browser starts empty | `blender/maker_window.py`, `maker_terrain.py`, `ops_maker_terrain.py`, `maker_workshop.py` (`doors_from_layer`), `ops_maker_plan.py` | **0621f** for `ui_maker_workshop.py` / `ops_maker_workshop.py` if touched | Sonnet · Medium |
| F7 | 8, 20 | **3D page: the project's sea** – `env_mode` "As the project" when the project has a sea / vessel motion (owner's pick 3), the fold open when the project has one, the page's size line true | `blender/ui_web3d.py`, `props.py` (`env_mode` default – an edit: full run), `blender/ops_web3d.py` | owner's pick 3; 0663's 3D-page rows | Sonnet · Medium |
| – | 13 | **The side panel moves under the mouse** after typing / scrolling – first a repeat on the owner's PC (the 4-core machine with two apps lags), then a study row | – | owner's PC | – |
| – | 21, 22 (words) | to each file's next task (`ui_motion.py` step row tooltip after 0585g; `ops_make.py` Picture window first line; North Sea's Tp line in the sea's lane) | – | – | – |

### Coverage reached (what the helpers really used)

| planned (the task's table) | reached? |
|---|---|
| exploded view played (0480f–j) | yes – Explode · hold · back, the window's Explode / Close; trail lines and unscrewing (0480h, j) not looked at |
| camera on a curve (0528) + closed loop (0551d) | yes – Orbit 360 → Make it a curve → Closed loop, Edit in the view |
| a screen step (0579d) | **not on v0.2.523** – not tested |
| hand keys kept (0527) | yes – kept through a rebuild, **not** through a re-timed step on a piece (row 5) |
| Full access and back | yes – Show all of Blender, Graph Editor, Back to the Fresing window |
| workshop from a plan (0620), real looks (0621), doors that open (0622) | yes – Load plan, Walls / Doors from layer, roof lights, lamps, Open the doors as a step; the looks tab (0621f) is still running, not on the tag |
| terrain outdoors (0627) | yes – Make terrain, Concrete paint, Map view |
| one cable carousel → tensioners → chute → quadrant (0532b / c) | **no by clicks** (rows 1–4); yes by the lesson's Do it for me (tensioners gripping); the quadrant not reached |
| vessel on a sea state (0403 – 0405, 0554) | yes – North Sea, Move with the sea; the fine sea's Quality Medium / High (0404) and the curved horizon (0405) not looked at |
| a fine-sea still close to the hull (0404) | partly – Detailed sea, a medium view (not a close-up) |
| the Lay vessel lesson (0535) | yes – Build it yourself, all 9 steps |
| a 3D page of the lay | partly – the page of the boat, without sea or cable |

**For the next wave:** the screen step (after 0579d), the quadrant step, the fine sea's High quality and horizon, the
cable following the sea by clicks, the exploded view's trail lines and unscrewing, the workshop looks tab (after 0621f).

### Method notes

1. **Usage limit + reboot:** both helpers stopped at 23:07 on the account's weekly limit after ~10 min; the container
   restarted overnight. Resumed 08:03 (same settings folders, homes and drive folders; the backups were in the homes).
   Ingrid's first helper spent its whole shot budget (215) on job 1; her job 2 ran as a fresh helper (O2) with her home.
2. **Driver additions** (kept outside the repository, as 0485's note 1 – for the task that moves the driver to `tools/`):
   `--home` (Documents / Pictures / Videos / Desktop / Downloads), `TMPDIR` per app, `--display` per helper (`xvfb-run
   -n`), `xvfb-run -f <drive>/xauth`, `stop` quits cleanly then kills (it then prints "nothing to stop" – both helpers
   took that for a crash: **change the message to "the app has closed"**), `crash` = kill -9, and `browser.js` (Node
   Playwright, SwiftShader, 1366 × 768 / `--phone`). No `xdotool` on this machine (no `key … real`).
3. **The worker's own slip:** my driver test started the app once on Sanne's settings folder with another home; her
   set-up then showed `/tmp/claude-0/h_dtest/…` as the Documents path (the first start's folders are remembered) – not a
   row.
4. **Render lock:** both helpers once let a render start without it (the set-up's PC test renders by itself; O2's
   stray click started a Time test); Sanne's lock vanished at ~08:17 (another helper's `rmdir` at its end). A lock with
   the holder's name in it would stop that.
5. **"Full quality" middle frames:** the helpers rendered Preview (128 samples) at 960 × 540 – the app said ~9–10 min
   at Final and 37–41 min at Best on the shared CPU, over the brief's 6 min. **The worker rendered the Final frames
   afterwards, alone on the 4 cores** (section "Final frames"): 75 s for the crane frame – the app's estimate of ~9 min
   came from the set-up's speed test, made while two apps shared the processor (an expectation on the owner's GPU: much
   less).
6. **The side panel's lag** (row 13) may be made worse by two apps + their helpers on 4 cores; that is why it waits for
   the owner's PC.
7. **Proof shots:** only the pictures listed under "Pictures" are in `tasks/0665/`; the other shot names in the rows
   (`/root/d_A`, `/root/d_O`, `/root/d_O2`) stayed on the web machine. No helper read app code, settings or `app.log`.
8. **Numbers:**

| helper | wall time | shots | app waits |
|---|---|---|---|
| A Sanne | 22:57–23:16 + 08:03–08:34 (~50 min) | 208 | import ~15 s; Build & play 10–12 s; terrain ~15 s; Preview 960 × 540 1–2 min and 3 min 03 s |
| O Ingrid | 22:57–23:07 + 08:03–08:17 (~25 min) | ~215 | import 2 s; Learning hub 344 s; sea / vessel motion < 6 s |
| O2 Ingrid | 08:18–08:50 (32 min) | ~210 | Do it for me < 10 s; Build & play ~20 s; Preview 1:03; 3D page 15.8 s |

Tokens (the harness's count): A 342,410 (275 tool calls), O 332,679 (192), O2 344,101 (384).

