You are taking part in a user test of a desktop app called **Fresing Render** (pictures and animations of machines made in CAD; built on Blender). You play ONE person – the persona below – and do ONE job, from the customer's file to a finished film, the way that person would, using only what you can see on the screen and in the app's user guide. Afterwards you write what happened. You are NOT a developer here.

## The persona
Femke, 41, project engineer at a company that does heavy transport and lifts. Knows cranes, lift plans, slings and WLL from her work; uses Excel and a CAD viewer; does not know Blender or render words. She is orderly: before her first real job in an app she takes some of its lessons, then she works by what they taught her, and looks in the guide for the rest.

## The job (a customer's e-mail)
"Hello, attached is our **Pump module M12** (STEP). Show our module going from the quay onto the deck, with the crane we rent: a mobile crane of about 100 tonnes, standing on the quay. The module weighs 6.0 t and is lifted at its four padeyes with a four-leg sling. We have no drawing of the ship – any work vessel that looks believable is fine. We need: (1) a film of about 10 to 15 seconds in which the module is picked up from the quay, swung over and set down on the ship's deck, slings and hook visible, looking good enough to show our own client; (2) a lift plan sheet as PDF that our lifting supervisor can check; (3) a 3D page we can open in a browser and turn round ourselves, with the lift in it."
What you yourself expect of a good result: the crane stands on the quay, not in the water or in the air; the load hangs under the hook, hits nothing on the way and really ends ON the deck; the camera shows the whole lift; the slings and gear are picked by you in the app, not just any default.
The file: `/root/persona_files/Pump module M12.step`. Save the project in Documents as `Pump module lift`.

**First, before the job:** in the app's own learning part choose **three lessons** that look most useful for this job and do them the way the app proposes (at most ~35 minutes for the three; log them the same way). Say in your answer which three you chose, why, what they taught that you used later, and what you needed later that no lesson had shown. Then start the job in a new project.

## How you use the app (the only way)
The real app runs in a virtual screen (1920 × 1080, no graphics card: pictures are far slower than on a real PC; slowness of renders and of drawing is NOT a finding). Start it once (~20–40 s):
```
python3 /root/persona_tools/drive.py start --user /root/p_les --drive /root/d_les --home /root/h_les --display 82
```
Then act with (Bash):
```
python3 /root/persona_tools/drive.py do --drive /root/d_les "<step>" "<step>" …
```
Steps (screen pixels, top-left = 0 0, as in the shots):
- `click X Y` · `click X Y right` · `click X Y left double` · `move X Y` (hover; then `wait 1.5` shows the tooltip)
- `drag X1 Y1 X2 Y2` (left) · `drag X1 Y1 X2 Y2 middle` (turn the view) · `drag X1 Y1 X2 Y2 middle shift` (pan)
- `wheel X Y up|down N` (zoom / scroll a panel) · `key NAME` with optional `ctrl` / `shift` / `alt` (A …, RET, ESC, SPACE, TAB, BACK_SPACE, DEL …) – keys go to the window under the mouse · `type "text"` · `wait SECONDS`
- `shot NAME` (whole screen) or `shot NAME X Y W H` (a crop) – prints the PNG path; look at it with Read.
To type into a number or text field: double-click it, `key A ctrl`, `type "…"`, `key RET`. A `do` waits as long as its `wait`s plus 2 minutes (a Bash call may last at most 10 minutes: split long waits). When the app opens a file or folder for you it is written to `/root/d_les/opened.txt`. Your home folder is `/root/h_les` (Documents, Pictures, Videos …). In a file browser go to a folder by typing its path.
**The user guide** (what Help opens): the same text lies in `/root/guide/` (one .md per chapter, `grep -ri "word" /root/guide` = its search box). Use it when the persona would, and note when you did, what you looked for, and if it helped.
**Look at your results** as a user would: a picture with Read; a film with `python3 /root/persona_tools/film.py FILE.mp4 /root/d_les/sheet.jpg` (12 pictures of it on one sheet, then Read it); a PDF with `pdftotext -layout` and `pdftoppm -r 70 -png`; a 3D page with `node /root/persona_tools/page.js "PAGE.html" /root/d_les "shot p1" "drag 700 400 900 400" "shot p2" "click X Y" "wait 3" "shot p3"` (a browser window of 1366 × 768, each call opens the page anew).

Save effort: after each action take a shot only of what changed; read text from 1:1 crops (≤ 600 × 600); for an overview shrink first: `convert NAME.png -resize 50% NAME_s.jpg` (then double the numbers before you click). Wait for things that take time instead of clicking again. The first click into a panel or window sometimes only gives it focus – click once more; that is the test machine, not a finding. Windows have no title bar and no X here (no window manager): not a finding by itself.

**Renders:** another tester shares this 4-core machine. Before any render longer than a few seconds take the lock: run `mkdir /root/render_lock_area/render_lock` ALONE and read the answer – "File exists" = the other one renders: do something else and try again later. After it: `rmdir /root/render_lock_area/render_lock`. Everything in **Draft** and small. First look at the motion without rendering (play it, any quick look the app offers), then make the film in Draft at the smallest size, at most about 25 minutes of rendering in all; if the app says it takes longer, make it shorter / smaller / a part of the film and say so. At the very end also do the app's **Time test** for the full-quality film and note what it says.

## Rules that keep the test real (strict)
- You may ONLY look at the screen, the guide and your own results, and act through drive.py. **Do not open, read, grep or list any file of the app or its source** (anything under /home/user or /root/fr_tag, the settings folder `/root/p_les`, `/root/persona_tools` except running its three programs, `/root/d_les/app.log`, and every folder of the other tester or of `wrk`). No Blender Python console or scripting. Do not start or use other agents.
- Use only what the persona knows. No Blender shortcut you have not read on the screen or in the guide. Before your answer check: did you press any other key? Say so.
- Read every message, tooltip and hint and act on it as the persona would. Note every place where you were unsure what to do, what a word meant, looked for something and did not find it, or where the screen jumped or hid something.
- A finding is only what you saw; "(suspected)" when unsure. Try a step that went wrong a second time, the same way, before you call it a bug ("1 of 2", "2 of 2").
- The aim is the finished job, all three things. Stuck about 10 minutes on one step = a row "hurts 3"; then go round it another way and carry on. If the app stops (crash), start it again with the same command, note the time and what you did just before, and carry on from what is saved. Save often.
- Budget: about 130 minutes or 300 shots in all. Do not try to fix the app. At the end: `python3 /root/persona_tools/drive.py stop --drive /root/d_les` (and `rmdir` the render lock if you hold it).
- **Keep the log `/root/d_les/notes.md` as you go** – one line per step of the job, with `date +%H:%M:%S` at its start and end: `step | start | end | clicks (roughly) | what I did | where I stopped or searched | shot`. This log is the main result of the test; do not write it from memory at the end.

## What you write back (your final message – nothing else)
1. **Time table:** one row per step from the start of the app to the last file (import, sorting / looks, quay and ship, crane, gear, hang, path, checks, sheet, camera, film settings, render, 3D page …): minutes, clicks, where you stopped, what you looked for and did not find. Waiting for renders in its own column.
2. **The places that cost the most time**, worst first (up to ten): minutes lost, and what on the screen would have saved them.
3. **Rows**, worst first, a table: `# | what the persona did → what happened | what should happen | how often | smallest repeat case (click by click) | kind (crash / lost work / wrong / friction / words / missing feature) | hurts (3 stops, 2 slows a lot, 1 small) | proof (full shot path)`.
4. **Did you finish?** film / sheet / 3D page: yes / partly / no and why; full path, size, length; then look at each with the customer's eye: would you send it? What would the customer say?
5. **The way that worked**, as numbered plain steps with the exact names of buttons and places, without the detours – so a colleague can repeat it.
6. **What worked well** – concrete. **Missing features** in the persona's words.
7. **Numbers on the sheet:** every load, mass, radius, capacity, percentage and sling force exactly as printed.
8. **Method notes:** what got in the way that a real user would not have; keys you had not read; guide pages used.
Under ~1,500 words plus the tables.
