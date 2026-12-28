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

**Who:** worker · **Model:** Opus · effort High (new solver) · **Status:** done (26 Dec), queued for the train · **Branch:** `claude/funny-allen-vuv7qy`
**Area:** new `core/track_chain.py`; `core/track_ride.py`, `blender/track_ride.py`, `core/chain_make.py`, `blender/chain_make.py`, `tracks.py`; tests, tour, PC check, guide. **Not:** `soil*.py` (0920), `core/vehicles/` (b)

1. **The lower run lies on the ground between the rollers:** each shoe on stone, kerb, plank or edge, up to what the chain's slack allows; the length of the chain stays the same (the upper run gives it back). The links stay whole, the pins together within 1 mm.
2. **Stones and edges are read finer** where there are any: 3 cm, only under the tracks. Flat ground costs what it costs today.
3. **A machine without pivots** (two tracks fast in the frame): best rest of both on the ground, climbs a stone, balances, tips over; slowly at the top, never a jump.
4. **On the live ground:** the tracks ride on it, press in a little by the kind of soil and leave their print; what digs does not lift its own machine (`tasks/0861/APP-API.md`, "would ask in a circle").
5. Worked out at Build; no Python while playing.
**Measure:** Build of 60 s with 8 tracks of 90 shoes, before and after; a picture while playing: at most 2 ms more.
**An independent tester:** a 30 cm stone under one track, a kerb at an angle, a trench edge, a plank, driving back over the same stone, a turn on the spot on a stone.
**Done when:** a clip, close by, of one track over a stone and a plank, and the invented machine on four sets over a rocky beach, **for the owner's OK** · one green `[full run]`, `changes/0922a.md`, report, queued.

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

## Report 0922a (26 Dec)

**Built.** The shoes of a track lie over what is under them. A stone, a plank or a kerb lifts them between two rollers up to the
chain's slack, from there on it lifts the machine; the upper run gives the length back. New choice **No pivots** in the Set-up
window (picked by itself for two tracks without a pin): the machine climbs, balances and tips over. Tracks ticked "Presses" go into
the live ground by 1 – 6 cm, by kind of soil, and leave their print; what digs does not lift its own machine. Tracks the app made
work on track sets too. New tour stop, PC check line, function entry, guide section with picture, 2 guide questions.
Notes: `tasks/layout/0922a.md`.

**Measured on the 4-core test machine** (no graphics card), about 65 s of film, 8 tracks:

| | before | now |
| --- | --- | --- |
| Build, even ground | 1.3 s | 1.4 s |
| Build, 900 stones over the whole way | 3.8 – 5.1 s | about 12.5 s |
| One picture while playing, even ground | 10.6 ms | 10.8 ms |
| One picture while playing, stones | 11.2 ms | 9.3 – 11.3 ms |

The test machine's tracks have **28 links, not the 90 of the brief**. The chain part alone, worked out for 8 tracks of 90 links on the
same stony ground: 7.8 s (about 4 s with 28 links); a whole Build with 90 was not measured.
Pins together within 1 mm everywhere (0.17 mm on made tracks; the CAD track's 0.76 mm is there without this too).

**The independent tester** (a subagent that had not written the code) ran the six cases of the brief and about 25 more. My own tests
had all passed. It found, and this was fixed and got a test:

| Found | before the fix | after |
| --- | --- | --- |
| Build stopped with an error on a machine made larger or smaller | error | drives, links together |
| A machine without pivots left the ground before a stone, a ramp, a ledge | 48 – 635 mm | 0 – 3 mm in the app (stone, beam, ledge); worked out without the app, on a coarser reading: ramps 1 – 2 mm, rock 6 mm, stone, beam and ledge 18 – 25 mm for up to 8 pictures |
| The lower run shivered over a stone | pins 25 mm forth and back, 114 of 298 pictures over 5 mm | 7 mm, 2 of 298 pictures (beam: 10 mm, 6 pictures; ledge: 12 mm, 11 pictures) |
| A stone that comes in sideways (turn on the spot) lifted the shoes at once | 75 mm in one picture | 16 mm |
| Level over a 2.4 m trench it cannot span | 0° | its nose goes down 9°, then it reaches the other side |

The first run on GitHub found one more: a machine that stands partly over nothing stopped the Build. The chain now takes any
ground (240 random ones, walls and holes: no error, links whole).

**Left open**
- Turn on the spot on four sets: a set whose stone slides out sideways comes down fast. The
  worst shoe drops 11.6 cm in one picture; with the old code it was 7.8 cm. The pictures after it are the same as before.
- Live ground: with one shoe of the **upper** run ticked, the app takes the ground level from that shoe and the machine rides 0.7 m
  too high, without a word. In `soil.py` (older code, 0920's area) – for the lead.
- On stony ground the upper run hangs in its bow for the whole film; a track on even ground all the way stays as drawn in CAD.
- Sharp edges sink 1 – 2 cm into the shoes. With stones on both sides a set can still hang at the end of its tilt; the app says so.
- Seen by nobody on Windows or on a graphics card yet.
- **For the lead:** the owner asked for a hydraulic tensioner (26 Dec): draft brief 0922c at the end of this file; his answer: only the tensioner, as the next task. He gave his OK on the two clips on 26 Dec.

**Runs:** 51985827218 (an early version, full: one real failure, a machine partly over nothing) · 51994364618 (`[full run]`: all green but `test_chips`, red twice: its background render passed its 300 s limit) · 52000086703 (`[full run]`, main merged in: no test red, two pieces stopped at 15 minutes: one hung in the checkout, one held `test_tour_clash_7`, which the new tour set had shifted to six long sets; the times per set are recorded now) · 52003051844 (`[full run]`: no test red; two pieces hung in the checkout and were run again). `test_chips` is not slower with this task (one try each on the web machine beside a render: 184 s, old code 220 s): it shared a piece with `test_vans_new` and `test_lightbake_break`, all three recorded far too short. Their real times are recorded here.
**Subagents:** one (the tester, on its own copy). **Model:** Opus, effort High – right: new solver, and the faults were hard ones.

# 0922b – The library's excavators and other tracked machines

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0922a, 0915 and 0908b on `main`
**Area:** `core/vehicles/machine_parts/excavator_tracks.py`, `runs.py`, `blender/vehicle_pieces.py`, `vehicle_drive.py`, `drive_live.py`

1. The chain is links that go round; sprocket, idler and rollers turn with it, left and right by themselves. At Traffic and further away one moving picture or nothing, whichever is cheaper.
2. Drives along a path, on the spot and by hand (0916b), gives with the ground as 0922a does; the upper part swings by itself on top.
3. Bulldozer, drill, crawler crane, mini with rubber tracks: the same, by their own numbers.
**Measure:** ten excavators driving, a picture while playing.
**Done when:** a clip of the 22 t over a stone and up a bank **for the owner's OK** · then as a.

# 0922c – Hydraulic track tensioner: a cylinder pushes an end wheel outward

**Brief reviewed by the lead, 27 Dec 2026.** **Started by:** owner, 26 Dec 2026, on 0922a's clips:

> "Could we also have Hydraulic suspension, a cylinder that pushes one of the main sheaves outward."

**Who:** worker · **Model:** Opus · effort High (the chain solver again) · **Status:** open – can start (0922a is on `main`, 0.2.694) · **Branch:** the session's
**Area:** `core/track_chain.py`, `core/track_ride.py`, `blender/track_chain.py`, `track_ride.py`, `ui_track_ride.py`, `tracks.py`, `core/chain_make.py`, `blender/chain_make.py`; tests, tour, PC check, guide. **Not:** `core/vehicles/` (0922b takes it over later)

**Today:** the wheels stand still in the track frame; the only spare chain is the play in the pins (at most 0.5 mm a link). `tracks.py`
refuses a track "whose wheels move against each other (a tension idler on a joint)".

1. **A tick "Hydraulic tensioner" per track set:** which end wheel slides (proposed: the one that does not drive), its stroke, how hard it pushes (soft – firm). Off = as 0922a.
2. **On even ground** the cylinder holds the chain tight: the upper run hangs in its normal bow.
3. **Over a stone** the shoes need more chain: the wheel gives way inward, up to its stroke, and the shoes wrap further round the stone before the frame is lifted. After the stone the cylinder pushes the wheel out again, smoothly.
4. **What is seen moving:** the wheel, its fork and the cylinder's rod. Parts from CAD: click wheel, rod and barrel. A track the app made: the app draws a simple cylinder.
5. The chain's length stays the same, pins together within 1 mm; worked out at Build, no Python while playing.
**Decided (owner, 26 Dec):** only this tensioner, no cylinder for the ride height; a task of its own after 0922a.
**Measure:** Build and a picture while playing, against 0922a.
**An independent tester:** 0922a's six cases with the tensioner on, stroke 0, stroke used up, both tracks at once.
**Also (lead):** which end wheel drives is read from the track, never guessed: the sliding one is the other; both picked = one line that says why not. Projects saved
with 0922a open and play as before (the tick is off): a test. The same clip shows wheel, fork and rod moving, large enough to judge.
**Done when:** a clip, close by, of one track over a stone with the wheel giving way and coming back, **for the owner's OK** · one green `[full run]`, `changes/0922c.md`, report, queued.

### Design 0922c

- **The rule** (`core/track_chain.py`, no Blender): the wheel that does not drive can stand `u` metres in, 0 … stroke. `tension` works
  out per frame how much chain the shoes take on the ground as it is there → raw `u`; `eased` makes it one smooth way, the same
  forward and backward; `solve(…, slide=u)` lays the pins with the wheel there. 1 cm of the wheel = 2 cm of chain (both runs).
  `Chain.give` (what the ride takes off the ground before the frame is lifted) grows with stroke and softness.
- **The text**: a set's `"tens"` = {on, stroke, push, wheels, rods, barrels}; not there = off = as 0922a.
- **Which wheel**: the other one than the one that drives, read from the track (the joint it follows, a made track's sprocket). Nothing
  says it: the set-up asks for a click. The driving wheel or both ends clicked: one line says why not.
- **Seen moving**: the wheel's joint, the clicked fork and rod get keys on their *delta* location at Build; no joint is made, nothing is
  parented anew. A made track draws a fork and a barrel; its node tree moves the idler and the fork.
- **Files**: `core/track_chain.py`, `core/track_ride.py` (one line), `core/track_sets.py`, `core/chain_make.py`,
  `blender/chain_make.py`, `blender/track_chain.py`, `blender/track_ride.py`, `ops_track_ride.py`, `ui_track_ride.py`, `props.py`;
  new: `blender/track_tension.py` (the example), `tools/make_test_tensioner.py`, tour set `tracktension`.


## Report 0922c (28 Dec)

**Built.** New step **Track tensioners** in **Set up a tracked machine…**: a tick per set, stroke, soft – firm, and the wheel, fork / rod and
barrel to click. The wheel that slides is the one that does not drive, read from the track; nothing says it = the app asks for a click.
Over a stone it gives way, fork and rod with it, the barrel stays, and it comes all the way out again. Tracks the app made draw a simple
cylinder. New test machine (`test_tensioner.step`, made up), tour stop, PC-check line, function entry, guide section with picture.
Off = as 0922a (test). Notes: `tasks/layout/0922c.md`.

**Measured on the 4-core test machine** (no graphics card), the example (two tracks, a 26 cm stone), two builds each:

| | tensioner off | on |
| --- | --- | --- |
| Build | 1.1 and 1.7 s | 1.4 and 1.5 s |
| One picture while playing | 6.4 and 5.7 ms | 4.7 and 5.0 ms |
| Front wheel gives way | 0 | 25 mm at most, 0.000 mm left at the end |
| Machine lifted | 146 mm | 154 mm |
| Pins together within | 0.2 mm | 0.2 mm |

The machine is lifted 8 mm **more** with the tensioner on in this example, not less; the cause was not looked for.

**The independent tester** (a subagent that had not written the code, about 250 builds; all my own tests had passed) found five faults, all mended:

| Found | after |
| --- | --- |
| Chain torn open by 12 – 53 cm over a pit or a ledge | closed within 0.2 mm in the cases run again; a test |
| Stroke of 40 cm and more: the chain 44 mm inside the wheel | stroke at most 0.8 of the wheel's round, said in the Check step; a test |
| Upper run whips, machine bobs between stones | less, not gone: worst case the body moves 21 mm within ± 5 pictures (28 before, 9 without a tensioner), the pins 31 mm a picture (54 before, 15 without) |
| Any part taken as fork, rod or barrel | wheels and links refused, for a fork or rod also what is longer than half the track; a test |
| Stop wiped a rod's own delta location | kept; a test |

**Left open:** on tracks the app makes the rollers stand close, the wheel gives way 2 – 9 mm only. Shoes still go 12 – 20 mm into a
stone's edges, as in 0922a. Not tried: the live ground with a tensioner, Windows by hand (the owner's PC).

**GitHub runs.** 1: red (guide picture missing, a guide question answered by the new section – both mine). 2 (52292276281): red for three
reasons outside this task: the exploded-views check (mended on `main` by 0656a), the PC check `looks.plain_steel` (below), and Windows p3,
which hung 27 minutes in the checkout's `git fetch` before any test.
3, the `[full run]` (52319557038): green on the second attempt; at the first, two of its pieces (real app r1, test suite 57) hung in the same
`git fetch`, no test failed, only those were run again.
**Mended on the way:** `looks.plain_steel` read a group of a project it had closed and stopped Blender at random (known since 26 Dec, 0861c).
A new test (`tests/test_pccheck_dead_items.py`) reads every PC-check line for the same fault; it was the only one.
**For the lead:** the hang in the checkout is an old one (0884b, 0903a, 0909 …) and nothing limits it yet: a time limit and a second try on that step
would save a full run each time.

**Model:** Opus · High, right for the solver. One subagent (the tester).
