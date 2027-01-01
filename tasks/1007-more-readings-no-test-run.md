# 1007 – More for the second AI to read, watch and try (findings only, no test run on GitHub)

**Started by:** lead, 29 Dec 2026, 23:5x. **How:** `AGENTS.md`, `tasks/SECOND-AI.md`. One file each to `main`, `[skip ci]`, as soon as it has something, and again as it grows: `tasks/1007/<part>/REVIEW-2nd.md` (e: beside each clip). Worst first, each with the steps to repeat it, file and line, what it costs the user, a fix row. No code. Leave out what a report already names as open.

| Part | What | Who · model |
| --- | --- | --- |
| **a** | Seven finished ones that nobody read after they were mended | second AI · GPT-6.3 Astra · High |
| **b** | The model that moves, from the app to the printer's plate (needed by 2 January) | second AI · GPT-6.3 Astra · High |
| **c** | A customer's project: what stays behind, what goes out | second AI · GPT-6.3 Astra · High |
| **d** | The full test run: what costs most and finds least | second AI · GPT-6.3 Astra · High |
| **e** | Five clips before he looks | second AI · GPT-6.3 Astra · Medium |

# 1007a – Seven finished ones

0858e (lifts from a ship's deck: checks and plan) `claude/stoic-turing-ym5rks` · 0862c (foam and spray) `claude/peaceful-keller-y7jjsh` · 0890d (cargo ships) `claude/upbeat-darwin-3dnu2z` · 0838c (thruster wash) `claude/optimistic-dirac-nyyi2f` · 0891b (forklift, telehandler) `claude/blissful-goodall-75q6rt` · 0949b (driving into the sea) `claude/ecstatic-meitner-fzll8g` · 0825b (what connects lifting gear) `claude/bold-pasteur-xwoeet`.
0976b – i read some of them **before** their last mending; here is what stands on the branch now. **0858e first and hardest:** a number that reads green and is not. Work the sums out yourself from the source the code names: the ship's heel under the load, the load's own swing, the crane's derating in waves, the weight that hangs. Then the water ones on one scene together (foam, wash, wake, wet band: what draws over what, seconds a picture). Then all seven merged with 0884m, 0893d, 0629e, 0925 and 0905d1, in the train's order, in a throw-away copy: what fits in git and not in sense. Say which one should wait, if any.

# 1007b – The model that moves, from the app to the printer's plate

With the app's own plain examples only (`tasks/0949-examples-are-plain-things.md`); no machine that looks like a real one, none described in the findings.
**The person:** has one week, one printer (bed about 340 × 320 mm, one nozzle of 0.4 mm, two colours at a time), wants a model 200 – 300 mm long on a table in front of a customer. It has to **move**: frames that tilt about their middle, a turning upper part, a slide with travel, wheels, a chain that goes round. It is handled fifty times and must not break.
Go the whole way by the guide alone, at three scales: choose what is printed, thicken, joints and their gap, pins, plates, colours, the files. Then **take the files apart as a printer would:** a slicer without a window when one can be fetched, else by layers with your own reader: walls thinner than two lines, gaps that close, pins that carry on 1 mm², bridges, supports inside a joint that nobody can get out, a first layer that does not hold, warping of long thin parts, time and grams.
**Play the joints on the printed shapes, not on the drawing:** every joint through its whole travel at the printed gap ± 0.15 mm: does it hold, does it fall out, does it touch.
**Wanted:** what goes wrong today and how to get round it **in one or two sentences**; which joints are better bought (steel pin, screw, magnet) and with what size of hole; the settings to print with; an order of the week with two spare days; the ten best fixes for the app.

# 1007c – A customer's project: what stays behind, what goes out

The owner makes films for companies that hand him confidential machines. He has to be able to say what happens with them.
1. **What stays on the PC** when the project is finished and its folder deleted: import cache, backups, recovery files, thumbnails, render queue and stamps, film notes, logs, usage counts, "last opened", names in Settings, presets, own materials and parts, print folders, temp files, crash files, Blender's own. For each: where, what is in it (names? shapes? pictures?), who deletes it and when. Make a project with invented names nobody else has, use every function once, delete it, and **search the whole disk for the names**.
2. **What lies in what he hands out:** film (metadata), picture, 3D page, STL, PDF, printed instructions, Send a report, project sent to a colleague: names of parts, of the user, of folders, of the PC, the software's version. With "Hide part names" on and off.
3. **What goes over the network:** every place in the code, against the table in `docs/COMPANY-USE.md`: what is missing there, what is there and wrong. The levels no AI / text only / text and pictures: try to get a name or a picture past the level.
4. **On the render server:** what is left after a job, and after a job that was stopped.
**Wanted:** the findings; a button's worth of a list "delete this customer from this PC": what it would have to delete; and half a page in plain words the owner can give a customer, with only what you proved.

# 1007d – The full test run: what costs most and finds least

A full run is about 180 jobs and 1,450 machine minutes; tonight it takes 80 minutes instead of 11 because GitHub gives too few machines at once. Every finished task waits for it.
Read `docs/dev/github-runs.md`, `tools/ci_layout.py`, `ci_layout_times.json`, `ci_times.json`, `python3 tools/notes.py --area ci`, 1004's report. Then measure on your machine:
1. **Set-up against work:** how many of the minutes are checking out, installing, starting Blender; which jobs could share it.
2. **The fifty dearest tests:** what each looks at; which parts of the app it runs; whether a cheaper one already sees the same. **Prove it with breaks:** put ten small faults into the code each of them guards, one at a time, and see who else notices. A test that nobody can replace stays, however dear.
3. Tests that build the same model again and again; tests that wait for a time instead of for the thing; pictures larger than needed; loops over a hundred where ten kinds say the same.
4. Which jobs a task's run could leave to the train without a fault slipping through (what did the last 60 red runs find, and in which job).
**Wanted:** a table, largest saving first: what, minutes saved, what is lost (with the proof), files, size. An order to do it in. No test is taken out by you.

# 1007e – Five clips before he looks

By `tasks/CLIP-REVIEW.md`. Private repository `Fresing-nl/fresing-render-clips`, in this order: **0890f** (a ship sinks and takes a load; he looks at it next) · **0847d** (road, bumps, ruts) · **0894d** (fire and rescue trucks) · **0894e** · **0894f** (what moves on the special trucks). The briefs: their rows in `TASKS.md`. One `NNNN/CLIP-2nd.md` beside each clip, pushed as soon as it is done. Start each with the four lines Meant to reach · Reached · Not part of it · Next, so that he can use them.

# 1007l – The generated world, all of it together (30 Dec, night)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · findings only, no code, no test run on GitHub · **File:** `tasks/1007/l/REVIEW-2nd.md`, `[skip ci]`, early and as it grows
**Why:** ten branches change how a real place is made. 1020f puts them together and 1021b sets an AI on it; what does not fit is cheaper to find now.
In a detached copy of `main`, in this order: 0863c `claude/exciting-shannon-ssw60e`, 0863d `claude/nice-bardeen-0jhuyl`, 0906c `claude/funny-archimedes-0xgkwd`, 0850b `claude/dazzling-tesla-0xmrza`, 1025 `task/1025-nothing-is-lost`, 1020j `task/1020j-first-mends`, 0863f `claude/nice-bell-ukoud4`, 1015a `claude/wizardly-hamilton-edl371`, 0906b `claude/happy-carson-hpsg2t`, 1021a `claude/compassionate-albattani-bcmlvt`, 1020a – d (`task/1020a-world-check`, `task/1020b-along-the-street`, `task/1020c-the-land-between`, `task/1020d-every-country-its-own`).
1. **Each clash:** file and line, what to keep, what the result must do. The train merges in this order.
2. **The six places of 1020p** and two new ones (a harbour with rails, a village in the hills) made with everything on: 1020a's world check before and after, its rows looked at one by one. What two parts draw twice, what each thinks the other draws.
3. **Edits:** move a house, change a street, paint, take a garden away, an AI run by 1021a on top; Again, larger, moved, Undo, save and open. 1025's record and 1021a's layer: do both know the same change, and who wins?
4. Names, numbers, heights and units: the same thing in all of them?
5. Time and memory of 1 and 4 km², part by part; what is worked out twice.
6. **At eye height beside photos** of the same places (links): the thirty things that give it away, in order, with file and line, and whose task it is (1018, 1020e, h, i, 1015, 1028, or new).
Fix rows: title, files, size. "READY FOR THE LEAD: 1007l".

# 1007h – k – Four more (30 Dec, evening)

**Who:** second AI · GPT-6.3 Astra · High · findings only, no code, no branch, no test run on GitHub · one file each, to `main` with `[skip ci]` early and again. Rules: `tasks/SECOND-AI.md`, "Large reviews". Work in a detached copy; merge the branches there; a clash is told with what each side wants and what the merged line should be. Every finding with the shortest way to repeat it.

- **h – The link for the user's own AI app, read like somebody who wants in** (`tasks/1007/h/REVIEW-2nd.md`): 0781, `claude/ecstatic-heisenberg-k2b3c2`, before it lands. A local server that another program talks to: who can reach it (other users of the PC, a web page in the browser, the office network), the one-time code (guessing, replay, how long, where it is written), what each level (No AI, Text only, Text and pictures) really lets out, also by error texts, file names, logs, pictures and names of parts; a customer's model set to No AI, opened, copied, saved under another name, appended, undone; what an AI app can make the app do, delete or overwrite; a hostile project file whose part names are orders; two windows; the link left open. Each tried where it can be.
- **i – A street of the new houses, all of it together** (`tasks/1007/i/REVIEW-2nd.md`): 1018a, b, c, i and 1015c, d, e, f (branches in `TASKS.md`). Do they merge; do their words, frames, levels and numbers agree; does 1018i's list draw in 1018c; does 1015e find 1015c's sheds and 1015f's fences. Then three streets of 40 houses with their gardens, Dutch, British, Italian: seen at eye height beside 20 photos of such streets. **The thirty things that give it away, in order,** with file and who mends it (1018j – n, 1018e, 1020e, new).
- **j – A truck with everything new in it** (`tasks/1007/j/REVIEW-2nd.md`): 1017a, 0896a, 0896b, 0903b (branches in `TASKS.md`), and 1019p's file. Do they merge; which of 1019p's faults are gone, which are new; 1023a's checker on 60 trucks by chance at Full; triangles and time at each level; what 1019a, 1017b, c and d must know before they start: a list for each.
- **k – The sea, all of it together** (`tasks/1007/k/REVIEW-2nd.md`): 0838d round 2, 0862e, 0890f round 2, 0864a on `main`, with 1026p's file. Do they merge; one bow wave, one foam, one wet band where a ship sails, sinks, stands in a harbour and passes from one to the other; the order of the modifiers; Play, Build again, undo, open again, render; what 1026a must know before it starts.
