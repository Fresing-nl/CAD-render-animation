# 0922 – Tracks that run and give with the ground (0922a, b)

**Started by:** owner, 26 Dec 2026, on the 22 t excavator:

> "Do the tracks actually move in animation and move with the terrain if a bump or rock comes under it? Good tracks could also be useful for the tracked digging machine (but not priority 1 there)."

## What there is today (lead, read in the code and reports)

| | Runs by its way | Tilts with the ground | The chain itself bends over a stone |
| --- | --- | --- | --- |
| Machine on track sets (0868a), made tracks (0868b), his own CAD | yes, each track by its own way, also on the spot | yes, every set on its pivot | **no:** the chain keeps its shape; on something narrower than 10 cm it sinks in up to 4 cm |
| The library's excavators (0908b, `excavator_tracks.py`) | **no:** the chain is one piece that stands still | only as one body | **no** |

**The rule how a real one does it:** the rollers sit fast in the track frame, the frame fast in the machine (excavator) or on a pivot (track sets). A stone lifts the shoes between two rollers a few centimetres, until the chain is tight; from then on it lifts the frame. The machine climbs, balances on the stone and tips over it, slowly. The upper run hangs in a bow between its carrier rollers and gets tight or loose with it.

# 0922a – The chain gives (made tracks, CAD tracks, track sets)

**Who:** worker · **Model:** Opus · effort High (new solver) · **Status:** running (26 Dec) · **Branch:** `claude/funny-allen-vuv7qy`
**Area:** new `core/track_chain.py`; `core/track_ride.py`, `blender/track_ride.py`, `core/chain_make.py`, `blender/chain_make.py`, `tracks.py`; tests, tour, PC check, guide. **Not:** `soil*.py` (0920), `core/vehicles/` (b)

1. **The lower run lies on the ground between the rollers:** each shoe on stone, kerb, plank or edge, up to what the chain's slack allows; the length of the chain stays the same (the upper run gives it back). The links stay whole, the pins together within 1 mm.
2. **Stones and edges are read finer** where there are any: 3 cm, only under the tracks. Flat ground costs what it costs today.
3. **A machine without pivots** (two tracks fast in the frame): best rest of both on the ground, climbs a stone, balances, tips over; slowly at the top, never a jump.
4. **On the live ground:** the tracks ride on it, press in a little by the kind of soil and leave their print; what digs does not lift its own machine (`tasks/0861/APP-API.md`, "would ask in a circle").
5. Worked out at Build; no Python while playing.
**Measure:** Build of 60 s with 8 tracks of 90 shoes, before and after; a picture while playing: at most 2 ms more.
**An independent tester:** a 30 cm stone under one track, a kerb at an angle, a trench edge, a plank, driving back over the same stone, a turn on the spot on a stone.
**Done when:** a clip, close by, of one track over a stone and a plank, and the invented machine on four sets over a rocky beach, **for the owner's OK** · one green `[full run]`, `changes/0922a.md`, report, queued.

# 0922b – The library's excavators and other tracked machines

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0922a, 0915 and 0908b on `main`
**Area:** `core/vehicles/machine_parts/excavator_tracks.py`, `runs.py`, `blender/vehicle_pieces.py`, `vehicle_drive.py`, `drive_live.py`

1. The chain is links that go round; sprocket, idler and rollers turn with it, left and right by themselves. At Traffic and further away one moving picture or nothing, whichever is cheaper.
2. Drives along a path, on the spot and by hand (0916b), gives with the ground as 0922a does; the upper part swings by itself on top.
3. Bulldozer, drill, crawler crane, mini with rubber tracks: the same, by their own numbers.
**Measure:** ten excavators driving, a picture while playing.
**Done when:** a clip of the 22 t over a stone and up a bank **for the owner's OK** · then as a.

---

## Design 0922a

- **`core/track_chain.py`** (new): one track as a chain in its set's own upright plane. `of_loop` = the loop, where its rollers
  and carrier rollers are, the play in its pins (at most 0.5 mm a pin: that is where the slack comes from, wheels stay put).
  `Chain.give(x)` = how far a stone may lift the shoes at x (0 under a roller). `solve(chain, travel, xs, ground)` = every pin at
  every frame: the lower run as a string with stiff links over the ground and under the rollers, the upper run hangs with what
  is left.
- **`core/track_ride.py`**: a `Track` may carry its `chain`; a `Machine` may be `fixed` (its tracks fast in the frame: all
  tracks one plate, loaded at its middle, tipped slowly). `Raster` reads 3 cm where the ground is rough. What a chain gives is
  taken off the ground before the set is laid on it. `profiles` = the ground under each track, for the chain.
- **`blender/track_chain.py`** (new): after a Build the pins of every frame in one hidden table a track; a node tree of its own
  reads the frame's row (no driver, no Python); Stop puts the everyday tree back. Flat ground: no table, all as before.
- **Live ground:** a function in `track_ride.GROUNDS` that reads the ground **as it was before anything dug**, pressed in by the
  kind of soil. `soil*.py` stays untouched.

---

## Report (filled in by the chat that did the task)
