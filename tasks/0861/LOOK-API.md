# The look of the live ground, its dust and its cloud (0861c) – for 0874, 0862c, 0869b, 0879

Branch until it is on `main`: `claude/task-0861c-cad-render-oxwfc4` (it holds 0861b). Names below stay; the numbers of the look may still change.

## Dust and cloud: nothing to switch on for a tool

**A part ticked under 4 Motion > Live ground makes them by itself**, in a built animation, wherever it moves soil: `core/soil_air.heard`
compares the ground before and after every picture; puffs start in the squares that changed, as many m³ as moved. No soil moves = nothing.
A track or skid that presses gives a little, a chain or bucket much. So 0874 ticks its digging part and its tracks, and has the cloud.

- **Above the water: dust.** `scene.fresing.soil.dust` (0 … 100 %, 0 = none). Dry sand, clay, gravel; never wet sand or mud. Wind: the scene's.
- **Below the sea's surface: a cloud instead.** `scene.fresing.soil.sight` (m you can see in its thickest place, 0 = none). It is
  a cloud where the puff *starts* lower than `surroundings.waterline(scene)`; so on a beach the same machine gives dust, then cloud.
  Carried by the ocean type's own Current (`floaters._drawn(scene).current`); types without one: it only spreads.
- **Only while the soil's scene has an animation built.** Parts moved by hand: no dust, no cloud.
- The water level a scene uses: `soil_look.water_of(scene)` → (ground water or None, sea or None), world heights. **The sea is flat for this**
  (mean level): the cloud stays 8 cm under it, waves do not stir it.

**More things it flows round** (legs, a hull, piles): the ticked parts that dig are known. Others:

```python
from . import soil_air
def legs(scene, first, n):                      # called when the film is read; first frame, number of pictures
    return [(lo, hi, [M0, M1, …])]              # a box in its own coordinates (m), 4 x 4 world place per picture (None = not there)
soil_air.STAND_IN_WAY.append(legs)              # once, in register(); keep it under ~20 boxes
```

`M` is a turn + a place, no scale. After a change of what the function gives: `soil.changed(scene)`.

**The same everywhere:** puffs come from the film alone (no clock, no dice): jump, queue, second PC = the same. One object, "FR live ground
dust", in the ground's own collection; never touch it. Its material: `soil_air.material(kind)`.

## Wet and dry

- Soil below the sea or the typed ground water (`soil.water_on`, `soil.water`, world height) is wet: dark, shining, soft edge (~12 cm).
- What is dug up from below lies wet on the heap (attribute `fr_damp`, 0 … 1).
- Other materials can ask the same two heights: scene properties `soil_look.WATER`, `soil_look.SEA` (Attribute node, View Layer;
  `soil_look.NONE` = no water).
- Over a terrain the live ground shows the terrain's own look where nothing was dug (its wet strand too) and its soil where it was.

## For who draws on this ground (0869b, 0861d)

- `soil_look.material(kind, dug=False, over=None)`; `soil_look.LOOKS[kind]` = colours and pictures.
- Point attributes the look reads: `fr_soil` (0 as it was … 0.5 pressed … 1 loose), `fr_mark` (along, across a print, m), `fr_tread`
  (which print + how clear), `fr_damp`, `fr_rim` (1 at the bed's outer foot), **`fr_slot`** (1 = the upright wall of a narrow slot: the chain's
  scratches in soil that holds; nobody writes it yet – 0869b's walls should).
- A tile's picture is `soil_draw.ROWS` (2 x N) high: rows 0 … N-1 as 0861b had them, rows N … the marks.
- Crumbs: `soil_bits.py`; one object, taken from the ground's own shape by `core/soil_look.crumbs`.
