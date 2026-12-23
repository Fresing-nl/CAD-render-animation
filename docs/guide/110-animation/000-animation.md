<a id="animation"></a>
## 6 Animation – make a video

<img class="panel" src="img/panel_6_animation.png" alt="6 Animation">

An animation is a list of **steps** on a timeline. Steps that overlap in time play together.

1. Make the joints and poses first (4 Motion), and a saved scene to start from (5 Scene & Render).
2. Click **+** next to the animation list. Double-click its name to rename it.
3. **Start scene**: the saved scene at the first frame (the one made last is at the top of the list). **Frame rate**:
   25 fps is usual in Europe.
   **Hold at end**: how many seconds the last picture stays.
4. Add steps with **+** next to the list of steps and pick the kind of step. A new step starts **after the one
   above** it, and moves along when that one gets longer (see **Steps that start together** below); type a time
   in its grey **Start** and it starts then:

    - **Move joint**: a joint goes from where it is (or **From** a value) **To** a value. A new one takes the first
      joint no step moves yet (in 4 Motion's order); when every joint has a step, the joint selected in 4 Motion.
      A **To** beyond the joint's limits is said on the step's **Limits** line in red ("To 400° is beyond them: it
      stops at 38°") – Build stops the joint at its limit. Any other step that asks a joint for more than its limit
      (Go to pose, Lead motion, Run G-code program) says it after Build at the bottom of its box: **"Clamped by the
      joint's limit at 10 mm – the step takes 'X' to 20 mm"**; for a program also the line it happens on and **"The
      machine's travel check: CNC machine > Machine"**. The joint's own Angle / Distance row in 4 Motion shows
      **Clamped** too. The step list shows a step that lasts **To the end** with the film's hold after it ("0–4 s ·
      1 s hold" in a 5 s film).
    - **Go to pose**: everything moves to a saved pose.
    - **Camera**: **Cut to** a camera, **Move to** a camera (a smooth flight) or **Orbit** (turn around
      the model by an angle); **Ride along** a moving part, **Fly a path** through points, or **Watch part**
      (see **Camera that rides along, flies a path or watches a part** below). The first Camera step of an
      animation cuts to the camera you look through (a film opens on a view); the next one cuts too, to the camera
      you look through then – or, when that is the one before, to the next camera in the camera list. Pick **Move to**
      for a flight from one to the other.
    - **Show** / **Hide**: a subassembly appears or disappears (select it, then **Use selected**).
    - **Fade out** / **Fade in**: a subassembly fades away (or turns X-ray) or comes back, over the
      step's duration (see **Fade a housing away** below).
    - **Run motor**: a motor turns at a speed (**Speed (rpm)**; a slide joint: **Speed (mm/s)**) for
      the step's duration. Joints that follow it move along (see couplings in 4 Motion).
    - **Move cylinder**: a cylinder's rod goes from where it is (or **From** a stroke) **To** a stroke;
      the arm moves with it. It takes the cylinder selected in 4 Motion > Cylinders. With
      **Constant speed** the rod moves at an even pace, as a real cylinder does.
    - **Lift height**: a scissor lift's platform goes from where it is (or **From** a height) **To** a
      height (pin to pin); every arm follows. It takes the lift selected in 4 Motion > Mechanisms.
    - **Run G-code program**: the CNC machine runs a program (see **Run a CNC program** below). Its
      length follows from the program.
    - **Assembly sequence**: a subassembly comes apart part by part, fasteners first, or goes together (see
      **Take a subassembly apart** below). Its length follows from the number of parts.
    - **Back to CAD**: every joint goes back to where the CAD file has it, and moved parts back to their places,
      over the step's duration (see **Back to CAD** below).
    - **Weather & time**: the weather and the time of day change over the step – day to dusk, the rain
      starting, the fog lifting (see **Weather & time** in 5 Scene & Render).

5. For each step: **Starts** and **Lasts** with their times in seconds, **Motion** (**Smooth** = slow start and
   stop, **Constant speed**, **Slow start**, **Slow stop**) and a **Label**. Untick a step to leave it
   out. The arrows change the order; the copy button copies a step (the copy starts when the original
   ends). A step for a joint that follows another joint is red: pick the joint it follows instead.

