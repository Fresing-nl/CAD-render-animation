<a id="surroundings-maker"></a>
### Surroundings maker: your floor plan under the floor

<img src="img/maker_plan.png" alt="The Surroundings maker window: the Workshop tab's Plan step on the left, a made-up hall's DXF on the floor under the test mill, seen from above">

The **Surroundings maker** builds the place round your machine. Click **Surroundings** on the top bar, between **Measure** and **AI**: a window of its own, with the steps on the left and the floor seen from above on the right. Two tabs along
its top: **Outdoor** (the [ground round the machine](#outdoor-terrain)) and
**Workshop**; **Simple** shows the main settings, **More** all of them. **Close** (beside them) or **Esc** closes the
window – a click tool that runs takes its own Esc first. The window does not come back with the project when you
open it again, and it closes when the workspace changes to the Client view (the page cannot change the workshop
there).

The Workshop's first step is **1 Floor plan**: a drawing of your hall lies on the floor under the machine, so you can
see where the machine stands and draw the walls over it ([The workshop](#workshop)).

1. **Load plan…** – pick a **picture** (a photo or scan of a paper plan: PNG, JPG, TIF …), a **PDF** (pick the
   **Page** of a PDF with several) or a **DXF** (from AutoCAD, Inventor, Fusion …; save a DWG as DXF first). A DXF
   lists its **layers** with how many lines each has: untick a layer (texts, dimensions, furniture) and its lines go.
   Layers that were switched off in the drawing start unticked. Texts and hatches are left out – the plan shows lines
   only – and the step says which layers had nothing else. A DXF with more than 2,000,000 lines once its blocks are
   copied out is refused in one sentence: save a simpler copy with only the walls, doors and columns.
2. **Set the scale** – a DXF lands to scale by itself (its unit shows: "the drawing's unit: millimetres"); a picture
   or a PDF lies 40 m long until you scale it. Press **Set the scale**, then click the two ends of a distance you know – a wall, a dimension line:
   the click snaps to the end or middle of a line nearby (a ring shows it, and "end of a line"). Then type the
   distance (**40.3 m**, **40300 mm**, **132 ft**) and press **Set the scale**. A line within 10° of straight across
   or up the screen is turned straight too (untick **Straighten it** in the form to leave it as it is). Esc stops clicking.
3. **Move** and **Turn** – drag in the view: the plan follows the mouse; Ctrl turns in steps of 15°. A click keeps
   it, Esc or a right-click puts it back. Or type **X**, **Y** and **Turn** (More). Walls you drew over
   the plan move, turn and scale with it, whichever way you place it.
4. **Fade** makes the plan lighter so the machine stands out; **Show in the picture** puts it in renders too (off by
   default – the plan is for laying out, not for the picture).
5. **Remove the plan** takes it away; Ctrl+Z brings it back.

<img src="img/maker_scale.png" alt="Set the scale: the first click snapped to the end of the hall's wall, the help line at the bottom of the view">

The plan is kept inside the project: a PDF page as a picture (150 dots per inch), a DXF as its own text and a picture
drawn from it, a photo as it came. Send the project to someone and the plan goes with it. A photo over 5 MB offers
**Make it smaller (4096 px)**. The plan lies 2 mm above the floor, is never lit and never in the way of a click on the
machine; the **Travel check** lists it as "floor plan" and leaves it out of a copy for a client unless you keep it.

A PDF needs the app's PDF reader (it comes with the installer); if it is missing, the step says so in one line – a
picture or a DXF still works.


<a id="surroundings-first"></a>
#### Start with the place: a workshop or ground without a model

The Surroundings maker works in an empty project: make a workshop or a piece of land first, render it, and import the
machine when it is ready.

- **A workshop without a machine** is made round the middle of the world (its middle at 0, 0), so a model imported
  "on the floor, centred" stands inside it. A workshop you have is never moved by an import. After the first import
  the message says which room the machine stands in – or, when it is not inside a room, to use **Place the machine**
  ([Place the machine](#workshop-machine)).
- **A terrain without a machine** has no pad yet; the first machine you import gets its level pad by itself
  ([the pad](#outdoor-terrain)).
- **The side panel agrees with it.** **1 Import** counts machines only ("no model yet" while there is none – what the
  workshop makes itself is never counted). Its cranes and moving parts have joints, so **4 Motion**
  and **6 Animation** light up; **5 Scene & Render** and **7 Render queue** light up for any place (a workshop, a
  terrain, a house, or a background with something in it: 360° photo, sea, deck, quay or a hall). **2 Structure**,
  **3 Looks** and **8 Lifting plan** stay grey until there is a machine, and the line under the tabs says so.
- **Make > Picture**, **Animation** and **Queue** work on the place alone; the camera frames the workshop (else the
  ground). The outputs made of the machine – **Product video**, **Turntable**, **3D page**, the assembly instructions
  and exploded views – still say "Import a model first".
- The **What's next** card says: "Next: 1 Import – bring in the machine, or render the place as it is."
