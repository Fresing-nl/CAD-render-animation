# 1020p – A whole place judged

Second AI · 30 Dec 2026 · findings only. Detached 0863c `f3de48ce5` plus 1015a `eda81465c`. The two merge conflicts are in a brief and a saved tour reference. The app code combined cleanly. All maps invented.

## A check for 1020c before counting views

**A supplied crop becomes a guess.** Give `tools/make_test_places.py` a 100 m square with one centred 70 × 70 m area, `landuse=farmland, crop=wheat`. Repeat with maize, same way number. Both runs through `make_place` give the same ground fact, “grass or ploughed”, source “guess”, and “the map does not say what grows on them”. In `fresing_render/core/real_place.py:445–460` the way number picks one of the three mixes at `core/real_tables.py:162`. Keep the stated crop even when the look has to be guessed. This small control is outside the 120 views.
