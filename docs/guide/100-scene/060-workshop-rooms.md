<a id="workshop-rooms"></a>
### Workshop: rooms, roofs, columns and lamps

<img src="img/maker_workshop_rooms.png" alt="More, step 3 Rooms: the hall's room picked, its eaves, roof, columns and lamps">

On the **Workshop** tab choose **More** and open **3 Rooms**. Every closed ring of walls is a room; the rooms are listed with their size, a click on one shows its
settings: **Name**, **Eaves**, **Roof** (flat, pitched, mono-pitch, saw-tooth, or none – a yard), **Roof angle**, **Ridge**
(along the long or short side, or at an angle), **Roof lights**, **Parapet**, **Overhang**, **Columns** (none, a row
along each long wall, or a grid over the whole room; their distances and section) and **Lamps** (none, high-bay lamps
or light lines, their distance and how far they hang). A **saw-tooth** roof has **Teeth** across the room (0: one every
8 m), a **Glass angle** for each tooth's steep glass face and **Glass faces the other way** – the glass is clear, so
daylight comes in. **Roof steel** puts **Rafters** (portal frames with purlins) or **Trusses** (lattice girders) under
the roof, made in Full detail; a new workshop starts with rafters under a sloped roof and trusses under a flat roof wider
than 15 m. A setting with a link button follows the room's size until you change it. A change
rebuilds only the parts it touches; **Ctrl+Z** puts it back.

**10 Building.** **Shell** – walls, roofs and floor only, the quickest – or **Full**, which adds the frames of doors and
windows, columns, lamps, plinths, gutters and trims. **Rebuild all** makes it again from its settings – a part moved or deleted by hand goes back; **Remove the
workshop** takes the building and its settings out of the project.

**Your own changes stay.** A material you put on a wall, roof or floor yourself (in Blender's material slots, or on
most of its faces in Edit Mode) stays on that surface through every later change of the workshop, Rebuild all and
Shell / Full; put the workshop's own material back and the workshop decides again. A copy you make of a workshop part
(Shift+D) becomes your own object outside the workshop: it no longer changes with it. The lamps light the hall in Cycles.

<a id="workshop-sawtooth"></a>
#### Workshop: a saw-tooth roof

<img src="img/maker_sawtooth.jpg" alt="The made-up hall from behind with a saw-tooth roof: a row of teeth with sloped metal sides and steep glass faces">

In **More**, step **3 Rooms**, set the room's **Roof** to **Saw-tooth**: a row of teeth, each with a long sloped side
and a steep face of clear glass, so daylight comes into the hall – the roof of an old machine shop. **Teeth** is how
many there are across the room (0: one every 8 m), **Glass angle** how steep the glass stands, and **Glass faces the
other way** turns the glass to the other side (a factory turns it away from the sun).

<img src="img/maker_sawtooth_inside.jpg" alt="Inside: daylight through the saw-tooth glass over white rafters">

<a id="workshop-steel"></a>
#### Workshop: trusses and rafters under the roof of the hall

<img src="img/maker_steel.jpg" alt="Inside the made-up hall under a flat roof: white trusses span it, purlins across them">

**Roof steel** in step **3 Rooms** puts the steel under the roof: **Rafters** (portal frames with purlins) or
**Trusses** (lattice girders with purlins), or **None**. A new workshop starts with rafters under a sloped roof and
trusses under a flat roof wider than 15 m. The steel is made in **Full** detail only (step 10 Building). An overhead
crane runs under it.

In an **L, T or U shaped room** the steel stays inside the walls. At each inner corner a beam runs on from the wall to
the other side and carries the steel that ends there, with a column under the corner when the room has columns.

**Steel in front of a tall door**, or in the way of a door as it opens, is named in the problems line under step 1, for
example "The trusses of "Hall" hang in front of the roller door … 4.00 m of its 5.50 m stays free". The hall is built
all the same. Make the door lower or the room higher, move the door, or take rafters – they need less
height than trusses.

