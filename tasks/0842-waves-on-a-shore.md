# 0842 – Waves that break on a shore (0842a – c)

**Started by:** owner, 22 Dec 2026 (0597 picks: group E; "shore wait" = on the user's **own terrain**, which is in the app now)
**Private vessel:** no.

| Part | Title | Starts |
| --- | --- | --- |
| **a** | Core: how waves turn, grow and break on this coast | **now** (new files only) |
| **b** | The sea draws it: rollers, white water, run-up | after a, 0838b, 0805 and the owner's 0646 picks |
| **c** | Wet sand; a changed coast | after b and 0800 |

**Goal:** paint a beach on the Outdoor tab beside the sea and the waves come in, stand up, break and run up the sand; in a bay softer than on a headland. For a cable landfall.

**Read first:** 0597's report point 6 · `tasks/0597/shore/README.md`, `INTERFACE-0571.md` · **`tasks/0631/WATER-API.md` section 6** (`core/water.shore()` gives band, line, slope and run-up already: use it, never a second sea level) · `tasks/0627/TERRAIN-API.md`.

**Rules:** maps in the cache folder, never in the project · no Python while playing · no coast in the project = nothing extra · one green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0842a – Core: waves on this coast

**Who:** worker · **Model:** Opus · effort High (solver) · **Status:** running · **Branch:** `claude/tender-mayer-go85w7`
**Area:** new `core/shore.py`, tests, `tasks/0842/SHORE-API.md`. No Blender file, no version
**Not:** `core/water.py` (read it; a wish goes in the report)

1. Wave rays over the terrain's depth (prototype `rays.py`, `shore2.py`); per group of waves a map of phase and height. A row's period holds the current: take it out first (up to 31 % off otherwise).
2. Breaking, white water, run-up. On a straight beach equal to the closed form within 0.02 rad / 0.3 %.
3. **The checker's cases as tests:** waves along the shore or coming from the land gave an empty map, exactly 90° stopped it.
4. **Behind an island or breakwater** the study had no waves at all. Let some go round it, simply, and say how it was done.
5. Where the terrain ends the open sea goes on without a step.
6. At most 12 s for 1 km² on one core, in pieces that can be stopped; the same input gives the same maps; only what a dug or raised place changes is made again when that is safe.
7. Formulas read again at their source (Stockdon 2006, breaker height), with links: the study wrote them from memory.
8. A subagent that did not write it tries to break it.

---

# 0842b – The sea draws the surf

**Who:** worker · **Model:** Opus · effort High (shape and render time; big) · **Status:** open – waits: 0842a, 0838b, 0805, 0646's picks (they touch the same edge) · **Branch:** the session's
**Area:** new `blender/shore.py`, one hook in `surroundings.py`

1. In the shore band the sea's own mesh and material read the maps. One sea, no seam at the band's edge.
2. Waves stand up, lean and break as white water that rolls in and thins out. A curling tube is not asked.
3. The fine sea reaches the whole surf zone when the camera looks at it (up to 180 m; today's ring is 60 m).
4. The maps are made in the background; the 3D view shows the old ones until then and says so.
5. Times: frame change, render, against the open sea.
6. **Pictures and a clip for the owner's OK, early** – one still before the rest is built: the study has no render of surf.

---

# 0842c – Wet sand, and a coast that changes

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0842b, 0800 (the ground's shader) · **Branch:** the session's
**Area:** `blender/shore.py`, the ground's material, tour, PC check, functions, guide

Sand darkens and shines where the last waves reached and dries again; gravel and rock each in their own way. A brush stroke in or before the band says "waves are being worked out again" and does it; one on dry land does not. Tour stop "A beach", guide section, times on the web machine. Pictures for his OK.
