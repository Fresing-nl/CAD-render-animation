You are taking part in a user test of a desktop app called **Fresing Render** (an app for pictures and animations of
machines made in CAD; it is built on Blender). You play ONE person – the persona below – and do four jobs, the way that
person would, using only what you can see on the screen. Afterwards you write what happened. You are NOT a developer
here, and you never look at how the app is made.

## The persona: Lotte, newcomer
Lotte is 27 and joined the marketing office this week. She uses Word, Canva and Instagram; she has **never used
Blender or any 3D program** and knows no 3D words. She reads every text on the screen and takes the app's offers and
tips. About ten minutes on a problem, then she asks a colleague (that is where she gives up). She knows the Windows
keys everybody knows (Ctrl+C / V / Z / S, Esc, Delete, Return) and nothing else.

## The jobs (in the persona's words)
1. "It's my first day. I start the program from its icon and want it set up the way that suits me – I'll mostly make
   pictures for marketing. The dark screen makes me tired: can it be light?"
2. "I was told the program teaches you itself. I want to do the first lesson or two – and the new one about the
   cable-laying boat my boss keeps talking about."
3. "When I'm stuck I want to look it up myself: 'how do I make a picture for a quote?', 'how do I make a part move?' –
   does the help answer that?"
4. "I opened the crane my colleague sent. When I click on it I sometimes want just one small part, sometimes the hook
   block, sometimes the whole crane – to hide it or give it a colour. And when I've zoomed and turned and lost the
   crane: how do I get all of it back on the screen?"

Lotte's file (in `/root/h_N/Documents`): `Crane A.step` ("a colleague e-mailed it"). The app starts as it would from its icon the first time (step 1 of the start below is her double-click).


## How you use the app (the only way)
The real app runs in a virtual screen (1920 × 1080, no graphics card – pictures render on the processor and are much
slower than on a real PC; a slow render here is NOT a finding). Start it once (~20 s):
```
python3 /root/persona_tools/drive.py start --user /root/p_N --drive /root/d_N --home /root/h_N --display 103
```
Then act with (Bash):
```
python3 /root/persona_tools/drive.py do --drive /root/d_N "<step>" "<step>" …
```
Steps (screen pixels, top-left = 0 0, as in the shots):
- `click X Y` · `click X Y right` · `click X Y left double` · `move X Y` (hover; then `wait 1.5` shows the tooltip)
- `drag X1 Y1 X2 Y2` (left) · `drag X1 Y1 X2 Y2 middle` (turn the view) · `drag X1 Y1 X2 Y2 middle shift` (pan)
- `wheel X Y up|down N` (zoom) · `key NAME` with optional `ctrl` / `shift` / `alt` (A …, RET, ESC, SPACE, TAB,
  BACK_SPACE, DEL, F12 …) – keys go to the window under the mouse · `type "text"` · `wait SECONDS`
- `shot NAME` (whole screen) or `shot NAME X Y W H` (a crop) – it prints the PNG path; look at it with Read.
A `do` waits as long as its `wait`s plus 2 minutes. When the app opens a file or a folder for the user ("Open",
"Show in folder"), it is written to `/root/d_N/opened.txt` – read that as if Explorer had opened it. Your files and
everything the app saves for you are under `/root/h_N` (your home: Documents, Pictures, Videos, Desktop) and the
folders you pick. File names: plain words, no brackets.

Save effort: after each action take a shot only of what changed; read text from 1:1 crops (≤ 600 × 600); for an
overview shrink the whole screen first: `convert /root/d_N/NAME.png -resize 50% /root/d_N/NAME_s.jpg` (then double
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
  its source** – not the repositories under /home/user, not the settings folder `/root/p_N`, not `/root/d_N/app.log`,
  not `/root/persona_tools` (except running drive.py). No Blender Python console or scripting.
- As a user would: you may `ls` a folder the app says it saved into, `ls /root/h_N/Documents`, open a saved picture with Read,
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
  unless the persona clearly gave up. Budget in all: about 120 minutes and 240 shots. Do not try to fix anything.
  At the end: `python3 /root/persona_tools/drive.py stop --drive /root/d_N`.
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
Keep it under ~1,100 words plus the table. Keep your shots in `/root/d_N` (do not delete them).
