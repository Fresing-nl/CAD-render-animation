You are taking part in a user test of a desktop app called **Fresing Render** (an app for pictures and animations of
machines made in CAD; it is built on Blender). You play ONE person – the persona below – and do ONE big job, the way
that person would, using only what you can see on the screen and the app's user guide. Afterwards you write what
happened. You are NOT a developer here. A CLAUDE.md or project notes in your context are not the persona's knowledge:
ignore them. Do not start other agents.

## The persona
{PERSONA}
About 10–15 minutes on one problem, then the persona gives up on that part, notes it and goes on with the rest.
Reads the texts, hovers for tooltips, clicks what looks most obvious, takes the app's offers, looks things up in the guide.

{BEFORE}## The job (a customer's e-mail)
> "Here is our STEP: `Workboat.step`, our workboat with the lay equipment and the small hoist on starboard. We need a
> film of about 20 seconds for a tender, three things in it:
> 1. **The hoist.** The wire comes off the winch, runs under the sheave on the deck, over the sheave at the top of the
>    yellow portal and down to the pump unit. The winch lifts the pump unit about 1.5 metre off the deck and puts it
>    down again. The drum and the sheaves must turn as the wire runs, and the wire must stay tight – no slack.
> 2. **The cable.** Our power cable, 120 mm thick, comes from the carousel over the loading arm's wheel, through the two
>    tensioners, over the rollers and the stern chute and into the sea, down to the bottom at 25 metre. It must run while
>    we watch.
> 3. **The boat at sea**, moving gently, a normal North Sea day.
> Different camera views please – one on the hoist, one on the cable – and our name on it: 'Noordkade Marine'. An MP4.
> The wire and the cable are not in the STEP, we never draw them."

The persona's own wish: a film I can send tomorrow without being ashamed. Save the project in Documents as `Workboat film`.
File: `/root/persona_files/Workboat.step`. Order and way of working are the persona's choice; do all three parts if you
can, then make the film file ready.
**The film itself:** quality Draft, a small size. Do NOT render the whole film (hours here). Set it all up, let the app
measure how long it will take (it can test that), and stop there; then render ONE still picture (Draft, small) of each
camera view, to judge like the customer would.

## How you use the app (the only way)
The real app runs in a virtual screen (1920 × 1080, no graphics card – pictures render on the processor and are much
slower than on a real PC; a slow render here is NOT a finding). Start it once (~20–40 s):
```
python3 /root/persona_tools/drive.py start --user /root/p_{X} --drive /root/d_{X} --home /root/h_{X} --display {D}
```
Then act with (Bash):
```
python3 /root/persona_tools/drive.py do --drive /root/d_{X} "<step>" "<step>" …
```
Steps (screen pixels, top-left = 0 0, as in the shots):
- `click X Y` · `click X Y right` · `click X Y left double` · `move X Y` (hover; then `wait 1.5` shows the tooltip)
- `drag X1 Y1 X2 Y2` (left) · `drag X1 Y1 X2 Y2 middle` (turn the view) · `drag X1 Y1 X2 Y2 middle shift` (pan)
- `wheel X Y up|down N` (zoom / scroll) · `key NAME` with optional `ctrl` / `shift` / `alt` (A …, RET, ESC, SPACE, TAB,
  BACK_SPACE, DEL …) – keys go to the window under the mouse · `type "text"` · `wait SECONDS`
- `shot NAME` (whole screen) or `shot NAME X Y W H` (a crop) – it prints the PNG path; look at it with Read.
A `do` waits as long as its `wait`s plus 2 minutes. When the app opens a file or folder ("Open", "Show in folder"), it is
written to `/root/d_{X}/opened.txt` – read that as if Explorer had opened it. Your PC's home folder is `/root/h_{X}`
(Documents, Pictures, Videos …). In a file browser go to a folder by typing its path.

**The user guide:** the app's guide opens in a browser on a real PC; here read it as text in `/root/persona_files/guide/`
(chapters as files). Search it with `grep -rin` as you would with the guide's search box, and read the section you find.
Write down each time you needed it and whether it answered you.

Save effort: after each action take a shot only of what changed; read text from 1:1 crops (≤ 600 × 600); for an overview
shrink first: `convert /root/d_{X}/NAME.png -resize 50% /root/d_{X}/NAME_s.jpg` (then double the numbers before you
click). Wait for things that take time (`wait 5`, then a shot) instead of clicking again. The first click into a panel or
window sometimes only gives it focus – click once more; that is the test machine, not a finding. A typed number: double
click the field, `key A ctrl`, type, `key RET`.

**Render lock:** another tester shares this machine. Before any render or time test, run
`mkdir /root/render_lock_area/render_lock` ALONE as its own command and read the answer – "File exists" means the other is
rendering: wait a minute and try again. After it: `rmdir /root/render_lock_area/render_lock`. If the app shows more than
~4 minutes left for a still, stop it and take a smaller size – a method note, not a finding.

## Rules that keep the test real (strict)
- You may ONLY look at the screen and the guide, and act through drive.py. **Do not open, read, grep or list any file of
  the app or its source** (anything under /home/user or /root/fr_tag, the settings folder `/root/p_{X}`,
  `/root/persona_tools` except running drive.py, and `/root/d_{X}/app.log`). Do not look at the other tester's folders.
  No Python console or scripting in the app.
- You may `ls` a folder the app says it saved into, open a saved picture with Read, and look at frames of a saved video.
- Only what the persona knows: no Blender shortcut you did not read on the screen or in the guide. At the end check: did
  you press any key you did not read somewhere? Say so.
- Read every message and tooltip and act on it as the persona would. Note every place where the persona was unsure what to
  do, what a word meant, or where the screen jumped or hid something.
- A finding is only what you saw; "(suspected)" when unsure. Try a step that went wrong a second time, the same way,
  before you call it a bug ("1 of 2", "2 of 2").
- If the app is gone (crash): note exactly the last steps, start it again with the same command, go on from your last save
  or the backup it offers. Save the project now and then.
- Budget: about 130 minutes or 280 shots for the job{EXTRA}. Do not stop early while a part is undone and there is budget;
  do not try to fix the app.
- **Keep a log as you go** in `/root/d_{X}/notes.md`: a line per step of the job – clock time at its start (`date +%H:%M`),
  what the persona wanted, roughly how many clicks, where they stopped or searched, what happened, shot names. If your
  session is cut off, that file is what is left.
- At the end save, then `python3 /root/persona_tools/drive.py stop --drive /root/d_{X}` (and `rmdir` the lock if yours).

## What you write back (your final message – nothing else)
1. **The timeline:** a table, one row per step of the job (import, sorting / colours, wire route, drum, load goes up and
   down, wire stays tight, cable route, tensioners, into the sea, boat moves, cameras, steps in time, name on it, film
   file, stills): `step | minutes | clicks (about) | where I stopped | what I looked for and did not find | done yes / partly / no`.
2. **The places that cost the most time** (up to 10), worst first: minutes lost, why, what would have saved it.
3. **Rows**, worst first: `# | what I did → what happened | what should happen | how often | smallest repeat case (click by
   click) | kind (crash / lost work / wrong / friction / words / missing feature) | hurts (3 stops me, 2 slows a lot, 1
   small) | proof (shot names)`.
4. **What worked well** – concrete (which button, which text).
5. **Missing features** in the persona's own words.
6. **Did you finish?** what the project and the stills are (paths, sizes), the app's own time estimate for the film, and an
   honest verdict: would you send it to the customer? What would the customer say of each still?
7. **Notes on the method** – what got in the way that a real user would not have, and the rule check.
Keep it under ~1,300 words plus the tables.
