<a id="drums"></a>
### Drums and carousels

A wire rope is wound on a winch drum; a power cable lies in a carousel, coiled turn by turn in flat layers. In the
CAD file the rope or the coil is one solid that never changes. Here the cable of **Cables and paths** **comes off**
the drum or the carousel: the drum turns as fast as the rope pays out – faster as the layers get smaller – and the
rope comes off wrap by wrap and layer by layer in the groove. On a carousel the top layer gets smaller turn by turn
while the carousel turns, and the loading arm swings along with the turn being paid out. The one cable speed of
**Cables and paths** drives it all.

**Learn it:** [step by step](#learn-drums) in Fresing > Learn….

<img class="panel" src="img/panel_spools.png" alt="Drums and carousels: a drum and a carousel in the list, the drum chosen: how much is on it, the grooves, the level wind that follows the layer, the fold More open">

<img class="wide" src="img/view_spools.jpg" alt="The test model: left the drum with the wire rope coming off its third layer over the level wind's sheave, right the carousel with its top layer partly paid out under the arm's guide sheave">

**Add a drum or a carousel**

1. First make the cable in **Cables and paths** (above) and choose it in its list.
2. The drum or carousel needs a **rotate** joint that turns it (4 Motion > Joints). Without one the app makes it
   from the round face you click in step 4.
3. In 4 Motion > **Drums and carousels**, press **Add drum** (a winch or reel drum) or **Add carousel**.
4. Click the drum (its barrel or a flange) or the carousel's turntable in the 3D view. The part under the mouse
   lights up and its name shows ("Drum: WINCH DRUM"). **Esc** or a right click cancels. When the app makes the drum's
   joint, **only the drum turns** – the barrel and the round parts on its axis (flanges, coil, shaft) –, never the
   winch's frame or motor, also when the barrel sits in the winch with them (not a sub-assembly of its own). A click on
   a flange or on the wound wire finds the barrel. When the drum or the wire already turns with a joint, that joint is
   kept and the rest goes on it: a winch has **one** joint and turns one angle. A click on a wire with no drum under it
   says so ("… is the wire, not the drum"): hide the wire (right-click it > **Hide**), click the drum below it.
   **Remove** leaves the winch as it was, and so does an **Add drum** that does not work out.
   The cable keeps its path and its end: no **From CAD cable again** is needed after **Add drum**.
5. The drum or carousel gets a line in the list. The app reads its size from the model: the radius of the first
   layer and the width between the flanges (a drum), the inner and outer radius of the coil (a carousel). It reads
   how much cable is on it from where the CAD cable leaves it.

<a id="drum-turns"></a>
**What turns with the drum.** The app finds the drum's parts by the axis they share: barrel, flanges, shaft, their bolts
and the wound wire – also when you **Draw a cable route** from a wire that is a part of its own. The frame, the motor and
the bearings stand still. When it is not sure of a part – a brake disc, a coupling, a housing on the axis – a window
**What turns with the drum?** lists those parts with a tick for the app's guess and selects them in the 3D view: tick what
turns, press **OK**. To change which parts turn, choose the drum in the list and press **What turns…** under "Turns with joint…".
An animation built by an earlier version, where only the wire turned, says so once when you open the project: press **Add drum**, click the
drum, and build the animation again.

From now on the app draws the cable on the drum or carousel itself; the CAD solid of the rope or the coil is hidden.
**Every layer is cable**: one cable from where it is fixed at the core or the flange, layer on layer – on a drum with
its climbs at the flanges and, on a Lebus drum, the crossovers on every layer – up to where it leaves. Move the
cable's joint ("Cable <name>", the metres paid out) in 4 Motion, or let a **Run motor** step run it in 6 Animation:
the drum turns, the rope comes off, and the free cable always starts where the rope leaves the drum. Pay it **all
out** and the layers come off one by one down to the bare drum or core (the free cable then starts where it is fixed
there); haul it **all in** and they go on again until the drum or carousel is full.

**The layers lie as on a real drum** (since 0.2.321). Each layer lies in the grooves the layer below leaves – where it
crosses over a wrap of the layer below it rides up over it (a whole cable diameter higher), between them it lies in
the valley. On a spiral-groove drum the layers cross twice a turn, so the outer layers show a gentle ripple; on a
**Lebus** drum each layer lies half a groove over the one below, steps over one wrap in each crossover zone and
changes layer at the flange as a Lebus drum does – the crossovers build up into the low humps a full Lebus drum shows.
Every layer keeps a whole cable diameter from the layer below also where it crosses at a slant (the
outer layers no longer sink in there), a crossover eases in and out without a kink, and on a carousel the climb to
the next layer stays clear of the turn below it.
Where the rope leaves the drum, and where it runs onto a sheave at a fleet angle, it eases out of the groove over half
the drum's or sheave's radius instead of bending there at once.

<img class="wide" src="img/view_spools_full.jpg" alt="The test model wound full and paid out: left the drum full to its flanges, every layer wire rope with its climbs at the flanges; right the carousel paid out down to its last layers, every layer cable">

The line under the list says how much is on it now, on which layer the cable leaves and how much it holds:
"50.0 m on it, layer 3 of 8; holds 207.3 m".

**The settings**

- **On it at start (m)**: the amount of cable on the drum or carousel at the start, in metres, when the cable's joint is at 0. The
  app reads it from the CAD cable; type another length to start with a fuller or emptier drum.
- **Grooves** (drum): **Spiral groove** – one groove that winds along the drum, each wrap a little further than the
  last – or **Lebus** – parallel grooves where each wrap steps half a groove sideways twice per turn (the
  crossovers; how much of a turn one crossover takes is **Crossover** in **More**, usually 30° to 40°).
- **Groove pitch** (drum): from one wrap to the next along the drum. 0 = the cable's diameter × 1.06, a
  usual spiral groove. A pitch smaller than the cable, or wider than the drum between its flanges, is refused with a
  line that says why. On a **Lebus** drum a pitch under 1.01 × the diameter gets a warning line (nothing is
  refused): the wraps lean in the crossovers, so they come a little closer than the cable's diameter there.
  The usual 1.06 × is fine.
- **First layer from the other flange** (drum) / **First layer from the rim** (carousel): where the first layer
  starts. Switch it on when the rope runs the wrong way along the drum.
- In **More**: **First layer** (the radius to the middle of the cable on the first layer, read from the barrel: a
  new cable **Diameter** moves it with the barrel, and it cannot go below half the diameter; a cable too thick for the
  drum says so in red – set a smaller Diameter),
  **Inner radius** and **Outer radius** (carousel), **Fleet warning** (below), and **Read it again**: reads the
  drum or carousel and the CAD cable again, after you changed them in the CAD file (a length you typed is kept).

**This joint follows the layer**

A level wind, a loading arm or a guide must follow the place where the cable leaves the drum. Make its joint first
(4 Motion > Joints), then:

1. Press **This joint follows the layer**.
2. A list of the joints opens. Type a few letters of the name ("level") and press **Enter**, or click the joint.
3. The joint gets a line under **Follow the layer**. How it follows is picked by itself; change it in the line:

| How it follows | For | What it does |
| --- | --- | --- |
| **Across the drum** | a level wind (a slide joint along the drum) | goes back and forth with the wrap being paid out, one groove per turn, and turns round at the flanges |
| **Arm over the coil** | a loading arm or arch (a rotate joint beside the carousel) | swings so its guide stays over the turn being paid out, inwards or outwards layer by layer |
| **Along the turn** | a guide's swivel (a rotate joint at the guide) | keeps the guide lined up with the turn the cable lifts off |

The **×** at the end of the line stops it: the joint moves by itself again.

**Warnings**

A problem shows in red under the list, as "check" in the list line and in the panel header.

- **"Fleet angle 13.8° at the other flange (more than 1.5°)"**: the rope runs from the drum to its first sheave at
  more than 1.5° from square to the drum, at one of the flanges – the rope may not spool well. The panel also
  shows the angle at both flanges. Add a level wind (**This joint follows the layer**), or move the sheave further
  away. 1.5° is a usual limit for grooved drums; change it with **Fleet warning** in **More** (0 = no warning).
- **"The Build was taken off: Build again"** (message line): changing a setting that moves the drum's joints (for
  example **Grooves**) takes a built animation off. Press **Build & play** again.
- **"Runs empty: 3.20 m more is paid out than it held"**: the cable's joint pays out more than is on the drum or
  carousel. Type a bigger **On it at start (m)**, or pay out less.
- **"Overfills: … m more than it holds"**: hauling in winds more onto it than fits between the flanges or in the
  carousel.
- **Build & play** says it too when the drum runs empty or overfills somewhere in the animation, or when a
  fleet angle is too big.

**Good to know**

- The tick box in the list switches a drum or carousel off: the coil shows as in the CAD file again, nothing
  turns with the cable and the cable starts where it is drawn in the CAD file. Switch it on again and all is back.
- **−** takes it off the list (the joint the app made for it goes too); the arrow button selects its part.
- The layer being paid out is drawn again at every frame; each full layer under it is drawn once and only shown or
  hidden as the payout reaches it, so even a carousel of 40 km costs little per frame. The cable on the drum has the
  cable's look, its stripes or strands running on from layer to layer, but they stand still on the drum.
- The web 3D model (5 Scene & Render) shows the layer being paid out and, under it, one solid for the full layers
  (the whole coil as cable would make the page far too big).
- The turn of the drum, the level wind and the arm are worked out once, as a table with one piece per layer (a few
  per turn on a carousel): they work in the render queue and with scripts switched off, like every joint.
- The clash check (6 Animation) leaves the CAD coil out.

