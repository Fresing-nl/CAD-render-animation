# 1007j – A truck with everything new in it

**Hold the combined truck for integration.** In a detached worktree at main `224de922d`, merge 1017a `efa1d9dbf` then 0896a `7e86ea74f` with ordinary Git. The first merges cleanly. The second stops in 13 paths, including three deleted cabs. The [1019p reading](../../1019/REF-connections.md) is already on that main. Its two drive tips are exactly the ones under review.

## First merge decisions

Line numbers here refer to the unmerged worktree, paths under `fresing_render/core/vehicles/` unless stated.

- **Three cab specifications would be lost.** Inspect the incoming `cabs_first/electric.py:77`, `old_bonnet.py:166`, `town.py:72`. Main replaced those cabs. Keep the deletions and carry 0896a's engine room values 0.39, 0.95 and 0.46 m and the old cab's usual `motor="old_12"` to the current cab definitions. Falling back to the common 0.61 m allowance changes the engine fit.
- **Two kinds of rotation must survive.** At `parts.py:293` keep the incoming spin calculation before the current x/y/z test. At `kit.py:194` describe both x and spin. At `blender/vehicles.py:786` keep the current call to `_fit_parts` and take spin into the shared pose path. Restoring the old object loop would bypass the new fitting work. Retain the folded-door alternative and the spin radius check in `tests/test_vehicles_core.py`.
