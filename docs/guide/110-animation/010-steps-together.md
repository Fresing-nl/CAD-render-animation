<a id="steps-together"></a>
### Steps that start together and last to the end

<img class="panel" src="img/steps_together_crop.png" alt="Starts With above, Lasts To the end">

Click a step in the list in **6 Animation**. **Starts** and **Lasts** are below that step’s own settings.

- **Starts**: **After above** – when the step above it ends (a new step starts so); **With above** – together with
  the step above it, so the two play at the same time; **At a time** – at the time you type; **From state before** –
  when the last step before it that moves the same ends, wherever that one stands in the list: a camera after the camera
  before it, the boom after the boom. Make that one longer and this one moves along.
- **Lasts**: **Own time** – the time you type; **To the end** – from its start to the end of the last other step (the
  whole animation); **As above** – as long as the step above it; **At real speed** – as long as the real machine needs
  (below).

A time set by a choice is grey: it shows the worked-out number and follows by itself. **Type a time there anyway**
and the step takes it: Starts changes to **At a time** (Lasts to **Own time**) by itself – no click on the choice
first. Make the lift longer and the
step after it moves later, and a camera that lasts **To the end** rides to the new end. Your own changes to the
camera's keys stay at the next Build, as when you type a new time. "The one above" is the nearest step above that is
on and does not last to the end – so a step under a riding camera still follows the lift above the camera.

Example (the test crane): a **Move joint** step for the boom, then a **Camera** step **Ride along** on the boom with
**Starts: With above** and **Lasts: To the end**. Make the boom step 3 s long and press **Build & play**: the camera
rides on the boom to the last frame.

Projects made before version 0.2.375 open with every step **At a time** and **Own time**: nothing moves by itself.

<img src="img/steps_together.jpg" alt="The whole window at 2560 px: the crane, and 6 Animation with a camera step that starts with the boom and lasts to the end">

<a id="real-speed"></a>
#### As fast as the real machine

<img src="img/real_speed_crop.png" alt="Left: a step that lasts At real speed with Motion Machine, the line under it names the seconds and the joint; right: a step of 1 s that is faster than the machine, with its amber mark">

Tell the app once how fast the machine's joints are, and the steps can take as long as the real machine would.

1. **4 Motion > Joints**: pick a joint and type its **Real speed** (°/s for a joint that turns, m/min for one that
   slides). The small arrow beside it has **usual values** – boom, slew, rotary axis, hinged door, hoist, machine axis,
   sliding door – to start with; your machine's data sheet counts. 0 = not known. Cylinders, mechanisms and lead motions
   work theirs out from the joints they move.
2. **6 Animation**: on a step choose **Lasts: At real speed**. The slowest joint sets the time and the others arrive with
   it. Another pose or another speed changes the length at once, and the steps that follow it move along. Joints without a
   speed, and parts you moved by hand, arrive with the rest.
3. **Motion: Machine** moves as a real drive does: it speeds up evenly, keeps its speed and slows down evenly. **Ramp (s)**
   is how long each of the two takes: 15 % of the step until you type a time (type 0 to go back to that).

For a turn of 28.6° at 20 °/s the boom needs 1.43 s at a steady speed and 1.68 s with the usual 15 % ramps.

The line under the step says **At real speed: 1.68 s (Boom)**. It turns amber only if the step is more than half a frame
too short. At 25 frames a second, 1.67 s still passes. At 1.66 s you see **Faster than real: Boom needs 1.68 s**.
You can still use that time. Without a known speed the line is not there.

The other motions have a faster moment in the middle than a steady move: **Smooth** needs 2.25 s for the same boom. A
**lifting plan** (Lifting > Propose) takes the crane's Real speeds too, where you gave them: its steps are then never faster
than the crane.

<a id="steps-on-the-time-line"></a>
#### Steps on the time line

<img src="img/step_bars.png" alt="The time line under the 3D view: the crane's steps as bars – the boom going up in the app colour, the trolley running out after it in grey">

The time line under the 3D view shows the animation's steps as bars, from each step's start to its end, with its
name. The step selected in 6 Animation is in the app colour, the others grey; a step that starts **With above** is a
little lighter. Steps one after another share a row; steps that play at the same time get rows of their own. Hold the
mouse over a bar to see its name, start and length.

- **Move a step:** drag its bar. Hold **Shift** to make its start or end jump to another step's start or end. A step
  that started **After above** or **With above** starts **At a time** from then on; the steps after it that follow it
  move along.
- **Make it longer or shorter:** drag the bar's right end. A step that lasted **To the end** or **As above** gets its
  **Own time**. A G-code step lasts as its program and an Assembly sequence as its parts – their ends say so.
- **Play only this step:** drag the small light handle at the bar's left end. The frame follows the mouse inside the
  step, and only that step moves; the other steps (and the animation camera, for a step that is not a camera step)
  stay as they were when the step began. If you drag quickly, each redraw shows the latest frame you reached.
  Let go to see the whole animation at that frame. Before a Build – or when steps
  changed after it – the handle shows the plain frame inside the step.

A press on a bar also selects its step in 6 Animation. **Esc** while dragging puts it back; **Ctrl+Z** undoes a move.
A built animation is built again at once, and your own keys go along with their steps; when that would move keys you
set with I, press **Build & play** (it asks first). A click anywhere else on the time line does what it always did.

**6 Animation > Steps on the time line** switches the bars off.

<a id="more-rows"></a>
**More rows.** The app's time line is low, so not every row fits. Press **More rows** in the time line's header, beside **Add**: it becomes
high enough for a row per track – labels, cards and music too –, at most half the window. The same button then says **Fewer
rows** and puts back the height the time line had.

- The app keeps your choice, for every project and the next start.
- Do you drag the time line's top edge yourself? Then that height stays, until you press the button again.
- A time line that is folded to its header opens as well. When it is gone altogether, press **More rows on the time line** in
  **6 Animation**.
- The button is grey while the film plays, during a build or a render, and in the Client view.
- When a film has more rows than half the window can hold, the time line says how many steps there are: drag its top edge up.

