<a id="camera-path"></a>
### Camera that rides along, flies a path or watches a part

<img class="panel" src="img/panel_6_camera_ride.png" alt="A Camera step Ride along: rides on the boom, Keep level ticked">

<img class="panel" src="img/panel_6_camera_path.png" alt="A Camera step Fly a path: a path through the saved cameras, looking at the trolley">

In **6 Animation**, click **+** beside **Steps** and choose **Camera**. **Ride along**, **Fly a path** and
**Watch part** are on the second row of the step.

- **Ride along**: the camera sits on a part and moves with it – on the carriage while it cuts, at the boom tip,
  on the vessel. Select the part (click it in the view, or pick it in 2 Structure), then **Use selected**.
  It rides from where the camera is when the step starts; to put it somewhere else on the part, save a camera
  there first (with the model as it stands at the start) and pick it as **Seat camera**.
  **Keep level**: the camera stays upright when the part tilts or rolls (a vessel at sea, a boom that lifts); it
  still turns with the part seen from above. **Look**: **With the part** keeps its view on the part; **At a part**
  turns it so another part stays in the middle of the picture.
- **Fly a path**: the camera flies along a smooth curve through points, at an even speed.
  **Make path from saved cameras** puts a point at every saved camera (5 Scene & Render > Camera), in the order
  of that list. Or fly the view to a spot and click **Add this view**, then the next spot, and so on (the minus
  removes the last point, the bin all of them). The path shows as a thin line in the view – never in pictures or
  videos. **From where it is** (on) starts the path where the camera is, so it never jumps. **Look**:
  **Ahead** (like a drone), **At the model** or **At a part**. A new path is flown at an even speed; tick
  **Slow start** and / or **Slow stop** for a gentle start or stop over **Ramp (s)**. **Closed loop**: the path
  runs on from its last point back to the first and closes smoothly, so the camera goes round and round without a
  jump (an orbit of a whole turn made a curve gets it by itself). A path needs two points (one with **From where it
  is**): remove points below that and the animation is taken off, with the reason on the message line – add points
  and Build & play again.
- **Watch part**: the camera stays where it is and turns, so the part you pick stays in the middle of the
  picture – a hook, the tool, the carriage.

<a id="camera-curve"></a>
#### Edit the path as a curve

Pick the Fly a path step and click **Edit in the view**: the path's points show as
white dots on its line in the 3D view.

1. Drag a dot: the point moves with the mouse (square to the view). The line follows – and when the animation is
   built, the camera too, at once: look through the camera or play to see it. No new Build is needed.
2. Click on the line to add a point there (drag it right away); **X** over a dot removes it.
3. **Enter** (or a right-click) when done – one step for Undo. **Esc** puts the path back as it was.

**Make it a curve** (under a built **Move to**, **Orbit** or **Ride along** step): the step becomes a Fly a path
step whose path runs through a few points fitted to where its camera went, so you can drag it. It looks at the
model (a Ride along: ahead, or still at its part); change it under **Look**. Each point keeps the zoom (lens) and the
roll the camera had there, so a Move to step that zooms in keeps its zoom. The message line says how close it stays:
"Now a curve through 5 points (within 3 mm, its zoom within 0.0 mm, its roll within 2.5° of the old camera)" – the
roll can differ a little because the curve looks at the model. An **Orbit** of a whole turn becomes a **Closed loop**
("… – a closed loop"): no gap where it closes. A camera that goes round in an **arc** (an Orbit, a ride on a swinging
boom) gets a point every 30° or a little less and stays round: within 0.2 % of its distance until you drag a point. A
curve you made in an older version stays as it was; for a round one make the Orbit step again and click Make it a curve.
Build the animation first – the curve is fitted to the built camera. A
step you leave as it is keeps its own camera motion.

**Blend in (s)**: how long the camera takes to glide from where it was into the step's view (0: it jumps). After
the step the camera stays where the step left it; the next camera step starts from there. With background blur on,
the sharp spot follows the part the camera looks at. Like all steps, they work in the render queue and with scripts
switched off.

