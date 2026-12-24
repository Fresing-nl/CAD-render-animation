# 0819 – Big woods stay quick: far trees in simpler pieces, in the 3D view and in renders

**Who:** worker · **Model:** Opus · effort High (performance work) · **Status:** done, queued for the merge train · **Branch:** `claude/laughing-davinci-ytls42`
**Started by:** lead, 22 Dec 2026 (owner: trees for areas made from satellite data "need to be well optimized"; study 0799 idea B, its tasks 3 and 4; study 0636 R6, the woods part)
**Area:** new `core/scatter_cells.py`, new `blender/maker_scatter_view.py`, small hooks in `blender/maker_scatter.py`; PC check (Heavy line)
**Not:** new plants (0818) · the land out to the horizon, roads and buildings far away (0636 R6) · skipping what is behind hills (0799: not worth it)

## Goal

A square of 2 km with a million trees turns in the 3D view about as quickly as the machine alone, and a render of 25 km² of wooded land fits in the memory of a normal PC.

## Background

- **0799 proved it in the view** (test machine without a graphics card, 1 million plants on 2 km, machine of 11,228 parts): 2.6 – 3.1 s a picture today, **0.75 – 0.93 s** with three steps by size; without any plants 0.63 – 0.71 s. With 100,000 plants there is little or no gain, so it must switch itself on by the number of plants.
- Its way: near = the app's plants; middle (under 40 picture points) = 8-triangle crowns, one mesh per 64 m square; far (under 12 points) = one surface over the tree tops.
- **Its weak spot:** from high up the far wood was smoother and darker, and its edge showed.
- **Renders:** a million single trees cost about 1.7 GB; 25 km² with 2.2 million trees took 5.4 GB; 100 km² did not fit in 14 GB (0636, section 4).
- Prototype: branch `claude/cool-newton-illkzk`, `tasks/0799/proto/`. Take ideas and code from it, never the branch.
- The owner's graphics card is **not measured**: 0799's kit waits for his run. If its numbers are there when you start, use them for the switch points.

## Do

1. The squares: which plant is drawn how, worked out per square; only changed squares again (paint, a building moved, water).
2. The far surface with the right colour and speckle: it takes the kinds' own colours and their shares (0818a), and light and shade of the crowns.
3. No edge to see: neighbouring steps overlap and thin out into each other. A slow fly-over of 10 s, looked at frame by frame.
4. The same steps in Cycles: near trees whole, far trees as squares, further as the surface. Shadows and reflections of a wood that is outside the picture stay.
5. It switches itself on by the number of plants and the size of the site; nothing to set. Walking through the scene must not stutter: spread the work over several pictures.
6. Nothing of it is saved in the project.

## Done when

- [x] 0799's table again (100,000 and 1 million plants, 260 m and 2 km), before and after, machine named
- [x] memory and time of one render at 1, 4 and 25 km² of wooded land, before and after; **aim: 25 km² under 3 GB**
- [x] a small site looks and costs exactly as before
- [x] pictures and the fly-over for the owner's OK (24 Dec 2026)
- [x] a Heavy line, so the owner's PC check says what his card does
- [x] `changes/0819.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**State (24 Dec 2026): done.** The owner said OK to the pictures and the fly-over; `main` (0.2.663) merged without a conflict,
the `[full run]` green (the second: a test of another task depended on its order, see Tests), queued for the merge train. Notes on the new modules: `tasks/layout/0819.md`.

**What it does.** From 60,000 plants on a site of 500 m or wider, by itself: far trees are not drawn one by one any more – a
few stand for many, each a little wider. In the 3D view the plants stand in squares of ground, each square one mesh, worked
out for where the eye is; walking works out the most wrong squares first, a few at a time; turning works out nothing.

**One thing differs from the brief: there is no "surface over the tree tops".** 0799's weak spot (smoother, darker, a visible
edge) comes from that surface. Fewer, wider trees keep the cover, the height, the colours and the speckle by themselves –
also of the regions' plants (0818a) – and there is no line where one way ends and another begins. It costs about as few faces.

**3D view** – web test machine, 4 cores, **no graphics card**, machine of 11,228 parts, ms per picture (middle of 4 – 8):

| Site · plants | Seen from | Without plants | Before | Now |
| --- | --- | --- | --- | --- |
| 2 km · 1,000,000 | standing | 1,049 | 3,437 | **1,319** |
| | high up | 1,044 | 4,514 | **1,301** |
| 2 km · 100,000 | standing | 949 | 1,165 | 1,042 |
| | high up | 877 | 1,403 | 994 |
| 260 m · 100,000 | standing | 897 | 1,174 | as before (a small site; the new way would give 1,256) |
| | high up | 850 | 1,303 | as before (the new way: 1,153) |

260 m · 1 million was not measured: such a site stays as it is. Making the squares of 1 million plants: 1.7 s, once. All
squares for a new eye: 0.3 s; a walk of 25 m: 0.2 s, in pieces of ~25 ms (the longest seen in the real app: 47 ms). The
program's memory: 4.7 → 4.1 GB. A brush stroke over 500,000 bushes: 120 → 80 ms. A click or hover ray through ~800,000 plants:
190 → under 1 ms (25 ms the first time in a square).

**Renders** – same machine, processor, Cycles 960 x 540, 16 samples, trees + conifers + bushes; memory = the whole program's peak:

| Wooded land | Plants | Seen from | Before | Now |
| --- | --- | --- | --- | --- |
| 1 km² | 145,621 | standing | 9.9 s · 2.50 GB | 9.7 s · 2.54 GB |
| 4 km² | 589,713 | standing | 9.3 s · 2.70 GB | 11.5 s · 2.70 GB |
| 4 km² | 589,713 | high up | 16.6 s · 2.23 GB | 16.6 s · 1.94 GB |
| 25 km² (¹) | 2,219,094 (0636's number) | standing | 11.9 s · 3.42 GB | 9.1 s · **2.98 GB** |
| 25 km² (¹) | 3,700,722 | high up | 46.8 s · 5.87 GB | 20.0 s · **2.78 GB** |

(¹) Ground with a point every 5 m, as in 0636. "Before" = the woods drawn to the edge of the ground; the app of today stops
them 2 km from the camera and shows bare land behind (then 27.6 s · 2.91 GB). **The aim is met, but not in every case:**
25 km² with 3.7 million plants seen standing takes 3.36 GB – the detailed trees right before the camera (1 km² alone needs
2.5 GB). The app's finest ground on 5 km is a point every 2 m: that ground alone, without a plant, takes 4.8 GB (not this
task; 0863d should know).

**A small site is exactly as before:** 260 m, 11,944 plants, two pictures: 0 pixels differ from the app before this task, the
same time and memory (8.5 s · 1.98 GB; 9 – 10 s · 1.70 GB).

**No edge:** the fly-over (10 s, 100 pictures, 4 x 4 km, 2 million plants; `tasks/0819/flyover.mp4`): I looked at the
far band of all 100 pictures in a row and at parts enlarged 3 – 4 x, and compared all 99 steps in numbers – no step stands out (far
band: middle 5.0, largest 5.8 of 255; brightness never moves more than 0.4). The average colour of a render is within 0.3 %
of today's. Two light specks at the right are real gaps in the wood: picture 90 with every single tree drawn has them too.
Enlarged 4 x, the skyline of the farthest wood is a little more ragged than with every tree drawn. In the 3D view the far wood from high up is ~2 % darker than before.

**Nothing is saved:** Blender's "runtime data"; tests compare the file sizes and look for the names in the saved file.

**Found on the way:** a second Ctrl+Z took 17 s to put the woods right (now 3 – 5 s on this machine, without a graphics card).
A queued render draws no plants for a 3D view nobody sees (0.28 GB less). The times and memory above are from 23 Dec, before the merge of `main`.

**Tests:** `tests/test_big_woods.py` (84), `tools/ui_test_big_woods.py` (13 checks: walk, turn, brush, Ctrl+Z / Ctrl+Shift+Z,
save, open again), Heavy line `heavy.big_woods` (a million plants), `heavy.plants` draws its big step the new way. The
existing plant tests pass unchanged. GitHub: two lane runs, green, and
two `[full run]`s after the merge of `main`. The first (51620925012): 166 jobs green, one red on both tries – real-app
"Locations and Exports", not this task's code: "liftingmake" leaves its test folder in the settings file as the user's own
folders, and "locations" fails whenever the planner packs it after that test in one job (my new test shifted the packing).
Shown again on the web machine (6 of 13), repaired in `tools/ci_real_app.py` (17 of 17), with a test. The second (51629602546): green, all 168
jobs, ~55 min (GitHub was short of runners).

**Not measured:** any real graphics card – the owner's Heavy PC check says what his does. No independent tester (the brief
asks for none): the second AI's review after the merge.

**Model:** Opus · High, right for this one.

Pictures: `view_high.jpg`, `view_stand.jpg` (before | now), `render_4km2.jpg`, `render_25km2.jpg` (before above, now below),
`flyover.mp4`. Measured with `bench_view.py`, `bench_render.py`, `flyover.py`.
