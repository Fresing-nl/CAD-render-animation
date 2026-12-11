# 0597 piece U – the camera under water (state: final, phase 2 done)

Prototype on the app's own scene: `setup.py` (the test vessel `test_thrusters.step`, floating, waterline z = 0, open sea,
Low quality, water depth 10 m) + `underwater.py` (added at run time; no app file changed). Pictures:
`render_phase2.py` (the set below, one core) – `render_final.py` is the bigger 2560 x 1440 set, not run. Notes and numbers:
`NOTES.md`; times: `results/renders_final.json`. All renders: Cycles on the processor, 1 thread on core 0, denoise, frame
36 (1.5 s), JPEG quality 88. Options: "water body" = the volume on the sea's sheet + glass seen from below + the haze
gradient + the far wall; caustics = the light net on things under water; specks; shafts = light shafts; dome = the split
shot's lens dome.

| File | What it shows | Camera | Sea · clarity | Options | Size · samples | Render |
| --- | --- | --- | --- | --- | --- | --- |
| `img/today_hull.jpg` | today's app under the hull: black surface, seabed and hull lit as in air | 4.4 m under | North Sea · – | none (today) | 1920 x 1080 · 16 | 343 s |
| `img/under_hull.jpg` | the same view with the water: Snell's window, the hull mirrored in the surface, thrusters in the haze | 4.4 m under | North Sea · 12 m | water body, caustics, specks | 1920 x 1080 · 16 | 638 s |
| `img/split_day.jpg` | half above, half under: hull above, thrusters + rippled seabed with caustics below | lens on the surface (2 cm under) | North Sea · 20 m | water body, dome, caustics, specks | 1920 x 1080 · 16 | 422 s |
| `img/split_today_640.jpg` | today's app at the same split camera: a black band (the surface from below), seabed as in air | same | North Sea · – | none (today) | 640 x 360 · 16 | 35 s |
| `img/under_bed.jpg` | the dancing light (caustic net) on the sand, the hull's shadow on the seabed | 5 m under, looking down | North Sea · 12 m | water body, caustics, specks | 1920 x 1080 · 16 | 631 s |
| `img/under_shafts.jpg` | looking towards the sun: light shafts, Snell's window | 4 m under | North Sea · 12 m | water body, caustics, specks, shafts | 1280 x 720 · 16 | 540 s |
| `img/clarity_4.jpg` / `_12` / `_30` | the hull view at three clarities (4 m: nothing left at 6–8 m) | 4.4 m under | North Sea · 4 / 12 / 30 m | water body, caustics, specks | 640 x 360 · 16 | 74 / 70 / 76 s |
| `img/tropical.jpg` | the hull view on the Tropical type: turquoise water | 4.4 m under | Tropical · 30 m | water body, caustics, specks | 1280 x 720 · 16 | 278 s |
| `img/under.mp4` + `under_poster.jpg` | from 3 m under, up through the surface into the split view | 3 m under → surface | North Sea · 12 m | water body, dome, caustics, specks | 480 x 270 · 12, 48 frames, 12 fps (4 s), 69 kB | 1600 s (33 s a frame) |

`img/trial_*.jpg`: the trials of phase 1 (NOTES.md says which shows what).
