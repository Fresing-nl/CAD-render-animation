# 0843 – Driving a vessel (0843a – c)

**Started by:** owner, 22 Dec 2026 (0597 picks: group C)
**Status:** all parts **wait for the owner's 0598 picks**: the tool to drive with is shared with cars, trucks and cranes on wheels (0598, V0), and it is made once.
**Private vessel:** no.

**Goal:** steer the ship yourself with keys or a controller, get a clean line that can be changed afterwards, or pick a ready manoeuvre.

**Read first:** `tasks/0598/DRIVE-API.md` · **`tasks/0597/r1/FOR-0598.md`** (16 points where it does not fit a ship) · `tasks/0597/r1/drive_vessel.py` with its 51 tests.

**For the lead, when 0598 is picked:** the 16 points go into DRIVE-API v3 **before** V0's brief. Point 16 and the curve are done in 0839a.

| Part | What | Model · effort | Files | After |
| --- | --- | --- | --- | --- |
| **a** | **The ship behind the drive tool:** a lever that stays, a helm that returns, sideways and spin, Space = stop and hold her place, a pilot that follows a line, current and wind; thrusters get their real load | Opus · High | new `core/drive_vessel.py` | 0598's V0, 0839a, c |
| **b** | **From drive to film:** a driven or drawn line becomes the ship's keys, her thrusters and her wake; one step on the time line | Opus · Medium | new `blender/drive_sea.py`, a step kind in `blender/steps/` | a, 0839b, 0838c |
| **c** | **Ready manoeuvres:** come alongside a quay, push on at a turbine, turn on the spot, tow a barge, hold place | Opus · Medium | new `core/manoeuvres.py` | b |

**Tests known now:** steady turn = the kind's circle; crash stop within 2 %; holding in 1 m/s drifts less than 0.1 m; the bow at a turbine slips above about 1.5 m of water movement; quick taps between two frames are not lost.
