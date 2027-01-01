<a id="cable-run"></a>
### Cable run

One line for a whole job: a machine comes out of the sea, goes over the beach and through a gap in the dunes, digs a narrow slot, lays
its cables in it, turns where it has to and stops at an open pit on land. You draw the line; the app does the rest. **It looks at
shapes. It is no calculation of forces, grip or strength.**

You need three things first:

- **A ground**: [a beach](#outdoor-beach) with its dunes and the sea, or any other [terrain](#outdoor-terrain).
- **A machine on its tracks** ([Find tracks…](#track-sets)), with its tool on a sliding or turning joint so it can go up and down.
- **Its cables**: [from the ground over the wheels into the guide](#ground-cables). Without cables the machine only digs.

1. Click the machine, open 4 Motion > **Cable run** and press **Draw the line…**. Click from the sea inland, or the other way.
   Backspace takes the last point back, Enter ends the line, Esc draws nothing.
2. Click the part that digs and press **This part digs**. For a chain pick the arm that carries the wheels.
   If you pick a wheel the app tells you which one it is and keeps the previous choice.
3. Press **Check bends** before building. It checks the line without making the film or moving soil.
   Red shows where the slot is too narrow even on a straight, a bend is too tight, the tool comes down on earlier cables,
   or a stretch stays uncut. Point at the line for the metres. Widen a narrow slot in Live ground or move the return line
   away from earlier cables. For a tight bend use the buttons below.
   Look at the line: **Everything goes through** with a tick, or a red place ([too tight](#cable-run-tight)).
4. Press **Add to animation**, then **Build & play**. A long line takes a few minutes.

<img class="panel" src="img/panel_cable_run.png" alt="Cable run: the machine and what digs, whether everything goes through, the sections, the open pit, the film">

**Sections.** The app reads the ground under the line: in the water, beach, dune gap, inland. Every section has its own **Depth**
(0 to 10 m), **Speed** and **Walls give** (how far the slot's walls let themselves be pushed aside). The section's speed takes priority over Drive's speed, within the machine's limits. Below them stands the smallest bend at that depth. Drag a section's start along the
line, or type it. **Read again** reads the ground anew: starts and kinds you set yourself go, a depth
and a speed stay with their kind of ground.

**Change the line in the view.** Drag a dot. Press on the line for a new one. X deletes the dot under the mouse, and a right-click shows what
else it can do: turn on the spot here, a new section from here.

**At the inland end** the slot opens into a pit. Three of its sides slope; the one towards the machine is upright, with the slot in it. The
cables' ends lie ready on its floor for the land cable. The machine lifts its guide off them and drives away. The pit is as deep as the slot, so the cables lie on its floor; type **Its depth** for a deeper one. Untick **Open pit inland** for a line that just ends. A line with both
ends in the water has no pit.

**Turning marks** are the ridges and the churned ground that tracks leave when they turn. **Torn grass** lies beside the slot where the ground
has grass. 0 takes either away.

<a id="cable-run-tight"></a>
#### A place that is too tight

A long, stiff tool cannot follow every bend: it stands in a narrow slot, and a deeper slot can need a wider bend. Where it does not fit, the line is
red and the panel says how wide the bend is and how wide it has to be.

- **Round it** makes the bend wide enough. Where it can, the line still goes through your own points. Where it cannot, they give way, and it says how many.
- **Lift, turn, lower** makes a corner: the machine lifts its tool, turns on the spot and digs on. A few metres of slot are missing there.
  The cables lie in an open bow and are covered with soil afterwards; the panel says how many metres.
- **Round every place** does it for the whole line at once.
- Or make the section less deep, or let the walls give a few centimetres (**Walls give**) if your soil does that.

**The machine cannot go that deep?** Then its joint ends first. The panel says how deep it can go; give the joint more room in Joints, or
set less depth.

<a id="cable-run-film"></a>
#### The film in pieces

A run of 300 m takes the real machine more than an hour. The film shows it in short pieces, each with its own camera: beside it, before it, from
above at a turn, into the pit where the guide comes up off the cables' ends, over the whole pit at the end. Between two pieces time jumps, and the slot and the cables of that way are there.

Open **Pieces of the film** to change them: from where to where, how many seconds, which camera. **+** adds one, the round arrow makes
them all again. **Its own camera** off gives the film back to your own camera. **Track speeds in the caption** writes in the video
how fast the left and the right track run and how deep the slot is.

**Pieces to the render queue** renders every piece as a video of its own, without what lies between them.

**The model has changed?** After [Update model](#update-model) the line and its sections stay. Press Build & play again.
