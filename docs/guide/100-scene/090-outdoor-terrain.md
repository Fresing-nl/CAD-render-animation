<a id="outdoor-terrain"></a>
### Outdoor: the ground round the machine

<img src="img/maker_terrain.png" alt="The Surroundings maker's Outdoor tab: the steps on the left – Ground area, Shape, Ground, View – and the test crane on its level pad on the new ground">

The **Outdoor** tab of the **Surroundings maker** (Fresing > **Surroundings maker…**) makes a piece of land round the
machine: hills and hollows you shape with brushes, eight ground kinds you paint, and a map of it. The machine always
stands level on a flat **pad** in the middle.

1. **Ground area** – pick a **Size**: **Small** (120 x 120 m), **Medium** (250 x 250 m) or **Large** (500 x 500 m),
   then press **Make terrain**. The title then says how large it is and how far apart its points are, for example
   "256 x 256 m · 0.5 m". Choose **More** and then **Typed** to enter your own width and depth. **More** also shows **Detail**
   (0.25, 0.5, 1 or 2 m between points); finer shows smaller shapes but needs more memory, and a very large ground only gets a warning,
   never a refusal. Make terrain switches the background's own floor off (the terrain is the floor now) and turns a
   studio background into the open sky; the line under the view says so, and names the light look that changed (for
   example "the light look is Outdoor sun now, not Dark studio"). With ground already made the button reads **Make it
   again (replaces it)**. In **More**, **Grow…** adds ground on every side and keeps what you made in place.
   **Remove** takes the terrain away and restores the floor and the studio background if you still use the same
   background. Ctrl+Z brings the terrain back.
2. **Shape** – see [the brushes](#terrain-brushes).
3. **Ground** – see [the ground kinds](#terrain-paint).
4. **View** – **3D**, **Map** (see [the map](#terrain-map)) or **Camera** (through the scene's camera, as the picture will show it).
   The painted ground kinds show in the plain (solid) 3D view too, each in its swatch's colour.

**The pad.** When the terrain is made, a flat concrete pad is laid under every machine, reaching **Pad margin**
(2 m) beyond it and blending back into your own ground over **Pad slope** (6 m) – both in **More**. The pad lies at the
machine's feet: drag the machine up a hill, press **Fit the pad to the machine**, and the pad is made up there. Brushes never
tilt the machine: next to the pad your ground blends into it. What the workshop makes itself never gets one. The
line above **Fit the pad to the machine** says what is true: "No level pad yet", "The machine stands on its level pad"
or "The machine has moved off its pad" (or how far it stands over or under it) – then press **Fit the pad to the
machine**.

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

On a big model the ground itself is written only when the mouse stands still for a moment and when you let go. Until
then your change lies over it as a light see-through skin in the brush's colour (paint: in the ground's own colour), so
the brush keeps up with the mouse. On a small model the ground changes at once.

The same drag always gives the same ground – on any PC.

<a id="terrain-paint"></a>
#### Painting the ground kinds

**3 Ground** shows eight swatches: **Grass**, **Gravel**, **Sand**, **Asphalt**, **Concrete**, **Rock**, **Mud** and
**Snow**. Click one and drag over the ground to paint it; **Erase** takes paint off again (back to the first kind,
grass). The paint's edge is a little ragged so it does not look stamped (**Ragged edge** in More). In **More** you can
change what a swatch is (its **Kind**), or give it a [photo ground](#terrain-photo). Rain and snow from [Weather](#weather) show on the terrain too.

**Where two grounds meet** the picture shows a real border; you do nothing for it. Loose ground fills the low places of the
other: sand lies between the lumps of the mud, mud in the cracks of the rock. Grass ends in tufts, with loose stones between
them. **Asphalt** and **Concrete** keep the edge you painted, but sand, gravel, mud and snow drift a little way over them.
The border wanders a metre or two to either side of what you painted (3.5 m at most); a narrow painted path stays in one piece. What you
painted is not changed: plants, vehicles and the map follow the paint.

<img src="img/ground_edges.jpg" alt="Four borders close up beside the test crane: gravel running into grass, sand blown over asphalt, sand between lumps of mud, and mud in the cracks of rock">

The tufts, stones and lumps near the camera are made when a render starts. The window's view shows the borders without them,
and the plain (solid) view shows them in the grounds' plain colours.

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

The ground takes the material's settings as they are: values, colours, curves, colour ramps, switched-off nodes and
node groups. A ground has one colour, roughness and relief, so anything else (metal, a second shader mixed in) stays
behind; a line in red under the swatch names what could not come along. Changed the material afterwards? Pick it again.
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

**Big woods stay quick by themselves.** On a site wider than 500 m with more than about 60,000 plants, a tree that is only a
few picture points wide far away is no longer drawn one by one: a few stand for many, each a little wider, so the wood
keeps its height, its colours and its speckle up to the horizon – in the 3D view and in pictures. Walk closer and every
tree is back in its own place; while you walk the 3D view follows a few squares of ground at a time. There is nothing to
set, nothing of it is stored in the project, and a smaller site is drawn as before. To see every plant whole in the 3D
view all the same, tick **Full plants in the view**.

**What grows:** three broadleaf trees (oak, birch, alder), two conifers (spruce and Scots pine), three bushes
(hawthorn, dogwood, grey willow) and tufts of grass, each in several shapes. Every leaf sits on a twig, light shines
through the leaves, and each plant has its own shade of green with a dry leaf here and there; grass stands higher in
some patches than in others, with dry blades between. Far from the camera a plant is drawn with fewer, larger leaves –
the same plant, so nothing jumps when the camera moves closer. A project made before this keeps every plant in its place
and gets the new shapes when it is opened.

The test tour's stop "Trees, bushes, rocks and grass"
shows a painted example.

<a id="plants-region"></a>
#### Plants of another part of the world

The layers show the Dutch plants until you pick a **region**. In step **5 Plants and rocks** click **Region** and
choose from the list: each region has a small picture of its plants. Every layer changes at once, the places you painted
stay, and Ctrl+Z takes it back. The first time a region is picked, growing its plants takes a few seconds (the mouse
shows that the app is busy).

**From a place…** does the choosing for you: paste a map link, or type coordinates such as `24.25 N 120.52 E`, and click
**Use its plants**. A port in Taiwan gets palms and mangroves, a town near Utrecht beeches and limes. Nothing is sent over
the internet: the app knows the regions of the earth itself. At sea it takes the nearest land within 300 km.

The regions, from the north to the south:

<img src="img/outdoor_regions_cold.jpg" alt="Six regions round the test crane: northern forest, temperate inland, North Sea coast and dunes, Mediterranean, East Asia, mountain and tundra">

The warm and dry regions:

<img src="img/outdoor_regions_warm.jpg" alt="Eight regions round the test crane: tropical coast, rain forest, monsoon Asia, savanna, desert and Gulf coast, American desert, Australia, prairie and steppe">

**Ice** (Antarctica, Greenland) has no plants. **Dutch plants** at the top of the list brings the plants of before back. With **More**, the picked
layer's plants and their shares are listed under the settings. Rocks and props from the picker do not change.

<a id="plants-brush"></a>
#### The Plants and rocks step: add a layer and paint it

Step **5 Plants and rocks** of the **Outdoor** tab:

<img src="img/maker_plants.png" alt="Step 5 Plants and rocks: Region and From a place…, the list of layers, each with its colour, name, number of plants and an eye; Add and Remove; Density, Size, Shuffle, Show in the view; the Plants brush's Paint and Erase with Size and Strength">

1. **Add ▾** – pick **Broadleaf trees**, **Conifers**, **Bushes**, **Boulders**, **Stones** or **Grass**. The new layer
   shows in the list with its colour, its name and how many plants it has (grass says "near the camera": it has no
   count). Click a layer in the list to pick it; the eye beside it hides it in the window's view (a picture always
   shows it). **Remove** takes the picked layer away with everything painted for it – Ctrl+Z brings it back.
2. **Paint** – the **Plants brush**: drag over the ground in the window's view where the picked layer should grow.
   **Size** is the brush's radius, **Strength** how thickly they grow there (1 = as close as the kind grows, 0.5 = half
   as many; painting again with a weaker brush never thins what is there). **Erase** takes them away again; Ctrl does
   the opposite while you drag, [ and ] make the brush smaller or larger, the wheel zooms, Esc or a right click ends
   the brush. Each stroke is one step for Ctrl+Z. Only the picked layer's plants under the brush change.
3. **Density**, **Size** and **Shuffle** under the list change the picked layer: Density is how thickly it grows
   everywhere it is painted, Size makes its plants larger or smaller than their kind (1 = the kind's own), and
   **Shuffle** puts them somewhere else in the same painted places – as many as before, a new arrangement.
   **Show in the view** is the same as the eye.

**Add ▾ › A prop from the picker…** scatters a prop you have from a library or your own folders (a rock scan, a tree)
instead of the app's own shapes: pick it in the list that opens and paint it like any layer. Its colour in the list is
orange. With **More**, **Grows like** says whose spacing and ground it follows – its name decides it at first (a "pine"
grows like Conifers, a "rock" like Boulders). With no such prop on this PC the button opens the Assets window on Props.

With **More** also: **Full plants in the view** draws every plant in the view as it renders (off: far plants are
simple shapes, so a forest still turns smoothly) and **Only what the camera sees** leaves out of the view what the
scene's camera cannot see.

**View: Map** shows each layer's plants as dots in the layer's colour – at most 2,000 a layer, spread evenly, so a
large forest still shows where it stands. Grass has no dots: its painted place shows in the ground's own colour.

<a id="outdoor-roads"></a>
#### Roads on the ground

Step **6 Roads** of the **Outdoor** tab draws roads on the ground round the machine: a yard road, a lane, a country road,
a street with kerbs and pavements, a gravel track, a farm track or a **motorway** (below). The ground is cut and filled for the road, so it lies
in it with its own banks.

<img src="img/maker_roads.png" alt="The Surroundings maker's Outdoor tab with a grey street past the machine and a lane that joins it, the lane's points and middle line drawn in blue">

**Drawing a road**

1. **Add road** – pick the kind.
2. Click along the road in the window's view. From the second click on it stands on the ground; two blue lines show where
   the next piece would come.
3. **Enter** ends it. You can draw the next one straight away; **Esc** stops. While you draw, **Backspace** takes the last
   point back and **Esc** drops the road.

**Changing a road – no button first.** Click a road in the view (or in the list): its middle line and its points show.

- **Drag a point.** The road, its banks and the roads joined to it follow. On a very large ground they follow when the
  mouse rests; the two blue lines always follow at once. **Esc** puts it back.
- **Press on the line** to put a point in, and drag on to bend the road there.
- **X** with the mouse over a point deletes it.

Every change is one **Ctrl+Z**. The same works on the **Map**, where each kind of road has its own colour.

<img src="img/maker_roads_page.png" alt="Step 6 Roads on the page: Add road, the list with Street 1 and Lane 1, the lane's kind, width, kerbs, lines, Follow the ground, the point with its height, and a red line about a tight bend">

Under the list are the picked road's settings: its **Kind** (another kind brings its own width, lines and kerbs), **Width**,
**Kerbs and pavements** (under **More**: how high and how wide) and **Lines**. Gravel and farm tracks are painted into the
ground, so they have no kerbs or lines. The line at the bottom says what is odd, for example a bend that is tighter than that
kind of road should have.

A road drawn over another one makes a **crossing** with it, over a motorway a **bridge** (below).

<a id="roads-join"></a>
#### Joining a side road

Click on another road with a road's **first or last click**, or drop a road's end on it later. The end moves to that
road's edge, takes its height, and the kerb opens for it. The list says "joins Street 1".

- Drag the joined end **along** the road and it slides along it; pull it **away** and it lets go.
- Move the main road and the side road comes along.

<a id="roads-country"></a>
#### Roads as in your country

**Country**, under Add road, says which country the roads look like. It changes every road, crossing and roundabout at once,
and the ones you add later.

| Country | What you get |
| --- | --- |
| **Netherlands** | Red cycle lanes on streets, red cycle paths round every crossing and roundabout with green islands beside them, shark teeth, zebras |
| **Germany** | White blocks where traffic gives way, zebras, a strip of setts round a roundabout's island |
| **United Kingdom** | Driving on the left, dashed give-way lines, black and white arrow boards on the island |
| **France** | White blocks, zebras, a wide red strip round the island |
| **United States** | Yellow centre lines, stop lines and stop signs on every road, wide crosswalks |
| **Plain** | White lines only, no signs |

<img src="img/maker_roads_countries.jpg" alt="The same roundabout as in the Netherlands with a red cycle path round it, in Germany, the United Kingdom and the United States">

- Cycle paths need **kerbs** on every road of the junction, and room: about 7 m more on each side of a roundabout. Where that is
  not there, or the roads cross at a sharp angle, the junction is made without them.
- Click a crossing or roundabout for its own ticks: **Cycle paths**, **Zebra crossings**, **Signs and lamps** and, on a
  roundabout, **Shrubs on the island**. Under **More**: the **Lorry strip** round the island.
- Yards, lanes and tracks get no signs.
- Grass and other plants you paint in step **5 Plants and rocks** also grow on the green islands.
- They are made to look right in a picture. They are no road design: check a real one against the country's own rules.

<a id="roads-crossings"></a>
#### Crossings

Draw a road over another one, or drag a point of a road over it: a **crossing** makes itself. Both roads lie level there, the
kerbs go round the corners and the lines before it are your country's (above). It stands in the list under the roads.

<img src="img/maker_roads_crossing.png" alt="A street drawn over a street in the Surroundings maker: the crossing with red cycle paths, green corner islands and zebras, and Crossing 1 in the list of step 6 Roads">

- Click it in the view or in the list. **Drag its middle** and both roads come along. A **right click** on its middle pins its
  height.
- **Stop lines:** on every road, on the side roads only (the first road has the right of way), or none. Under **More**: the **Corner radius** (0 = by the kinds of
  road).
- It goes when one of its roads goes. A road with **Follow the ground** off then has its own heights back.
- A point of a road that lies on the crossing cannot be pinned: pin the crossing's middle.

It is refused, and the line at the bottom says why, when a road ends too soon past it, two roads meet at a sharp angle (less
than 30°) or two crossings lie too close together.

<a id="roads-roundabouts"></a>
#### Roundabouts

1. Press **Roundabout** beside Add road.
2. Click its middle in the view. On a crossing or where a side road joins, it takes that place; on open ground it stands
   alone, and you end roads on it later.
3. Move the mouse for its size and click. **Enter** instead takes a size that fits its roads.

<img src="img/maker_roads_roundabout.png" alt="The same place as a roundabout: a flower bed with a small tree, a red cycle path round it, small islands on each road, and its settings on the page: Crossing or Roundabout, Diameter, Cycle paths, Zebra crossings, Splitter islands and Height">

Click it to change it: **drag its middle** to move it, **drag its edge** for its size, or type the **Diameter**.
**Splitter islands** are the small islands between the traffic in and out. **Crossing** at the top of its settings makes it a
crossing again; **Remove the roundabout** does the same, or takes it away when no two roads cross there.

To connect a road, give it its last (or first) click on the roundabout. Five or more roads need a larger one: the line at the
bottom says how large.

<a id="roads-motorway"></a>
#### A motorway

**Add road › Motorway** draws a motorway like any other road: two lanes each way of 3.6 m, a hard shoulder on each side, and a
grass strip in the middle with a guard rail. Where the ground falls away beside it, guard rails stand along the edge too.
It has 2, 3 or 4 **Lanes each way**. Its bends should be wide: the line at the bottom says so when one is too tight.

No road ends on a motorway and none crosses it at the same level. A road drawn over it goes on a **bridge**. To let traffic on
and off, use an **interchange**.

<a id="roads-bridges"></a>
#### A road over another on a bridge

Draw a road over a motorway: it passes over it on a concrete bridge with railings, and banks rise to it on both sides. The road
below stays as it was. At least 5.5 m stay free under the bridge.

- Two ordinary roads that cross: click their **crossing** and pick **Bridge** instead of Crossing or Roundabout. The second road
  goes over the first.
- Click the road on the bridge for its line **Over …**: **Swap** lets the other road pass over, **Crossing** makes it a crossing
  again (not with a motorway).
- Drag the roads as always: the bridge comes along.

The road above needs room to climb: about 100 to 150 m on each side. When it ends too soon, or the roads meet at a sharp angle,
the line at the bottom says so and nothing changes.

<img src="img/maker_roads_bridge.png" alt="A lane on a concrete bridge over a motorway with guard rails, grass banks rising to the bridge">

<a id="roads-interchanges"></a>
#### Interchanges

1. Press **Interchange** under Add road and pick the shape – or **What fits here …** when you do not know which one.
2. Click its middle in the view. Blue lines show its shape under the mouse. Where two roads you drew cross, it takes their direction,
   their angle, their width and which of them is on top. On one motorway it goes into it.
3. Anywhere else, and for a motorway that ends: move the mouse to turn it and click again.

| Shape | For | Land it needs, 80–120 km/h |
| --- | --- | --- |
| **Cloverleaf** | Two motorways that cross | 1.4–1.6 km square |
| **Cloverleaf with two flyovers** | The same, a bridge instead of a loop for the two busiest left turns | 1.4–1.9 x 1.5–2.0 km |
| **Turbine** | The same, left turns round the middle on two levels | 1.7–2.5 km square |
| **Stack on four levels** | The same, no loops: the left turns pass over and under on long bridges | 1.8–2.2 km square |
| **Trumpet** | A motorway that ends on another one, one loop | 1.1–1.3 x 0.7 km |
| **Three-way with direct slip roads** | The same without a loop | 1.5–1.9 x 0.8–0.9 km |
| **Diamond** | An ordinary road over a motorway, a roundabout on each side | 1.5–1.7 x 0.7 km |
| **Diamond with traffic lights** | The same with little room | 1.3–1.6 x 0.7 km |
| **Half cloverleaf, across** or **beside** | Loops in two corners – beside: all on one side of the road, next to a river or a railway | 1.1–1.8 x 0.9 km |
| **Large roundabout with two bridges** | One roundabout over or under the motorway | 1.3–1.5 x 0.8 km |
| **Slip roads on one side** | One direction only | 1.4–1.6 x 0.7 km |
| **Service area** | A car park beside the motorway with its own exit and entry | 1.2–1.4 x 0.1 km |

The bridges with their columns, the slip roads, the guard rails, the lines, the arrows, the signs and the banks all come with it. No
column stands on a road, nor on a railway track that is there. Beside its lane a slip road has as much asphalt as the country's rules
ask: in the Netherlands 0.8 m on the left and 3.45 m on the right. When the ground is too small it is made larger, and the line at the bottom says so: from then on the ground
has points every 1 m, so small shapes you made with the brushes lose a little of their detail. Putting one down takes some seconds.

<img src="img/maker_roads_interchange.png" alt="A diamond interchange in the Surroundings maker's Outdoor tab: the motorway, a road on a bridge, two roundabouts and four slip roads, and its settings on the page">

Click its middle, or its row in the list, for its settings:

- **Shape** – another shape in the same place.
- **Made for** – 80, 100 or 120 km/h on the motorway. Faster means wider bends and longer exits and entries, so more land.
- **Direction**, **Angle** (between the two roads, 30 to 150 degrees), **Height** and **Follow the ground**.
- **Lanes each way**, and **Lanes on the other** motorway or how wide the **Other road** is. The roads on its ends get as many.
- **Drag its middle** to move it; its roads come along when you let go.
- **Remove the interchange** takes it away. The roads it lay in are whole again.

<a id="roads-fits"></a>
##### What fits here

**Interchange › What fits here …**, then click a place: a crossing of two roads, a motorway, or open ground. A list opens with the
shapes that can stand there, smallest first, each with its length and width, its height and how many metres of bridge it has.
Click one: it is made. The shapes that do not fit are at the end; hold the mouse over one to read why. For an interchange that stands
already, its own button **What fits here** does the same, and the shape you click takes its place.

<img src="img/maker_roads_fits.png" alt="The list What fits here over a crossing of a motorway and a country road: the shapes that fit, smallest first, with their size, height and metres of bridge">

<a id="roads-size"></a>
##### Size and height

The bends, the exits, the slopes and the heights follow from rules: the design speed, the angle, the lanes, the height that must stay
free and how thick a bridge of that length is. You can move away from them:

- **Size** – 1 is what the rules ask for. **Drag the dot on its slip road** in the view, or type it. When a bend or a slope is no
  longer allowed, the line at the bottom says so.
- Under **More**: which road leaves the ground (**As the ground asks**, **One road goes up**, **One road goes down**, **Half up, half
  down**), which road is **on top**, what passes below (**A road**, **A railway** with its overhead line, **A waterway**), and the
  **Bridge height**. At 0 it is worked out. For a railway there is 7.4 m from the top of the rails to the bridge. When a track you
  drew has less, or no column finds room beside it, the page says so.

To connect a road, give its first or last click to one of the interchange's ends (the dots): a motorway to a motorway's end, any
other road to a side road's end. **Country** changes it too: in the United Kingdom traffic keeps left, so the whole shape is mirrored.

<img src="img/maker_roads_shapes.jpg" alt="Shapes of interchange from the air">

They are made to look right in a picture, with sizes from the British and Dutch road design guides. They are no road design.

<a id="roads-pin"></a>
#### A road's heights and pins

A road finds its own heights: it follows the ground, smoothed so that it is never too steep. With **Follow the ground** on it
does so again after each brush stroke beside it.

To set a height yourself, **right click** a point in the view, or pick the point on the page (**Point**) and type its
**Height**. The point turns yellow and **Follow the ground** goes off. If the surface misses a pin by more than
2 cm, the warning gives the point number and both heights. Try moving nearby pins further apart or changing their heights.
Right click the point again, or press its pin, to let it go. A joined end is yellow too: its height is the other road's.

<a id="railway-tracks"></a>
#### Railway tracks

Step **10 Railway tracks** of the **Outdoor** tab lays real tracks: a main line past your machine, a yard, a tram in a street, rails
on a quay or in a hall. It works on a terrain and without one.

<a id="rail-equipment"></a>
**Line equipment by country.** When you make a real place with no tracks of your own, the railway comes from the map.
Click a track and choose **Line equipment**. Press **This line** for the selected track or **All lines** for the whole railway.
Try Germany on one Dutch track and compare the signals, boards, platform lamps and relay house.
**From the place** restores the local choice. A wire you set by hand stays in place. To follow the train again, click **Automatic power** under **More**.

On a metro or tram track, **Train** sets the local fleet. **All lines** applies that train to the same kind of line only.
Select the track and choose **Random** for that kind of train. Pick Petal for rubber tyres and guide bars, or Lyre for an overhead wire.
A train already in the scene keeps its colours. You can also pick any of the sixteen trains ready-made and change the colours inside each car.

Under **More**, pick a point and press **Platform**, **Local noise wall**, **Relay house** or **Crossing sign**.
An end point puts the fitting halfway along the track. Press the same button again at that point to remove it.
A local noise wall follows the country when you change it. Crossing signs have fixed lights.
Five more bridges appear with the other bridge pictures. A bridge you have picked keeps its shape when you change equipment.

<img src="img/rail_tracks.jpg" alt="A yard of four tracks beside a main line with two tracks; a street with cycle paths stops at the stones on both sides of the main line">

1. **For**: pick what the track is for – **Main line**, **Yard**, **Port**, **Tram**, **Crane rail** … This decides how wide the bends
   are and how steep it may be.
2. Click the picture to see every kind for that use, or leave it: the usual one of the **Country** is already there. One sentence says
   where you find it.
3. Press **Draw a track** and click along its way in the view. Every click lays the real track. **Enter** ends it, **Backspace** takes the last
   click back, **Esc** drops it. Click the first point again for a ring.

<img src="img/rail_page.png" alt="Step 10 Railway tracks beside the view: what the track is for, a picture and a sentence of the kind, Country, Side by side, Draw a track, Yard, the list of tracks and the picked track's settings">

**Side by side** lays two or more at once, at the usual distance (or type **Apart**). The others follow the one you change.

**Change it** – no button first:
- Click a track in the view (or in the list) to pick it: its points show, with the radius of each bend beside it.
- Drag a point. Press on the line between two points and drag: that makes a new one. **X** over a point deletes it.
- Type the **Bend's radius** or the **Height** of the point picked under **Point**. Radius 0: the app chooses.
- **Cut here** makes two tracks of one at that point. **Remove** takes the picked one away.

With **More**: its age, the colour of the stones, how many **Trains** run (shiny or rusty rails), **Oil and dirt**, **Weeds**, and what the
kind is made of – gauge, rail, sleepers, fastening, bed.

On your own model – a deck, a quay, a hall's floor – click there: the track lies on it, and the ground stays as it is. It does not go along
when the machine moves.

Terrain, plants, buildings and roads give way: the ground is levelled with banks beside the track, a road stops at the stones on both sides, and a tram
in a street lies in its paving. A track goes over a road on a bridge: see below. A road over a track comes in a later update.

It looks right in a picture. It is no design tool: a real track is worked out by a railway engineer.

<a id="railway-turnouts"></a>
#### Railway turnouts and crossings

- Begin or end a track **on another one**: the app puts in the turnout that fits, with the nearest usual angle.
- Click the **end** of a track: the new one goes on from it.
- Draw **across** a track: a crossing.

<img src="img/rail_turnout.jpg" alt="The first turnout of a yard beside a main line: its blades, long wooden sleepers, and beside it on a heap of stones the machine that moves the blades">

Each one is drawn as it is built: blades that lie against the rail, check rails, long sleepers, and beside it the machine that moves the blades –
or a hand lever in a yard on wooden sleepers. A yard's tracks end at buffer stops. All turnouts lie straight on for now; setting them, and
moving them in a film, comes with a later update.

**They look as in the Country you chose**: the Netherlands, Germany, France, the United Kingdom, Sweden, North America, Japan, a **Desert line** or a
**Heavy-haul line** (ore and coal). That changes the long sleepers, how the rails are held, the machine, the lever, the sign beside it and the heating:

| Country | What you see |
| --- | --- |
| **North America** | dark wooden sleepers, spikes, a low cast machine; by hand a switch stand with a green and a red plate; hot air from a gas tank |
| **United Kingdom** | the machine lies in a hollow steel sleeper; by hand a flat box with a short lever |
| **France** | a rounded machine; a lever with a round white weight |
| **Japan** | rails closer together, straw-coloured cast sleepers; a blue and yellow sign beside the lever |
| **Desert** and **Heavy-haul** | everything on concrete, no heating; ore lines have red stones |

A country without its own takes its neighbour's: Belgium looks like the Netherlands, Norway and Denmark like Sweden. The small lines under **Country**
say so. Change the country and all turnouts change with it.

<img src="img/rail_regions.jpg" alt="The same turnout in nine parts of the world, side by side: sleepers, stones and the machine beside the track differ">

Click a turnout or crossing in the list to pick another one. A flatter turnout is longer and lets trains run faster. **Cut loose** (More) takes a
track off its turnout again.

When something does not fit – a bend too tight, a turnout too close to the next – the place is red in the view with the reason beside it, and the
row at the bottom says it too. The magnifier there goes to the place. Nothing is refused if it can be laid: you may want it so.

<a id="railway-yard"></a>
#### Yard…: many tracks in one go

<img src="img/rail_yard.png" alt="A yard while it is laid: five light lines leave a track one after the other and run beside it">

1. Set **Yard's tracks**, for example 5. Tick **Both ends** when they should lead back into the track at the far end.
2. Press **Yard…** and click the track it leaves, where it begins.
3. Move the mouse to the side the yard should lie, along the track for its length, and click. **Enter** makes it 200 m long.

Every track of the yard is a normal one afterwards: drag it, change it, remove it. It needs a straight piece of track; the help line at the bottom
says how long when it is too short.

<a id="railway-bridges"></a>
#### Railway bridges, tunnels, walls, drains and stairs

<img src="img/rail_works.jpg" alt="A railway comes out of a hill through a tunnel portal, runs on a dam and crosses a street on a concrete bridge">

1. Draw a track first. Under **Bridges, tunnels, walls and more** leave **The one that fits**: the app looks at what lies there and picks the bridge or tunnel. Or click the
   picture and choose one yourself.
2. Press **Put it on a track** and click on the track, where it should go. The app makes it as long as the ground, the road or the water there asks for.
3. **Esc** puts the tool away. Click the thing in the view (or in the list) to pick it. Drag one of its two ends along the track, or type **From** and **To**.

| Kind | What it is |
| --- | --- |
| **Bridges** | 17 kinds, see [Which bridge, which tunnel mouth](#railway-bridge-kinds) |
| **Tunnel** | A portal at both ends and the dark between them; it needs a hill. 8 kinds of mouth |
| **Retaining walls** | Upright walls where there is no room for a slope |
| **Drains and stairs** | The ditch and the stairs of a dam or a cutting |

<img src="img/rail_bridge.png" alt="A concrete bridge picked under a track: its two ends are blue squares in the view, the page shows its picture, From, To, Look and Between piers">

**Look** changes concrete, stone, brick or the steel's paint. Tracks that run side by side share one bridge or tunnel.

Is the track too low over a road, water or another track? A track that follows the ground is lifted, and the page says by how much. A track you gave a height
yourself is left alone; then the page says how much is missing. A long lift makes the track steeper: **slope … is too steep** means drag the track longer.

A bridge stays where it stands when you change the track beside it. A track with an overhead line keeps it: in a tunnel the wire hangs low from the roof, on a lattice bridge from
its frame, on other bridges its masts stand on the deck. Strength is not worked out: it looks right, it is no design tool.

<a id="railway-bridge-kinds"></a>
#### Which bridge, which tunnel mouth

<img src="img/rail_bridge_kinds.jpg" alt="Four of the kinds: brick arches over a street, a stone viaduct over a valley, a steel lattice bridge over wide water, a tunnel mouth of cut stone">

After the click the page says which one the app took and why. To change it, click the bridge in the view, then its picture on the page.

| What lies there | What fits |
| --- | --- |
| A brook or a path under the dam | **Box or pipe under the dam** |
| A street, little height | **Track between two girders**, **Steel beams under the track** |
| A street or a field, more height | **Concrete box bridge**, **Concrete beams**, **Brick arch**, **Stone arch** |
| Wide water | **Steel lattice bridge**, **Welded lattice bridge**, **Lattice bridge with a bent top**, **Steel arch over the track** |
| Very wide water | **Bridge on stay ropes** |
| Ships must pass | **Lift bridge**, **Swing bridge** (drawn closed; choose them yourself) |
| A deep valley | **Viaduct of many arches**, **Concrete arch** |
| A forest or mine line | **Timber trestle** |

A kind that cannot carry the distance is not taken; the page says how much it can.

A tunnel has two mouths. Pick the tunnel; the two lists beside each other choose its first and its other end: concrete with side walls, cut stone with pillars, a brick horseshoe, a hole in the rock, a slanted tube for
fast trains, a covered cutting, a gallery against snow, a ramp under the street.

- **Few · Usual · Many**: how much stands there by itself – bushes, stairs, fences, signs, boxes, stones, nets on rock. Nothing stands in a train's way, on a road or in water.
- The list beside it is the age: as the track, fresh paint, used, or old with rust, soot, moss and patches.
- **Paint on the walls**: now and then somebody painted shapes on a wall. Switch it off for a clean wall.

<a id="railway-hall"></a>
#### Track in a hall, port crane's rails

- **Inspection pit**: a lit pit between the rails with steps at both ends. The floor of the hall or studio opens by itself; the floor of your own model does not.
- **Wheelset stands**: racks with spare wheels and axles beside the track.
- **Port crane's rails**: one thick rail on each side, for a crane that stands over the track. Set the distance **Between the rails**.
- **Doors where it enters the hall** (on the picked track, when there is a Workshop): puts an open roller door, 4.4 m wide, into every wall of the Workshop the track goes through.

Draw the track by clicking on the hall's floor or the quay first.
