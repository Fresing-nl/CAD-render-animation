# The attachments – for 0908b, c, d, f and 0898b (task 0908e)

- **A new kind of excavator** (0908b, c, d) takes them all: `from ._attachments import ATTACHMENTS`, `"tool": (*ATTACHMENTS, "")` in its recipe. Nothing else. A tool that
  does not suit its weight or its tiltrotator says so in one sentence.
- **A new attachment**: a file (or a line in one) of `machine_tools/` with `T("id", "Name", rig, box, takes=(from t, to t), …)`, its id in `_attachments.FAMILIES`. Scale by
  `dig_scale(v)`; sizes that are a class (a hammer's bit, a bucket's width) are looked up, never stretched. Hoses: `fed(rig, n, drain)`.
- **How the arm stands with it when nobody says:** `starts=(("raise", 32.0), ("stick", -57.0), ("curl", 25.0))`. What somebody asks for wins.
- **What moves:** `layout.has["tool"].moves`; a number `to_<id>` of the machine sets it. Turning things run -180 … 180 (a round), the trench cutter's chain 0 … 1 = six links.
- **Changing a tool (0908f):** `tool_row.row(("hammer", "cable", …), tonnes, at=, heading=, timbers=.10)` gives the tools as they lie; `a.pins()` = where the two pins of
  each are: where the coupler must go. `a.pieces()` draws like `layout.pieces()`. `beams(row)` = the timbers.
- **What a bucket holds (0898b):** `machine_tools/_holds.holds(piece)` → `(kind, more)` for `carried_marks.mark`. A 22 t digging bucket: 1.0 m3 heaped, an 8 t one less by its size. Open:
  a bucket of bars (sorting, mowing) has no inside of its own shape, and `inside=` as numbers must stand level: it needs an `up` there.
- **Two changes in 0908a's frame:** `Tool.starts` (machine_frame.py) and a tool that is told `tilt` (`FACTS`); a coupler is drawn with a tool's budget of triangles, not an arm's.
- Sleepers, tamping and rail tools belong to 0907; they go in the same list.
