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

## Report – 0830a (a machine that moves)

**22 Dec 2026 · app 0.2.637 · 4-core Linux web machine without a graphics card, the real app under a virtual screen.** Worker Opus · Medium,
two helpers Sonnet · Medium who saw only the screen and the guide. No app code changed. The machine is our own public test mill in its
cabinet (51 parts); customer, mail and logo are invented (`tasks/0830/a/briefs/`).

### In short (for the owner)

- **Setting up works: about half an hour (24 and 30 min) from an unknown STEP to a film that opens, turns and closes, with title and logo card**, plus corrections later. Both testers got there.
  **Neither film could go to the customer.**
- **Three things to know in January, because the app does not stop you:**
  1. **Both films show the machine running into itself.** The tool goes down through the workpiece into the table (29 and 38 mm), and in one film
     the table runs through the open doors (18 mm). One tester only saw a small line "was not checked for clashes"; the other checked, found 18, and
     had 11 left. **Always press *Check for clashes* before rendering** (it took 8 – 27 s).
  2. **Stop now stops every waiting job, and stopped jobs render again at the next Start queue, before your film.** Clear them out before a
     night run.
  3. **The logo's dark letters vanish on the standard dark end card.** Set the card colours first.
- **The time before a render is still the biggest loss** (about 20 minutes each): on this machine a Full HD test says nothing for 4 – 6
  minutes. On your PC with the RTX 3090 this should be far shorter; that is an expectation, not measured.
- **What went well:** *Find joints…* found all four joints of the mill itself in half a minute; *Describe the looks* shows its list before it paints; one
  slider per function in *Lead motions*; *Propose three shots*; title and logo card shown live in the camera.
- **Three lessons first** (11 minutes of lessons, plus 10 waiting for the Learning hub) made no difference in time: 93 minutes for the job against
  108. But only the tester with the lessons looked for clashes.

### Choices for the owner

1. **Clash check before a long render?** ★ The app checks by itself when you press Render animation or Start queue and shows "3 clashes – look / render
   anyway" / or only a clearer line. ★ because both testers rendered a film with collisions, and the check costs seconds.
2. **Stop now:** ★ stops only the job that renders; the others stay "waiting", and a stopped job stays stopped until you start it yourself / or as today,
   with a clear line. ★ because a night can go to a stopped test instead of the film.
3. **End card colours:** ★ the card picks light or dark by itself so that the logo reads / or only a warning. ★ because the first film
   shows it only when it is finished.

### Did they finish, how long, what came out

| | Pieter – CAD engineer, new to the app | Eva – three lessons first |
|---|---|---|
| Total | 108 min, ~185 actions, 205 screenshots | job 93 min (about 20 waiting for the other tester's render), before it 26 min set-up + lessons; ~220 actions, 268 screenshots |
| STEP in, coloured, moving, camera, steps, cards | 30 min | 24 min |
| Still | yes, 960 × 540 Draft, 58 s | yes, 480 × 270 Draft, 17 s |
| Film in the queue | yes, 17 s + cards = 21 s, Draft at Full HD; time test: 175.8 s a frame, **about 20.8 h on this machine** | yes, 18.5 s + cards = 22.5 s, Final at Full HD; **the app never gave a time** |
| Real sample | 1 s MP4 (25 frames) + the whole film as Quick look | 2.6 s MP4: title, half a second of doors, logo |
| Saved project opens and builds | yes (built again by the worker) | yes (built again by the worker) |
| Clashes left (worker's check on the saved films) | **18** | **11** |
| "Would you send it?" | no | no |

**With a customer's eye** (`two_stills.jpg`, `table_through_doors.jpg`): grey cabinet, blue doors, black panel, white floor – it looks clean and is at
once the customer's machine. Not sendable because:
- what the customer asked for – table forward, spindle down and turning – happens in a dark opening about a fifth of the picture wide, and one camera shows it all.
  **A second, close camera through the open doors is what this film needs.** *Propose three shots* does offer one, but neither tester took it (row 14);
- in Pieter's film the table's edge runs through the open doors and stands in front of them; in both the tool goes through the workpiece;
- the door rail is blue, the mail says bare steel; the title in the film is in typewriter letters although the preview showed the app's own font.

Not judged: a whole film in real quality (too slow here).

### The ten places that cost the most time

| # | Minutes (P = Pieter, E = Eva) | Where | What would have saved it |
|---|---|---|---|
| 1 | P 8 + 11, E 20 | Finding out how long the film takes | A rough time at once, from a tiny test frame; progress inside the first frame (rows 3, 4) |
| 2 | P 21 | *Quick look (MP4 in seconds)*: the app stood still for 21 min, no progress, no Cancel | Progress + Cancel; a warning without a graphics card; draw it in Solid (row 5) |
| 3 | P 12, E 10 | A short real sample | One button "Sample, 2 seconds" that says its time first |
| 4 | P 2, E 10 | Learning hub being made ("about 3 minutes", took 10) | The file dialog first; an honest time (row 13) |
| 5 | P 12 | End card unreadable, then finding its colours | Readable by itself (row 6) |
| 6 | P 7, E 5 | Making the three lead motions, the row's end values by hand | Ends from the joint's free way (row 8) |
| 7 | P 5, E 2 | Finding title, logo and cards from *Essentials* | A line there that says where (row 9) |
| 8 | P 3, E 4 | Two sliding doors by hand | *Find joints…* says which parts it could not place (row 7) |
| 9 | P 3, E 4 | Steps: timing, the way back one by one, fields that change place | "And back again" for the film's steps (row 12) |
| 10 | P 2.5, E 2 | Colour words | "bare steel", "rails", "cabinet" (row 10) |

Eva's three minutes on clashes are not in the list: well spent.

### Rows, worst first

"Confirmed" = done again by the worker, or read in the code where it says so. Pictures are in `tasks/0830/a/img/`. Hurts: 3 = the customer sees it or a night is lost, 2 = slows a lot, 1 = small.

| # | What happens → what should | How often | Proof | Hurts |
|---|---|---|---|---|
| 1 | **A film with collisions renders without a word.** Tool into the table 29 / 38 mm, table 18 mm through the open doors, a way cover 4 mm into the cabinet's front; only the small line "'Animation' was not checked for clashes" → ask or check before a render | 2 of 2 films | Confirmed: both saved films built and checked, 18 and 11 rows. `table_through_doors.jpg`, `clash_list.jpg` | 3 |
| 2 | **Stop now on one small job marks every waiting job "Stopped"; Start queue then renders stopped jobs again**, in list order: "Waiting behind 3 videos" before the real film → stop only the running one; a stopped job waits until you say so | 1 of 1 | Code read: `queue.kill` stops RUNNING and WAITING; `queue_store.PENDING` holds STOPPED and FAILED. `queue_after_stop_now.jpg` | 3 |
| 3 | **A film's first frame shows "Opening project", 0 %, until it is finished** (Eva stopped after 8 min) → "Rendering frame 1" and how far it is | 1 of 1 | Code read: `render_animation` says nothing between opening and the first finished frame. One Final Full HD frame alone on this machine: not finished after 9 minutes (stopped; for the first minutes it shared the processor with small pictures). `opening_project_8_min.jpg` | 3 |
| 4 | **Time test gives no time before both frames are finished** (first frame alone 236 s at Preview) → a rough time within a minute, then the exact one | 3 of 3 above Draft | Code read: `queue.time_test`; Pieter's log | 3 |
| 5 | **Quick look "in seconds" blocks the app without progress or Esc** | 1 of 1 | Confirmed alone on the machine: 2.3 s a frame in Material preview, 0.29 s in Solid (12 frames) – 526 frames would be ~20 min or ~2.5. With a graphics card surely much faster; not measured. Code: one blocking call | 2 (3 without a card) |
| 6 | **Standard end card (dark navy) + a logo with dark letters: name invisible, no warning.** The same with white text on a white card | 1 of 1 | `logo_on_navy.jpg`; `brand.DEFAULT_COLOR_1` | 3 |
| 7 | ***Find joints…* leaves out both sliding doors and does not say so**; the release button on the spindle housing stays behind when the spindle moves (55 mm clash) | 2 of 2 | Confirmed. The doors touch only each other in this model, so it cannot know their guide – it notes "6 parts touch nothing: put with the nearest part", **but the window never shows that note** (code read) | 2 |
| 8 | **Joints and lead motions have no idea of the free way:** testers typed 300 / 400 mm for the doors, 100 / 150 mm for the table, 150 mm for the spindle → "free until it touches something" as the proposed end | 2 of 2 | Confirmed: in this pose the tool touches the workpiece already 30 mm down; the table is free at 100 mm and 18 mm into both open doors at 150 | 2 |
| 9 | ***Essentials* has no title card, logo or clash check**, and no line where they are. *Animator* and *Video producer* have the cards but not the clash check; *Machine builder* has the check but not the cards | 2 of 2 | Confirmed from the function list. Both ended in *All functions* | 2 |
| 10 | ***Describe the looks*:** "rails" only means hand-rails, so "rail: no part is called that" beside LINEAR RAIL and DOOR RAIL; "door rail" also paints the sliding doors, "sliding door" also the rail; "bare steel" / "steel" is no material; "cabinet" is not the ENCLOSURE; "spindle" paints the spindle's housing and motor but not the part SPINDLE | 2 of 2 | Confirmed with `look_words.plan` on the 42 part names; the words of one name are read apart, never as one name | 2 |
| 11 | **Title and web address: another font in the film than in the preview** (guide: "drawn from one description, so they match") | every film without a brand font | Confirmed: `title_preview_vs_film.jpg`. `finish_view._font` takes the app's font, `video._font` leaves Blender's strip font. 0663 row 19 named the typewriter letters; the difference is new | 2 |
| 12 | **The way back is made step by step**, 0 – 100 % typed the other way round, with a red "jumps" line | 2 of 2 | Screens. *Make the way back* exists in the lead motions window but makes a second slider, no film step | 2 |
| 13 | **"Import your first STEP…" at the first start opens "Making the Learning hub"** instead of a file window; "about 3 minutes" took ~10 and did not count down | 1 of 1; time 2 of 2 | Tester only. The time is 0663 row 9, still there | 2 |
| 14 | **Shot 3 of the three proposed shots is just the close view this film needs, but neither tester used it**: both kept one far camera for the whole film → say what each shot is for ("close: what moves") and offer to cut between them in the film | 2 of 2 | Confirmed: all three shots of both projects rendered with the doors open, `three_proposed_shots.jpg` (top Pieter, bottom Eva). In Eva's the half-open door hides part of the spindle | 2 |
| 15 | **"Fast preview (EEVEE)" is slower than Draft without a graphics card:** 22 – 31 s a frame against 14 | 2 of 2 | The queue's own logs | 1 |
| 16 | **The film's row in the queue shows no expected time**, also after a time test of that film | 2 of 2 | Screens | 2 |
| 17 | **The lesson's jobs stay in the queue** and would render tonight with your film (one queue for the PC, by design) → leave stopped lesson jobs out, or a line that says so | 1 of 1 | Screens; goes with row 2 | 2 |
| 18 | **Film length 17.0 s in one place, 21.0 s in another** (without / with cards); the time test counts the first | 2 of 2 | Screens. Also 0830c | 1 |
| 19 | The text "Render animation re…d (7 Render queue)" cut in the Make window; "Only a piece" shown twice after a time test; *Follows a joint* offers the spindle first | 1 each | Screens | 1 |

**Looked at again and dropped:** "typing in the lead motion's *Now* does not move the model" – it did at once when the worker tried (testing machine); "Make one… splits the screen"
– only for a moment while the window opens; "the final film hangs" – it was rendering its first frame (row 3).

**Known, only counted:** the panel moves under the click ~7 (0665 row 13), a first click only gives focus ~4, "Select List Item." ~14 (0665 row 22), file windows starting in an
empty folder 1 (0664 row 18).

### Recipe: from STEP to film, a machine that moves

Count on about an hour and a half for a machine of this size, before rendering (an estimate from the two tests). Set the workspace (top left) to **All functions** first.

1. **Import.** 1 Import > *Import STEP…*, pick the file, *Continue*. Press **Ctrl+S** now and give the project the customer's name.
2. **Colours.** 3 Looks > *Describe the looks*: one piece per colour, with commas, in the words of the part names, for example "enclosure RAL 7035, sliding door RAL 5010,
   control panel black, linear stainless steel". Read the list, then *Apply these looks*. Parts it gets wrong (here the door rail): click the part and choose its material.
3. **Joints.** 4 Motion > Joints > *Find joints…* > *Look at the whole model* > untick what is wrong > *Make the ticked*. Then drag every joint a little: **what stays
   behind?** Add such parts to the joint (*Set-up*). What is missing, such as doors: click the part, *Add slide joint*, click the face that points the way it slides. A second door:
   *Follows a joint*, and type the first door's joint.
4. **Way covers and hoses**, if there are any: 4 Motion > Way covers / Hoses. Otherwise they stand still, and the saddle drives through them.
5. **One slider per function.** Top bar > *Lead motions* > *Make one…*: Doors, Table, Spindle. Set each end so far that nothing touches.
6. **Light and cameras.** 5 Scene & Render: light look *White, endless*. Camera > *Propose three shots*, keep **one for the whole machine and the close one** (*Shot 3*). Open the doors with the slider and look through
   the close one: move it if a door is in the way.
7. **The film.** *Lead motions* > the **+** beside each slider, in the order of the story: doors, table, spindle; then the same back (*From where it is*, To 0 %). 6 Animation: set
   the times, about 16 s together, and change to the close camera when the doors are open. *Build & play*.
8. **Check.** 6 Animation > Clash check > *Check for clashes*. Click each row and look. Shorten the way (step 5) until only what you accept is left.
9. **Cards.** 6 Animation > Brand kit & logo: the logo, the web address, a **card colour the logo reads on**, a text colour, and the customer's font file. Finishing > *Title
   card*, *End card*, 2 s each. Look at both with *Show in the camera view*. The length of the film is now steps + cards.
10. **Look before you render.** Set the 3D view to **Solid** and press *Quick look*: the whole film as a small MP4. Watch it once as the customer.
11. **One real picture** at each camera (*Render image*, Draft).
12. **The time.** Make animation: the size, quality *Draft*, *Time test (2 frames)*. Then the same with the quality you want to send.
13. **The night.** 7 Render queue: **remove every "Stopped" and old job**, add the animation, *Start queue* or *Start later*. The app may be closed. Next morning: watch the MP4 from
    beginning to end before you send it.

### Fix rows, grouped by file set

| Group | Rows | Files | Model · effort |
|---|---|---|---|
| **A1 The queue does what you think** – first | 2, 3, 4, 16, 17 | `blender/queue.py`, `core/queue_store.py`, `core/queue_words.py`, `queue_runner.py`, 7 Render queue in `ui_motion.py`, `core/estimate.py` | Opus · Medium (after choice 2) |
| **A2 Clashes before the render** – first | 1 | `blender/estimate.py`, `blender/clash.py`, `ui_video.py` | Opus · Medium (after choice 1) |
| **A3 Cards that read, one font** | 6, 11 | `core/brand.py`, `blender/video.py`, `blender/finish_view.py`, guide | Sonnet · Medium (after choice 3) |
| **A4 Find joints says what it left out; the free way** | 7, 8 | `blender/ui_auto_joints.py`, `blender/auto_joints.py`; the free way in a core module of its own on `core/clash.py` | first half Sonnet · Medium; free way Opus · High |
| **A5 Words for looks** | 10 | `core/look_words.py`, its test | Sonnet · Medium |
| **A6 Quick look with progress and Cancel** | 5, 15 | `blender/quick_look.py`, `ops_video.py`, `ui_video.py` | Opus · Medium |
| **A7 Workspaces for a customer's film** | 9 | `core/functions/animation.py`, `video.py` (`task_ws`), a line in 6 Animation | Sonnet · Medium |
| **A8 There and back; shots that say what they are for** | 12, 14 | `steps/lead.py`, `core/shot_rules.py`, `blender/shot_proposals.py` | Opus · Medium |
| **A9 Small** | 13, 18, 19 | `first_setup.py`, `ops_tour.py`, `ui_video.py` | Sonnet · Medium; 18 together with 0830c's C5 |

A2, A6, A9 and 0830c's C5 all touch `ui_video.py`: one after the other. A3, A4, A5, A7 can run side by side.

### Coverage

Used by both: import, *Describe the looks*, *Find joints…*, lead motions, *Propose three shots*, title and end card, logo, queue, time test. Clash check: Eva. Quick look, *Only a piece*: Pieter.
Not used: the looks in the import settings window, *Three others*, way covers, *Make the way back*, *Start later* (seen, not started), *Short clip for e-mail*, a second camera in the film.

### Method notes

- The test driver now runs a window manager, so app windows have title bars as on a PC (`tasks/0830/a/tools/`). Clicks landed ~20 px low; the testers corrected for it, and those misses are not in the rows.
- Both shared four cores and rendered in turns. Their render times are higher than alone.
- Eva's clash count was made before her last changes were saved; the 11 is the worker's, from the saved file, and agrees with hers.
- The mill's doors have no guide drawn; row 7's doors may be found in a customer's model. The missing message is the fault either way.
- Rows from one tester that were not repeated say so ("Tester only", "Screens").

**Runs:** none (findings only). **Subagents:** two testers, Sonnet · Medium (292,000 and 311,000 tokens, 438 and 579 tool calls). **Model:** Opus · Medium was right.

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
