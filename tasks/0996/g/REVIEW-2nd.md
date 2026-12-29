# 0996g – Cable contractor | GPT-6 | 29 Dec 2026

**I can show touch-down. I cannot continue that cable into a trench.** In the guide, “From the ground into the ground” rules out “into the sea at one end” (docs/guide/090-motion/060-cables.md:422–427). “Show the ground in the cut-away” exposes parts already below the bed (617–624). I would have tried that first. It promises no burial. This is a missing connection between the two jobs.

## From empty on b08287acd

Linux, Blender 5.2.3 module. Times are seconds spent by the app, excluding reading and typing. Public test_sea.step stands in for the ship’s working end.

1. 1.845 – Import, Draft. “Imported test_sea.step”.
2. 0.585 – Simple, Sea, water level 2 m, depth 15 m.
3. 0.349 – Moving waves, Hs 1.5 m and Tp 7 s. Sample work conditions only. No site or dated forecast supplied. Replayed the sample's Read CAD, Into the sea, 20 m layback, 40 m already laid and 60 m/min for one second. “Ø 120 mm, 14.14 m” on reading CAD. Touch-down 20 m aft of the departure point.
4. 0.562 – Cut-away behind the stern, Show the ground in the cut-away, oblique camera above water (30 mm), Fit to the camera. “The cut-away fits the camera: it sees the touch-down”.
5. 0.195 – Build, vessel speed with the lay. 26 frames, no warnings. At this point **From / into the ground** still offers “The first cable” and “Cable from the ground…”. Its first prompt asks for a wheel. This starts another cable even though I already have one selected (fresing_render/blender/ui_paths.py:779–783, ui_paths_ground.py:30–42, ops_paths_ground.py:61–69). Panel wording checked at source.
6. 16.189 – Save Film and render 26 Cycles pictures, CPU, 256 × 144, one sample. 0.163 – Join externally with FFmpeg. lay.mp4 reads back as 26 frames at 25 fps, 1.04 s.
7. 0.006 – Check both ends of the shot. Laid length 40 → 41 m. Cable end X −61.288 → −62.288 m, centre 24 mm **above** the bed both times. Hs and Tp held. The first and last pictures show waves and the yellow line against a dark open section. Removing the soil under the line makes it look suspended. I would keep the bed closed for the lay and label a separate burial illustration.

No Windows clicks, field weather verification or engineering depth check. The module replay used the public sample setup and camera. Effort setting unavailable. The short run was enough to distinguish exposure from burial.

## Five things that would help most

1. fresing_render/blender/paths_sea.py – Continue a laid length down to a chosen cover behind touch-down.
2. fresing_render/blender/ui_paths_ground.py – Say “Starts a separate cable” when a sea cable is selected.
3. fresing_render/blender/sea_cut.py – Offer a section beside the cable that leaves its support visible.
4. docs/guide/090-motion/060-cables.md – Show water only, soil removed and actual burial side by side.
5. docs/guide/100-scene/030-surroundings.md – Give a dated forecast example including site, direction and when the values apply.
