# 0863f – report (draft: goes into the brief's file when `main` is merged in)

**State 30 Dec 2026:** built, the page is with the owner. To do: his OK, `main` merged in once 0863c is on it, one `[full run]`, this report
into `tasks/0863f-the-netherlands-in-detail.md`, the row under Done, queue.

## Sources, read again at the source on 30 Dec 2026
- **Heights:** AHN, 0.5 m, 2020–2022, CC0 1.0, asked as before (WCS). Read for real from here.
- **Photo:** Beeldmateriaal Nederland through PDOK, summer 2025 at 25 cm, layer `2025_ortho25`, CC BY 4.0. Read for real from here.
- **Roofs:** 3DBAG, CC BY 4.0, credit "© 3DBAG by tudelft3d and 3DGI" with its address. `api.3dbag.nl` is not on this environment's network list:
  the form was read from the makers' public documentation, **the service was never asked from here**. The owner's try is the first.
- **Border:** Kadaster, CC BY 4.0, made coarse (60 m); at sea by hand, 1 to 3 km true.

## Measured (4-core web machine, real servers, without roofs; other programs ran at the same time)
| Square | Fetch | Folder (heights / photo) | Working out | Most memory |
| --- | --- | --- | --- | --- |
| town 1 km² | 26 s | 8.0 MB (2.4 / 3.6) | 41 s, 4,589 buildings | 0.9 GB |
| country 1 km² | 44 s (map server busy once) | 6.7 MB (2.8 / 2.2) | 10 s, 874 buildings | 0.8 GB |
| town 4 km² | 90 s | 27.6 MB (10.8 / 13.2) | 128 s, 14,133 buildings | 2.1 GB |
| country 4 km² | not measured: the map server was too busy at every try (4 on 30 Dec) | | | |

Roofs (invented): 50 of 50 from data, 19 of them steeper than 45° and drawn at 45°. An L-shaped house with dormers, the slow case: 22 ms (was
60 ms before the fit took all shapes at once); a town of 4,600 of those would be about 100 s more. Megabytes of real roofs: an estimate (12 MB a km²).

## Tested
- Own tests: `test_place_nl_detail.py`, `test_place_nl_roofs.py`, additions in `test_place_fetch.py`, `test_place_photo.py`, `test_make_place.py`.
- **Independent tester** (a subagent that did not write the code; 46 tests, 24 failed at first; `test_place_0863f_independent.py`). Fixed: half a sheet
  of heights, half a list of roofs or a photo cut off taken for whole; one unreadable building took all roofs along; towers lost their spire; a 100 m tower
  told as 60 m "measured"; a street down from a dyke 2.8 m in the air; the photo's tick ignored while a place is made; credits of sources not used; the
  sea border; a small answer that unpacks to very much; squares too large for the roofs. Left: a house with three gabled wings becomes one roof with several ridges (0.6 m
  off on average).
- Seen in the pictures: with six sources Blender cut the last credit off (511 letters is all it writes): addresses go first now, never a name.

## Open
- The roof service with a real answer (the owner's five steps). Roofs steeper than 45° (the Workshop tab's own limit).
- Dark steps at some kerbs (there before this task).

**Model · effort:** Opus · High, right for the roofs; the photo and the texts needed less.
