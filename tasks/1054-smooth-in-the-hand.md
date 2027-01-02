# 1054 – Smooth in the hand: the view and the interface (lead, 2 Jan 2027, 22:15)

**His words, 2 January, 0.2.759:** "We need to work on making the app performance good now. Not good currently." · "Camera moving in view and using the UI is not smooth for me as a user." · "Much of the time."
**This comes before new functions.**

**His PC:** Ryzen 9 9900X (12 cores), RTX 3090, 48 GB, **a 4K screen** (the 3D view alone is about 3,050 × 1,820 dots, 5.5 million). The project he named: a real place of 1 × 1 km on a steep coast, 108 light copies of a 33-part car, one truck at full detail; 18.8 to 26 GB in use, 88 % of the PC's memory.

**What is known**
- He confirmed it: the last sphere at the top of the view rendered on the processor, all 24 threads, 1,024 samples; Live preview uses the card. A processor that is full makes every click and every panel stutter. **1052c mends that.** How much of "not smooth" is left after it, nobody knows yet.
- **Every speed number so far comes from machines without a graphics card**, mostly on a screen of 1,920 wide or less. 0415 expected 25 to 50 pictures a second on his PC for 11,500 parts; it was never read there after that. 0875a, b and 1006f mended panels, lists, Hide and the first click on the made-up machines, **not in a real place**.
- In the code today: nothing makes Live preview lighter while the view moves (`preview_pixel_size` is set nowhere), and what stands in a place is shown in the view as heavy as in the picture. 87 drawing handlers, 38 files with a handler at every change of the scene, 211 places that ask for a redraw.

**The bar, for his PC (written into `docs/dev/testing.md` by 1054a; the numbers of our machines are a stand-in and say so)**

| What | Good | Never |
| --- | --- | --- |
| Turning, moving, zooming, plain view | 60 pictures a second | under 30 |
| The same in Live preview | 30, rough while it moves, clean after | a stop longer than 0.1 s |
| A click, a tick, a slider, a menu: something is seen | 0.05 s | 0.2 s |
| A longer job | a bar within 0.3 s, the view goes on | a frozen window over 1 s |
| Nobody touches the PC | nothing runs | – |

**Who:** second AI, one new chat a part · GPT-6.3 Astra · High · `tasks/SECOND-AI.md` and "Rules for all" in `tasks/1050-the-week-to-9-january.md` hold · do not queue, do not merge into `main` · end with "READY FOR THE LEAD: <number>"
**Starts from:** `main` when 1041f is on it, else `origin/task/1041f-world-3`.
**Speed only:** no picture, no film and no result of a button changes; compared before and after. An independent tester looks for what is stale, missing or late: undo, another project, two windows, Client view.

| Part | What | Can start | Branch |
| --- | --- | --- | --- |
| **1054a** | The speed recorder: he records, we read | now, first of all | `task/1054a-speed-recorder` |
| **1054b** | The view moves smoothly in a real place, plain and Live | now | `task/1054b-smooth-view` |
| **1054c** | Every click and panel at once, in a real place | now | `task/1054c-quick-interface` |
| **1054d** | What his recordings show, worst first | after 1054a is on his PC and he has sent one | `task/1054d-from-his-pc` |
| **1054e** | Start, open, first click, save | after 1053a (1050e's work) | `task/1054e-start-and-open` |
| **1054f** | Pictures and films render quicker | now | `task/1054f-quicker-render` |
| **1054g** | Playing, scrubbing and Build in a real place | now | `task/1054g-quick-play` |
| **1054h** | Lighter models: every truck, house, plant and machine | after 1052c's page on the truck | `task/1054h-lighter-models` |
| **1054i** | Make a place in half the time | after 1052b | `task/1054i-quicker-make` |
| **1054k** | It stays quick: a budget every new function must meet | after 1054a to c | `task/1054k-stays-quick` |

**Borders.** 1052c has: the card, the preview's settings, the PC at rest, memory, our handlers while the view turns. 1052d: the two menus. 1052b: Make. 1054a: new files only, and one call at the places it listens to. 1054b: what is shown in the view, new module `blender/view_level.py`, and how Live preview draws **while it moves**; it does not touch `ui_header.apply_preview` (gives 1052c's author the two lines it needs, in the report). 1054c: panels, lists, windows, hover, handlers at a change. 1054f: the settings and steps of a final picture or film (`queue.py`, `render.prepare_still` and what it calls), not the preview. 1054g: handlers at a frame change, Build, the time line.

## 1054a – The speed recorder

**Goal:** he presses a button, works for a minute as he always does, and sends one small file. From it we see what was slow **on his PC**, and whose fault it was. Small and quick: aim at one day, it goes out alone and first.

1. **Fresing > Tools and checks > "Record what is slow…"**: a window with one sentence, **Start**, a little mark with the seconds while it records, **Stop** (or by itself after 5 minutes). Also "The last 30 seconds were slow": the app always keeps the last 30 s in memory in a fixed space, so that he can press afterwards. What the always-on part costs: under 1 % of a picture, measured.
2. **What it keeps:** the time of every picture of every 3D view and its size in dots, and if the mouse was turning, moving or zooming · plain or Live preview, device, samples reached, restarts · every wait of the window over 50 ms with what ran in it: which of our drawing functions, panels, handlers, timers and buttons, and for how long; what is left is Blender's · redraws by area and by who asked · processor (the app, all), memory, the card and its memory (NVIDIA's own library when there, else left out) · the project in numbers: objects, shapes, triangles in the view and in the picture, lamps, pictures' MB.
3. **Never in it:** names of parts, files, folders, places, coordinates, pictures of the screen. He can read the file before he sends it. Nothing is sent by itself.
4. **The page after Stop:** in plain words: "Turning the view: 14 pictures a second. The longest wait: 1.8 s, the panel 5 Scene & Render." The ten worst, a line over time, and **Save for Fresing…** (one `.json` or zip, under 2 MB).
5. For us: `tools/read_speed.py <file>` prints the same as a table and compares two files.
6. A short made-up run as a check in the PC check (Full and Stress): turn, zoom, open five panels, hover, in the test machine and in a 1 km² place, **in a window as large as his screen**; the same numbers, so that two versions can be compared on his PC.

**Done when:** a slow panel, a slow handler, a slow timer and a heavy picture, each put in on purpose, are named rightly · the recorder itself costs under 1 %, counted · tried with two windows, undo, a new project while it records · guide with five steps.

## 1054b – The view moves smoothly in a real place, plain and Live

1. **Make his project** from public things: 1 × 1 km, steep, houses, woods, far land; 108 light copies of a 33-part car; a truck at full detail. Window at 3840 × 2160. What is in the view: objects, shapes, triangles, materials. What does one picture cost by kind (ground, houses, plants, cars, truck, far land, sea, lines and handles on top)? Take each away in turn. Without a card say what would scale with the card and what with the processor.
2. **Shown light, rendered full.** In the plain view each thing in a place is drawn no finer than one can see: far and small = the light shape or a block, near = the normal one; the full one only for what is selected or right in front. **The picture, the film, a click on a part, measuring and the clash check take the full one always.** One rule in one place for vehicles, houses, plants, road things and copies; the levels are there (1048a, 1050b): use them. No popping while one turns; changes at rest, in small pieces.
   A full truck that nobody looks at from near is not in the view at all. (1052c looks at what the truck costs in memory; read its page first and build on it.)
3. **Live preview while it moves:** fewer dots (`preview_pixel_size` or what Blender offers), one sample, noise removal off or cheap; 0.2 s after the last move back to full. A start of the scene anew at each move is the worst: find what starts it. Choose by the size of the window and by the measured speed, not by the card's name. A switch in Settings > General > Graphics: Smooth · Balanced · Always sharp; Balanced is the start.
4. Fly, orbit, zoom to the mouse, the wheel, a 3D mouse: each tried in the place.
5. **Say what he gains** as triangles, objects and dots before and after, and time on the web machine; his own numbers come with 1054a.

**Done when:** objects and triangles in the view at a quarter of today's in that project, or a reason why not · film and pictures the same dot for dot · clicking a far house or a car still picks it · the tester finds nothing that stays rough.

## 1054c – Every click and panel at once, in a real place

1. `tools/measure_interface.py` on the same project as 1054b, and on the 25,000-part ship standing in a place: every panel, closed and open, left and right; scrolling; hover; select one, many, all; Hide and Show; a slider dragged; a colour; a number typed; menus; the Settings, Make, maker, Real place, Workshop and truck windows opened and closed; workspace; undo and redo; the maker's tabs. At the size of his screen and with his text size.
2. One table, worst first: how long until he **sees** something, how long until it is done, whose work it is.
3. **The side panel never holds up the view:** turning the view redraws only the view. Count what else is redrawn and who asked (211 places ask). Hover asks for one area, not the window.
4. **Handlers at a change:** each asks one cheap question first and returns. List them with their time in a place; mend what is over 0.2 ms.
5. **What cannot be quick is shown:** the button goes down at once, a bar within 0.3 s, and the view goes on where that is possible.
6. Mend the ten worst, a commit each, with a count that keeps it so.

**Done when:** the table before and after · nothing of ours over 50 ms at a click in that project, or a row with the reason · the same counts in the PC check's Stress.

## 1054d – What his recordings show, worst first

Brief later (lead), from his files. Nothing is guessed here.

## 1054e – Start, open, first click, save

Starts from `main` with 1053a. 1050e's table says: 2,164 of our modules are loaded at every start, also without a place, a truck or a boat, and the start took 5 to 10 s on the web machine. Load the catalogues when they are first asked for (saved names, menus and search must not notice) · open a place in pieces: the view first, the rest while one looks · the first click ready · saving beside the work where that is safe, else with a bar. Aims on the web machine: start half, opening the farm half. Full brief after 1053a.

## 1054f – Pictures and films render quicker

**His word again, 2 January:** "We need to do a lot of optimizations."

1. Three public projects: the test machine in the studio, the wind-farm demo, 1054b's place with the truck. A still at 4K and 50 pictures of a film each. **Where does the time go, per picture:** our own steps before it, Blender's update, building the scene for the card, sampling, noise removal, colours and labels, writing, the time between two pictures? Without a card the shares differ: say which part is the processor's on his PC too. 0151 is the old study; much has changed since.
2. **Between two pictures** first: in a film in which only the camera moves, nothing of ours and nothing of the scene may be made anew. Count what is sent again at each picture and why (a handler that writes the same value, lamps, grounds, plants chosen anew).
3. What cannot be seen is not sent: inside of closed houses, parts under 1 dot, plants behind the camera. Shadows and reflections must stay; a picture is compared with the old one, and a person who did not build it looks at both side by side.
4. Settings: samples, bounces, threshold, noise removal by kind of scene, each with the picture beside it. What changes the look is a choice for him, not a change.
5. A row for 1054a's check: one 4K picture and ten film pictures in the place, with the same shares, for his RTX 3090.

**Done when:** a table before and after per share · films and stills the same to the eye, and dot for dot where nothing but our own work was cut · aim: a third off a film's time on the web machine, or the reason why not.

## 1054g – Playing, scrubbing and Build in a real place

1. The demo film, the test crane's film and a truck that drives through 1054b's place: pictures a second while it plays in the plain view, the time of one step of the playhead, Build from nothing and Build after one small change, adding and moving a step, each in an empty project and in the place.
2. **A frame costs only what moves.** What stands still is not worked out: list what runs at each frame with its time (about 11 of our handlers did in December), and what is worked out again although it is the same. Joints, cables, wheels on the ground, sea, people, plants in the wind, labels.
3. **Build after a small change** works out only what hangs on it.
4. While the playhead is dragged: rough at once, exact when it rests.

**Done when:** the table before and after · aim: 25 pictures a second in the plain view for the crane and the truck in the place, as far as the web machine lets one see it · films the same picture for picture (places compared, not by eye).

## 1054h, i, k – later

- **1054h:** every model of ours in numbers, at each level: triangles, MB, number of parts. The heaviest first: what nobody can see (inside closed things, threads of bolts, round edges too fine), what could be shared between two of a kind. The same picture at 2 m. Full brief from 1052c's findings.
- **1054i:** 1050a measured 33, 66 and 91 s for 1, 4 and 25 km²; the ground was half of it. Beside the work, the view shown as it grows. Full brief after 1052b.
- **1054k:** the numbers of 1054a's check as a limit in the automatic tests (counts, not clocks): a new function that makes the view, a click or a frame slower in the large place is red. Full brief after 1054a to c.
