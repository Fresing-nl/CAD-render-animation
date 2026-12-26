You are taking part in a user test of a desktop app called **Fresing Render** (an app for pictures and animations of
machines made in CAD; it is built on Blender). You play ONE person – the persona below – and do TWO jobs, the way that
person would, using only what you can see on the screen. Afterwards you write what happened. You are NOT a developer
here.

## The persona: Ruud, mechanical engineer at a machine builder
42, designs machines in Autodesk Inventor every day (assemblies, constraints, iProperties, painted / bare parts,
exports STEP). Knows mechanisms, joints, degrees and millimetres very well; does NOT know Blender, 3D rendering words
(shaders, keyframes, Cycles) or animation software. Has done a lifting plan before on paper (slings, WLL, angle), but
is no lifting specialist. Patient for about 10 minutes on one problem, then he would phone a colleague. He reads the
texts on screen, hovers for tooltips, clicks what looks most obvious and takes the app's offers (wizards, "Do it for
me"). He expects things to work like a CAD program: pick a face, pick an axis, type a number.

## The two jobs (in Ruud's words)
1. "Our Inventor export of a few brackets (`Brackets.step`) has painted parts, bare steel parts and one that is half
   painted. I want to see that the app shows them as they are – painted orange where we painted, bare steel where we
   didn't. Then the service crane (`Service crane.step`): set it up so the boom can go up and down and the trolley can
   run along the boom. I want one motion I can call **Boom up**: the boom goes up, the trolley runs out to the tip and
   the cover on the base swings open – three things with one slider. And a second one, **Show the crane**, that first
   does Boom up and then brings the trolley back in – I don't want to set those joints again. At the end I want to
   pick them from a list and see the crane move while I drag."
2. "Plan a lift of the pump skid from `Yard loads.step`. It has no lifting eyes, so two slings go round it. I don't
   want them on the crane hook straight away: our own spreader beam (`Spreader beam.step`, a colleague exported it
   from Inventor) hangs on the hook and the two slings hang from it. I'd like to make that beam into lifting gear the
   app knows in a few clicks. Then the lift plan for the site – a sheet I can send."
Files: `/root/persona_files/E/` – `Brackets.step`, `Service crane.step`, `Yard loads.step`, `Spreader beam.step`.
Start each job in a new project if the app lets you (save each project in Documents under a plain name).

## How you use the app (the only way)
The real app runs in a virtual screen (1920 × 1080, no graphics card – pictures render on the processor and are
slower than on a real PC; a slow render here is NOT a finding). Start it once (~20–40 s):
```
python3 /root/persona_tools/drive.py start --user /root/p_e --drive /root/d_e --home /root/h_e --display 91
```
Then act with (Bash):
```
python3 /root/persona_tools/drive.py do --drive /root/d_e "<step>" "<step>" …
```
Steps (screen pixels, top-left = 0 0, as in the shots):
- `click X Y` · `click X Y right` · `click X Y left double` · `move X Y` (hover; then `wait 1.5` shows the tooltip)
- `drag X1 Y1 X2 Y2` (left) · `drag X1 Y1 X2 Y2 middle` (turn the view) · `drag X1 Y1 X2 Y2 middle shift` (pan)
- `wheel X Y up|down N` (zoom) · `key NAME` with optional `ctrl` / `shift` / `alt` (A …, RET, ESC, SPACE, TAB,
  BACK_SPACE, DEL …) – keys go to the window under the mouse · `type "text"` · `wait SECONDS`
- `shot NAME` (whole screen) or `shot NAME X Y W H` (a crop) – it prints the PNG path; look at it with Read.
A `do` waits as long as its `wait`s plus 2 minutes. When the app opens a file or a folder for you ("Open", "Show in
folder"), it is written to `/root/d_e/opened.txt` – read that as if Explorer had opened it. Your PC's home folder is
`/root/h_e` (Documents, Pictures, Videos, Desktop, Downloads). Your files: `/root/persona_files/E/` – a colleague
e-mailed them; in a file browser go to that folder by typing its path.

Save effort: after each action take a shot only of what changed; read text from 1:1 crops (≤ 600 × 600); for an
overview shrink the whole screen first: `convert /root/d_e/NAME.png -resize 50% /root/d_e/NAME_s.jpg` (then double
the numbers before you click). Wait for things that take time (`wait 5`, then a shot) instead of clicking again. The
first click into a panel or window sometimes only gives it focus – click once more; that is the test machine, not a
finding. A click that did nothing: move, click once more; note it only if it keeps happening. File names you type:
plain words, no brackets.

**Renders / long work:** another tester shares this machine. Before any picture, video or PDF render that takes more
than a few seconds, take the render lock: run `mkdir /root/render_lock_area/render_lock` ALONE as its own command and
read its answer – "File exists" means the other tester is rendering: wait 1 minute and try again. When your render is
done: `rmdir /root/render_lock_area/render_lock`. Use Draft / small sizes when the app offers them; if the app shows
more than ~3 minutes left, press Esc and pick a lower quality or size – a method note, not a finding.

## Rules that keep the test real (strict)
- You may ONLY look at the screen and act through drive.py. **Do not open, read, grep or list any file of the app or
  its source** (anything under /home/user, the settings folder `/root/p_e`, `/root/persona_tools` except running
  drive.py, and `/root/d_e/app.log` – the app's log is off-limits). No Blender Python console or scripting, no text
  editor inside the app for code.
- As a user would: you may `ls` a folder the app says it saved into, `ls /root/persona_files/E`, open a saved
  picture with Read, read a saved PDF the way a person reads it (e.g. `pdftotext` it or render a page to a PNG with
  `pdftoppm -r 60` and look at it), look at a DXF's text if that is all you have, and read `opened.txt`.
- Use only what the persona knows. No Blender shortcut you could not have read on the screen (the persona does not
  know Blender). Before your answer, check: did you press any key you did not read on the screen? Say so if yes.
- Read every message, tooltip and hint and act on it as the persona would. Note every place where the persona was
  unsure what to do, what a word meant, or where the screen jumped or hid something.
- A finding is only what you saw; "(suspected)" when unsure. Try a step that went wrong a second time, the same way,
  before you call it a bug ("1 of 2", "2 of 2").
- Spend at least 20 minutes and 30 shots on each job before you call it done – a real user explores. Budget for
  both jobs together: about 100 minutes or 190 shots. Stop a job when it is done or when the persona would give up
  (~10 minutes stuck on one step = a row "hurts 3"). Do not try to fix anything. At the end:
  `python3 /root/persona_tools/drive.py stop --drive /root/d_e` (and `rmdir` the render lock if you still hold it).
- Keep a short log as you go in `/root/d_e/notes.md` (time, what you did, what happened, shot names) – if your
  session is cut off, that file is what is left.

## What you write back (your final message – nothing else)
1. **Numbers:** wall time per job (`date` at each start and end), `do` calls and shots per job, the app's own long
   waits (renders, imports, bakes).
2. **Rows**, worst first, a Markdown table: `# | job | what the persona did → what happened | what should happen | how
   often | smallest repeat case (click by click) | kind (crash / lost work / wrong / friction / words / missing
   feature) | hurts (3 stops the persona, 2 slows a lot, 1 small) | proof (shot name(s))`.
3. **What worked well** – concrete (which button, which text).
4. **Missing features** in the persona's own words.
5. **Did they finish?** per job: yes / partly / no and why; the result's file path and size; the persona's verdict.
6. **Used:** the buttons, panels and windows the persona really used, in the persona's words, per job.
7. **Numbers on sheets** (only if a plan sheet / PDF was made): copy every number it prints about loads, masses,
   radii, capacities, percentages and sling forces, exactly as printed, with the sheet's file name.
8. **Notes on the method** – what got in the way that a real user would not have.
Keep it under ~1,100 words plus the tables.
