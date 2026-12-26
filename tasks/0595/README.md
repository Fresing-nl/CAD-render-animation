# Study 0595 – scripts and numbers (findings only, not app code)

- `gen_sidefile.py <cache dir> <joint sheet> <out.fresing.json>` – an invented 0104 side file (format v1) for an
  imported model: first child grounded, other parts three Flush constraints, fasteners an Insert, the sheet's joints as
  Inventor joints.
- `time_plan.py <side file> [--fast] [prof]` – times `tools/inventor/prototype/motion_plan.plan`; `--fast` loads
  `fast_plan.py` (indexes instead of whole-list searches; the same joints and notes).
- `time_match.py <cache A> <cache B>` – `blender/reimport.match` on two revisions' trees (Blender as a module), and the
  same pairing by id.
- `results/rd_*.json` – the importer's stats line per ship size and revision (B read with `--reuse` of A).
- `sources_autodesk.md`, `sources_others.md` – the research notes with a source per fact (search summaries; vendor pages
  could not be opened from the web machine). Not legal advice.

The ships: 0465's `ship_scene.py` (branch `claude/study-whole-ship-cad-hwl39x`), sizes `100k-simple` (~1k), `11k`,
`100k`, revisions A and B. Nothing of them is committed here.
