# 0843 – Driving a vessel (0843a – c)

**Started by:** owner, 22 Dec 2026 (0597 picks: group C)
**Status:** 0598 is picked (22 Dec). The tool to drive with is made once, for cars, trucks, cranes on wheels and ships: **0846a** (the core), **0846c** (paths and the step on the time line), **0846d** (driving). The 16 points are in DRIVE-API section 18.
**Private vessel:** no.

**Goal:** steer the ship yourself with keys or a controller, get a clean line that can be changed afterwards, or pick a ready manoeuvre.

**Read first:** `tasks/0598/DRIVE-API.md` · **`tasks/0597/r1/FOR-0598.md`** (16 points where it does not fit a ship) · `tasks/0597/r1/drive_vessel.py` with its 51 tests.


| Part | What | Model · effort | Files | After |
| --- | --- | --- | --- | --- |
| **a** | **The ship behind the drive tool:** a lever that stays, a helm that returns, sideways and spin, Space = stop and hold her place, a pilot that follows a line, current and wind; thrusters get their real load | Opus · High | new `core/drive_vessel.py` | 0846a, 0839a, c |
| **b** | **From drive to film:** a driven or drawn line becomes the ship's keys, her thrusters and her wake; one step on the time line | Opus · Medium | new `blender/drive_sea.py`; the "Drive" step is 0846c's, through its hook | a, 0839b, 0838c, 0846c, 0846d |
| **c** | **Ready manoeuvres:** come alongside a quay, push on at a turbine, turn on the spot, tow a barge, hold place | Opus · Medium | new `core/manoeuvres.py` | b |

**Tests known now:** steady turn = the kind's circle; crash stop within 2 %; holding in 1 m/s drifts less than 0.1 m; the bow at a turbine slips above about 1.5 m of water movement; quick taps between two frames are not lost.

## Report 0843a – the ship behind the drive tool (24 Dec 2026)

**Result:** every kind of vessel with an engine (8 of the 9; a barge is refused in words: it is towed) can be driven with the core of
the drive tool: a lever that stays, a helm that returns, sideways and spin, Space = stop and – with DP – hold her place, current and
wind, a pilot for lines (ahead, astern, sideways, a turn on the spot), and what each propeller does at every frame. **Nothing to see in the
app yet:** 0843b puts her on the water and in the panel. No version.

**New:** `core/drive_vessel.py`, `tests/test_drive_vessel.py` (116 tests), the hand-over note **`tasks/0843/VESSEL-API.md`** (0843b, c: read it
first). **Changed in the drive core:** `Target.bend` + `Model.preview`; a ship without DP ends her piece where she arrives instead of
drifting on; a note when an angle that was asked cannot be kept (`core/drive.py`, `core/drive_plan.py`; `tasks/0846/CORE-API.md`).

**Measured (web machine, 4 cores):**

| | |
| --- | --- |
| Steady turn = the kind's circle | within 2 % (test), exact in the printout |
| Crash stop | 99.5 – 100 % of the kind's way |
| Holding in 1 m/s from any side, 10 minutes (supply vessel, cable-layer, jack-up) | 0.8 cm off (asked: < 10 cm) |
| Holding while a 0.6 m/s current turns right round in 31 minutes / in 13 minutes | < 10 cm / 11 cm |
| Two quick taps between two frames | both count |
| Drifting in 10 m/s of wind on the beam | 0.33 – 0.66 m/s |
| A line across 2 kn of current, standstill to standstill | ends within 0.12 of her length; up to 0.36 of her length off just after she sets off |
| Work | 6 µs a step; about 6 ms per second of film |

**Tried to break it:** about 260 lines at random (kind, line, speed, current up to 1.2 m/s, wind up to 12 m/s, ahead / astern / sideways). They
found real faults, all fixed: the sideways speed limit had the current's sign the wrong way round, a DP ship slid past the end of her
line, a sideways slide in too much current gave up (she now turns towards it and says by how many degrees). In the last 54, two were
flagged: a jack-up going astern in 1.07 m/s of current ran 0.93 of her length beside a sharp bend (she came back and ended on the
point), and a slow jack-up was cut off by the test's own time limit.

**Left open**
- **0843b must call `drive_vessel.register()`**: ships are not in "Drives as" yet, or they would drive over land. It also needs the sea
  surface (flat water, current, wind) and must place her by her pivot (3/8 of her length from the bow).
- **The current comes from the scene; the size of her house for the wind, her top speed astern and the limit for holding from ahead
  are own numbers without a source** (listed in the note).
- Water jets and outboards are kinds the wash of 0838c does not know: 0843b takes SHAFT for them, or widens `vessel_work.KINDS`.
- "The bow slips at a turbine above about 1.5 m of water movement" is part c's.
- A slow, big vessel astern or sideways in a strong current cuts sharp corners (above).

**Independent check:** no subagent (the brief names none); instead the random lines above, and the second AI's review after the merge. The
random lines were written by the author, so they are no independent test.
**GitHub runs:** one full run (51686896605, 178 jobs), green on its second attempt: piece 80 (crane poses, studio cameras, track sets, render queue)
was stopped at its 15 minutes and passed in 11.5 minutes when that job was run again. The crane poses alone took about 11 of those 15
minutes and do not touch this work; the track sets do drive with it: they pass on the web machine too (48 tests). **For the lead:** that
piece is planned at 6.6 minutes and is close to the limit.
**Model:** Opus · High – right: the pilot in current and wind took most of the work and several rounds.

## Report 0843b – from drive to film (30 Dec 2026)

**Result:** a ship can be driven in the app. Select her, draw a line over the water or press **Drive it yourself…** and sail her with the
arrow keys; **Drives as > Vessel** has eight kinds (tug, crew transfer vessel, supply vessel, cable-layer …), sailed at the length of your
ship. One **Drive** step carries her over the waves with everything on board; her propellers turn and steer, the streams of white water
and the wake follow. A model that is no vessel yet becomes one, with an undo step of its own. On land "Vessel" is not offered.

**New:** `blender/drive_sea.py`; hooks in `drive.py`, `drive_live.py`, `vessel_sail.py`, `vessel_work.py`, `animation.py`; test tour set "Drive a
ship" (two stops), PC check line `scene.drive_ship`, guide section "Drive a ship" with a picture, function entry, a guide question.
No new saved field: everything is worked out again from the paths, steps and vessels. Hand-over for 0843c: **`tasks/0843/SEA-API.md`**.

**Measured (web machine, 4 cores, no graphics card):**

| | |
| --- | --- |
| Ship in the built film beside the drive | at most 2 mm (tour film, 128 m, 58 s) |
| Build of that film, 1,488 frames | about 9 s |
| A take driven with made keys plays as driven | yes; put back exactly |
| Real app (new test, real key presses): drive, Enter, 2 × Ctrl+Z, 2 × redo, Esc, draw on the water, Build, Ctrl+Z | 19 of 19 checks |
| The four slowest vessel tests against the code before | 38.7 s, before 46.0 s: not slower |

Steady turn, crash stop, holding in 1 m/s and the quick taps are 0843a's tests of the same ship; they still pass.

**Also changed**
- 0838c's streams counted the current twice behind a ship that sails in a current (seen only with a current): corrected.
- "It keeps within … of the path" is said only when the distance shows on a thing of that size (from 1.3 m for a 44 m ship).

**Left open**
- **She sails slowly on short lines:** asked for 12 knots on 128 m she reaches 7, as she gathers way and brakes like a real ship. A film that
  has to start at speed needs a longer line, or its first seconds cut off.
- One wake and one set of streams for the whole sea: with two driven ships Build says which one has them.
- No contact: she sails through a quay; two ships that meet are said by Build. Towing and pushing on are 0843c.
- Water jets and outboards use the stream of a shaft propeller.
- Not tried on a graphics card, nor with a game controller at sea (the same code as on land).

**Independent check:** none by a subagent (the brief names none); the second AI's review after the merge.
**GitHub runs:** two full runs. The first (52663686826) was red on four tests, all from this task: two frozen lists (tour stops, PC-check lines) not
written again, and two code rules (an array put into a dictionary field, an animation read after its list may have changed). Those four are
quick to run locally and should have been. The second (52666860309, on ab5fc1b2a) is green on its second attempt: one job was run again for
`tests/test_render_server.py::test_a_bad_card_sits_out_the_other_goes_on` (FAILED instead of DONE), which this task does not touch; it passed
in the first run and on the web machine. **For the lead:** cause not looked for.
**Model:** Opus · Medium – right.

## Report 0843c – ready manoeuvres (30 Dec 2026)

**Result:** 4 Motion > Drive along a path > **Ready manoeuvre…** has five: **Come alongside…** (click a quay, or another ship's side),
**Push on…** (click a turbine's foot), **Turn on the spot**, **Take in tow…** (click a barge) and **Hold place**. Each one goes on at the end
of the ship's path and is an ordinary path afterwards: drag its points, turn a dot with the wheel, delete it. A click where it cannot be done
says why and waits for a better place; Esc changes nothing; every button is one undo step.

**New:** `core/manoeuvres.py`, `blender/manoeuvres.py`, `blender/ops_manoeuvres.py`, `blender/vessel_tow.py`; the foam round a hull now goes along
with a ship that sails (it stayed where she started); guide section with a picture, test tour set, PC-check line `scene.ready_manoeuvres`,
real-app test `ui_test_manoeuvres.py`, function entry. Hand-over: `tasks/0843/MANOEUVRES-API.md`.

**Measured (web machine, 4 cores, no graphics card):**

| | |
| --- | --- |
| Gap to the quay, seen straight and at 35° | 0 to 0.12 m |
| Bow against the pile in the calmer sea type (Baltic) | moves under 0.05 m; without pushing on, 1.6 m |
| The same in long swell (Tropical) | she slips 0.23 m; in the North Sea type she slips too. The film shows it, no message says it |
| Planning one manoeuvre on the test boat | about 4 s, of which about 1 s once, for making the sea |
| Real app, real clicks: Esc, a click on the water, the quay, Ctrl+Z, redo, turn, wheel, tow | 11 of 11 checks |

**Two faults of 0843b mended here** (lead, 30 Dec), each with a test that failed before:
- "ends while she still makes …" turned her speed into knots twice (40 knots read as 78).
- None of the user's own vessels (Locations > Vessels) was offered in **Drives as**; a damaged file no longer hides the others.

**Left open**
- The barge follows the tug, but the tug does not feel its weight; it stops when she stops.
- No message when the sea is too rough for the bow to hold.
- No mooring lines. The tow line is not in the 3D web page.
- A catamaran's bow is guessed wrong (the app takes the pointed end): turn it by hand once, the guide says how.
- Not tried on a graphics card.
- On a web machine two vessel tests that start the real Blender (`test_vessel_sail_breakers`, `test_vessel_sail_undo`) fail before they begin:
  that Blender has no `manifold3d`. With the library beside it both pass.
