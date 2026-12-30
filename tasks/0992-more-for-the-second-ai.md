# 0992 – 0998 – More for the second AI: beside real photos, sources, a stranger's films, speed, second readings

**Started by:** lead, 29 Dec 2026, 21:0x (owner: "we can run 3x or 4x as many tasks in ChatGPT today").
**How:** `AGENTS.md`, `tasks/SECOND-AI.md`. One chat does the parts of its prompt one after the other: finish one, push it, `git fetch`, start the next. Look first whether the part's file is on `main` already: then it is done. Stuck: write why, push, next.
**Almost all of this needs no test run on GitHub,** on purpose: its machines are short tonight. Findings go straight to `main` as one file each, `[skip ci]`; only 0994 and 0995 have branches.
**Push early and add as you go.** Plain words, short, worst first, proof with each finding.

| Task | What | Who · model |
| --- | --- | --- |
| 0992a – n | Pictures that wait for the owner, held beside real photos | second AI · GPT-6.3 Astra · Medium |
| 0993a – l | Sources and sizes for what is built next | second AI · GPT-6.3 Astra · Medium (f, g, l High) |
| 0994a – h | Tests that notice a wrong number, second lot (tests only) | **second AI builds** · GPT-6.3 Astra · Medium; the lead checks |
| 0995a – j | The guide, pressed button by button | **second AI builds** (guide text only) · GPT-6.2 Sol · Medium; the lead checks |
| 0996a – k | A stranger makes a film with the app | second AI · GPT-6.3 Astra · Medium |
| 0997a – f | Speed and memory with large models, measured | second AI · GPT-6.3 Astra · High |
| 0998a – e | What landed on 27 – 29 December, read once more | second AI · GPT-6.3 Astra · High |

---

# 0992 – Pictures that wait for the owner, held beside real photos (findings only)

**File:** `tasks/0992/<part>/REVIEW-2nd.md`, to `main`, `[skip ci]`.
**Why:** on 29 Dec his answer to three pages was "more details, and look at photos". What he would say is found before he looks: then the second round is done when he sees it.
**Where the pictures are:** in the branch the task's row in `TASKS.md` names, folder `tasks/<number>_page/<letter>/` or `tasks/<number>/img/` (`git ls-tree -r --name-only origin/<branch> tasks | grep <number>`). Clips: the private repository `Fresing-nl/fresing-render-clips`, when you can open it.

For every type on the page:
1. Find three to six photos of real ones that you can really open: makers' press pages, Wikimedia Commons, operators, dealers. **Links only; no picture, no name of a make in the repository's texts except as a link's title.**
2. Look at ours and at them, from far, from 5 m, from close by. Write the **ten largest differences**, the largest first: proportions first, then missing parts, then how parts are joined, then paint, dirt, small things. Each in one line one can build from: where, what is there, what should be there, a size where one is known, the link that shows it.
3. Say which of the ten one sees at the distance the page shows, and which only close by.
4. One verdict a type: **ready for him** / **ready after these three** / **another round**.
**Not:** code, triangles, tests. His taste is his: no "nicer", only "real ones have".

| Part | Tasks |
| --- | --- |
| **a** (first) | 0891c forklifts and warehouse trucks · 0891e port machines |
| **b** (first) | 0891f loaders and dumpers · 0891g building site, the rest |
| **c** (first) | 0908b excavators · 0908e attachments |
| **d** | 0884d, e, f trailers: under the bed, closed, flat and tippers |
| **e** | 0884g, h, i, n trailers: heavy, boats and cars, drawbar, wind turbines |
| **f** | 0836e2, e3 pickups and cars · 0887b2, d, i vans |
| **g** | 0887e, f, g vans that work and carry people · 0903b, c parts of cabs and vans |
| **h** | 0888c regional and articulated bus · 0888e inside a bus |
| **i** | 0892c, d boats: crew, fast, harbour, towing |
| **j** | 0892e, f boats: supply, coasters, barges, fishing, leisure · 0890e1 work ships |
| **k** | 0889b, d, e carriers, supports, straddling machines |
| **l** | 0894c, d, g, h special trucks · 0893c open and tipping bodies · 0897a cranes on trucks |
| **m** | 0905c1, c2 locomotives and wagons · 0907b track machines · 0904d, f turnouts, overhead line |
| **n** | 0825c lifting gear · 0860c, d, h fittings, workshop things, yards · 0639b, d workshops · 0818c trees · 0896a, b engines, axles |

# 0993 – Sources and sizes for what is built next (findings only)

**File:** `tasks/0993/<part>/REVIEW-2nd.md`, to `main`, `[skip ci]`.
**Why:** a builder loses its first hour looking for sizes. **Every number with its link, and marked: opened / from a search's extract / estimate.** No picture in the repository, no text copied; makes only as link titles. For each type a table: outer sizes, weights, radii, speeds; a list of parts one sees at 2, 5 and 30 m; which photo shows which side; what could not be found. At most four pages a part.

| Part | For | What |
| --- | --- | --- |
| **a** (first: its chat runs now) | 0900a, round 2 | how yards launch and dock ships of 100 – 350 m today: building dock with portal crane, long slipway, side launch, slipway across, on transporters onto a dock that sinks, ship lift with transfer field, rail bogies: sizes, slopes, number of blocks, winches, speeds, order of a launch minute by minute |
| **b** (first: its chat runs now) | 0905d2, round 2 | metro, metro for a round tunnel, low-floor tram, old tram: at least eight photos each that open (front, side, roof from above, bogie, inside, cab), and the fifteen largest differences from ours (`tasks/0905_page/d2/` on `claude/confident-fermat-21tvd9`) |
| **c** (first) | 0890c, round 2 | crane vessel, drilling and living platforms: ten photos each, the fifteen largest differences from ours (`tasks/0890_page/c/` on `claude/keen-cerf-d10wkl`) |
| **d** | 0890e3 | cutter dredger, backhoe dredger on legs, production ship: three sizes each |
| **e** | 0890i | inland ships and more cargo ships: the kinds of the list in `tasks/0890-…`, one real one each in full, and a table which ones differ enough to be worth making |
| **f** | 0629f | interchanges: the rules that give sizes (radii, tapers, merge lengths, grades, clear heights over road, rail, canal, deck thickness by span), Netherlands, Germany, United Kingdom; ten real interchanges with their measured sizes |
| **g** | 0862e, 0862d | water round hulls and wheels, measured: bow wave, wake angle, water sinking under a hull in a canal, thruster wash at a quay, spray of tyres by depth and speed; towing-tank and canal papers with the figures read out |
| **h** | 0891d | telehandlers (fixed, turning) and platforms that lift people (scissor, articulated, telescopic, on tracks, mast): three sizes each, reach charts as sums |
| **i** | 0641, 0642 | drydock and fabrication quay: sizes, what stands on them, crawler cranes used there, steel sections and their stands |
| **j** | 0904e, 0904f2 | level crossings (barriers, times, lamps, sounds), signals, platforms, buffer stops, fences: Netherlands and Germany, sizes and times |
| **k** | 0838d | boats of 9 – 30 m at 10 – 45 knots: trim, wake, spray, rooster tail: measured, with speeds |
| **l** | 0863d, f, h | free map data for the far land and for the Netherlands in detail: what each service gives, how fine, how large, how to ask it, **its licence read at the source and the exact line it asks for**; what may not be shipped or stored |

# 0994 – Tests that notice a wrong number, second lot (the second AI builds; tests only)

**Rules:** `tasks/0976-a-lot-for-the-second-ai.md`, section 0978, word for word (small breaks, hand sums, nothing in the app changed, a fault on `main` is reported and not mended); **at least 150 breaks a part**. New files `tests/test_notice_<area>*.py`.
**Two parts share one branch and one `[full run]`:** a + b `task/0994ab-notice`, c + d `task/0994cd-notice`, e + f `task/0994ef-notice`, g + h `task/0994gh-notice`. Report at the end of this file on your branch, "READY FOR THE LEAD:".

| Part | Area (`fresing_render/core/`) |
| --- | --- |
| **a Places** | `workshop*.py`, `roads.py`, `road_junctions.py`, `path_c2.py`, `terrain.py`, `area_*.py`, `car_park*.py`, `park_*.py`, `scatter*.py`, `plan.py`, `dxf*.py` |
| **b Rails, real places** | `rail_*.py`, `real_*.py`, `place*.py`, `mapdata.py`, `geo.py`, `geotiff.py`, `coast.py`, `sun.py` |
| **c Sea and ships** | `sea*.py`, `surf.py`, `shore.py`, `vessel_*.py`, `wake.py`, `ship_*.py`, `hull_read.py`, `draught.py` |
| **d Water and what floats** | `moving_water*.py`, `wading.py`, `water.py`, `float*.py`, `liquid*.py`, `coolant.py`, `underwater.py`, `weather*.py`, `air.py` |
| **e The model** | `import_*.py`, `bodies.py`, `hidden_inside.py`, `rule*.py`, `fasteners.py`, `part_*.py`, `parts_list.py`, `csv_out.py`, `same_way.py`, `clash*.py`, `measure.py`, `section.py` |
| **f Files, units, print** | `units*.py`, `settings_file.py`, `presets.py`, `compat*.py`, `locations.py`, `project_name.py`, `outputs.py`, `print_*.py` but not `print_files.py` |
| **g Picture and film** | `camera_*.py`, `shot_rules.py`, `estimate.py`, `render_*.py`, `callouts.py`, `anim_*.py`, `sequence.py`, `key*.py`, `thin_keys.py`, `video_file.py`, `step_times.py`, `web3d*.py` |
| **h Looks** | `colours.py`, `ral.py`, `cad_materials.py`, `material_*.py`, `look_*.py`, `finish*.py`, `condition.py`, `floor_wear.py`, `weld*.py`, `lamps.py`, `decal*.py`, `studio.py` |

# 0995 – The guide, pressed button by button (the second AI builds; guide text only)

**Branch:** one a chat, `task/0995-guide-<its letters>`. **Files:** only the named files in `docs/guide/`, and `tests/data/guide_questions.json` for new questions. **No app code, no pictures.**
1. Read each sentence as a beginner and do it in the real app (`docs/dev/testing.md`: how a script presses buttons under xvfb), or look the button, its place, its words and its default up in the code.
2. Wrong, old or missing: mended in the text, in the guide's own way of writing (`docs/guide/README.md`). **The app is wrong and the guide right:** not mended, a finding in the report with its steps.
3. A step a beginner cannot do because something is not said: add the sentence. Something said twice: once.
4. At least five questions a beginner would type for each file, that the guide's search now answers in its first three hits.
**A guide-only push needs no `[full run]`.** Push once, look that the short run is green, "READY FOR THE LEAD:". The report names each mended sentence in half a line.

| Part | Files in `docs/guide/` | Part | Files |
| --- | --- | --- | --- |
| **a** | `010-layout`, `015`, `040`, `050` | **f** | `090-motion/100` – `120`, `140` – `160` |
| **b** | `060-import`, `070-structure` | **g** | `100-scene/010` – `080` |
| **c** | `080-looks` | **h** | `100-scene/090` – `140` |
| **d** | `090-motion/000` – `060` | **i** | `100-scene/150` – `210` |
| **e** | `090-motion/062` – `090` | **j** | `110-animation/`, `120-queue`, `170`, `190` |

Not: `020`, `030`, `140`, `150` (0988), `130-lifting`, `160` (0982 changes them), `090-motion/130-milling` (0984).

# 0996 – A stranger makes a film with the app (findings only)

**File:** `tasks/0996/<part>/REVIEW-2nd.md`, to `main`, `[skip ci]`. The way of `tasks/0950/a` and `0977/a`: today's `main`, plain test files of `tests/data/` or ones you make on the way (thrown away afterwards), only what the guide and the screen say.
**Be the person in the row, not a tester:** they know their trade, not this app. Make what they need, from an empty project to the finished files.
**Write down:** every step with its time; where they would stop, guess wrong or press the wrong thing, and what the screen said there; what was wrong in the result; what they would have wanted and there is not. At the end **the five things that would help this person most**, each in one line with the file it belongs to.

| Part | Who, and what they need |
| --- | --- |
| **a** | An engineer at a maker of CNC mills: five axes set up from a STEP file, a short program milled with chips and coolant, one tool change; a film of 20 s, three stills |
| **b** | A lifting engineer: a transformer of 90 t from a trailer onto its foundation by one mobile crane; gear, plan, check, sheet as PDF, film |
| **c** | A maker of packing lines: a conveyor with 400 equal rollers and three stations that repeat; loops, camera along the line, parts list |
| **d** | A maker of hydraulic presses: cylinders, a closed linkage, a cut-away view, an assembly film and printed instructions |
| **e** | A salesman of machine tools: his machine in a hall with people, crane and other machines; brochure pictures in his house colours, all in one evening |
| **f** | A haulier: a machine of 60 t on the right trailer, lashed, over a road with a roundabout, with the overall sizes on the picture |
| **g** | A cable contractor: a ship lays a cable, it goes into the seabed, a look into the ground, waves of today's weather |
| **h** | A small firm without a video maker: one 3D page for the customer, a clip for e-mail, a clip for the phone, all from one project, with names hidden |
| **i** | A designer with revision B: everything was set up on revision A, forty parts renamed, ten new, five gone, two sub-assemblies moved; two people work in the project |
| **j** | A model maker: a scale model 1 : 50 with moving joints, printed on a plate of 220 mm |
| **k** | Somebody with an old laptop without a graphics card: 6,000 parts, three films over night, the power fails at two o'clock |

# 0997 – Speed and memory with large models, measured (findings only)

**File:** `tasks/0997/<part>/REVIEW-2nd.md`, to `main`, `[skip ci]`; your measuring scripts beside it when they are short.
Made-up scenes of **2,000, 10,000, 25,000 and 100,000 parts** (the makers: `tools/make_test_*.py`, `python3 tools/notes.py stress`), each number the middle of five, your machine named. **What grows faster than the model** is the finding; so is every single action over 0.2 s at 25,000 parts and every memory that is not given back. For the five worst: a profile, the function and line where the time goes, what would cure it, and how much a quick try in a throw-away copy gained.

| Part | What |
| --- | --- |
| **a** | open, save, save with backup, undo and redo of twenty kinds of change, close and open another |
| **b** | every panel's drawing with everything unfolded; a click in the view, search, the structure list, hover |
| **c** | joints: dragging, playing, Build with 10, 100, 500 joints; chains, hoses, cables beside many parts |
| **d** | import, second import from the cache, model update with 1 % and 30 % changed, groups, rules, looks |
| **e** | the queue: from pressing render to the first picture, between two pictures, after the last; the 3D page, mesh and PDF export |
| **f** | scenes: hall, yard, terrain with plants, road, sea, 1 to 200 vehicles, live ground, rain; what each adds to a picture's time beside 25,000 parts |

# 0998 – What landed on 27 – 29 December, read once more (findings only)

**File:** `tasks/0998/<part>/REVIEW-2nd.md`, to `main`, `[skip ci]`. As 0959 and 0970. **Look hardest at what two of them do to each other:** each was tested alone. The commits: `git log --grep <number>`, the versions: `tasks/TRAIN.md`.

| Part | Tasks |
| --- | --- |
| **a Lifting and cable** | 0926, 0930a, b, 0935, 0948, 0961, 0967, 0972, 0928, 0870d |
| **b Queue, files, server** | 0937, 0938, 0939, 0944, 0945, 0951, 0952, 0957, 0962, 0964, 0963 |
| **c Vehicles, trains, buses** | 0836g, 0883m, 0888b, 0890b, 0893a, 0894b, 0905b, 0929, 0931, 0936, 0974 |
| **d Print, model, examples** | 0949a, 0953, 0956, 0960, 0965, 0968, 0969, 0980 |
| **e Ground, sea, film** | 0842c, 0852m, 0859j, 0934, 0943, 0946, 0947, and 0920 once it is on `main` |

---

## Reports

### 0994g then 0994h · second AI · task/0994gh-notice

Based on main at `f9571ae0c`. Tests only. The brief assigns GPT-6.3 Astra · Medium.
This session identifies itself as GPT-6 Codex and does not expose the exact picker model
or effort. Medium looks appropriate for these short calculations.

| Core file | Breaks | Seen before | Seen after |
| --- | ---: | ---: | ---: |
| camera_path | 90 | 64 | 83 |
| estimate | 68 | 65 | 68 |
| render_pace | 17 | 13 | 17 |
| shot_rules | 44 | 19 | 39 |
| web3d_size | 37 | 11 | 37 |
| **g Picture and film** | **256** | **172** | **244** |
| colours | 58 | 41 | 58 |
| condition | 25 | 1 | 25 |
| decal_geometry | 32 | 24 | 30 |
| finish_layout | 17 | 8 | 17 |
| lamps | 33 | 24 | 33 |
| look_adjust | 29 | 22 | 29 |
| weld_symbols | 21 | 18 | 21 |
| **h Looks** | **215** | **138** | **213** |

Each break ran alone in a fresh process in a throwaway copy. Swapped + and −,
multiply and divide, min and max, or reversed a sign. Counted a failure in the
selected Python tests for that module, then ran the misses against the new tests.
The counts cover the core tests, excluding Blender sections. For g they include
the direct ramp check from camera_ride and the time checks from video_box_time_test
and clips_cameras_0698. They do not measure the whole suite.

- **g** added 17 tests in `test_notice_picture.py` (0.25 s). Examples include the
  midpoint of a path with unequal chords, overlapping ramps, portrait framing,
  quiet hours starting between whole hours and the fade across a texture seam.
  Of the 12 left, seven reverse the knot scale throughout or change the sign of
  a zero knot. Two mirror a projection whose spans and absolute reach stay the
  same. Three reorder the same eight corners.
- **h** added 13 tests in `test_notice_looks.py` (0.20 s). They check wear and
  dirt, colour perception, caption and label sizes, weld spacing, indicators
  and decals including a notched face. Of the two left, adding an axial
  component has no effect on the two perpendicular projections. Reversing
  all the outline offsets samples the same symmetric set.

Both files passed on Linux with four cores available. No app fault found in
these cases. The single shared
[full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52612461804)
passed on `45e7b83` (178 passed, 8 skipped). No queue or merge.

READY FOR THE LEAD: `task/0994gh-notice`

### 0994c and d – sea and ships, water and what floats

Built in order on `task/0994cd-notice` from `4cef50a85`. Only new tests. The brief names GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex without a more specific model or effort setting. Medium looks suitable for these hand checks.

| Part and core file | Breaks | Seen before | Seen with new tests |
| --- | ---: | ---: | ---: |
| c · sea | 80 | 62 | 80 |
| c · vessel_motion | 62 | 50 | 62 |
| c · wake | 51 | 39 | 51 |
| **c total** | **193** | **151** | **193** |
| d · weather | 40 | 35 | 36 |
| d · underwater | 36 | 27 | 36 |
| d · coolant | 31 | 15 | 30 |
| d · float_body | 50 | 26 | 50 |
| **d total** | **157** | **103** | **152** |

One arithmetic operator at a time in a fresh in-memory copy, keeping the grouping. Swapped + and −, changed × to +, division to multiplication and powers to multiplication. Before counts use selected core tests from test_sea, test_sea_spec, test_vessel_motion, test_vessel_motion_spec, test_wake, test_wake_independent, test_weather_core, test_weather_independent, test_underwater, test_coolant_core and test_float_body. Twelve wake changes already rejected a valid track while collecting the independent tests. Replayed all 96 misses against the new tests.

- `tests/test_notice_sea.py` catches 42 more, including the direction and energy of crossing waves, the phase at an offset hull and drift in a cross-current.
- `tests/test_notice_water.py` catches 49 more, including light through water, the first and last frames of mist and cutting, hose directions, inertia and turns about tilted axes.
- Five made no visible difference. In weather.py the hour angle shifted by 24 hours (215), the bearing by 360° (218), or the wrap by 360° before taking the remainder (230, 306). In coolant.py:352 the tip direction already has unit length, so multiplying by its length gives the same direction as dividing, within rounding.

On the four-core Linux machine the 12 sea tests took 0.21 s and the 11 water tests 0.25 s separately, 0.39 s together. Existing area files passed (168 for c, 87 for d). No fault found on unchanged code. One [GitHub full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52612245439) for both parts at `f61e90f5c` passed (178 green, 8 skipped, 82.2 minutes).

READY FOR THE LEAD: `task/0994cd-notice`

### 0994e + f – The model, files, units and print

On `task/0994ef-notice`, from `0256bb863`. One break at a time in a throwaway copy. Each row counts distinct edits. A failure or an exception counts as seen. The unchanged controls passed.

| Part and calculation | Breaks | Seen before | Seen after |
| --- | ---: | ---: | ---: |
| e – measure | 152 | 106 | 152 |
| e – section | 29 | 23 | 29 |
| e – parts list | 9 | 8 | 9 |
| **e total** | **190** | **137** | **190** |
| f – units | 142 | 90 | 142 |
| f – print plate | 32 | 0 | 32 |
| f – output formats | 9 | 8 | 9 |
| **f total** | **183** | **98** | **183** |

- **e** – Changed arithmetic signs, the default margin and mass precision. Used the core cases in test_measure, the size check in test_export_mesh, the placement check in test_section and the core parts-list cases. New checks include a skew gap of √3, a 330° arc misread as a circle, a scaled snap and a cut on a model away from zero.
- **f** – Changed conversion factors, operators, limits and warning paths. Used the core unit cases in test_units and test_units_0705, the lettering and logo case in test_print_model and the three Python rule and page-data checks in test_outputs_format. A closed plate could still have the wrong size. The new trench case checks both the outside dimensions and the volume remaining after the cut.
- These counts cover the selected checks. No break left unseen, no fault found on the unchanged code. No app edits. On a four-core Linux machine, test_notice_model.py passed 6 cases in 0.13 s and test_notice_files_units.py passed 35 in 0.28 s. The two local area runs passed 33 and 152 cases.
- Codex (GPT-6). The session did not expose a more specific model or effort setting. The brief's Medium estimate suited the work.
- One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52612252855) on `439466867` passed in 86.3 minutes. Only the running row went to main.

READY FOR THE LEAD: `task/0994ef-notice`

### 0994a and b – Places, rails and real places (second AI)

Branch `task/0994ab-notice`, from `6c40e26ef`. Tests only. The brief names GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex and does not expose the exact picker setting. Medium looks suitable for these hand checks.

Each break changed one operator (+ ↔ − or × ↔ ÷, single-line binary expressions in the ranges below) in a disposable copy loaded by a fresh Python process. The table counts a break once if any selected test failed. “Before” counts detections by the selected existing tests for that calculation. “After” adds the new tests, replaying missed breaks. No change to the app.

| Core file and lines | Breaks | Before | After |
| --- | ---: | ---: | ---: |
| `workshop.py` 1040–1043 | 17 | 8 | 17 |
| `roads.py` 1874–1877 | 5 | 3 | 3 |
| `road_junctions.py` 206 | 3 | 3 | 3 |
| `path_c2.py` 61–62, 76 | 6 | 6 | 6 |
| `terrain.py` 120–121 | 7 | 6 | 7 |
| `area_pieces.py` 147–149, 174, 186–188 | 19 | 15 | 19 |
| `car_parks.py` 236–238 | 8 | 0 | 8 |
| `park_ways.py` 40–44 | 12 | 12 | 12 |
| `scatter_cells.py` 73–81 | 7 | 7 | 7 |
| `plan.py` 117–135, 141–142 | 23 | 15 | 23 |
| `dxf_read.py` 197–210, 235–240 | 55 | 47 | 55 |
| **0994a** | **162** | **122** | **160** |
| `rail_types.py` 370–382 | 21 | 12 | 21 |
| `rail_points.py` 96–100, 106–109, 117 | 21 | 11 | 21 |
| `rail_drive.py` 255–267 | 21 | 7 | 21 |
| `real_shapes.py` 540–546 | 12 | 6 | 12 |
| `real_place.py` 140–142, 150–151 | 21 | 12 | 21 |
| `place.py` 34–45 | 5 | 4 | 4 |
| `mapdata.py` 253, 747 | 3 | 0 | 3 |
| `geo.py` 110–119, 128–131, 139, 142–143, 149–165 | 56 | 51 | 55 |
| `geotiff.py` 166 | 2 | 2 | 2 |
| `coast.py` 163–178, 194–195, 211–224 | 25 | 20 | 25 |
| `sun.py` 236–244, 340–341 | 16 | 16 | 16 |
| **0994b** | **203** | **141** | **201** |

- **a** – `tests/test_notice_places.py` checks wall and parking clearances, road helpers, bank heights, turned outlines, a parking turn, trees fading with distance, plan turns and DXF geometry. All eight parking clearance changes escaped the old checks. The new test puts one point 1 m off a sloping side and another 5 m beyond a corner.
- **b** – `tests/test_notice_rails_real.py` checks cant, turnout geometry and speed, braking and pull, house bounds, map margins and size warnings, area and beach levels. A 500 t train at 20 m/s with 2,000 kW has 100 kN available before the pull setting. The test subtracts the resistances and checks acceleration.
- **Four left** – `roads.py:1877` divides by either of two signs instead of multiplying (±1 gives the same offset). In `place.py:45` adding or subtracting 180 differs by a full turn before wrapping. In `geo.py:139` changing the latitude origin only shifts both northings by the same amount, which cancels in the height. No visible difference found. No failing hand check on the unchanged app.
- **Linux, 4 cores** – 11 + 12 new tests passed together in 0.68 s. Existing files passed (1,357 cases for a, 680 for b, plus the placement arithmetic check). Of the 680, 24 needed a local socket blocked in the sandbox. All 44 in `test_place_store.py` passed on rerun with loopback available.
- **GitHub** – one shared full run requested. The cloud environment permits Git over HTTPS for selected repositories and blocks the Actions API. The verdict still needs checking by the lead. No queue or merge.

READY FOR THE LEAD: `task/0994ab-notice`

### 0995c – e · Guide controls and search · 29 December 2026

Branch `task/0995-guide-cde`. Codex (GPT-6). The exact picker label and effort are unavailable in this session.
The work was guide text and search questions. I checked the controls against the app's panel, operator and setting
definitions. A Windows click-through remains open, including a physical controller and how the motions look in playback.

**0995c · Looks**

- **Material groups:** named the Assets window and its Materials tab.
- **Older projects:** gave the Fresing menu path for bringing in new looks and the preview before applying them.
- **Assets:** corrected Source, Show, On this PC, Add my own and Download and use. Explained the local and online buttons.
- **Assets:** kept the source, licence and travel details and removed an unmeasured speed claim.
- **Material picker:** described the first click as a preview and gave the one-second window for the second click.
- **Adjust:** named the Use for button by the words visible in the window.
- **Paint faces:** gave the panel path and said that Only this copy applies to Other group and Whole part.
- **X-ray:** added the default Strength.
- **Slice:** gave the panel path, default Plane and the names Line spacing and Box size.

**0995d · Joints, mechanisms, hoses and cables**

- **Joints:** added the Joints panel step and put Leave 5 mm beside the Find the limits step it affects.
- **More kinds:** used Pitch (mm) for a screw joint.
- **Couplings:** located Follows a joint, said to check its Joint field and choose By a ratio, and pointed rolling wheels to the ratio table.
- **Cylinders:** used Set-up: parts and pins, Ends again for ball ends and Build & play for the film.
- **Platforms:** named Its front looks along and Its cylinders. Explained the unticked rows and which moves need six cylinders.
- **Mechanisms:** named Set-up: links and pins.
- **Closed rings:** explained how to pick a rod when several are offered and named Build & play.
- **Swashplates:** used The helicopter's front looks along.
- **Way covers:** added the first-cover shortcut when there is no slide joint and the actual Sections and Make it labels.
- **Hoses:** gave the first step for drawing a missing hose. Put the running-rope link at the Add cable choice.
- **Cables:** removed the unfinished version reference from the rough-centreline instructions. Named the Run motor shortcut, joint, speed, duration and Build & play. Made the shared-sheave and minimum-bend instructions easier to find.

**0995e · Load swing, drives and poses**

- **Load swings:** said how Calm or Lively reveals Hangs from on a hoist joint.
- **Drums:** made the starting amount and the What turns control easier to find.
- **Tracks:** put the pulley warning at Add track and removed the unrelated motor timing sentence there.
- **Drive paths:** located Add to animation, the Drive step and Build & play. Explained how to change the drive's duration.
- **Vehicles:** said how to identify a proposed wheel in the model.
- **Drive it yourself:** located the playback controls, named the five-second undo and explained when the take removal button works.
- **Live ground:** placed Smooth again before the film build and removed the repeated warning.
- **Track sets:** showed where to add another machine.
- **Controllers:** named XInput and explained what happens if a controller disconnects.
- **Into the sea:** gave the wetness and drying defaults and named Build & play.
- **Look into the ground:** explained how to change the opening and bring back the depth-line row.
- **Test drive:** named the default ground and when the save prompt appears.
- **Heavy transporters:** located the placement button and explained the cursor and train defaults.
- **Trailers:** put Add to animation before Build & play.
- **Poses:** gave the Save pose steps, located Use and Update pose, and linked Exploded views.

**Checks**

- Added 7 Looks questions, 55 questions for the 11 files in part d and 75 questions for the 15 files in part e.
  Seven of the 137 questions missed their section in the first three results on the starting revision. All 137
  reach their intended section after the edits.
- The guide built locally. 55 local checks passed, including existing questions, Python and JavaScript search
  parity, and a guide with twenty more sections. The local headless browser check has a Chromium startup issue.
- One GitHub `[full run]` requested by the owner. The Tests run is on the task branch.
