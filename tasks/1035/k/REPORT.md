# 1035k · A real building from the map’s own parts

[Review the twelve sites](../../1035_page/k/README.md) · [Handoff](../k-API.md) · [25 trouble cases](CASES.md) · [29 reference photographs](../REF-k.md)

**For the lead.** Built on the specified green 1031b branch at 7fcb2ac4c. The shared 1035 brief
is absent from that base, so the report lives here to avoid a competing copy of the brief.
Only the running row, API and photo notes went to main. One full run requested on the task branch.
This machine allows Git but blocks the Actions API. Check the verdict before taking it.
No queue, merge, button or version. The pictures await the owner’s OK.

## Result

* New core modules turn q’s projected rings or Things into a 1018 Building. Edits use map ids.
  Ground volumes cut each other, narrow cracks join a neighbour, yards stay open and the outline
  fills the remaining ground. A flat supporting part can carry an upper floor. Unsupported areas
  are named and omitted. Each part carries a role, confidence, finish and list of guesses.
* Fifteen mapped profiles produce closed solids at three levels. The drawing keeps 1018’s
  walls, shared openings and materials and substitutes the exact mapped profile for its temporary lid.
  For 3DBAG keep measured roof planes wherever available, as described in the handoff.
* The page shows the current building pieces in Blender 5.2.3 Cycles on CPU. All twelve sites are
  invented. The page loaded all sixteen pictures at widths of 390 and 1280 pixels.
* The independent geometry tester found the empty remainder crash, missing outline support, a
  storey count that forgot the roof, clipped peaks and square cones. Fixed these and split spans
  at their supports. The independent picture reviewer compared the church with the photographs
  twice. First pass changed tower openings, porch clearance and roof edges. Second pass darkened
  the belfry, aligned slate courses and moved the camera to reveal the window behind the porch.
  A later station view exposed diagonal trim on a barrel end. The trim now follows only the edges
  between a slope and a gable.

## Checks and cost

50 tests passed in the new file, including the 20 seeded maps with 1020a checks for roads, water,
floating, burial and overlaps. The 12 sites also have pairwise solid intersections and closed-edge
checks. The 135 existing nasty-map and world-check tests passed. A separate pass made solids
on all 45 available buildings of the ten 0863a maps. The timing command from main recorded 4 s
in the test file. The 1031b base predates that command.

Linux cloud machine, four CPU quota, seconds by wall clock. Final run with rendering stopped.

| Measurement | Result |
| --- | --- |
| 1 km² invented town, 1 m grid, then extra geometry for 200 sites | 18.00 s → 19.25 s (1.070×), peak resident memory 223.45 MiB → 223.45 MiB (1.000×) |
| The twelve comparison buildings once each | 1.51–18.21 ms each |
| 200 comparison buildings cycling through the twelve | 2.54 s after the town, 1.61 s in isolation, both under 5 s |
| 900 overlapping tower records | 33–53 ms to resolve to a single part in three trials |

The 100 ms goal held for the twelve individual builds, but **not on every repetition**.
A repeated build reached 194 ms during earlier measurements. After building circular sills
directly into the roof mesh, the slowest of 200 was 31.5 ms in isolation and 147 ms following
the town. A 400-build probe found two over 100 ms, in different stages. Do not promise
a hard time bound, especially for hundreds of distinct volumes.

The time covers reconstruction and materialising the closed meshes. The town pass also finds the
buildings and keeps the original blocks. The separate cost of dressing and rendering is outside
this measurement. See [measure.py](../../1035_page/k/measure.py) for the inputs and commands.

## Limits

1035z still has to fit and draw these in Real place, retain user changes, and allow space for projecting
trim. Worship details belong to 1035l. Roof profiles on irregular plans approximate the framing.
An exterior can still fail 1018’s room checks. Narrow corners of the cathedral, castle and library,
dark tower floors and room for a library stair are examples. The generic checker also expects a
single upper tier. No claim about interior layouts, real map coverage, Windows or GPU timing.

The task table names GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and
does not expose the picker’s exact variant or effort. High effort was appropriate for the geometry.
