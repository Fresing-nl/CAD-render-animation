# Drives – what 0859b, 0859i and 0859j need to know (task 0859f)

Kinds, all in the set "Drives" of the list: `motor`, `gearbox_worm`, `gearbox_line`, `coupling`, `shaft`, `rack` (`core/parts/drives.py`),
`bearing`, `bearing_housed` (`bearings.py`), `hydraulic_cylinder` (`hydraulics.py`), `chain`, `toothbelt`, `vbelt` (`chains.py`).
Everything of `PARTS-API.md` holds for them. What is more is in **`blender/parts_drives.py`** (`D` below): one call = one change of the
project = one undo step; refusals are a `parts.PartError` with a sentence to show. **Nothing new is saved in a project.**

## Buttons to make

| What the user does | Call |
| --- | --- |
| "Put on a shaft": the new part, then a click on another library part | `D.put(scene, root, on)` – `on` = any object of the other part |
| The same on a shaft or in a hole of the machine | `D.put(scene, root, ob, shaft=D.Shaft(point, along, dia, length, gives))` in metres, world: middle of the shoulder, the way out of the machine; a hole: its mouth, the way in, `gives=False` |
| "Make it turn" for a chain or a toothed belt (`D.can_run(root)`) | `D.run(scene, root)` in place of `parts.turn`; off: `D.stop` |
| "Make it a cylinder" for a `hydraulic_cylinder`: click the two parts its ends sit in | `D.cylinder(scene, root, foot_on, rod_on)`; which one it is now: `D.cylinder_of` |
| Any other size, arrow or typed text | **`D.change(scene, root, s)` in place of `parts.change`** – for every part: what sits on it (or what it sits on) goes along and takes the new size, a chain goes on running, a cylinder stays between its pins |
| Take a part away | `D.remove(scene, root)`: its joints, track or cylinder go too, what sat on it stays, free |

Each returns a text for the line under the button ("" = nothing to say).

## What `put` does by itself

- Takes the first free pair of a shaft end and a bore (`D.ports(root)` lists them; `port=`, `on_port=` name one: "output", "bore 2").
- **Sizes:** the bore takes the shaft's size; a plain shaft takes the bore's. A sprocket or pulley without room for that bore gets more teeth
  (both wheels, the ratio stays). An in-line gearbox takes the motor's flange and comes in a size that has it, the motor gets a flange. What
  still does not fit is said, not refused.
- **Two shafts:** a coupling is made between them (`between=False`: refused with a sentence).
- `angle=` turns the new part round the shaft (degrees), the key stays in its slot; without it the shafts of a chain or belt drive lie level.
- Key on key, held by the other part (`parts.attach`), so moving the first one moves all.
- Both get their joints and **couple by themselves**: the joint follows the other's, 1 : 1 at that shaft, whichever way the arrows point; put on by
  its slow shaft, a gearbox's fast shaft turns that much faster. One slider – the motor's – then turns the lot, in a "Joint" step or by a motor.

- Put over to another part, it turns with that one from then on (and says so). A circle – a part on what sits on it – is refused before
  anything is touched.
- A cylinder is built with the machine as its file has it: when its pins are out of reach there, that is said with the two lengths.

## For a kind of your own

Give it `ports(s)` → a list of `core.parts.drives.Port(name, joint, at, along, dia, up, gives, length)` in its own mm and `put` works on it.
`gives` = a shaft's end (`at` its shoulder, `along` out of the machine), else a bore (`at` its mouth, `along` into it); `up` = where the key is;
`joint` = which of its joints turns it; `length` = how long / how deep (`D.FREE` = a shaft may pass right through). A kind with a turning
wheel and a `bore` setting works without (`wheel`, `gears`). Two kinds that know each other: `mate(s, port, kind, other, moves)` → settings.

## Limits, said to the user where they matter

- V-belts are drawn standing still: a belt looks the same wherever it runs; the pulleys turn.
- A toothed belt that runs is made of straight pieces a tooth long: on a small pulley its back shows light facets. Standing still it is smooth.
- A chain drawn whole (`apart` off) with only `parts.turn` on has turning sprockets and a chain that stands still: use `D.run`.
- `core/tracks.py` takes three pins within 0.2 mm (`STRAIGHT`) for a straight run, so a **3 mm belt on a pulley of 40 teeth or more** (rarely an 8 mm one
  near 96) cannot run; `D.run` says so and leaves it standing. The cure is one line there: `min(STRAIGHT, 0.02 * p)`.
- A gearbox's casting, a motor's fins, hubs and cages are our own drawing; sizes that machines are fixed or coupled by are the standards'
  (`tasks/0859/f/SOURCES.md`).
