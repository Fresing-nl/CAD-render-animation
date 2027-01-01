<a id="motion"></a>
## 4 Motion – joints, poses and exploded views

<img class="panel" src="img/panel_4_motion_start.png" alt="4 Motion before the first joint">

A **joint** lets a subassembly rotate (a boom on its pin) or slide (a trolley, a cylinder rod). Joints
have their own fold, **4 Motion > Joints**, like Cylinders and Mechanisms under it; open it with a click on
its title. **Everything back to CAD position** stays at the top of 4 Motion.

**Add a joint**

1. Click what should move. With **Subassembly** chosen in 2 Structure, one click takes the whole
   subassembly. "Selected: …" shows what you clicked.
2. Open **4 Motion > Joints**. Click **Add rotate joint** or **Add slide joint**.
3. Click the pivot on the model: a **hole or shaft** (the axis goes through its centre) or a **flat
   face** (the axis stands at right angles to it). The line at the bottom of the window says what to
   do; you can still turn and zoom the view. <kbd>Esc</kbd> or a right-click cancels.

**Before you click, the face lights up.** While the app waits for that click, the face under the mouse
turns magenta – the whole hole, shaft or flat face, as one piece – with the axis it would give: a line
through a hole's or shaft's centre (even if you click off centre on the flat end of the shaft), or an arrow standing on a flat face. Next to the mouse (and at the
bottom of the window) it says what it is, for example "PEDESTAL: Hole Ø100.4 mm – axis through its
centre". So you see whether you are on the hole or on the face next to it before you click. The floor and
empty space do not light up ("Not a part"); a spot this click would refuse turns red and says why. The
same happens for a cylinder's pins and the double arm's hub and pot hinge. Every other click on the model
works the same way (the sharp spot, a label's point, a decal, a trail point, the CNC zero, an air or coolant
nozzle, a tool-changer pocket): the face lights up, a dot sits where the click lands and a short note says
what the click does. It is only drawn in the view: never in a render or in the project. Switch it off under
Fresing > Settings… > General > "Highlight what is under the mouse when picking".
On a model imported with "One object per sub-assembly", the note names the part inside it that is under the
mouse. On a very big model the highlight keeps up with the mouse: it only looks at the parts near the mouse's
line of sight (the first move after something changed – a joint, a frame, a hidden part – may take a moment
longer).

<img class="small" src="img/view_hover.png" alt="Add rotate joint: the pedestal's bore lit up in magenta with its axis line">

<img class="small" src="img/view_joints.png" alt="The boom of the test crane raised 20° by its joint">
<img class="small" src="img/view_joint_shown.png" alt="The boom joint clicked in the list: the boom tinted whole in the highlight colour, its curved arrow with the range wedge and the label Boom · 0.0°">

<img class="panel" src="img/panel_4_motion.png" alt="4 Motion with two joints">

<a id="move-joints"></a>
**Use a joint**

- Drag its slider in the list, or the big **Angle** / **Distance** field, or type a value. 0 is the
  position in the CAD file.
- **Real speed** is how fast the real machine moves this joint at most (0 = not known; the arrow beside it has usual
  values): an animation step can then take as long as the machine needs – see
  [As fast as the real machine](#real-speed).
- **CAD (0)**, **Min** and **Max** jump to those positions. **Limits** keeps the joint between the two
  values next to it.
- **Click a joint in the list** to see what it moves: its arrow shows in the view (also when the arrows are
  switched off) and the parts it moves are tinted whole in the [highlight colour](#colours) (Fresing Green at first)
  with their edges drawn round them; parts that also ride on another joint (a stack, a trolley on the boom) in a
  lighter shade. Where a part is in front of them, their edges show through it, fainter – the paint of the part in
  front stays as it is. Nothing gets selected by it, so a following click or <kbd>G</kbd> still acts on
  what you selected yourself. Hidden parts stay hidden: the label at the top of the view says "2 hidden". Clicking
  elsewhere in the view or <kbd>Esc</kbd> ends it ([how a list row shows its parts](#part-show)). A click on a mechanism in 4 Motion > Mechanisms does the same for its moving links.
  **The arrow shows the range and where the joint is now** (at first – change it in
  [Joint arrows](#joint-arrows)): a rotate joint gets a ¾ curved arrow round its axis, its head the positive way, a
  small cross at the pivot, a see-through wedge from its lowest to its highest angle and a line at the angle now; a
  slide joint a straight arrow with heads at both ends, a short bar at each limit and a dot where it is now (without
  limits: the arrow both ways round now); a turn arrow has a head at both ends while the joint can still turn both ways,
  and the wedge and the bars say their two limit values in your units. A label beside it says **"Boom · 35.0°"** – the name and the value as the
  panel shows it; drag the value and the line, the dot and the label follow. Where a part is in front of the arrow,
  it is drawn fainter.
- **Show joint arrows in the view** shows or hides the joints' axes (and the cylinders' pin markers). Its closed fold **Arrow look** has the six [arrow settings](#joint-arrows) right there.
- **Key**, **×** and **Show its keys** (under CAD (0) / Min / Max) work while an animation is built – see
  [Your own keys with I](#hand-keys) below.
- **Set-up** (the fold): what moves (**Add** and **Remove** use the selected parts, **Select** selects
  what the joint moves), the axis (eyedropper: click a new pivot; ⇆ turns the direction around; **X Y Z**), the type (**Rotate**
  / **Slide**) and **Sits on**: the subassembly this joint is mounted on, so it moves along with it –
  the crane's trolley sits on the boom. When you add a joint whose parts touch parts another joint moves, and neither
  rides on the other, the joint's box ends with a line such as **"TROLLEY rests on BOOM but does not move with it"**
  and a button **'Trolley' sits on BOOM** – one click and the trolley rides the boom up (the same as picking it in
  Sits on). Only the parts these joints move are looked at, so it is quick on a big model too.
- **+ = up** (grey, after the Angle / Distance value) says which way a positive value moves the joint: **up** or **down**, **left / right seen from above** for a joint that turns about an upright axis, **to +X** … for a slide that lies flat. A boom that says **+ = down** was picked the other way round: ⇆ beside Axis in Set-up turns it round. Rest the mouse on it for the sentence.
- **Clamped** (red, on the Angle / Distance row): a step of the built animation asked this joint for more than its
  limit, so the joint stops there – rest the mouse on it for the step and the value it asked for.
- **−** next to the list removes the joint; its parts go back to their CAD position. Joints that
  followed it stay where they are and move by themselves from then on.
- **Everything back to CAD position** puts every joint and moved subassembly back. A whole model moved by its
  top row stays where you put it.

In the workspace **Sales** the Joints fold shows only the list, the selected joint's slider and **CAD (0)** / **Min** /
**Max**: you can pose the machine for a client, and **Poses** (Go to pose) and **Everything back to CAD position** are
there too. Adding, removing and setting up joints is not shown – pick **Machine builder** or **All functions** for that.

<a id="find-joints"></a>
**Find joints: let the app look**

The app can look for joints itself: pins in holes, slides, hydraulic cylinders, scissor lifts and linkages. It reads the
shapes of the parts, and names such as hinge, slewing bearing, rail, carriage, rod or shaft in English, Dutch and German.

1. Open **4 Motion > Joints** and click **Find joints…**. With parts selected it looks only at those and what touches
   them; with nothing selected, at the whole model.
2. A window lists what it found, and every row has an arrow on the model: a **ring** turns, a **straight arrow** slides.
   **Green** = ticked, **yellow** = ticked, but with a doubt (the row says which), **red** = not ticked. Click a row to
   see the parts it moves. Under it stands **how far it goes** each way, and what ends it: "−92.0 mm (END MILL meets
   TABLE) … +420.0 mm (the end of LINEAR RAIL Z)".
3. Start at the base and check each part that rides on it. Flat faces with a gap alone can also be cross tubes in a frame. Without a named guide or carriage the slide starts unticked. A tight shaft with no sign of a pivot also waits for your tick. Tick what is right and take the tick off what is not. A joint that only a **name** speaks for is not ticked: look at it
   first. Where it has two answers for one place they stand side by
   side: only one can be ticked.
4. **Set these ways as the limits** (ticked) gives every joint its Min and Max from those lines; **Leave 5 mm** stops
   5 mm before the parts touch.
5. Click **Make the ticked**. All joints, cylinders and mechanisms are made in one go; one <kbd>Ctrl</kbd>+<kbd>Z</kbd>
   takes them all away again.

<img class="small" src="img/view_find_joints.png" alt="The test crane with the arrows of Find joints: a yellow ring round the boom's pin, green arrows on the luffing cylinder, a red arrow on the trolley">
<img class="panel" src="img/window_find_joints.png" alt="The Find joints window: the boom's joint with a doubt and the cylinder are ticked, the trolley seen by its name is not">

Nothing is made or saved until you click Make; **Cancel** or <kbd>Esc</kbd> ends it. Joints you already have are not
proposed again. Has a joint of yours only **part** of a movement, the row says so – "'Mine' already moves part of it" –
and is not ticked: made as well, the two add up. When you do not tick a joint that
another one rides on, the other one stands on the base – the line at the bottom of the main window says so. On a very big
model it takes some seconds; you can go on working, and **Stop** ends it. While it works out how far the joints go, Stop
shows the list with what is known so far.

**"5 parts touch nothing"**: under the list stand the parts the app could not place by their contacts – a button drawn
1.7 mm off its housing, a control panel beside a machine. Each goes with the part nearest to it: "moves along with …" or
"stands still, next to …". Click one to see it. When it is wrong: after Make click the part in the view, open the joint's
**Set-up** and press **Add** or **Remove**.

**Sliding doors** – two parts that touch only each other, one the mirror of the other, beside a rail or an opening – are
proposed as **a guess** and never ticked by themselves: nothing in the model holds them, so look first.

The answer is the same wherever the model stands and however it is turned. Move or turn the whole model while the window
is open and its joints come along, where the arrows show. When its parts changed meanwhile (a model update), Make
makes nothing and asks you to click **Look again**.

<a id="joint-limits"></a>
**Find the limits: how far a joint goes**

For a joint you already have, the app works out from the shapes how far it goes each way until something touches.

1. Click the joint in the list and click **Find the limits**, under its Limits. Everything that rides on the joint goes
   along. **Stop** ends it.
2. **Min** and **Max** are set, and the line under the button says which parts meet: "−60.0 mm (SPINDLE meets STOCK) …
   +500.0 mm (the end of LINEAR RAIL Z)". A slide also ends where the rail it runs on ends.
   To leave a gap, tick **Leave 5 mm** and click **Find the limits** again.

"Nothing in the way" on one side: that side keeps the limit it has (a slide without one gets 10 m). A spindle that turns all
the way round gets none. Left out are parts that give way or move by themselves – cylinders, the links of a mechanism,
hoses, cables, drag chains, way covers, joints that follow this one –, and a cutter may go into its workpiece. Where a
cylinder moves the part, the joint also ends where its stroke does. The limits hold for how everything else stands **now**: move another joint and
click again.

**Two or more joints on one subassembly**

A subassembly can have several joints, and their moves add up: a carriage that slides 1000 mm in Y
and then 500 mm in X ends up at X +500 / Y +1000; a crane jib slews and then luffs.

1. Click a subassembly that already moves with a joint and click **Add rotate joint** or **Add slide
   joint** as usual. Above the buttons it says "Adds a joint on top of '…': the moves add up".
2. The new joint rides on the older one: its axis moves along with it. In the list it is indented
   under that joint, and its details say "Rides on '…'".
3. **Swap order** lets the other joint ride on this one instead. With two slides nothing changes; with
   a rotation it does (turn then slide, or slide then turn).

If the model has a different scale along one axis, adding a joint could move the parts. The app leaves
them in place and asks you to use the same scale on all three axes.

Removing a joint from such a stack gives what it moved back to the joint under it. In **Set-up** of
the lower joint, "Moves:" lists everything it moves and "Carries:" names the joints riding on it.

> When an animation is built (6 Animation), the joints follow it. **Stop it to move joints by hand** (the row under
> **Everything back to CAD position**; without a built animation it says "No animation built: joints move by hand")
> frees them.

