# 0840 – Things that float and can be hit (0840a – c)

**Started by:** owner, 22 Dec 2026 (0597 picks: group D; "roll 11")
**Private vessel:** no.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Core: how it floats | **now** (new files only) |
| **b** | In the app: this part floats | after a |
| **c** | Hits, a passing ship's waves | after b; ships that sail also after 0839b |

**Goal:** a container, buoy, pallet or part lies in the water, rolls and drifts as a real one does, and a ship that touches it pushes it away.

**Read first:** 0597's report point 5 · `tasks/0597/floaters/README.md` (all of "Round 2") · `tasks/0597/check/FINDINGS.md`. The prototype `floaters2.py` with its 16 tests is the start.

**Rules:** worked out at Build and keyed, nothing in Python while playing · the same Build gives the same film · one green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0840a – Core: how it floats

**Who:** worker · **Model:** Opus · effort High (solver) · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/floaters.py`, tests, `tasks/0840/FLOAT-API.md`. No Blender file, no version

1. All bodies in one go; the water read as it is drawn (`sea.Drawn`), also in shallow water and with a current.
2. **The roll the owner picked:** a 20 ft container of 10 t stays within ±11° for 95 % of the time at Beaufort 4, two seeds, ± 1°.
3. **Mend the drift, the study's open fault:** without wind or current the container went 0.28 m/s (should be under about 0.15), the pallet too slowly. Find the cause against regular waves (Stokes drift; a wall-sided box); do not hide it with a brake. When it cannot be found, say so and cap it, named.
4. Weight, centre of gravity, a body that is too heavy sinks to the floor and lies there; one that is tied (a line's length) stays near its point.
5. No energy from nothing: a still sea ends still. A body with a not-a-number stops with its name.
6. Cost at most the study's 0.6 ms per body per frame.
7. A subagent that did not write it tries to break it.

---

# 0840b – This part floats

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0840a · **Branch:** the session's
**Area:** new `blender/floaters.py`, `ops_floaters.py`, `ui_floaters.py` (5 Scene & Render, beside Vessel motion), `props.py` (adds), functions, tour, PC check with a Heavy line (100 bodies), guide

1. Right-click a part, sub-assembly or prop > **Let it float**. The weight comes from its material and size, or he types it; the panel says how deep it will lie, or that it sinks.
2. The 3D view shows it lying in the water before any Build.
3. Build & play keys it, thinned (1 mm / 0.1°), and says what it costs in the project. Changing the sea says "build again", as the cables do.
4. It can start hanging in a crane and be let go in the film; from then on it floats.
5. A small ring of foam and a wet band, cheap, off for more than 20 bodies.
6. **Pictures and a 10 s clip for the owner's OK:** container, buoy, pallet, at Beaufort 2 and 5.

---

# 0840c – Hits and a passing ship's waves

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0840b (sailing ships: 0839b) · **Branch:** the session's
**Area:** new `core/floater_hits.py`, `blender/floaters.py`

Ship against body, body against body, against a pile or quay wall. Momentum is kept; nothing sinks into a hull (at most 2 cm); a body squeezed between ship and quay does not fly off. The passing ship's own waves rock it (the study: a tug 25 m off at 10 knots, 7.5°). A clip for the owner's OK.
