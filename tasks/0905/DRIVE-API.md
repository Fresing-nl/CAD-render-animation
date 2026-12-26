# DRIVE-API – trains drive on the tracks (task 0905e, the core; no Blender)

For 0905e's part in the app (after 0904c), 0904d (turnouts that move), 0904e (level crossings), 0904f (the wire). Three modules, NumPy only:
`core/rail_pose.py` how a train stands on a track · `core/rail_drive.py` a trip that drives itself · `core/rail_hand.py` driving by hand.
Trains come from `core/vehicles/consist.py` (TRAIN-API.md; importing it needs `bpy` for its vector maths), tracks from `core/rail_net.py`
(`tasks/0904/RAIL-API.md`). SI and radians, + = to the left; speeds of tracks and goals in km/h. **It looks right, it is no running-time
calculation.** Refusals are `ValueError`s in words for the user.

## A trip

```python
from fresing_render.core import rail_drive as D, rail_net as N
from fresing_render.core.rail_net import Place

w = N.work(net)
trip = D.Trip(train=consist.write(t), at=Place("t1", 400), goals=(D.Goal("t7", 120), D.Goal("t1", 900, wait=20)))
text = D.to_text(trip)                     # THE one thing to save; D.from_text(text) == trip
ride = D.drive(w, trip)                    # the way, the turnouts, the speeds: under 0.1 s
f = ride.on(frames / fps)                  # any moments, in any order: one moment gives what the whole film gives
```

- `Trip`: `at` = where the train's **front** stands and which way it looks · `goals` · `wait` s before it leaves · `speed` km/h at most (0 = as it may) ·
  `sway` 1 = as usual, 0 = none. `train` = a consist text, or the user's own model on rails as JSON `{"axles": [[metres to its front, radius,
  "name"], …], "length":, "middle":, "mass": t, "speed":, "name":, "gauge":}` (`middle` in the axles' coordinates).
  `D.own(spec, length, middle, mass=…)` makes that text from 0847a's `vehicle_find.spec_of` (a rail wheel is measured there over its flange: 28 mm are taken off);
  the wheelsets are then "axle_1" … Two axles nearer than 3.5 m stand in one bogie, the others by the gaps between them.
- `Goal(track, m, way=0, wait=0, speed=0, through=False, avoid=())`: **the end that goes first stops there** (going back: the rear). It chooses by itself which end goes
  first, where it turns back (its length + 3 m past the turnout, 8 s of standing) and every turnout. `speed` holds on the way there only. `through` = it runs on without stopping.
  A train that stands on a turntable cannot begin a trip there (said in words).
- **Three clicks**: pick the train, click a place (`Goal`), done. A click on a turnout on its way: `D.other_way(w, trip, "w3")` → a new trip by the other
  way to the same places (again = back), or words why not. It adds a `through` goal just behind the turnout.
- `D.fork(w, place, far, stand)` → the next turnout that gives a choice: `.m .node .ways` (left to right) `.now`.

`ride`: `.seconds` · `.notes` (words: too heavy, a bend too tight, another gauge, the train's own faults) · `.stretches` (`t0 t1 line a b`; `move` on a turntable) ·
`.motion(t)` → metre of the front, m/s, m/s² · `.forward(t)` 1 / -1 for the lamps (`consist.Row.lamps`) · `.place(t)` ·
`.over(track, m0, m1)` → [(from, to)] seconds with the train there: **level crossings, signals** ·
`.blades` {(turnout, drive): [(second, position), …]} = keys for 0904d, straight lines between them; they lie right 5 s before the train and never move under a
wheel (when there is no time they stood so from the start) · `.bridges` [(from, to, id, position before, after)] turntables and traversers, also when they fetch the
train · `.passes` = when wheels are on which blades: with several trains put all passes into one `D.blades(w, passes, w.stands())`.
**Two trains do not see each other** (yet): compare their `over`.

`f` (one row per moment), for vehicle `k` (0 = the front one; `ride.train.vehicles[k].way` -1 = it stands turned):

- `f.body(k)` → (place n x 3, axes n x 3 x 3): the vehicle's zero (its middle, on the rails' height) and its own x, y, z, swaying. `sway=False`: still.
- `f.under(k)` → {node: pose} of beams, bogies and wheelsets in the world, by the names of `lay.supports` · `f.within(k)` the same seen from the body: what to key when
  they are its children · `f.roll(k)` {wheelset: radians, + to its own front}; turn it on top of its pose. Continuous over stops, reversals and turntables.
- `f.coupling(i)` between `i` and `i + 1`: `a b` the ends of the bar, `long more`, `turn_a turn_b` (left, up) to either vehicle, `gap` (left, right) between the faces 0.875 m
  aside (below 0 = buffers pressed in). For couplings, hoses, gangways.
- `rail_pose.quats(axes)` → quaternions without jumps; `core/thin_keys.thin` for fewer keys. **Nothing has to run while playing.**

## How it stands, how it drives

Every axle is on the track at its own metre, a bogie lies between its axles, a body between its pivots, two coupled vehicles meet face to face in the middle. Shared
bogies (tram, coach set), ends that rest on a neighbour and loads hung between two halves are solved the same way. Wheels: at most 3 mm beside the rail (tested
against the net's own rails; measured numbers in the report). The metre runs on through everything: `s` is the front's, forward it grows, back it falls.

Pull, power, resistance, climb and bends give the speeding up; heavier goods trains brake softer; a bend may push 0.65 m/s² aside after its lean; pushed back without a
cab in front 40 km/h. The numbers stand at the top of the module, estimates marked. Sway: the body alone, on two springs (0.9 Hz roll, 1.3 Hz nod): bends, braking, an
uneven track, blades, and the joints of tracks whose type is "old" every 25 m.

## By hand

```python
from fresing_render.core import rail_hand as H
d = H.Driver(w, train_text, Place("t1", 400))      # a drive.Model (axes go, steer): the drive tool's Recorder, keys, pads, wheel work
rec = Recorder(d, d.begin()); rec.tick(controls, dt); rec.back(5)
d.ahead(rec.state)                                 # (Fork, metre) the driver can still set: draw it; None = nothing in 1.5 km
text = H.take(d, rec); ride = H.ride_of(w, text)   # save the text; the ride is the same kind as a trip's
```

Up / Down as with a car (held on where it stands: backwards). Left / Right: the turnout ahead one way further to that side, as the driver sees it, also going
back; one nearer than its blades need is left alone. Turnouts met from behind set themselves. It slows down by itself for bends, turnouts and the track's end. A take is one
metre each 0.2 s (about 1.6 kB a minute). `Recorder.states` is new (added to `core/drive.py`). The kind is **not** registered in `drive_models`:
the panel would offer it before it can be used; it needs a net and a place, not a preset. A turntable cannot be turned by hand yet.

For drawing the live train: `rail_drive`'s frames need a ride; while driving use `rail_pose.Stood(d.train, state.own["line"], d.metre(state))` → `.body .under .roll .coupling`
(not swaying; 61 vehicles at one moment: 45 ms on the 4-core web machine, 5 vehicles 4 ms).
