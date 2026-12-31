# 1018b – Looks for houses: the report

**Done** (30 Dec 2026). The owner's answer: OK, they go in; "Houses are usually not just squares …" is 1018i and stands in 1018c.
Page: `tasks/1018_page/b/index.html`. How a maker uses the looks: `LOOKS-API.md`.

**What is there:** 42 looks – roofs (four clay tiles, concrete tiles, slate, thatch, seamed metal, bitumen), ridges, brick (six colours,
three bonds), render, limewash, stone, half-timbering, boards, tiles on a wall, curtain wall, frames, shutters, doors, sills, gutters,
five kinds of glass with a room behind it. Four ages. What makes two houses differ comes from the building's number in the mesh.
Nothing in the app uses them yet: no button, no PC check line, no version.

**A file outside the task's area:** `blender/weather_look.py`, `porous`: a material that says itself how much darker it gets when wet
(`fr_porous`) is believed before its name is read. Materials without it behave as before.

**Measured** on the 4-core web machine (processor, no graphics card), as 0621 does: the street picture with a look on every face it
fits against the same picture in plain paint. All looks together 1.06 x (24 samples) and 1.21 x (48 samples). Single looks 0.8 – 1.3 x;
the dearest at 48 samples: beaver-tail tiles 1.21, half-timbering 1.18, cut stone 1.16 – 1.29, rubble stone 1.10. The same picture varies
by about 8 % from run to run. Rubble (1.37) and half-timbering (1.33) were over the limit and were made lighter. **A wall that
fills the whole picture costs about 2 x** plain paint in an earlier version (the workshop's looks: 1.4 – 2.0 x there).
**Pattern:** seen square on from 5 to 200 m, nothing comes back in tiles, brick, render, limewash, stone; seamed metal, half-timbering and
curtain wall repeat their own strips, bays and floors, as real ones do.

**Tests:** `test_building_looks.py` 5, `test_building_looks_blender.py` 7 (one keeps every noise 2D); the weather, condition, marine,
workshop-look and CI-tool tests ran here too, all passed.
**Runs:** two `[full run]`s. The first (52815640619) was red in two lists of my own files that I had not filled in: the file with its own
colours (`tools/colour_inventory.py`) and the seven new `fr_` names (`fields.json`: all derived or a version mark, none is the
user's choice). Everything else in it was green. The second (52826047846) is green; its suite 45 ran again once: a slow machine reached
the 19 minutes with all its tests passed (task 1022).
**Model:** Opus · Medium, right for it. No subagents.

**Open**
- Only still pictures: flicker with a moving camera is not tried (1018c).
- Relief is in the picture only: the edge of a tile roof is a straight line; a maker that comes close puts real tiles at the edge.
- Half-timbering and curtain wall on one face are for houses further away; close by 1018c builds posts and mullions and uses `beam`
  and the frames.
- Lit windows throw no light on the street (else a street of them doubles the render time).
- On a graphics card nothing was measured.
