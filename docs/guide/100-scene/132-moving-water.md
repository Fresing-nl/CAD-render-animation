<a id="moving-water"></a>
### Moving water: a river, pond, lake or sea that moves round your parts

<img class="panel" src="img/panel_5_moving_water.png" alt="Moving water: the picked part, the tick Moves the water, the water it moves, the parts in all, More and the bar with the pictures worked out">

A pile in a river, a rock, a wheel that drives through: with **Moves the water** ticked the water rises before the part,
flows round it and foams behind it, also while the part moves.

<img src="img/moving_water_view.jpg" alt="A river with a pile, a wheel that leaves foam behind it and a rock, the water moving round all three">

Use a river, pond or lake from the [Outdoor tab](#water-pond). For the [sea](#drive-into-sea) you need **Detailed**
surroundings and terrain under the water. The sea keeps its own waves too.

1. Put the part in the water and select it. A sub-assembly or a prop works too.
2. Open **5 Scene & Render > Moving water** and click **Moves the water**. The line under it names the water: "Moves River 1".
3. Drag the part: the water follows while you drag. Or animate the part and press **Build & play**.

Click **Moves the water** again to take the tick off. To find the parts you already ticked, click the select icon
beside the part count.

**The first time through** the app works out every picture of the film. The bar at the bottom shows how far it is ("Working:
48 of 200"); you can go on working meanwhile, and the button beside it pauses or resumes the work. After that it plays and jumps freely. When
you change the movement, only the pictures after the change are worked out again. **The movement changed** in the bar: a long
film has to be run through once to read the new movement – press the round arrow, or Build & play.

**More:**

- **Fineness**: how small the waves can be. **By itself** takes 5 cm on a graphics card and 10 cm on the processor.
  **2.5 cm** is for a close-up of a small part and takes long.
- **Downstream**: how far behind the part the river still moves differently.
- **Foam**: how much white water and how many drops. 0 is none. The foam is dense where the water breaks, tears into froth and
  fades while the current carries it off.
- **Mud and wet parts**: a part that goes through a bed of soil, sand or mud stirs it up – brown water that clears downstream;
  over rock or paving the water stays clear. And a part that stood in the water stays dark and shiny up to there, and dries
  slowly from the top. Untick it for clean water and dry parts. In the sea a machine gets wet by its own setting,
  see [Drive into the sea](#drive-into-sea).
- **Show what the water sees**: draws the shapes the water flows round over the 3D view, never in a picture or video. **Red** is
  a wall from the bed to above the water, **yellow** a raised bed under water, **blue** a part too thin for the cells: it only
  slows the water.

<img src="img/moving_water_seen.jpg" alt="The pile, the wheel and the rock in the river with the shapes the water sees drawn over them: red walls, yellow raised bed">

**Good to know**

- The water moves in a piece round the part's whole way. When that way is very long, the cells get coarser first; if it
  is still too long, only a part of it moves, and a line at the bottom of the panel says how much.
- Small ripples ride on the water: drawn out where it runs fast, almost gone in the calm behind a part.
- For a video tick motion blur: the drops then become short streaks, as in a photo.
- The water sees a part as upright columns on its cells. Its edge is right to within one cell (10 cm on the processor, 5 cm on
  a graphics card), also while it moves. The room under an overhang is seen as a raised bed, not as a gap.
- A wheel is seen as a closed disc: water does not run through between its spokes. A thin hoop stays open.
- An open pipe or sheet pile that stands in the bed holds the river up like a solid one. One that stands at a slant lets the
  water through inside.
- A hidden or faded part moves no water, nor does one in a hidden collection. A renamed part keeps its tick.
- When you edit a part, its movement or the length of the film, the water is worked out again by itself a moment later.
- A part that changes its shape in the film (it grows by a modifier) moves the water with its largest shape; the panel says so.
- The project keeps your choices only, not the water: it is worked out again when you open the project or start a render.
  Pictures and videos from the render queue show the same water as the view.
- Changing the river afterwards is fine: the water is worked out again on the new one.

<a id="moving-water-hulls"></a>
#### A ship, a barge or a boat

<img src="img/moving_water_hull.jpg" alt="A plain barge that turns in a river before a quay, foam at her bow and a wake behind her">

A ship that lies or sails in a **river, canal, harbour or lake** moves the water round her: a small wave before her bow, a wake
behind her, waves that come back from the quay, and water that comes to rest when she lies still.

1. Click any part of the ship and tick **Moves the water**. The line under it names her: "The hull of 'Barge' moves River 1".
2. Move her: along a drawn path ([Drive along a path](#drive-path)), along the line she sails ([Vessel motion](#vessel-motion)), or by hand.
3. Press **Build & play**.

- **Her whole hull counts as one body**, up to where the water can reach. What stands on her deck does not count, nor do her cranes:
  tick a box on deck and her hull gets the tick.
- **Counts as** (under **More**): **By itself** knows a vessel of the Vessels list, a boat from the props and what floats on a
  drawn path. Choose **One hull** for a ship it does not know, and **Part by part** when every part moves the water by itself.
- **On a long trip** the piece of moving water goes along with her. Its cells follow her size: 10 cm for a rowing boat, 25 cm for a
  6 m wide barge, 0.5 – 1 m for a ship.
- **Does the first picture show her under way?** Then she has her wake already.
- **In the app's sea with terrain**, a stopped ship keeps the water round her. When she sails slowly (up to about 3 knots)
  in shallow water or near the shore, you see the harbour water too. In deep water away from shore or at higher speed,
  the wake from **Drive** takes over in about a second and a half. It fades back as she comes in or stops.
  If Drive has no wake for her, the harbour water follows her all the way, also when you move her by hand or along a sailing line.
- **Her propellers** push the water in a river or a lake. They do so for the vessel that [Vessel at work](#vessel-work) is about. In
  the sea you see the white water that Vessel at work draws.
- **Little water under her keel**: the water beside her sinks and runs faster. That a real ship sinks deeper then (squat) is **not**
  shown: she stays at the height you gave her.
- A quay, a lock or a pier must be **ground from the Surroundings maker** or another ticked part, at least as thick as one cell of
  the water. A wall that is only drawn does not hold the water.

**What it does not do.** It is made to look right. **It is no calculation**: don't read forces, levels or flow from it.

- At a **waterfall** the water stays as it is drawn; the panel says so.
- The surface has one height at each place: no wave that breaks over itself, no water flowing over a deck, into a tank or
  out of a bucket. A sheet and drops at the lip are drawn on top.
- **Moves the water** alone leaves the part where it is. To make it bob or drift, use [**Let it float**](#let-it-float).
- Parts thinner than 2 cm move no water, and one much smaller than the cells only a little.

<a id="moving-water-ford"></a>
#### Cross a ford or lift a part out of the water

**Driving through a ford**. Select any part of a rigged vehicle, even on a trailer. One tick takes the whole combination.
The panel compares the depth at the deepest wheel with the height of its hub. This is a measurement only. Watch from wheel
height for spray or from above for the wet tracks. They fade with distance and the ground dries in about a minute.

**Lifting a tool**. Tick **Moves the water** on the block or pipe. Animate its way down and back up and press
**Build & play**. Lower it slowly for rings. From about 2.8 m/s downwards you also see a crown and a hollow that closes.
As it rises, watch the lowest edge or the lip of an open hollow. A short sheet breaks into strings and then single drops.
A larger wet surface drips longer. Look for ripples on the water and dark spots on a deck below.

**A thin line**. Pick a cable with thickness, such as a bevelled curve. Below two cells across it leaves a ring
and a small wake in the current. It raises no wave. The size of a cell depends on **More > Fineness**.

These effects help you see the movement. They give no safe wading depth or lifting speed.
<!-- End the list before the next section’s anchor when the guide is joined. -->
