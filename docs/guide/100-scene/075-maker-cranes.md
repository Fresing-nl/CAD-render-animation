<a id="maker-cranes"></a>
### Workshop: an overhead crane that follows the hall

<img src="img/maker_crane.jpg" alt="Inside the made-up hall: a yellow 10 t overhead crane on brackets along the walls, its hook over the test mill">

**More**, step **6 Cranes** – **Add crane** puts an overhead crane in the room chosen beside the button (the largest one
at first): a runway along the room on its columns, or on brackets on its walls, as wide and as high as the room lets it
be. Its size follows the room – 5 t with one girder up to 12 m span, else 10 t with two. When the room's lamps hang in
the crane's way they are raised above it. The **Overhead crane** tick on the Simple page does the same.

**The crane and the doors.** The app checks the runway, its brackets and columns, and the crane over its whole travel
against every door: shut, open and on the way. A roller door needs room for its roll above it, a sectional door lies
under the roof when it is open, a gate swings into the hall. When something is in the way, the line under the buttons
says what, and how much height stays free; it says **Fits.** only when all of this was checked. The brackets step aside for a door
or a window by themselves. On the Simple page the app finds a way that fits by itself, in this order: the runway across
the hall on the other two walls, the hall higher (never when you typed the eaves height), the doors in the end walls. The line on the page
says what it did.

<img src="img/maker_crane_step.png" alt="The Surroundings maker's step 6 Cranes: Add crane, the crane's row and its settings, the line that says it fits">

Each crane has a row; pick one there, or with **Pick** by a click inside its runway in the view, to change:

- its **Name**, **Capacity**, **Girders** and how low the hook goes;
- its **Room**, and the rail's height: **As high as fits**, or untick it and type one;
- what carries the runway, and in a room with a grid of columns the bay it runs in;
- **Along the hall** or **Across**: which way the runway runs. Across, it hangs on the other two walls – use it when it
  would cross a big door. The bridge gets longer, so the hook may stay lower;
- **Control** (a pendant, or radio with the remote standing in the scene) and the **Walkway**;
- **Load swings**: None, Calm or Lively – how much the hook swings in a film when the crane stops, see [Loads that swing
  on the hook](#load-swings);
- the colour of the bridge, trolley, hook block and runway: the search button, then a few letters or the RAL number.

**The crane follows the hall.** Higher eaves raise the rail, a moved corner changes the span; the crane keeps its
joints, its moves and what you typed. While you drag a corner it stands still and fits itself when you let go. The line
under the buttons always says whether it fits, or why it cannot stand – a crane that no longer fits is hidden, and
comes back when the hall is big enough again. Every change is one Ctrl+Z.

**Second crane** puts another on the same runway: it waits at the far end. **Add crane** in a room that has a crane does
the same; when no more fits, it says why. **Remove** takes the picked one out. A yard
(a room without a roof) takes no crane.

**Lift and move** makes the crane's move for you: the hook goes up just inside the room's largest door, travels at its
highest and comes down half a metre over the machine's middle. **Play** and the slider under the button move it right there; it
is also a lead motion under **Lead motions** in the top bar, and plays in an animation with a *Lead motion* step in
[6 Animation](#animation). With two cranes on one runway a red sentence under
the buttons says when this motion would run into the other crane: set that crane's *Bridge* joint back to 0 first. When
the room's lamps hang too low for a crane (after you changed the room), the whole sentence stands at the bottom of the
step with **Set it**, which raises them. The crane's three joints (bridge, trolley, hoist) are in 4 Motion > Joints.
More about the crane itself: [Overhead crane](#overhead-crane).

**The motion follows the hall.** Change the hall, the crane or the machine's place, and the app makes *Lift and move*
again by itself. An animation that plays it is taken off then: Build & play again. A motion you changed yourself stays
as you made it: a line under the buttons says that it was made for the hall as it was, and the button reads **Make
again** – it makes a new one and keeps yours.

**When the hook does not get there**, the button's message and the line under the buttons say so, for instance "It stops
beside the machine, 2.77 m short of its middle: its highest point is 0.59 m below the machine's top". The hook never ends inside
the machine. Raise the eaves or the rail, or move the machine into the crane's reach.
