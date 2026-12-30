# 1008 – Two tests that fail at random, or two faults that show only on a slow PC

**Who:** second AI · **Model:** GPT-6.3 Astra · Medium · **Status:** open – can start · **Branch:** `task/1008-red-at-random`
**Started by:** lead, 30 Dec 2026, 00:0x · **Area:** `blender/locations.py`, `core/locations.py`, `tests/test_library_keep.py`; the ready-made joints' tool and `tools/ui_test_readyjoints.py` (or the file that declares `readyjoints`). How to work: `tasks/SECOND-AI.md`, "Building".

1. `tests/test_library_keep.py::test_mine_has_the_two_folders` was red on 29 December in two full runs that do not touch it: 1000i (52618659105: `[]` instead of `['Props']`) and 1000d (52618717656: `[]` instead of `['Environments']`). The app says that a folder of the user's own library is not there although it is. **First find out whether the app does that too** on a slow disk, a network drive or a PC under load: then a user's own things vanish from the list for a while, and that is mended, not the test.
2. Real app `readyjoints`, "Esc puts it back": the hook stayed turned (0999b's first try 52611822480; 52581990657 on `claude/brave-dirac-mvl17e`). Does Esc really leave the joint turned when it comes at the wrong moment? Then the user's pose is changed without his doing.

**Not:** a longer wait or a second try without the cause.
**Done when:** the cause of each in two sentences, with a way to make it happen every time · that way red before, green after · 30 runs each with four busy cores · `changes/1008.md` only when the app changed · one `[full run]`, report below, "READY FOR THE LEAD: 1008".

## Report

**Mine (app).** On first start or when adding a new kind, the app made a folder successfully but asked a worker whether it existed, leaving it out if the answer took over 50 ms. Hold that worker until after the first list in `test_mine_has_the_two_folders` and the old code returns `[]` for an existing directory, while the fix records each successful creation immediately with `made` and both paths appear.

**Esc (test).** A screenshot can consume the timer interval before Blender handles the queued Esc, so the test could measure the turn and even start another one while the first was still active. In `test_esc_queued_after_turn`, run the check before delivering Esc and the old check fails at 46.4°, while the new check waits for the operator to exit, updates the view and verifies the hook against its pose before invocation.

The joint operator itself restored all three values from a nonzero starting pose. The UI test also positions the pointer before invoking Turn. These are repeatable failure orders, not traces from the original runners.

**Load check.** With a busy loop on each of CPUs 0–3 and pytest on those same CPUs, both regressions passed 30/30 on bpy 5.2.3. Each trial used fresh library folders or reloaded the public STEP scene. The window queue in the pytest case is controlled so the checks run both before and after event delivery. In a separate window test I also found that the hook could be read before the drag took effect. The check now waits for movement and still requires the original angle range.

**Window check.** With the same four cores busy, 30/30 real drags and cancellations passed (90/90 checks, 46.6° turns). The Blender 5.2.3 archive returned HTTP 403, so I ran the focused steps under Xvfb in Blender 4.3.2 with the actual operator, the public model's geometry and face data from bpy 5.2.3, and a local shim for a newer property option. I called the check immediately after queuing Esc to force the race. This leaves the complete packaged 5.2.3 run to GitHub.

**Other checks.** 270 local cases passed across runs covering locations, library keeping, ready joints, the guide and the UI wait helper. Reruns used a writable Blender cache, the pinned MiniSearch package and Playwright loading the generated guide HTML in memory because the browser blocked local file URLs.

**Handoff.** One `[full run]` requested on `task/1008-red-at-random`. This environment permits Git for selected repositories but blocks the Actions API, so the lead needs to check the verdict. Only the running row went to main. No subagents. The brief specified GPT-6.3 Astra · Medium. The session identifies itself as GPT-6 Codex without an exact picker label or effort setting. Medium looks appropriate for these two timing fixes.
