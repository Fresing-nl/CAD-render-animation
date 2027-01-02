<a id="surroundings"></a>
### Background & surroundings

The 3D view sees as far as the scene reaches (the sea, the wind park), so nothing far away is cut off.

In **5 Scene & Render**, find **Background & surroundings**. Click a picture in the row to use it or **More…**
to browse the library. To find the **360° photo** option in **Background & surroundings**, open the **Background**
list and look under **Photo**. The list has five groups:

- **Studio**: **Solid colour**, **None (transparent)** (a PNG for slides) or **Sky** (daylight with
  sun).
- **Photo**: **360° photo** – a photo all around the machine that is both background and light.
  With **Stand on its ground** ticked, the photo's floor lies flat under the machine and catches its
  shadow, so the machine stands in the photo. With that box ticked, **Photo taken at** is the height the photo was taken
  from (most: 1.5–2 m): change it until the machine has the right size against the photo's floor.
  The small icon next to **Photo** picks a photo from your Backgrounds folders ([Locations](#locations)); **How to get free 360°
  photos** opens a list of good free photos (harbours, workshops, halls) and how to add them. When the Fresing
  assets pack is installed, its own photos come first in that list, marked **Fresing** with a small picture; the
  photo you pick is kept inside the project (**Photo** then reads `fresing:` and its name), so the project opens
  with it on a PC without the pack too. The light looks above also take the pack's light pictures in a project
  made with the pack; a project made without it keeps the app's own pictures.
  The **+** beside it is [+ Add my own…](#add-my-own): one of your own photos into your library in one click.
- **Offshore**: **Open sea**, **Vessel deck**, **Quayside** – sea to the horizon under a sky with a
  sun.
- **Workshop**: **Clean factory hall**, **CNC machining hall**, **Assembly hall**, **Warehouse**, and
  **Workshop with overhead crane** ([below](#bg-workshop-crane)).
- **Showroom**: **Exhibition stand** – a stand in your company's colours, see [Exhibition stand](#showroom).

The offshore and workshop surroundings are made by the app itself and grow with the machine. The
machine's lowest point stands on the floor, deck or quay, centred; the machine itself is not moved.

<img class="panel" src="img/panel_5_surroundings.png" alt="Surroundings: vessel deck">

Their settings appear under the choice:

- **Ocean type** (see [Ocean types](#ocean-types) below) – **Custom** keeps the sea of older projects:
- **Sea** (a drop-down, with Ocean type **Custom**): **Calm** (a gentle breeze, Beaufort 3), **Rough** (a strong breeze, Beaufort 6) or **From the wind**
  (the wind of Weather & time, below: its strength and direction). The waves are many waves of different lengths
  and directions, as a real sea has them, so the sea never repeats – also seen from high above or towards the
  horizon. White caps form only where waves are steep, in patches that come and go and drift with the wind, about
  as many as measured at sea (hardly any at Beaufort 3, a few per cent at 6, much more in a gale; foam streaks
  along the wind from Beaufort 7). Foam lies round the hull at the waterline and moves with the vessel – round each floating model (a second boat gets its own); things that stand on the seabed (monopiles, jacket legs, a park marked as scenery or Still in Vessel motion) get none.
  **Waves**: **Foam** (white caps and hull foam), **Moving** waves in videos (off: the sea stands still).
  **Water level** (open sea only) raises or lowers the water, counted from the model's lowest point. **A ship
  floats:** the first time you pick the open sea for a model shaped like a hull, the app puts in a third of the
  hull's height (keel to main deck; house, masts and cranes do not count; anything hanging under the keel comes on
  top) and says so under the row: type the real draught over it. A machine, a crane or a frame stays at 0, a level
  you typed is never changed, and **Ctrl+Z** takes the sea and the level back together. **Water depth**: down to the seabed (it shows through
  the cut-away; a cable into the sea lies on it). **Cut-away behind the stern** and **Water clarity**: see
  [Into the sea](#into-the-sea).
- **Detail**: **Simple** (fewer things around the machine, renders fastest) or **Detailed** (more
  containers, workbenches, racks; real waves near the machine).
- **Look** (Sky, 360° photo without a photo, Vessel deck, Quayside): **Real** or **Plain** – see
  [Outdoors: Real or Plain](#outdoor-look).
- **Floor** (the four halls): **Used** or **Clean** – see [A hall's floor](#hall-floor).
- A hall never hides the machine: the walls are only seen from inside, so a camera outside the hall
  looks straight in, and anything that would stand between the camera and the machine (a column, a
  rack) is left out of the picture. When the camera is higher than the lamps, the roof is left out
  too.
- **More** (the fold): **Floor lower by** lowers the floor a little; **Show in the view** hides the
  surroundings while you work (renders always include them); **Fit surroundings to the model** after the
  machine changed or went somewhere else (a new revision, parts removed in Clean-up, a vehicle you drove away).
  The place is worked out when you pick a background: the ground touches the machine's lowest point, also when a
  wheel, a drum or a boom is turned. After that no setting moves it – only this button, or picking a background
  again. Importing another model leaves the surroundings where they are; if it sticks out, a note offers the same
  button. Parts you only hide do not move the floor. **An older project** with a gap under its tyres opens as you
  left it: click the button once.

<a id="outdoor-look"></a>
#### Outdoors: Real or Plain

A machine on a grey plane under a blue sky looks like a computer picture. So in a new project the outdoor backgrounds
are real places. Under **Background & surroundings**, below the background:

- **Look: Real** (the standard in a new project):
  - **Sky** (and **360° photo** while no photo is picked): a gravel pad as large as the machine needs, a track to it,
    then grass, fields and rows of trees that fade into the haze at the horizon. Nothing repeats, also not from a
    crane.
  - **Vessel deck**: a real ship under the deck – a bow, a stern, red paint below the waterline, a name, draught marks
    and rust under the scuppers; a house with windows, stairs, railings, a mast and lifeboats. The ship grows with the
    machine; the working deck stays free.
  - **Quayside**: slabs of different age, joints, a drain and worn lines; a small offshore vessel moored with its
    lines; sheds, containers and a few vehicles to the side, out of the camera's way. Behind it the concrete breaks off
    into gravel and weeds, then a fence with a gate, a ditch, and a road into the fields. With a model longer than about 60 m the berth stays
    free: such a model is often a ship itself.
- **Look: Plain**: the plain shapes of before, for a quiet picture.

**With a terrain** of the Outdoor tab the ground under the sky and the land behind the quay leave its place free: the
terrain is never covered, and the ground joins its edge. Under a workshop the ground lies just below its floor.

**Real comes from a background you pick yourself** (or from a light look that changes a studio background into the
sky). A brochure picture, a proposed shot's light, a house's moment or leaving the Client view never changes the Look:
where the sky is put there for you and you have not picked a background yet, press **Real** if you want the places.

**A project made before this** keeps its plain look. Pick a background again, or press **Real**, to change it. Its saved
scenes keep the look they were saved with.

A real place renders about as fast as the plain one: at most 1.25 times as long for the test crane and the AT-100 mobile
crane, in most views the same (measured on a 4-core test machine without a graphics card, 640 px, Preview).

<a id="ship-setup"></a>
#### The ship: her paint and set-up

On the **Vessel deck** and the **Quayside** with Look on **Real**, the row **Ship** paints and builds the app's own work
vessel the way you want her:

- **Ship**: eight ready paint schemes as seen offshore – a dark blue, red, orange, green, black, white or light blue
  hull with a white or cream house (the list names the hull, then the house). The ship is painted at once, nothing is built again. **Company colours** takes your
  brand kit (6 Animation > Brand kit & logo): its card colour on the hull and the funnels, its text colour as the
  funnels' band, its logo on her side. Pick it again after you changed the brand kit.
- The button beside it, **Random**, gives another ship at every press. Ctrl+Z brings the last one back.

<img class="panel" src="img/panel_5_ship.png" alt="The row Ship and the fold Ship: paint and set-up">

Open **Ship: paint and set-up** below it for everything else:

- **Colours**: hull, boot-top (the band at the waterline), underwater, house, deck, funnel and its band, cranes, gear.
  Change one and the scheme is called **Own colours**. Rust, salt, wear and the draught marks stay on any colour; her
  name is written light on a dark hull and dark on a light one.
- **Logo on her side**, **Name** and **Home port**. The names that come with the app are invented.
- **House** forward or aft; **Own length** from 40 to 160 m (off: as long as the place needs); **Deck cranes** none, one
  or two; the **Deck's edge** a rail or a closed bulwark; **Lifeboats** in davits, a small rescue boat, or a free-fall
  boat over the stern; four shapes of **Funnels**; a **Helideck**; a **Cargo rail** along the deck.
- **Lock**: press **Paint** or **Set-up** and **Random** leaves that half as it is.

What the ship cannot carry is left out, and the last line of the fold says so: a helideck needs 60 m, a free-fall boat
the house aft, and on the deck she is never shorter than your machine needs.

The ship is kept in your saved scenes and templates. A project made before this keeps the ship it had.

<a id="quay-things"></a>
#### Things around: how much stands on the quay

On the **Quayside** with Look on **Real**, open **More** and drag **Things around**: vans, a forklift, pallets, light poles, the
fence and the gatehouse. 60 % is the standard; at 0 % only the quay, the ship and the sheds stay. Whatever you
choose, nothing stands in the machine's space or between it and the standard camera's side.

<a id="hall-floor"></a>
#### A hall's floor: Used or Clean

A new hall floor is one even colour, and that is what makes a render look like a computer picture. So the four
halls start with a floor that is worked on. Under **Background & surroundings**, next to **Detail**:

- **Floor: Used** (the standard). The clean factory hall has grey paint, the CNC hall green paint, the assembly hall
  and the warehouse bare concrete. On a used floor the paint is dull and worn through to the concrete where people
  and trucks go – round the machine, along the hall and most of all at the door –, there are faint forklift tyre
  tracks (along the lanes, with a wide turn towards the sides here and there), oil stains near the machines and
  benches and at the machine itself, repaired patches, the saw-cut joints of the concrete slab, hairline cracks and dust along the
  walls. The yellow lines are scuffed where the traffic crosses them. The wear follows the hall: when the machine
  grows, the hall and its lanes grow with it. It never repeats, also not in a hall of 60 m.
- **Floor: Clean**: the spotless floor of before, for a showroom picture.

Changing it swaps the floor's and the lines' looks in place – the hall is not built again. It is quick on a
small project; on one with 25,000 parts it took 3–4 seconds (measured on a 4-core test machine). A used floor renders a little slower than a clean one: 1.15 to
1.25 times as long for the test crane in each hall (measured on a 4-core test machine without a graphics card, 1280
px, Preview). With the Fresing assets pack a hall whose floor comes from the pack keeps the pack's floor for both
choices.

The **warehouse**'s racks are made of a few different bays – boxes, wrapped loads, crates, bins, drums, stacks of
empty pallets, fuller and emptier – put together so that no two bays next to each other are the same. The same
project always gets the same warehouse.

<a id="bg-workshop-crane"></a>
#### Workshop with overhead crane

Pick it under **Background** and a complete workshop stands round the machine: at least 30 × 15 m, higher and longer for
a bigger machine, its floor at the machine's lowest point. In it an overhead crane (5, 10, 20 or 32 t, by the
machine's size; its hook comes at least 2 m over the machine), welding bays behind red curtains, a rack with steel,
plates, gas bottles and workbenches. The big door at the end stands open to a yard. The machine is not moved.

<img src="img/scene_bg_workshop.jpg" alt="The test mill in the workshop under the yellow crane, the sky seen through the open end door">

<img class="panel" src="img/panel_5_bg_workshop.png" alt="The workshop's settings: Detail, Floor, the hall's size and the button to change it">

Under the choice:

- **Size**: **Crane hall** (above) or **Small workshop** ([below](#bg-workshop-size)).
- **Detail**: **Detailed** puts more on the welding bays, racks and benches; the building itself stays the same.
- **Floor**: **Used** (a workshop that is worked in) or **Clean** (as new).
- A line says what stands now, for example "A 30 by 15 m hall, 10 t crane.", or that your own workshop or your
  changes stay.
- **Change in the Surroundings maker…** opens the maker on its Workshop tab.

The hall is lit by its own lamps and by the sky, which also shows through the open door: **Weather** (Sun or
Overcast), **Sun height** and **Turn sun** are under **Light**, as on the sea.

- **Move the crane:** top bar, **Lead motions ▾** → **Lift and move**: the hook goes from inside the open door to over the
  machine. It starts at 0 %. Its three joints are in **4 Motion → Joints**.
- **Look in from outside:** a camera outside the hall sees a cut model: the walls on its side are left out, from above the
  roof too. The light stays that of the closed hall; inside, nothing is left out.
- **Change it:** it is a workshop of the [Surroundings maker](#surroundings-maker) – open **Fresing → Surroundings maker…** and
  change walls, doors, looks or the crane. From then on it is yours: it stays when you pick another background, and
  **Fit surroundings to the model** leaves it as it is.
- **Not changed?** Then it goes when you pick another background, and **Fit surroundings to the model** makes it to
  size again. A hall whose crane is used in an animation stays too.
- **You already have a workshop of your own:** it stays. The background puts the welding bays, racks and benches in it
  where there is room, and a crane when the machine's room has none.

<a id="bg-workshop-size"></a>
##### Small workshop

A machine on a bench or a small mill looks lost in a 30 m hall. Choose **Size: Small workshop** and a close room stands
round it instead: 1.5 m to walk round the machine and a bench wall along one side, at least 5 × 4 m.

<img src="img/scene_bg_workshop_small.jpg" alt="The test mill in the small workshop: a workbench with a tool board, a red cabinet, a shelf and a yellow light crane">

- **In it:** a workbench with a vice and a tool board, a tool cabinet, a shelf, a personnel door, windows and one open
  roller door.
- **The crane** is a light one that hangs from the roof: 0.5, 1 or 2 t by the machine's size, a rule of thumb for the
  picture, not a calculation. The walls are made just high enough for its hook to pass 0.5 m over the machine.
- **Lift and move** ends over the machine's middle. The crane's push-button control hangs beside the hook and may hang through
  a tall machine there: end the lift a little beside it.
- **How big a machine:** up to 6 m² of floor and 3 m high. A bigger one gets the crane hall, and the line under the
  choice says "Your machine needs the crane hall."
- **Look in from outside:** put the camera in front of the open door. That wall stays whole; the other walls and the roof
  open round the machine as in the hall.

**Size** changes the room at once, there and back, and one Ctrl+Z takes it back. A workshop you changed in the maker stays as
it is.

<a id="showroom"></a>
#### Exhibition stand

One click puts the machine on a stand at a trade fair, ready for a sales picture: choose **Background: Exhibition
stand**. The stand is made round your machine: a raised floor with a coloured edge, a back wall and a wall on the left, a
light frame above and room to walk round. It fits machines from about 1 m to 40 m; a bigger one stands on the hall's
floor without walls.

<img src="img/scene_showroom.jpg" alt="A machine on a dark exhibition stand with the logo on the wall">

<img class="panel" src="img/panel_5_showroom.png" alt="The exhibition stand's settings: Style, Brand kit, Things around">

- **Style**: **Clean white**, **Dark with light lines** or **Wood and plants**.
- **Brand kit**: whose colours and logo the stand has. It starts with this project's own kit (**6 Animation > Brand kit &
  logo**); the list also has your saved kits. The first colour is the band on the walls, the second the edge of the
  floor. The logo stands on a light box, with the contact line small under it; without a logo the kit's name is written
  there. A project without a kit shows Fresing's, and a line says so.
- **Things around** (off at the start): a counter with a person behind it, two stools and a leaflet stand.

The logo goes where it shows best past the machine, seen from the app's own camera views (**Low** first). A logo that
would not stand out from the first colour gets a white or dark plate behind it. The light behind the logo does not
change with **Brightness** and **Exposure**, so its colours stay your brand's; only very strong red, orange and yellow come out
a little softer than on paper.

**Make it your own.** Put a TV on a wall: **5 Scene & Render > Screens > Add ready-made screen > Monitor > Wall TV**
(or a **Video wall…**), click the wall, then pick its video ([Screens](#screens-ready)). [Props](#props) such as people stand
on it too, and you move them freely. The stand's own walls, counter and plants are made round the machine and cannot be
moved one by one. After another **Style**, or **Fit surroundings to the model**, check that your screens still sit on
the wall: they stay where you put them.

A wall never hides the machine: seen from behind, it is not drawn. The logo is kept in the project, so the stand looks
the same on a PC without the kit.

<a id="ocean-types"></a>
#### Ocean types

**Ocean type** sets the whole sea in one click: the waves, the swell, the current, the water depth, how clear the
water is and its colour. The types: **North Sea** (offshore wind and cable lay: a short, steep grey-green sea with a
little old swell), **Atlantic swell** (a long ocean swell under a moderate wind sea), **Baltic** (short, choppy,
murky green, no swell), **Harbour / port basin** (small confused ripples, murky water), **Sheltered fjord** (almost
glassy, dark deep water), **Tropical** (a trade-wind sea and a gentle swell, clear turquoise water), **Storm** (a
North Sea gale, Hs about 6.5 m), **Severe North Sea storm** (Hs about 11 m, Beaufort 11 – for weather limits, not for
work), **Glassy swell** (no wind, a long smooth swell – beauty shots), **Lake** (short ripples, brown-green fresh
water) and **Shallow coast** (8 m of water: the waves feel the bottom – shorter, steeper, slower). **Custom** is the
sea of projects made before the types: Calm, Rough or From the wind, exactly as before. A new project starts on
**North Sea**; a project made before the types keeps Custom until you pick a type.

**Learn it:** [The ship at sea](#learn-ship-at-sea) picks a type and changes it after Build.

Under the type:

- the type's name, and **(changed)** once you change one of its numbers; the arrow button next to it puts the type's
  own numbers back;
- **Height Hs (m)** (the wave height) and **Period Tp (s)**: the two numbers a weather forecast or a work limit gives. Type them
  and the sea changes at once – also on a big project (only the sea's own numbers change; the ship's waterline is
  kept). Typing Hs sets **How rough** to the wind that makes those waves; a Tp that does not go with that wind is
  kept as you typed it, and the grey line says "your own Hs / Tp". The grey line shows the numbers you typed
  ("Hs 2.5 m, Tp 8 s"). Each ocean type's tooltip names its own Hs and Tp;
- **How rough (Bft)**: the wind on the Beaufort scale. It sets the waves' height, period and groups for the fetch
  (under More) and the white caps. A grey line under the sea's rows says the same sea in the other two ways: its sea
  state (WMO 0–9, with its word) and **Hs** + **Tp**;
- **Sea state**: type a WMO sea state (0 glassy … 9 phenomenal) and the wave height goes to the middle of its range
  with a usual period. The grey line under it gives its name with the wave height and period that go with it, for
  example **"Rough – Hs 2.5–4 m, Tp 8 s"** (Hs from the WMO sea state table, Tp a usual 4.5 × √Hs). With **Custom**
  the line names Calm, Rough or From the wind with the Hs and Tp of the sea drawn ("Calm – Hs 0.4 m, Tp 3 s");
- **Waves from (°)**: where the waves come from, seen from the vessel: 0 on the bow, 90 from starboard, −90 from
  port, 180 from astern. The swell turns with them;
- **Swell (m)** and **Swell from (°)**: the height of long smooth waves from a far storm, and where they come from
  (counted from the waves);
- **Water clarity**, **Waves: Foam / Moving** as before.

**More: waves, swell, current, foam** (a fold) has every other number: the wavelength of the period above,
**Fetch** (km), **Wave groups** (1 an even sea … 7 clear sets),
**Crest length** (2 confused … 25+ long parallel crests), **Another sea** (other waves of the same kind), the swell's
period, a **2nd swell** (height, from, period), **Swell crests** (how long the swells' crests are), **Sharp crests** (as sharp as the water can
be without folding at 100 %), **Current** (speed and where it comes from: waves against it get shorter and steeper),
**Water depth** (in your unit of Distances, metres in Metric; on the rows above too, where a grey line under it says which seabed a cable into the sea
lies on – this one, or the cable's own depth set in 4 Motion > Cables and paths), **Ripples**, **Foam amount**, **Foam fade (s)** (how long white water stays after a crest breaks:
the fine sea's foam and the wake behind the ship fade over this time), **Height x** (the waves drawn higher or lower for
the picture – a look only: the numbers shown stay the real ones) and **Quality** (below). **Big wave** is shown greyed:
it comes in a later version.
A line at the bottom warns when the height and period you typed are steeper than a real sea can be – the sea is
still drawn as typed.

An ocean type's white caps follow its own wind and sea, also while Weather & time is on (its foam is for Custom).
Switching the type builds only the sea again (the deck, the quay and the props stay). The first time a project shows a
new kind of sea takes a few seconds; switching back and forth after that about a second. The vessel's own motion
([Vessel motion](#vessel-motion)) still follows Calm / Rough / From the wind in this version.

<a id="ocean-floor"></a>
**Detailed ocean floor** (open sea, under Water depth) puts stones on the seabed, with ripples, shells and
seaweed: what you see in the cut-away looks like a real one. New projects have it on; a project you made before keeps its plain sand until you tick it.

- **Ocean floor**: **Sand** (ripples, long waves, shells, a stone here and there), **Gravel and stones**, **Stones and
  boulders** (half sunk in, each in its small hollow), **Mud** (smooth and dark, with burrows) or **Rock** (ledges and
  cracks, sand in the low places);
- **How much lies on it**: more or fewer stones, shells and plants. Halfway is usual for that floor, 0 is bare ground;
- **Shuffle**: another number lays the same floor out in another way – other patches, stones and plants in other places.
  The same number always gives the same floor;
- **Things people left behind** (off): old anchors, rope, chain, a cut-off cable, a fishing net, an oil drum, a crate, a
  bent steel plate, a tyre, a lobster pot here and there, some rustier and more overgrown than others.

<img src="img/view_ocean_floor.jpg" alt="Stones and boulders on the seabed under a cable" width="700">

You don't have to clear anything away: a strip under a cable stays free and flat, as wide as the cable needs, also when the
ship moves on the waves. So does the ground under every part that stands on the seabed or hangs just above it. Put a part
down or move it and the floor makes room a moment after you let go; where it stood, the same stones come back. In a built
animation the whole way of a part that goes over the seabed is free from the first frame on (after **Build & play**).
A pile gets the hollow the current digs round it. While a ship
lays cable, new ground keeps coming in ahead; it never repeats, and the same film looks the same every time you render it.

The ground changes every few metres: tongues of smooth sand, ripples that fade out, gravel, shell banks, dark patches and
now and then some clay. Pebbles and shells gather in drifts and behind the boulders; other places are nearly bare.

Most stones are small and only a few are big, and they lie in fields with emptier ground between them. They come rounded,
sharp-edged, as flat slabs and broken, in grey, brown, reddish and light. Weed grows only where it can hold on: on stones, and
on the bare rock of the floor **Rock**. One boulder carries a thick stand, the next is bare. The current bends the weed, and
each kind grows as deep as the light allows: short green turf to about 10 m (33 ft), kelp to
18 m (59 ft), bushy brown weed to 20 m (66 ft), fine red weed to 30 m (98 ft). Deeper there is none.

The deeper the water, the dimmer and bluer the seabed – also with the switch off, where the sand used to glow. The 3D
view shows the ground and the boulders; the small things come in the Rendered view and in renders. The web 3D model keeps
its own plain sand. Without the cut-away the switch changes nothing: a camera under water sees the ground in the floor's look, but no stones or plants.

<a id="under-water"></a>
**A camera under water.** Put a camera under the surface – with the mouse, by typing its height, or along a path in a
film – and it sees the sea from inside, by itself:

<img class="wide" src="img/under_water.jpg" alt="Under the hull: the surface overhead, the hull mirrored in it, dancing light">

- the water has the ocean type's colour and hides what is far away; it gets darker the deeper you go, and at night it
  is black except where your work lights shine;
- the surface from below is bright straight above (the sky) and a mirror round that: you see the hull twice;
- small bits float in the water, and the foam round the hull lets light through;
- with the lens in the surface you see both: the sky and the ship above, the hull and the thrusters below.

**Look under water** (under Water clarity) gives the picture a style, on top of the ocean type. Pick the one that fits
your film:

<img class="wide" src="img/under_water_looks.jpg" alt="The same view in the six looks">

| Look | What you see | Good for |
| --- | --- | --- |
| **As the ocean type** | what a diver sees in this sea: its own colour and clarity | films that must be true to the place |
| **Clear** | the sea's colour, three times as far to see, hardly anything floating | product films and stills |
| **Deep blue** | dark blue below, bright above, sunbeams, strong dancing light, many floating bits | a trailer, an opening shot, a slow ride |
| **Bright turquoise** | sunny shallow water, whatever the ocean type | cheerful company and website films |
| **Murky green** | green-brown harbour water full of floating bits; only what is near shows | inspection and diving scenes |
| **Plain** | calm, light grey-blue; true part colours, no bits, no dancing light, not darker with depth | explaining how something works |

The grey line under **Water clarity** says how far you can still make out a hull, for example "A hull shows up to
8 m away". It counts the look too. Is your picture too murky? Pick **Clear**, raise the clarity, or go closer with a wide lens (15–20 mm).

A picture under water takes about twice as long as one of the same view above it. The fast renderer (EEVEE) draws the
colour, the fading and the surface from below, but not the bend of the light, the mirrored hull or the dancing light. The view from inside follows the **scene's camera**: turning the 3D view under the surface without a
camera shows the sea's sheet from below as before. Inside the box of **Cut-away behind the stern** it stays dry.

<a id="under-water-sliders"></a>
**Adjust the look under water** (a fold further down) has a slider for everything a look does. Picking a look puts
them where it wants them; then move them. A live 3D view through the camera follows while you drag.

| Slider | What it does |
| --- | --- |
| **See further** | 100 % is Water clarity as it stands, 200 % twice as far |
| **Brightness** | how light the water itself is |
| **Contrast** | how much brighter the water is above than below; 0 is even light |
| **Green – blue** | left greener, right bluer; 0 is the look's own colour |
| **Colour strength** | 0 is grey water |
| **Dark at depth** | 0 is as light deep down as at the surface |
| **Glow of the sun** | the bright place in the water towards the sun |
| **Sunbeams** | beams from the surface, best seen looking towards the sun; a hull stops them. 0 is none |
| **Dancing light** | the net of bright lines on the ground and the hull, strongest in the first 10 m. 0 is none |
| **Floating bits** | small bits near the camera. 0 is none |

The fold says "changed" when a slider stands elsewhere than the look has it; **Back to the look as made** puts them all back.
Under an overcast sky there is no glow, no beam and no dancing light.

A **saved scene keeps its look and its sliders**, so one film can use several: an opening in Deep blue, the explanation in
Plain. Pictures from above the water stay the same in every look, and take no longer.

<a id="fine-sea"></a>
**The fine sea (Quality).** **Low** draws the waves and the shader's small ripples – nothing to make, the fastest.
**Medium** and **High** add the real short wind waves near the camera, and white water where the water is squeezed at a
breaking crest (it stays for the **Foam fade** time). They are worked out once per shot by **Make the fine sea** under
**Quality**: it first says how big it gets and how long it takes (North Sea Medium: about 600 MB and 20–30 s on a
4-core machine; High: about 1.5 GB and 2–3 min), you can keep working meanwhile, and **Cancel** stops it. Until it is
made the line under Quality says "Fine sea not made for this shot – Make it (~… MB, ~… s)" and the sea is drawn as
Low, so nothing changes by itself. The waves repeat every 30 seconds without a seam; a longer video plays them again.

The fine sea is kept in the app's **cache folder** (next to the stored imports), not in the project: the project stays
small, and a project opened on another PC draws the sea as Low until it is made there too. Each sea gets its own: a
shot with another ocean type, another wave height, another frame rate or another Foam fade asks for its own (the old one
is kept for when you go back). Opening another project while it is being made stops it; the button can be pressed again there. **Delete the fine
sea** (the bin next to the button) deletes this project's fine seas – a copy of the project saved under another name
that uses the same fine sea keeps it (only this project lets go of it);
**1 Import > More > Clear import cache** deletes every project's. A sea with no short wind waves (Harbour, Sheltered
fjord, Glassy swell) looks the same at every quality.

<a id="sea-horizon"></a>
**The sea follows the camera; the horizon.** The fine water goes with the scene camera, but never further than half
the waved area from the machine: the waves are drawn round the camera and the vessel at once, so a long-lens shot from
far away still shows the waves at the hull. The far sea bends down with the earth's curve and reaches the sky also from
a camera high up (a helicopter view at 150–250 m), so the horizon is a clean line where sea meets sky from any camera
height – no grey band. This needs nothing from you and changes nothing in the project. In the 3D view without a scene camera the
sea stays round the machine as before.

<a id="sea-edge"></a>
**Wet edges and foam.** When a wave falls away, the paint or concrete it touched shines. A darker patch
remains up to the recent high water at that spot, with a little extra wash in waves. The shine goes first.
The patch dries from the top down over a few minutes, faster in the sun. The wet marks travel with the hull.
At the bow, spray can leave drops above them. Rust, old stains and the painted stripe stay where they were.

Press **Build & play** to see a part come up wet after a dip. Play from the start to see the full wet trail.
Only pictures played or rendered contribute to it. Going backwards starts a fresh trail.

A broken lace of foam forms round the parts that go down through the surface. It is thickest on the side
facing the waves. Patches drift away and break up. A thin pile or a part that only touches the surface gets no
lace. White caps near the camera show the same broken foam. Move a prop by hand or jump to a keyed
position and its foam follows without fitting the surroundings again.

Pick a sea and **Detailed** for this effect. Untick **Wet edges and foam** to turn it off.
A project from before keeps its picture until you tick it.

<a id="sea-presets"></a>
**Sea presets.** At the bottom of More: **Save as my preset…** keeps this sea – its type and every number – as a small
file in your Sea presets folder ([Locations](#locations)), or in a company or department folder you may write to;
**Use a sea preset** lists yours and your company's and department's, and puts one into this project. A set-up file
(`.frsetup`) can bring a company's sea presets.


