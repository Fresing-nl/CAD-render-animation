# The small things outside a workshop – what others call (task 0860c)

For 0860e (the generator's rules), 0626a (jib cranes) and whoever makes the page's ticks. State 24 Dec 2026: no button yet,
nothing shows in the app until something calls `put`. Files: `fresing_render/core/workshop_wall_fittings.py` (no Blender),
`fresing_render/blender/maker_looks_small.py` (colours, lamps), pictures `tasks/0860/small_sheet.py`.

## Switch it on

```python
from ..core import workshop_wall_fittings as S
rooms = S.put(ws, "some")                       # every building; or rooms=["r1"] = the building that holds r1
S.put(ws, off=("floods", "bin"))                # the ticks taken out (S.KINDS: id -> words, in page order)
S.put(ws, sign={"text": "HALL 7"})              # the board's name; {} = the invented one
S.put(ws, lamps="on")                           # "dusk" (standard: on from dusk), "on", "off"
MW.rebuild(scene, ws, set().union(*(W.changes(ws, room=r) for r in rooms)), names_before)
```

- What is not named stays as it was. The choice lies in `Room.more["small"]` of every room of the building; the biggest
  room's counts. No key = none: older workshops and generator version 1 build as before.
- `"none"` · `"some"` · `"many"`. The Simplified level has none of it.
- A brand kit's logo: `ratio = maker_looks_small.sign_picture(brand.logo_path(folder, kit))`, then
  `S.put(ws, sign={"logo": ratio})`. One picture per project, packed into it.
- **0860e:** call `put` in a NEW generator version, never in version 1 (its rules are frozen).

## What it keeps clear of

Doors with their ways (1.5 m people, 2 m double, 6 m goods), leaves and gear on the outside, windows, 0820a's canopies, docks
and steps, gutters and downpipes as built, the plinth's drip, roof lights, solar panels, ridges, other roofs and buildings. A thing without a free
place is left out, never squeezed in.

**A jib crane (0626a):** `workshop_wall_fittings.KEEP_OUT.append(fn)` with `fn(T) -> [(outline [(x, y), …], z0, z1)]`: convex pieces
of its slew at absolute heights. Nothing small is put there. Tested with a made-up zone; no jib was on `main` to try.

## How it is built

- One part per building, `"small <biggest room's id>"`, one mesh. Not a shared mesh per copy: a new or removed object costs
  ~1.5 s at 25,000 parts and these follow every door that is dragged; a rewritten mesh does not.
- `layout(T, key).items` = every thing with its kind and the boxes it takes. A new kind: a function in `STEPS` that asks
  `B.spot(F, boxes, near, half)` for a place and hands `B.take(kind, F, boxes, draw)` its drawing, + a line in `KINDS` and
  `LESS`. `tests/test_workshop_wall_fittings.py` then checks its real triangles in 210 halls.
- Lamps: one carrier object per building (`fr_ws_small`), 72 lamps at most, functions `work` and `deck` of task 0836a.
- Limit 15,000 triangles per building, lamps' own shapes counted (34 each); past it every second one of a kind goes (`LESS`).

## Not done

- A sign with a picture on the 3D web page is not checked (painted boards and letters are plain colours and shapes).
- No jib, no button, no guide section, no tour stop: they come with the page (0860e).

## Close-up (round 2)

- `core/workshop_small_close.shape(T, B, item)` → `kit.Part`s, one per material, in the building's coordinates; `triangles(parts)`;
  limits in `MOST` / `SIZE`. Needs Blender's `mathutils`.
- In the app, the fitting source in maker_looks_small_close supplies one form per selected item to 0918. Its
  temporary modifiers cut the corresponding faces out of the building and the ordinary lamp housing together.
  A failed form leaves both alone. Shell omits the fittings. The real lights and their switches stay in place.
- Wear comes from 0921a through condition.workshop_numbers on the fitting object's instance. Brand new is zero.
  The six channels pass through the strengths of the approved Used plates.
- Only the standalone picture tool small_close_sheet.py uses show and hide with spare meshes.
- The real meshes are never changed: `show` puts spare meshes on the two objects and keeps the real ones' names in
  `fr_ws_close_was`. **Never save a project or push an undo step between `show` and `hide`.**
- A thing's room is the same at every level; only sealant, glands, a pipe's foot and a cable end stand out of it (up to 27 mm,
  `OUT` in the test).
