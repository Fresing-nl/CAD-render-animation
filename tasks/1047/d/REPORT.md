# 1047d · The farm, far off

**Meant to reach** &nbsp; A working meadow behind the machine. Cattle that read from about ten metres and sheep that keep their footing on a dike.

**Reached** &nbsp; [Two ten-second films](../../1047_page/d/README.md), two rounds of independent comparison, and cows, sheep, horses, a dog by request and birds behind a plough in **5 Scene & Render > Life**. Life starts off.

**Not part of it** &nbsp; These are background animals. The ten-metre drawing is for your judgement. Client view, lifting plans and the 3D web page leave the animals out.

**Next** &nbsp; Please look at the rising cow at 2½ seconds and the sheep crossing the slope. The lead handles the queue and merge after your answer.

[Progress](PROGRESS.md) · [Photos, drawings and film](REFERENCES.md) · [Ten-metre study in Cycles](cow-final.jpg) · [Guide](../../../docs/guide/100-scene/116-farm.md)

## How it works

* Branch `task/1047d-farm` from `origin/task/1047b-birds` at `6e03f2464`. Discovery, Life controls, safety checks and playback still belong to [1047b](../b/CORE.md). The farm supplies new modules. The drawings and frame tables need only Python and NumPy. They are available to the game.
* The cow has a broad muzzle, nostrils, ears, a shaped chest, knees, lower joints and hooves. She grazes, looks up, walks, rests, gets up hindquarters first or lies down using the reverse of the rise. The rise takes an estimated 3.2 s. The camera must stay at least 10 m from each land animal's origin. The nearer mesh is used for the whole shot if the animal comes within 34 m.
* The field can be a real place's numbered meadow fence runs or a closed fence on grass. We test every route against the boundary, roads, banks and terrain height. On an even slope, each planted foot moves back through the pose by exactly the distance the body moves forward along the tangent. We skip rough paths, including crests, deviations from the tangent over 18 mm at cow scale, and grades over 45%. A small or uneven field may stay empty.
* For a dog, put a Blender Empty named **Farm dog** inside the field and leave **Dog at marker** ticked. It takes the marker's heading and position at the start. For crows and gulls, move a mesh named **Plough** or **Plow** on grass or mud. The first matching implement needs at least 2 m of net travel. The list can exclude either bird or the whole group.
* The farm reads the model a second time without terrain tiles. They can otherwise share one large obstacle box with STEP parts. This costs time during Build. The shared Life planner tests the camera, subject, moving obstacles and spacing over the shot. Blender's Scene Time selects instances from saved tables. There is no Python playback callback.

## Looking at movement

I looked at the linked photos, drawings and motion before drawing. The independent read-only reviewer compared the full ten seconds of both studies against real footage in two rounds. I made the changes.

| Film | First look and repair | Second look |
|---|---|---|
| [Meadow](../../1047_page/d/meadow.mp4) | Markings moved over the rising cow. Fixed them to the skin and staggered her forelegs. Moved the walker deeper into the field and raised the camera to clear the beacon at 3.65–4.15 s. A grazer now lifts her head. | The coat holds and the lorry stays clear. The forelegs briefly line up near 2½ s. |
| [Dike](../../1047_page/d/dike.mp4) | Separated two sheep that met in projection at 6–7.2 s. Added a pause between bites and a look up. | Feet hold on the slope and the walkers read separately. The feeding sheep stay in place longer than in the Elbe film. |

The clips are directed 3D motion studies with simple scenery. [film.py](film.py) uses the farm meshes, tracks, terrain checks, clearance tests and the app's public truck. I chose the starting positions, timing and cameras. [stage.cpp](stage.cpp) draws triangles and shadows on the CPU. They show the movement under preview lighting. An automatic Build chooses its own group. [study.py](study.py) draws the closer views in Cycles. The earlier pictures in Progress show earlier drawings.

Both H.264 films are 800 × 450 at 24 fps with 240 frames. The same bytes are on [the clips branch](https://github.com/Fresing-nl/fresing-render-clips/tree/1047d/1047d) at `b47c81a`. Both played on the local page in Chromium at 390 px width. The real films stay at their sources.

To reproduce the studies from the repository root, use a work folder and the project Python environment with Blender, Pillow and FFmpeg available.

```sh
mkdir -p "$WORK"
g++ -O3 -std=c++17 -shared -fPIC tasks/1047/d/stage.cpp -o "$WORK/stage.so"
python3 tasks/1047/d/film.py "$WORK" meadow all
python3 tasks/1047/d/film.py "$WORK" dike all
```

## Cost beside 11,228 public parts

Linux, Intel Xeon Platinum 8573C, Blender 5.2.3 LTS. One part moved over 240 frames at 24 fps. Same terrain, fence, camera and lighting in both projects. How much 45, nine animals across cows, horses and sheep. Building the table took 63.72 s in the timed run.

| Measure | Off | On |
|---|---:|---:|
| Frame change | 38.2 ms (26.2 fps) | 51.8 ms (19.3 fps) |
| Frame change range | 26.5–56.6 ms | 33.9–80.8 ms |
| Cycles CPU still | 7.49 s | 7.60 s |
| Still range | 5.90–8.43 s | 6.97–7.87 s |
| Compressed project | 8.473 MB | 10.121 MB |

The median frame change took 35% longer with the herd, below real time at 24 fps. The 0.10 s difference in still time is smaller than the variation between runs. The compressed file grew by 1.65 MB.

* [cost.py](cost.py) uses the public stress project made with [0806](../../0806/cost.py). [paired.py](paired.py) then opens the two saved projects in order off, on, on, off with no other test jobs running. Each open warms up with 16 frame changes and one render. We time two more sets of 16 frame changes and a render at frames 51 and 99. The table gives medians of four measurements per setting. Playback measures evaluation without viewport drawing. Cycles uses four CPU threads at 480 × 270 and one sample.
* The shared machine varied considerably. The first comparison of these same nine animals while other checks ran gave 129 and 288 ms per frame and 13.46 and 25.62 s per picture. Use the paired run above for comparison. No Windows or GPU timing.

## Checks and handoff

* The combined Life, Blender, function and guide source run passed 63 tests. The expanded farm selection passed 19 Python checks and two Blender checks, including mapped meadow fences, road, ditch, repeatability, a requested dog, an animated STEP plough and bird exclusions. Actual sole vertices held on sloping terrain for cows, horses and sheep at 24, 30 and 60 fps.
* [Undo and Redo](undo.py) restored the same 11 animals at frame 21. Save, reopen and Build reproduced instance positions. The part list stayed unchanged and clash ignored the displays. The shared Life checks passed for client hiding, web selection and lifting picture protection.
* The meadow PC check passed on the test crane. Three tour checks, both guide and app search checks and nine function and list checks passed. The built 37.5 MB guide opened at the farm heading. No new panel or operator. The Scene function entry and guide question go in the existing lists. The three regenerated test snapshots include the birds inherited from 1047b and the farm.
* Every push carries `[skip ci]`. No full run, queue or merge. Main and its task list are unchanged. The lead handles integration.
* The brief asks for GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6. It exposes neither the picker label nor the effort. High fits the geometry and movement checks.
