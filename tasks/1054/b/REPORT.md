# 1054b – The view moves smoothly in a real place

## Design

The builder owns the measurements, view_level.py, Graphics preference, tests, guide and report. Keep drawing changes away from the render mesh and full geometry queries. Watch view matrices, including wheel zoom, and settle the preview after the last movement. Leave apply_preview to 1052c.

The independent tester will try to leave the view stale or rough through undo, a different file, two windows and Client view. Scratch tests only, no project edits.
