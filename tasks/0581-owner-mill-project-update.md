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

(the worker fills this in – numbers only)
