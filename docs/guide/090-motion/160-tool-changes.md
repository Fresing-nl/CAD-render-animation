<a id="tool-changes"></a>
### Tool changes

Every tool change (M6) in the program plays by itself – on a machine without a tool changer, on one with a
carousel or umbrella tool changer (ATC), and on one with a double-arm tool changer. Set it up in 4 Motion > CNC machine > **Tool changes**; what the video shows (the
pause, who changes the tool – a gloved hand or a whole person –, a caption, the changer's speed) is set in the
program step in 6 Animation. In **Tool changes**, open **Changer** and pick **Manual**, **Carousel / umbrella**
or **Double-arm** to show the settings for your machine. To fill the pockets around a carousel, click the
first pocket and press **Fill the carousel** (see Carousel / umbrella below).

**Manual** (no tool changer)

<img class="panel" src="img/panel_4_toolchange_manual.png" alt="Tool changes set to Manual: the head goes Z up only, to Z 60 mm">

At each M6 the head goes to the change position, pauses, and goes back to where the program left off; the tool is
swapped half way through the pause. On the way back it moves above the program's point first and comes straight
down onto it, with the new tool's length: a longer tool never dives into the part. A change position below the
program's point counts as that point's height. **Head goes**:

- **Where it is** – the head stays (as your program left it, for example after `G53 G0 Z0`). When the new tool is
  longer, the spindle rises by the difference before it goes in and comes down to the program's point afterwards.
- **Z up only** – Z goes to the change position's **Z** (machine coordinates, G53), X and Y stay.
- **Change position** – the head goes to X, Y, Z (like LinuxCNC's `TOOL_CHANGE_POSITION`), Z first.

**Use the axes now** takes the position the axes are at: move them there first (a pose, or the joints' sliders).

In the program step (6 Animation > **Run G-code program** > **Lines, tool changes, toolpath**):

<img class="panel" src="img/panel_6_gcode_toolchange.png" alt="The Run G-code program step with the fold open: Pause at M6 1 s, Changed by Hand, Caption ticked, a note that the hand needs 2.8 s">

- **Pause at M6**: 1 second by default, 0 to 5 s with the slider. A long pause is boring in a video; the travel to
  the change position comes on top.
- **Changed by**: **Nobody** (the tools swap half way through the pause), **Hand** or **Person** (below).
  - **Hand**: a blue nitrile glove reaches in with its fingers open, closes them round the holder, takes the old
    tool out of the spindle, brings the new one and pushes it in, opens its fingers and leaves. It needs 2.8
    seconds: a shorter pause grows to that, and the step says so ("Tool change pause: 2.8 s, not 1.0 s – the hand
    needs 2.8 s"; also under **Details**). With a longer pause the hand waits outside while fetching the new tool.
  - **Person**: a whole person does the change – see [A person changes the tool](#tool-change-person).
- **Caption at tool changes** shows a caption such as "Tool change: T3 Ø50 face mill" during every change of a video, in the brand
  kit's caption look (6 Animation > Video finishing). A name typed in the tool's row is added: "Tool change: T3 Ø5
  drill (Gühring 5 mm)".

<img src="img/view_toolchange_hand.png" alt="The test gantry: the gloved hand, its fingers closed round the holder, pulling the tool out of the spindle at a manual tool change">

<a id="tool-change-person"></a>
#### A person changes the tool

With **Changed by: Person** a whole person – the operator – changes the tools. Before the first change it walks up
to the machine from a spot a few metres away (round everything that stands in the way: it never walks through the
machine or a table), turns to the spindle and waits while the head goes to the change position. Then, at every
change:

1. it opens the machine's door by its handle (if you picked the door's joint, below),
2. presses the drawbar's release button on the head with its left hand (when the head has a face beside the spindle
   to press on) and takes the old tool out of the spindle by its holder with its right hand (palm forward, the
   fingers round the holder below the spindle's nose),
3. lays the old tool on a tool trolley at its right (the tools lie across the trolley on small rubber cradles; the one
   in the spindle at the start is not there; the trolley holds about 6 tools), takes the new one from the trolley,
4. pushes it into the spindle, lets go of the button, closes the door and stands back.

After the last change it walks back to where it came from. The pause grows to what the person needs: about 6
seconds, plus the door (twice its travel time and the reach for its handle). The step's **Details** say how long
each change takes ("The operator changes 1 tool, 9.7 s each at the machine").

<img src="img/toolchange_person.jpg" alt="The test mill in its enclosure: the operator leans in through the open sliding doors and pulls the end mill out of the spindle by its holder">

<img src="img/toolchange_person_trolley.jpg" alt="The operator lays the end mill on the red tool trolley beside it; the ball mill waits on the trolley">

The person's settings are in 4 Motion > CNC machine > **Tool changes** > **Person at the machine**:

- **Height** (1.65, 1.75 or 1.85 m) and **Clothes**; the operator always wears work gloves. **Helmet**: off by
  default (a machine shop).
- **Door**: the joint that opens the machine's door (make it in 4 Motion: a slide joint for a sliding door, a rotate
  joint for a hinged one; closed as in your CAD model). **Opens by**: how far it slides or turns to be open. The
  hand follows the handle as far as it reaches; a door that slides further runs on by itself. Empty: no door. Two
  sliding doors that open away from each other (as on the test mill): pick the one with the handle the operator
  takes, give the other door a slide joint of its own and let it follow the first with ratio −1 (4 Motion > Joints).
- **Release button**: the left hand presses the button on the head while the right hand takes the tool out and puts
  the new one in. Off: the left hand stays down.
- **Show the spots**: two markers in the view – an arrow where the operator stands at the machine and a circle where
  it comes from. The app picks them (the arrow in front of the spindle, on the machine's −Y side, as the hand comes
  from); move them with G and build again. The **X** next to the button takes them away: the app picks the spots again.
- **Show the operator**: off hides the operator, its trolley and the tools it carries (the tools then swap in the
  spindle as with Nobody). It is saved with a scene: hide the operator for one shot only.

Good to know:

- The spindle may move during the pause (it rises before a longer tool goes in): the hands follow it – the old tool
  is taken where it is when it comes out, the new one put where the spindle is when it goes in.
- The operator stands in front of the spindle as close as its feet allow. A machine whose spindle is far behind its
  door (more than about 60 cm from where the person can stand) is out of reach: the Build says "The operator's hand
  stays … cm short of the tool – move the stand spot closer". Move the arrow closer, or the head's change position
  forwards (4 Motion > CNC machine > Tool changes > Head goes).
- It leans in as far as its head and chest stay out of the machine (a person leans its head into a large door, not
  through a panel). Its arms pass through the door's opening, never through the table, the part or the head.
- The clash check knows the operator: its body (without the arms, which reach into the machine on purpose) is
  checked against the machine along its way.
- **Clear keys** puts the operator back where it stood; a Build with another choice than Person hides it. It stays
  in the project (collection "FR operator") so its height and clothes are kept.
- Works in the render queue, in saved scenes and in the product video like any other animation.

**Carousel / umbrella** (called **Tool changer (ATC)** before 0.2.51; it works as before)

<img class="panel" src="img/panel_4_toolchange_atc.png" alt="Tool changes set to Carousel / umbrella: the carousel joint, 8 pockets with T1 to T4, change station 1">

The tools stand in **pockets**, visible from the first frame (a pocket stays empty when its tool is in the
spindle). At each M6: the head goes above the old tool's pocket while the carousel turns that pocket to the
spindle, the spindle goes down and leaves the old tool in its own pocket, goes up, the carousel turns the
**shortest way** to the new tool's pocket, the spindle goes down, takes the new tool, goes up and back to the
program.

1. Optional, for a carousel: make a **rotate** joint for it in 4 Motion and pick it as **Carousel**. Without one
   the pockets are a **rack**: the head goes to each tool's pocket itself.
2. **Click pockets**, then click where each tool's holder sits (the pocket's fork or ring, at the height of the
   holder's flange); Esc when done. They are numbered in the order you click, shown in the view as small arrows
   "FR pocket 1", "FR pocket 2" … and move with the part you clicked. A carousel: click pocket 1 only, set the
   number of pockets and press **Fill the carousel**: they are put evenly round its axis (**Number the other way**
   for clockwise).
3. Which tool stands where: the row's **Pocket** in Tools (fold **Shank, holder sizes, place**); 0 means the pocket
   with its T number. A tool of your CAD model standing in the carousel (picked with **Use as this tool**) is found
   in the pocket it stands in. Place **Bench**: the tool has no pocket and is put in by hand (with the pause and the
   hand, as on a manual machine).
4. **Change station**: the pocket that is at the spindle when the carousel is as in the CAD model (usually 1).
   **Turn per pocket**: how long the carousel takes from one pocket to the next on the machine. **Lift out**: how
   far the spindle goes up out of a pocket.

<img src="img/view_toolchange_atc.png" alt="The test gantry's carousel: tools hanging in their pockets, the head above the change station">

The spindle meets each pocket exactly: the app works out where the axes must be from the pocket's point and the
spindle's gauge line (the tool in the spindle's **Gauge length**, else its length). In the program step:

- **Changer**: an animation of the rest of the changer (an arm, a cover, the carousel moving in) made as an
  animation of its own with the changer's joints. It plays at every change, split at **Swap at (s)**: the part
  before plays before the old tool goes into its pocket, the rest after the new one is in. A step in it that turns
  the carousel is left out (the app turns it) – as is one that moves X, Y or Z.
- **ATC speed**: 1 = as on the machine; 2 = the changer works twice as fast in the video, 0.5 half as fast. The
  head's travel follows **Rapids faster**.

**Double-arm**

<img class="panel" src="img/panel_4_toolchange_arm.png" alt="Tool changes set to Double-arm: the arm made from its hub, grip angle 90°, stroke 95 mm, the magazine with 24 tipping pots, and Check saying everything fits">

The tools stand in **pots** of a magazine beside the spindle; a swinging **arm** with a claw at each end swaps them.
At each M6:

1. Already at the **Tn** before the M6 (while the machine still cuts), the magazine turns the next tool's pot to the
   **change station** the shortest way, and the pot **tips down** so the tool hangs like the one in the spindle.
   Without an earlier Tn this happens at the M6.
2. The head goes to the **change position** and the spindle stops at its **Orient angle** (M19).
3. The arm turns from rest onto **both tools** at once, pulls them out, turns **half round**, pushes them in and
   turns back. The pot tips up again and the head goes back to the program.

**Random pockets**: the old tool goes into the pot the new one came from (as LinuxCNC's `RANDOM_TOOLCHANGER = 1`).
The app keeps track during the program; the pot list shows where the tools are at the first frame. A tool without
a pot (place **Bench**) is put in by hand at the change position, with the pause and the hand.

Set it up – the app makes every joint it needs:

1. Make a **rotate** joint for the magazine in 4 Motion and pick it as **Magazine**. Set the number of pots.
2. Press **Click the arm's hub** and click a round face of the arm's hub (if the arm is several parts, select its
   subassembly first). The app makes the arm's turn and its pull-out stroke (two joints, "Changer arm turn" and
   "Changer arm stroke") and reads the **Grip angle** from the arm's round claws. **Pull-out stroke** is set for the
   spindle tool's holder (76 mm for BT30, 95 mm for BT40). **Rest angle** 0° means the arm rests as in the CAD model. **Read from
   the model** reads both again; type a value when the arm should turn the other way.
3. Pots that lie down and tip at the station: tick **Pots tip down**, press **Click the hinge** and click the hinge
   (its pin or bore) of the pot under the arm's second claw. The app puts a pot in every place round the magazine
   and makes a tip joint for each ("Pot 1 tip" …). Pots that are already parallel with the spindle: **Click
   pockets** on the station pot and **Fill the carousel**, as for a carousel.
4. Set the **change position** (the head must go there: **Z up only** or **Change position**). With a spindle joint,
   **Orient angle** is the spindle's angle at the change (0° = as in the CAD model).
5. Press **Check**: it plays one change in the view and says what does not fit – the claw not on the spindle's axis
   (more than 0.1 mm off: change the grip angle or the change position), the station pot not under the second
   claw, a stroke too short for the holder's taper and pull stud.

<img src="img/view_toolchange_arm.png" alt="The test mill: the arm at its half turn, holding the old tool and the new one between the spindle and the tipped pot of the 24-pot side magazine">

**Times (as on the machine)** (a fold): **Grip** (turning onto the tools, and back), **Pull out** (and push in),
**Half turn**, **Pot tips**, **Turn per pot**. At **ATC speed** 1 a change with the default times takes about 1.6 s
(the test mill's longer BT40 arm is set to about 1.9 s); **ATC speed** in the program step makes it faster or slower
in the video. Every tool is held by the spindle, the arm or a pot at every frame: at each hand-over the two meet
within 0.01 mm, so nothing jumps.

**Timing**: the step's length includes every change. With **Fit into** the changes may take at most half of the
seconds: when they would take more they are all shortened by the same factor (each turn at least 0.2 s, the hand
at least 2.8 s) and the step's Details say so; the cutting gets the rest and stays exactly on the program.
`T1 M6` while T1 is already in the spindle does nothing (as on the machine).

**Tool lengths move the spindle** (Tools, on by default since 0.2.36) moves the spindle by the difference
of the tools' lengths after a change; for the old look – every tool's tip where the first one's was – untick it.

