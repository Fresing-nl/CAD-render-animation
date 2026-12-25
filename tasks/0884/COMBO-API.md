# Trailers in the app (0884c): what other tasks read and call

Everything is in `fresing_render/blender/vehicle_combos.py` (`VC`) unless said otherwise; the sums are 0846e's `core/drive_trailer.py`, `drive_back.py`.

## A pair

`scene.fresing.combos`, one `FRCombo` per puller + trailer: `puller`, `trailer` (top objects), `on` (coupled now), `steers` (`OWN` as built, `STIFF`, `LED` by the
king pin, `HAND`), `data` (JSON, see `core/vehicle_combos.read`). A second trailer's puller is the first trailer.

| Call | What it does |
| --- | --- |
| `couple(scene, a, b)` | makes both vehicles ready (`ready` = on their wheels), checks (`why_not` → words), puts `b` behind `a`, legs up, hoses on → the pair |
| `uncouple(scene, c)` | lets go: it stands where it is, on its legs |
| `chain(scene, ob, on)` | the pairs behind `ob`, front to back; `lead_of(scene, ob)` = what pulls the whole |
| `fetch(scene, ob, trailer)` | a path that backs under it and couples → (drive item, pair) |
| `back_in(scene, ob, dock=(x, y, way out) / way=[…])` | the path backwards → (item, words); `RuntimeError` in words, nothing changed then |
| `at_end(scene, item, what, trailer)` | what a path does where it ends: "" / `PUT` / `PICK` |
| `set_hand(scene, item, c, rows)` | the rear steered by hand: rows of seconds, degrees, sideways degrees |
| `combo_room.make(scene, item)` | the strip of room; `said(ob)` = its words, `old(scene, item)` = made before the last change |

## A vehicle of your own

Its rig's text (RIG-API) says what it is, all optional:
- `"coupling"` / `"hitch"`: `{"kind": "FIFTH_WHEEL" | "TOW_BALL" | "EYE", "at": [x, y, z], "part": …}`, vehicle coordinates, metres; a hitch without a kind is a
  king pin (fifth wheel). What fits what and the heights allowed: `core/vehicle_combos.meets`.
- `"turns_about": x`: where along the body it turns when it is pulled and every line steers (a semi: the king pin).
- `"dolly": {"at": […], "parts": […], "axles": [0], "most": rad}`: the drawbar with the axles it carries turns about an upright line; a joint `dolly`.
- `"legs": {"at": […], "way": [x, y, z], "now": 0 … 1, "parts": […]}`: the landing legs, a slide joint `legs` along `way` (metres; `now` 1 = drawn up in the model).
The app's own vehicles (0836b) carry it by themselves; for an imported model the user clicks it under **Where it hangs** (`set_hang`).

## Hooks in `drive.py` this task added

`drive.MOVES` (fn(scene) → names of objects that move with a drive and are no ground), `drive.CLEARED` (fn(scene): after Stop put everything back), `drive.GONE`
(fn(scene, item): before a drive is taken out), `drive.BAKED` (fn(k): every drive of the running Build has its keys).

## Several paths, several trucks

What is coupled when is asked of the **film's time**, never of which path began first: `coupled_at(scene, item, end=False)`, `end_on(scene)`, and
`stretches(scene, item)` = one path cut where a trailer is coupled or let go → [(first picture, last, pairs, `Behind` or None)]. Build works the trailers out in
`bake_trains`, after every drive has its keys.

## What to know

- Never hold a rig or a pair (a row of a list) across a call that makes one: `ready` moves the list in memory. Keep its `.top` (an object) or its name.

- A trailer has no parent and no constraint: Build keys it, a depsgraph handler puts it behind a truck moved by hand. So whatever stands ON a trailer has to be its
  child (a load: 0885); a vehicle that is made into moving parts keeps what the user put on it.
- A vehicle copied with Shift+D alone has no wheels of its own: coupling it is refused in words.
- `core/vehicle_combos.rear(q, angle, crab)`: a trailer on which every line steers turns about its king pin when its rear is steered by hand.
- An app vehicle's mesh is empty (it is drawn): ask `vehicles.solid(ob)` for its shapes, `VC.corners` for its size; never `bound_box`.
