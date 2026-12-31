# FALLS-API – waterfalls, weirs and rapids (0850a → 0850b)

Everything a button needs is in `fresing_render/blender/maker_falls.py` (`MF`). The numbers are in `core/falls.py`, the
node trees and materials in `blender/maker_falls_look.py`. Nothing here pushes an undo step: **the caller does, after the call.**

## The calls

| Call | What it does |
| --- | --- |
| `MF.places(scene)` | Every place where a river drops, in the rivers' order: a list of `Place(fall, choice, proposed, words)`. `fall` = the river's own numbers (`.height`, `.width` m, `.x`, `.y`, `.river`), `choice` = what stands there (`None` = nothing), `proposed` = `"waterfall"` or `"rapid"` (below 0.8 m), `words` = lines to show under the row (often none). |
| `MF.add(scene, fall, kind=None, **settings)` | Puts a fall there (the proposed kind when none is given); replaces what stood there. Returns the `Choice`. |
| `MF.change(scene, id, **settings)` | Changes one or more settings of a choice. |
| `MF.shuffle(scene, id)` | Other rocks. The same number always gives the same rocks. |
| `MF.remove(scene, id)` | Takes it away; the river is drawn there as before. `False` when it was not there. |
| `MF.choices(scene)` | Every choice, also those whose place is gone for now. |
| `MF.objects(scene)` | `{(id, part): object}`, part = rock, concrete, steel, water, drops, mist. |

`add` and `change` raise `core.falls.FallError` with a sentence for the user.

## The settings (`core/falls.Choice`)

| Name | Values | For the page |
| --- | --- | --- |
| `kind` | `waterfall`, `weir`, `rapid` | A waterfall on a drop below 0.8 m is drawn as a rapid (`words` says so); so is anything on a long slope (steep reach longer than 1.6 m and than half its height) |
| `water` | 0.3 … 2 (1) | How much water |
| `detail` | `full`, `simple` | Detailed / Simple |
| `stones` | 0 … 2 (1) | Stones in the lip, at the foot, on the banks |
| `mist` | 0 … 2 (1) | Mist |
| `gate` | −1 (none), 0 (shut) … 1 (open) | Weir only |
| `seed` | whole number | Shuffle = `MF.shuffle` |

`id`, `river`, `row`, `k` are kept by the app: never set them.

## What happens by itself

- The falls follow their river: `maker_water.refresh` calls them (hooks `CUTS`, `AFTER_REFRESH`, `CLEARED`, `DRIFTS`, `LOOKS`). A moved point, a level
  typed or dragged, a brush stroke beside it – nothing to call. A fall is worked out again only when something it is made
  from changed.
- **River and fall fit each other** – no call, no setting: the water above speeds up and sinks towards the edge, below it the
  foam drifts off and closes (about 12 – 15 m below a 2 m fall, more below a higher or fuller one), round bends, and into the
  next fall when that one is close. A river with a fall also gets a softer bank line and the speed of its calm water; without
  its falls it is the river it was.
- A level dragged until nothing drops: the fall is gone, its choice waits (`choices` has it, `places` does not) and comes
  back with the drop – it never jumps to a neighbouring drop. A river taken away takes its choices along.
- Saved: only the choices, one text on the collection "FR falls". Drops, rocks and water are worked out again after an open.
- Played from the scene's time: no bake, any frame, backwards, in the render queue.

## Worth knowing for the buttons

- A `change` costs one working-out (measured times: the report in `../0850-falling-water.md`). For a slider dragged live, call `change` at
  the release.
- In the 3D view 30 % of the drops are shown, larger; the render has all of them.
- Motion blur (Render settings) makes streaks of the drops: worth a hint. Without it they are dots, as on a photo with a very
  short shutter.
- Plants are not kept off the rocks: a plant layer beside the river may put a tuft on a stone.
