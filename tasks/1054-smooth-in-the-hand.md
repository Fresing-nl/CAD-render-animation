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
| **1054d** | What his PC shows: a picture costs twice what it should | **now** (his Stress report of 2 January is in) | `task/1054d-from-his-pc` |
| **1054e** | Start, open, first click, save | **now** | `task/1054e-start-and-open` |
| **1054f** | Pictures and films render quicker | now | `task/1054f-quicker-render` |
| **1054g** | Playing, scrubbing and Build in a real place | now | `task/1054g-quick-play` |
| **1054h** | Lighter models: every truck, house, plant and machine | **now** | `task/1054h-lighter-models` |
| **1054i** | No white screen after Make, and a town in a fifth of the time | **now, before the others** | `task/1054i-quicker-make` |
| **1054m** | Blender 5.3 with DLSS: a trial on his PC | now | `task/1054m-blender-53-trial` |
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

## 1054d – What his PC shows, worst first

**His Stress report, 2 January 21:40, 0.2.759, his PC** (11,229 objects, 4.14 million triangles; driver 621.47; OpenGL; 33 good, 1 failed), against 0.2.403 of 7 December:

| What | His PC | Read |
| --- | --- | --- |
| Turning the plain view | **32.4 pictures a second**, 30.8 ms, slowest tenth 36 ms (27.3 in December) | in a window of 1,134 × 893 dots; his own view has 5.5 times as many |
| **The same with the overlays off** | **62.3 pictures a second** | **half of each picture is the overlays.** 0415 expected under 1 ms for them on a card: wrong |
| A still picture drawn again | 25.9 ms | |
| Hide 300 parts · Show 300 parts | 154 ms, then 461 ms at rest · **618 ms** | Show is never quick |
| A click on a big group | 4 ms ours, 39 ms Blender's update, 33 ms drawing, 27 ms undo | |
| Show a row's parts | 65 to 125 ms at the click | |
| Take hold of the machine on the ground | **1.74 s** | |
| Playing, no drawing counted | 14.2 ms a frame | |
| One joint dragged | 15.9 ms a step, 9.4 with the hidden parts switched off | |
| Live preview, first picture | 5.0 s | |
| Model update · import from STEP | 41 s · 39 s | 12 to 17 % quicker than in December |
| Memory with this model | 1.4 to 3.5 GB, 5.4 in a render | so the 26 GB come from the place, not from a big model: 1052c, 1054i |
| **Failed:** `stress.sea` | 145 s, "the moving sea updates parts of the model at every frame: BONNET GV-100 …" | the check, or a real fault since 0397? |

Do, in this order:
1. **The overlays.** Switch each one off by itself (outline of the selection, grid and axes, origins, relationship lines, extras, text, statistics, handles) and our own drawing functions as well: which one costs the 15 ms, and does it grow with the objects or with the dots? It cannot be seen without a card: **make it a check of ten minutes at most that he runs**, with 1054a's recorder when it is there, at 1,134 × 893 and at the size of his view. Until it is known, guess nothing; what the app never needs in its own view is switched off, and the grid, the arrows and the joint marks stay as they look.
2. **Show as quick as Hide:** the eyes first, the rest when the mouse rests.
3. **Take hold in under 0.2 s:** what is made in the 1.74 s, and can it be made before, in a quiet moment?
4. **The sea:** the cause, with a test that failed before. If the check is wrong, mend the check.
5. Live preview's first 5 s: what is our share?

**Done when:** each point before and after on the web machine, with the check for his PC ready and its steps written down · green full run.

## 1054e – Start, open, first click, save

Starts from `main`; merge `origin/task/1050e-measured` in first (its work on the start and on old farms is not on `main` yet; it does not queue alone any more: this part brings it in, say so in the `--also` list).

1. **Start.** 1050e: 2,164 of our modules are loaded at every start, also without a place, a truck or a boat; 5 to 10 s on the web machine. Load a catalogue when it is first asked for. Saved names, menus, search, tour and PC check must not notice: list who asks for what. **Aim: half the time**, measured from the click on the icon to the first click that answers, in the real app.
2. **Open a place in pieces:** the view first, near things before far ones, the rest while one looks; a bar says what is missing. The farm of 1050e and 1054b's place. **Aim: something to see in 3 s, half the time to all of it.** A picture or a film waits until all is there.
3. **The first click** is ready when the picture is.
4. **Save:** the window does not stand still for more than 0.5 s, whatever the size; half a file never takes the place of a good one (1006e). Backups the same.
5. Close and quit: no more than 2 s.

**Done when:** the table before and after for an empty project, the 25,000-part ship, the farm and the place · every project of the compat set opens the same · someone who did not build it opens, clicks at once, undoes, saves and closes in every order he can think of.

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

## 1054i – No white screen after Make, and a town in a fifth of the time

**What he saw on 2 January, 0.2.759, on his PC:** a town in flat land, 2 × 2 km, Street things "Many", Land in detail and Gardens on, land to the horizon on. **Make took about 600 s. Then the window went white ("Not responding") for more than 7 minutes and did not come back while he watched.** The line at the bottom already said "The place is made: 4,396 buildings · 286 streets · 22 crossings · 36 waters · 18 bridges · 4 quays · 688 gardens · 2,627 trees", and the far land said "made". The processor stood at 4 % all that time: **one of 24 threads, the main one.** Memory 25.2 to 25.7 GB, the PC at 91 %. 1050a had measured 66 s for 4 km², but of an airfield with hardly a house.

1. **Make his case** from an invented map: a town of 4,400 houses in rows and detached, 280 streets, 36 waters, 2 × 2 km, flat, the same choices, with a window (the real app, not only `bpy`). No real place goes into the repository.
2. **The white screen first.** What runs on the main thread after "The place is made"? To look at first, none of it proved: the undo step (`ops_panels.undo_step("Make the real place")` packs the whole project), a second one after the far land, the first drawing of everything at once, the update of the whole scene, the backup that waits until Make is over, the boxes and the tree for the first click. Measure each with its seconds and MB. **Aim: never more than 1 s without an answer, whatever the size;** what is long is cut in pieces with a bar that says what it does.
   Ctrl+Z after Make must still work. If the undo step of a large place is the cause: say what an undo could keep instead (the map and the choices, not every shape), and what he loses.
3. **Then the 600 s.** Where are they, step by step? "Laying the crossings" stood at 112 s with a fifth done. What is done for every pair of things is done by neighbours only; what does not hang together runs on all cores (he has 12, and one is used); the same house is made once. **Aim: this town in 120 s on his PC, 1 km² in 30 s,** and the place is there to look at, rough, after 20 s and fills in.
4. **Memory:** 25 GB for a place. Which share is the ground (a point every metre: 4 million), the houses, the gardens, the undo, what Make forgot to let go? Aim 6 GB. Borders: 1052c looks at memory of what stands there, 1054b at what the view shows; read both pages, take what belongs to Make.
5. **Say it before:** the line in step 1 tells time and memory for *these* choices on *this* PC, learned from the last Make, and offers "without street things and gardens: about …". Not enough memory: say so before, not after ten minutes.
6. **Borders:** 1052b changes `make_place.py` for the shape at the same time. Small commits, and take its branch in before the last run.

**Done when:** the case before and after, per step, with the machine named · nothing over 1 s without an answer · the place the same as before (shapes compared) · Cancel at every step leaves nothing behind · a row in the PC check (Stress) so that he can compare on his PC.

## 1054m – Blender 5.3 with DLSS: a trial on his PC

**Where we stand:** 0417 (30 Nov) tried 5.3.0: 99 % of the tests passed at once, nine small lines to change, projects open both ways, the processor about 4 % quicker. Advice then: stay on 5.2 LTS (supported to July 2028), move with the next LTS 5.5, about November 2027, or with 5.4 (about May 2027) when he wants DLSS earlier (0443). 0442 mended the one real fault. **New since:** he works on a 4K screen and the view is not smooth. DLSS draws fewer dots and makes the picture up to size, in the rendered view only, not in the final picture.

Findings and a trial, nothing for `main`:
1. Our tests on 5.3.1 as 0417 did, for the app of today: what is new that breaks?
2. **A trial kit for him:** the app on 5.3.1 in a folder of its own, beside his app, with its own settings; taken away by deleting the folder. Made from our branch, checked on GitHub's Windows machine.
3. **One button in it, 5 minutes:** the same made place at 4K in 5.2.3 and 5.3.1: turning, moving, standing; today's noise removal, DLSS at each of its levels, OpenGL and Vulkan in the plain view: pictures a second, time until clean, memory of the card, and a picture of each for the eye (thin wires, rails, small text, a hose).
4. What a move costs: the days, the risk (Vulkan and our 87 drawing handlers, the menus we copied, first clicks), and moving again for 5.4 and 5.5.
5. **One page with a choice for him:** move now, with 5.4, or stay; his numbers beside it. Nothing moves without his yes.

**Done when:** the kit runs on GitHub's Windows machine and its page tells him in six steps what to do · end with "WAITING FOR YOU:" and the steps.

## 1054h – Lighter models: every truck, house, plant and machine

**From 1052c's report:** a long-distance truck at Full has 710,229 faces; 656,710 of them are 46 close-up shapes. At Light it has 7,319. 74 of its 82 MB are the near level. (His 6 GB came from eight helper programs that built it at once; 1052c uses one now.)

1. **A table of everything we make,** by one tool that stays: every vehicle, machine, boat, train, house, plant, prop, person, crane at each level: triangles, MB, shapes, parts, time to make. The heaviest fifty first.
2. **For each of these: what nobody can see.** Inside of closed things, threads, bolts under paint, round edges finer than a dot at 2 m, backs of plates, text as shape, seats behind dark glass. Take it out or make it once and share it: left and right wheel, every nut, every lamp, the same cab on two trucks.
3. **The picture decides.** At 2 m, 5 m and 20 m, 4K, old and new beside each other; somebody who did not build it says which is the lighter one. Told apart at 2 m: not good.
4. **A budget for each kind and level,** written once in `docs/dev/`, with a test that a new model stands or falls by. Today's good ones set it; nobody is made worse to fit.
5. A level for the view that 1054b can use where there is none.

**Aim:** the fifty heaviest at half the triangles and half the memory, the picture the same. Joints, points, looks, decals, doors and saved projects stay as they are.
**Borders:** shapes only (`core/vehicles/`, `core/` of each kind, `lifting_model/`); the view's choice is 1054b's. Cabs: 1017's and 1041d's branches change them now, leave those files out and say so.

## 1054k – later

- **1054k:** the numbers of 1054a's check as a limit in the automatic tests (counts, not clocks): a new function that makes the view, a click or a frame slower in the large place is red. Full brief after 1054a to c.
