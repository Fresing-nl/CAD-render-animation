# Close-up forms – how to hand yours in (task 0918)

For whoever draws one: 0818c trees · 0825c gear · 0860c fittings, steel, racks · 0860d what lies in a workshop · 0885b vehicles.
**You draw a form and say what it is made from. You never decide when it shows, never make it while modelling, never add an
object to the scene.** The code: `core/close_up.py` (the rule), `blender/close_up.py` (making, showing, taking out). It works
on branch `claude/loving-feynman-r6oiq5` (tried in Cycles and EEVEE) and comes with 0918. **Draw now; to try yours, merge that
branch into yours; queue for the train after 0918 is on `main`.**

## What happens to it

- **When:** while a picture or film is prepared (Render image, Render this view, the queue, the instructions, the server; Quick look). A
  thing shows Close-up when, somewhere in the shot, one point of the picture covers ≤ 2 mm of it **and** it is ≥ 100 points long.
  1,920 points wide, 40° lens: about 5 m; a 10 cm shackle about 2 m; 4K twice as far. The whole shot shows the same level.
- **How:** your mesh sits in an object no scene holds. The drawn thing gets one more modifier that, in renders only, leaves out its
  Normal shape and puts your mesh there as an instance. All with the same recipe and materials share one mesh. After the picture,
  before a save and before an undo everything is taken out again, also the materials your function made.
- **By hand** (Automatic · Close-up · Normal · Light) and the project's "Nothing better than" are 0918's; nothing to do.
- A thing with a modifier or a colour of the user's own on it, with the X-ray look or a Fade step, or whose mesh was edited since
  you marked it, stays Normal, or he would lose it. So **`mark` when the mesh is finished**: it keeps a print of the points; way B
  compares by itself (`close_up.same_print(print_of(ob.data), …)`, see `blender/close_props.py`).

## What you give

```python
from .close_up import Source                    # in your own module of blender/

def make(recipe, have):                         # → a Blender mesh with its materials on it
    ...                                         # have: the drawn thing's materials (its colours!)

CLOSE_UP = (Source("wall_box", make),)          # this line at the start of a line: found by name, no list to edit
```

- **`recipe`:** the dict that makes the form, plain numbers and texts only. **Equal recipes share one mesh – so round what comes
  from a drag** (`round(x, 3)`), and leave out what only says where it stands.
- **The mesh's frame is the drawn thing's frame** (metres, same size, same place, same moving parts). Give `M` if not.
- **Raise when you cannot make it** (or return None): the picture then shows Normal and the log says why.
- Materials: `bpy.data.materials.new(…)` inside `make`; they go again with the form. Colours come from `have` when the user
  can choose them. For "no two alike": *Object Info → Random* in the material differs per copy, though the mesh is shared.
- Smooth or own normals, UVs, attributes: anything a mesh can hold. No modifiers, no children, no lights.

### Say which drawn thing it belongs to – one of two ways

**A. Write it on the mesh you draw** (your shapes are written as meshes):

```python
from . import close_up
close_up.mark(me, "wall_box", {"w": 0.4, "h": 0.6, "rows": 2})                     # the whole mesh is one thing
```

One mesh holding many things (0860c's building): a FACE attribute `fr_piece` (INT, `close_up.PIECE`), 1, 2, 3 … per thing, 0 =
stays as it is; then one `mark` per thing. Only the faces of the things near the camera are left out:

```python
close_up.mark(me, "sprinkler", {"d": 0.02}, M=frame, piece=7)                      # frame: 4 x 4, the form's place in the mesh
close_up.mark(me, "socket", {"kind": "CEE16"}, M=frame2, piece=8, slots=[3, 5])    # make gets materials 3 and 5 as `have`
```

`box` (its lowest and highest corner in its own frame) is read from the faces when you leave it out. `close_up.unmark(me)` first
when you write a mesh again in place. A rack: put only the **steel** in a piece, the goods stay (they are things of their own).

**B. Work it out from the object** (your objects carry a tag, `ob["fr_thing"]`): nothing on the mesh, old projects get it too:

```python
def things(ob, near):                           # near is None here
    q = json.loads(ob["fr_thing"])["row"]
    return [Thing("thing", {"what": q["what"], …}, box=[lo, hi])]      # [] = has none

CLOSE_UP = (Source("thing", make, tag="fr_thing", things=things, modifiers=("FR rack goods",)),)
```

`modifiers`: your own modifiers' names; they are not the user's, so the thing is exchanged all the same ("FR prop detail" is known).

## Worn or new: never in the form (0921)

At 0 the thing is brand new; how much is the thing's own numbers, `tasks/0921/WEAR-API.md`. They stand on the drawn thing and reach
your form as an **Instancer** attribute (two copies of one form, one new and one worn: tried in Cycles and EEVEE). Until 0921a's
`condition.numbers` is on `main`, `blender/close_looks.py` shows it: `t = _Tree(mat)`, `t.much("edge")`, `t.some("dirt", "grease")`.
**Ready materials there:** `paint` (also forged), `zinc`, `steel`, `rubber`, `paper`; they read a point attribute `fr_wear`, + 1 on an
edge, − 1 in a corner – `core/close_kit.Kit` writes it with its shapes (`rbox`, `turned`, `tube`, `sheet`, `nut`, `screw_thread`,
letters). **A bump node works everything before it out three times: one bump per material**, or it renders ten times longer.
`tools/close_up_pictures.py` makes the pictures of the brief (from 1 and 3 m, grey, beside today's form; `--wear 0.7`).

## Per task

- **0825c / gear (and 0825b's hoists):** nothing in `blender/`. Put `@close_up` over a shape function of `core/` that has `lv` and
  give it a third level: `@close_up` above `@_made_once`, and `if lv == CLOSE: return …` as its first line
  (`gear_hardware.shackle` shows it). `Mesh.look` picks the material (BODY, FITTING, WELD, PLATE, INK); BODY keeps the user's paint.
  The pieces carry what they were asked for through `moved`, `by_look`, `mesh_of`; `join` loses it – so decorate what is
  joined last. Arguments must be plain numbers and texts. A sling (it bends) gets no form this way: keep it at Normal or say if you need it.
- **0818c / trees:** `core/plant_ways.CLOSE["tree"] = fn` – key: the way of growing, one plant's id, or a kind of
  `core/scatter.KINDS`; `fn(numbers, seed) → MeshBuf`, ≤ 600,000 triangles. The same numbers and seed as `grow`, so it must be the
  same tree: same stem, limbs, height. Which points of a layer come near is worked out for you (`blender/close_plants.py`, trees
  from 1.5 × as far). Do **not** add a version to `LODS` (those are kept in the project).
- **0860c / fittings, steel, racks:** way A with pieces, in `CLOSE_UP` of the module that draws them.
- **0860d / things:** way B with `tag="fr_thing"`.
- **0885b / vehicles:** way A or B per part object; a part that turns or steers keeps its own object, so its form moves with it.

## Try it

```python
from fresing_render.blender import close_up
n = close_up.still(bpy.context.scene, (1920, 1080), in_view=True)    # how many things show Close-up; in_view: the 3D view too
close_up.drop()                                                      # all out again
```

Limits: 12 million triangles of different forms in one shot, the largest in the picture first; the rest stays Normal. The budgets per
form are the brief's (Small 40,000 · Middle 120,000 · Large 250,000 · Tree 600,000). Time to make one: aim below 2 s (a picture waits for it).
