# 0396 – Study + prototype (findings only): Sea round 2 – ocean types, every wave control, speed

**Who:** worker · **Status:** open · **Branch:** `task/0396-study-sea-round-2` (branch only, `[skip ci]`)
**Started by:** lead, 29 Nov 2026 (owner 01:27: "I want the different presets options + full adjustability from wave
time, height and variability and such … and great optimization"; example he named: OceanLab) ·
**Model:** Opus · effort High
**Area:** none on `main` – findings, measurements, throw-away prototypes and a pick page on the branch
(`tasks/0396/`, `tasks/0396_page/`). Read-only: the Sea lane (`core/sea.py`, `blender/surroundings.py`,
`core/vessel_motion.py`, `blender/vessel_work.py`, `blender/sea_view_cut.py`, `paths_sea.py`), the 3D page's sea
(`web3d*.py`, `web/fr_page.js`), the studies **0312** (vessels on the sea: floaters, hits, shore waves, under water)
and **0311** (surroundings maker, M5 water) on their branches.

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

- [ ] Report with A–G, measurements (machine + model named), the ranked build tasks, open points
- [ ] Prototypes and numbers in `tasks/0396/` (README, scripts, `results/` JSON); the pick page in `tasks/0396_page/`
      (index.html + img/), checked in a browser at phone and desktop width
- [ ] No app code on `main`; branch pushed with `[skip ci]`; TASKS.md row on `main` set to "done – findings" with the
      branch name (a `tasks/`-only push, no version)

**Running beside it (wave 29 Nov):** code tasks 0387–0395, 0376, 0378, 0382 (the 3D page's light – read only),
0357, 0361, 0363, 0381a; 0377 merging; 0386 CI. This study changes nothing on `main` but its TASKS.md row.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
