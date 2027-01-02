# 1054c – Every click and panel at once, in a real place

## Design

The builder owns the measurements, UI and change handlers, Stress counters, tests and report. Use the same saved files before and after. Separate a button's work from the first draw, check the result, count visits and redraw requests instead of using a clock as a regression test. Keep pictures, film, selection and saved data unchanged.

An independent tester checks for stale or missing results on undo, changing projects, two windows and Client view. Scratch tests only, no edits to this branch.
