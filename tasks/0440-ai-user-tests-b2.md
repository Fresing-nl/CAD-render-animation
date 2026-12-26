# 0440 – AI user tests, wave 1, block B2: sales (findings only)

**Who:** worker · **Status:** done – findings (30 Nov) · **Branch:** `claude/ai-user-tests-wave1-b2-viwke4` (the session's branch)
**Started by:** lead, 30 Nov 2026 (owner 07:4x: "AI user-test wave 1"; method = study 0436) · **Model:** Opus · effort
High (the block's worker); helpers as in the table below
**Area:** none in the app – findings only. Pushes touch only `tasks/0440-ai-user-tests-b2.md`, `tasks/0440/` and
`TASKS.md`, each with `[skip ci]`. No version, no claim, no `[full run]`.

## Do

Run **block B2 of 0436's first wave** exactly as 0436's report says: read its **"How to run"**, **"4. Rules that keep
findings real"**, **"6. Size and cost"** and **"7. Pilot"** (`tasks/0436-study-ai-user-tests.md`), the helper brief
`tasks/0436/brief_template.md`, the jobs in `tasks/0436/coverage.py` (`JOBS`) and the driver `tasks/0436/drive.py` +
`fr_drive.py` (copy them out of the repository as "How to run" step 3 says).

| helper | persona | jobs | model |
|---|---|---|---|
| 1 | sales (no 3D knowledge, shows machines to customers) | **S1 + S2** | Sonnet · Medium |
| 2 | sales | **S3 + S4** | Sonnet · Medium |
| 3 | sales | **S5 + S6** | Sonnet · Medium |

- **Version:** the newest `v0.2.*` tag when you start (`git tag -l 'v0.2.*' | sort -V | tail -1`) – name it in the
  report. If block B1 (0439) has already said Sonnet finds clearly less than Opus, run helper 1 on Opus · Medium.
- **Helpers' files:** only invented / openly licensed models from the repository, under plain names. Never the owner's
  STEPs, never the Fresing 400 or a model of its size class. **S5 ("our ship in a wind park"): only the public ship,
  deck crane and wind park** – never the private vessel's equipment (CLAUDE.md section 6).
- S2 (3D page): open the exported page in the machine's Chromium (Playwright), also at a phone size.
- At most 3 helpers at once, never two Final renders at once; the budget per helper as 0436 section 6.
- Missing features go to an **Owner's picks** box at the top of the report (as 0411); they are not fix tasks.

## Done when

- [x] Report in this file in 0436's format (sections 1–8: In short, rows worst first, worked well, missing features,
      did they finish, coverage reached via `coverage.py`, method notes, **fix tasks grouped by lane** with model ·
      effort and the files running tasks hold)
- [x] Pictures for the worst rows in `tasks/0440/` (small crops); TASKS.md row "done – findings"

**Running beside it:** **0439** (B1 newcomers) and **0441** (B3 engineer) – each its own session and machine, no
shared files. Code tasks of the 30 Nov wave run beside; nothing here touches their files.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 30 Nov 2026, 06:50–08:20. Tag **`v0.2.295`** (1b43e40, the
newest `v0.2.*` tag at the start; 0.2.296 was merged but not yet tagged), 4-core web machine, no graphics card, the real
app under xvfb. Three Sonnet · Medium helpers (0439 had not answered the Sonnet question yet when they started).
**Who:** H1 = S1 + S2, H2 = S3 + S4, H3 = S5 + S6 (all "Mark, sales"); **W** = the worker's repeats and code reads.

### 1. In short (for the owner)

- **No crash, no lost file on disk.** The worst things a sales person meets:
  1. **A picture render cannot be stopped** (Esc and ✕ do nothing). This is the same fault as block B1's row 1, which
     B1 proved with real key presses.
  2. **The Client view is easy to leave or empty.** The customer can pick "Full access" in the Workspace list in one
     click. The Learning hub stays on the left in the Client view: its "Show me" replaces the customer's project
     after one question. File > New, Open and Quit are there too.
  3. **"Make a product video" drops the music** Mark had set (2 of 2). Logo, music and finishing are separate for
     each animation.
  4. **The "Person" for scale lands outside the picture** (2 of 2), and switching to the upright 9:16 picture cuts
     the crane off.
  5. **The crane of the Learning hub is not a clean customer project.** Its queue already holds 2 jobs. Its 3D page
     shows "Tour …" view names and the end card says "www.example.com · test tour". A copy of it exports into the
     colleague's own Learning hub folder.
- **Worked well:** the lead-motion sliders, both in the app and on the 3D page (laptop and phone). The 3D page
  export: 16 s, one self-contained `.html` that works anywhere. The Client view's key lock. The set-up's "Sales"
  tick. The brand kit's logo on pictures and in the video. "Every paint scheme" (one correctly named picture per
  colour). The weather presets "Sea mist" and "Night shift". The favourites bar after a restart. My usage.
- **Did Mark finish?** 2 jobs yes (S2 3D page, S4 pictures with flaws) and 4 partly:
  - S1: the customer can unlock everything.
  - S3: a 6.4 s sample video with title card, logo, end card and music, not the 30 s video (9.7 h on this
    processor).
  - S5: Draft pictures only; the mist picture of the park came out empty grey.
  - S6: decluttering is offered only after many starts.
- **Missing features** (box below): a real customer lock, a "Send to the customer" button, a quick preview of a long
  video, a LinkedIn 4:5 format, his own RAL colours, "hide everything I don't use".

### Owner's picks (missing features – not fix tasks)

| # | Mark's words | asked in | the pick |
|---|---|---|---|
| P1 | "A real lock for the customer, with a PIN – or a customer mode I can only turn off with a code" | S1 (2 of 2) | Leaving the Client view: one click as now · a PIN set when locking · only via Fresing > Unlock… with a question |
| P2 | "Open straight into the customer view, without the Learning hub and File menu clutter" | S1 | In the Client view: hide the Learning hub on the left and File > New / Open / Revert / Quit? Is Save still allowed? (Today Save keeps the customer's slider pose.) |
| P3 | "One 'Send to the customer' button: one file and a folder next to my project" | S2 | A button after Export that says "email this `.html`" and shows it in its folder. The `.glb` beside it confused Mark. |
| P4 | "A quick look at my 30 s video before the show, or tell me up front how long it takes" | S3 (2 of 2) | A "quick look" quality for long videos (small, every n-th frame), and the time test's answer before Render animation |
| P5 | "A LinkedIn picture size" | S4 | A 4:5 upright format (1080 × 1350) next to 9:16 |
| P6 | "My own paint colours – our RAL numbers" | S4 | "Every paint scheme" offers only the project's schemes (Factory colours, Blue). Make adding a RAL scheme reachable from there |
| P7 | "One button: brochure picture, mist – or at night – with the ship in the park" | S5 | Weather presets that also frame the model (or a "brochure" camera in the demo) |
| P8 | "Hide everything I don't use now, not after 10 days" | S6 | Offer a "hide what I have not used" step at once (the declutter question waits for use days) |
| P9 | "The film button should just be on" | S2 | The 3D page's Film ticked by itself when the animation's camera moves |
| P10 | – (H2 / H3 surprised twice) | S4, S5 | Should "Use" on a saved scene also set the picture size, quality and weather? Today it does by design (`states.py` `OUTPUT_KEYS`). See row 11. |

### 2. Rows, worst first

| # | who | job | what Mark did → what happened | what should happen | how often | smallest repeat case | kind | hurts | lane | proposed fix | where |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | H3 W | S5 | Make > Picture, HD Final on the demo → stuck at 0–6 % for 14 min; ✕ next to "Rendering…" and Esc did nothing; app killed | Esc / ✕ stop it | H3 4 of 4; W driver ✕ 3/3 + Esc 1/1 on the demo and on the crane | Open a project, Render image at Final, wait 10 s, click ✕ | wrong | 3 | Render | **= 0439 row 1** (settled there with real X events: plain Blender cancels, the app does not) | 0439 F1: `ops_main.py` `RenderStill` |
| 2 | H1 | S1 | Client view; as the customer: Workspace list > **Full access** → unlocked at once, all of Blender's menus and editors | Mark: "he must not break anything" | 2 of 2 | Client view > Workspace list > Full access | wrong (by design today) | 3 | Client view | Owner's pick P1 first | `ops_workspace.py` (list pick), `lock.py` |
| 3 | H1 W | S1 | Client view: the left panel keeps the **Learning hub** (View / Show me / Build it yourself, Learn…, the hub's stop list with "Make the whole tour"); Show me → "This project has changes that are not saved: they are lost" → Open it → the crane gone, a lesson project in All functions | The customer stays in the customer's project | 2 of 2 (W saw the panel 1/1) | Open "Crane for customers.blend" (Client view), move a slider, left panel Show me, Open it | lost work (the session; the file stayed) | 3 | Client view | Hide the Learning hub / tour panels on the left in the Client view; take `fresing.learn_*`, `hub_mode`, `tour_*`, `demo_*` out of the Client view's allowed list | `lock.py` `ALLOWED` ~70–91 (code read: "the Learning hub only opens projects"), `ui_left.py` |
| 4 | H2 | S3 | Music under the video set on "Boom up" (and the logo in Finishing), then Product video settings > **Make a product video** → the new "Product video" animation has Music off and no file; Queue video has no logo, music or finishing either | Music, logo and finishing carry over to the made video | 2 of 2 | 6 Animation > Music > pick a WAV > Product video settings > Make a product video > Music = off | lost work | 3 | Animation (product video) | Copy the active animation's music, watermark and finishing choices into the new animation (or make music and logo project-wide) | `product_video.py` ~520 copies only title / end / captions (code read); music is per animation (`props.py` ~1840) |
| 5 | H2 | S3, S4 | Render animation / Time test in the Make window → nothing on screen; much later a line at the top left; Mark clicked again → 3 jobs in the queue | "Added to the queue – 2 waiting" where he clicked, and the queue shows it | 3 of 3 | Make > Animation icon > Render animation, twice | friction | 2 | Render queue | **Into 0439 F5** | `ops_queue*.py`, `ops_make.py` |
| 6 | H2 W | S3, S4 | The Learning hub's crane, freshly opened → 7 Render queue already "2 waiting" ("Still picture", "Queue video"); they ran first, before Mark's jobs | A learning project starts with an empty queue | 2 of 2 + W 2/2 | Open the Learning hub > crane > 7 Render queue | friction | 2 | Learning sets | Empty the queue at the end of the crane set's build; the queue stop adds its jobs at its Go | `tour.py` ~606–612 (code read) |
| 7 | H1 | S2 | 3D page > Export… proposed `…/h_prep/Documents/Fresing Render/Test tour/` – the colleague's Learning hub folder, not next to Mark's copy of the project; a second export overwrote the first without asking | Next to the project, or Mark's own outputs folder | 2 of 2 | Open a copy of a Learning hub project elsewhere > 3D page > Export… > read the path | friction | 2 | Learning sets | Learning projects store no folder of their own (or a relative `//Renders`). On another PC the stored path is another user's folder | `tour.py` `_fresh` ~6981: `out_folder = <hub folder>/Renders`, an absolute path (code read); `locations.output_dir` |
| 8 | H2 | S4 | Format > **Social story 9:16** > Render image → the crane cut off (tower and boom end out); only "Use" on the saved scene "Upright 9:16…" fitted it | A format or orientation change keeps the model in the picture | 2 of 2 | 5 Scene & Render > Image size > Format = Social story 9:16 > Render image | wrong | 2 | Scene & Render | Fit the active camera after a format / orientation change (or offer "Fit to the picture" on that row) | `render.py` / `cameras.py` |
| 9 | H2 | S4 | Props for scale > **Person** → once at the right edge, half cut off in the render; once in front, below the frame; "Fit to the picture" did not bring it in | The person stands next to the machine, fully in the picture | 2 of 2 | crane hub > 5 Scene & Render > Props for scale > Person > Render image | wrong | 2 | Scene & Render | Put a prop next to the model on the camera's side, inside the camera's frame; Fit counts the props | `surroundings.add_prop` ~3148: placed beside the model's bounds, camera not asked (code read) |
| 10 | H3 | S5 | Weather preset **Sea mist**, camera "Park overview", Make > Picture → an empty grey picture; with camera "Overview" the ship shows, the park does not | The preset keeps the subject visible, or says the mist hides what is further than 1.5 km | 1 of 1 | Demo > Weather & time > Sea mist > camera Park overview > Render image (Draft) | wrong | 2 | Scene & Render (weather) | Mist preset: visibility from the active camera's distance to the model, or a hint row | `weather.py` |
| 11 | H3 W | S5 | Saved scenes > **Use** "Park overview" → Quality Draft became Final, size 540p became HD, the mist went off; the box under the list says only "Colours / Pose / Visibility: as saved" | Say what Use changes – or leave the picture settings (P10) | H3 2 of 2, W 1/1 ("Park at night": HD Final again) | Draft > Saved scenes > Use (any) > read Image size & render | friction | 2 | Scene & Render | The box lists "Picture: HD (1080p), Final · Weather: clear" too | `states.py` `OUTPUT_KEYS` ~278 + weather keys (code read: stored on purpose) |
| 12 | W | S5 | Saved scene **"Park at night"** > Use > Render image → a daylight picture (blue sky); H3 reached night only through the Night shift preset | A scene called "at night" renders night | W 1 of 1 | Demo > Saved scenes > Use "Park at night" > Render image | wrong | 2 | Demo | The demo saves the night weather into that scene (or names it after its camera only) | `demo_park.py` stage that saves it |
| 13 | H2 H3 | S4, S5 | Quality **Draft**: the panel says "1080 × 1920 px" / "960 × 540 px"; the file is 540 × 960 / 480 × 270 (its name says so) | The size line says the size that is saved | H2 3 of 3, H3 3 of 3 | Quality Draft > Render image > compare | words | 2 | Render | "960 × 540 px – Draft saves half: 480 × 270" | `render.py` `QUALITY["draft"]` 50 % (code read); **into 0439 F1** |
| 14 | H1 W | S1 | Client view: File > New / Open / Revert / Quit are there; Ctrl+S saves the colleague's file silently with the customer's slider pose (397 → 402 KB, a `.blend1`) | Pick P2. At least one line: "Saved – it opens in the Client view" | H1 1 of 1; W: New asks Blender's "Save changes?", whose Save keeps the pose | Client view, move a slider, Ctrl+S | friction / words | 2 | Client view | With P2 | `quiet.py` `_file_new`, File menu in the Client view; `fresing.save` in `lock.ALLOWED` (0291) |
| 15 | H1 | S2 | The 3D page's Animation tick is grey: "No Film button: the built animation's camera does not move." – nothing says what to do; Mark found "Camera rides and flies" in 6 Animation by guessing | The line says what to do | 2 of 2 | 3D page > read the grey tick | words | 2 | Web 3D | "… pick an animation whose camera moves (6 Animation), then Build & play first" | `ui_web3d.py:65` |
| 16 | H1 | S2 | The page's views are "Tour blur / Tour explode / Tour upright / Tour view", the file "Test tour …" | Names a customer may see | 2 of 2 | Learning hub crane > 3D page > Export > Open page | words | 2 | Learning sets | Plain camera names in the crane set ("Three-quarter view", "Exploded", "Upright", "Soft background") | `tour.py` `_camera` ~270, ~543 |
| 17 | H2 | S3 | The video's end card says "www.example.com · test tour"; the brand kit's Contact holds it | No placeholder on a customer video | 2 of 2 | Learning hub crane > Brand kit & logo > Contact | words | 2 | Learning sets | Contact empty, or "your website" shown greyed | `tour.py:587` |
| 18 | H3 | S5 | "Demo project" on the start screen and in Favourites opens Make demo project ("A demo of this version is there already: it is replaced", only Make it); Help > Open demo project did nothing 3 of 3 (suspected: the demo was already open, or the app was busy) | "Demo project" opens the demo that is there | 2 of 2 (the Help half 3 of 3, suspected) | Make the demo, restart, start screen > Demo project | friction | 2 | Demo | Open when a demo of this version exists; Make only offered beside it | `ops_demo.py` (`demo_make` / `demo_open`) |
| 19 | H1 H2 | set-up | First-start set-up: the Next button moves between steps (and down when a box is ticked); a click at the old place missed | Next stays put | H1 3 of 3, H2 1 of 1 | Set-up > step 2 > tick a box > Next | friction | 1 | Start | **Into 0439 F4** | `first_setup.py` |
| 20 | H2 | S3 | "About 30 s" → "25 s long without the cards", "25.0 s · 626 frames" | The total Mark gets: "31 s with title and end card" | 2 of 2 | Product video settings > Length About 30 s > Make a product video | words | 1 | Animation (product video) | Show the total with the cards | `product_video.py` `plan` (`CARD_S` 3 s each, code read) |
| 21 | H3 | S6 | Workspace Sales → the favourites bar was gone (suspected) | Favourites stay in every workspace | 1 of 1 | Pin a function, restart, Workspace > Sales | wrong (suspected) | 1 | Usage | Repeat first; then keep the bar in every workspace | `usage.py`, `workspaces.py` |
| 22 | H3 | S6 | My usage: "Render & export –" after 4 renders; Time saved without a number | Renders counted | 1 of 1 (suspected) | Render a picture (F12 / Make) > Fresing > My usage | wrong (suspected) | 1 | Usage | Repeat first; F12 / Make window renders counted for "Render & export" | `usage.py` |
| 23 | H1 | S2 | Phone: the Motions and Saved views sheets cover the lower half of the crane and the player bar | Nothing covered | 1 of 1 | Phone, tap Motions | friction | 1 | Web 3D | Sheet at most ~40 % high, or the model framed above it | `web/fr_page.js` |
| 24 | H1 | S1 | Client view: Ctrl+Z takes the customer's slider moves back | harmless | 2 of 2 | move a slider, Ctrl+Z | wrong | 1 | Client view | none needed (note) | – |
| 25 | H1 H2 H3 | all | Words Mark could not follow: "moved by Boom up" (Lead motions, 3 of 3), "keyframes" (Build & play first tooltip), "Paint faces" (the declutter question), "Visibility 1.5e+04 → 4e+04", "Build puts back the start scene…", the hidden "families", two backup questions at one start ("work that was never saved" + "A newer backup") | Plain words | many | – | words | 1 | several | Each file's next task | `lead_motions.py`, `ui_web3d.py`, `weather.py`, `backups.py` |

Not kept as rows: H3's 9-minute freeze after "Use" on "Park at night" (W: the same click switched in 6 s, the app kept
answering – most likely three apps and a render on 4 cores; a method note). H2's typing into the 3D view after a missed
click (a driver slip). The Make icons' tooltips cut off on the left (only at the screen's right edge here; owner's PC).

Pictures (`tasks/0440/`):
- rows 2, 3 and 14: `s1_client_view_full_access.png`, `s1_client_view_left_panel.png`, `s1_client_view_show_me.png`,
  `s1_client_view_file_menu.png`;
- row 4: `s3_product_video_music_off.png`;
- rows 8 and 9: `s4_upright_cut_person_edge.png` (9:16 with the crane cut off | the person at the edge);
- rows 10 and 12: `s5_mist_overview_night.jpg` (mist "Park overview" empty | mist "Overview" | night via the preset);
- what worked: `s3_video_frames_worked.png` (title card, the crane with logo, end card).

### 3. What worked well (Mark)

- **Set-up:** "What do you do?" with the Sales / presentations tick and a clear tooltip. "Your PC" says plainly that there
  is no graphics card. "Open the Learning hub" and "Make the demo project…" give him a model at once.
- **Client view:** Delete, X, G, A, H and a drag on the crane do nothing. A yellow line says "the project is locked
  against changes", the right-click menu has only viewing entries, and File says "Save As, Import and Export are off".
  The Client view survives save and reopen.
- **Lead motions** (top bar): three plain sliders (Boom up and out, Boom up, Trolley out) in % and °, live, with Back
  to start.
- **3D page:** the Make icon's tooltip ("one web page … anyone can turn in a browser"), export in 16 s with a clear
  result line ("0.3 MB · 7,046 triangles · 3 lead motions as sliders"), Open page. The page works on its own after the
  `.html` is copied elsewhere. On a laptop and a phone: drag turns, Motions with plain descriptions, Saved views, a
  play bar (½×, 1×, 2×).
- **Video:** Product video settings (Length, Title, Title card, End card) easy to find. Finishing shows the length
  live ("Video: 6.4 s (161 frames)"). The brand kit took the logo. The rendered sample has a title card "Nordvik
  Crane", the logo bottom right and an end card. The music is under it: AAC 48 kHz, mean −24 dB (W: `ffprobe` /
  `volumedetect`). The queue shows progress and the time left, and "Saved … .mp4" with Open / Show in folder.
- **Pictures:** "Every paint scheme → Current view" gives one picture per colour, named by colour. The logo on every
  still. The "Saved /…png" line with Open and Show in folder.
- **Weather:** the preset pictures "Sea mist" and "Night shift" (floodlights on at night, "23:00 night" in the header).
- **Using the app over days:** My usage lists the most used functions with a pin. After a pin and a restart the left
  panel shows the favourites bar. "Hide it" on the declutter question says how to get the function back.

### 4. Missing features (Mark's words – who and how often)

The owner's picks P1–P9 above:
- the customer lock with a PIN (S1, 2 jobs);
- opening straight into a clean customer view (S1);
- one "send to the customer" file (S2);
- a quick look at a long video (S3, 2 of 2);
- LinkedIn 4:5 (S4);
- his own RAL colours (S4);
- brochure mist / night presets with the ship framed (S5);
- "hide everything I don't use now" (S6);
- Film ticked by itself (S2).

Also: "Start with an empty queue" (= row 6), "keep my music and logo on when you make the video" (= row 4), "a bigger
Draft – 480 × 270 is too small for a brochure" (S5; Preview + Draft gives a quarter of the pixels; row 13).

### 5. Did they finish?

| job | helper | result | why | file · verdict |
|---|---|---|---|---|
| S1 customer moves the crane, breaks nothing | H1 | **partly** | the sliders and the key lock work; Full access in one click, the Learning hub replaces the project, File > New / Quit open (rows 2, 3, 14) | the colleague's file, saved with the Client view (402 KB) · "not customer-proof" |
| S2 3D model for browser and phone | H1 | **yes** | export, film after guessing the camera animation (row 15) | `…Crane for customers web 3D.html` 1.52 MB (+ `.glb` 265 KB) · "good, once I rename the 'Tour' views and find the folder" |
| S3 30-s trade-show video, logo, music | H2 | **partly** | 30 s = ~9.7 h on this processor; a 6.4 s sample with title, logo, end card and music; music lost once by Make a product video (row 4) | `Test_tour_0.2.295_Queue_video_960x540_draft_b1447516.mp4`, 315 KB, 6.44 s · "the idea works, I cannot make my 30 s video here" |
| S4 every paint colour, LinkedIn upright, a person | H2 | **yes, with flaws** | two schemes only, the 9:16 crop, the person outside (rows 8, 9) | four Draft PNGs 540 × 960, ~365 KB each · "the person is out of frame and I only have two colours" |
| S5 ship in the wind park, mist and night | H3 | **partly** | Final could not be stopped (row 1); Draft 480 × 270 only; the park in mist empty (row 10) | `Vessel_in_a_wind_park_0.2.295_Park_at_night_480x270_draft.png` 591 KB, `…Overview…` 595 KB · "too dark and small for the brochure" |
| S6 a month in: favourites, hide, usage, help | H3 | **partly** | favourites and My usage yes; hiding only through the question after 10 starts (P8); help found (guide, learning list) | – · "hide everything I don't use, now" |

### 6. Coverage reached (`tasks/0436/coverage.py` on v0.2.295; "used" from the helpers' "Used" lists)

| job | planned | used | not reached (→ next wave) |
|---|---|---|---|
| S1 | 13 | 7: panel.client_view, panel.task_workspaces, motion.lead_motions, help.blender_keys, help.right_click, learn.hub, animation.build (via the 3D page) | help.newer_project, panel.colleague_workspace, view.measure, view.size, structure.visibility |
| S2 | 11 | 7: web.export, web.player, web.phone, web.film, web.lead_motions, web.view_names (seen, not changed), panel.make | web.page_views, web.tools, web.light, web.surroundings |
| S3 | 13 | 7: animation.product_video, animation.finishing, animation.brand, animation.music, animation.cards, queue.video, queue.time_test | scene.turntable, animation.watermark, queue.start_later, animation.labels, animation.lead_motion_step, queue.still (S4 has it) |
| S4 | 11 | 5: queue.schemes, scene.shapes, scene.props, scene.save, queue.still | looks.schemes, scene.blur, animation.people, scene.props_detail, scene.surroundings, scene.start_scene_save |
| S5 | 10 | 4: help.demo, scene.weather_presets, scene.sea_mist, scene.night | help.demo_kits, offshore.vessel_motion, offshore.vessel_work, offshore.thrusters, scene.surroundings, scene.heat |
| S6 | 16 | 7: usage.favourites, usage.declutter, usage.my_usage, learn.question, panel.left, help.start_here, panel.workspace (Sales) | panel.workspace_stars, learn.next, panel.sections, panel.next, help.show_panel, help.quiet_window, settings.keys, help.right_click (S1 has it), help.whats_new, learn.hub (S1 has it) |

**37 of 74** planned job-functions reached. Every function S1–S6 reached is also planned in another wave-1 job (≥ 2 jobs
each, `coverage.py` exit 0), so the "not reached" list goes to B9's S1 rerun and the next wave. The sales jobs were
long: S3, S4 and S6 each name 11–16 functions, more than a persona reaches in one obvious pass.

### 7. Method notes

- **Render Cancel cannot be judged with the driver.** W ran plain Blender 5.2.3 (`--factory-startup`, Cycles) with
  `fr_drive.py`: the simulated ✕ click and Esc do not stop its render either. B1 (0439) settled row 1 with real X
  events (`xdotool`). Until the driver gets `key … real` / `click … real` (0439's proposal), a helper's "cannot stop a
  render" row needs a real-event repeat.
- **Sonnet helpers stop early.** H1 finished both jobs in 7 minutes and 40 shots. Sent back, it found rows 3, 7 and
  15 and turned rows 2–4 into "2 of 2". H2 also went deeper on its second round (rows 4, 6, 9 and the video). This
  agrees with 0439's verdict: keep Sonnet for sales, with its two brief lines. Add a third: "use the budget – after
  both jobs, try each step as the customer / colleague would".
- **Per-persona home folder (driver change, not yet in `tasks/0436/`).** The helpers' copy of `drive.py` sets
  `HOME=/home/user/h_<x>`. Without it, three helpers share `~/Documents` and `~/Pictures`, and with them the Learning
  hub, the demo and the renders. It belongs in the driver when it moves to `tools/`.
- **Browser stand-in:** `persona_tools/browser.js` (Playwright with SwiftShader WebGL; laptop 1366 × 768, phone
  390 × 844; click, tap, drag, wheel, shots). It worked for S2: the page drew with its "no graphics card" banner.
  It belongs with the driver too.
- **The render lock** (`mkdir /home/user/render_lock`) mostly worked. H2 waited 8–18 min for it. Twice a render
  started without it (one of them H2's own mistake). W's repeats also used the lock.
- **Machine load:** every idle app keeps one core busy drawing in software, so three apps, a queue render and W's
  repeats overloaded the 4 cores. That probably caused H3's freeze and the "first click eaten" notes. Use at most
  2 helpers plus W's repeats on one 4-core machine, or run W's repeats after the helpers finish.
- **Persona files:** "Crane for customers.blend" was a Learning hub crane, built in a separate settings folder and
  saved as "a colleague's project". So S1 / S2 also met the Learning sets' own state (rows 6, 7, 16, 17). These are
  real findings for anyone who uses a learning set as a demo. A plainer colleague project (an import plus Save) would
  test S1 more cleanly in the next wave.
- Invented brand: "Nordvik Machines" logo (ImageMagick) and 32 s of generated music (Python `wave`). Both live in
  `/home/user/persona_files/sales/` and are not committed.

### 8. Fix tasks grouped by lane (for the lead)

| | lane | rows | files | model · effort | held by running tasks |
|---|---|---|---|---|---|
| → 0439 **F1** | Render | 1, 13 | `ops_main.py`, `render.py` (size line) | as 0439 F1 | – |
| → 0439 **F5** | Render queue | 5 | `ops_queue*.py`, `ops_make.py` | as 0439 F5 | – |
| → 0439 **F4** | Start | 19 | `first_setup.py` | as 0439 F4 | – |
| **G1** | Client view | 3, 14 (+ 2 with picks P1 / P2) | `lock.py` (`ALLOWED`), `ui_left.py` (hub panels in the Client view), `quiet.py` (File menu), `ops_workspace.py` (Full access pick) | **Opus · Medium** | **after 0421** (`lock.py`), **0423** (`ui_left.py`), **0429** (`quiet.py`, `ops_workspace.py`); after the owner's P1 / P2 |
| **G2** | Learning sets (crane) | 6, 7, 16, 17 | `tour.py` (`_fresh`, the crane set: queue, camera names, brand contact), tour versions | Sonnet · Medium | **after 0434** (`tour.py` sets) |
| **G3** | Product video | 4, 20 | `product_video.py`, `ops_product_video.py` (+ `props.py` additive if music becomes project-wide) | Sonnet · Medium | none (0422 holds `animation.py` / `ui_motion.py`: leave them out) |
| **G4** | Scene & Render | 8, 9, 10, 11 | `cameras.py`, `surroundings.py` (`add_prop`), `states.py` (the Use box), `weather.py` (mist preset) | **Opus · Medium** | **after 0381a** (`surroundings.py`, `states.py`) and **0350a** (`weather.py`) |
| **G5** | Web 3D | 15, 23 | `ui_web3d.py`, `web/fr_page.js` | Sonnet · Low | **after 0430** |
| **G6** | Demo | 12, 18 | `demo_park.py` (the saved night scene), `ops_demo.py` | Sonnet · Medium | **after 0426** (`ops_demo.py`); a changed `@stage`: the lead asks the owner to run the private kit's workflow |
| **G7** | Usage | 21, 22 (repeat first: both suspected) | `usage.py`, `ui_usage.py` | Sonnet · Medium | `workspaces.py` only after 0350a / 0423 |
| – | words | 24, 25 | each file's next task | – | – |

Rows 1–4 stop Mark. Row 1 comes with 0439 F1, so G1 (after the owner's P1 / P2) and G3 come first.

**Tested and measured:** three helpers on v0.2.295, 14 / 64 / 52 min of wall time; 223,000 / 276,000 / 252,000 tokens;
156 / 324 / 249 tool calls; about 75 / 200 / 75 shots. H1 and H2 were sent back once to repeat rows and go deeper. W
repeated these:
- Cancel on the demo (driver ✕ 3/3, Esc 1/1) and on the crane (✕ 1/1); plain Blender with the driver (✕ 1/1,
  Esc 1/1);
- "Use" on "Park at night" (switched in 6 s; Quality back to Final; daylight render);
- the Client view's left panel and File > New ("Save changes?" asked);
- the hub crane's "2 waiting".

W also checked the video with `ffprobe` and `volumedetect`, and read the code for rows 3, 4, 6, 7, 9, 11, 13 and 20.
**Runs:** none – every push touches only `tasks/` and `TASKS.md`, with `[skip ci]`.

**Subagents:** three persona helpers (Sonnet, general-purpose), briefed only with `brief_template.md` filled for Mark.
They read no code and wrote nothing to the repository. H1 and H2 were resumed once with a repeat list (no hints at
causes). Re-done after them:
- row 1 was checked against 0439's real-event repeat (kept, = 0439 row 1);
- H3's freeze was not kept (W could not repeat it);
- H1's "File > New without a question" became row 14 (Blender asks when there are changes).

**Open points:**
- The driver and its two additions (`HOME` per persona, `browser.js`) should move to `tools/`, with 0439's real-event
  verbs.
- Branch `claude/ai-user-tests-wave1-b2-viwke4` (the session's branch, not `task/0440-…`) can be deleted once read.
