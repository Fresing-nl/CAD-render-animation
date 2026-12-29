# 0996k – Three films, 6,000 parts and a power cut

**First bad guess – can I leave this running?** “Memory first” says about five times the saved file. My 1,669,658-byte project suggests 8 MiB. Eleven seconds into the run Linux showed the renderer alone at 1,102,024 KiB resident (ps RSS, includes shared pages). The open app had 777,288 KiB. Do not budget from that file size. For the open project the app actually uses its own current or peak memory. Other projects get a file estimate plus overhead. See `docs/guide/120-queue.md:36–38` and `fresing_render/blender/queue.py:2140–2144,2156–2174`. No out-of-memory failure observed.

## Route and elapsed seconds

Main `7583cd9ea`, Linux, four CPU cores available, GPU disabled. Blender 5.2.3 through bpy with the real background runner. Times are operations, excluding typing. Short clips compress the night into a retry I can check frame by frame.

1. Made a disposable STEP in 0.09 s, 60 rows of 100 identical blocks. Empty project and extension 3.51 s. Import STEP at Draft 3.49 s, 6,000 blocks plus floor.
2. First row on a vertical pivot, oblique camera, CPU and Draft, output folder 0.65 s together. Three MP4 animations at Preview, 25 fps, five frames each. Rotate out by 10°, 25°, 40°. Build took 0.48, 0.43 and 0.41 s.
3. Save as Rack 0.10 s. In 7 Render queue use **Animation** for each, 0.005, 0.002 and 0.002 s. **Start queue** 0.067 s to launch. “Building the animation” then “Rendering picture 1 of 5 – reading the model”.
