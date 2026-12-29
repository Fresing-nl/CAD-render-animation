# RUN-APP – a cable run from a script (task 0879b)

For later tasks and demo kits. The rules of the run itself: `core/cable_run.py`.

```python
from fresing_render.blender import cable_run as R
item = R.start(scene, machine_top, points)      # (n, 2) places on the ground; reads the sections from the ground
R.digs(scene, part)                             # the part that digs its slot (ticks Live ground, the tracks press)
q = R.read(scene)                               # {"points", "own", "marks", "back", "z"}
R.put(scene, q["points"], q["own"], [3], q["back"], q["z"])    # point 3: turn on the spot
R.settings(scene).sections[0].depth = 3.0       # start, kind, depth, speed (m/min), gives (m)
R.apply(scene)                                  # after a change made with put
w = R.worked(scene)                             # w.run (or None and w.why in words), w.pit, w.run.findings, w.run.gaps
R.mend(scene, "round" or "lift", at=metres)     # Mended: done, left – in words
animation, step = R.set_up_film(scene)          # the Drive step; then animation.bake(scene, animation)
query, rows = R.kept(scene)                     # after Build: rows = x, y, heading, the run's second, metre, depth, piece (-1 between two)
```

What the machine needs: a track set (Find tracks…), a joint for its tool, a lay of cables (`paths_ground`) for the cables. Without cables it only digs.
No object is stored in the run: a model update needs nothing of it. Build the film again after one.

**Second lot (28 Dec).** `kept(scene)[0]` also has `"trench"` (the slot open round the guide from the pit on: x, y, heading, length, width, first and last picture,
depth) and `"banks"` (the soil over an open bow: its line, the picture). `VIEWS` ends with `ENDS`, "Where the cables end". `cable_run_example.result` adds `air` / `sunk`
(m the cables' ends stand over / in the pit's floor).

**Third lot (29 Dec).** The pit opens at `w.opens` = `w.ends`, behind the standing machine; `"face"`: its end ahead is upright. `"past"` = m the guide goes on after the cables' ends are out;
`"lead"` = the guide's lower edge (`run_ground.Lead`). `result` adds `goes_in`, `between`, `foot`.
