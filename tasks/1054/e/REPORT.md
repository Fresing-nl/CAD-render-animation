# 1054e – Start, open, first click, save

## Design

Bring in 1050e first. The lead will need `--also 1050e`. The builder owns registration, opening and saving, tests, timings and documentation. Keep identifiers, saved data and Blender's file replacement intact. Compare the same public files at the merged baseline and after changes.

An independent tester will use scratch files only to exercise immediate clicks, undo, save, reopen, second windows, Client view and close in different orders, including stale data and failures. No changes to the task checkout.
