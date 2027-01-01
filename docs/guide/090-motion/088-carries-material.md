<a id="carries-material"></a>
### Carries material: fill a bed, tip it, pour it

A dumper's bed, a bucket, a hopper, a mixer's drum or a tank can carry sand, gravel, concrete, water and more. It lies there,
rides along, and runs out by itself when the part tips or its flap opens.

**It looks right, but it is no calculation.** Never read a weight, a force or how safe a load is from it.

<img class="panel" src="img/panel_carried.png" alt="Carries material: the list of parts with what is in them, the picked part's material and how full it is, the flap that shuts it, the bar that says how many pictures are worked out">

**Fill a bed**

1. Click the bed in the view.
2. In 4 Motion > **Carries material**, press **Carries material**. The view shows the room it found in green, and the panel says how
   much goes in. A tailgate beside it is found too.
3. Is it right? Press **Use it**. If not, pick another **It is a**, or click the flap and press **It shuts it**. Is the bed made
   of loose plates? Use **All of …** for the whole sub-assembly.
4. Pick the **Material** and how **Full** it is. 100 % is heaped up; water goes up to the edge.
5. Drag the slider of the bed's joint in 4 Motion > Joints: it slides, and runs out where it can.
6. Press **Build & play**. A bar counts the pictures that are worked out. After that you can jump to any moment.

<img class="wide" src="img/render_carried.jpg" alt="An invented excavator lets sand go over a dumper's bed, beside it a mixer pours concrete down its chute into a formwork">

Up to 50 parts carry something at the same time. What runs out of one falls into the next when that one is in the list
too: a bucket into a bed, a drum into a formwork. What falls beside lies on the ground: on the live ground, the terrain, the
seabed or the floor. **Floor's height** says where the floor is when your scene has none of these; the arrow beside it measures it
under the machine.

To follow a single scoop, start the bed at **0 %**. Curl the bucket before you swing it and open it over the bed.
Give the swing more time if too much flies over the rim. Wet sand falls in clods. On a slope, smaller pieces can
break away and roll farther down. A little sand can stay on the steel after tipping.

A part says what it needs when something is missing. A drum needs a joint that turns it. A flap opens when its own joint moves it.

**By hand or in a film.** What you tip by hand stays until you close the project, and **Ctrl+Z** puts it back. **Fill again** fills
every part as set in the list; another **Material** or **Full** fills that part again. Move the floor or switch the live ground on, and
what lies in the parts stays, but the heaps beside them are gone. For a render from the render queue, make it an animation.

<a id="carries-material-kinds"></a>
**The materials**

| Material | How it behaves |
|---|---|
| Dry sand, grain | Run easily and lie down in a flat heap |
| Gravel, rubble | Roll out in stones; rubble in big lumps |
| Wet sand, clay | Stand steep, slide out in lumps, some stays behind |
| Mud, fresh concrete | Flow. Concrete is wet and shining and runs down a chute |
| Asphalt, wood chips, snow, rubbish | Slide out in one mass or in light pieces |
| Water | Stays level when the part tips and runs over its lowest edge |

- **A bucket that digs:** pick the bucket in the list and tick **Digs**. It takes the soil out of the live ground, carries it and
  lets it go when it turns over. The ground is made by itself.
- **A mixer's drum:** turning one way it mixes, the other way it empties. **Empties** says which way. A drum filled above its mouth
  runs over.
- **A flap:** **Opens** says where the material comes out first. Leave it at **Found by itself** unless it comes out on the wrong side.

<a id="carries-material-steps"></a>
**Fill and Empty in an animation**

In 6 Animation, press **+** and pick **Fill with material** or **Empty of material**. Pick the part, how much, and for Fill the
material and how it comes: **From above** falls into it, **By itself** rises in it. A tipping bed and a turning drum need no Empty step:
move their joints. A lid that no joint moves is opened by the Empty step: what runs out of it, runs out, whatever **How much** says.

**When you render.** Nothing of the material is stored, so the project stays small. The render queue works it out again before the
first picture; the panel says about how long that takes. The same film gives the same material every time.

**Nothing runs out?** Look at the flap: does its own joint open it? The clash check leaves the material out, and a web 3D model shows
the parts empty.
