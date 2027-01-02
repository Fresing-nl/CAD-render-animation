<a id="live-ground"></a>
### Live ground: parts that dig

Tick a part, and it moves the ground: a share cuts a trench, a bucket digs a hole, tracks leave their marks. The soil heaps
up beside it and slides back where it stands too steep. It works while you drag a part, and in the film.

**It looks right, but it is no calculation.** Never read a depth, a force or the safety of a trench from it.

<img class="panel" src="img/panel_soil.png" alt="Live ground: the clicked part with Moves the ground ticked, the list of parts, the kind of soil, its height and hard ground, the bar that says how many pictures are worked out">

**Dig**

1. Click the part that digs: a share, a bucket, a wheel.
2. In 4 Motion > **Live ground**, press **Moves the ground**. The ground is made by itself. Use **All of …** for a part's whole
   sub-assembly, for example a bucket with its teeth.
3. Drag the part, or the slider of its joint in 4 Motion > Joints. It digs while you drag.
4. Press **Build & play**. A bar counts the pictures that are worked out, "Ground: picture 120 of 400". After that the film
   plays, and you can jump to any moment. When you change a movement and build again, only the pictures from that change on
   are worked out again.

<img class="wide" src="img/render_soil.jpg" alt="An invented trencher on skids pulls its share through sand: an open trench behind it, the soil heaped up on both sides, and an excavator beside it">

Tick as many parts as you like: they all dig in the same ground. Part of a track or a chain counts as the whole track.
**Ctrl+Z** puts the machine back, and the ground with it. Before you build the film, **Smooth again** takes away everything you dug by hand (Ctrl+Z
brings it back). What you dig by hand is there until you close the project; another **Detail** or **Hard ground below**
starts smooth again. It is not in a render from the render queue: for that, make it an animation – a film's ground comes
back every time.

**Which ground it digs in**

| Your scene has | The parts dig in |
|---|---|
| A terrain from the Surroundings maker | The terrain. It keeps its own look where nothing was dug |
| The open sea | The seabed |
| Anything else | A bed of soil under the machine, as large as the movement needs |

A floor or a hall makes room for the bed. Set **Where** to **A bed of its own** when you want a flat bed on a terrain too.

**What a part does** – pick it in the list:

- **Presses**: for wheels, tracks and skids. The soil under it is pressed together. The app ticks this itself when the part's
  name says so (wheel, track, skid …).
- **Takes soil away**: for a dredge head. The soil in its way is gone; **How much** says how much of it.
- With neither, the part cuts and pushes.

A bucket pushes the soil out of its hole and heaps it up in front. It does not lift the soil along yet.

<a id="live-ground-soil"></a>
**The soil**

- **Soil**: dry sand runs down to a gentle slope, wet sand and clay stand upright for a while, gravel is a little steeper than
  dry sand, mud flows out nearly flat.
- **Height**: how high the bed lies. The arrow beside it measures it again under the machine.
- **Hard ground below**: nothing is dug below this depth.
- **Falls in again**: a trench under water that fills up behind the machine. At 0 % it stays open.
- **Detail**: finer looks better and takes longer.

<a id="live-ground-slot"></a>
**A deep, narrow slot**

For a digging chain on a boom, a blade or a plain block that goes deep into the ground: its walls stand upright, the soil comes up
in low heaps, and behind it the slot falls shut. Without this, the walls of a deep trench slide in and it becomes a wide pit.
The panel says so when a part goes deeper than about twice its width.

1. Tick the digging part with **Moves the ground**. For a chain the app made (4 Motion > Tracks and belts), click one of its wheels
   and press **The chain on it**.
2. Pick the part in the list and tick **Digs a narrow slot**.
3. Let a chain run: pick it in 4 Motion > Tracks and belts and press **Add a Run motor step**. On the side that digs it has to go
   up; if it goes down there, tick **Runs the other way**.
4. Lower the part with its joint, let the machine drive, and press **Build & play**. The slot is as deep as the part goes, also while
   its boom tilts or slides out.

The settings are good as they are. Change them when you want to:

- **Width**: 0 = as wide as the part.
- **Stays open**: so many metres behind the part the walls keep standing. Type at least the length of a cable guide
  or box that follows in the slot. Do not tick that guide itself: it stands in the open slot. The app refuses it and says how
  many metres to type.
- **Shuts within**: over so many metres after that, the slot fills up.
- **As the soil does**: clay stays open, the other soils fall shut. Untick it to type how much **Falls shut** yourself.
- **Comes up**: how much of it lies beside the slot. The rest falls back in.
  In a render the damp strip stays darker even after the slot closes. The sun picks out the loose soil along its edges.
- **Heaps**: on both sides, left or right as the part goes, or taken away.

**Presses** and **Takes soil away** do not count for such a part and are grey.

<img class="wide" src="img/render_deep_slot.jpg" alt="A plain box on two tracks digs a deep, narrow slot in a beach with a chain on a boom: straight walls, a low heap on both sides, and a cable that runs down into it">

<a id="live-ground-look"></a>
**How it looks**

Each soil has its own colour, grain and broken edge, and soil that was just dug looks fresher than the ground beside it. Tracks
and tyres leave their print. On a terrain or a seabed the dug ground runs on into it without a line. The box **How it looks** has
the rest:

- **Crumbs and lumps**: loose bits on the heaps and at the foot of the slopes. They lie near the camera only, and stay where they
  fell. The 3D view shows fewer than a render.
- **Ground water** and **Its height**: below it the soil is wet, dark and shining, and what comes up from there lies wet on the
  heap. On a beach or a seabed the sea does this by itself.
- **Dust**: how much dust dry sand, gravel and clay give when a part digs or drives. It goes with the wind of your scene. 0 % = none.
- **Cloud sight**: under water the digging stirs up a cloud instead of dust. This is how far you can still see in it. It
  drifts with the current, flows round what stands in its way and thins out. 0 = no cloud.

**Shells and stones on the seabed.** Tick **Detailed ocean floor** for your sea, and its pebbles, shells and stones lie on the live
ground too. A render shows the small ones; the 3D view leaves them out. Where a part digs or drives they are gone, soil that falls on
them buries them, and with **Crumbs and lumps** on, others come up with the soil and lie on the heaps.

Dust and cloud show in a built film, and make a render clearly slower. Put them on 0 while you try things out.

<img class="wide" src="img/render_soil_look.jpg" alt="Lumpy brown clay beside a trench, the print of an excavator's tracks, and dust that blows away behind the trencher">

**When you render.** Nothing of the ground is stored, so the project stays small. The render queue works the ground out again
before the first picture; the panel says about how long that takes. It is the same ground on every PC.

**Nothing is dug?** The panel says how far the lowest part stays above the ground. Lower the part, or press the arrow beside
**Height**. A hidden part does not dig. The clash check leaves the ground out, and a web 3D model shows the machine without it.
