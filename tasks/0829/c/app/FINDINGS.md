# 0829c – the app: 0752, 0767, 0786, 0790, 0791, 0792, 0809, 0810, 0811, 0821, 0822, 0823

Read on `main` 0.2.637, 22 Dec 2026; 4-core web machine. W = wrong result / lost work, S = slow / waiting, K = small.

| # | Kind | Merge | What | Proof |
| --- | --- | --- | --- | --- |
| A1 | W | 0822 | A disk that gets full while a PNG is saved with the background as it is: the app says "saved", the file is cut off (409,600 bytes of ~2 MB) and no program opens it. Nothing goes to Pictures\Fresing Render. An earlier picture of that name is written over in place, so it would be gone too (from the code). `render.write_picture`: `save_render` says nothing about a short write and only "is the file there" is checked. | `save_picture.py` line 1 |
| A2 | W | 0822 | Save picture… with the name typed without its ending ("Front") while Front.png is there: Front.png is written over, no question. The ending is added after the file window closed (`last_picture`, `check()` returns False). Run as the button's own call; the file window's own warning (it sees only the typed name) was not clicked through. | `save_picture.py` last line: 31 bytes -> 2,078,953 |
| A3 | K | 0822 | Same full disk with a colour background or JPEG: saved in Pictures\Fresing Render as meant, but the reason shown is "expected sequence size 4, got 0". | `save_picture.py` lines 2, 3 |
| A4 | S | 0584d-e / 0792 | A train whose claim is refused because another chat pushed to `main` in those ~80 s ends red and nothing starts the next step: 3 times on 22 Dec, once 10.5 minutes of nothing (12:46 -> 12:56), once started again by hand. | `train_race.txt` |
| A5 | S | 0823 | A test piece stopped at its 15-minute limit counts as "cancelled" (or "timed_out") on GitHub; the train reads only "failure", so it says "no test named in the logs" and halves the train instead of naming the piece. Tried with made-up job lists, not on a real run. | `train_cancelled.py` |
| A6 | K | 0809 | The rule test follows calls one level deep. Through every level 32 places instead of 5 read a list row after its list may have changed. The plainest: Switch side at a grip (`ops_paths.py:547`) reads the row after `grips._write` emptied and filled the list. Six presses came out right (the memory was used again for the same row), so no fault seen. | `list_items_deep.py/.txt`, `switch_side.py/.txt` |

**Tried and held:** 0786 – 120 x Add step and 120 x Save pose in the real app while the animation plays and the mouse
sweeps over the panel: no stop (`grow_lists_app.py`). Merges since 0.2.592 – 206 merges, no line of either side lost that
was not settled on purpose (`merges_lost.py`). 0790's folder and address code, 0821's areas and page fit, 0810's and 0811's
code read: no fault found.

**Suspected, not proven:** 0767 – the camera list shows the cameras of every scene of the file; with a second Blender
scene a click could pick a camera that is not in it (as before 0767).

**Not tried:** Windows itself; 0811 with a second window or scene; 0821's windows under load; 0791's changed tests (report only); 0752 (report only).
