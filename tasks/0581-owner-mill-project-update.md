# 0581 – The owner's own mill project brought up to today's app + a new milling video job (and later the page's top video)

**Who:** worker · **Status:** can start · **Branch:** none (no code change)
**Started by:** lead, 8 Dec 2026 17:5x (owner 17:40: "make a task to update the blender project of the Fresing 400 … the
project files won't go on to the GitHub repository"; box 17:4x: today's looks + old-project upgrades + a milling video
job in the queue + **also replace the page's top video**; the file comes **as a zip attachment**; start now; "yes, push")
**Model:** Opus · effort Medium · **Place:** **a new chat in the claude.ai project "STEP rendering App"** (CLAUDE.md
section 2, the exception for the owner's own project file – like **0037** and **0048**): the owner attaches his project
as a zip and gets the updated one back as a file. Set-up "by hand" (CLAUDE.md section 4: venv +
`tools/requirements-dev.txt`, bpy 5.2.3 as a module). If the file cannot come in or go back, say so at once.
**Lane:** none – touches no app code. Pushes: this task file + `TASKS.md` (report), and in step 8 only `site/` (the top
video) after the owner's OK.

## Private – read first

- The project is the owner's own mill (CLAUDE.md, "The Fresing 400 is not public yet"). **Nothing of it goes into the
  repository** – no file, name, part name, size, picture, frame or G-code. Keep everything of his in `~/owner/`,
  **outside** the clone; run `git status` before every push. The report gives numbers and kinds only.
- Pictures and draft frames go to the owner as attachments in this chat, never committed.
- **The one exception is step 8:** the page's top video is replaced by his new render, only after his explicit "OK to
  publish", and it shows no more than today's video does (a basic interior; the same cut / view as now).

## Goal

His project – the mill set up in 0037 (block, end mill, CNC machine, milling + chips) and 0048 (three BT30 tools: face
mill, end mill, chamfer mill, M6 + G43; ~150 MB) – was last saved around 0.2.31–0.2.40 (7–8 Nov). The page's top video
(`site/media/fresing_mill_three_tools.mp4`, `media.json` → `hero`, model `fresing_mill`) was rendered from it on 9 Nov
(0057). Bring the project up to today's app **with the app's own functions**, put a milling video job in its queue, give
it back, and – after he has rendered it and says so – put the new video at the top of the page.

## Steps

1. **Ask the owner first (one short message):**
   - the app version he has installed (**Help > About** – 0.2.403 / 0.2.404; he does **not** press Update before the
     Dockwize pitch, Wed 9 Dec): you update the project **with that version's code** (`git worktree add ~/app<ver>
     v0.2.<ver>`), so it opens in his app; then check it also opens on `main` (his next Update);
   - **before zipping:** open the project in his app, **File > External Data > Pack Resources** (pictures, G-code text if
     loaded from a file), File > Save, close the app; right-click the .blend > Send to > Compressed (zipped) folder;
     attach the zip **plus** the G-code program(s) and any tool STEP files that live outside the .blend; say the size;
   - which part of the page's video the new one should match (default: the same program, view and cut as today's top
     video).
2. **Findings first (write them down before changing anything):** open the project the way his app does (extension +
   app template) on his version: what the app says on open (old-project lines, "re-import", cleanups that run – 0350a–c),
   and what is older than today's app: looks (assets-pack materials 0360, painted / bare / partly painted 0340, plain
   steel plate 0287, "Use the new Fresing looks" 0359), render settings (0467), the CNC step and the program on the time
   line (0530, 0461 G43 after M6, 0462 checks), chips / milling result, coolant (0346 – off unless he had it), the tool
   change, way covers, cameras, backups. Time each heavy action. **Numbers and kinds only.**
3. **Update with the app's own paths only** (Use the new Fresing looks, the cleanups on open, the CNC step's own
   buttons, Settings). Keep his choices: cameras, animation, paint groups / colours he set, the program. Never edit his
   data by hand in bpy where an app path exists; where none exists, say so – that is an **app finding** (step 7), not a
   hand fix. Save as a **new file** (`<his name>_0581.blend`); his original zip stays untouched.
4. **Look at it:** draft frames (small, CPU) at the start, at each tool change and at the end, from the video's camera;
   compare with today's top video (`site/media/fresing_mill_three_tools_poster.jpg` and frames of the mp4). Send them to
   him as attachments with one line each: what got better, anything that looks worse.
5. **The milling video job in the project's render queue (0515):** the same program / camera / cut as today's top video;
   **two outputs**: 2560 × 1440 Final for the Showcase laptop, and the page's size (as the current mp4). Cycles, GPU
   (his RTX 3090, OptiX). Estimate the time from his measured numbers (CLAUDE.md / the kits' 0.0123 s per megapixel and
   sample on his 3090, 17 Nov) and say how you estimated.
6. **Give it back:** the updated project (zip) as an attachment + his steps in plain words: open it, Make > Queue, the
   two rows *Waiting*, **Start later** on a free night (not 8 Dec – both render kits use the card that night), where the
   files land, what to send back (the log's times).
7. **Report** below: what was old, what changed, times, the queue's estimate; **"For the lead"**: every app problem met
   (crash, an old project that does not open cleanly, a look that cannot be brought over by an app function, wrong
   G-code / tool-change motion) – described with invented words, no names; the lead turns them into public tasks. Task
   row → "waits – the owner's render (step 8)"; one push (this file + `TASKS.md`, `[skip ci]`).
8. **The page's top video (owner's pick):** when he has rendered it and attaches the new mp4 in **this same chat**: cut
   and compress it with `tools/build_site.py --hero-video <file> --start <s> --length <s> --model fresing_mill` (0057's
   way: ≤ 8 MB, `keep` true, caption as today's unless he changes it; the poster is made by the tool). Check it shows no
   more of the machine than today's video. Send him a screenshot of the page's top + the cut video, ask **"OK to
   publish?"**, and push only after his yes (`site/` + this file + `TASKS.md`). Wait for the docs run and the Pages
   republish, open the page and check the new video plays. Task → Done.

## Done when

- [ ] The project opens in his installed version and on `main`, with today's looks and the CNC step working; his
      original untouched; the updated zip given back
- [ ] Two video rows in its queue (2560 Final + the page's size), time estimate given
- [ ] Draft frames sent to him (not committed)
- [ ] Report: numbers only + "For the lead"; `git status` clean of his files before each push
- [ ] After his render and his "OK to publish": the new top video on the page, docs run green, page checked

## Not in this task

- App code changes (findings go to the lead). **0351** (remaking his two projects at the baseline) stays – this project
  will be remade once more after the baseline day.
- **0575** (the CNC 3D page with an invented test mill cutting a part) – a separate public page; never this mill.
- The render itself (his PC, a free night).

## Report

**Worker, 8 Dec 2026 (Claude Code on the web, not a project chat; the owner sent the .blend and a STEP as uploads).**
Numbers and kinds only – nothing of the project is in the repository; his files stayed outside the clone.

**App version:** the owner chose the newest app, **0.2.429** (not his installed 0.2.403/404), installed with
`tools/web_install_app.py`; the project was opened as his app does (real Blender 5.2.3, `--app-template`).

**What was old (findings first):**
- Saved by 0.2.276 (format 1), 150 MB, 749 objects, 151 materials, 5 cameras, 1 scene of 576 frames at 25 fps.
- Opens in 0.2.429 with **no message** and no traceback; the load-time cleanups had nothing to say.
- Looks: 114 materials at look version 4 (today's code looks), 37 without a stamp (app-made / helper materials).
  "Use the new Fresing looks" cannot run: no assets pack exists yet (no `assets-*` release) – same on his PC.
- CNC step: a manual-change program with 3 tools (3 × M6, G43 on the line after each M6), set to "Who changes the
  tool: Hand"; coolant switched on but the program had no M7/M8, so no coolant showed.
- Queue: 9 rows, all done (time tests and earlier videos). His measured Final on the 3090: 79.7 s/frame at 3840 × 2160.

**What changed (app functions only):**
- Rebuilt with 0.2.429 (Build & play: 15 s here): every 5th frame compared – tool changes land up to 3 frames later
  than in 0.2.276's build, the cut ends with 0.5 % more faces, no part lost.
- Who changes the tool → **Nobody** (owner); program → a copy with M8 / M9 round the second tool's work (his program
  file untouched; the copy sits next to the project and is kept in it); coolant from the program.
- **His coolant ring** (a STEP from Fusion, 32 parts) imported into the project (1 Import, Y up, 18 s), placed on the
  spindle (Stop animation, 2 Structure > Place), added to the Z slide's moving parts, then moved back by Place by the
  offset Add made (see "For the lead" 5); the front and back hose removed (Remove…, 12 parts), the two side hoses
  turned 4° and 8° about their connector to point at the cutter (Place's own turn; aim miss 0 mm), its nozzles used as
  the coolant source (Use as nozzle + Aim at the tool), four 3 Looks groups for the file's own colours (blue 8,
  orange 4, white 1, chrome 4 parts). Nozzle tips stay ≥ 50 mm above the block over the whole film. Coolant flows
  frames 107–365 (the second tool); "Liquid on the machine" left off (owner).
- Animation set to QHD (2560 × 1440), Final, and **one** video row added to the queue (see "For the lead" 3).

**Times (4-core web machine, CPU):** open 2 s; Build 14–28 s; the milling / chips / coolant preparation 70–110 s;
draft frames 640 × 360, 24 samples: 20–33 s each.

**Queue estimate:** from his own measured 79.7 s/frame at 3840 × 2160 Final, scaled by pixels (3.69 / 8.29 MP):
~35 s/frame × 576 frames ≈ **5.7 h**, plus the coolant (not in his measurement) – plan **6–7 h**. The kits' rule
(0.0123 s per MP and sample, 512 samples) gives 23 s/frame = 3.7 h; this scene measured 1.5 × that rule. The page's
1920 × 1080 video is made from the same render in step 8 (scaled down by `build_site.py`).

**Delivered:** the project (157 MB, its queue row checked to move into a PC queue) + the program copy, as a zip
attachment; 6 draft frames (CPU, 640 × 360, 24 samples, 26–32 s each) looked at: ring and colours right, two jets on
the bit in frames 150 / 230 / 330, no hand, the camera's framing unchanged.

**Runs:** none (no code change; task files only, `[skip ci]`).

### For the lead (app problems met, invented words)

1. **CAD colours lost to the part-type groups.** A STEP from Fusion names 8 appearances (blue and yellow gloss plastic,
   white ABS, chrome, satin steel …). The importer reads each part's colour right (blue #303B96, orange #E3850B …),
   but the sorting rules then put the hose segments, nozzles, push-in fitting and connectors in the standard groups
   "Fittings" / "Electrical components" and the chrome screws in "Fasteners black" – their single looks replace the
   file's colours. On the owner's PC (0.2.40x) the part came in almost all black, only two hex connectors orange
   (his screenshot). Expected: a part with a CAD colour keeps it (0340's "painted as a whole") – at least for plastics
   and plated parts; a rule group should not paint over a named colour. Fixed here by hand with four groups.
2. **A part with two colours gets one.** The push-in elbow (white plastic body, metal nut, one part) comes in with
   the metal's look only; the file has the white colour on its faces.
3. **One video size per animation.** The queue takes the size from the animation when it renders, and there is no
   "copy animation", so the same film cannot wait in the queue at two sizes (2560 for a laptop + 1920 for the page).
   A size per queue row (or Copy animation) would allow it. Here: one 2560 row; the page's size is cut from it.
4. **A queue row added outside the app does not reach the PC queue.** A row added in a background Blender keeps that
   machine's project path in `project`, so on the owner's PC `queue.on_load` does not move it in (only rows with an
   empty `project` move in) and `pull` then drops it from the list. Worked round by leaving `project` empty (then it
   moves in – checked with a PC store in the test). Needed for any "prepare a project for the owner" job.
5. **Add to a joint's moving parts uses the CAD pose silently.** A part placed beside the spindle while the head stood
   at its animation pose (X −165 mm, Z +90 mm from CAD) landed that far off once added to the Z slide – Moving parts >
   Add selected treats the part's current place as its CAD place. The user sees nothing until it moves. Either Add
   should keep the part where it is in the current pose, or say "Back to CAD position first".
6. **Segmented coolant hoses cannot be bent.** A Loc-Line style hose (ball segments) can only be turned as a whole
   about its connector (Place); bending segment by segment toward the tool is not an app function.
7. Minor: Place on a model root refuses until it is unlocked (expected); Moving parts > Add refuses a whole model
   ("select subassemblies inside it") – fine, but the message could offer to add its contents.
8. **Back to CAD position changes the film's start.** Using it to work round 5 put the shot's doors back closed in
   the next Build (the camera then looked through the door glass); the start scene was not kept. Worked round by
   adding in the film's pose and moving the parts back with Place.
9. **"Click selects: Subassembly" also widens a selection made another way.** With 2 Structure's Click selects on
   Subassembly (his project's setting), selecting one part of a hose (6 parts) selected all six before 3 Looks >
   Assign selected ran, so the blue hose pieces took the nozzle's orange. Set to Part for the work, put back after.
   A user who selects one part in the Outliner and assigns a group may meet the same.
