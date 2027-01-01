<a id="let-it-float"></a>
### Let it float

<img class="panel" src="img/panel_5_let_it_float.png" alt="Let it float">

A container, a buoy, a pallet, a boat: anything can lie in the water and ride on the waves you see. It lies as deep as its
weight makes it, rises, tilts and turns with the waves, and drifts with the wind and the current. A thing that is too heavy
sinks to the seabed.

1. Pick the **Open sea** in Background & surroundings.
2. Right-click a part, a sub-assembly or a prop in the 3D view > **Let it float**. Or select it and press **Let it float** in
   **5 Scene & Render > Let it float**. It lies in the water at once; drag the time line and it follows the waves.
3. **Build & play**: now it really floats – it bobs, leans, turns and drifts.

Click a thing in the list to see its settings below it. The **×** beside the list takes the picked thing out of the water.

- The line under the list says how it lies: "Lies 0.80 m deep, 1.79 m above the water", or that it **sinks**.
- **From its material**: its weight is its size times what its material weighs (3 Looks). A prop for scale has the weight of
  the real thing: the container is half loaded, 12,300 kg. **Typed**: you type the weight, with everything in it.
- **Watertight**: no water gets inside, so everything its outside closes in keeps it up. Tick it for a box, a tank or a
  boat made of plates.
- **In the water**: it floats from the first picture on. **Let go later**: it first goes with what carries it – a crane's
  hook, the deck, its own steps – and is let go at the moment you type (**Let go at**). **At the end of the picked step**
  takes that moment from the step picked in 6 Animation, for example the one that lowers it.
- **Line**: keeps it near its place, like a buoy: it drifts no farther than this. 0: it drifts freely. The line is not drawn.

**Foam and wet band** draws a small ring of foam round each thing and a dark, wet band just above the water. If more than
80,000 triangles of one thing reach below the top of the band, only its band is left out. With more than 20 things
the app leaves out both the foam and the bands. Deleting a floating object removes its foam and wet band too.
**Undo** brings all three back.

The line at the bottom says what the film costs in the project ("4 things: 889 keys, 64 kB"). When you change the sea, the
weight or the moment it is let go after a Build, it says so: press **Build & play** again. The same settings always give the
same film. **Take it out of the water** (the cross beside the list, or the right-click menu) puts the thing back where it
stood.

Good to know: the waves move the thing, but the thing does not change the waves. A person cannot float.

<a id="float-hits"></a>
#### Bumped and rocked by ships

When you **Build & play**, what floats bumps into what is in its way: a ship that sails past, a quay, a pile, a platform's
legs, the other things that float. It is pushed away and turns as its weight and shape make it; it does not sink into a
hull. A container let go over a quay lands on it. Nothing to set up: every part and prop that shows counts.

- **Bumps into things**: untick it, and everything floats through everything.
- **Rocked by passing ships**: the waves a sailing vessel makes lift and rock what lies beside her way. The closer and the
  faster she passes, the more. Untick it, and only the sea's own waves move things.

Try it: put a container in the water, give a vessel a line past it (**Vessel motion**), **Build & play**.

The Build tells you when something is not right:

- *"lie in each other at the start"*: the thing was put inside a ship or another thing. They pass through each other until
  they are clear. Move one of them.
- *"is squeezed"*: a ship leaves less room beside the quay than the thing needs. It stays there and lies in the ship's side
  for that moment; it is not flung away. Give the ship another line.

Good to know: a ship is never pushed back or slowed down, however heavy the thing is. Hoses, cables and tracks are not
bumped into, nor is a part that tilts more than 20° in the film, such as a boom. The things that float are taken as full
shapes: nothing falls into an open boat.
