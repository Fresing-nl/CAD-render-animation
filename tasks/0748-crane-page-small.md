# 0748 – The Cranes step: small points from the owner's first try

**Who:** worker · **Status:** open – waits: 0623d and 0624b merged · **Branch:** `task/0748-crane-page-small` or the session's
**Started by:** lead, 15 Dec 2026 (the owner's three pictures, 15 Dec 23:15) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/ui_maker_workshop.py` (the Cranes step and `problems_row`), `blender/maker_cranes.py` (`lift_and_move`, `lift_points`),
`blender/ops_maker_workshop.py` (`FRESING_OT_ws_crane_lead`), their tests
**Not:** `model_count` and the grey tabs (0746); the 3D view (0747); the crane's own shapes
**Waits for:** 0623d (cranes' tour, texts) and 0624b (the same page)

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## The rows

| # | Seen | Wanted |
| --- | --- | --- |
| 1 | The row "Capacity (t)" holds `5`, `One`, `Two`: nothing says that One / Two are the girders (`crane_girders` has no label) | its own row **Girders: One · Two** |
| 2 | The same notice twice, cut in the middle: "The lamps of "Workshop" han…m or less keeps them above it." – the number he needs is what is cut | said once where it helps, whole, wrapped; with a button **Set it** that writes that lamp drop (one undo step) |
| 3 | **Lift and move** pressed four times made "Lift and move", "… 2", "… 3", "… 4" – nothing in the maker's window shows that the first press worked | a second press for the same crane **makes that crane's motion again** instead of adding one (a motion he changed by hand is kept and a new one is made – say so); the name carries the crane ("Lift and move – Overhead crane 2") |
| 4 | "Play it with Lead motions in the top bar" – that bar is in the other window | a **Play** button and the slider beside Lift and move, in the maker's own view, as soon as the motion exists |
| 5 | Two cranes on one runway: does each one's Lift and move run through the other? (not looked at by the lead) | check it; a crash of the two bridges is said in one sentence at the button, never hidden |
| 6 | Through the open doors the floor inside looks like the grass outside (Solid view, Shell) (cause not looked at) | find out why: no floor in Shell, a floor at the ground's height, or the view only. Fix it when it is the app's floor; otherwise say so |

## Done when

- each row fixed with a test that failed before, or named in the report as not a fault, with a picture
- pictures of the Cranes step at UI scale 1.0 and 1.25 – no cut text
- tooltips, the guide's crane paragraphs, function entry `changed="next"`, `changes/0748.md`; nothing new saved in projects (a motion's crane is
  found from its joints)
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

_Not started._
