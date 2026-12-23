# 0676 – Study: looks with no set-up – a realism audit of every default (findings only)

**PICKED by the owner, 23 Dec 2026: all ★ → 0855.**

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 23:5x) · **Branch:** `task/0676-looks-with-no-set-up`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0676-looks-with-no-set-up.md`, `tasks/0676/`, `tasks/0676_page/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

The owner's standard: a sales person imports a model and the first Final picture already looks real. Audit it:
1. Render every test-tour set's start view and every ready-made background (studio, sea, quay, hall, workshop, outdoor,
   360° photo) with **the defaults only**, Final, at 2560 px (Cycles on the CPU here – say the samples and the time).
2. Judge each against what a real photo of such a scene shows (light, shadows' softness, reflections, metal / paint /
   rubber, scale cues, ground contact, haze, noise, the horizon, colour) – one table row per picture: what gives it away
   as CG, how sure, the likely cause in code (look, light, world, camera, denoise, exposure).
3. Ranked fixes (≤ 1.3 × render time unless worth more – say so): each with a before / after pair from a prototype on
   the task branch for the top 5.
4. Check against running / planned work (0621 looks, 0638 – 0643 backgrounds, 0365 the pack, 0570 picks) – no
   duplicates; a fix in their area goes to their next brief as a note.
5. **Pick page** with the before / after pairs (radios: take it / later / no, ★ per row; Copy line).

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why) + **the pick page** (radios with ★, an explanation per choice, a Copy line).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0676/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [ ] the report with In short, the findings, the pick page, Choices for the owner, For the lead; scripts and results in
      `tasks/0676/`
- [ ] TASKS.md row "done – findings (pick page `tasks/0676_page/`)"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat:** Claude Code on the web, 14 Dec 2026 · branch `task/0676-looks-with-no-set-up` (nothing merged; prototypes
only in `tasks/0676/fixes.py`, applied at run time – **nothing in `fresing_render/` changed**) · **Subagents:** none ·
**GitHub runs:** none (every push `[skip ci]`, `tasks/` + this TASKS.md row only).
Pick page: `tasks/0676_page/index.html`. Scripts: `tasks/0676/` (`build_tour.py`, `render_one.py`, `batch.sh`,
`fixes.py`, `findings.py`, `make_page.py`, `results_*.jsonl`; the raw renders are not committed).

**Where measured:** the web machine – 4 cores, no graphics card, Blender 5.2.3 as a Python module, Cycles on the
processor. **One Final at 2560 × 1440 of the simplest scene (the default import on white) took 1,420 s (23.7 min)** at
512 samples – so the brief's "every set at Final 2560" would be ~35 h for 86 pictures. What was done instead:
- the default import at the **real Final, 2560 × 1440** (before and with the ★ fixes), with 100 % crops;
- **the survey: all 71 tour sets' start views + the 11 backgrounds + 4 looks** at 960 × 540 with Final's settings but
  the samples capped at 64 (17–76 s each, mean 40 s);
- **the before / after pairs** at 1280 × 720, Final's settings, samples capped at 128 (92–172 s each).
Run-to-run spread of the same picture: the same picture rendered twice took 130 / 113 s (crane) and 137 / 121 s (mill set), identical pixels – about ±13 % – a ratio within ±0.1 is "the same time". Your RTX 3090 is many times
faster; the times only compare pictures with each other. The judging is against what photographs of such scenes show
(light, shade, colour, edges, scale) – no photo library is in this machine and none of anyone's machine is used.

### In short

- **Two settings make every default picture look like a render, at no cost.** (1) The colour pipeline (AgX, Medium
  High Contrast) bleaches every bright paint: the test crane's CAD yellow #F9A800 comes out **#E0AD70**, a pale plastic
  yellow; with Khronos PBR Neutral it comes out **#F4AC43** (fix **V**, 1.0 ×). (2) A new import is lit by the old
  *Soft studio*, whose main light stands behind the import's own camera; the *Product studio* (made in 0017 for the
  app's cameras) gives form and a readable shadow (fix **L**, 1.0 ×).
- **Sky picked by itself is a stop too bright** (only the Outdoor sun look sets −1): fix **X**, 1.0 ×.
- **Edges are razor sharp everywhere**; a 3 mm rounded edge in the shading (fix **E**) puts a line of light on them:
  1.05–1.25 × the time; it shows on a machine-sized view (the mill set), but on the whole crane at 1280 px 3 mm is under a pixel – the radius has to follow the picture.
- **Milling sets: grey CAD colours become grey satin paint** – the machine table and the aluminium workpiece read as
  plastic. Bare metal fixes it on the test mill (fix **M**), but whether *your* greys mean metal only your own models can
  tell → question Q2.
- **The rest belongs to other tasks** (notes for their briefs): the grey nothing under Sky / Overcast / 360° photo and
  the box hull (0638), the foam patch that reads as snow (0646 / 0578), the workshop maker's building in a white void
  (0639 / 0621f), the cut-away's glowing seabed (Sea lane), the flat hall light (0570 F1, left out at 1.8 ×).
- **Best today:** the hall sets with the used floor (0637), the warehouse, the quay and deck sets in sun, the house.
- Depth of field "A little" (fix D) shows nothing in a studio picture: **no**.

### 1 · The pictures – what gives each away

Survey pictures on the page (sections 2 and 3). One row per background / look, one per group of tour sets that look
alike (the 71 sets fall into 8 groups). "How sure": **sure** = anyone sees it next to a photo; **likely** = a trained
eye; **maybe** = only side by side.

| Picture | What gives it away as CG | How sure | Likely cause in code | Fix |
| --- | --- | --- | --- | --- |
| Solid colour – **the new import** | pale plastic paint (#F9A800 → #E0AD70); lit from behind the camera; razor-sharp edges; a faint shadow, no clear contact shadow | sure | `render.apply_quality` (AgX + Medium High Contrast); `props.lighting` default STUDIO (`world._studio_pixels`, key back right – `core/studio.STUDIO_KEY`); no edge rounding in `materials.build_nodes` | V L E |
| None (transparent) | as Solid colour | sure | as above | V L E |
| Sky (one click) | a stop too bright, the boom nearly white; flat grey plane under the horizon with a hard black shadow; no scale | sure | exposure stays 0 (only the SUN look sets −1, `core/studio.look_settings`); `world._env_branch` ground colour | X V (+0638) |
| 360° photo, no photo | dark grey void | sure | studio picture as fallback, no ground | 0638 F5 |
| Open sea | white foam patch at the foot reads as ice; a land machine on open water | sure | hull foam round every part near the water | 0646 / 0578 |
| Vessel deck | box hull in wide views; deep blue-black sun shadows | likely | 0638; little sky light into the shade | V (+0638) |
| Quayside | empty apron; deep shadows – otherwise the most photo-like outdoor one | likely | 0638 | V |
| Factory / CNC / Assembly halls | flat light from everywhere, no light pools; the used floor works | likely | see-through walls let the studio light in (0570 F1) | – |
| Warehouse | racks give depth and scale – the best hall | maybe | – | – |
| Look Product studio | better form; paint still pastel; long smeared shadows from the 32° main light | likely | AgX; `DESIGNS["PRODUCT"]` | V E |
| Look Dark studio | believable; colours deeper on black | maybe | – | E |
| Look Outdoor sun | exposure right; grey plane; paint pale | sure | 0638; AgX | V |
| Look Overcast | calm and true; grey plane to the horizon | likely | 0638 | V |
| **Studio sets** (19: looks, faces, finishes, cutaway, measure, place, copy, from_project, paste_across, basics, crane, productvideo, sequence, sequenceframe, workshop_crane, tracks, spool, operator, liquid_lab) | pastel yellows / oranges; sharp edges; long smeared shadows; *sequence*: a small model far off in its frame | sure | AgX; no edge rounding; PRODUCT main light 32° | V E |
| **Hall sets** (19: decals, cylinder, linkage, waycover, waycover2, hoses, flex_avoid, chains, swivel, copies, update, clash, import, leave_out, mesh, props, flex_drawn, cables, served) | the most real of the tour; flat light, sharp edges, paint a little pale | likely | as above | V E |
| **Milling sets** (14: mill, gantry, atc, doublearm, rotary4, rotary5, toolpath, tools, marks, air, coolant, liquid, liquid4, liquid5) | table, vice and aluminium workpiece are matt grey plastic: their CAD greys (#BFC2C7, #ADB2B8 …) become `paint_satin` | sure | built-in sorting rules: a CAD colour without a RAL → satin paint in that colour | M E V |
| **Sea sets** (6: marine, sea_cable, lay, vessel_work, moving_cable, fine_sea) | the cut-away's cream seabed glows brighter than the sea; foam rings like snow round a box hull | sure | underwater light / seabed look (Sea lane); hull foam (0578, 0646) | – |
| **Quay and deck sets** (8: lifting, crane_setup, lifting_make, lifting_wrap, people, weather, vessel, painted) | believable at a glance; deep blue-black shade; empty quay | likely | sky light into the shade; 0638 | V |
| **Workshop maker** (2: maker, maker_doors) | the building stands in the white studio void – no ground beyond it, no sky; the start view a tiny machine on an endless grey plane | sure | the maker keeps Solid colour; a building's outside needs sky + ground | 0639 / 0621f |
| **Outdoor + house** (2) | terrain: flat green with white blotches from far above – a game map; the house: good | likely | the terrain's grass at distance (0627b `ground_looks`) | – |

Noise: at Final no picture shows noise at 100 % (OIDN cleans it); the 2560 crops show clean, slightly waxy flat
faces – the waxiness is the paint and the light, not the denoiser.

### 2 · The fixes, ranked (before / after on the page, section 4)

| # | Fix | What | Time (same picture, 1280 × 720) | ★ |
| --- | --- | --- | --- | --- |
| 1 | **V · True paint colours** | Khronos PBR Neutral instead of AgX + Medium High Contrast in `render.apply_quality` | 1.0 × (0.89–0.93 against the first 'before' runs – inside the spread) – a colour setting, no render work | take |
| 2 | **L · Main light on the camera's side** | a new project's `lighting` default = PRODUCT (not STUDIO); background stays white | 1.0 × (111 s against 113–130 s) | take |
| 3 | **X · Sky without the glare** | Sky / sea / deck / quay in sun → exposure −1 (as the Outdoor sun look), unless the user set one | 1.0 × (0.88–0.90, inside the spread) | take |
| 4 | **E · Edges that catch the light** | a Bevel node before every part BSDF's normal, radius about one pixel's width at the model (at least 1 mm); 1 mm and 3 mm tried | 1.05–1.25 × (3 mm: crane 1.06, factory set 1.18, mill set 1.24; 1 mm costs the same – the cost is the extra rays, not the radius) | take (Final / Best only, Q3) |
| 5 | **M · Grey CAD colours are bare metal** | light neutral grey CAD colours on plates / blocks → machined aluminium / steel | 1.0 ×; on the test mill the table goes dark (it mirrors the Product studio's dark dome) | later – Q2 |
| 6 | D · A little depth of field | the app's own "A little" on the import's camera | 1.0 ×; nothing to blur in a studio | no |

All ★ together (V + L + E 3 mm) on the default import at the real Final 2560: **1,245 s against 1,420 s (0.88 ×, inside the spread)**, peak memory 2.5 GB against 3.9 GB; the yellow reads as painted steel, the base has form and a contact shadow (page, section 1).

Not prototyped, for later: the Product studio's main light higher (32° → ~45°) so its shadow is a contact shadow, not
long smears; a lighter dome in the Product studio so bare metal has something bright to mirror (it decides how fix M
looks); the tour's *sequence* camera fitted closer.

### 3 · Against running and planned work (no duplicates)

| Area | Task | What this study adds (a note for its brief) |
| --- | --- | --- |
| Sky / Overcast / 360° ground, box hull, empty quay | **0638** (brief later) | measured again: the grey plane is the biggest fault of every outdoor look; deep shade on deck / quay (sky light) |
| Sea foam patch, foam rings round hulls | **0646** (study) / **0578** | the survey's fine_sea, vessel_work, SEA pictures |
| Workshop's outside in a white void | **0639** (brief later) / **0621f** (running, looks tab) | a building seen from outside needs the Sky + ground background: switch it when the maker builds, or say so |
| Hall light | 0570 F1 (left out at 1.8 ×, 0637) | unchanged: the halls are the best sets anyway |
| Paint looks | **0365** (pack S1, waits) | fix V changes how every paint looks: 0365's pick pictures should be made after V, or with V on; orange peel already exists (0046 `peel`) – nothing new proposed there |
| Paint / metal choice from CAD colours | 0570 picks / sorting rules | fix M is new; no task owns it |
| `props.py` | **0585g** (running: `BLOCK_KINDS`) | fix L edits `props.py` (a default): after 0585g |

### Choices for the owner

1. **Q1 · Fix V for new projects only, or every project?** ★ New projects only – a project never changes its look by
   itself (CLAUDE.md 6); old ones keep AgX until the user ticks "Use the new colours".
2. **Q2 · Do your grey CAD colours mean bare metal?** ★ Check on one of your own models first (a small check task that
   reports numbers: how many groups would change) – the test mills cannot answer it.
3. **Q3 · Rounded edges in every picture?** ★ Final and Best only – Draft and Preview stay fast.
4. **Q4 · The faults in other tasks' areas → notes in their briefs?** ★ Yes.

Pick page: `tasks/0676_page/index.html` (radios per fix and question, ★ ticked, Copy line at the bottom).

### For the lead – proposed tasks

| Task | Title | Files owned | Waits for | Model · effort |
| --- | --- | --- | --- | --- |
| – | **Defaults that look real: colours, light, sky exposure** (V + L + X): view transform as a stored choice of the project (new = PBR Neutral; old = AgX; one Settings / Looks switch), `lighting` default PRODUCT for new projects, exposure −1 with the sun background; `fields.json`; PC-check line with a colour check (the boom's pixel within ΔE ≈ 5 of its CAD colour under PRODUCT); guide; tour stop changed | `blender/render.py`, `blender/props.py` (defaults + one field), `blender/world.py`, `core/studio.py` | 0585g (`props.py`); the owner's Q1 | Opus · Medium |
| – | **Edges that catch the light** (E): the Bevel node in `materials.build_nodes` and in the pack's path (`assets_looks`), on for Final / Best (`render.apply_quality` mutes it below), radius from the picture (about one pixel's width at the model, at least 1 mm, less on parts < 50 mm); time on the owner's GPU in the PC check (`metric`) | `blender/materials.py`, `blender/assets_looks.py`, `pccheck/lines/looks.py` | Q3; not beside 0365 | Opus · Medium |
| – | **Check: grey CAD colours on the owner's models** (M): a script the owner runs on one of his files, numbers only (groups, colours, part types); then a rule-set change or nothing | `core/rules.py` / built-in rule set (only if the numbers say so) | Q2 | Sonnet · Medium |
| – | Notes into 0638, 0639, 0646, Sea lane (section 3) | briefs only | – | lead |

The first two can run side by side (different files). Nothing here touches 0621f's files (`ui_maker_looks.py`,
`tour_sets/maker.py`).

### Open points

- The Final 2560 time (23.7 min) is the 4-core machine's; the owner's GPU time for Final with fix E is not known –
  the E task should measure it in the PC check before it becomes the standard.
- Fix V was judged on yellow, blue, greys and the sea; very bright saturated colours (signal red, RAL 3020) and the
  emission looks (LEDs, lamps) should be looked at in the V task – PBR Neutral rolls highlights off later than AgX.
- The tour sets were opened through links in a scratch folder; no picture shows a missing file (no pink).
