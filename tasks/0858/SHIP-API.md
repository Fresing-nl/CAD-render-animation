# SHIP-API – a crane on a ship's deck: the sums and the six checks

Task 0858a, 23 Dec 2026. For **0858b** (kinds, set-up), **0858d** (riding, winch modes), **0858e** (checks, plan), **0858f** (two
cranes), **0858g** (passive unit). `core/lifting_ship.py` (NumPy) works out the numbers, `core/lifting.py` (plain Python) holds the
rows C11 – C16. No Blender, nothing stored, nothing in the app yet.

## In ten lines

```python
from fresing_render.core import lifting_ship as K, vessel_motion as VM
deck  = K.still(motion)                                  # a VM.Motion: 600 s that count + 600 s before them, every 0.02 s
lift  = K.Lift(tip=(18, 22, 19), foot=(18, 8, 8.7), load=8000, rope=60, mode=K.ACTIVE,
               winch=K.Winch(speed=2.0, accel=1.5, delay=0.1, falls=1), charts=charts, hs=2.5,
               off_limit=6, side_limit=3, allowed=0.3, daf=1.3)
n     = K.work_out(deck, lift)                           # Numbers: peaks, n.held (the winch's keys), n.series (drawings)
rows  = K.rows(deck, lift, n)                            # [C11 … C16], lifting.Result like every other check
```

## Frames and units

m, s, kg, N, degrees. Points of the ship (`tip`, `foot`, `at`) are in **her own frame**: x to the stern, y to starboard, z up, from
her motion's **pivot** (`blender/vessel_motion.pivot`; sea level under her middle). A model's place in the scene at rest − the pivot
is that point for a bow at −x; a bow at +x (`bow_az` 0) turns x and y over (give `still` the same `bow_az`).
Slew: 0 = the boom points to the stern, 90 = to starboard, 180 = to the bow.

## A ship's motion: `Deck`

- `still(motion, seconds=600, lead=600, begin=VM.T0, bow_az=180, origin=…)` – lying; the film's first second is `VM.T0`.
  A steady list or trim: the `base` of the motion's roll / pitch channel.
- `sailing(track, ride, counts_from=, pivot=)` – `vm.ride_trip(...)` with times in equal steps of 0.1 s or less; start them 10
  minutes before `counts_from`.
- `fixed(like)` – a quay at the same moments. Two decks in one lift need the same times.
- `deck.place(p)`, `deck.rates(p)` = (speed, acceleration), `deck.into(d)` = world directions in her frame, `deck.periods`
  = roll, pitch, heave, each (shortest, longest) period that carries 90 % of its energy – a swell under the wind sea shows.
- **Never make a `Deck` from the film's own ride** (`ride_trip(…, eye=, near=)`): far from the camera it leaves small waves out.
- **Less than 600 s that count, or too short a lead: the rows are never green** (a short stretch shows smaller peaks).

## The winch

- `active(rise, dt, winch, start)` / `passive(rise, dt, unit, start)` → `Held`: `paid` = how much farther the hook hangs under the
  tip than in the middle (m; the hoist joint's value to add, + = down), `line` = rope off the drum, `left`, `speed`, `accel`.
- Constant tension = `active` against a deck: `Lift(mode=K.TENSION, against=boat_deck, at=(x, y, z))`. Active and passive take
  `against` too: the hook's height is then measured over that deck. `against=None` = the seabed, the world.
- `at` = where the load stands on that deck, in its own frame; without it the rows say "not checked". How far it stands **beside
  the tip counts** as lean of the rope (C12): put the boat (`still(…, origin=)`) where she lies.
- `hoisting` (m/s of the hook, up or down alike, never below 0) takes its part of the rope speed: the rest follows the motion;
  nothing left = the hook goes with the tip (`n.held` is None then).
- An unknown number is `None`, never a default: `winch.missing()` / `unit.missing()` name it, the rows say "not checked".
- `rope` = the distance from the tip to the load's centre of gravity: the long side when the load stands beside the tip.
- Assumed, said in the code: 2 % swing damping, 15 % for a passive unit without its maker's number, the way a winch catches up.
- For 0858g: `gas_spring`, `gas_period`, `gas_volume`, `transmissibility`; a unit's period holds with the gas charged for the load.

## The rows

| Row | Compares | Needs (else "not checked") |
| --- | --- | --- |
| C11 Chart at this wave height | load + rigging + block on the chart's `hs` column (next higher, within one set-up: several booms or duties and none picked = "not checked"). **No factor on top.** No such chart: the still-water chart × the larger of factor and DAF at the leaning lever arm, shown, never green | `hs`, a chart with `hs` |
| C12 Off-lead and side-lead | the ship's lean + the load's swing (standing on a deck: also where that place is from the tip) against the crane's limits | both limits, `rope` |
| C13 Winch speed | what is **asked** × falls (+ `hoisting`) against rope speed and acceleration; compensation off / passive: "not checked" | speed, acceleration, falls |
| C14 Left at the hook | ± m left against `allowed`; passive: stroke (end stop = red), load range | `allowed`, the winch's or unit's numbers |
| C15 Weight for a moment | (factor − 1) / (DAF − 1); the factor is never less than the tip's own motion gives; lifting off a moving deck adds the jerk | `daf`; with `against`: `stiffness` |
| C16 Swing | the rope's swing period against the ship's: within 25 % of them or between them = amber; also amber where the swing itself, worked out for every length in the range (`worst_swing`), grows 2.5 times beyond what it does out of step (from 1° on) | `rope` and / or `ropes=(shortest, longest)` |

- A number over its limit is red also when something else is missing: without the winch's data `n.factor` is the tip's own ("at least").
- `load`, `rigging`, `hook_block`, `tip`, `foot` must be there: without them a sentence (ValueError), no rows. Everything else may be None (`winch`, `unit`, `charts`, `config` too; `hoisting` is a number, 0 = none).
- `rows(deck, lift, n)` refuses numbers of another ship or lift. Limits, charts, `hs`, `daf` and `allowed` may change without new numbers.
- `hs` must be the wave height of the sea the `Deck` was made with: the core cannot see that they differ (only `hs` = 0 on a ship
  that moves is caught).
- C12 is for the rope length of this moment; C16 takes the whole lift's range.
- Not in it, printed as `leaves_out`: wind on the load, drifting apart, the ship's surge and sway (the app's motion has none), the
  heel the load gives the ship, water, rope stretch while hanging, picking up from the seabed or a quay, a swinging load's harder
  pull, a swing that heave alone builds up in a long regular swell.
- Plan sentences rest on mechanics and on HSE HSG221 paragraphs 23, 25, 79, 189 (read). The study's search excerpts (DNV, EN, API)
  are not used anywhere.

## Slewing

`Slewing(first, last, areas=[Area("House", 150, 210), Area("Mast", 350, 20)])`: angles run the way they rise, across 360.
`blocked(slew)` → names; `crossed(a, b)` = straight on in numbers (350 → 370 goes over the stern, 350 → 10 all the way back);
`way(a, b)` = the turn that stays clear, or None. An area's edges are blocked, the range's ends allowed. 360 degrees or
more = all round; a hard stop is a range a little under a full turn (−179.9 to 179.9). A `Slewing` never changes: make a new one. `area_round(name, foot,
corners, margin)` = the area something takes up, for 0858b's "Propose from the ship".

## Not taken over from the prototype

The A-frame's geometry (`tasks/0616/ship_cranes.py` `AFrame`: for 0858b) and `two_hooks` (for 0858f). A least boom angle per area:
not picked.
