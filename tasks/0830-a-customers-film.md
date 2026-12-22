# 0830 – AI user tests: a film for a customer, from file to MP4 (0830a – 0830c, findings only)

**Who:** three workers side by side · **Model:** Opus · effort Medium (helpers Sonnet · Medium) · **Status:** open – all three can start
**Started by:** lead, 22 Dec 2026. The owner sells animation work made with the app from January: the way from a customer's STEP file to a finished film must be short and without surprises. The last user tests (0483 – 0485) were on 0.2.340.
**Area:** findings only: `tasks/0830/<a|b|c>/`, this file, the TASKS.md row; pushes `[skip ci]`. No app code.
**Files:** only invented or openly licensed models from the repository and the Learn window. Never the owner's or a customer's, nothing of the private vessel, never the Fresing 400.

## The jobs

| Part | The job, as a customer would ask it | Must be used |
| --- | --- | --- |
| **0830a A machine that moves** | "Here is our STEP. Show how it opens, turns and closes. 20 seconds, our colours and logo, by tomorrow." | import settings, Describe the looks, Find joints…, lead motions, Propose three shots, a film from the queue, title and end card |
| **0830b A lift on a quay** | "Show our module going from the quay onto the deck, with the crane we rent." | a crane from the library, the gear window, lift path, the quay, sheet, film and 3D page |
| **0830c Cables and winches on a ship** | "Show the wire coming off the winch, round two sheaves to the load, and the cable over the deck into the sea." | Add drum, Draw cable route, Winch keeps it tight, Into the sea, vessel motion, film |

## How

Follow 0436's "How to run", "Rules that keep findings real" and brief template, with what 0483 added (`tasks/0483-ai-user-tests-b7.md`, "What waves 1 and 2 taught"). Per part: **two helpers who have not seen the code** do the same job on their own, one a CAD engineer who is new to the app, one who did three lessons first. They only see the screen and the guide.

Keep per step: minutes, clicks, where they stopped, what they looked for and did not find. Renders in Draft and short; the last film as a Time test.

## Done when (each part)

- [ ] did they finish, how long, and the film's or picture's result, looked at with a customer's eye
- [ ] **the ten places that cost the most time,** each with what would have saved it
- [ ] rows worst first, with a screenshot; known rows counted, not repeated
- [ ] a one-page recipe "from STEP to film" for this kind of job, in plain steps, that the owner can use in January
- [ ] fix rows grouped by file set, model · effort

---

## Report – 0830a (each part adds its own section)

_Not started._

---

## Report – 0830c (cables and winches on a ship)

**22 Dec 2026 · app 0.2.637 · 4-core Linux web machine without a graphics card, real app under a virtual screen.** Worker Opus · Medium,
two helpers Sonnet · Medium who saw only the screen and the guide. No app code changed.

### In short (for the owner)

- **You can take this kind of job in January, with the recipe below and one check.** Both testers had wire, winch, load, deck cable, sea and
  three-part film set up in under an hour. Neither would have sent their film as it was.
- **Two faults you must know, because nothing on the screen warns you:**
  1. **With Vessel motion on, Build makes the winch, sheaves and rollers turn wrong.** The load and the wire move right, the wheels do
     not. Wrong in both testers' films and on the app's own cable-lay test model. Vessel motion off: exactly right.
  2. **On a winch whose wire is a part of its own in the STEP, only that wire turns; drum and flanges stand still** (both testers,
     neither saw it). *Add drum* afterwards makes it worse or stops with a program error.
- **What went best:** *Lay line… > Find stations* found all 8 stations on the deck by itself, both times; *Winch keeps it tight* is one tick;
  hover names while picking; *Move with the sea*.
- **What cost the time:** views and cameras, clicking sheaves from the wrong angle, and film steps. Not the cable itself.
- **Three lessons first** saved time on wire and cable (about 12 minutes instead of 16) and gave four good tracks instead of three. They did not
  save time on cameras and steps, and they took 12 minutes themselves.

### Choices for the owner

1. **Rows 1 and 2 before the January jobs?** ★ Yes, both now: wrong turning in a customer's film is the one fault here the customer
   sees and you may not. **Owner, 22 Dec: "Repair both first"** (0845a, 0845b).
2. **Sea at the keel:** ★ the app proposes a water level (a third of the hull's height) and says so / or it asks "how deep does she lie?".
   ★ because both testers got a boat standing on the water, and a proposed value is one drag to correct.
   **Owner, 22 Dec: "Suggest a water level"** – the app proposes it; C6 can get its brief.
3. **"Where I look now":** ★ keeps exactly your view / or stays framing the whole model while *Whole model* is on. ★ because of its name.
   **Owner, 22 Dec: "Keep exactly my view"** – it always keeps the view, also with *Whole model* on.

### Did they finish, how long, what came out

| | Pieter – CAD engineer, new to the app | Ingrid – three lessons first (12 min) |
|---|---|---|
| STEP → film set up | 48 min, ~260 pictures of the screen | 55 min |
| Wire, winch, load, keep tight | yes (wire's end first on the post, not the load) | yes, 7 min |
| Cable over the deck into the sea | yes, *Find stations* | *Draw cable route* refused, then *Find stations* |
| Tensioner tracks | 3 of 4 | 4 of 4 |
| Sea, boat moves, name, MP4 set | yes | yes |
| Film | 20 s; time test 115.6 s a frame at 960 × 540 ≈ 16.1 h **on this machine without a graphics card** | 21 s; 80.4 s a frame ≈ 11.7 h, same machine |
| Rendered | 2 pictures | 3 pictures |
| Saved project | **not built any more**: adding tracks took the Build off, the tester thought it was built | built, plays |
| "Would you send it?" | no | no |

**The film with a customer's eye** (ten frames of Ingrid's, rendered by the worker, `0830/c/img/film_second_tester.jpg`): one sees at once
what it is – load up and down in the portal, cable from the carousel through the tensioners over the chute. Not sendable because: the
winch is a few pixels wide and its wire hardly visible (the customer asked for *that*); the cable's entry into the water is cut
off by the picture's edge; a broad white patch round the hull looks as if she steams; the wheels turn wrong (row 1). The yellow-black cable
is the app's power-cable look, right for the trade, but both testers asked about it. **One close-up of winch + sheave and one lower camera at
the stern would make it a draft to send.** Not judged: a full played film (too slow here).

### The ten places that cost the most time

| # | Minutes (P = Pieter, I = Ingrid) | Where | What would have saved it |
|---|---|---|---|
| 1 | P 7, I 7 | Views and cameras: view lost in grey, "Where I look now" zoomed away, cameras named alike | "Where I look now" = my view; names after what is in the picture; Home brings the model back (rows 8, 9, 15) |
| 2 | P 5, I 7 | Film steps: Move to instead of Cut to, a copied step lasts 0.0 s, camera name click does nothing | *Cut to* for a second camera; a copy keeps its length (rows 10, 11) |
| 3 | P 5, I 4 | Time test: waiting, and the wrong one of two buttons | One button per film, named after it (row 6) |
| 4 | P 4, I 3 | Clicking sheaves: a click on the side ENDS the wire; from the top it goes over, not under | A sheave's side counts as the sheave, as the guide says (row 7); *Flip side* named in the prompt |
| 5 | I 4 | *Draw cable route* refused a route and blamed the wrong part | Name the wheel whose other side works, or offer *Find stations* (row 4) |
| 6 | P 3 | Contact removed and added again came at the wrong place in the list | Up / down arrows, as the Lay line window has (row 12) |
| 7 | I 3 | Trying to put the cable over the arm's wheel: loops, "3.81 m too short" | Partly our own wrong words in the job (method notes); the app could say that side cannot work |
| 8 | P 3, I 1 | Tensioner tracks: "1 link was found", a missed pad | Say which click was wrong; one button for the second, equal tensioner (rows 13, 14) |
| 9 | P 2 | Wire's end on the post, load goes up without it | A warning that the wire's end does not move with a load (row 5) |
| 10 | P 2, I 3 | Import and save windows: *Import STEP* with nothing picked, warning over the button | A first click that picks (row 17) |

### Rows, worst first

"Confirmed" = done again by the worker with the app's own functions on 0.2.637 (scripts in `tasks/0830/c/`). "Known" rows are counted at the end.

| # | What happens → what should | How often | Proof | Hurts |
|---|---|---|---|---|
| 1 | **Vessel motion on → after Build, wheels turn too little and do not come back.** Load up 1.5 m and down: drum −253° instead of −330° at the top, +61° instead of 0° at the end; sheaves −59° / −35° instead of −340°; lay rollers −145 … −455° instead of −1177 … −1767°. In Ingrid's film the drum stands at −0.64 rad from the 6th second on. App's own `test_lay.step`, 2.0 m paid out: 1146° (off) → 743–752° (strength 50 %) → 701–724° (100 %) | 2 of 2 films + the test model, **confirmed** (`repeat_vessel_turns.py`) | Cause: `paths_rollers.after_bake` / `touching` find the wheel "touched" in 67 % of the frames instead of 100 % once the ship moves, and hold it still in the others. Why the cable and the wheel are compared a little apart is for the fix | 3 |
| 2 | **Winch with its wire as a part of its own: only the wire turns**, drum and flanges stand. The clicked wire gets a joint for itself. A note is given ("its layers could not be set up … click the drum's barrel") but the barrel cannot be clicked: the wire covers it. Should: the drum below turns too | 2 of 2, neither saw it, **confirmed** | `repeat_add_drum.py`; `paths.draw_cable` → `spool.add` / `barrel_of` | 3 |
| 3 | **Add drum on such a winch afterwards:** drum and wire then turn by different amounts (load +0.3 m: 85° and 70°; wire from below: 34° and 67°). On Ingrid's finished project it stops with "'NoneType' object has no attribute 'get'" (`paths._cad` from `spool._read`) **and leaves the winch without any joint** | **confirmed** by function calls, 4 of 4 fresh, 2 of 2 on their project; no tester pressed it | `repeat_add_drum.py` (the second half of the row needs the tester's project) | 3 |
| 4 | *Draw cable route*: the arm's wheel clicked on its top → "would run 6 mm into BASE FRAME (in TENSIONER) … click the cable rollers", though they were clicked. The real cause is the side of the wheel, two contacts earlier. Should name that wheel | 2 of 2, **confirmed** (`repeat_top_click.py`) | `img/route_blames_tensioner.jpg`; `paths.check_route` / `cut_words` | 2 |
| 5 | Wire's last click lands on the portal's post → load goes up, "winch pays out 0.00 m", wire end hangs beside it, a green tick, no warning. *Start on* → pump changes the label, not the end | 1 of 1 | `img/wire_ends_on_the_post.jpg` | 2 |
| 6 | Two buttons "Time test (2 frames)" in 6 Animation. The upper one belongs to the product video: it made a new 55 s film, made it the active one and timed that | 1 of 1 | `img/two_time_tests.jpg`; `ui_video.draw_output_time_test` | 2 |
| 7 | Hover on a sheave's side: "Flat face – a click here ENDS the cable". The guide says a sheave's flat end counts as that sheave | both testers | `ops_drawn.click_does` (code read: only an end cap counts) | 2 |
| 8 | Open sea → the water stands at the keel, the boat on top of it; no word about it. Both typed 2 m | 2 of 2 | `img/keel_on_the_water.jpg` | 2 |
| 9 | "Where I look now" with *Whole model* on (as it comes) → camera on the whole boat | both | Ingrid's notes 21:34 | 2 |
| 10 | A new Camera step with a second camera comes as *Move to* (2 s flight), where a cut was wanted | 2 steps | notes 21:41 | 1 |
| 11 | A duplicated step lasts 0.0 s | 2 of 2 testers | s197 | 1 |
| 12 | *What it touches*: Remove + Add puts the sheave at the wrong place, no up / down there | 2 of 2 | s118–132 | 2 |
| 13 | Add track: "A track needs at least 3 links; 1 was found" on a good track. By function call every one of its 22 links works, so it is a click that hit something else; the text does not say what was clicked | 2 of 2, **not repeated** | `img/track_one_link_found.jpg` | 1 |
| 14 | Add track with the pad click missed → made with 0 pads, only a red "1 of 2"; a track beside a cable got a speed of its own ("Grips no cable") | 1 each | j194, s260 | 1 |
| 15 | Cameras called "Camera 3 – HULL" for the hoist and for the stern view | every time | – | 1 |
| 16 | Turning the view after a camera view → only grey, model gone | 2 of 2 (Ingrid), may be the simulated mouse | j135, j137 | 1 |
| 17 | Import: a first click in the file window does not pick, "Pick a file first" lies over the button / the window closes | both | s10–13 | 1 |
| 18 | Finishing 23.0 s, Video 20.0 s, time estimate for 501 of 576 frames: the title card is in one, not in the others | 1 of 1 | s223–228 | 1 |
| 19 | Portal sheave taken as "Chute … does not turn" (wrap 148°) after a click on its side | 1 of 1 | s115 | 1 |
| 20 | Camera list grows a row, the buttons under it move, the next click hits another one | 1 of 1 | s182 | 1 |
| 21 | Lesson renders still wait in the new project's queue ("2 waiting") | 1 of 1 | – | 1 |

**Known, seen again (counted only):** click in a drop-down list does nothing, typing works (0457 row 9 / 0550 row 6) – 5 times, both testers,
still only under the simulated mouse; "pads closed 100 mm" on a 120 mm cable (0771) – both.

**Dropped:** Ingrid's "the cable ignores the arm's wheel although *Find stations* says it fits". It runs round the wheel's under side, as the
model is made; our job text said "over" (method notes).

### What worked well

*Find stations* (8 of 8 in order, 120 mm, bends and pulls in words) · *Into the sea* · *Winch keeps it tight* · joints for sheaves by itself · hover names
("Rides on the links: TRACK PAD") · colours from the STEP right without a click · North Sea + *Move with the sea* · *Fit to the picture* · plain answer of the
Time test · Undo · 262 parts in 2 s. No crash in about 2 h of real-app use.

### What they missed (their words)

"A camera that has the winch, the sheaves and the load in it." · "Tell me when the wire doesn't reach the thing it lifts." · "Let me say: under
this wheel." · "Do the second tensioner like the first." · "Ask me how deep the boat sits." · "Where do I type our company name once?"

### Recipe: from STEP to film, wire and cable on a ship

_One page. Tried in pieces on the test boat: the clicks by the two testers, step 3's joint first by the worker with the app's functions._

1. **Import** (Import STEP…, pick the file, draft is fine). Hide nothing yet. **File > Save** with the customer's name.
2. **The load:** click it, 4 Motion > Joints > **Add slide joint**, click its flat top. Move the slider: up must be +.
3. **The winch – do this before drawing the wire:** in 2 Structure select **the drum and the wire on it together** (Ctrl+click), 4 Motion > Joints >
   **Add rotate joint**, click the drum's round face. Now the whole drum turns with the wire.
4. **The wire:** 4 Motion > Cables and paths > **Draw cable route**. Turn the view so that you look **into the grooves** (three-quarter view, never
   straight from the side). Click the wire on the drum → each sheave **in its groove, on the side where the wire runs** (under a deck sheave: from below, or
   *Flip side* afterwards) → the load's flat top → Enter. Does the wire really end on the load? Zoom in.
5. Tick **Winch keeps it tight**. Move the load 1 m: "the winch pays out" must say 1.00 m, not 0.00.
6. **The cable over the deck:** the same panel, **Lay line… > New cable > Find stations**. Read the list from carousel to chute. Type the cable's
   thickness. **Into the sea**: type the water depth. **Make the cable**.
7. **Tensioners** (only if they are seen close): Tracks and belts > **Add track**: two wheels, Enter, a link, **a pad**, Enter. The second one the same.
8. **The sea:** 5 Scene & Render > Sea, North Sea. **Water level**: type the draught (else the ship stands on the water).
9. **Boat moves:** tick **Move with the sea**, strength 30–50 %. **Until row 1 is repaired: leave it OFF for every shot where a winch, sheave or
   roller is seen turning**, and use it only for wide shots.
10. **Three cameras,** each: turn the view, *Whole model* off, **Where I look now**, then **Fit to the picture** or the lens. (a) close on winch and first
    sheave, (b) load and portal, (c) low at the stern with the cable **going into the water** inside the picture.
11. **6 Animation:** Camera (a) at 0 s; Move joint: load up, 5 s; Camera (b) with **Cut to**; load down, 5 s; Camera (c) **Cut to**; Run motor on the lay cable,
    12 m/min, 10 s. A copied step: type its length again.
12. **Build & play.** Look at one flange bolt of the winch and one sheave: do they turn, the right way, and stop where they began? **After any later
    change (a track, a cable, a joint) Build again** and save.
13. **Name:** Finishing > **Title card**. Make > Animation: MP4, Draft first. **Time test – the button under the Video settings, not the one under
    "Make a product video"**. Then render one Preview picture per camera and look at them as the customer.
14. Good? Quality up, Render animation.

Time to expect, set-up only: about an hour the first time (both testers), less with this page (expectation, not measured). Render time: use the Time test on
your PC; the hours above are for a machine without a graphics card.

### Fix tasks for the lead (numbers left blank; one owner per file set)

| Fix | Rows | Files | Model · effort |
|---|---|---|---|
| **C1 Wheels turn right on a moving ship** | 1 | `paths_rollers.py`, perhaps `paths.py` (bake); a test: lay line and hoist with and without vessel motion give the same angles, back to 0 | Opus · High – wrong result, hard to see |
| **C2 The whole winch turns** | 2, 3 | `spool.py`, `paths.py` (`draw_cable`), `ops_spool.py`; tests on a winch with a separate wire part; a failing Add drum puts everything back. After C1 if both need `paths.py` | Opus · High |
| **C3 Drawing the wire says the right thing** | 4, 5, 7, 12, 19 | `ops_drawn.py`, `drawn.py`, `paths.py` (`check_route`, `cut_words`), `ui_paths.py`. After C2 | Opus · Medium |
| **C4 Cameras and film steps** | 9, 10, 11, 15, 20 | `cameras.py`, `steps/camera.py`, 6 Animation's duplicate, camera list | Sonnet · Medium |
| **C5 One Time test, one length** | 6, 18, 21 | `ui_video.py`, `ui_motion.py`, `estimate.py`, queue | Sonnet · Medium |
| **C6 The ship floats** | 8 | `surroundings.py` / the Sea rows, after the owner's choice 2 | Opus · Medium |
| **C7 Track words** | 13, 14 | `ops_tracks.py`, `core/tracks.py` | Sonnet · Medium |
| With another task | 16, 17 | first by hand on the owner's PC: may be the simulated mouse | – |

C1, C4, C6, C7 can run side by side; check TASKS.md for who holds `paths.py` and `surroundings.py` (the sea and ship tasks run today).

### Coverage

Used: Draw cable route, Lay line, Find stations, Into the sea, Winch keeps it tight, Flip side, tracks, sea, water level, vessel motion, cameras, steps, title card,
stills, time test. **Add drum:** neither tester used it for the hoist (nothing sent them there); the worker did, by function calls. Not used: a full film, level wind,
brand kit, labels, 3D page.

### Method notes

- The STEP is an invented workboat (262 parts, `make_customer_step.py`), the lesson's lay line plus a hoist; the worker first proved that the job can be done (`control.py`).
- **Our mistake:** the job text said the cable goes "over" the arm's wheel, the model has it under. It cost Ingrid about 3 minutes and a wrong verdict.
- Both testers called their winch right although it was not: a tester's "all turns" needs a measurement. The worker measured angles at every 50th frame.
- The simulated keyboard drops spaces; drop-down clicks and view dragging may be better with a real mouse. Some clock times in the middle are estimates.
- A tester said the film was built again; the saved file had no animation. Check the file, not the words.

**Runs:** none (findings only). **Subagents:** two testers, Sonnet · Medium (335,000 and 292,000 tokens). **Model:** Opus · Medium was right.
