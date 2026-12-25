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
