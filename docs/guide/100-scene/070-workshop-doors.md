<a id="workshop-doors"></a>
### Workshop: doors and windows

**4 Doors and windows.** Pick the **Kind** (personnel door, double door, roller door, sectional door, gate, window) and
press **Add a …**, then click the wall in the view – seen from above, or turned so you see the wall's face: it goes where you click, its middle on whole 10 cm, kept clear of the end
walls and under the eaves (if it does not fit, it says why at the click). **Doors from layer…** reads the doors of a
door layer of your DXF: a door line along a wall, or a door leaf drawn across it (with its swing arc), becomes an
opening of its width. A roller door, sectional door or gate picked as **Kind** is what they become where their width fits
that kind (a sectional door 2–8 m); the others keep the kind their width gives, and the line says how many. The openings are listed; a click on one shows its place along the wall, width, height, sill and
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
- **Gate** – a gate swings on hinges or slides along a rail. A sliding gate needs wall beside its opening for the open
  gate and its floor rail – a little more than its width, up to the face of the next wall; with less, the problems line
  says how much it needs.
- **Opens to** – how far a hinged door or gate can open, 30–180°. Its hinges sit in the opening, so a leaf stops where
  it meets the wall beside it (at about 127°); above that the problems line says so and the door opens only that far.
- **Roll** – a roller door's roll shows at the top, or sits in a box.

A row that is not used by the picked door is greyed. Changing the **Kind** (a roller door into a sectional door), the
hinges or the gate makes the door again; the joint you move keeps its name (also when the Kind changes, and a pair's second leaf keeps its own), so an animation step, a joint that follows it and a
lead motion that opened it still do. A door taken away by hand comes back at the next change of the workshop, and
every scene of the project has its own doors.

**Open the doors** (under the list of openings) makes one lead motion, "Open the doors", that opens every door one
after the other: drag its slider under **Lead motions** in the top bar, or add it to an animation as a Lead motion step
and press Build & play. Press it again after adding or changing doors: the same lead motion is made up to date.
A file with "Auto Run Python Scripts" off plays the doors as well.

<a id="workshop-looks"></a>
#### Workshop: looks – cladding, brick, roofs, floors and weather

<img src="img/maker_workshop_looks.jpg" alt="A corner of the example hall close up: grey-white sandwich panels with a joint every metre, an L-shaped corner flashing, a concrete plinth with its drip, the anthracite roof's edge with its gutter">

Every face of the workshop – its cladding, roofing and floors – wears a look that is meant to pass for the real thing:
metal sheet with its ribs and joints,
brick in its bond, concrete with its joints and stains, a roof with its laps and gutters, a used floor with its lanes.
A new hall starts with the usual one: **grey-white sandwich panels (RAL 9002) on a concrete plinth, an anthracite
trapezoid roof (RAL 7016), a concrete floor and silver roller doors** – a flat roof gets bitumen, and a low shed (eaves
up to 3 m) trapezoid walls, painted blocks inside and a corrugated roof.

Pick the thing in the view or in its list, then:

- **2 Walls – Outside** and **Inside**: sandwich panels, trapezoid sheet, corrugated sheet, brick, precast concrete
  panels, painted concrete blocks, timber boards; inside also the white panel liner. **Same for every wall** gives every
  wall of the workshop the picked wall's two looks.
- **3 Rooms – Roof**: trapezoid sheet, roof sandwich panels, corrugated sheet, bitumen, corrugated fibre cement;
  **Floor**: power-floated concrete, grey or green epoxy.
- **4 Doors and windows – Door** (roller slats, sectional panels, steel door) or **Glass** (clear, opal).
- **10 Building – Weather**: **New** (clean, as built), **Used** (a few years: dirt at the foot, faint streaks, worn floor
  lanes – the standard) or **Old** (rain streaks, faded paint, rust at the edges, moss on the roof). The doors age with
  the hall – leaves, frames, slats and panels –, also a door you add later.

The button beside a look is its **colour**: type a RAL number or name (7016, anthracite) in its list, or pick
**Standard colour of the look**; brick has five tones instead (red, brown, yellow, grey, dark). Concrete, bitumen, fibre
cement and glass keep their own colour. A choice the app cannot read (made by a newer version, say) shows the standard
look and a grey line under the row saying why.

A look change builds nothing again – only the faces change, in a fraction of a second even in a big project – except a
wall that goes from sheet to brick or concrete (its corner flashings go) or a door's look (the door is made again);
**Ctrl+Z** puts it back. The plinths, flashings, reveals and window frames follow their wall, the gutters and ridge
caps the roof. The looks are drawn for renders in Cycles: the view shows their colours. They cost little render time –
measured on the example hall, at most about 1.3 x the time of plain colours.
