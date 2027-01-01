# 0998d – Print, model and examples · 29 Dec 2026

**Verdict – faults need follow-up.** Reviewed main `6cfce20b3` on Linux. Paths start in `fresing_render/` unless stated.

## Faults

1. **0960 × 0965 – after pack recovery one project can erase another project's print.** Use the two packs in `tests/test_assets_install.py`, 1.0.0 in Fresing Assets.old, 1.1.0 in Fresing Assets. Under each make Model as in `tests/test_print_set.py:213–225`, both from `made[100]`, with project marks “one” and “two” respectively. Call `assets_install.swap(parent, "0.2.725")`. Empty message, old folder gone, two lists (print.json and print (own).json) sharing one set of files. Now write 200 for “two” alone using the same marked helper. **None of the four files on “one”'s list survived** by checksum anywhere under parent. With different initial scales, three of four paths in the recovered list pointed to the wrong contents immediately. `core/assets_install.py:541–552,576–590,610–635` merges file by file. `core/print_set.py:272–289` sees only the current list. This needs same-named print folders inside the two packs during recovery.

2. **0965 – the direct print writer replaces a different project's set.** With `made` from `tests/test_print_set.py:27–35`, call `pm.write({**made[100], "project": "one"}, out)` into a fresh Model folder. `S.plan_words(out, 200, ["two"])` promised Model (2) and said Model stays. Call the same writer with 200 and “two”. Only Model remained, now marked “two” at 1 ∶ 200. The first set was gone. `core/print_model.py:827–835` passes no project marks to either fresh or put. `core/print_set.py:121` takes any project then. Scope is the direct Python writer. The app's Make button passes the marks separately at `blender/print_model.py:514–518,609`.

3. **0949a × 0953 – the order of the copies changes the preview.** In `tests/test_print_left_out.py:125–165`, give the visible pads at x = 2 and 6 uniform scales 0.199999 and 0.200001. Use 1 ∶ 100, cutoff 2 mm, fresh reading. The window omitted two. Reverse the scales and it omitted none. `core.work` omitted one both times. `blender/print_model.py:399–403` groups the scales at five decimals before checking the limit. `core/print_model.py:136–149` checks each one.

4. **0953 × 0949a – a wrong reason for missing parts.** Same pads at 0.05 and 0.06, cutoff 0.1 mm, wall 0.8 mm. Both window and Make omit them, but Make says “2 × Pad: smaller than 0.1 mm”. They measure 0.5 and 0.6 mm. The wall is the effective cutoff here (`core/print_model.py:136–138,565–566`).

## Checks and limits

- 131 local tests passed for print exclusions and recovery, assets and slow GitHub (0956). I excluded the process-kill test. The CI checks used stand-ins. No live workflow or Windows repair and uninstall. I created the recovery folders directly, without cutting power.
- 24 more passed for the crawler crane and file readback (0949a), drum motion and a colleague's logo (0968), moving parts at Light, beam sections and selected ship hulls (0969, 0980). No claim for all custom hulls, a physical print or GPU rendering. Public fixtures only. No private material seen in the reviewed changes.
- Second AI, Codex (GPT-6). Brief assigns GPT-6.3 Astra · High. Exact picker and effort unavailable. High suited the recovery checks.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Move a recovered print as a complete folder on a name clash | core/assets_install.py, tests/test_assets_install.py | M |
| Pass project marks in the direct writer | core/print_model.py, tests/test_print_set.py | S |
| Classify each copy before grouping | blender/print_model.py, tests/test_print_left_out.py | S |
| Say which limit left the part out | core/print_model.py, tests/test_print_left_out.py | S |
