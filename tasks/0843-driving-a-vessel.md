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
