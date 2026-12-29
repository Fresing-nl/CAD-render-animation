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

**Good to know**

- The water moves in a piece round the part's whole way. When that way is very long, the cells get coarser first; if it
  is still too long, only a part of it moves, and a line at the bottom of the panel says how much.
- A hidden or faded part moves no water, nor does one in a hidden collection. A renamed part keeps its tick.
- When you edit a part, its movement or the length of the film, the water is worked out again by itself a moment later.
- A part that changes its shape in the film (it grows by a modifier) moves the water with its largest shape; the panel says so.
- The project keeps your choices only, not the water: it is worked out again when you open the project or start a render.
  Pictures and videos from the render queue show the same water as the view.
- Changing the river afterwards is fine: the water is worked out again on the new one.

**What it does not do.** It is made to look right. **It is no calculation**: don't read forces, levels or flow from it.

- At a **waterfall** the water stays as it is drawn; the panel says so.
- The surface has one height at each place: no wave that breaks over itself, no water flowing over a deck, into a tank or
  out of a bucket. Drops are drawn on top.
- **Moves the water** alone leaves the part where it is. To make it bob or drift, use [**Let it float**](#let-it-float).
- Parts thinner than 2 cm move no water, and one much smaller than the cells only a little.
