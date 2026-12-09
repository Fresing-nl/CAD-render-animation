# 0577 – Study: more examples to render (web page + pitch) – a pick page by Tuesday 08:00

**Who:** worker · **Status:** done – findings (8 Dec 2026) · **Branch:** your own (`task/0577-study-render-examples` or the
session's) · **Findings only** (`[skip ci]`; push the report, the page and the TASKS.md row to `main`)
**Started by:** lead, 7 Dec 2026 23:5x (owner 23:34: "And come with more examples to render"; box 23:4x: **a pick page
by the morning**, he ticks them, the picked ones join the render kit (0574) by the afternoon; render Tuesday night;
"yes, push") · **Model:** Opus · effort High
**Area:** `tasks/0577-…md`, `tasks/0577/` (scripts, draft pictures), `tasks/0577_page/` (the pick page). Nothing else.

## Why

The web page shows three models (Thor, the brick press, the IEA 15 MW turbine) and the CNC hero video. Since 17 Nov the
app learned much more (lifting plans with built-in cranes, the gear set, exploded views that play, the fine sea and
ocean types, weather presets, hoses / cables / drag chains, 4- / 5-axis milling with chips and coolant, Client view,
the 3D page, the units, the Learning hub's samples …). The owner wants **more examples to render** – for the page and
for his **Dockwize pitch on Wednesday 9 Dec** (table stand, Fresing Showcase on a laptop). He renders on **Tuesday
night** on his RTX 3090 through the site render kit (`site/render_kit/`, task 0574 owns it).

## Deadline (hard)

**The pick page on `main` and, if you can, published as a private claude.ai artifact by Tuesday 8 Dec 08:00**
(Amsterdam). He picks in the morning; 0574 adds the picks to the kit before 18:00. A late page = no new examples this
week.

## The work

1. **~12 proposed scenes**, each a still and / or a short clip, that **show what the app does** and look very good with
   no set-up. Only **public, licence-clean or invented models** – what the repository already has: the kit's models
   (Thor, brick press, IEA 15 MW offshore + **onshore**, Mekanika EVO CNC router, OpenArm, FarmBot – credits in
   `site/render_kit/models.ini`), the invented test models of `tools/make_test_*.py` (5-axis / 4-axis / gantry / ATC
   mills, crane, linkage, cylinders, flex / hoses, lay line `make_test_lay.py`), `tools/make_lifting_cranes.py`'s
   built-in cranes, the Learning hub's sample projects, study 0465's invented ship generator (25k / 100k – a hull with
   generic blocks; check its look first). Ideas to weigh (not a list to copy): a lift plan with a built-in crane lifting
   a machine; Thor or the press **taking itself apart** (exploded view that plays, 0480f / 0480i); a 5-axis mill cutting
   with chips + coolant; the onshore turbine at sunset; the offshore turbine in a storm (weather preset); the EVO router
   in the CNC hall; hoses / a drag chain following a moving axis; the gear set with slings round a part; the 3D page on a
   phone (a screenshot scene); before / after of painted / bare / partly painted import.
2. **Per scene, a row in the report's table:** what it shows (functions, in sales words), model + licence + credit, the
   kit's `[section]` sketch (look, surroundings, weather, views, video kind, pose / take_apart), **a draft picture**
   made with the real app on this machine (bpy, EEVEE or Cycles CPU draft, 1280 px – small, but true to the framing),
   the expected time on the RTX 3090 (from the kit's own timing rules), risks (a model that does not move yet, a look
   that needs work, licence notes). Mark **★ your recommended ~6** (the best story for a pitch: offshore / heavy
   machinery first – the owner's industry).
3. **Can the kit make it on 0.2.403?** (He keeps that version until Wednesday.) Say per scene: yes / needs a kit
   script change (0574 can do it) / needs an app change (→ not this week, say so).
4. **The pick page** (`tasks/0577_page/index.html` + `img/`): one card per scene with its draft picture (click to zoom),
   a plain explanation, a tick (★ ones ticked), a free note field, a **Copy line**
   `0577 picks: <ids> · note: …`. Light page (`:root{color-scheme:light}`), works at 390 px. Check it headless (Playwright
   + Chrome) – the Copy line, every picture loads. **Publish it as a private claude.ai artifact if your session can**
   (then put the link at the top of the report), else the lead publishes it.

## Rules

- **Never the Fresing 400** or a look-alike / its size class; **never the private cable-lay demo** (that is 0576);
  never a company or client name; brands of real makers not in pictures.
- Nothing in the app or the kit changes here – the build is 0574's step 4.

## Done when

- [x] ~12 scenes in the report's table, ★ ~6, draft pictures made with the real app
- [x] the pick page on `main` (+ private artifact if possible) **by Tue 8 Dec 08:00**
- [x] TASKS.md row "done – findings (pick page …)"

## Running beside it (7 Dec 23:5x)

- **0574** owns `site/render_kit/` and adds your picks (you write no kit files). **0575** (CNC web page), **0576**
  (private ship set) – nothing shared. You run no CI (`[skip ci]`).

## Report (filled in by the chat that did the task)

**Pick page:** https://claude.ai/artifact/FWvGueLziZJDU9c14uxeEd (private claude.ai artifact) · the same page on `main`: `tasks/0577_page/index.html`.

**In short.** 15 scenes on the pick page, every one with a draft made tonight with the real app of **v0.2.403** (Blender
5.2.3 as a Python module, Cycles on the processor, 1280 x 720, 48 samples, 4-core web machine, no graphics card).
**★ six for the pitch:** `lift-quay`, `ship-crane`, `storm-turbine`, `sunset-turbine`, `mill-4axis`, `press-apart` –
together **about 85 min** on the RTX 3090 (estimate, the kit's own rules), so they fit beside 0574's page set
(~3.3 h) in the night's 6 h. **No scene needs an app change.** Every scene but the phone needs **a small kit-script
change** (0574): the kit on 0.2.403 cannot build a Learning-hub set, the public demo, an exploded view, an ocean type
or the newer weather presets. The phone picture is made by a worker from the site's 3D page, no RTX needed.

### The scenes

Times: the kit's rules (`make_site_pictures.py` `estimate_parts`: 0.02 s per Mpixel per sample on an RTX 3090 – an
assumption it corrects after its first picture). A final still at 2560 x 1440 = 512 samples ≈ **38 s**; a clip frame at
1920 x 1080, preview 128 samples, + 1 s ≈ **6.3 s**, so a 10 s clip (250 frames) ≈ **26 min**; a set build or the demo
build adds 0.5–2 min (measured here: sets 3–14 s, the public demo 100 s, the 4th axis's coolant bake 45 s).
"Draft here" = the draft's render time on this 4-core machine (Cycles CPU), for comparison only.

| id | What it shows (sales words) | Model · licence · credit | Kit on 0.2.403 | RTX 3090 | Draft here | Risks |
| --- | --- | --- | --- | --- | --- | --- |
| ★ `lift-quay` | A built-in truck crane lifts a pump skid off the quay; the lifting plan checks crane, slings and outriggers as it moves | Learning hub's lifting sample: built-in crane + `test_loads.step` – invented, Fresing | kit change (tour set; clip length) | 2 stills + 10 s clip ≈ 28 min | 71 s | hook and slings thin at 1280 px; the clip shows the path, not the check numbers |
| `lift-night` | The same lift on a night shift – one weather setting | as above | kit change (tour set + Night shift preset) | 1 still ≈ 2 min | 111 s | dark, noisy at 48 samples |
| `knuckle-crane` | Knuckle-boom truck crane, outriggers out, wet quay, Grey North Sea | built-in KB-20 (`lifting/KB-20`) – invented, Fresing | kit change (tour set + preset) | 1 still ≈ 2 min | 165 s | plain truck body; good, not a hero |
| ★ `ship-crane` | The public demo ship's deck crane at work in the wind park – a whole vessel, the sea, the hoist wire on its drum | public demo "Vessel in a wind park" – invented ship, crane, park (Fresing) | kit change (`demo = public`) | demo build ~2 min + 2 stills ≈ 5 min | 116 s | same theme as 0576's private set – this is the public ship only, no cable-lay equipment; a flat green strip on the sea in the demo's shots (behind the ship; beside turbine A too – most likely the demo's sea cut-away): hide it in the kit or check it on the RTX first; a plain deck |
| `ship-park` | The wind park at night with the ship's lights | as above | kit change (as above) | 1 still ≈ 1 min | 74 s | dark: needs the final samples |
| ★ `storm-turbine` | IEA 15 MW offshore turbine, blades feathered, in a severe North Sea storm – ocean types + weather | IEA 15 MW RWT, IEA Wind TCP Task 37, Apache-2.0 (details and looks by Fresing) – the kit's own model | kit change (`ocean =`, Grey North Sea in the list, camera) | 2 stills ≈ 3 min | 219 s (whole kit run, CPU) | the Storm preset's rain hides the turbine (tried: 155 s draft, only streaks) – Grey North Sea + ocean Severe storm instead; white caps faint at draft quality |
| ★ `sunset-turbine` | The onshore turbine turning at sunset, from the field | IEA 15 MW RWT onshore, Apache-2.0 – the kit's own model | kit change (Sunset in the list, one line) | 2 stills ≈ 3 min (+26 min for a 10 s rotor clip) | 70 s (whole kit run) | plain ground; none else |
| `fine-sea` | The new fine sea close up: small waves, reflections, water colour | Learning hub's fine-sea set (`test_crane_a.step`, invented) | kit change (tour set) | 1 still ≈ 2 min | 185 s | the platform is a test shape – the sea is the subject |
| ★ `mill-4axis` | A bar turning on a 4th axis under the spindle, coolant running over it into the tray | `test_4axis.step` – invented, Fresing | kit change (tour set; coolant prepared before the stills) | coolant bake ~1 min + 1 still + 8 s clip ≈ 23 min | 144 s (+45 s bake) | no chips in this set; the clip needs a frame window (the set's animation is 15 s) |
| `mill-5axis` | A trunnion tilting the part under the spindle, with coolant | `test_5axis.step` – invented, Fresing | kit change (tour set; coolant) | 1 still ≈ 3 min | 81 s (+ bake) | smaller part, less coolant to see |
| `mill-operator` | A person leans into a vertical mill to change the tool | `test_mill_cabinet.step` + the app's person – invented | kit change (tour set) | 1 still ≈ 2 min | 126 s | plain face by design |
| ★ `press-apart` | The open-source brick press opens up level by level – the exploded views that play | CEB Press, Open Source Ecology, CC BY-SA 4.0 – the kit's own model | kit change (`explode =`; a clip kind for the playing view) | 1 still + 8 s clip ≈ 23 min | 132 s | the still needs a tighter camera; Thor does not spread (below) |
| `welds` | Tubes on a plate with weld beads and heat tint found and drawn by the app | `test_weldment.step` – invented | kit change (tour set) | 1 still ≈ 2 min | 91 s | a test part – a detail shot |
| `hoses-chain` | An arm moves and its hoses bend with it; a drag chain rolls on a gantry | `test_flex_hoses_a.step`, `test_flex_chains_a.step` – invented | kit change (tour set) | 1 still + 6 s clip ≈ 17 min | 101 s | plain shapes – better as a clip |
| `phone-3d` | Thor's web 3D page on a phone next to its render – for the pitch table | Thor robot arm, Ángel L. M. (AngelLM), CC BY-SA 4.0 | not a kit render (a worker, browser + ImageMagick) | 0 (no RTX) | ~30 s | drawn phone frame, no brand |

**★ sum:** 28 + 5 + 3 + 3 + 23 + 23 = **85 min**. All 15 ticked: ~2 h 15 min. Picks without clips: ~2 min each.

### Kit sections (sketch for 0574)

Kit sections as the drafts ran them (`tasks/0577/drafts.ini` holds the four kit-model ones whole, with their colours
and credits; `tasks/0577/scenes.json` the Learning-hub ones). Width / height / quality come from `[settings]`.

```ini
[storm_turbine]                 ; ★ storm-turbine (iea15_offshore's colours and credit, as in models.ini)
file = iea15_offshore.step
project = iea15_offshore
pose = Feathered
look = SUN
surroundings = SEA
weather = Grey North Sea
ocean = SEVERE_STORM            ; NEW key (change b)
views = LOW
camera_at = 140, -205, 12       ; 2nd still: 75, -110, 4 / 111.7, 0, 35.8 / lens 24 (low, the tower and the sea)
camera_turn = 94, 0, 34.3
lens = 20
video = none

[sunset_turbine]                ; ★ sunset-turbine (iea15_onshore's colours and credit)
file = iea15_onshore.step
project = iea15_onshore
pose = Running
look = SUN
surroundings = SKY
weather = Sunset                ; NEW preset in WEATHER (change a)
views = From the field          ; the project's own saved shot
video = none                    ; or animation (the rotor's loop), +26 min

[press_apart]                   ; ★ press-apart (ceb_press's colours and credit)
file = ceb_press.step
project = ceb_press
look = SUN
surroundings = SKY
weather = Clear day
explode = 100                   ; NEW key (change c); explode_kind = LEVELS (the app's guess for the press)
views = ISO_LEFT                ; tighter: camera_at / camera_turn on the opened press
video = explode                 ; NEW clip kind (change c): 8 s, 0 -> 100 %

[lift_quay]                     ; ★ lift-quay
tour_set = lifting              ; NEW (change d): the Learning hub's set, built by the app
stop = lifting_path             ; its camera and its moment
look = SUN
surroundings = QUAY
weather = Clear day
views = stop, LOW
video = animation
clip = 0.35, 0.75               ; NEW (change d): the share of the animation the clip shows (10 s of 31 s)

[mill_4axis]                    ; ★ mill-4axis
tour_set = liquid4
stop = liquid4
prepare = yes                   ; NEW (change d): machining.prepare + the coolant bake before the stills
views = stop
video = animation
clip = 0.25, 0.77

[ship_crane]                    ; ★ ship-crane
demo = public                   ; NEW (change e): build the app's own demo project, then its saved shots
views = Deck crane, Beside turbine A
video = none
```

The other Learning-hub scenes are the same three lines (`tour_set`, `stop`, look / surroundings / weather from
`scenes.json`): `lift-night` (lifting / lifting_path, Night shift), `knuckle-crane` (crane_setup / crane_setup, Grey
North Sea), `fine-sea` (fine_sea), `mill-5axis` (liquid5, prepare), `mill-operator` (operator), `welds` (welds),
`hoses-chain` (hoses, at 0.5; a clip `clip = 0.2, 0.8`).

### What the kit needs (0574; no app change)

Tried in `tasks/0577/kit_draft.py`, which runs the kit's own `run()` on 0.2.403 with (a)–(c) patched in:

a. **`WEATHER`** gets the app's newer presets: `SUNRISE` Sunrise, `SUNSET` Sunset, `THUNDERSTORM`, `SEA_MIST`,
   `HOT_CALM` (0.2.403's `core/weather.PRESET_ORDER` has 11; the kit lists 5). One dict.
b. **`ocean = <type id>`** (`core/sea_types` ORDER, e.g. `SEVERE_STORM`): `scene.fresing.sea.type = …` **after** the
   weather (the weather sets the sea state), then `marine_looks.sync`. Three lines in `set_weather`.
c. **`explode = <%>`** (+ optional `explode_kind`): `xviews` view "Site: apart" with the app's `guess_kind` (or the
   kind given), `explode` + `show_view(pct / 100)` **after `refresh_start_shot`** – saving the start scene resets a
   shown view (first try: the press and Thor stood whole). For the clip, a video kind `explode` keys `show_view`
   0 → 100 % over the clip (the app's "Play an exploded view").
d. **`tour_set = <id>`, `stop = <id>`, `prepare`, `clip`**: `tour.build_all(folder, version, only=(set,))` +
   `tour.open_set`, then `tour.apply(tour.find(stop), scene)` (its shot, or its animation baked at its moment); then
   the usual look / weather / views (`views = stop` = the stop's own camera). `prepare`: `machining.prepare(scene)`,
   and when `liquid.asked(scene)`: `liquid.bake_now` + `liquid.show` before the stills (the clips' queue already
   prepares – without it the first 5-axis draft had no coolant). `clip = a, b`: the clip shows that share of the
   animation (the lifting plan's is 31 s = 81 min of clip at the kit's rate). `tasks/0577/draft.py` is the working
   recipe for one still.
e. **`demo = public`**: `demo.build_project(folder, version)` (100 s on this machine, ~1 min on 24 cores expected),
   open it, render its saved shots by name (`states.apply_shot`; its shots: At the quay, Open sea, Overview, Stern
   thrusters, Hull side, At the seabed, Deck crane, Beside turbine A, Park overview, Park at night).
   `tasks/0577/demo_draft.py` is the recipe.

### Left out, and why

- **Thor taken apart** – tried LEVELS (184 pieces, at most 0.29 m apart: it still reads as whole), RADIAL and Z (each
  moved 1 piece: Thor is one sub-assembly at the top). The press tells the story; Thor would need a hand-made
  exploded view (an app session, not the kit).
- **Track loop** (`tracks` set) – a vertical caterpillar between two frames: looks like cable-lay equipment.
- **Spool / carousel** test model – too close to the private set.
- **Thruster test hull** (`vessel_work`) – a plain box at sea; **deck test crane** (`vessel`) – fine but the demo ship
  is better; **people** set – the operator card shows the person better.
- **Small exploded test unit** (`sequence`) and **play_view** (`productvideo`) – a tiny spindle unit, weak.
- **"Painted" test blocks** – plain blocks; the before / after of painting does not read in one picture.
- **Storm preset rain** on the turbine (kept as a fact in the storm card).
- **EVO router, OpenArm, FarmBot** – their STEP files are only on the owner's PC (not in the kit zip here): no draft.
  The EVO in the CNC hall is already on the page.

### Made in this task (all in `tasks/0577/`)

`draft.py` + `batch.sh` + `scenes.json` (one draft per Learning-hub scene), `kit_draft.py` + `drafts.ini` (the kit's
own run with (a)–(c) patched), `demo_draft.py` (the public demo: make, list, render a shot), `phone_shot.js` (the phone
screenshot; then ImageMagick put it beside the render), `cards.json` + `collect.py` (the page's data and pictures),
`tasks/0577_page/make_page.py`, `page_check.py` / `page_check.js` / `page_check.json` (headless check).
**Checked headless** (Chromium through Playwright, 1280 and 390 px): no script errors, 15 of 15 pictures load at both widths, the ★ six start ticked, the Copy line reaches the clipboard (ticks, a card note, the page note), the zoom opens and Esc closes it, no sideways scroll at 390 px (`page_check.json`).
No CI run (`[skip ci]`, documents only). No subagents. A temporary worktree of v0.2.403 was used for the drafts and
removed.
