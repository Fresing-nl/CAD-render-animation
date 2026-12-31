<a id="ready-joints"></a>
### More kinds: a ball, a universal joint, a screw …

<img class="panel" src="img/panel_4_ready_joints.png" alt="4 Motion > Joints: a hook's ball joint is one row; under it its three sliders and Turn by hand">

Some joints are really two or three moves together. **More kinds…** (4 Motion > Joints, under Add rotate joint) makes them
from one to three clicks. Each is **one row** in the joint list, with its sliders in the box under it.

| Kind | First select | Then click | Its sliders |
| --- | --- | --- | --- |
| **Ball** – a tow hook, a hanger, a lamp arm | what moves | the ball, or the socket | tilt 1, tilt 2, turn |
| **Universal** – two shafts at an angle | – | the first shaft, the second shaft, the cross between them | shaft |
| **Screw** – a spindle, a jack, a clamp | – | the spindle, then its nut | turn |
| **Cylindrical** – a shaft in a bush, a drill | what moves | the shaft, or its hole | slide, turn |
| **Flat** – a part on a table | what moves | the face it lies on | slide 1, slide 2, turn |
| **Pin in a slot** – a link, a latch | what moves | the pin, then the slot | slide, turn |

1. For a kind with something under "First select": click what should move.
2. Press **More kinds…** and the kind. The line at the bottom of the window says what to click; the face under the mouse
   lights up. A click on a wrong face says so and asks again. **Esc** stops.
3. The new row stands in the list. Click a slider's name (**Tilt 1**, **Turn** …) to pick it: CAD, Min, Max, Key, Limits,
   Real speed and Follows below are about that one.

Rename the row by a double-click on its name, **−** removes all of it. Poses, animation steps, lead motions, copies, **Use
this set-up on…**, a model update and the web 3D page work as with any joint; there the sliders are called "Hook: tilt 1",
"Hook: turn" and so on.

**A ball turned with the mouse.** Press **Turn by hand** and move the mouse: the part turns with it, any way and as far as
you like. **Ctrl** rolls it about the way you look, **Shift** goes slowly, a click keeps it, **Esc** puts it back. The mouse
never gets stuck. The three *sliders* do have one odd place, as every machine with three axes: with **tilt 2** at 90° tilt 1 and
turn do the same thing. And in an animation each slider goes evenly from one value to the next, so between two far
positions the part may swing a little beside the straight way: add a step in between.

**A universal joint turns unevenly, as a real one.** The second shaft runs ahead and behind the first twice a turn: at 25°
by 2.8°, at 45° by nearly 10°. The app works that out for the angle the two shafts are drawn at. Has the first shaft a joint
already (a motor)? Then that one is used, and the universal joint follows it. Two shafts at more than 60° are refused.

**A screw.** The app takes the usual pitch for the spindle's size; type the real one under **Pitch (mm)** and pick **Right-hand** or
**Left-hand**. **Moves** says what goes: **Both** – the spindle turns and the nut slides (a machine's spindle); **Spindle** – it
turns through a nut that stands still (a jack); **Nut** – it turns along a spindle that stands still.

**A pin in a slot** gets its ends from the slot: the pin stops there. The slotted part may be the one that moves.

**What moves, and what it sits on**: the fold **Set-up: what moves**. **The joints it is made of** shows the ordinary joints
inside. **Take apart** there makes them ordinary joints with a row each, for when you want to change an axis or their
order; nothing moves. Only Undo puts them together again.

**Find joints…** proposes a ball by itself when a ball sits in a socket of the same size. A screw it does not: threads are
mostly drawn as plain rods, and a plain rod in a nut looks like any shaft.

