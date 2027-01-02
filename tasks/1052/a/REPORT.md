# 1052a · Find a place and draw its boundary

2 January 2027 · `task/1052a-map-in-the-app` · [Progress and pictures](PROGRESS.md) · [Server choices](REF.md)

**Try it.** In Surroundings maker → Outdoor → Real place, open the map and read the separate permission question. Type a town and press Enter. Choose a result, draw the area, check the size and press Get the map. A link or coordinates still work with the viewer off.

**What travels.** Visible picture numbers and zoom go to OpenStreetMap. Only a submitted search goes to Photon. Both services see the IP address. These are light-use defaults. For regular use or an outage a company can set its own XYZ and Photon addresses. There is no automatic switch to a different recipient. The last view and at most 200 MB of pictures stay on the PC. The download of terrain data still has its own permission.

**Boundary shared with 1052b.** `core/place_shape.py` was pushed first at `b643dc552`. The project keeps the centre, width and depth as before. Empty `place_shape` means the old rectangle. A circle or anticlockwise outline is JSON, in metres east and north from the centre of its bounding box. The outline appears over the fetched rectangle. Trimming generated ground, streets and buildings belongs to 1052b.

## What we saw

An independent agent using only the screen searched for the invented Port Alder, panned, traced its harbour by hand and got the map in **82.8 seconds** from the first question. An input harness error required a restart before the timed trial. The trial used the actual maker window and simulated keyboard and pointer input.

The tester could not recognise the harbour in [the first check picture](trial-check.jpg). The local server had returned an unrelated village. I matched the test shoreline to the pictures and drew the selected boundary over the returned rectangle. On a second look the tester recognised the five corners and three piers and flagged missing buildings, the word “square” and the cropped pier tips. I corrected the example and wording. Compare [the guide example](corners.jpg) and [the fetched picture](check.jpg).

## Evidence and limits

Linux on AMD EPYC 9V74, four CPUs of quota, 16 GiB limit, llvmpipe for the window. All locations in tests were invented. Local checks used no live providers, Windows installation or hardware GPU.

- Blender 4.3.2 at 1920 × 1080 under Xvfb, source add-on, loopback servers. The scratch launcher adapted the toolbar layout and one unsupported property flag for this older Blender. The 5.2 desktop download returned HTTP 403. No compatibility shim ships in the branch.
- Blender 5.2.3 LTS Python module for the application checks. A separate save/open check kept a 225 m circle with a 450 m fetch width. Entering new coordinates cleared the outline. The PC check `maker.place_map` and tour Go check `place_map` passed.
- 332 fetch, store and image checks passed. Three extra packed-palette examples failed before the decoder fix. All 145 image and interactive server checks then passed, including 1, 2, 4 and 8 bits per index and refusal as height data. These runs overlap.
- 11 editor and shape checks passed, including equal sides in metres, hand simplification, corner edits, undo, the date line, clipping and invalid outlines. The guide built. The local CI precheck passed. Tour version stamps stay with the lead.
- Final maker window run **18/18** with clean exit. One previous run completed its checks then crashed in Python garbage collection on shutdown. The test now closes its loopback server explicitly. The exact cause was not established. All three picture, drag and timing checks passed.
- The broader local application group had 64 passes and a colour inventory omission. After adding the row all three colour tests passed. The guide, functions and tour group had 112 passes and two failures. I shortened the tour title and gave the backup test a writable temporary Blender profile. Both reruns passed. A final combined check of the editor, shapes, place parts, colour inventory and interactive server passed 35/35 in 71.4 s.

## GitHub

[First run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53354358036) stopped at precheck. Three new test files needed times. The timing tool measured the two Python files and the clean window run measured 72 s from log creation to exit. I used that measurement for the UI test because the timing tool expects a 5.2 desktop installation.

[Full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53354764661) on [7e8d69ad6](https://github.com/Fresing-nl/CAD-render-animation/commit/7e8d69ad69a0a1929a5db0a1c9d5dbd390c7659e) passed precheck and all real app groups. Six groups identified stale function, tour and PC-check references, the missing packaged copy of COMPANY-USE.md, and a dependency on the web exporter in the loopback test. I regenerated `functions_dump.json`, `tour_dump_0585d3.json` and `pccheck_dump_0585d1.json` with their split tests' `--write` options. The company guide now matches its packaged copy. The test makes RGB or RGBA tiles directly, and passed 18/18 again with clean exit. Windows install p2 stopped before PC checks and Linux suite rest 1 gave no test name. GitHub denied access to the install archive.

The local rerun passed 32 of 33 checks. The PC check used a decimal order value, which the build reader skipped. With the same integer order as its neighbours, all three readers match the app's 492 full checks. Both PC-check split tests passed on rerun.

[Final code 65d9530b9](https://github.com/Fresing-nl/CAD-render-animation/commit/65d9530b9fc0af0d48548eff4cc8f023681e56b6) · [GitHub Actions 53364035097](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53364035097) · Requested with `[full run]`. GitHub accepted the run. Verdict pending.

## Handover

I started from `origin/task/1041f-world-3` at `3272e3df3` before 1041f landed on main. I brought main through `8c3d9fc78` into the working branch. Only the running task row went to main. No queue, release stamp or merge into main.

The task specified **GPT-6.3 Astra · High**. The session identifies itself as **Codex, GPT-6**, with no exposed picker variant or effort setting. High was an appropriate choice for the geometry, saved choices and consent checks.
