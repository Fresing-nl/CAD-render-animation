<a id="poses"></a>
### Poses & exploded views

<img class="panel" src="img/panel_4_poses.png" alt="Poses & exploded views">

A **pose** stores every joint position and every moved subassembly: "Working", "Transport".

1. Move the joints and subassemblies to the positions you want to keep.
2. In **4 Motion > Poses & exploded views**, click **+**. Enter a name in **Save pose** and click **Save**.
3. To return to a saved pose, click **Use** on its row. To replace it with the current positions, select its row and
   click the circular arrow (**Update pose**) beside the list.

**Exploded views…** opens the [Exploded views](#exploded-views) window. You can explode the model in one click and
then move parts by hand. A pose saved with an exploded model by an older version (its parts moved apart): select it and click **Make an
exploded view from this pose** – its moves become a view you can change in the window; the pose stays as it is.

<a id="exploded-views"></a>
#### Exploded views

<img class="panel" src="img/xviews_window.png" alt="The Exploded views window: the list of views, Explode, Shown, and the clicked piece's row">

An **exploded view** takes the model apart for a picture: every sub-assembly and part pulled out so you can see how it
goes together. Open it from the **Fresing** menu > **Exploded views…** – a window of its own beside the 3D view. Each
view keeps its name in the project: open the window again later and it is there, ready to change.

1. Click **Explode**. The whole model comes apart in one click, sub-assemblies away from each other and the parts of
   each inside it. Press it again and nothing moves further: a view is always worked out from where the CAD file has
   the parts.
2. **Click a part** in the 3D view. The click picks what a click in the app picks (the **Pick** row in the 3D view's header: the
   whole sub-assembly, or the one part); the piece turns the highlight colour and its row shows in the window. The
   **Level** row goes down to the part you clicked and back up to its sub-assembly.
3. Move it: **press on the piece in the 3D view and drag** – let go and it stays there. Or press **Drag in the view**
   in the window, move the mouse into the 3D view and drag there (the button's row then says "Move to the 3D view and
   drag · click: keep · Esc / right-click: put back"; the mouse stays free, also over a second screen). A part with a
   round axis (a wheel, a pin, a bearing) slides along that axis (the yellow line), anything else along the way
   Explode moved it. Press **X**, **Y** or **Z** for its sub-assembly's axis, or type a distance in mm. The piece
   follows the mouse whether you are close or far away; hold **Shift** to move it slowly. Click or Return keeps it,
   Esc or a right-click puts it back – in the 3D view or in the window. Any other button you press while dragging
   first keeps the move, then does its own work (Ctrl+Z then takes back one step at a time). Or type the distance in
   **X mm**, **Y mm**, **Z mm**. With **Shown** below 100 % the drag and the mm are what you see now: type 100 and the
   piece moves 100 mm on the screen. (G does not move a piece of an exploded view while the window is open: the
   status bar says "Drag the piece in the view".)
4. **Reset this part** gives it back to Explode; **Keep in place** keeps it where the CAD file has it.

<img class="panel" src="img/xviews_drag.png" alt="The trolley dragged off the boom: tinted in the highlight colour while it moves">

<img src="img/xviews_inside.jpg" alt="The test crane taken apart by assembly level, the trolley's wheels pulled out along their axles and the pins out of their holes">

Parts inside a sub-assembly move the same way: above, Explode took the crane apart by level, then the trolley's wheels
were dragged out along their axles and the pins out of their holes. Each moved part keeps its place relative to its
sub-assembly: drag the trolley and its wheels go with it.

**Trail lines.** Tick **Trail lines** under **Shown** and every piece you see moved gets a thin line from where it
stands in its sub-assembly to where the view draws it – the look of an assembly drawing. A line grows with the piece
(it follows **Shown**, a saved scene, the turntable and an **Explode to view** step), pieces that leave together share
one line, and a part inside a moved sub-assembly starts its line where the sub-assembly put it. **Dashed**, **Width**
and the colour next to it change the look; the colour starts as Fresing Green. The 3D view draws the lines while the
window is open; a still, the turntable and a video draw them as real thin tubes (Cycles and EEVEE) that exist only
while the picture is made – they are never part of your project.

<img src="img/xviews_trails.jpg" alt="The spindle unit taken apart with thin dashed trail lines from each piece back to where it came from">

- **What it explodes**: the whole model, or one sub-assembly – click it and press **Use clicked** (the globe button goes
  back to the whole model).
- **Kind** (the app picks one for you): **By assembly level** (sub-assemblies apart, then their parts inside them),
  **Along the stack** (a shaft with its bearings and rings: they slide off along the shaft, one after another, with a
  gap between each two), **Radial** (each piece straight away from the middle), **Along X / Y / Z**, and **Realistic
  take-apart** (each piece its own way out, in an order that works – below). **Spread** sets how far. Parts you kept in
  place stay where they are when you Explode again or change Kind or Spread; parts you moved by hand keep your move
  when you Explode again, and **grow with Spread** like the others – at twice the Spread they go twice as far, so a
  piece you pulled out never ends up inside one that Explode pushed further.
- Drag **Shown** to put the parts back together (0 %) or show the full exploded view (100 %).
- **+** makes a new view, the copy button duplicates one, **−** deletes it (the parts go back). Double-click a name to
  rename it. Ctrl+Z undoes every change.
- **From pose ▾** (the button with the figure under **−**, or beside **Explode** while there is no view yet) makes a
  new view from a saved pose that moved parts apart – for example one made with the old Explode in 4 Motion's Poses
  box. Each part the pose moved becomes a part you moved in the view; any other part you moved by hand stays where it
  is. The pose itself stays as it was.
- The view stays shown when you close the window, so you can render a picture of it. **Reset pose** in 4 Motion also
  puts the model together again. A project always saves the CAD places and your choices; a view that was
  shown when you saved **shows again when you open the project**, in the same places – also after a joint was moved.
  Ctrl+Z never brings back a view you put away by applying a pose.
- A sub-assembly imported as **one object** (import settings, one object per sub-assembly) moves as a whole; the window
  says so and offers **Import settings…** to take it apart at the next import.
- On a very big model (more than 20,000 objects) the slider and the drag first move outlines; the parts follow when you
  stop or let go.

<a id="realistic-take-apart"></a>
#### Realistic take-apart: each piece its own way out

Pick **Realistic take-apart** in **Kind** and press **Explode**. The app takes the model (or the sub-assembly) apart the
way a fitter would: it looks for each piece's **free way out** – the direction it can slide without running into a
piece that is still in place – and works out an **order that works**: the screws, bolts and nuts first (each head first
along its own axis), then what they held, outer pieces before inner ones. What the machine stands on stays where it is.

<img class="panel" src="img/xviews_realistic.png" alt="The Exploded views window on a realistic take-apart: Explode, the pieces and rounds, Nothing goes through anything on the way, Starts with: HOUSING, and the clicked pulley with its part of the slider">

- **Each piece leaves in its own part of the Shown slider**: drag **Shown** from 0 % to 100 % and the pieces go one
  round after another – at 0 % everything is together, at 100 % everything that can leave has left.
- <a id="starts-with"></a>**Starts with** says which piece stays while the others leave: put together again, the assembly **starts with it** – it
  is step 1 of the [assembly instructions](#assembly-instructions). The app fills in the widest piece that stands on the
  ground (or the frame above it, when the machine stands on small feet; the biggest piece when nothing stands flat;
  the cabinet, when a machine stands in one and could not get out otherwise).
  Click the button and pick another piece in the list – the clicked one is near the top – and the order is worked out
  again. Other pieces that stand on the ground leave as late as they can.
- **Nothing goes through anything on the way.** The app tests the pieces as they move, also against the ones already
  parked in the air: a piece in the way is parked further out, or the next one waits or takes another way. The line under
  **Explode** says so. When you move a piece or type its part of the slider yourself, the line names the pairs that go
  through each other and where on the slider: "Goes through each other: PIN and ARM at 45 %".
- **Click a piece**: its row says its way and its part of the slider ("PULLEY: along its round axis, 316 mm, 17–33 % of
  the slider"). **From** and **To** give it another part of the slider; **Reset this part** gives back the one the app
  worked out.
- **Leaves together with…** makes it leave with another piece, as one (type to find it in the list): a nut with its
  bolt, a cover with its gasket. A clicked sub-assembly can **leave as one**. **On its own** undoes it.
- **Keep in place** keeps a piece where the CAD file has it; what it holds in then has no way out.
- When nothing can leave all the way any more, the pieces left may go **a short way** – about twice their own length –
  where that is free (a nut on a long straight pipe line, whose way along the line meets the next flange metres
  further on): its row says "…, a short way".
- A piece with **no way out stays** where it is, and its row says what blocks it ("no way out – stays (blocked by …)").
  A bolt drawn through a part that has no hole for it is held by that part: make them leave together, or keep one in
  place.
- **Spread** changes the distances. The ways and the order stay, unless a piece would then run into a parked one.
- On a big sub-assembly (several hundred pieces) the window shows **Working out the ways out … %** with **Cancel** while
  helper programs share the work; the window stays usable meanwhile. **Ctrl+Z** while it works stops it (nothing is
  placed) and then undoes your last step, as usual – Esc or Cancel only stops it. Explode works it out again after the model
  changed – the project keeps only your choices (kind, rows), never the ways themselves.

<a id="unscrew-fasteners"></a>
#### Unscrew fasteners: screws and nuts turn out along their thread

In a realistic take-apart the screws, bolts and nuts do not just slide out: they **turn** out, as a fitter unscrews
them. **Unscrew fasteners** under **Shown** is on by itself for **Realistic take-apart** (and off for the other kinds –
click it to switch it on or off for this view); beside it the window says how many turn out.

- A screw or nut turns about its own axis **while it moves out along that axis**, evenly over its own part of the
  slider: drag **Shown** back and it screws back in.
- **How many turns**: the length it is threaded over divided by its pitch – a bolt's length from its name (M12 x 40:
  40 mm), a nut its own height. The pitch is the one in the name (M12 x 1.5) or else the standard coarse pitch of its
  size (M8: 1.25 mm) – the size read from its name, or else measured from its thread (a cap screw's shank, a nut's
  bore – never its head). **At most 8 turns are shown**, so a long bolt does not spin a hundred times.
- Right-hand threads turn anticlockwise seen from the end they leave by; a name that says **LH** or **left-hand**
  (Linksgewinde, linksdraad) turns the other way.
- Washers, pins, rivets and keys slide out without turning, and so does a screw that moves sideways (a radial explode).
- It plays everywhere the view plays: the **Explode to view** step of a video, a saved scene, the turntable, the Client
  view's slider and the 3D web page.

