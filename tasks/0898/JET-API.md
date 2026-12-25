# Jets and sprays of water – how a vehicle (or any part) names its nozzle

Task 0898c. For whoever makes a vehicle, a crane, a ship or a machine that sprays water: a fire engine's monitor, a water
truck's spray bar and gun, a sweeper's mist, a wheel wash, an extinguishing boat. You say **where** the water leaves and
**which way**; how it flies, breaks up, lands, splashes and wets is the app's.

## 1. A nozzle is one text on a part

```python
from fresing_render.core import jets                       # no Blender needed
ob[jets.MARK] = jets.mark("MONITOR", at=(3.1, 0.0, 3.4), way=(0.85, 0.0, 0.5), name="Roof monitor")
```

- `jets.MARK` = `"fr_jet"`: a custom property on **the object the nozzle is fixed to** – the barrel that turns, not the
  truck. What moves that object (a joint, a drive, the ship) moves the nozzle.
- `at` = where the water leaves, `way` = the direction it goes, both in **that object's own coordinates**, metres. Put `at`
  1 – 2 cm outside the shape.
- `across` = the direction a spray bar or a flat fan lies in (a bar: along the bar). Left out: level, square to `way`.
- More numbers when the kind's own do not fit: `flow=` litres a minute, `bar=`, `spread=` degrees, `width=` metres (a bar).
- Several nozzles on one object: `ob[jets.MARK] = jets.marks([jets.mark(…), jets.mark(…)])`.
- `jets.read_marks(text)` gives them back as a list of dicts and leaves out what it cannot read.

The text is a choice that stands in the vehicle's model, no field of the project; nothing sprays because of it.

## 2. In the app

`blender/jets.py`:

| | |
| --- | --- |
| `from_marks(scene, root)` → names | makes a nozzle for every mark on `root` and below, **shut** (off). Called twice it makes nothing twice. Call it where your vehicle is put down, or leave it to the button: with a vehicle selected, *Sprays water* offers "Its own nozzles (3)" |
| `add(scene, ob, kind, at=, way=, across=, spec=, name=)` → row | one nozzle on `ob`; `at` / `way` in the world |
| `of(scene, ob)` → rows | the nozzles on `ob` and below it |
| `row.on` | sprays from the start of the film (when its first step is Turn on: from that step) |
| `remove(scene, rows)` | |

A film turns them on and off with the step **Spray water** (6 Animation; `steps/jet.py`): *Turn on*, *Turn off*, *Swing to*. In
code: `b = a.blocks.add(); b.kind = "JET"; b.jet = row.key; b.jet_do = "ON" / "OFF" / "SWING"`, with `b.jet_turn`, `b.jet_rise`
in degrees for the swing. A monitor that is turned by its own joints needs no swing: move the joints.

- A nozzle sprays only while its part is there to see (Hide and Show steps too; an empty always counts as there).
- Vehicles drawn as copies of shared shapes (`blender/vehicles.py`) stop the water like any other part, and a nozzle put on
  one of their parts finds the end of its real shape (tried on 0883i's water truck: its gun, 0.3 s).
- Keep `at` clear of the vehicle's own frame: only the object the nozzle is fixed to lets the water pass near the nozzle.

## 3. The kinds

`MONITOR` fire monitor, 60 m and more · `HOSE` hand hose · `CONE` spray from a hand nozzle · `MIST` · `CURTAIN` water curtain ·
`BAR` spray bar · `LANCE` high-pressure lance · `DUST` mist cannon, sweeper, crusher · `WASH` cooling and washing · `BURST`
broken pipe · `FOAM` fire-fighting foam. `jets.KINDS[id]` has each kind's litres, bar, angle, run-up and dribble.

## 4. What it is without Blender (`core/jets.py`)

A picture is a **formula of the time**: `picture(paths, hits, ground, t)` gives the same whichever picture came before it.
Water flies on from where the nozzle stood when it left. `reach(spec, angle)` = metres to where most of it lands (held to
published figures of monitors within 15 %). It looks right; it is no calculation of a fire engine's reach.

## 5. Not here

Water in a tank that gets less, a tank truck that pours (0898b), rivers and basins that rise (0862).
