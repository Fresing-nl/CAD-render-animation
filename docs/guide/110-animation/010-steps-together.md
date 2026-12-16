<a id="steps-together"></a>
### Steps that start together and last to the end

<img class="panel" src="img/steps_together_crop.png" alt="Starts With above, Lasts To the end">

Each step has two choices beside its times, so you rarely type a time:

- **Starts**: **After above** – when the step above it ends (a new step starts so); **With above** – together with
  the step above it, so the two play at the same time; **At a time** – at the time you type.
- **Lasts**: **Own time** – the time you type; **To the end** – from its start to the end of the last other step (the
  whole animation); **As above** – as long as the step above it.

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
  stay as they were when the step began. Let go: the whole animation shows again. Before a Build – or when steps
  changed after it – the handle shows the plain frame inside the step.

A press on a bar also selects its step in 6 Animation. **Esc** while dragging puts it back; **Ctrl+Z** undoes a move.
A built animation is built again at once, and your own keys go along with their steps; when that would move keys you
set with I, press **Build & play** (it asks first). A click anywhere else on the time line does what it always did.

The app's time line is short: when not every row fits, it says **Drag the time line's top edge up to see all … steps**
– drag the line between the 3D view and the time line upwards. **6 Animation > Steps on the time line** switches the
bars off.

