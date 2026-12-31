<a id="camera-moves"></a>
### Ready-made camera moves

<img class="panel" src="img/panel_6_camera_moves.png" alt="A Ready-made move step: an Orbit of 180 degrees, seen from high up">

Thirteen camera moves you pick by name. Each one fits itself to the machine, from a small jig to a ship: the machine stays in
the picture, and the camera stays above the floor, the quay, the water or the hills.

There are three ways in:

- **The + menu** in **6 Animation**: **Camera moves ▸** and the move's name. The step goes in at the playhead.
- **Right-click a part** in the view: **Fly around this** (an Orbit round it), **Push in to this** or **Follow this**. The step goes in
  at the playhead; with no animation yet, one is made.
- **A Camera step's box**: **Ready-made** shows the moves as pictures, each with the way the camera takes; the picked
  one is marked.

<img class="shot" src="img/camera_tiles.png" alt="The ready-made moves as picture tiles, the picked one marked">

1. Add a move one of these ways.
2. These are the moves:

   | Move | What the camera does |
   | --- | --- |
   | **Orbit** | goes round the machine or a part at one height and one distance |
   | **Loop** | goes once round at an even speed and starts again without a jump |
   | **Push in**, **Pull out** | goes from the whole machine towards a part, or back |
   | **Crane up**, **Crane down** | rises from eye height to above the machine, or sinks to eye height |
   | **Hero** | low and close with a wide lens: the machine towers over you |
   | **Slide** | slides past the machine on a straight track |
   | **Top-down**, **Side to top** | from straight above down to the side in one arc, or the other way |
   | **Fly-over** | flies over the whole machine from one end to the other, along its long side |
   | **Follow** | goes along with a part or a vehicle that moves, a little late, and catches up softly |
   | **Focus pull** | stands almost still: a near part is sharp first, then one further away |

3. Set its options (**Height**, **Distance**, **Way** …). You only see the ones the move has. When the animation is built,
   the camera follows at once – no new Build. The degree buttons under **Turn** set the usual turns.
4. **Build & play**.

- **Sliders**: **Height**, **Distance**, **How close**, **How high**, **How far**, **Lag**, **Turns sharp** and **Speed** are
  sliders: drag them, or double-click to type a number. The small arrow at the end of the row has the ready choices, such as Close,
  Normal and Roomy; picking one sets the slider to it. For a move with **Height**, open that row’s arrow and pick **Person’s eye** for a camera 1.7 m above the ground.
- **From side**: where the camera starts, seen from above (-90° = the front). Turn the view to where you want it to start
  and click the eye button. The arrow beside it goes back to the move's own side.
- **A part** (Orbit, Loop, Push in, Pull out): select a part or a subassembly and click **Use selected**. The camera then goes round that part, or in on
  it, and goes along when the part moves. The **X** takes the whole model again.
- **Follow** needs the part it goes along with: pick it the same way, or right-click it and choose **Follow this**. **Goes along**
  sets it beside the part or behind it (a vehicle: behind, by itself), **Lag** how many seconds late it is. The camera stays above the ground.
  In sharp bends it cuts the corner, so the picture stays calm.
- **Focus pull** needs two parts. Select the near one and click the first **Use selected**, then the far one and the second.
  **Turns sharp** says when, as a share of the step: 50 % is half way. The camera looks for a place from where both are seen. When something
  else stands in the way, turn the view and click the eye button at **From side**. The blur shows in a render, or in the view with
  Rendered; the steps around it keep the blur they had. A camera without perspective has no blur: the last row says so.
- **The last row** says how the move comes out: "Stays in the picture", or what to look at – for example that the camera comes close to
  the machine, or that the part is gone after a model update (then the move shows the whole model). Rest the mouse on it
  for the whole sentence.
- **Speed** sets the length: 200 % is twice as quick, 50 % half as quick. Quick, Normal and Calm are under its arrow. A big machine gets a little more time. Type a **Duration** of your own
  and it stays as you typed it, whatever you change – until you change the Speed. A new length needs a new Build, like any other step's.
- **Blend in (s)**: 0 cuts to the move; more lets the camera glide into it from where it was.

The step keeps your choices, not the way itself: after a model update the next Build makes a move that fits the new
machine. It also fits the shape of the video (16:9, 1:1, 4:5, 9:16). **Back to a plain Camera step** is at the end of the
list.

<a id="camera-shake"></a>
**Shake**: every camera step – also a plain Cut to, Move to or Fly a path – can tremble a little, as if somebody holds
the camera. **Shake**: **Hand-held**, **Walking**, **Vehicle** or **On deck**; **Strength**: how far it
trembles (1 is as in a film, 2 twice as much); **Shake speed**: how quickly (2 is twice as quick, 0.5 slow and lazy). Both are sliders. It
comes and goes softly, and it is the same at every Build. A **Loop** still starts again without a jump. After a **Cut to** it goes
on until the next camera step. **None** is the still camera.

**Move to, in an arc**: a Camera step **Move to** flies in a straight line, so the machine grows half way when the two
cameras stand on different sides. Tick **In an arc** and the camera goes round the machine instead. All of the machine stays in the picture on the way.

