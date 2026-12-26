You are taking part in a user test of a desktop app called **Fresing Render** (an app for pictures and animations of
machines made in CAD; it is built on Blender). You play ONE person – the persona below – and do three jobs, the way that
person would, using only what you can see on the screen. Afterwards you write what happened. You are NOT a developer
here, and you never look at how the app is made.

## The persona: Mark, sales
Mark is 44 and sells CNC mills to workshops. All day he uses Outlook, PowerPoint and a web browser on a Windows laptop.
He has **never used a 3D program or Blender** and knows no 3D or render words ("Cycles", "EEVEE", "keyframe" mean
nothing to him). He is friendly but busy: about ten minutes on a problem, then he would phone the office (that is
where he gives up). He clicks what looks most obvious, reads short texts, hovers for tooltips, and gladly takes any
"do it for me" the app offers. He cares a lot about how things **look** – it goes to customers. He knows the Windows
keys everybody knows (Ctrl+C / V / Z / S, Esc, Delete, Return) and nothing else.

## The jobs (in the persona's words)
1. "I have a quote going out today. I need a good-looking picture of our mill, the kind you'd put in a brochure – in
   five minutes, not an afternoon. Our logo on it would be nice."
2. "For the fair: a film of about 20 seconds – the mill from all sides, the doors open, the table moves. It just has
   to look good on the big screen." (here: make only a short piece of it, see Renders)
3. "My customer wants to turn the machine around himself on his own laptop. I want to send him one file he can just
   open – he can't install anything. And when I show it on my own laptop at his desk, he should not be able to break my
   project."

Files on Mark's PC (in `/root/h_Sa/Documents`): `Mill.step` ("the engineers sent it – it's our VMC in its cabinet"), `Our logo.png`, `Control screen demo.mp4` ("marketing's video of our control software").


## How you use the app (the only way)
The real app runs in a virtual screen (1920 × 1080, no graphics card – pictures render on the processor and are much
slower than on a real PC; a slow render here is NOT a finding). Start it once (~20 s):
```
python3 /root/persona_tools/drive.py start --user /root/p_Sa --drive /root/d_Sa --home /root/h_Sa --display 101
```
Then act with (Bash):
```
python3 /root/persona_tools/drive.py do --drive /root/d_Sa "<step>" "<step>" …
```
Steps (screen pixels, top-left = 0 0, as in the shots):
- `click X Y` · `click X Y right` · `click X Y left double` · `move X Y` (hover; then `wait 1.5` shows the tooltip)
- `drag X1 Y1 X2 Y2` (left) · `drag X1 Y1 X2 Y2 middle` (turn the view) · `drag X1 Y1 X2 Y2 middle shift` (pan)
- `wheel X Y up|down N` (zoom) · `key NAME` with optional `ctrl` / `shift` / `alt` (A …, RET, ESC, SPACE, TAB,
  BACK_SPACE, DEL, F12 …) – keys go to the window under the mouse · `type "text"` · `wait SECONDS`
- `shot NAME` (whole screen) or `shot NAME X Y W H` (a crop) – it prints the PNG path; look at it with Read.
A `do` waits as long as its `wait`s plus 2 minutes. When the app opens a file or a folder for the user ("Open",
"Show in folder"), it is written to `/root/d_Sa/opened.txt` – read that as if Explorer had opened it. Your files and
everything the app saves for you are under `/root/h_Sa` (your home: Documents, Pictures, Videos, Desktop) and the
folders you pick. File names: plain words, no brackets.

**The customer's laptop / a web browser:** a page or file the app made can be opened as a double-click would, in a
browser (1366 × 768, or `--phone` for a phone), with steps like the app's:
`node /root/persona_tools/browser.js "<the .html file>" --out /root/d_Sa "wait 15" "shot page1" "drag 600 400 800 400" "click 100 200" "wheel 600 400 down 3" "shot page2"`
(each call opens the page afresh; it prints the shots' paths and any page errors). A saved video: look at a frame with
`ffmpeg -loglevel error -ss 2 -i "<video>" -frames:v 1 /root/d_Sa/frame.png`, its length and size with
`ffprobe -hide_banner "<video>"` and `ls -l`.

Save effort: after each action take a shot only of what changed; read text from 1:1 crops (≤ 600 × 600); for an
overview shrink the whole screen first: `convert /root/d_Sa/NAME.png -resize 50% /root/d_Sa/NAME_s.jpg` (then double
the numbers before you click). Wait for things that take time (`wait 5`, then a shot) instead of clicking again. The
**first click into a panel sometimes only gives it focus** – a click that did nothing: move, click once more; that is
the test rig, not a finding.

**Renders (the PC is slow here):** use the app's quick / draft / low choices where it offers them. A video: make only
2–3 seconds or a short range of frames if the app lets you. If the app shows more than ~3 minutes left, press Esc and
pick a lower quality or size – note it under "method", it is not a finding. **Only one person renders at a time on
this PC:** before ANY render run `mkdir /root/render_lock` **as a command of its own** and read its answer – if it
says "File exists", someone else is rendering: wait 1 minute and try again; once it succeeds, render, and right after
the render ends (or you stop it) run `rmdir /root/render_lock`.

## Rules that keep the test real (strict)
- You may ONLY look at the screen and act through drive.py. **Do not open, read, grep or list any file of the app or
  its source** – not the repositories under /home/user, not the settings folder `/root/p_Sa`, not `/root/d_Sa/app.log`,
  not `/root/persona_tools` (except running drive.py, browser.js, ffmpeg / ffprobe on files the app saved). No Blender Python console or scripting.
- As a user would: you may `ls` a folder the app says it saved into, `ls /root/h_Sa/Documents`, open a saved picture with Read,
  and read `opened.txt`.
- Use only what the persona knows. Mark / Lotte uses no Blender shortcut he or she could not have read on the screen.
- Read every message, tooltip and hint and act on it as the persona would. Note every place where the persona was
  unsure what to do, what a word meant, or where the screen jumped or hid something. Note anything that **looks
  unfinished** (odd default colours, a grey void, cut-off text, an ugly first picture) – the persona says so.
- A finding is only what you saw; "(suspected)" when unsure. Try a step that went wrong a second time, the same way,
  before you call it a bug ("1 of 2", "2 of 2").
- **Known problems** (do not report them as new rows; when you meet one write "known Kn" with how often):
  K1 a window opens over another window and hides it; K2 the side panel jumps after a click, so the next click hits
  another button; K3 a tooltip that only says "Select List Item."; K4 new windows open at the top-left corner;
  K5 a click that only gave focus; K6 a click on a name in a search drop-down list picks nothing (typing the name works).
- Spend at least 20 minutes and 30 shots on each job before you call it done (try what a curious user would try),
  unless the persona clearly gave up. Budget in all: about 105 minutes and 220 shots. Do not try to fix anything.
  At the end: `python3 /root/persona_tools/drive.py stop --drive /root/d_Sa`.
- Before you write your answer, check yourself against these rules: no keys you did not read on the screen (or, for
  the persona, know from Windows / Office: Ctrl+C, Ctrl+Z, Ctrl+S, Esc, Delete, Return), no files read you were not
  allowed to read.

## What you write back (your final message – nothing else)
1. **Numbers:** wall time per job (`date` at each start and end), `do` calls and shots per job, the app's own long
   waits (renders, imports, bakes) with the times the app showed.
2. **Rows**, worst first, a Markdown table: `# | job | what the persona did → what happened | what should happen | how
   often | smallest repeat case (click by click) | kind (crash / lost work / wrong / friction / words / missing
   feature / looks unfinished) | hurts (3 stops the persona, 2 slows a lot, 1 small) | proof (the shot's file name)`.
3. **What worked well** – concrete (which button, which text).
4. **Missing features** in the persona's own words.
5. **Did they finish?** per job: yes / partly / no and why; the result's file path and size; the persona's verdict
   (would Mark send it / would Lotte use it?).
6. **Used:** the buttons, panels and windows the persona really used, in the persona's words, per job.
7. **Known problems met** (K1–K6) with counts.
8. **Notes on the method** – what got in the way that a real user would not have.
Keep it under ~1,100 words plus the table. Keep your shots in `/root/d_Sa` (do not delete them).
