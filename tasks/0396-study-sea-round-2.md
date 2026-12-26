# 0396 – Study + prototype (findings only): Sea round 2 – ocean types, every wave control, speed

**Who:** worker · **Status:** done – findings; **owner's picks 29 Nov 22:07 below** →
0397, 0401–0407 · **Branch:** `task/0396-study-sea-round-2` (branch only, `[skip ci]`)
**Started by:** lead, 29 Nov 2026 (owner 01:27: "I want the different presets options + full adjustability from wave
time, height and variability and such … and great optimization"; example he named: OceanLab) ·
**Model:** Opus · effort High
**Area:** none on `main` – findings, measurements, throw-away prototypes and a pick page on the branch
(`tasks/0396/`, `tasks/0396_page/`). Read-only: the Sea lane (`core/sea.py`, `blender/surroundings.py`,
`core/vessel_motion.py`, `blender/vessel_work.py`, `blender/sea_view_cut.py`, `paths_sea.py`), the 3D page's sea
(`web3d*.py`, `web/fr_page.js`), the studies **0312** (vessels on the sea: floaters, hits, shore waves, under water)
and **0311** (surroundings maker, M5 water) on their branches.

## Owner's picks (29 Nov 2026 22:07, pasted in the lead chat)

```
0396 pick: types NORTH_SEA,ATLANTIC,BALTIC,HARBOUR,FJORD,TROPICAL,STORM,GLASSY,LAKE,SHALLOW; simple type,sea_state,from,swell,moving,foam,clarity; more hs,tp,fetch,gamma,spread,seed,bigger_wave,swell_period,swell2,swell_spread,chop,current,depth,ripples,foam_amount,foam_fade,height_scale,quality; out none; method MIX; levels LOW,MEDIUM,HIGH; page SINES_DETAIL; tasks S0,S1,S2,S3,S4,S5,S6,S7; notes: add type "Severe North Sea storm" (Hs ~10–12 m), Hs slider up to 20 m; High only with 30 s loop + DWAA (measure size first), baked in the cache folder not the project, per shot, size warning before baking; 3D page detail loop only on bigger screens; S1 keeps today's wake / Kelvin / bow wave / jets working on the new sea; the wake also on the 3D page (S7), wake round 2 in 0312 B
```

- **Types:** all ten ★ (River waits for 0311 M5 / S8) **+ "Severe North Sea storm"** (Hs ~10–12 m, S2). **Hs up to 20 m.**
- **Controls:** as ★ (7 Simple, 18 More, none Out). **Method:** mix. **Levels:** Low, Medium (default) **and High** –
  High only with a 30 s loop + DWAA (size measured first), baked in the cache folder (never in the project), chosen per
  shot, a size warning before baking (S4). **3D page:** the same sines **+ the detail loop**, loaded only on bigger
  screens (phones keep the plain ripples) (S7; the owner: the viewer is used a lot on PC).
- **Build tasks:** S0 = 0397 · S1 = 0401 · S2 = 0402 · S3 = 0403 · S4 = 0404 · S5 = 0405 · S6 = 0406 (ticked – the "One
  bigger wave" control is in More) · S7 = 0407. S8 (river) not ticked – waits for 0311 M5.
- **Ship wake (owner 29 Nov 18:4x):** S1 keeps today's wake / Kelvin / bow wave / jets working; **wake round 2 goes into
  0312 build task B** – the slick behind the ship (calmer, glassier, lighter turquoise water), a long trail that fades
  over minutes, the narrower fast-boat wake (trough, rooster tail), propeller churn when sailing ahead; **the wake also
  on the 3D page** (S7 / 0312 J).

## Why

Today's sea (`core/sea.py`, task 0109) is a real wind-wave spectrum (JONSWAP / Pierson–Moskowitz, cos-2s spread) as a
sum of 28 travelling sine waves in deep water, with three choices: Calm, Rough, Wind (Beaufort), fetch fixed at
100 km. It looks right, but the user can't pick an ocean type or set the waves himself. The owner wants
**ocean-type presets, full control of the waves and the best speed**, for sales people (one click), engineers (real
numbers: Hs, Tp, sea state) and animators (every knob). The physical interaction (floating, hits, vessels, shore
waves, under water) is **0312's**, and water in the surroundings maker (pond, lake, river, sea shore) is **0311's
M5**. This study does the sea itself and how it hands over to both.

## Look at first (ideas only, no code copied, even when the licence is GPL)

- **OceanLab** (Voyde Procedural, Superhive, GPL, Blender 5.0–5.3): 9 ocean types (Open Ocean, Tropical Lagoon,
  Mediterranean, North Atlantic, Storm, Arctic, Glassy Swell, Green Coast, Lake), Beaufort 0–12, swell height /
  length / angle, wind speed + fetch, wind alignment (confused vs one swell), choppiness, height scale, depth, seed,
  resolution 128 / 256 / 512; spectrum **baked to three image sequences**, a Geometry Nodes mesh fine near the camera
  out to a 20 km horizon; 3 foam layers; Float / Drift / Disturb water / Live; stated limits: no hull physics, bow
  waves, surf, under water.
- **Ocean Physics Pro** (already 0312's example): FFT in three cascades (JONSWAP wind sea + swell) as seamless loops,
  or Gerstner; a level-of-detail ring mesh shared with the physics; per-frame EXR caches so playback needs no Python;
  Low / Medium / High budgets.
- **Physical Open Waters**, **RealOcean** (16 presets), Blender's own **Ocean modifier** (a port of the Houdini Ocean
  Toolkit; spectra Turbulent, Established, Established with sharp peaks, Shallow water (TMA) + swell, fetch, bake to
  EXR) and an open FFT ocean such as GodotOceanWaves (MIT; spectrum × directional spread, cascades). Their pages, docs and
  videos only. Where a page is refused on your machine, write it in the report; the lead fetches it.

## Questions

A. **Where we stand:** what `core/sea.py` already gives (parameters, spectrum, foam, colours), its cost per frame
   (GN waves near the model, shader normals to the horizon) on the demo and the stress model, and what the user
   can set today.
B. **Ocean types (presets):** propose ~10 types that suit this app's users: offshore wind / cable lay first (North
   Sea, Atlantic swell, Baltic, harbour / port basin, sheltered fjord, tropical, storm, glassy swell, lake, river).
   Per type: wind, fetch, swell, depth, water colour / clarity, foam, sky / weather hint (0109's presets are the
   light; say which pairs). Also **Sea state by number**: Douglas / WMO sea state 0–9 **and** Beaufort 0–12 **and**
   "Hs + Tp" typed in, with the same sea three ways. Save as my / department / company preset (0272's locations,
   `.frsetup`), like 0312's vessel presets.
C. **Every wave control** (with a plain word and a tooltip each, and a Simple | More split): Hs, peak period Tp (or
   wavelength), direction, spread (short-crested ↔ long-crested), **variability**: JONSWAP gamma (peakedness), wave
   groups / sets, seed, and an occasional bigger wave (how rare, how high – honest about statistics), swell 1 and 2
   (height, period, direction), wind sea vs swell mix, choppiness / steepness (horizontal crest push, capped so it
   never loops), current (speed, direction: Doppler on the waves), depth (finite-depth dispersion; TMA spectrum),
   ripples, foam amount / fade, height scale. Which ones vessel motion (0085), Vessel at work (0154), cables into
   the sea (0374) and the 3D page must also follow. What a "realistic" check looks like: Hs and Tp measured back from
   the made sea vs typed in (within 5 %).
D. **How to make it, and fast:** compare (1) today's sum of sines (more components? cost grows per wave),
   (2) an FFT image cache (numpy FFT at bake, seamless loop of N seconds, 2–3 cascades, EXR / packed images read by GN
   and the shader – like OceanLab / Ocean Physics Pro), (3) Blender's Ocean modifier baked to images, (4) a mix (FFT
   near, sines / normals far). Measure on the 4-core web machine: bake time and disk / project size per type, GN
   time per frame in the view and at render, playback rate on the demo and the stress model, memory, EEVEE and Cycles
   render time, a 2-minute and 10-minute video (loop length vs visible repeats). Level of detail out to the horizon
   (rings / camera-centred grid), with no seam or swimming. Rules to keep: **`core/sea.py` stays the one place the
   sea is defined** (vessel motion, cables, physics and the 3D page read it, height at any (x, y, t) exactly as
   drawn); scripts-off safe; saved data small (CLAUDE.md 6: bakes and caches are rebuilt, never saved in the
   project); old projects look the same until the user picks a type.
E. **The 3D page:** can the page draw the same sea (FFT tiles as images in the .glb, or its sines)? Size and fps cost
   on a phone; 0353's format number if the page's data changes.
F. **Hand-over:** to **0312** (floaters, vessel physics, shore waves at depth ≈ 1.3 × wave height, under water) – what
   they read from the new sea (height, slope, orbital velocity per point and time); to **0311 M5** – which ocean
   types also serve the surroundings maker's water (lake, river: flow speed and direction, flow-map ripples round
   rocks and piles, harbour basin, canal), and what a river needs that a sea does not.
G. **Order of work:** build tasks with lane, model · effort, size, what each waits for (0312's and 0311's picks
   included), and what can run beside the 29 Nov wave.

## Prototypes (throw-away, on the branch)

- The best one or two methods from D on an invented 124 m vessel scene (the public demo ship's class – never the
  private vessel's equipment) and on the stress model's playback.
- Stills + short clips per ocean type (Cycles, same camera, same light), and a control sheet: the same sea with one
  control changed at a time (Hs, Tp, spread, gamma, swell angle, depth, choppiness).

## Pick page (`tasks/0396_page/`, like 0305's)

Ocean types to keep, controls in Simple vs More, the method (D) and its budget levels, the 3D page choice. **An
explanation with every pick** (Tick: / Leave empty: / Why ★), a Copy line `0396 pick: …`. Stills and clips only of
invented models.

## Done when

- [x] Report with A–G, measurements (machine + model named), the ranked build tasks, open points
- [x] Prototypes and numbers in `tasks/0396/` (README, scripts, `results/` JSON); the pick page in `tasks/0396_page/`
      (index.html + img/), checked in a browser at phone and desktop width
- [x] No app code on `main`; branch pushed with `[skip ci]`; TASKS.md row on `main` set to "done – findings" with the
      branch name (a `tasks/`-only push, no version)

**Running beside it (wave 29 Nov):** code tasks 0387–0395, 0376, 0378, 0382 (the 3D page's light – read only),
0357, 0361, 0363, 0381a; 0377 merging; 0386 CI. This study changes nothing on `main` but its TASKS.md row.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 29 Nov 2026. Branch `task/0396-study-sea-round-2` (findings only, never
merged, every push `[skip ci]`). One subagent read the example products' own pages (no code; `tasks/0396/research.md`);
no subagent wrote code.

**What changed:** only new files on the branch – `tasks/0396/` (prototype `sea2.py`, `presets.py`, `controls.py`, `checks.py`,
`lod.py`, `proto_blender.py`, measuring scripts, `results/*.json`, `README.md`) and the pick page `tasks/0396_page/`
(`index.html` made by `tasks/0396/make_page.py`, 11 type stills, 3 method stills, 15 control-sheet stills, 3 clips, 2
pictures of today's sea). Nothing in the app; `main` got only this task's TASKS.md row.

**Findings (A–G):**
- **A – today:** 28 sines from a JONSWAP / Pierson–Moskowitz spectrum (fetch fixed 100 km, deep water, seed 107), Calm
  (Bft 3, Hs 0.42 m) / Rough (Bft 6, Hs 2.36 m) / From the wind; Detailed = 85,249 GN points round the model (167–223 GN
  nodes, 327–383 material nodes). Invented 124 m hull: Detailed **8.4–10.9 ms a frame**, still sea 0.01 ms; Cycles still
  21–23 s, EEVEE (software GL) 25–34 s. Demo (small form, Simple, Calm): 5.5 ms vs 3.8 ms plain sky. **Stress model
  (11,228 parts, Draft): Detailed Rough 26.9 ms, Simple 25.5 ms, still 4.4 ms** – the ~21 ms is not the waves. Probed
  (`probe_updates.py`): not the water's time drivers (muted or removed: the same – my first guess, measured wrong:
  `results/methods_driver.json`), not the Python frame handlers, not the hull foam's GN modifier alone; **hiding the
  hull-foam object (1,331 points) gives 6.7 ms** → S0. Side finding: `liquid._on_frame_pre` costs **5.5–6.6 ms a frame on
  the stress model with no liquid** (Coolant lane). A **grey band at the horizon** from 14–28 m camera heights: today's
  far rim rises 400 m and reflects the world's grey ground (S5). The 3D page draws 16 of the waves, deep water only.
- **B – types:** 11 (North Sea, Atlantic swell, Baltic, Harbour, Sheltered fjord, Tropical, Storm, Glassy swell, Lake,
  Shallow coast, River-with-0311) with wind + fetch → wind sea, swells, depth, current, crest length, colours, clarity,
  foam and the 0109 weather presets they pair with (`results/presets.json`). Beaufort 0–12 ↔ WMO sea state 0–9 ↔ Hs + Tp:
  the app's own spectrum typed back as Hs + Tp + γ is the same (0.0 % difference); a sea state number gives the middle of
  its Hs range and Tp = 4.5 √Hs; a typed Hs / Tp past the breaking steepness (1/15 … 1/25) warns, never refuses. Saving:
  0272's Locations kind "Sea presets" (Mine / Department / Company, `.frsetup`) as 0312's vessels.
- **C – controls:** 25 with plain word, draft tooltip, Simple / More, range and who must follow
  (`results/controls.json`, the page's table). Realistic check, Hs / Tp measured back from the made sea: **64 sines within
  5 % on every type** (river: its Tp from a fixed point is the Doppler-shortened one – correct); 28 sines miss up to 20 %
  on swell seas (7 waves per swell); FFT within 5 % Hs except Lake (−5 %) and River, Tp up to −11 % (loop steps of
  1/120 Hz). Wave groups: run length of high waves 1.36 (γ 1) → 1.77 (γ 7). Crest push limit per type λ 0.9–1.7 (glassy 5.1),
  pushes up to 4.5 m (storm). One bigger wave (focused group of 40 waves): 2.0 x Hs alone, 1.3–2.8 x Hs (mean 2.2) on top of
  20 different seas, 0.34 m rms elsewhere; at sea a wave over 2 x Hs is 1 in 2,981 (Rayleigh, ~5 h at Tp 8 s). Depth 8 m:
  Tp 8 s waves 65 m instead of 100 m, speed 8.1 vs 12.5 m/s; Bft 5 over 80 km at 8 m: Hs 1.55 → 1.24 m (TMA). A ±1.5 m/s
  current turns a 5.5 s wave into 4.7 / 6.7 s seen from a fixed point. **Bug found by the check in my own FFT** (with a
  current the two halves of a wave pair took the same speed: −25 to −34 % Hs) – fixed, tables are after the fix.
- **D – making it** (web machine, 4 cores, Xeon 2.1 GHz, no graphics card; Blender 5.2.3 bpy; invented hull; North Sea):
  prototype GN on 78,337 camera-ring points – 28 sines (+7 swell, with crest push) 17.2 ms, 56 → 29.3 ms, 112 → 65.8 ms a
  frame; **mix (35 sines + 2 FFT tiles) 16.9 ms**; FFT only (3 tiles) 4.7 ms; Blender's Ocean modifier 3.9–4.4 ms (one), 11.2
  ms (three). Cycles 960 × 540 48 spp: 23.5–41 s (the 6.2 s of 112 sines not trusted); EEVEE (software GL) 21–33 s. Bake
  (one core, NumPy + Blender's EXR writer, RGBA half): **mix Medium (256², 30 s loop) 24 s and 580 MB (ZIP) / 52 s and 370 MB
  (DWAA)**; Low (128², 20 s) 5 s, 100 MB; High (512², 60 s) 174 s, 4.5 GB. FFT only Medium (3 tiles, 120 s loop) 124–130 s and
  3.5 GB (DWAA 2.3–2.5 GB); High (300 s) 21–24 min and 34 GB. **Repeat:** FFT-only big tile 6 x / 20 x the peak wavelength
  is 0.99 / 0.88 alike one tile away (it holds 97 % of the height); the mix's tiles hold 5 % → −0.03; today's sines −0.04 at
  124 m. **LOD:** rings round the camera snapped to 0.5 m swim at most 8 mm at 50 m and 48–52 mm at 150–300 m (under a
  pixel there); a square clipmap would need morphing (cracks up to 164 mm at 8 m cells). The far sea bent down by the
  earth's curvature replaces today's rising rim. Rules kept: `core/sea.py` stays the one place (rows now carry ω; the
  detail tiles are made from the same Spec and read back by the same bilinear rule), scripts-off safe (simple-expression
  time, image sequences, no Python at playback), bakes are a cache next to the project (rebuilt, never saved), Calm /
  Rough / From the wind stay exactly today's until a type is picked. **Recommended: the mix**, Low (no bake) + Medium.
- **E – the 3D page:** the same sines in its vertex shader (all 64, ω per wave, the crest push, the type's colours), ~3 KB
  of numbers, `PAGE_FORMAT` + 1 (0353). Software GL in Chromium (a ratio, not a phone): 16 / 32 / 64 waves on 49,920 points
  64 / 102 / 185 ms a frame; a phone's graphics chip is expected to carry 64 easily (not measured). No FFT on the page.
- **F – hand-over:** to 0312 – height as drawn (crest push undone by 3–5 fixed-point steps, detail tiles read from the bake;
  a floater under ~5 m feels the detail, ~0.1 m rms on the North Sea), slope, orbital velocity of the sines (deep and
  finite depth); ω per row so 0312's per-wave shore tables fit unchanged. To 0311 M5 – Lake, Harbour (+ current = canal),
  Fjord serve as they are; a river needs banks, a flow map, ripples carried by the flow, standing waves behind piles /
  rocks, foam lines, a sloping level – the type "River" is only its ripples and colour.
- **G – build tasks** (the page's ticks; ★ recommended): S0 ★ the hull foam's cost on big models (Sea · Opus · Medium · S ·
  can start now) · S1 ★ the sea's one description in core (Sea · Opus · High · M · after the picks) · S2 ★ types + panel +
  presets (Sea · Opus · Medium · M · after S1) · S3 ★ vessel motion / Vessel at work / cables follow (Sea · Opus · High ·
  M · after S1, 0376) · S4 ★ FFT detail tiles, Low / Medium / High, Jacobian foam (Sea · Opus · High · M · after S1) · S5 ★
  fine sea follows the camera + curved horizon (Sea · Opus · Medium · S · after S1, or before S4) · S6 one bigger wave
  (Sea · Opus · Medium · S · after S1) · S7 ★ the 3D page (Web 3D · Opus · Medium · S · after S1, 0382) · S8 river with
  0311 M5. One at a time in the Sea lane (all touch `surroundings.py` / `core/sea.py`); S0 can run beside the 29 Nov wave.
  0312's build tasks A–H come after S1 (they read its rows). Before the baseline: new sea settings are saved choices
  (0352's format list), the bake is derived data.

**Tested and measured:** see A–D (machine and model named there; all on the 4-core web machine, Blender 5.2.3 as a Python
module, Cycles / EEVEE on the processor). Pick page checked in Chromium (Playwright) at 390 × 844 and 1280 × 900: no
sideways scroll, no script errors, every picture loads, the Copy line updates. No app code changed, so no app tests ran.

**Open points / follow-up tasks:**
- S0's cause is only narrowed down (the hull-foam object, not its drivers or modifier alone).
- `liquid._on_frame_pre` 5.5–6.6 ms a frame on the stress model with no liquid – for the Coolant lane.
- The prototype's hull does not ride the waves; its shader is not tuned like the app's (colours of Harbour / Fjord / Lake
  differ little from above – they show under water and through the cut-away).
- High (4.5 GB) needs a shorter loop or DWAA (~1.5 GB expected); the bake is single-core in the prototype (helpers expected
  to divide it by the cores).
- Nothing measured on a graphics card or a phone. The example tools' pages refused here: Blender's manual (Ocean modifier),
  cgchannel.com, gumroad, netlify (listed in `research.md`) – the lead may fetch them.
