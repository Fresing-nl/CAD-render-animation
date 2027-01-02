# 1047a · Plants that bend

[Five films](../../1047_page/a/README.md) · [Progress with pictures](PROGRESS.md) · [Sources](REFERENCES.md) · [Code map](../../layout/1047a.md)

For the lead's review on `task/1047a-plants-that-bend`, from `origin/task/1043e-green` at `d22f37f91`. The branch has the app changes, checks, guide, compatibility fields and What's new. No version change. No push to main, including its task list. At the main check, 1041f had yet to land. The lead still has the integration check after that change. Every push used `[skip ci]`. Full CI waits for the owner's answer. Nothing queued or merged.

The brief names GPT-6.3 Astra · High. This session identifies itself as Codex based on GPT-6. I can't verify the exact picker name or effort from here. High is appropriate for the geometry, crash investigation and saved-film checks.

## Where to look

In **Outdoor → Real place → 4 Make**, include trees and undergrowth. Try **Plant sway** while paused, then play. It starts at 35% on new backgrounds. A scene without weather channels gets a light 2 m/s breeze. An explicit calm stays calm. **More → Bend on contact** starts on and takes effect on Build. Rebuild after changing the movement. Stop clears the map. Existing saved plant groups keep their old nodes until the place is made again.

The five draft films use the app's evaluated Blender triangles with simple lighting from a separate software preview renderer. The [scene script](../../1047_page/a/pictures.py) lets the lead render any frame or the sequence in Blender. For example, from the repository root with the app's Blender Python, run `python tasks/1047_page/a/pictures.py /tmp/1047a reed 1 240`. The preview renderer is separate from the repository. The cost check below uses Cycles.

All five films are ten seconds, 240 frames at 24 fps, H.264. The page has 480 × 270 copies. The clips repository has the 640 × 360 copies on branch and in folder `1047a`, commit `171ba1e`. All scenes use invented surroundings and the excavator uses the public soil example.

## What moved

- The Blender-free [motion rules](../../../fresing_render/core/plant_motion.py) give the stem rates, travelling front, shelter, contact and recovery in metres and seconds. I looked at photos, a botanical plate and films before drawing. The [sources](REFERENCES.md) separate published measurements from choices for these plants.
- Geometry Nodes read the scene's weather direction and strength. A front travels at 3.1 m/s. Building bounds and cells of trees give shelter. Near buildings the available swing also accounts for the crown radius. Stems, boughs, twigs and leaf edges move at different rates. The leaf turns around its rib to show the existing pale underside. Reeds, grass, hedges, conifers and palms have distinct responses. Bare winter shapes keep their branches.
- All three levels use the same phase at the root. Close bending fades with distance into 1043e's cheaper rotation. The generator still picks the shape at Make. Remaking a place at another detail can change the silhouette.
- Build samples the film about 12 times a second. It sweeps part bounds between samples for machinery, wheels, loads, people and props. Cables use consecutive rings of the tube. Grass recovers slowly after one pass and stays down after a second. A track suppresses plants to leave the soil marks clear. This uses the track footprint, without reading the deformed soil. Woody stems spring back. Nearby rotors, exhausts and fast vehicles give a local push based on tags or names, speed and distance.
- Only affected plants get rows in a hidden mesh. Scene time selects and interpolates the rows, with no new Python playback handler. An earlier attempt to animate large arrays of vector attributes crashed Blender intermittently on frame changes. After switching to the static map I stepped through all 240 frames of the built excavator film three times without a crash.
- The helper has no machine part identity. No changes to clash, parts lists, model update or web export. The page and guide say that the 3D web page leaves this motion out.

## Two independent looks at movement

A read-only reviewer who did not draw the plants compared sequences from all five films with real grass and tree footage in two rounds, using sampled frames and frame differences across the ten seconds.

1. The ground edge and shading distracted in the drone view. The load and excavator were small, the distant leaves too prominent and the crowns too quiet. I extended the ground, adjusted preview shading and framing, set the far trees back and strengthened the crown motion. I reduced the ripples and made pressure follow the descending load. A side limit keeps neighbouring tips outside its box.
2. The motion read more clearly. The reviewer still picked up a three-frame pulse in the wood. At 24 fps a uniform 8 Hz turn repeats every third picture. I reduced the turn and spread it across 6.7–9.3 Hz. In the last 80 frames of the wood crop the share around 8 Hz fell from 28.3% to 7.1%. Some fine leaves still shimmer. The hedge's return is subtle on a phone and the load enters from the top of the frame.

## Local checks

Linux, Blender 5.2.3 Python, four CPUs available by quota. **249 passed**, 32 Blender deprecation warnings. Six new tests. The first run failed to import the missing motion module. A separate paused-frame check then caught the driver staying at zero when the slider moved. Tagging the scene fixed it. The regression test now checks the evaluated movement and switching contact off again.

```sh
python -m pytest -q tests/test_plant_motion.py tests/test_green_close.py \
  tests/test_green_plan.py tests/test_compat_fields.py tests/test_real_place.py \
  tests/test_soil_app.py::test_a_jump_shows_what_playing_shows \
  tests/test_soil_app.py::test_stop_puts_the_smooth_ground_back
```

- Repeated jumps give the same vertices. The tests check a fixed foot, a distant instance, calm, shelter, passes, air, saving and reopening a built contact, rebuilding for tracks and clearing. At paused frame 9 the X component of the tilted vertical was 0, 0.0531 and 0.1061 at zero, half and full sway. See the [frozen pictures](slider.jpg).
- In the reed scene the first check found tips entering the load. After adding the side limit, zero of 154,724 plant vertices per frame were inside the orange box in all 240 frames, including instanced plants. This checks vertices against that box. Faces and other shapes can still intersect.

## Cost beside the machine

[Benchmark](../../1047_page/a/bench.py) on the same saved Draft import of the public stress scene, 11,228 placed parts. Run the script from each checkout with the same folder containing `stress.blend` and a different label. Each run adds 160 grass clumps and 24 reeds, a fixed camera and a 6 m/s wind. 1047a uses full sway. The two runs were sequential.

| Median or file size | 1043e | Final 1047a | Ratio | Limit |
| --- | ---: | ---: | ---: | ---: |
| Cycles picture | 4.370 s | 4.541 s | 1.039× | 1.10× |
| Frame evaluation | 30.44 ms | 34.23 ms | 1.124× | 1.25× |
| Uncompressed project | 109,642,381 B | 110,238,756 B | 1.0054× | — |

The final picture cost rose 3.9%, below the 5% threshold for a little wind by default. Timings vary. An earlier pair before the last refinements gave 4.699 and 4.161 seconds. Each picture figure uses five warm frames after one warm-up, Cycles CPU at 640 × 360, four samples, denoising, persistent data and motion blur off. Playback here measures 120 frame changes after 11 warm-ups, excluding screen drawing. Both saved projects and pictures were written. Blender could not write desktop thumbnail cache files in this environment.

## Checks left for the lead

- Try Undo and redo from the panel, reopen a pre-1047a project and check the web export, parts list, model update and clashes in the integrated app. I checked the controls in Blender Python without a graphical panel capture. I did not exercise those workflows end to end on a desktop or test Windows or GPU playback.
- Try thin or diagonal parts, several obstacles at once and slopes. The map uses swept boxes, one nearest side and a floor at each root. It can leave gaps or miss an intersection. The shelter model picks the strongest screen. It does not resolve airflow around each obstacle.
- The two contact films show the excavator and a suspended load. Machine air has numerical checks. Separate full scenes with people, wheels, a dragged cable, rotor, exhaust and lorry remain unverified. Their recognition depends on scene tags and part names. Measure Build, file size and playback again for dense moving contact. The stress benchmark measures wind beside a stationary model.
