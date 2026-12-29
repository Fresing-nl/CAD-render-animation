<a id="maker-cranes"></a>
### Workshop: an overhead crane that follows the hall

<img src="img/maker_crane.jpg" alt="Inside the made-up hall: a yellow 10 t overhead crane on brackets along the walls, its hook over the test mill">

On the **Workshop** tab choose **More** and open **6 Cranes**. Pick the **Room** below **Add crane** (the largest room
is picked at first), then press **Add crane** to put an overhead crane there: a runway along the room on its columns, or on brackets on its walls, as wide and as high as the room lets it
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
(a room without a roof) takes no overhead crane: put a [gantry crane](#maker-jibs) there.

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

<a id="maker-jibs"></a>
#### Workshop: jib cranes and gantry cranes

<img src="img/maker_jibs.jpg" alt="A made-up hall from under its roof: an arm on a pillar beside the test mill, an arm on the wall, a gantry crane on two floor rails and a semi-gantry along the back wall">

Besides the overhead crane, step **6 Cranes** has four smaller kinds. Pick one in the list beside **Add crane**, press
**Add crane** and click in the view – it is drawn under the mouse before you click, and the help line says what it would run
into:

- **Pillar jib** – an arm that turns round a pillar: click where the pillar stands.
- **Wall jib** – an arm on brackets: click a wall or a column. On a wall it turns half a round.
- **Gantry crane** – a bridge on legs that runs on two floor rails, in a hall, a yard or on open ground: click the two ends of
  one rail, then where the other rail lies. Nearly straight along the hall becomes straight; hold Ctrl to switch that off.
- **Semi-gantry** – one end on a beam on the wall, the other on a leg: click the wall, then where the floor rail lies.

The app makes it a little lower, its arm shorter or its turn smaller when it would not stand clear otherwise. You can put
down more than one; Esc stops.

**Move it:** with **Pick**, press on the crane and drag. A pillar jib and a gantry go over the floor, a wall jib along its
wall or onto another wall or column, a semi-gantry's floor rail in or out (its span). Esc puts it back. Or type its place on
the page.

<img src="img/maker_jibs_step.png" alt="Step 6 Cranes with a pillar jib picked: the kind beside Add crane, its capacity, reach, height, how far it turns and where it stands">

**Change it:** pick its row. A jib has a **Capacity** (0.25 to 5 t), a **Reach**, the **Height under** its arm and how far it
**Turns**; a gantry its **Span**, **Track**, **Height under**, how far the hook goes **Past the rails**, and whether it runs on
**Rails** or **Tyres**. Colours and **Control** are as for the overhead crane. Up to 1 t a jib has a small chain hoist that always
hangs with its own pendant (**Control** is grey then); above 1 t it has a wire rope hoist.

**The line under the buttons** says what is in the way: a wall, a column, a mezzanine, the roof, the lamps, a door – shut,
open and on the way – or the way of another crane. When two cranes can reach each other it says so on one of them; that is
allowed, you only have to keep them apart in your film. **Lift and move** works for every kind: from the end of its way
nearest the largest door towards the machine, and a red sentence says when this motion runs into another crane as that one
stands now.

The cranes go along when you move their building, and a jib on a wall when you move the wall. All shapes are invented, and
their sizes are rules of thumb: a crane here is a picture, not proof that a real one fits or is safe.

<a id="maker-small-cranes"></a>
#### Workshop: small cranes for a garage or a low room

<img src="img/maker_garage.jpg" alt="The test mill in a garage: two thin tracks under the roof, a slim yellow bridge across them and a small chain hoist over the machine">

An overhead crane needs a room of about 6 m wide and 4 m high. In a smaller one, **Add crane** puts in a **light crane**
that spans the room: two thin tracks under the roof, a slim bridge and a small chain hoist. In a yard without a roof it stands
on its own frame. Where an overhead crane fits you get that one, as always. **Overhead crane** on the **Simple** page does the same.

The list beside **Add crane** has them all, for any room:

- **Light crane** – hangs under the roof: the hook reaches nearly the whole room.
- **Light crane, own frame** – the same on posts: click where it stands.
- **Single track** – one beam under the roof with a hoist on it: the hook goes along one line.
- **Single track on posts** – click where it stands.
- **Gantry on castors** – a narrow gantry you push over the floor: click where it stands.

<img src="img/maker_garage_step.png" alt="Step 6 Cranes with a light crane picked: its what carries it, its hoist, As big as the room lets it, span, track and the line about the roof">

**Change it:** pick its row. **The roof** or **Its own frame** says what carries it. The hoist is **Electric** or **By hand**,
**Capacity** goes from 0.08 to 3.2 t (a gantry on castors: 0.25 to 2 t). With **As big as the room lets it** ticked, a crane under the
roof follows the room when you make that larger or smaller. Untick it, or type a **Span** or **Track**, to choose the size yourself; then you
can also drag the crane with **Pick**. A gantry on castors has a fourth joint: it rolls sideways too.

**A low hook:** the app hangs the crane as high as the roof, its steel and the lamps allow. When the hook stays under 1.5 m, the line
under the buttons says so and what helps, for instance "Raise the eaves to 2.70 m or take the hand chain hoist".

**Hangs from the roof. The app does not check whether the roof can carry it.** This line always stands under a hung crane: ask
someone who can work that out before you build a real one. **Lift and move** works for all of them.
