<a id="heavy-transporters"></a>
### Heavy transporters

A **modular transporter** is a flat bed on many wheel pairs. Every pair steers by itself, and every pair has a cylinder that carries its
share. So it takes a ship's section, a tank or a whole machine round a corner, level. 4 Motion > **Heavy transporters** puts one down and
lets it work.

<img class="panel" src="img/panel_transporters.png" alt="4 Motion > Heavy transporters: one transporter in the list, its bed height, its load and the ready ways">

<img class="wide" src="img/view_transporter.jpg" alt="A transporter of two trains takes a made-up ship section round a corner, every wheel pair at its own angle">

**Drive under it, lift it, take it away**

1. Put the thing it should carry on stands, 1.3 to 1.7 m above the ground. The transporter needs that room under it.
2. Hold <kbd>Shift</kbd> and right-click where the transporter should start to place the 3D cursor. Pick a spot at least 20 m
   before the load and in line with it. In **4 Motion > Heavy transporters**, press **Put a transporter down**. In the box
   at the lower left, choose **Lines** and how many trains go **Side by side** (one by default).
3. Select the thing it should carry and press **Add selected**.
4. Press **Drive under, lift, drive away**. Four or five steps come into the animation: a lower bed, the way under it, lifting, and 20 m ahead.
5. Press **Corner left** or **Corner right** for a corner of 90°, and **Set down and drive out** when there are stands at the new place.
6. Press **Build & play**.

All of these are ordinary steps in 6 Animation. Drag a path's points in the view as with every [drive along a path](#drive-path).

**How it goes along a path**

Click a dot of its path. In 4 Motion > **Drive along a path**, **How it goes** says how the lines steer from there to the next stop:

| Choice | What happens |
| --- | --- |
| All lines steer | Front and rear lines steer opposite ways. The tightest way round a corner. |
| Rear lines straight | The rear lines stay straight, as with a truck: its end swings out less. |
| Crab | It keeps looking the same way and goes slantwise. |
| Sideways to the left, to the right | It goes along the path with its side ahead. |
| Round a point | It keeps its angle to the path: on an arc it goes round the arc's middle, whichever side looks there. |

**Turn on the spot at the end** turns it round its own middle. Before it goes another way it stands still and turns its wheels over.

**The bed**

- **Bed height**, **Front up** and **Left up** set how it stands at the start. A **Bed** step in 6 Animation changes them during the film.
- A Bed step's **Load** says what happens: **Takes the load** lifts what lies over the bed as soon as the bed touches it. **Leaves the load** lets it stand
  on what is under it. **Keeps it** only moves the bed.
- Only what stands on the bed goes along, and what stands on that. Build names what stays behind, even if the bed goes away empty.
- Bring the bed up level. When it leans as it comes up, it touches the load at one end first and lifts it so; a Build says at which end.
- Over a ramp or rough ground every arm finds its own height and the load stays level. A cylinder has 70 cm in all: when a line cannot reach the
  ground, a Build says so, for example "line 14 runs out of stroke at 23 m". Make the slope gentler, or allow a lean in **May lean** when the message names one that helps.
- Before a kerb or a quay edge the bed begins to rise or sink in time, so the load does not jump. A step higher than 0.45 m is too much for the
  wheels: the Build says where, put a ramp there.

**Onto a ship or barge**

1. Pick the ship or barge under **Ship** and the plate between quay and deck under **Ramp**.
2. **Goes down** is how far the ship sinks when all lines are aboard. 0 = its ballast keeps it at its height.
3. Press **Onto the ship**. The ramp hinges with the deck, the load stays level.

**Two transporters under one long load**

1. Put both down in line and give them the same **Bed height**.
2. Click the second one in the list and pick the first one under **Goes along with**.
3. Give the first one the load and its steps. The second one needs none.

- A load on one bed counts there alone. A load across both counts more on the bed nearer its middle.
  Picking the same thing on both lists counts it once.
- Ahead, the second one follows on the same way. Going back it leads, and the first one follows. Sideways and round a point they move as one.
- The two keep their distance on the load, and both beds make one plane, so the load lies on both. It turns only when they turn.
- On a ramp the load stays level as far as the stroke goes. When that is not enough, a Build and the panel say which line hangs, where, and by how
  many millimetres. Then make the ramp gentler, or allow a lean in **May lean** of the first one.
- In a bend that is much tighter than the load is long, the second one cannot stay on the way. A Build says where it comes off it: make that bend wider.

**Good to know**

- It drives at walking pace, slower with a load: about 1 km/h with all it can carry. A step's length is the time the way takes.
- **Weight** is what the load weighs in all. At 0 it is estimated from the shapes and their materials (steel where nothing is set). Resize the load and
  the estimate changes in the panel and on the next Build. A weight you type stays as entered. With several things on the beds,
  the app divides a typed total in proportion to their estimated weights.
- Two under one load have one **Weight**: the panel shows it for both, and it belongs to the one in front. A weight you typed for the second one before
  it went along does not count; while the shared weight is 0, the panel and a Build say so.
- A load with a modifier (Array, Mirror and others) or a shape key is weighed as it stands there, with all its copies.
- A thing drawn as open faces, such as a plate without thickness, counts as 10 mm thick, however you scale it. When it is thicker in real life, type the **Weight**.
- After you move or resize a load, move a bed or change **Weight**, the panel says **Checking the load…**.
  The tonnes per line and top speed appear again automatically when the check finishes.
- The panel names the transporter with the most tonnes per line, including its own weight. Before a pickup it uses
  the beds’ starting positions. Build checks which beds actually carry each thing and warns for each bed over its
  limit. The panel keeps the highest reading through the film, even after the load is set down.
- Joints, hoses and cables on the load stay with it.
- The tonnes in the panel are an estimate that looks right; this is no transport plan.
- **Remove** (the minus beside the list) takes the transporter and its paths out of the scene. The load stays. A model that
  [Carry my model](#carry-my-model) lifted goes back to where it stood.
