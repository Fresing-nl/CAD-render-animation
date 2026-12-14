# 0663 – AI user tests, wave 5, block B11: Sales and a newcomer on 0.2.52x (findings only)

**Who:** worker · **Status:** done – findings (14 Dec 2026) · **Branch:** `task/0663-ai-user-tests-b11-sales-newcomer`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0663-ai-user-tests-b11-sales-newcomer.md`, `tasks/0663/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Run a block the way **0550** did (read `tasks/0550-ai-user-tests-b10.md` "Do" and its report's lessons, `tasks/0436-study-ai-user-tests.md`
"How to run" / "Rules that keep findings real", the helper brief `tasks/0436/brief_template.md`, the driver
`tasks/0436/drive.py` + `fr_drive.py` copied out of the repository). **The version:** the newest `v0.2.*` tag when you
start (0.2.523 at the time of writing) – name it. **No AI tester has used the app since 0.2.389 – 134 versions.**
Write each job in the persona's own words in `tasks/0663/jobs.md` first; never tell a helper where a button is. Helpers
Sonnet · High unless a job needs judgement of looks (Opus). Each row of findings: what the persona wanted, what they did,
what happened, severity, a proof (log line / screenshot crop / a minimal repro), and **"already a row?"** (grep TASKS.md
and the open study pages first – known rows are listed, not re-found).

| helper | persona | jobs (their words) |
|---|---|---|
| 1 | Sales (S), never used Blender | a picture of the machine for a quote in 5 minutes; a 20-second product film; the client clicks through it on his laptop (Client view, 3D page as one file – 0516); a clip for an e-mail; a screen on the machine's control desk that plays a short video (0579b – e); the units in inches for a US client (0536) |
| 2 | Newcomer (N), first day | install-free start from the shortcut, the first-start questions, the Learning hub's first lessons incl. the new Lay vessel (0535) and "How do I …" (0537d) – does the guide answer what they get stuck on; Light / Dark (0549a/b); what one click picks (0553a–d); getting the whole model back in view (0564) |

Also: everything a sales person sees must look good with no set-up – flag any default that looks unfinished.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0663/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0663/`
- [ ] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Done 14 Dec 2026** on the tag **v0.2.523** (commit 43e94f582), real Blender 5.2.3 under xvfb on the 4-core web machine,
**no graphics card** (every render ran on the processor). Three helpers (Opus · High), each its own fresh settings folder,
own HOME, own screen: **Mark S-a** (sales: brochure picture, fair film, customer file + Client view), **Mark S-b** (sales:
e-mail clip, a video on the control panel, inches for a US client), **Lotte N** (newcomer: set-up, Light look, Learning hub
incl. Lay vessel, "How do I …", picking, the whole model back). Jobs in their words: `tasks/0663/jobs.md`; briefs
`tasks/0663/briefs/`; the helpers' own reports `tasks/0663/helper_*.md`; pictures `tasks/0663/img/`; driver `tasks/0663/tools/`.

### In short

- **Sales can make a good brochure picture, a 3D page and a screen with a video in minutes** – the ready job, Draft first
  look, the one-file 3D page (1.6–1.85 MB, works on a phone) and Add screen all worked first time.
- **One wrong number reaches the customer:** with Imperial units, a measurement label in a **queued film** reads
  "1.61 m" while the view, stills and 3D page say ft+in (code read: the queue's background Blender never reads the user's
  units – `units_choice.py` says so).
- **One crash:** Lotte's app closed (segfault, Blender's crash file kept) after picking, hide / show all and a group colour
  change; not repeated in 3 more tries. For the crash hunt (0670).
- **"Show me everything" is broken two ways out of three:** right-click > Zoom to all and View > Frame All show the crane
  as a speck inside the 8x floor; only Home (and the middle double-click) is right.
- **A recovered project saves silently** under a tmp / "Recovered project …" / "1281_autosave" name, and its outputs go
  there too; the splash's "Recover Last Session" gives a raw "Cannot read file …quit.blend" error.
- **A product film with moving doors needs joints** – a sales user cannot get there (owner pick 1).
- Every new project's sea reads "The sea of older projects"; the new Lay vessel lesson ends on a red MBR warning in a dark
  under-water view.
- No finding needs a big task: 8 small tasks below, most Sonnet · Medium.

### What was measured where

All in the real app on Linux, web machine, no GPU: import 16–20 s (Mill.step 51 parts, Crane A); Draft first look
960x540 2 min 28 s (app said "about 2 min"); Cycles Draft 960x540 53 s a frame (125-frame e-mail clip "about 1.8 h"),
Preview 540p 128 s a frame, HD 259 s a frame; EEVEE 5 frames ~3 min; 3D page export 8.7–9.8 s. Times on the owner's
RTX 3090 will be far shorter – these numbers only show what the app *said* matched what it did. Pictures are 1920 px
(the rig's screen), not 2560. Shots: S-a ~175, S-b ~160, N ~132. Tokens: S-a 336k, S-b 336k, N 300k. The test PC
restarted at night (13 Dec 23:07 → 14 Dec 08:02): every helper's app was gone and was started again; what the app *said*
after that is in rows 5 and 13.

### Findings, worst first

Hurts: 3 = wrong in front of a customer / lost work, 2 = stuck or a detour, 1 = small. "Known?" = grep of TASKS.md and
the open study pages (0436, 0550).

| # | who · job | wanted → did → happened | hurts | how often · proof | known? | lane / files |
|---|---|---|---|---|---|---|
| 1 | S-b · inches | A film for a US client with a measured distance → Units Imperial, Measure > Distance, Show in renders, Render animation from the queue → label **"Distance 1.61 m"**; the view, the still and the 3D page show 5' 3 5/16" / 8' 1/4". Code: `units_choice.usable()` is False in a background Blender (no `FRESING_UNITS_FILE`), measurement labels default to "As my units" (`measure.py`) → metric. | 3 | 1 of 1 film, stills 2 of 2 right · `img/sb_film_label_in_m.jpg` | new | Units – `blender/measure.py`, `units_choice.py`, `queue.py` (job env) |
| 2 | N · crane | Picked parts, hid the trolley, Show all, picked the base, typed group colour D01010, Frame All, Search "turntable video" → **app gone** (segfault, `tasks/0663/crash_lotte_0808.txt`: last ops click_pick x2, ctx_hide, ctx_show_all, click_pick x2, group colour). Restart: no word that it closed; Blender's own `509_autosave.blend` (08:08) was there but not offered (the app's backup was 9 h old). | 3 | 1 of 1; not repeated: Lotte once more + 2 of my own tries (Dark and Light, same steps) · `img/n_after_crash.jpg` | new; crash class for **0670** | Crash hunt – hand the file to 0670 |
| 3 | N · crane | "Get it all back" → right-click empty space > **Zoom to all**, and **View > Frame All** → the crane is a speck inside a big rectangle. Code: `context_menu.FRESING_OT_ctx_zoom` with no part calls Blender's `view3d.view_all`, which frames the shadow floor "FR Floor" (8x the model, `world.update_floor`). Home / middle double-click (0564's `view_nav`) frame it well. | 2 | 2 of 2, repeated by me · `img/n_frame_all_speck.jpg`, `img/w_frame_all_repeat.jpg`, `img/n_frame_all_crop100.png` | new (0564 did Home + double-click only) | View – `blender/context_menu.py`, `blender/quiet.py` (View menu) |
| 4 | S-a · film | A 20 s fair film with doors opening and the table moving → Product video: "Left out: the machine's motions (no joint)", the hint sends him to Machine builder, where he must pick parts and click "a flat face that points the way it slides". He would have phoned the office. | 2 | 1 of 1 · `img/sa_joints_for_sales.jpg` | missing feature (owner pick 1) | – |
| 5 | S-a, S-b · all | After the restart: S-a "Open the backup" → Ctrl+S saves silently as "Recovered project 2026-12-13 23-09"; S-b splash **Recover Last Session** → raw "Cannot read file /…/tmp/quit.blend: No such file or directory"; File > Recover > Auto Save works but the project is then "1281_autosave", Ctrl+S overwrites it in tmp, renders go to `tmp/Renders`, "1281_autosave – for the customer". Neither Mark would find his files. | 2 | 2 of 2 · `img/sb_recover_last_session.jpg` | new | Backups – `blender/backups.py`, `blender/quiet.py` (splash), first-save path |
| 6 | S-a · film | Animation window > **Render animation** → nothing changes in the window, the job goes into the queue and starts at once (queue: "4.5 h left"); the window's own line says "Render animation says its time first" (`ui_video.py:207` is only a label). | 2 | 2 of 2 · `img/sa_render_animation_no_warning.jpg` | new | Video – `blender/ui_video.py`, the render operator |
| 7 | S-b · clip | A 5 s e-mail clip on a slow PC → smallest size 960x540, 1.8 h; From – to 8 frames worked (5–9 min), but then Time test / Short clip / Render animation say "Changed – test again" and list all 125 frames. | 2 | each time | 0514 (clip) done; this is new | Video – `blender/ui_video.py`, `video.py` |
| 8 | N · lessons | Lay vessel **Show me** ends with a red "bends tighter than its smallest bend at 'CABLE ROLLER': 0.16 m, MBR 1.2 m" while the lesson's last text says MBR along the cable "comes with a later update"; the under-water camera shows grey slabs; carousel / sheave / tensioner never explained. | 2 | 1 of 1 · `img/n_lay_vessel_mbr_red.jpg`, `img/n_lay_vessel_dark.jpg` | new; **0665** tests this lesson too | Lessons – `blender/lessons/lay.py` |
| 9 | N · lessons | "Open the Learning hub" while it is being made: nothing, no message (`ops_tour.FRESING_OT_tour_take` only writes the status bar). "About 3 min left" never counts down. | 2 | 3 of 3 | **0436 row 10** and 0550's small row – still there | Hub – `blender/ops_tour.py`, `first_setup.py` |
| 10 | S-b · screen | Search "screen" → Go there greyed: "Not in this project's workspace: CNC & machining shows it" – he picked Sales. Found All functions by himself. | 2 | 1 of 1 | new | Functions list – `core/functions/<screens family>.py` (`task_ws`) |
| 11 | S-b · inches | Imperial gives "5.3 ft"; no plain "in" in the list (mm / m / km / ft / ft+in); the screen size next to Screens stays "302 x 170 mm"; ft+in only under Settings > Units > Per kind. The 3D page's Measure box: **"Imperial \| Metric \| Imperial"**. | 2 | 1 of 1 · `img/sb_page_unit_buttons.jpg` | 0536 done; these are new | Units – `core/units*.py`, `blender/ui_screens*.py`, `web/` page script |
| 12 | N · set-up | No Light / Dark question in the set-up; Fresing Light (Fresing > Look) leaves the top bar, its search field and the workspace box dark, the 3D view mid-grey. | 2 | 1 of 1 | 0549b done; new | Look – `blender/first_setup.py`, the Look code of 0549b |
| 13 | S-a, S-b · queue | Render queue after the restart: "5% done" / "50% done, Rendering frame 38" with nothing running; a failed row shows raw log text ("Renderer stopped unexpectedly: 00:00.051 color_management \| Using OCIO=…"); "Graphics card: Full speed" on a PC with none; labels cut ("E-mai…", "In …"); changing Size relabels stopped jobs. | 2 | every queue visit | Size relabel = **0550 row 19**; the rest new | Queue – `blender/queue.py`, `ui_queue*.py` |
| 14 | S-a · film | The product video's frame at 9 s cuts the machine's top and sits off-centre. | 2 | 1 of 1 | new | Product video camera – `blender/cameras.py` / product video |
| 15 | S-a · customer | The 3D page went beside the project, not into "Mill quote – for the customer" (the window says it goes there); the page shows the camera name "Brochure camera" and the file name to the customer. | 2 | 1 of 1 (not repeated) | new | 3D page – `blender/web3d.py` (`start_path`), page words |
| 16 | N · crane | Typed a colour for the picked part → the whole colour group turned red (base + trolley box); the group keeps its name "Colour #333333". | 2 | 1 of 1 | new (friction) | Looks – `blender/ui*.py` Material groups |
| 17 | N · lessons | Lesson steps open the Workspace panel and push the lesson's Back / Next out of sight; "Select parts" counts any part of TROLLEY.ASM (by design, `lessons/basics.py`) and jumps on; "Move the view" needs a number pad; Search > Show me "Turntable video" lands on step 7 of 7 of "Animate a camera". | 2 | 1 of 1 each | new | Lessons – `blender/ui_lesson.py`, `lesson.py`, `lessons/basics.py`, search's Show me |
| 18 | S-a · start | Import settings window opens narrow ("RAL 7040 Win…", "All pa…"), Continue out of sight until a scroll. | 1 | 1 of 1 · `img/sa_import_window_narrow.jpg` | new | Import window size |
| 19 | S-a, S-b · looks | Film title card = CAD root name "TEST.MILL.ENCLOSED" in mono type; the logo is a grey box in the solid view (only Live preview shows it); a logo on white gets a white box until "White see-through"; a drag in the view gizmo while "click a face" placed a 1515x852 mm screen; the screen stays black in Material preview (suspected: no GPU). | 1 | 1–2 each · `img/sb_film_label_in_m.jpg` (title card) | new | Film finishing / decals / screens |
| 20 | all · words | "Cycles", "Fast preview (EEVEE)", "decal", "Texture size"; tooltip "You do just pictures of my models"; the ready-job window keeps "A picture in morning light" after Overcast studio was picked; workspace drop-down paints a black band over the view; a tooltip stays painted over a window; Make moves along the header between workspaces (x 1040 / 1262 / 1520). | 1 | – | new | words – many files (tooltips pass) |
| 21 | S-a · Client view | Fresing > Unlock… > Leave it: anyone can leave, no PIN. | 1 | 1 of 1 · `img/sa_unlock_no_pin.jpg` | 0550 P5 / 0569 (leave) done; PIN = owner pick 2 | – |

Withdrawn: S-a's "app gone at the end" (its log ends "Blender quit": my driver's clean stop); S-b's the same, most likely
(not checked). Lotte's "no outline at Top" not repeated (my try: outline shown).

### What worked well

- **Set-up wizard** (6 steps, Skip, "New projects start in: Sales + Quick render") and, after the night's restart, the
  card **"Work that was never saved, from 13 Dec 23:10 … Open the backup"** – it brought back the logo, the camera and
  the settings.
- **Brochure picture:** the ready job "A picture in morning light", Overcast studio, "White, endless", **Draft first look**
  (time said 2 min, took 2.5) – a clean picture Mark would send (`img/sa_brochure_draft.jpg`).
- **"Too long? Quick look / From – to"** right where the time test says 1.8 h; Quick look MP4 in seconds.
- **3D page:** one file, turns / zooms / plays the motion on a phone, part names hidden, "Made with Fresing Render".
- **Screens:** How it works in 3 steps, the hover "Screen on CONTROL PANEL – lies flat", the video kept inside the project
  and shown in the film, the still and the page.
- **Client view:** Delete, drag and Ctrl+Z refused with a plain line; the right-click menu only offers viewing.
- **Units:** Fresing > Units > Imperial in one click; the view, stills and the page followed.
- **Search** (Go there / Show me / Guide on every result; "How do I make a good picture for a quote?" answered first),
  the Pick bar's tooltip and breadcrumb, the right-click menus, **Home**, Settings > Keys, the What's next card, the
  lesson cards ("Lesson finished … Save it to keep it", the warning before a lesson replaces an unsaved project).

### Missing features (their words)

- Mark: "Just let me tick 'doors open' and 'table moves' – I don't build joints." · "A PIN on the customer lock." ·
  "Tell me where my files went – one folder for the customer." · "A film button that says how long before it starts." ·
  "A good 3-second clip in a few minutes." · "Plain inches everywhere, the screen's size too." · "My logo and my title
  in the clip without hunting."
- Lotte: "Ask me in the set-up whether I want it light." · "Give this selected piece a colour." · "One button that always
  shows my whole crane." · "Tell me when the program closed by itself and what happened to my work."

### Did they finish?

| job | done? |
|---|---|
| S-a brochure picture | yes (Draft 960x540; Final not tried on this PC) |
| S-a fair film | partly – a 5-frame EEVEE piece; the motions only after making joints himself |
| S-a customer file + lock | yes (3D page sent; lock works, no PIN) |
| S-b e-mail clip | partly – 8 frames with title, logo and labels; the 5 s clip 1.8 h here |
| S-b screen with video | yes – happy with it |
| S-b inches | partly – the film label in metres (row 1) |
| N set-up + Light | yes (found Light by hunting) |
| N lessons | yes – 4 lessons; would ask a colleague about Lay vessel |
| N "How do I …" | partly – search answers; the guide opens in a browser the rig could not read |
| N crane: pick, hide, colour, all back | partly – all back only with Home; colour went to the group |

### Method notes

- The driver of 0436 with three additions (own HOME / TMPDIR with Documents, Pictures, Videos, Desktop; own xvfb screen
  per helper; a clean stop) – `tasks/0663/tools/`. The persona files were public test models (`test_mill_cabinet.step`,
  `test_crane_a.step`), the app's own test video and an invented logo. One render at a time (a lock), which cost the
  helpers ~10–35 min of waiting.
- `app.log` is written new at each start, so the crash's own log was lost; Blender's crash file in the helper's TMPDIR
  saved it. Next time: append.
- `tasks/0436/coverage.py` no longer runs since the tour split ("no tour set 'mill'" …) – coverage not counted.
- Helpers used only the screen through the driver; they read no app code or logs.

### Choices for the owner

1. **Moving doors in a sales film without joints?** (a) ★ the Product video's line says plainly "the motions come from
   Machine builder – ask who set up the model" and a model with joints just plays them – guessing joints from names goes
   wrong too often; (b) a study of "doors / table" found by itself.
2. **A PIN on the Client view?** (a) ★ an optional 4-digit PIN when you lock it – Mark hands his laptop to a customer;
   (b) leave it as it is.
3. **Light or Dark in the set-up?** (a) ★ one question on the first page (Lotte looked for it); (b) leave it in the
   Fresing menu.
4. **Imperial = feet+inches?** (a) ★ Imperial shows 5' 3 5/16" for distances and a plain "in" joins the list – a US
   sales drawing reads in inches; (b) keep 5.3 ft.

### For the lead

Proposed tasks (numbers blank), split by file set so they can run side by side. None touches 0585g's files
(`props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, `blender/steps/`) or 0621f's.

| # | title | files owned | waits for | model · effort |
|---|---|---|---|---|
| | **Units in every output:** a queued / background render takes the user's units (the job carries them, `FRESING_UNITS_FILE` or the project's Units for outputs); measurement labels in films follow; the screen size in the chosen units; the 3D page's unit buttons named ft / ft+in / m; (owner pick 4) plain "in" | `blender/measure.py`, `blender/units_choice.py`, `core/units*.py`, the queue's job-env lines in `blender/queue.py`, `ui_screens`' size row, the page's Measure script | – | Opus · Medium |
| | **Show everything = the whole model:** right-click Zoom to all and View > Frame All use 0564's whole-model view (or the floor is left out of Frame All) | `blender/context_menu.py`, `blender/quiet.py` (View menu entry), `blender/world.py` (floor only if needed) | – | Sonnet · Medium |
| | **After a crash or a recovery:** the splash's Recover Last Session goes to the app's backup / newest autosave with a plain line (never the raw error); the first Ctrl+S of a recovered / autosave project asks where to save; outputs and "– for the customer" follow the saved project; a line at the start "Fresing Render closed by itself at 08:08 – your work from 08:08 is here" when Blender's autosave is newer than the backup | `blender/backups.py`, `core/backups.py`, `blender/quiet.py` (splash) – after the View task if both edit `quiet.py`, or one owner | View task (shares `quiet.py`) | Opus · Medium |
| | **The render queue's words:** no stale "5% / 50% done" after a restart, a failed row in one plain sentence, "Graphics card" true on a PC without one, labels not cut, Size changes never relabel stopped jobs (0550 row 19), Render animation says the time and that it started before it runs (owner's 0559 line) | `blender/queue.py` (not the env lines), `blender/ui_queue*.py`, `blender/ui_video.py` | Units task (shares `queue.py`) | Sonnet · Medium |
| | **Short clips on a slow PC:** a smaller draft size (480x270) for the e-mail clip; From – to keeps the test result and the estimate for its own frames ("Changed – test again" only when the frames change); product-video camera keeps the whole machine in frame | `blender/video.py`, the clip / product-video camera in `blender/cameras.py` | Queue task (shares `ui_video.py`) | Sonnet · Medium |
| | **Lessons and the hub:** Back / Next stay in sight (Workspace panel not opened above them), Move the view without a number pad, Search > Show me starts at its function's step, the hub button while it is made says "still being made – 28 of 71" (0436 row 10), its time counts down | `blender/ui_lesson.py`, `blender/lesson.py`, `blender/lessons/basics.py`, `blender/ops_tour.py`, `blender/first_setup.py` (hub card only) | – | Sonnet · Medium |
| | **Lay vessel lesson ends clean:** no red MBR warning at the end of Show me (or the text explains it), a readable last view, the cable-lay words explained once; a new project's sea not "The sea of older projects" (a type, e.g. North Sea, for new projects) | `blender/lessons/lay.py`, `blender/ui_sea.py`, `blender/sea_settings.py` (a new project's type; `props.py`'s enum default only with a fields.json re-record) | **0665**'s findings (B13 tests this lesson) | Opus · Medium |
| | **Sales first looks:** the film's title card from the project name, the Brand kit's logo used by default, the logo drawn in the solid view, Import settings window wide enough, Search "Go there" offers to switch the workspace (Screens in Sales' list), set-up Light question (owner pick 3) and the top bar in Fresing Light, words (Cycles, EEVEE, decal, "You do just pictures") | `blender/brand.py` / film finishing, `blender/decals.py` (solid-view draw), the import window, `core/functions/` screens entry, `blender/first_setup.py` (set-up page only – after the Lessons task) | Lessons task (shares `first_setup.py`) | Sonnet · Medium |

- **Crash (row 2):** give `tasks/0663/crash_lotte_0808.txt` and the step list to **0670** (crash hunt, running).
- **Owner picks 1 and 2** start nothing until he answers; pick 2 (PIN) would be a small Client view task (`blender/lock.py`,
  the Unlock window).
- Small things for the next task of their lane: group colour vs. "colour this part" (row 16), the group name keeps its old
  hex, the gizmo drag that places a screen, the sticky tooltip, the workspace drop-down band, Make's place in the header.
