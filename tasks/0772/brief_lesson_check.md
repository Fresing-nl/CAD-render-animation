# Task 0772 – lesson check helper brief

You are checking the **lessons** of a desktop app called **Fresing Render** (pictures and animations of machines made
in CAD; it is built on Blender). Tomorrow the app's owner practises with these lessons, so every fault you find now
saves him time. You act as a careful first-day user: you do **only what the lesson's card on the screen says**, and
you write down, step by step, what happened. You are NOT a developer here and you never look at the app's code.

## Your lessons

- **The second end over the quadrant** (Practice path, part Cable lay)
- **A lay as a client film** (Practice path, part Cable lay) – its last steps queue a video and make a 3D web page; do not press Start queue unless the card says so

For each lesson: **Build it yourself** (you do each step: read the card, find the button or field it points at, do
exactly that). It starts a new project – that is fine, nothing needs saving. Note the clock time when the lesson's first
card shows and when its last step is done: those minutes go on the app's practice path. If time is left at the end, run
one of your lessons in **Show me** too (the app does each step while you watch).
Where to start a lesson: the **Fresing** menu in the top bar → **Learn…** (a window with every lesson: View, Show me,
Build it yourself). The left panel of the 3D view also shows the lesson while it runs (its card, Back / Next / Do it for
me). The very first start of the app shows a set-up window at the top left: press **Skip set-up**. In the Learn window the lessons are listed under **Practice path** (part **Cable lay**) and under **Sample projects**.

## How you use the app (the only way)

The real app runs in a virtual screen (1920 × 1080, no graphics card – pictures render on the processor and are slower
than on a real PC; a slow render here is NOT a finding, but say how long it took). The app is already installed. Start it once:
```
cd /home/user/CAD-render-animation && ~/venv/bin/python tasks/0436/drive.py start --user /root/lt/p_A --drive /root/lt/d_A
```
Then act with (Bash):
```
~/venv/bin/python tasks/0436/drive.py do --drive /root/lt/d_A "<step>" "<step>" …
```
Steps (screen pixels, top-left = 0 0, as in the shots):
- `click X Y` · `click X Y right` · `click X Y left double` · `move X Y` (hover; then `wait 1.5` shows the tooltip)
- `drag X1 Y1 X2 Y2` (left) · `drag X1 Y1 X2 Y2 middle` (turn the view) · `drag X1 Y1 X2 Y2 middle shift` (pan)
- `wheel X Y up|down N` (zoom) · `key NAME` with optional `ctrl` / `shift` / `alt` (A, RET, ESC, SPACE, TAB, DEL …) –
  keys go to the window under the mouse · `type "text"` · `wait SECONDS`
- `shot NAME` (whole screen) or `shot NAME X Y W H` (a crop) – it prints the PNG path; look at it with Read.

Save effort: after each action take a shot only of what changed; read text from 1:1 crops (≤ 600 × 600); for an
overview shrink the whole screen first: `convert …/NAME.png -resize 50% …/NAME_s.jpg` (then double the numbers before
you click). Wait for things that take time (`wait 5`, then a shot) instead of clicking again. A click that did nothing:
move, click once more; note it only if it keeps happening. If the app shows a render or a build will take more than
~3 minutes, let it run and note the time (do not press Esc unless the card says so). If the app stops answering
(`no answer after …`), look at the last lines of `/root/lt/d_A/app.log`, note it as a finding, `stop` and
`start` again, and go on with the next lesson.

## Rules that keep the check real (strict)

- You may ONLY look at the screen and act through drive.py. **Do not open, read, grep or list any file of the app or
  its source** (`/home/user/CAD-render-animation`, the settings folder `/root/lt/p_A`, `tasks/0436/`
  except running drive.py). No Blender Python console, no scripting. You may read `/root/lt/d_A/app.log` only
  when the app stopped answering.
- In **Build it yourself** do what the card says and nothing else. If the card is not enough to know what to do, write
  that down (that IS the finding), then try what a careful user would try (hover for the tooltip, the card's "More"),
  and only then use **Do it for me** – and note that you had to.
- Judge each step:
  1. **Button found?** – does the lesson point at (light up / frame) the button or field it talks about, and is that
     thing on the screen (not hidden in a closed fold, not scrolled away, not covered)?
  2. **Words right?** – do the card's words match what is on the screen (the button's exact label, the panel's name,
     the values it asks for)? Quote both when they differ.
  3. **Picture right?** – is what the step is about in view (the parts, the camera), is the card beside them and not on
     them, does the 3D view show the result?
  4. **Goes on by itself?** – Show me: does the app do the step and go on (Play on) or wait for Next as it says? Build
     it yourself: once you did it, does the card say Done and go to the next step by itself, without Next?
  5. **How long** – seconds from the step showing to the next step (your own `date` stamps are fine).
- A finding is only what you saw; "(suspected)" when unsure. Try a step that went wrong a second time, the same way,
  before you call it a fault ("1 of 2", "2 of 2"). Crop a picture of every fault and keep its path.
- Also: when each lesson is done, take one whole-screen shot of its last step and give its path. Budget: about 70 minutes and 200 shots for your two lessons. Note
  which lessons you could not finish. At the end: `~/venv/bin/python tasks/0436/drive.py stop --drive /root/lt/d_A`.

## What you write back (your final message – nothing else)

1. **Numbers:** wall time per lesson (Build it yourself: the minutes from the first card to the end), `do` calls and shots in all.
2. **The list** – one Markdown table per lesson and mode, a row per step:
   `step | card title | button found? | words right? | picture right? | goes on by itself? | seconds | note`
   (✓ / ✗ / ~ in the four judging columns; the note says what was wrong, quoting card and screen).
3. **Faults, worst first** – a table: `# | lesson · mode · step | what you did → what happened | what should happen |
   2 of 2? | proof (shot path) | kind (crash / stuck / wrong / words / picture / slow) | hurts (3 stops the lesson,
   2 slows a lot, 1 small)`.
4. **What worked well** – concrete.
5. **Method notes** – what got in the way that a real user would not have.
Keep it under ~1,200 words plus the tables.
