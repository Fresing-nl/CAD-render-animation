# 1007f – A place from the map, all of it together (second AI, GPT-6, 30 Dec 2026)

**In progress.** 0863c f3de48ce5, 0863d 9d21d357b, 1015a eda81465c, 0820c 9b691c157. Invented places only. No 0863f.

## Joining the work

- **Keep both choices.** Run `git merge-tree --write-tree 9d21d357b eda81465c`. At `blender/make_place.py` 103–104 (0863d) against 102 (1015a), taking the first side silently switches gardens **on** even when unticked (`core/place_fit.py:174` defaults to True). Taking the second skips the far land. The gardens argument and the following far call are both needed. Try Village with gardens off and far land on. Keep both page rows too (`ui_real_place.py:58`), both tour shots, functions and PC checks. There are 13 conflicting files including the guide, lists, brief and UI test. 0863d with 0820c alone conflicts only in TASKS.md.
