# Own lifting gear – the core's calls (task 0605, for 0606 and 0607)

Plain Python + NumPy, no Blender: `fresing_render/core/lifting_own.py` (import as `LO`), with additions in
`core/lifting_library.py` (`LL`) and `core/lifting_gear.py` (`LG`). Units: coordinates **m**, WLL and masses **t**
(as the library file), angles **degrees**. Every refusal is an `LO.OwnError` (a `ValueError`) with plain words.
The code is on the task's branch until 0605 merges; the names below are final.

## 1. What the finder reads – `LO.Part`

```python
LO.Part(name, M=4x4 part->world, axes=(n,7), lo=None, hi=None, points=(p,3), triangles=(t,3),
        axis_faces=(f,3), material="", uid="")
```

| Field | From Blender (0606) | From the importer's cache |
| --- | --- | --- |
| `name` | the part's name | `tree.json` node `name` |
| `M` | `logic.world(ob)` (or the place relative to the item's root) | parents' matrices multiplied |
| `axes` | `ob.data["fr_axes"]` reshaped (-1, 7): origin, direction, radius, part frame | `meshes[mid]["axes"]` |
| `axis_faces` | `ob.data["fr_axis_faces"]` reshaped (-1, 3): first triangle, count, axis index | `meshes[mid]["axis_faces"]` |
| `points`, `triangles` | the mesh's points / triangles (`foreach_get`), part frame | `meshes.npz` `p<mid>`, `t<mid>` |
| `material` | the STEP material name, "" = steel | node `material` |

- `LO.parts_from_cache(folder) -> [Part]` and `LO.model_name(folder) -> str` read a cache folder written by
  `importer/step_reader.read_step` (the "Pick a STEP file" way – no project objects needed).
- Hand the same NumPy arrays to every copy of one mesh (do not copy them per object): a mesh placed several times is
  then measured once.
- **Only the item's own parts are handed over** – the finder never looks at anything else.
- A part **without a mesh** (`points=None`) is read from its axes alone, as the study's prototype did: less sure, a
  named part only, the hole's Ø not known. Hand its box over (`lo`, `hi`, world): without mesh AND box nothing of it
  is ticked (`part.boxed` False – a grey row when it is named like a lift point).
- **A model drawn Y up:** `LO.guess_up(parts) -> ("Z" | "Y", Proposal)` (the reading with more ticked points; Z when
  equal), then `LO.make(parts, up=(0, 1, 0))`. The item's points, `cog`, `lo`, `hi` **stay in the model's own
  coordinates** (so they can be drawn on the model), and the item remembers `item.up`; the checks read heights along
  it and the item's file and `merged_mesh(..., up=item.up)` always stand **z up**. `item.upright(p)` = a point with
  z up.

**What the finder leaves unticked as a grey row** (`left_out`, `where` already "top" / "bottom", its `why` says it and
ends "Tick it if a shackle goes here") – each was a wrong ticked point the independent tester found:
a **blind hole** (the part's own surface crosses the hole's middle within its length + 0.75 x its radius at both ends);
a hole **another part closes** or in which another part's round bar **sits** (a bolt, a hinge pin – unless that part
is named like a shackle: `LO.SHACKLE_WORDS`); the **bore of a sleeve or bush** (the part's own round outside within
1.75 x the hole's radius all round it); a hole **longer than 1.5 x its Ø**. A **bow of a much thinner bar** than the
item's thickest bow (a carrying handle) stays in `top`, not ticked.

## 2. One call for the window – `LO.make`

```python
item = LO.make(parts, name=LO.model_name(folder), made_from="<file name>", up=None, density=None) -> LO.OwnItem
```

Mass and centre of gravity from the model, the points proposed and named, the kind and the positions. **WLLs are
empty.** The pieces, when the window wants them apart:

| Call | Gives |
| --- | --- |
| `LO.mass_cog(parts, density=None)` | `(mass kg, cog world m, [names of parts that are not closed solids])` |
| `LO.propose(parts, cog=None, up=None)` | `LO.Proposal(top, bottom, left_out, positions, lo, hi)` |
| `LO.guess_kind(top, bottom, up=None)` | `"SPREADER" \| "FRAME" \| "YOKE" \| "TOOL"` |
| `LO.pick_top(top, cog)`, `LO.name_points(top, bottom, left_out)`, `LO.propose_positions(bottom, top, cog)` | what `propose` runs at its end – call them again after the user changed the points |
| `LO.picked(p, "top" \| "bottom", part="", bore=None, plate=None, axis=None)` | a `Point` the user clicked (0546's hole picker gives the middle, Ø and plate) |
| `LO.hang(top, cog, up=None)` | `(tilt °, offset m)` of the empty item on its ticked top points |

### `LO.Point`

`p` (x, y, z) · `where` "top" / "bottom" / "" (a grey row not placed) · `part` (the part's name) · `why` (the row's
grey words: "a round hole Ø80 mm with a level axis in a 50 mm plate and its name") · **`sure`** = ticked · `kind`
"hole" | "hook" | "bow" | "named" | "pattern" | "picked" · `wll` (t, the point's own; None = the item's) · `bore`,
`plate` (m: the hole's real Ø and the plate at it; None = not known – hooks, bows, mesh-less parts) · `axis` · `count`
(a pattern row stands for this many holes) · `row` · `spare` (a yoke's other top hole) · `name` / `.label` ("PADEYE
TOP", "Top 2", "A").

`Proposal.left_out` = the grey rows ("one click to add": set `where`, `sure = True`, move it to `top` / `bottom`).
A `kind == "pattern"` row is a bolted joint and is never offered as a lift point.

### `LO.OwnItem`

`name` · `kind` (a key of `LO.KINDS`; `LO.set_kind(item, kind)`) · `top`, `bottom`, `left_out` (lists of `Point`) ·
`wll` (t, typed) · `positions` (list of `LO.Position(name, bottom=[indexes into item.bottom], wll=None,
top_sling_angle_max=None)`) · `position` (the one in use) · `top_sling_angle_max` · `mass_model`, `mass_plate` (t;
the plate's wins) · `cog`, `lo`, `hi` · `open_parts` · `made_from` · `revision` · `source` · `up` (which way is up
in the points' coordinates, (0, 0, 1) unless the model was read with `up=`).

Helpers: `item.mass`, `item.mass_from` ("model" | "plate"), `item.ticked("top" | "bottom")`,
`item.position_points(i=None)`, `item.position_wll(i=None)`, `item.lowest_wll()`, `item.angle_limit(i=None)`,
`item.upright(p)`, `item.box_upright()`.

`LO.KINDS[kind] = (library kind, rigging.tool, words)`: SPREADER → `spreader_beam`, FRAME → `lifting_frame`,
YOKE → `lifting_tool` + `tool: "yoke"`, TOOL → `lifting_tool` + `tool: "special"`.

`LO.node_summary(item)` = what the node maker shows: `title`, `kind`, `ins` (top labels), `outs` (bottom labels of
the position in use), `wll`, `mass`, `mass_from`, `positions` [(name, wll)].

## 3. Checks – plain words, a level each

`LO.Check(level, words, id)`; `level` is `LO.RED` (refuses Use once / Save), `LO.AMBER` (said, allowed) or `LO.NOTE`
(grey). `LO.refuses(checks) -> bool`. No sentence holds the word "safe".

**While the item is made – `LO.checks(item)`**

| id | level | when |
| --- | --- | --- |
| `no_name` | red | no name |
| `no_wll` | red | no positions and no WLL typed |
| `no_position_wll` | red | a position without a WLL (and the item has none) |
| `bad_wll` | red | a WLL of 0 or less, or not a number (item, position, a ticked or a spare point) |
| `empty_position`, `no_position` | red | a position without a ticked point; the position in use does not exist |
| `no_top`, `no_bottom` | red | nothing ticked there |
| `bottom_above_top` | red | a bottom point not below the top points |
| `bad_angle` | red | a sling angle limit outside 0 … 90° |
| `bad_mass`, `no_mass` | red | the plate's mass 0 or less; no mass at all |
| `not_in_position` | amber | a ticked bottom point that is in no position (it is left out of the file) |
| `tilt` | amber | one top point: empty, it hangs more than 2° tilted |
| `cog_off` | amber | several top points: the CoG more than 100 mm off their middle |
| `point_wll` | amber | a point's own WLL below its share of the item's |
| `mass_half` | amber | own mass above half the WLL |
| `open_parts` | amber | a part is not a closed solid and no plate mass is typed |
| `mass_model`, `mass_plate`, `no_angle` | note | where the mass comes from; no sling angle limit typed |

**In a plan – `LO.use_checks(item, position=None, top_angles=None, load=None, shares=None)`** (0607): `top_angles`
= each top sling's angle to the plumb (°; a list or an array, what is not a number is left out), `load` = what hangs
from the item (t), `shares` = what each bottom point in use carries (t, in their order; left out: the load evenly).

| id | level | words (example) |
| --- | --- | --- |
| `no_position` | red | "'LB-6' has no position 4: pick one of its 3." |
| `no_wll` | red | "'LB-6' has no WLL in position '3 m': type it from the item's plate." |
| `over_wll` | red | "12 t hangs from 'LB-6': over its WLL in position '4 m' (10 t)." |
| `over_point_wll` | red | "4.5 t hangs from 'LUG 1' of 'LB-1': over that point's own WLL (4 t)." |
| `sling_angle` | red | "The top slings stand 52° from the plumb: 'LB-6' allows at most 45° from the plumb (45° from the level) in position '4 m'. Use longer top slings." |

**A shackle in a hole – `LO.shackle_fit(bore, plate, pin, jaw=None, where="")`** (all m; `bore` / `plate` None =
nothing is checked): `pin_fit` "The Ø70 mm shackle pin does not fit the Ø64 mm hole of 'A'.", `jaw_fit` "The
shackle's 38 mm opening does not go over the 40 mm plate of 'A'."

**The sling angle limit** is kept as **the largest angle of a top sling to the plumb**; `LO.from_level(a)` turns a
plate's "from the level" number into it (and back), `LO.angle_words(beta)` writes both. One position and no limit =
today's simple item.

## 4. The item as a library file – format 1.1, only additions

```python
data = LO.item_data(item, refuse=True)        # OwnError with the red checks' words when it may not be saved
                                              # (and never data the library itself would refuse)
LL.write_item(data, library_folder)           # as every lifting item; the file says "format_version": "1.1"
item = LO.read(item_or_data)                  # a 1.0 or 1.1 spreader / frame / tool back as an OwnItem (Edit…)
```

The item's own frame: under the middle of its ticked top points, halfway up (`LO.origin(item)`, in the model's
coordinates), z up. Every position's row holds the WLL that counts for it (its own, else the item's).

What 1.1 adds (all optional; `LL.own_1_1(data)` says whether a file holds any; `LL.OWN_KINDS`, `LL.OWN_RIGGING`):

| Where | Field | Meaning |
| --- | --- | --- |
| top level | `mass_from` | "model" or "plate" |
| top level | `revision` | 1, 2 … – raise it at every save over an existing item |
| `rigging` | `tool` | "yoke" or "special" (kind `lifting_tool`) |
| `rigging` | `top_spare` | top holes not in use, [[x, y, z] …] |
| `rigging` | `top_names`, `bottom_names` | one name per point |
| `rigging` | `top_wll`, `bottom_wll`, `top_spare_wll` | per point, the file's mass unit; null = the item's |
| `rigging` | `top_bore`, `bottom_bore`, `top_spare_bore`, `…_plate` | per point, **mm**; null = not known |
| `rigging` | `positions` | [{`name`, `bottom` [[x, y, z] …], `wll`, `top_sling_angle_max`, `bottom_wll`, `bottom_bore`, `bottom_plate`, `bottom_names`}] |
| `rigging` | `position` | the position in use (0 = the first); `rigging.bottom` repeats its points |
| `rigging` | `top_sling_angle_max` | degrees to the plumb |

**An app without these** reads the item as a 1.0 one: `wll` = the lowest of its positions, `rigging.top` = the top
points in use, `rigging.bottom` = the position in use, `height`, `cog`, `mass`. A yoke / special tool is kind
`lifting_tool`: an older app lists it but does not offer it as a spreader.

**Reading for the rigging (0607) – `LG.gear_of(item) -> LG.Gear`** now also takes a `lifting_tool` that has
`rigging.tool` (`LG.is_own_tool(data)`), and fills, for every spreader / frame / tool: `g.tool`, `g.top_spare`,
`g.top_wll` / `g.bottom_wll` (kg or None per point), `g.top_bore` / `g.bottom_bore` / `g.top_plate` / `g.bottom_plate`
(m or None per point), `g.positions` (`LG.OwnPosition(name, bottom, wll kg, top_sling_angle_max, bottom_wll,
bottom_bore, bottom_plate)`), `g.position`, `g.top_sling_angle_max`. All empty for a 1.0 item.
`LG.own_limits(g, position=None) -> (WLL kg or None, angle limit ° or None)` for a position ((None, None) for a
position the item does not have).
`LG.KINDS` is unchanged, so today's lists (`LG.is_rigging`) do not show a lifting tool until 0607 asks for it.

## 5. "Use once" – the copy a project keeps (plain data; 0606 stores it)

```python
copy = LO.project_copy(data, library_path="")   # {"format": "fresing-own-gear", "version": 1, "ref": "project:<name>",
                                                #  "item": <the whole file data>, "hash", "revision", "from"}
data = LO.read_copy(copy_or_json_text)          # checked; OwnError in plain words
LO.project_ref(name) / LO.is_project_ref(ref)   # "project:<name>" – a load's spreader or a set node's ref
LO.numbers_hash(data)                           # the numbers that matter in a plan (all names left out)
LO.newer_in_library(copy, library_data)         # "A newer <name> is in your library – Use the new one" or None
mesh = LO.merged_mesh(parts, origin_world=LO.origin(item), up=item.up)
# {"points": float32 (n,3) in the item's frame, "triangles": int32 (m,3), "part": int32 per triangle, "names": [...]}
```

`json.dumps(copy)` is what goes into the project (a string property; the mesh as a mesh datablock or arrays beside
it). A project never changes by itself: `newer_in_library` only gives the sentence for the card. **New saved fields
are 0606's** – this task stores nothing in a project (no `fields.json` change).

## 6. Test models

`tools/make_test_gear.py` → `tests/data/test_gear_<name>.step` (byte copies in `fresing_render/data/`):
`hframe`, `yoke`, `beam` (the study's three, tidy names) and `welded` ("Part1", holes in plates, no own lug parts),
`adjust` (one part, six hole positions), `hollow` (a tube drawn solid, German names, bolt flanges), `oddhooks` (a bow
and hooks named in none of the listed words). `make_test_gear.truth(name)` = where the points really are (mm).
