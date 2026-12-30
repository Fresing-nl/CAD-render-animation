# 1008 – Two tests that fail at random, or two faults that show only on a slow PC

**Who:** second AI · **Model:** GPT-6.3 Astra · Medium · **Status:** open – can start · **Branch:** `task/1008-red-at-random`
**Started by:** lead, 30 Dec 2026, 00:0x · **Area:** `blender/locations.py`, `core/locations.py`, `tests/test_library_keep.py`; the ready-made joints' tool and `tools/ui_test_readyjoints.py` (or the file that declares `readyjoints`). How to work: `tasks/SECOND-AI.md`, "Building".

1. `tests/test_library_keep.py::test_mine_has_the_two_folders` was red on 29 December in two full runs that do not touch it: 1000i (52618659105: `[]` instead of `['Props']`) and 1000d (52618717656: `[]` instead of `['Environments']`). The app says that a folder of the user's own library is not there although it is. **First find out whether the app does that too** on a slow disk, a network drive or a PC under load: then a user's own things vanish from the list for a while, and that is mended, not the test.
2. Real app `readyjoints`, "Esc puts it back": the hook stayed turned (0999b's first try 52611822480; 52581990657 on `claude/brave-dirac-mvl17e`). Does Esc really leave the joint turned when it comes at the wrong moment? Then the user's pose is changed without his doing.

**Not:** a longer wait or a second try without the cause.
**Done when:** the cause of each in two sentences, with a way to make it happen every time · that way red before, green after · 30 runs each with four busy cores · `changes/1008.md` only when the app changed · one `[full run]`, report below, "READY FOR THE LEAD: 1008".

## Report
