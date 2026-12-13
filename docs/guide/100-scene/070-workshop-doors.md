<a id="workshop-doors"></a>
### Workshop: doors and windows

**4 Doors and windows.** Pick the **Kind** (personnel door, double door, roller door, sectional door, gate, window) and
press **Add a …**, then click the wall in the view: it goes where you click, its middle on whole 10 cm, kept clear of the end
walls and under the eaves (if it does not fit, it says why at the click). **Doors from layer…** reads the doors of a
door layer of your DXF: a door line along a wall, or a door leaf drawn across it (with its swing arc), becomes an
opening of its width. The openings are listed; a click on one shows its place along the wall, width, height, sill and
side. Every door opens (below); a window stands still.

<a id="maker-doors"></a>
<img src="img/maker_doors.jpg" alt="The example workshop from outside its front wall: the roller door's curtain rolled up at the top, the personnel door open, the sectional door's panels up under the roof">

**Doors that open.** Every door of the workshop opens: a **roller door** winds its curtain onto a roll at the top, a **sectional door** runs
its panels up its tracks and lies them level under the roof, a **personnel door**, a **double door** and a swinging
**gate** turn on their hinges, a sliding gate runs along its rail. Each is a small model of its own ("Workshop doors"
in 2 Structure) with one joint, so it moves like any joint of your machine – in 4 Motion > Joints, in a lead motion
and in an animation. It is scenery: the clash check, Sort parts into groups, Looks and Place the machine leave it alone.
A door moves and changes size with its opening; a change of the wall or the opening keeps its joint, its name and how
far it is open.

In **4 Doors and windows**, pick a door; its rows:

- **Open** – drag it and the door opens (0 = shut, 1 = fully open); only the door moves, nothing is built again.
- **Hinges** – a single door or a sliding gate: on the left or the right.
- **Gate** – a gate swings on hinges or slides along a rail.
- **Opens to** – how far a hinged door or gate can open, 30–180°.
- **Roll** – a roller door's roll shows at the top, or sits in a box.

A row that is not used by the picked door is greyed. Changing the **Kind** (a roller door into a sectional door), the
hinges or the gate makes the door again; its joint keeps its name, and a lead motion that opened it still does.

**Open the doors** (under the list of openings) makes one lead motion, "Open the doors", that opens every door one
after the other: drag its slider under **Lead motions** in the top bar, or add it to an animation as a Lead motion step
and press Build & play. Press it again after adding or changing doors: the same lead motion is made up to date.
A file with "Auto Run Python Scripts" off plays the doors as well.

