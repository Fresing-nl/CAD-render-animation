# 0801 – Real place, part 1: where on earth, and where the sun stands

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/fervent-gates-jvkz34`
**Started by:** lead, 22 Dec 2026 (study 0636, build task R1; the owner asked for the state of the world generation)
**Area:** new `core/geo.py`, new `core/sun.py`, their tests, `tasks/0801/PLACE-API.md`. No Blender, no network, nothing visible.
**Not:** height files (0802) · reading map data (R2) · any download (R4) · a button or panel (R5, R7).

## Goal

The ground stone for "a real place from map data" and for a true sun: the app can turn a pasted map link into a place, metres into degrees and back, and a date and time into the sun's direction.

## Background

- The prototype works and is tested: `tasks/0636/geo.py`, `sun.py`, `test_geo.py`, `test_sun.py`. Read sections 5, 6 and 9 of `tasks/0636-study-real-place.md`.
- Measured there: projection within 0.0023 mm of pyproj, sun within 0.0015° of the reference method.
- None of the owner's open picks on 0636's page changes this part.

## Do

1. Bring both modules into `core/` in the app's style: standard library and NumPy only.
2. Reading a place: links from the usual map sites, typed coordinates in the common forms, a refusal in plain words for the rest. Never guess when latitude and longitude could be swapped: say so.
3. Reference values from pyproj and pvlib stored as small tables, so the tests need neither.
4. `PLACE-API.md`: one page for R2, R4, R5 and R7, with units, axes (+y = true north) and what is refused.

## Done when

- [x] the prototype's tests pass on the app's modules
- [x] own tests for the date line, both poles, southern half, summer time change, leap day
- [x] works on Python as Blender 5.2.3 ships it, with no new library
- [x] a new test file fits the job limit (0778 raises it to 157; never raise it yourself)
- [x] full run green, report, queue for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026. Opus · Medium: right for this task. No subagent (the brief asks for none).

**What changed** (nothing visible in the app):

- `core/geo.py`: a pasted map link or typed coordinates → a place; metres ↔ degrees; areas and map tiles.
- `core/sun.py`: a date and clock time at a place → where the sun stands, sunrise and sunset; the scene's sun direction.
- `tasks/0801/PLACE-API.md`: one page for R2, R4, R5, R7 and R9.
- `tests/test_real_place.py` (160 tests, 4 s) with stored values of pyproj and pvlib (`tests/data/place/`, made by
  `tasks/0801/make_reference.py`); neither library is needed by the tests.

**Better than the prototype:**

- **It asks instead of guessing.** "53.5373, 9.9180" fits both ways round: `read_place` gives both readings and the
  question. Letters, "lat / lon" and map links are clear and need no question.
- Faults of the prototype's reader fixed: "53,53 N 9,91 E" was read as 53 N 91 E; "1234 E" as 123° 4'; a Google
  link gave the middle of the screen, now the pin.
- The way back from metres to degrees: from 0.74 mm off to 0.003 mm. The poles work (they gave no numbers before).
- New: clock time with summer time (EU, USA / Canada, south-east Australia). The hour that does not exist in spring
  is refused.

**Tested and measured** (4-core web machine):

- Against pyproj 3.8.0, up to 60 km round nine centres, both poles included: 0.00001 mm there, 0.003 mm back.
- Against the full NREL method (pvlib 0.16.2), 2,000 moments 1950–2100: at most 0.0015°; astropy: 0.0012°.
- Summer time: every half hour of a year in eight time zones equals Python's own zone tables.
- Both modules load and work in Blender 5.2.3's own Python (Linux).
- The prototype's tests pass on the app's modules (141 of 142). The one left out tests `proto_0571_sun`, a helper only for
  task 0571's prototype scene; it did not come into the app.
- GitHub: run 50937795421 green (~12 min). Two full runs. The first was red on one piece, `test_view_clip`: it fails
  whenever `test_ambientcg` ran before it in the same process (a kept "how far does the scene reach" from the other
  file; shown on the web machine). My new file only changed which tests share a process. Fixed in that test's set-up. In
  the second run the known flaky real-app `switch` was red once; that job alone was run again, green.
- The job plan stays at 152 with the new test file; the limit was not touched.

**Open points / follow-up tasks:**

- `panel_cache` keeps the scene's reach by the number of objects and the part tree's state; in the app the load handler
  clears it. Only the test was at fault as far as seen; the app itself was not checked for it.
- R7: the app does not know a place's time zone; the panel has to ask for it (and for the summer time rule). Blender on
  Windows has no time zone tables.
- R5: user text must go through `read_place`, not `parse_place` (that one takes the latitude first without asking).
- R9: let the Copy bar write "53.5373 N 9.9180 E", then the app never has to ask.
- The link forms come from the study and from memory of the sites' addresses; they were not tried on the live sites.
