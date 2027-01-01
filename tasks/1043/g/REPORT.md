# 1043g · Great bridges close by

[Owner's page](../../1043_page/g/README.md) · [Progress](PROGRESS.md) · [Dimensions and sources](REF.md) · [Independent comparison](COMPARE.md) · [Handover](API.md)

Built on `task/1043g-bridges-close` from `origin/task/1035z-whole-world` at `9f42aee40`. The branch is for the owner's look. All commits carry `[skip ci]`. No full run, queue or merge.

## What to look at

The twelve kinds keep their original plans. Walk past the lamp and look down the rail. At the tower follow the opening onto the landing. Look under the outer edge for the drain outlet, cable tray and inspection platform. Compare the pinned hanger feet with the first round and follow the strands into the jacket. The four moving bridges show their machinery separately. The last two pictures show the openings from 30 m and above.

The work started with 30 photographs from nine countries, a Swedish stay section, three diagrams and road and rail details. The independent picture reviewer ranked twenty differences in ten pairs before the build. Only links to the references are stored here. Two passes on the pictures led to changes.

* The feet of the paired hangers needed room for the pin and backing plate. The shoes now enter the beam, with two webs beneath them. Hangers follow the actual suspension cable at each detail level and the actual lower chord of a deep lattice arch. An older arch has rigid members at the hangers.
* One expansion strip vanished uphill, the access door faced the cut corner of the tower, and two overlapping skins left a sharp edge on the cable boot. The strips now follow both slopes, both doors follow the inner face of the leg and the flared boot and jacket use one continuous surface.

The shared deck adds feet, spacers, sleeves, reflectors, bolted or riveted splices and welds. Bearings have anchor plates, studs and pads. Shipping boards have brackets. The gantry has a track with rollers, a ladder, side rails and a bird wire. The opening kinds add trunnion covers, pivot hardware, counterweight straps, rope ferrules, guides and a roller race. Fender piles have caps and fasteners. The keeper's room has a sill and dark inner core.

## Choices and limits

* The pictures show invented places, with the app's Cycles renderer, sky and sun. Morning is 18°, noon 58° and grey is overcast. The camera exposes for the fittings in deep shade. The two sides of each comparison use the same camera and light. The age rows keep the bridge, country and light fixed, changing condition from 0 to 0.5 to 1. The ground and water are omitted in the small age views.
* Map paint names use the existing palette. A local colour takes precedence. The country and period defaults are visual guesses, including the oval handrail in NL, BE, DK and SE, reflector colours, and paint on older steel and on Dutch and Belgian moving spans. Construction year selects rivets independently of repainting.
* The finest fittings belong to their parent mesh so the existing keys, removal, remake and opening motions still apply. Normal and far spend fewer faces on fittings. A long straight sweep omits redundant sections on a constant grade. Real place uses near for Long bridges unless the plan specifies another level.
* This is visual modelling. The fasteners, strand count and welds are representative. The keeper's room has no fitted interior. The gantry is stationary. Very long decks simplify the post bases and trays. The pipes and trays are for fixed road decks, with the historic viaduct excluded. Tower access is shown on stayed spans up to 600 m with legs over 6 m high. Some steel, timber and old tower bases still look clean. See the age strip for the particularly slight change on the timber drawbridge.

## Edges

No boundary between grounds was added or moved. The road and ground handover is unchanged. For the manufactured curves below I measured the longest chord and the largest deflection between adjacent chords at near detail. The rail figures are cross sections, with smooth shading along the rail. Straight cut plates, kerbs, the flats of nuts and deliberate right angles remain straight.

| Sample | Longest segment | Largest turn |
|---|---:|---:|
| Main suspension cable, 1,400 m span, 96 divisions | 15.690 m | 0.476° |
| Steel box arch, 117.8 m span, 48 divisions | 3.154 m | 2.191° |
| Oval handrail, 84 × 73 mm | 25.96 mm | 41.00° |
| Round handrail, 73 mm | 22.56 mm | 36.00° |

[Along the rail](../../1043_page/g/rail.jpg) · [Across the road joint](../../1043_page/g/joint.jpg) · [Along the tower](../../1043_page/g/tower.jpg)

## Verification

The project Python with Blender 5.2.3 on Linux CPU passed 226 checks together, with 122 warnings. The final change to the jacket also passed seven targeted checks of stayed bridges and tower access. No Windows or GPU run. No new test file.

```sh
python -m pytest -q tests/test_bridge_{plan,build,pieces,place}.py tests/test_joined_place.py::test_bridge_is_not_a_machine_and_remake_cleans_up
python -m pytest -q tests/test_bridge_build.py -k 'stayed or tower_door'
python tools/bridge_close_page.py /tmp/bridge-views
WIDTH=352 SAMPLES=3 python tools/bridge_close_page.py /tmp/bridge-views ages
```

This covers all three levels on 21 examples, shipping clearances, the 1,400 m budget, ten awkward maps, twenty generated maps, the world check and remake. The collision check visits 30, 45, 60, 80 and 100 percent on all eight moving examples at normal and near detail. It found two lift guide contacts. Moving the guides 12 mm cleared them. The check allows bearing contact and excludes stretching ropes. It samples the motion, so it cannot prove continuous clearance.

For the old views, use the same picture script by absolute path from the base checkout. The page uses widths of 768 and 856 px for the close views. All 60 JPEGs are below 100 kB each.

## Price of a square kilometre

The same [invented mixed square](../../1035/z/COST.md) with one truss, built in fresh processes one after the other on a four-core Linux quota. Compare the joined world at `9f42aee40` with the branch at `4005dda13`. The later jacket change only affects a cable-stayed bridge. The 1035z cost camera uses its own fixed benchmark lighting for both sides. The owner pictures above use the app sky.

```sh
python tasks/1035/z/views.py whole /tmp/square 1000
```

| Measure | Joined | 1043g | Ratio |
|---|---:|---:|---:|
| Make, seconds | 56.80 | 54.69 | 0.96× |
| Peak process memory through Make, KiB | 2,672,716 | 2,754,416 | 1.03× |
| Saved scene, bytes | 12,400,200 | 13,225,583 | 1.07× |
| One picture straight after saving, seconds | 6.44 | 14.95 | 2.32× |

The first picture in this run exceeded the 1.2× target. In an earlier development pair, Make was 41.19 and 49.61 s (1.204×), peak memory 2,760,736 and 2,683,664 KiB, saved size 12,399,744 and 13,225,598 bytes, picture 8.44 and 9.28 s (1.10×). Elapsed time varied enough to warrant measuring the same pictures repeatedly.

To separate picture time from building and saving, reopen one of the two saved scenes before each frame, with the app registered. Use the same camera as `views.py` at (−590, −930, 1220) looking at (0, 0, 10). Time only `bpy.ops.render.render(write_still=True)`, including JPEG output. Each frame uses Cycles at 640 × 360, three samples and denoising. Run in pairs, reversing which scene goes first.

| Reopened scene | Four picture times, seconds | Median, seconds |
|---|---|---:|
| Joined | 8.28, 7.62, 7.25, 7.36 | 7.49 |
| 1043g | 8.59, 7.88, 7.82, 7.46 | 7.85 |

The median picture took 1.05× the original time. Each of the eight pictures matched the corresponding first render pixel for pixel. The repeated comparison is within 1.2×. The slower first render after Make remains a risk on this machine.

## For the world

* The only join change is the named Long bridges call in `maker_world_parts.py`. No new button, saved field or version. The joined world's no-version instructions apply. The branch contains the note, sources, progress, page and report. No direct update to the task list on main, as the start message authorised this branch only.
* 1041f still showed as running on main at `1a0f69da1`. The joined world was not yet an ancestor of main. The lead handles integration. Verify the default bridge detail and the place remake check there.
* 1037i2 was still open. Keep the existing shared steel wear and bridge material controls for now. Compare them with 1037i2 at the same three ages before replacing the wear. No separate shader collection per age or bridge.
* The brief calls for GPT-6.3 Astra · High. This worker identifies as GPT-6 Codex. The exact picker variant and effort are unavailable here. High was appropriate for the geometry, motion and image comparisons.
