<a id="outdoor-terrain"></a>
### Surroundings maker, Outdoor: the ground round the machine

<img src="img/maker_terrain.png" alt="The Surroundings maker's Outdoor tab: the steps on the left – Ground area, Shape, Ground, View – and the test crane on its level pad on the new ground">

The **Outdoor** tab of the **Surroundings maker** (Fresing > **Surroundings maker…**) makes a piece of land round the
machine: hills and hollows you shape with brushes, eight ground kinds you paint, and a map of it. The machine always
stands level on a flat **pad** in the middle.

1. **Ground area** – pick a **Size**: **Small** (120 x 120 m), **Medium** (250 x 250 m) or **Large** (500 x 500 m),
   then press **Make terrain**. The title then says how large it is and how far apart its points are, for example
   "256 x 256 m · 0.5 m". **More** lets you type the width and depth and pick the **Detail** – 0.25, 0.5, 1 or 2 m
   between points; finer shows smaller shapes but needs more memory, and a very large ground only gets a warning,
   never a refusal. Make terrain switches the background's own floor off (the terrain is the floor now) and turns a
   studio background into the open sky; the line under the view says so, and names the light look that changed (for
   example "the light look is Outdoor sun now, not Dark studio"). **Grow…** adds ground on every side (what you made
   stays where it is); **Remove** takes the terrain away and puts the floor and the studio background back – unless you
   picked another background since (Ctrl+Z brings the terrain back).
2. **Shape** – see [the brushes](#terrain-brushes).
3. **Ground** – see [the ground kinds](#terrain-paint).
4. **View** – **3D**, **Map** (see [the map](#terrain-map)) or **Camera** (through the scene's camera, as the picture will show it).
   The painted ground kinds show in the plain (solid) 3D view too, each in its swatch's colour.

**The pad.** When the terrain is made, a flat concrete pad is laid under every machine, reaching **Pad margin**
(2 m) beyond it and blending back into your own ground over **Pad slope** (6 m) – both in **More**. Brushes never
tilt the machine: next to the pad your ground blends into it. What the workshop makes itself never gets one. The
line above **Fit the pad to the machine** says what is true: "No level pad yet", "The machine stands on its level pad"
or "The machine has moved off its pad" – then press **Fit the pad to the machine**.

**Start with the place** ([more](#surroundings-first)). You can make the ground before there is a machine: **Fresing** > **Surroundings maker…**
works in an empty project. The ground then has no pad ("No level pad yet – the first machine you import gets one").
Shape it, paint it, render it (Make > **Picture** frames the ground). The first machine you import gets its level pad
by itself, cut into whatever hill stands there, and the import's message says so; one **Ctrl+Z** takes the machine and
the pad away together. A pad you already have is left alone – the message tells you to **Fit the pad** when the machine
is not on it.

**Small projects.** The project keeps only what you did – the heights you made and the paint, about 1.5 MB for a
250 m ground – and makes the ground's shape again when the project opens (about half a second). A project with a
250 m terrain grows by about 3 MB, not 60 MB.

Until the backgrounds learn to leave room for it (a later update), the flat ground of a background such as **Sky**
can show through where you lowered the terrain below the machine's floor.

<a id="terrain-brushes"></a>
#### Shaping the ground: the brushes

Pick a brush in **2 Shape** and drag over the ground in the window's view; each drag is one step for Ctrl+Z.

- **Raise** and **Lower** lift or sink the ground under the brush; **Smooth** evens out bumps; **Flatten** makes it
  level at the height where you first press (in **More**: **Typed height** flattens to a height you type).
  **More** adds **Roughen** (small random bumps) and **Reset** (back to the machine's floor level).
- **Size** is the brush's radius, **Strength** how much each touch changes. **More**: **Hardness** (0 = soft, fading to
  its edge; 1 = full strength to its edge), **Spacing** and **Pen pressure** (a drawing pen pressing harder works
  harder).
- While you drag: hold **Ctrl** to do the opposite (Lower while Raise is picked), **Shift** to smooth; **[** and
  **]** make the brush smaller or larger; the mouse wheel zooms the view. **Esc** or a right-click ends the brush.
- **Hills…** covers the whole ground with soft hills: their height, how far apart they are, a seed for another
  pattern, and how much room is kept flat round the machine.

The same drag always gives the same ground – on any PC.

<a id="terrain-paint"></a>
#### Painting the ground kinds

**3 Ground** shows eight swatches: **Grass**, **Gravel**, **Sand**, **Asphalt**, **Concrete**, **Rock**, **Mud** and
**Snow**. Click one and drag over the ground to paint it; **Erase** takes paint off again (back to the first kind,
grass). The paint's edge is a little ragged so it does not look stamped (**Ragged edge** in More). In **More** you can
change what a swatch is (its **Kind**), or give it a [photo ground](#terrain-photo). More realistic edges where two
grounds meet follow in a later update. Rain and snow from [Weather](#weather) show on the terrain too.

<a id="terrain-photo"></a>
#### Photo grounds

A swatch can show a real photo texture instead of the app's own look: a ground from **Poly Haven** or **ambientCG**,
or a texture folder of your own or your company's.

1. In **3 Ground**, click the swatch (for example **Grass**) and switch the window to **More**.
2. Under "Grass is …" the row **Look: the app's · Pick…** shows. Click **Pick…**: the Assets window opens on
   **Materials** and says "For Grass (ground)".
3. Click a texture's name to see it large, then **Use for Grass (ground)** (or click the name twice). A texture with
   the download mark "⤓" is downloaded first and then used for the same swatch.

The ground painted with that swatch now shows the photo at its real size (a Poly Haven ground is 2–4 m across), with
no seam where the terrain's pieces meet and no grid of repeats when seen from far away. The swatch takes the photo's
colour and name. Its **kind stays** – how vehicles grip it, what grows on it and its colour on the map are still
"Grass". When the photo's name says it is something else, a button offers it: **Looks like gravel – make it Gravel**.
It never changes by itself. **App look** gives the swatch its own look and name back. **Ctrl+Z** undoes either.

Only textures can be a ground. The app's own part looks (painted steel, concrete …) are not offered here – the app's
ground looks are the swatches' kinds. A photo ground costs about 1.3 × the render time of the app's own ground looks.
The project keeps its own copy of the pictures, so it opens on another PC, and the check before a project copy or a
web page leaves your PC names it like any other library item.

<a id="terrain-map"></a>
#### The map

**View: Map** turns the window's view to look straight down and lays a map over the ground: each ground kind in its
colour, hill shading, and a height line every 1 m (every 5 m a darker one). The map is only in the window – it never
shows in a picture. **View: 3D** puts the view back as it was.

<img src="img/maker_terrain_map.png" alt="View: Map – the ground from straight above in green, a patch painted with gravel beside the crane, and the crane's pad">


<a id="terrain-plants"></a>
#### Trees, bushes, rocks and grass

The ground can carry **plant layers**: broadleaf trees, conifers, bushes, boulders, stones and grass, up to eight
layers. A new layer is empty – you paint where it grows, and the plants stand where you painted: each kind keeps its own
spacing, grows only on the ground kinds it likes (trees on grass, not on concrete; stones on gravel) and not on steep
slopes, and nothing grows on the machine's pad. Painting again moves only the plants under the brush; the others stay
exactly where they were, also after saving and opening the project.

The view stays quick with many trees: plants are worked out only where the camera looks (and a ring round it, for
their shadows), far trees are drawn as simple shapes in the 3D view, and grass is made only near the camera – it thins
out from about 15 m and is gone beyond about 45 m, so a far meadow is the ground's own grass colour. A picture always
renders the full plants. A plant layer may also scatter one of your own props from the asset picker; the travel check
lists it like any other picked item.

The plants' buttons in the **Outdoor** tab come in a later update; the test tour's stop "Trees, bushes, rocks and grass"
shows a painted example. The shapes are simple for now – more realistic trees follow.
