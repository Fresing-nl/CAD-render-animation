# How worn and how dirty – for whoever draws a look (task 0921a)

For 0825c gear · 0860c fittings · 0860d things · 0918 Close-up · 0885b vehicles, and 0921b, which connects them all.
**In one line: draw a clean, brand-new thing; put wear only where one of the numbers below says how much. At 0 nothing of it may be left.**
Status: the names and numbers below are fixed. The code comes with 0921a; draw your look clean now, wire it when 0921a is on `main`.

## The six numbers (what the owner's sliders are), 0 … 1 each

| Number | Is | Not for |
| --- | --- | --- |
| `paint` | paint worn off: chipped edges, scratches, slide marks, edges rubbed bright | what has no coat and no edges that run |
| `rust` | patches, and streaks below them | wood, rubber, cloth, plastic, glass, chrome, aluminium, stainless |
| `fade` | paint gone chalky and dull, rubber gone grey | glass, bare metal |
| `dirt` | mud and road dirt, from the ground up | |
| `dust` | on what looks up | |
| `grease` | dark film | cloth that is never near a rope |

## The ten a material reads, and how they hang on the six

A thing's **role** (`core/condition.py` `ROLES`: SHACKLE → GEAR, a cab → BODY …) says how much of each it gets at *Old and rusty*
(sliders at 80 %). *Used* is exactly the old "Slightly worn", *Old and rusty* the old "Worn out"; from 80 to 100 % it grows on to
three times the role's share (at most 0.95), so mud can cover a shackle. What a role has none of stays 0.

| Slider | gives | at the slider's value for "Used" |
| --- | --- | --- |
| `paint` | `edge` chips · `scrape` scratches · `slide` marks along it · `polish` rubbed bright | 0.42 → 0.42 · 0.42 · 0.45 · 0.85 |
| `rust` | `rust` patches · `streak` running down | 0.32 → 0.32 · 0.28 |
| `fade` · `dirt` · `dust` · `grease` | the one of that name | 0.32 · 0.60 · 0.50 · 0.55 |

## How a look reads them: never by yourself, always through one node

- **A look of the app's library** (`materials.ensure_material`, it carries `fr_material`): nothing to do. Its material gets the node
  "FR condition" by itself as soon as a worn thing uses it: `condition.ensure(mat)`. It looks exactly as before on a thing that is new.
- **A material of your own nodes** (Close-up looks): `amounts = condition.numbers(b)` (`b` = `materials._Nodes(node_tree)`) → a dict
  of ten sockets by the names above, 0 … 1. Multiply your own chips, rust, dust masks by them. *You* know where (edges, where a chain
  rubs), *they* say how much. Black rubber, wood: just leave out `rust` and `streak`.

`numbers` also follows the scene's sliders and its tick "Show wear and dirt". So **never read `fr_used…` with an Attribute node of
your own**, and never with the kind **Object**: on a shared Close-up form that gives 0. It must be **Instancer** (tried 26 Dec in
Cycles and EEVEE: each copy gets the numbers of the thing that shows it; on an ordinary object the two are the same).

## How a thing gets them

- **You write nothing on the shared mesh or on the object that holds it.** The numbers are on the *drawn* thing, the one in the scene.
- Parts of a model, a crane, its rope, and the gear of a load get theirs from 0921a. Things, fittings, props and vehicles from 0921b:
  one line where the object is made, `condition.dress(scene, [ob], role="THING")`.
- **One object = one role.** An object of many looks takes "THING"; each of its materials leaves out what it cannot have.
- What it begins with (library things: *Nearly new*) and who wins (the thing · its group · the scene) is decided there, not in a look.

## Check yours

1. The thing without any number: no chip, no rust, no scratch, no dust, no stain. Clean paint, bright zinc, black rubber.
2. Pictures for the owner: `NEW`, `SLIGHT` (Used), `WORN` (Old and rusty). `condition.set_choice(scene, ob, "SLIGHT")`.
3. Differences between two alike: *Object Info → Random* for the pattern (where); how much differs is the slider "Differences".
