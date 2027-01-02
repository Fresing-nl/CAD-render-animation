<a id="structure"></a>
## 2 Structure – find, select, hide and lock parts

<img class="panel" src="img/panel_2_structure.png" alt="2 Structure with the tree">

The tree shows the model like Windows Explorer: subassemblies with the parts inside them.

- **What a click in the view selects** is set by the row **Pick: Part · Sub · 1 · 2 · 3 · Top** in the 3D view's
  header (it starts at 1: the first sub-assembly under the model). **Click the same part again** to go one level deeper
  – see [What a click picks](#click-pick).
- Open or close a subassembly with its arrow. The two arrows next to the search box open or close all;
  ↻ reads the tree again.
- In **Find in the tree**, type part of a name. The tree shows matches even inside closed subassemblies,
  with the rows above them. Clear the search to see the branches you left open. On large models the
  list keeps the names ready as you type.
- Click a row to select it in the view. The arrow at the end of a row adds it to the selection, so you
  can select several. The eye hides or shows it (also in renders). After **Build & play** the eye, **Hide**,
  **Show only**, **Show all** and a visibility set take the built animation off (a line in 1 Import says so): build it again, so
  the video shows the parts as you left them.
- Click a part in the view: the tree opens down to it and marks its row.
- Identical parts next to each other are one row ("× 4"). Identical subassemblies get a number at the
  end (":1", ":2"). The coloured ball is the part's material.
- Under the list: the selected row, **Zoom to it** and, for a subassembly, its lock. **Locked in place**
  (the normal state): it moves only with the subassembly it is in. Click it to unlock: it can then be
  moved on its own with G / R ([Moving and turning parts](#moving-parts)). Or just press G / R on it: a small box by the
  mouse offers **Unlock** ([Moving and turning parts](#moving-parts)).
- **Hide** hides what is selected. **Show only** hides everything else; a red box "Showing only: …"
  with **Show everything again** brings the rest back. **Show all** shows everything you hid.
  **Hiding makes a big model faster:** what the app hides (Hide, Show only, parts left out) is set aside completely
  while you work, so dragging a joint or playing an animation only pays for what is shown (in Blender's Outliner
  these parts show as hidden and "disabled in viewports"). Hide the bolts or the parts you do not need while you set
  up joints on a big model.

<a id="click-pick"></a>
### What a click picks

A click in the 3D view always takes **the part right under the mouse pointer** – the same part the hover highlight
shows, never one beside it or behind it, also when you click the same spot many times.

1. **Click a part.** What gets selected is the level the row **Pick** in the 3D view's header says (see
   [The level row](#pick-row)): the part itself, its sub-assembly, the first, second or third level under the model,
   or the whole model. The part you clicked is the active one, and 2 Structure opens down to what was picked.
2. **Click the same part again** (without moving the mouse): one level deeper – a sub-assembly inside it, then the
   next one, down to the part itself. One more click goes back to where you started. A click on another part starts
   again at the level of the row.
3. **Shift+click** adds what you click to the selection (or takes it away again). **Drag** on empty space for a box
   select. A click on empty space selects nothing.

While a tool waits for clicks – Measure, Paint faces, Place's arrows, picking an axis – a click goes to that tool, not
to the selection. In the Client view a click selects nothing; Measure still knows which part you clicked.

<a id="pick-from-list"></a>
#### Pick from list (Alt+click)

For a part hidden behind another one, or a level in between: **Alt+click** the spot.

1. A small list opens by the pointer. At the top: the **levels** of the part under the pointer, from the whole model
   down to that part (a dot shows what is picked now). Below **Behind it, front to back**: the parts behind it on the
   same line of sight, each with the sub-assembly it is in.
2. **Rest the pointer on a row**: its parts light up in the view, with a label that says how many. The top row (the
   whole model) shows nothing – everything would light up.
3. **Click a row** to pick it: a level is selected as a click selects it (the part under the pointer active, the row
   **Pick** follows); a part behind is selected **alone**. **Up / Down** and **Return** work too.
4. **Esc**, a right-click or a click outside the list closes it; nothing changes. **Ctrl+Z** closes it and undoes.

No Alt+click (Blender's "Emulate 3 Button Mouse" uses it to turn the view, or on a touchpad)? **Right-click** the part
and choose **Pick from list…** – the same list opens at that spot. On a very big model a whole deck can take a moment
(up to about half a second) to light up. In the Client view a row selects nothing; Measure takes that part.

<a id="pick-row"></a>
### The level row, the breadcrumb and Page Up / Page Down

<img class="wide" src="img/pick_row.png" alt="The 3D view's header: the row Pick: Part, Sub, 1, 2, 3, Top and the breadcrumb of the picked part">

In the 3D view's header, next to the view buttons:

1. **Pick: Part · Sub · 1 · 2 · 3 · Top** – what a click selects. **Part** is the one part, **Sub** the sub-assembly
   the part is in, **1 · 2 · 3** the first, second and third level under the model, **Top** the whole model. It starts
   at **1**. The choice is yours: it stays for every project and after you restart the app.
2. **The breadcrumb** right of it shows where the picked part sits in the model, from the whole model down to the
   part – each name is a button; click one to select that level. The one that is picked is pressed in. On a narrow
   window the middle names fold into **…**; click it for the list of them.
3. **Page Up** selects one level up, **Page Down** one level down, from what is picked; the row follows. At the
   whole model and at the part they stop. Many compact and laptop keyboards have them as **Fn + Up / Down**. You can
   give them other keys in **Fresing Settings > Keys**.
4. A sub-assembly you picked in 2 Structure: **Page Up** goes up from it; **Page Down** does nothing.

The row and the breadcrumb are also in the Client view; there they only change what the next click would pick.

<a id="moving-parts"></a>
### Moving and turning parts

After an import every subassembly is **Locked in place**: it moves only with the subassembly it is in, so a
stray key cannot pull the model apart. Unlock what you want to move first.

1. **Right-click** the part in the 3D view and click **Unlock so it can move** (or click the **lock** at the end of
   its row in 2 Structure: closed = locked in place, open = free to move; greyed when a subassembly above it is
   locked – it still moves with that one). This unlocks the subassembly the part is in.
2. **Click** the part: its subassembly is selected. To move the **whole model**, select the top row of the tree in
   2 Structure (and unlock that one).
3. With the mouse over the 3D view press **G** to move or **R** to turn.
4. Press **X**, **Y** or **Z** to keep to that direction, then type a number: millimetres for G, degrees for R
   (for example **G X 500** moves it half a metre along X, **R Z 90** turns it a quarter turn).
5. Press **Enter** (or click with the left mouse button) to keep it there. **Esc** or a right-click puts it back.

**Quicker: press G or R on a locked part.** A small box opens next to the mouse: *"'BOOM.ASM' is locked in place"*
with an **Unlock** button and an **×**. **Unlock** (or Return) unlocks it and the move starts at once – go on with
step 4. A click outside the box, the **×** or **Esc** closes it and nothing changes. The same box opens for a
right-click > **Move / turn…** on a locked part; its Unlock then opens the Move / turn window.

After that move (not when you cancel it) a second box shows in the **top left of the 3D view**, below the view's name:
*"'BOOM.ASM' was unlocked to move it"* with **Lock it again** (locks exactly what the first box unlocked, as it was
after the import) and an **×**. It stays at least 5 seconds; after that any click closes it (and still does what the
click does), **Esc** closes it at any time. Leave it and the part stays unlocked. Only parts unlocked with that box get
it – unlocking in 2 Structure or the right-click menu does not. Ctrl+Z: Unlock and the move are two steps, Lock it
again one.

When it cannot move, the status bar at the bottom says why at once and nothing starts:

- *"'…' is locked in place – click Unlock in the popup, or right-click it > Unlock so it can move …"*: click
  **Unlock** in the box by the mouse, or unlock it as in step 1.
- *"The animation is built: a move now would be undone at the next Build …"*: click **Stop it to move joints by
  hand** at the top of 4 Motion, move it, then **Build & play** again – the new place is kept.
- *"Parts keep their size from the CAD model"*: **S** never scales a part.
- In the **Client view** nothing can be selected or moved.

Good to know: **Go to pose** puts subassemblies back where that pose had them – save the pose again after a move
(4 Motion > Poses & exploded views). To move something **for good** (it stays through poses and Build), use
[Place](#place) instead. A part with a joint keeps moving with its joint.
For a part behind the part you can see, use [Pick from list](#pick-from-list).

<a id="place"></a>
### Move, turn and remove: Place

<img class="panel" src="img/panel_2_place.png" alt="Place">

**2 Structure > Place** moves and turns a model, a subassembly or parts **by numbers** and keeps them there. The same
panel opens in a window of its own from the right-click menu: **Move / turn…**.

1. Select what you want to place: click it in the view, or click its row in 2 Structure. The name shows at the top
   of Place. A closed lock beside it means **Locked in place**: click the lock to free it (from the right-click menu's
   **Move / turn…**, a small box by the mouse offers **Unlock** first).
2. Choose **World** (positions and turns in the world's X / Y / Z) or **Model axes** (how far it is from where the
   CAD file has it, along the model's own axes – 0 means on its CAD place).
3. Type a number in **Position (mm)** or **Turn (°)**, or click **–** / **+** to step it (the **Step** row under the
   fields: 10 or 100 mm, 15 or 90°). A turn turns it about the middle of its box.
4. **Snap** rounds what you type or drag (1 / 10 / 100 mm, 5 / 15 / 45°). Off keeps the exact number.
5. Or move it with the mouse: **Move with mouse** / **Turn with mouse** (X / Y / Z keeps to that axis, type a number,
   click to place, Esc cancels), or drag the **arrows and rings** that show on it while Place is open (switch them
   off with **Arrows and rings**).
6. **Move by**: type a distance (e.g. 4000 mm) and pick **X**, **Y**, **Z** (World or the model's own axes, as step 2
   says) or **Edge**: **Pick an edge**, then click an edge of a part in the view – a deck's side, a rail – and **Move
   by** moves it that far along that edge. A minus distance moves the other way.
7. **Put on the floor** moves it straight down (or up) until its lowest point sits on the floor (the floor
   of the workshop building it is in, the terrain's ground, else the surroundings' floor or height 0). **Back to the CAD place** puts a subassembly or part back where the CAD file has it;
   for a whole model the button is **Back to where it was imported**.

To put something down **on the ground, a floor, a quay or a deck**, drag it there: [Drag over the
ground](#ground-drag).

What a Place move does:

- **It stays.** Build & play, poses, Reset pose, saved scenes and a model update keep the new place (a move with **G**
  / **R** by hand is a pose's move: Go to pose and Reset pose put it back).
- **A whole model** moves with everything on it: joints, cylinders, mechanisms, hoses, cables, labels and cameras
  that ride on its parts.
- **A subassembly with a joint** (the boom on its pin): when you move everything the joint moves, the joint's axis
  goes with it. When the joint also moves other parts, only what you chose moves and the axis stays.
- **A built animation** is taken off first – Build again afterwards.
- In the **Client view** nothing can be moved.

<a id="ground-drag"></a>
### Drag anything over the ground

<img src="img/view_ground_drag.png" alt="The test crane dragged over a hillside: dots where it touches the ground, a box by the mouse">

Take hold of a machine, a subassembly or a prop, drag it over the background and let go: it stands on what is under it –
the terrain, a workshop floor, the quay, a ship's deck, a road, another machine's platform. Nothing sinks into the ground
and nothing floats above it.

1. **Select it** – a whole model (click a part, then **Top** in the view's header, or its row in 2 Structure) or a
   prop.
2. **Press on it and drag.** While you drag, dots show where it touches the ground, and the box by the mouse says how
   far it went, what it stands on, how much it leans and the largest gap under it.
3. **Let go**: it stays there. **Ctrl+Z** takes the whole drag back; **Esc** or the right button while you drag puts
   it back too.

Pressing on anything else – the ground, a part that is not selected – selects as always, and the middle button and the
wheel turn and zoom the view, also while you hold something.

**The button.** **Drag over the ground** in 2 Structure > Place and in the right-click menu does the same without holding
the mouse button: the thing comes to the mouse, a click puts it down. A part that is **Locked in place** is not dragged
on its own: the button then offers its whole machine (*"Drag 'CRANE' over the ground"*).

**Upright or leaning** – the two buttons under it in Place, kept for each thing:

- **Stay upright** – a crane, a cabinet, a container. It stands level on the highest ground under it; the largest gap
  under it is said, so you see what needs packing.
- **Follow the ground** – vehicles, tracks, a trolley. It leans until it rests on at least three points and keeps
  pointing where it pointed. Above 15° the box says so.

The app starts with Follow the ground for what has wheels or tracks, else Stay upright. One click changes it, also after
the drag; **L** changes it while you drag.

While you drag:

| Key | What it does |
| --- | --- |
| **R** / **Shift+R** | turn 15° / back; **R 9 0** = 90° |
| **Ctrl** (hold) | no catching on the edges and corners of what stands around |
| a number, e.g. **6** or **6; 2** | exactly 6 m the way you drag (6 m and 2 m to the side); then **Enter** |
| arrow keys | one step (Place's **Step**) |
| **H 0 . 2** | 0.2 m above the ground (minus = below: feet sunk in the ground) |
| **L** | upright / leaning |
| **Page Up** / **Page Down** | the next level: a platform, a roof, the floor under it |

- **Under a roof it stays under the roof**: in a workshop the machine runs on the floor. Point at a deck or a platform and
  it goes up on it.
- **Height above it** in Place keeps it a little above the ground (feet that are not in the model) or below it (a
  foundation).
- **The ground under it changed** (you raised the terrain, moved the floor): nothing moves by itself. The button under
  the two choices then says *"The ground under it changed: stand on it again"* – click it. **Stand on it again** is also
  the way to put something down where it is, without dragging.
- Everything on it comes along – joints, cylinders, cables, hoses, labels, cameras that ride on it. A cable to something
  that stays behind is drawn anew between the two, and the message says so.
- A big model (or one with hoses, cables or a built animation) shows its outline while you drag and moves when you let
  go; a built animation is taken off – **Build & play** again.
- On a ship with [vessel motion](#vessel-motion) on, it is put down with the ship at rest and moves with the deck after.
- In the **Client view** nothing can be moved.

<a id="remove-model"></a>
### Remove a model, subassembly or parts

**Remove…** – at the bottom of Place, in the selected row's box in 2 Structure, in the right-click menu, and outside
Full access the **Delete** and **X** keys – opens a window that lists what goes with it:

- the parts, its joints, cylinders, mechanisms and way covers, hoses and drag chains, cables, drums, tracks, labels,
  logos and stickers on it, and animation steps that only move it;
- what only loses something: a joint that keeps moving other parts, a camera step that looked at it.

Click **Remove** to take it all out of the project, or **Close** to keep it. **Ctrl+Z** brings everything back in one
step. Saved poses and scenes keep working. The import stays: **1 Import > Imported models** brings a removed model
back.

**Remove or Clean-up?** Remove takes things out of the project for good (only Ctrl+Z brings them back). **Clean-up**
(below) only takes parts out of the view and the renders – the joints and everything else stay, and **Restore all**
brings them back at any time.

<a id="copy-paste"></a>
### Copy and paste a model, subassembly or parts

**Copy** and **Paste** – at the bottom of 2 Structure > Place, in the right-click menu (**Copy**, **Paste here**), and
outside Full access **Ctrl+C** / **Ctrl+V** – make a second one of a model, a subassembly or parts, **with its joints
and mechanisms**:

1. Select the part, subassembly or top row of the model in **2 Structure**. Click **Copy** in **Place**, or press
   **Ctrl+C** with the mouse over the view outside Full access.
2. Click **Paste** (or **Ctrl+V**): the copy stands **beside the original** (along X, a tenth of its width
   between). Right-click a spot and **Paste here**:
   it stands there (the middle of its box over the spot, on it).
3. The copy is selected, free to move, and **Move / turn** opens for it: type where it goes, or drag its arrows.
   At the bottom the window says what came along and what was left out. **Ctrl+Z** takes the copy away again.
4. Another project open? Paste there too: [Paste in another project](#paste-across).

**What comes along:** its parts (they **share their shapes** with the original, so the project hardly grows), their
looks and groups, its **joints** (limits, the pose it is in, couplings between them), **cylinders**, **mechanisms**,
**way covers**, **hoses and drag chains** whose both ends are in the copy, **labels** on its parts, **logos and
stickers** and **welds** whose two parts are both in the copy ([Welds](#weld-copies)). Names count up: the copy of "TEST.CRANE" is "TEST.CRANE (2)", its joint "Boom (2)", the next one "(3)".

**What reaches outside the copy is left out – the copy moves by itself:** a joint that also moves parts outside the
copy, a cylinder, mechanism, hose, way cover or weld with a piece outside, and a coupling to a joint outside the copy (the
copied joint then moves on its own). A joint that sat on something outside sits on the copy. A **cable read from
CAD** comes along with its **drum or carousel** when the cable, every part it runs over and both its ends are in the
copy: it is read again on the copied parts, with its own speed joint "Cable <name> (2)", and the copy's sheaves turn
with it. A roller or sheave whose cable stays behind keeps its joint on the copy (it turns by itself). **Drawn cables, cables into the sea, tracks**, trail lines, animation steps and cameras stay with the
original – the window names them: add them on the copy where you need them.

**Model updates:**

- A copy of a **whole model** is a second one of the same model: when you update the original to a new revision of
  its STEP file (**1 Import > Update to new revision…**), the copy is updated too, and the other way round. Each keeps
  its own place, joint positions and work.
- A copy of a **subassembly or parts** becomes a model of its own (its own top row in 2 Structure) with its own parts.
  It stays as it is when the original is updated, and it cannot be updated itself: update the original, then copy it
  again.

<a id="use-setup-on"></a>
### Use this set-up on… – the same winch, roller or cradle set up once

A ship often has several of the **same** winch, deck roller or cradle in its CAD. Set **one** of them up by hand – its
joints, couplings, cylinders, mechanisms, its cable rollers –, then put that set-up on all the others at once:

1. Right-click the one you set up (a click picks its sub-assembly) and choose **Use this set-up on…** – or select it
   and click **Use this set-up on…** in 2 Structure > Place.
2. A window lists every sub-assembly in the project that is **the same**: the same parts, as many of each, in the same
   places inside it – wherever it stands and however it is turned. All are ticked; untick the ones that must stay as
   they are. The window also names one that **is not the same** and the part that differs ("WINCH 5 – 'WINCH MOTOR' has
   another shape or size there"). A **mirrored** one is not the same either: a right-hand door next to a left-hand one
   is named ("'LEAF LH' is mirrored there") – set that one up by hand. One that **already has a set-up** – a joint, a
   cylinder, a mechanism, a hose, a cable, a drum, a way cover or a track on its parts – is named and left alone, so
   pressing it twice puts nothing on twice.
3. Click **Make**. Each one gets the source's **joints** (with their limits and couplings), **cylinders**,
   **mechanisms**, **way covers**, **hoses and drag chains** and the **cables read from CAD with their drums** – each
   where it sits on its own parts. One **Ctrl+Z** takes it all away again. With **many** copies (25 or more) the bottom
   line of the window counts them ("120 of 499 – Esc stops"). **Esc** stops: the ones done keep their whole set-up, the
   others are as they were, and one Ctrl+Z takes it away from those too.

**Names:** a name with the source's name in it gets the other's ("WINCH 1 drum" → "WINCH 2 drum"), any other gets the
other's in brackets: "Drum (WINCH 2)". When the copies all have the **same name** (a supplier's file calls each one
"PART"), each is named by **where it stands** instead, in the window and on its joints: "Support – row 2, no. 3". The
place is read in the model's own directions: the copies are numbered from the model's origin outwards along the
direction they spread most ("no. 1" nearest), copies on both sides of that line are **left** / **right** (looking
outwards), and several rows on one side are **row 1** (nearest the line), **row 2** … – only the words that are needed.
The window names the one you set up too ("… (this one)").

**What reaches outside it:** a joint that follows something outside – a roller that turns with a cable, a jaw that slides
with the chuck's scroll – keeps following **the same** thing, and goes the way it must **where it stands**: all four jaws
of a chuck go in together, a roller over the cable (the same one upside down) runs with it, one that stands turned round
gets its ratio with the other sign. Then its **lowest and highest limit swap** too, so it stops at the same place of the
cable. A roller that stands askew to the cable turns that much slower. When the place alone does not say which way – a
clamp at a quarter turn from the one you set up, worked by the same cylinder; a support roller lifted above the
turntable; a friction wheel nearer the middle, perhaps inside a ring –, the window **asks**: choose **Same way** or **Other way** behind its name. Leave it open and it goes as on
the one you set up, and the message names it so you can check it: move what it follows and look.

A roller that turns with a **turning** joint (a support roller under a carousel) gets the ratio **its own place** needs:
one further out turns faster, as the carousel's surface moves faster there (the source's ratio stays where the radius is
the same). When that cannot be worked out – the source's ratio is not that of a roller on the carousel, or the copy
stands another way to it – the copy keeps the source's ratio and the message names it: **check its ratio**. A joint
that sits on the deck sits on the deck. A joint, cylinder or hose that also moves or ends on parts outside it is not
put on (the window says which). Labels, logos and welds stay on the one you set up.

**Model updates** keep it: the joints sit on the other winches' own parts, as if you had made them by hand.

<a id="pattern"></a>
### Pattern… – copies in a row, a grid, a circle or along a line

Three CNC mills side by side, ten cranes along a quay, pallets in a grid – and you can still change the number and the
distance next week.

<img class="wide" src="img/window_pattern.jpg" alt="Pattern of the test crane: the window and the outlines in the view, one copy left out">

1. Select a machine, a sub-assembly or a part and choose **Pattern…** – in the right-click menu, in 2 Structure > Place
   or in 2 Structure > **Patterns**. A small window opens and the view shows an **outline** for every copy.
2. Choose what the copies are:
   - **Light copies** show the original: its looks, the pose it is in, what is hidden. Move the original's joints – by
     hand or in an animation – and all light copies move too. Each adds one object.
     They cannot be posed or painted on their own.
   - **Working copies** have their own parts, joints and looks, as [Copy and Paste](#copy-paste) makes them.

   The window says how many objects each kind adds. When working copies would add more than about 5,000 objects it
   starts on light copies.
3. Choose **Row**, **Grid**, **Circle** or **Line** and type the numbers – or **drag the arrows** in the view: the one
   at the first copy is the distance, the one with a box at the end the number. The distance is **Between middles**, the
   **Free space** between the machines, or the **Total length** of the row. On a circle, **Turn with the circle** turns each copy
   along.
4. **Line:** **Draw** (click the points on the floor, Enter when done), **Pick an edge** (click a straight edge of a
   part, for example a quay's), or **Road or curve** – one that is in the project. **Beside the line** moves the copies
   to the left of it (minus: to the right).
5. One must stay empty? **Leave out by clicking**, click its outline (it turns red), Enter. Click it again to have it
   back.
6. Press **Make**. One **Ctrl+Z** takes the whole pattern away.

**Change it later:** 2 Structure > **Patterns** lists every pattern. **Change…** opens the same window with its numbers.
Working copies stay the same copies: a pose, paint or place you gave one is kept. When fewer copies would take one with
your own work away, the window says so and you tick **Remove copies with my work too** – nothing goes unasked.

**One copy on its own:** click it, then (right-click or in Patterns) **Make this one a working copy**, **Take it out of
the pattern** (it becomes a machine of its own) or **Leave this one out**. **Put back** brings the left-out ones back.

**Good to know:**

- Move the original and the light copies move along; a model update of the original shows in them at once. Remove the
  original and its light copies go too (the window says so); working copies stay.
- Light copies are in every picture, video and render-queue job. **Parts list (CSV)…** counts their parts and masses
  too. Tick **Hidden parts too** for hidden copies. Light copies are **not** in the clash check, the web 3D model and
  mesh exports, and they are not copied to another project. Those places say so: use working copies there.
- **Each on the ground** puts every copy on the floor height; it does not follow hills yet.

<a id="parts-library"></a>
### Parts library: parts you can resize

<img src="img/panel_parts.png" alt="2 Structure > Parts library with a beam selected: its size as text, all its sizes, what it stands on">

Beams, bolts, pipes, wheels, gears, bearings, motors, belts and more, made by the app in any size that exists. A part of
the library is an ordinary part: looks, groups, joints, the clash check and the web 3D model treat it like one of your CAD.

**Controls and handling** are among them: control cabinet, button box, signal lamp, hand wheel, handle, knob, clamping
lever, castor, pressure gauge, sensor and light fitting. A button box and a signal lamp take their colours as words
(*stop green red*), in the box or in the field **Colours** under **All sizes**.

**Put one on your machine**

1. Open **2 Structure > Parts library** and click **Add a part…**. The [Assets window](#assets-window) opens on
   its tab **Parts**. **Find** works in English, Dutch and German ("bout", "Schraube", "bolt").
2. Double-click a picture. The window closes unless [Keep open](#keep-open) is ticked and the part hangs on your mouse. (The pictures under the button are the ones you
   used last: one click takes them.)
3. Move over the machine and **click where it goes**:
   - on a **face** it stands on that face;
   - in a **hole** a bolt or a bearing takes the hole's size, and a bolt the length the hole wants;
   - on a **shaft** (its round side or its flat end) a wheel, a gear or a coupling takes the shaft's size, and it turns with the shaft when the shaft has a joint;
   - next to a **part of the library** with a shaft – a motor, a gearbox – it goes on that shaft.

While it hangs on the mouse:

| Key | What it does |
| --- | --- |
| type a size: `HEB 200`, `M16 x 60`, `DN 100` | the part takes it after a short pause, or at once with **Enter** |
| **R** | turns it 15° |
| **L** | beams, pipes, shafts and cylinders: from point to point. Click where it starts and where it ends; a pipe takes a third point and gets its bend. A **pipe line**, a **handrail**, a **fence** and a **cable tray** go on for up to 40 points: click on, **Enter** ends it. The line catches the X, Y and Z directions (hold **Ctrl** for a free one); type `2400` for an exact length |
| **Enter** | ends a line of several points where you clicked last; a length you typed counts as the last piece |
| **Backspace** | takes back a letter, or the last point |
| **Esc** or the right button | stops, nothing is left behind |

Press **Enter** after a size before using **R** or **L**. If a part has an example starting with that letter, the app
waits for more letters. Type `RHS 200 x 100 x 8`, `L 100 x 10 x 2000` or `right` in one go. For the shortcut alone,
press **Enter** after the letter, click or wait a moment.

It is one step back with **Ctrl+Z**. On a big machine (25,000 parts) putting one in takes some 3 to 6 seconds; the text by
the mouse says how long before it starts.

<a id="parts-kinds"></a>
#### All the parts

In the Assets window the tab **Parts** shows the pictures of all kinds together, page by page; type a word in **Find** (*bolt*,
*handrail*, *HEB*, *DN 200*, *M20*, *bollard*) to see only those. A kind added later shows up there by itself.

<!-- parts-table:start (tools/parts_guide.py) -->

**Fasteners**

<img src="img/parts_fasteners.png" alt="Fasteners: every part of this group at its usual size">

| Part | Type for example | Goes on |
| --- | --- | --- |
| Bolts for a hole pattern | `8 x M16 on 240, clamps 40` · `12 x M20 on 295` | a face, a hole pattern |
| Countersunk screw | `M8 x 25` · `M12` | a face, a shaft or hole |
| Eye bolt (swing bolt) | `M12 x 75` · `M20` | a face, a shaft or hole |
| Hexagon bolt | `M12 x 50` · `M20` | a face, a shaft or hole |
| Hexagon screw | `M12 x 40` · `M20` | a face, a shaft or hole |
| Levelling foot | `M16 x 100` · `M12 x 80 plate 50` | a face |
| Nut | `M12` · `M20` | a face, a shaft or hole |
| Socket head cap screw | `M8 x 30` · `M16` | a face, a shaft or hole |
| Stud | `M16 x 100` · `M20` | a face, a shaft or hole |
| Washer | `M12` · `M20` | a face, a shaft or hole |

**Steel, stairs, fences**

<img src="img/parts_steel.png" alt="Steel, stairs, fences: every part of this group at its usual size">

| Part | Type for example | Goes on |
| --- | --- | --- |
| Angle | `L 100 x 10 x 2000` · `60 x 60 x 6` | a face, a line |
| Beam | `HEB 200 x 3000` · `IPE 240 x 2,5 m` | a face, a line |
| Cable tray | `4 m x 200` · `6000 x 400 x 110` | a face, a line |
| Channel UPN | `UPN 200 x 3000` · `UPN 100 x 1,5 m` | a face, a line |
| Column with plates | `HEA 200 x 3000` · `HEB 300 x 4 m x 25` | a face, a line |
| Flat bar | `FL 100 x 10 x 2000` · `50 x 8` | a face, a line |
| Grating | `1200 x 800` · `1000 x 1000 x 40 x 3` | a face |
| Handrail | `4 m` · `6000 x 1200` | a face, a line |
| Ladder | `6 m` · `3500 x 450` | a face |
| Plate with holes | `300 x 200 x 15` · `400 x 400 x 20, 4 x 2 x M20` | a face |
| Round tube | `Ø 60.3 x 4 x 2000` · `CHS 168.3 x 6.3` | a face, a line |
| Safety fence | `6 m` · `3000 x 2300` | a face, a line |
| Square tube | `100 x 100 x 5 x 2000` · `RHS 200 x 100 x 8` | a face, a line |
| Stairs | `3000 x 1000` · `2,4 m x 900 x 35` | a face |
| Walkway | `4 m x 1000` · `6000 x 800 x 200` | a face, a line |

**Pipes and valves**

<img src="img/parts_pipes.png" alt="Pipes and valves: every part of this group at its usual size">

| Part | Type for example | Goes on |
| --- | --- | --- |
| Ball valve | `DN 50` · `DN 100` | a face, a shaft or hole |
| Butterfly valve | `DN 150` · `DN 200 gearbox` | a face, a shaft or hole |
| Flange | `DN 200` · `DN 100 blind` | a face, a shaft or hole |
| Flanged joint | `DN 200` · `DN 100 neck blind` | a face, a shaft or hole |
| Flat gasket | `DN 200` · `DN 100 x 3` | a face, a shaft or hole |
| Gate valve | `DN 100` · `DN 200` | a face, a shaft or hole |
| Pipe along a line | `DN 100 x 1000 x 1500 x 600` · `DN 80` | a face, a line |
| Pipe cap | `DN 200` · `4"` | a face, a shaft or hole |
| Pipe clamp | `DN 100` · `DN 200 U-bolt` | a face, a shaft or hole |
| Pipe support | `DN 200 x 800` · `DN 100 x 1.2 m` | a face |
| Pipe with flanges | `DN 200 x 800 x 600` · `DN 100 x 3 m` | a face, a shaft or hole, a line |
| Reducer | `DN 200 x 100` · `DN 100 x 50 flat` | a face, a shaft or hole |
| Tee | `DN 200 x 100` · `DN 150 x 150` | a face, a shaft or hole |

**Drives and wheels**

<img src="img/parts_drives.png" alt="Drives and wheels: every part of this group at its usual size">

| Part | Type for example | Goes on |
| --- | --- | --- |
| Ball bearing | `6205` · `6310` | a face, a shaft or hole |
| Bearing in a housing | `UCP 206` · `40 square flange` | a face |
| Chain with two sprockets | `08B 17:34 x 310` · `16B 17:51 x 900` | a face, a shaft or hole |
| Electric motor | `4 kW` · `132M flange` | a face |
| Gear pair | `m4 24:48` · `m6 12:36 x 60` | a face, a shaft or hole |
| Hydraulic cylinder | `80/45 x 500` · `50/28 x 300, 120 out, balls` | a face, a line |
| In-line gearbox | `132, 25:1, motor 100` · `100, 10:1, shaft` | a face, a motor shaft |
| Jaw coupling | `28 x 38` · `LM7 42 x 48` | a face, a shaft or hole |
| Rack and gear | `m4 24 x 1000` · `m6 20 x 2000` | a face, a shaft or hole |
| Shaft with keys | `50 x 600` · `80 x 1500 one key` | a face, a shaft or hole, a line |
| Toothed belt with two pulleys | `8M 24:48 x 250 x 30` · `5M 20:60 x 300` | a face, a shaft or hole |
| V-belts with two pulleys | `SPA 125:250 x 500` · `3 x SPB 180:355 x 900` | a face, a shaft or hole |
| Wheel with tyre | `400 x 100` · `315/80 R22.5` | a face, a shaft or hole |
| Worm gearbox | `125, 31.5:1` · `80, 1:10` | a face |

**Controls and handling**

<img src="img/parts_controls.png" alt="Controls and handling: every part of this group at its usual size">

| Part | Type for example | Goes on |
| --- | --- | --- |
| Button box | `3 stop green red` · `1 emergency stop` | a face |
| Castor | `125` · `160 fixed` | a face |
| Clamping lever | `78` · `M10` | a face, a shaft or hole |
| Control cabinet | `800 x 2000 x 500` · `1200 x 2200 x 600` | a face |
| Hand wheel | `200` · `250 x 20` | a face, a shaft or hole |
| Handle | `128` · `180 x 26` | a face |
| Knob | `40` · `M8` | a face, a shaft or hole |
| Light fitting | `1200` · `600` | a face |
| Pressure gauge | `63` · `100 back` | a face, a shaft or hole |
| Sensor | `M18` · `M12` | a face, a shaft or hole |
| Signal lamp | `70 250 red amber green` · `60 100 red green` | a face |

**Ship and quay**

<img src="img/parts_ship.png" alt="Ship and quay: every part of this group at its usual size">

| Part | Type for example | Goes on |
| --- | --- | --- |
| Bollard | `250` · `400` | a face |
| Chock | `250` · `400` | a face |
| Cone fender | `900` · `1200` | a face |
| Container corner fitting | `top` · `bottom` | a face |
| Cylinder fender | `300 x 1500` · `600 x 2000` | a face |
| D fender | `200 x 200 x 2000` · `300 x 300` | a face |
| Deck padeye | `45 x 150 x 25` · `65 x 200 x 35 x 300` | a face |
| Hatch cover | `600 x 600` · `800 x 1200` | a face |
| Ladder rungs for a hull | `8 x 450 x 300` · `12 x 500` | a face |
| Manhole cover | `600 x 400` · `800 x 600` | a face |
| Mooring cleat | `300` · `500` | a face |
| Mushroom ventilator | `DN 400` · `DN 600 x 900` | a face |
| Roller fairlead | `200` · `300 x 3` | a face |
| Sea-fastening plate | `500 x 300 x 20` · `800 x 400 x 30` | a face |
| Sea-fastening stopper | `250 x 200 x 250 x 20` · `400 x 300` | a face |
| Twist lock | `right` · `left` | a face |
| Weathertight door | `1400 x 750` · `1600 x 900` | a face |

<!-- parts-table:end -->

Three things to know when a part does not land where you meant it:

- A **hole** or a **shaft** is found only when the mouse is right over its round face (look **into** the hole, or at the side
  of the shaft). The text by the mouse says *in the hole Ø 26 of …* or *on the shaft Ø 100 of …*; when it only says *on …*,
  move a little or turn the view and look again, before you click.
- Over a shaft of a **library part** (a motor, a gearbox) the new part goes on that shaft; a little beside it, it goes on the floor.
- The pictures in the window are made one by one when you open it the first time: a blank one is on its way.

<a id="parts-holes"></a>
#### A bolt in every hole

Pick **Bolts for a hole pattern**, move **inside one hole** of the flange or foot and click: every hole that belongs to it gets a
bolt, with a washer and a nut. The thread is the biggest that goes through the smallest hole, the length follows from how thick the
part is. When there is no room behind the holes, the bolts screw into the part (no nuts). Type first to choose other things:
*M20*, *socket*, *stud*, *nuts*, *washers*. A thread you type stays chosen, even *M16*. If the smallest hole is too small,
the message gives both sizes in mm. Type a smaller thread or click to put the bolts in anyway. Selected afterwards, all of it is under **All sizes**. A click on a flat face instead of in a
hole puts the set there with the pattern you type: *8 x M16 on 240, clamps 40*.

<a id="parts-drive"></a>
#### A pipe line, a motor and a gearbox

- **A pipe with a bend:** pick **Pipe with flanges**, type `DN 100`, press **Enter**, then **L**. Click the start, move along the first
  leg, type `2000` and click the corner. Move in the new direction, type `1000` and click the end. Flanges and bolts are
  at both ends; **All sizes** takes them off. For more corners use **Pipe along a line**: up to 40 points, **Enter** ends it.
- **A motor and its gearbox:** put the **Electric motor** down, then pick the **In-line gearbox** and click on the motor's shaft end.
  The gearbox takes the motor's flange, and the two turn together. Drag the motor's joint in [4 Motion > Joints](#move-joints).
- Put a sprocket, pulley or gear on the gearbox's shaft in the same way: it takes the shaft's size and turns with it.

The lesson **Parts you can resize** ([Learn](#learn-parts)) goes through all of this on the test crane.

<a id="parts-size"></a>
#### Change its size

<img src="img/view_parts.png" alt="A beam on the test crane with its green arrows; the text by the mouse names the size">

Click the part. Then either

- **type its size** in the box: `HEB 220 x 900` and Enter. Only what you type changes; or
- **pull a green arrow** in the 3D view. The size jumps to the next one that exists, the new shape shows as an outline, and
  letting go makes it. Esc leaves it as it was; or
- open **All sizes** and change one number.

When a size does not exist, the app takes the nearest one and says so (*"HEB 210 does not exist: HEB 200 is the nearest"*).
**Make it … anyway** under it makes exactly what you typed. The i beside the text shows all of it.

**Take the new shape** shows when a newer version of the app draws this kind better: your part keeps its old shape until you
click it. The text above it says first what gets another size (*"New shape: height 200 mm instead of 192 mm"*).

<a id="parts-own"></a>
#### Keep a part as your own

A beam your workshop always uses, a motor in your colour: keep it once, use it in every project.

1. Click the part, then **Keep this part…** in its box.
2. Give it a **Name**, and pick where it goes under **Keep in**: your own folder, your department's or your company's (the
   folders of [Fresing Settings > Locations](#locations) you may write to).
3. When the name exists, choose **Keep both** or **Replace**. Press **Keep**.

It stands in **Add a part…** under **My own**, with its picture, and goes on your mouse like any other part. Its size and its
looks come along, its joints do not: press **Make it turn** again. A Blender material, painted faces and stickers stay behind;
the app says so.

Only the settings are kept, a small file. A kept part never changes by itself, and neither do the parts you placed from it. When
the app draws that kind better later on, the text by the mouse says what is different before you click.

A file the app cannot use stays in the list with the reason: it is damaged, it was made with a newer version of the app, or
this version does not have that kind of part.

<a id="parts-step"></a>
#### Save it as STEP

For Inventor, Fusion or a supplier: true solids in mm, with names and colours.

1. Select one part of the library, or several (**Shift**-click). Parts of your CAD models in the selection are left out.
2. **Save as STEP…**, pick a folder and a name. Tick **Where it stands** to keep every part at its place in the project, turned
   as it is now. Without the tick one part lies at the zero point of the file, several stand side by side.
3. The file is written beside the app: the button shows how far it is and you can go on working. **Esc** or the **X** stops it;
   nothing is left behind then.

<a id="parts-turn"></a>
#### Make it turn, let it go

- **Make it turn** gives a wheel, gears, a belt or a chain its joints. Gears and belts turn together at the right ratio. You find
  the joints in [4 Motion > Joints](#move-joints). The same button takes them away again.
- **Let go** frees a part from what it stands on; it stays where it is. **Fix it to…** and a click on a part make it go along again.
- **Let it push…** (hydraulic cylinder): first draw the cylinder from pin to pin – a click on each pin. Then press the button, click the
  part its foot sits on and the part its rod pushes: it grows and shrinks as the machine moves.
- The bin removes the part with its joints.

The parts library is not there in the Client view.

<a id="paste-across"></a>
### Paste in another project

To paste a copied model, subassembly or part into another project, keep the app that copied it open until you paste.

1. In the first project select what you want and click **Copy** (or press **Ctrl+C**).
2. Open the other project in the same window, or switch to a **second Fresing Render window** on this PC.
   Use **2 Structure > Place > Paste**, or press **Ctrl+V** over the view outside Full access.
3. It comes with everything [Add model from project](#from-project) brings – its **joints, cylinders, mechanisms,
   way covers, hoses, cables with their drums and carousels, labels, logos, welds** and its **looks** – and stands at
   **its own coordinates** (where it stood in its own project). **Paste here** (right-click) puts it where you
   clicked. Pasted back into the project it came from, it lands beside the original.
4. It is selected and **Move / turn** opens for it. The window's note says **"Pasted … from project <name>"** and
   what was left out. **Ctrl+Z** takes it away again.

The copy lasts **until your next Copy** or until the app that copied it closes. Copy keeps it in a small project file
in your temporary folder (a copy of the project as it is at that moment; the app removes it when it closes) – so a
Copy in a big project takes a moment longer. In the project you copied in, Paste works as before and reads no file.

<a id="from-project"></a>
### Add model from project – a model from another project

**1 Import > Add model from project…** brings a model or a subassembly that you set up in **another project** into
this one – with everything a copy brings: its **joints, cylinders, mechanisms, way covers, hoses and drag chains,
cables with their drums and carousels, labels, logos and welds**, and its **looks**. Build a ship's modules – the crane,
the deck machine, the hull – in projects of their own and put them together here.

1. Click **Add model from project…**. A window opens with your **recent projects** at the top: click one, or pick a
   file with the folder button.
2. The window shows the project's picture and **its models** with their part counts – at once, also for a big
   project: every save writes its list of models into it. A project last saved by an older version has no such list:
   the window then says **"Reading the project… N s"** while it reads it in the background (you can keep working, or
   click **Cancel**). Tick the models you want; the arrow beside a model shows its subassemblies, to bring only one of
   them.
3. **Beside what is there** off (the default): each model stands at **its own coordinates** – modules drawn on one
   ship's coordinates line up as on the ship. Ticked: it lands beside the models already here.
4. Click **Add**. The models are selected and **Move / turn** opens: type where they go, or use **Move by**. The
   window's last line says what came along and what was left out. **Ctrl+Z** takes it all away again in one step.

- **Workshops** (made in the Surroundings maker): under the recent projects, **Saved workshops** lists the workshops
  saved in your Surroundings folders (Mine, Department, Company) with a small picture from above; and a picked project
  that has a workshop shows a row **Workshop · 2 rooms · 40.0 × 22.0 m …** under its models. Tick it like a model.
  **Beside what is there** ticked puts the workshop round the machine; off, it keeps its own place. When this project
  has a workshop already, choose **Replace it** or **Add to it** (a hall built onto the side shares its wall) just above
  **Add**. Models and workshop come in together, in one Ctrl+Z step; the machine never moves.
- **Only what you ticked comes in.** The other project's other models never enter this one, so bringing one module
  into a big ship takes seconds, not minutes.
- **It is a copy.** A later change in the other project does not reach it; bring it again to get that change. The
  other project is not changed and need not stay where it is.
- **Looks:** a brought part keeps the look it had. When a group of the same name looks different here, its parts go to
  a group of their own ("Yellow paint (2)") – the window says so. The paint schemes that name its groups come along,
  with your own materials of every scheme, not only of the one on screen.
- **Model updates:** a brought whole model follows **its own STEP file** with **Update to new revision…**, as an
  imported one. A brought subassembly is a model of its own with its own parts and does not follow updates.
- **Left out**, as for a copy: what reaches outside what you brought, drawn cables, cables into the sea, tracks,
  animation steps and cameras. A project from a newer Fresing Render is refused (update the app first), as is the
  project that is open (use Copy and Paste there).

<a id="cleanup"></a>
### Clean-up

<img class="panel" src="img/panel_2_cleanup.png" alt="Clean-up">

Removes parts that are never seen (inside parts, tiny screws), so renders get faster.

1. Select the parts, or set **Max size** and click **Select the small parts**.
2. Click **Remove selected**. They disappear from the view and from every render, but stay in the
   project: **Restore all** brings them back.

<a id="visibility"></a>
### Visibility sets

<img class="panel" src="img/panel_2_visibility.png" alt="Visibility sets">

Saves which parts are hidden, under a name such as "Without cover".

1. Hide the parts you want out of sight with the eye in the tree, or select them and click **Hide**.
2. Open **2 Structure > Visibility sets** and click **+**. In **Save visibility set**, type a **Name** and
   click **Save**. Select the new row to see how many parts the set hides.
3. Later, click **Use** on that row to restore the saved visibility. Select a row and click ↻ to replace its
   saved visibility with what is hidden now, or − to remove the set.

