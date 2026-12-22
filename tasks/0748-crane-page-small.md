# 0748 – The Cranes step: small points from the owner's first try

**Who:** worker · **Status:** done · **Branch:** `task/0748-crane-page-small` or the session's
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

Done 22 Dec 2026 (web session, Sonnet · Medium – the right level). One full run, green (run 51005046098, 12 min). No subagents, no separate review (the second AI's review after the merge). Branch `claude/sweet-mendel-yzywun`.

| # | Result |
| --- | --- |
| 1 | **Girders** has its own row. |
| 2 | The line under the tabs says only "Lamps too low: see 6 Cranes" (Simple page: "Lamps in a crane's way" with **Set it**). Step 6 shows each room's whole sentence, wrapped, once, with **Set it** (writes the room's lamp drop, one undo step). |
| 3 | A second press makes the crane's motion again (name "Lift and move – <crane>"). A motion you changed is kept and a new one made, and the message says so. Nothing new is saved: in the same session the app remembers what it made; after a reopen a motion counts as unchanged only when it equals what the button would make now – if the machine or door moved since, the old one is kept and a new one made. |
| 4 | **Play** and the slider are under the buttons, always a row. |
| 5 | Checked: each bridge's travel leaves the other's parked place free, but once one crane stands away from its end (for example after its own Lift and move), the other's motion can run into it. A red sentence under the buttons says so: set that crane's Bridge joint back to 0 first. The motion is still made. |
| 6 | Not a fault of the crane step: the workshop floor's top and the terrain are both at 0.00 m, so the two flicker through each other. On 0630b's branch (not merged when checked) the ground under the hall lies at -0.15 m, with and without a machine (measured in the bpy module on the web machine). Nothing changed here. |

Pictures (real app, 1920 x 1080, web machine): `img/0748_cranes_1.0.jpg`, `img/0748_cranes_1.25.jpg` – no text cut; at 1.25 the page scrolls down.

Also: `blender/workshop_crane.py` got `lift_rows` (the rows without making a motion; no change in shape or motion). Tests: `tests/test_maker_cranes_small_0748.py` (7). `test_ui_maker_workshop.py::test_draw_time_with_40_rooms` (5 ms clock limit) failed once on the web machine with four test workers running; it passes alone and in the full run – it could be made steady like 0745's tests.

Open: no PC-check line or tour stop was added (small points on functions that have theirs).
