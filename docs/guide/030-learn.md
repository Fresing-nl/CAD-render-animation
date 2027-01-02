<a id="learn"></a>
## Learn – lessons on the sample projects

**Fresing > Learn…** opens a window with the lessons, in three chapters: **Basics** first, then the **Sample
projects** (the projects of the [Learning hub](#tour), each one small model with its own surroundings), then
**Workspaces**. There are three ways to learn each lesson:

- **View** – the finished project: the Learning hub opens at that sample, its first stop set up (when the Learning hub is not
  made yet, it is made first – a few minutes in the background – then press View again).
- **Show me** – the app does each step itself while you watch.
- **Build it yourself** – you do each step; the app shows you where and goes on once the project shows it is done.

<img class="panel" src="img/learn_window.png" alt="The Learn window: Basics first with its seven lessons, then the sample projects, then the folded Workspaces chapter">

<a id="learn-practice-path"></a>
### Practice path – the lessons in order

At the top of the window the **Practice path** lists the lessons to do, in this order, before you set up a machine of
your own: **Animate a camera** (Basics), **Crane**, **A short film with three cameras** and **Milling a slot** (its steps
1 to 5 are the slide axes – you may stop after them); then the part **Cable lay**: **Winch, sheaves and a moving end**,
**Drums and carousels**, **Tensioners**, **Lay vessel**, **Cable into the sea**, **The ship at sea**, **The second end over the quadrant** and **A lay as a client film**. Each row
says about how long it takes – the time a new user needed when the lessons were checked – and its button starts the
lesson in **Build it yourself**; the line above the list says how many minutes are left. When you finish a lesson in
Build it yourself its box gets a tick and its button says **Again**; Show me alone gives no tick. Under the lessons, **Then look at** opens four samples to look at with
View: a mechanism, a CNC gantry and two samples with wires on drums and moving parts. The ticks are kept on this PC only
(`fresing_practice.json` in Blender's settings folder). The Offshore workspace's Learning hub lists the Cable lay
lessons too.

**How the app works** saves its practice project in **Documents\Fresing Render\Lessons**. If the name is taken,
Show me and Do it for me add a number, so your earlier work stays.

When you **stop** a lesson or open another project, the pictures and videos that Show me or Do it for me put in the render
queue and that have not rendered yet are taken out of it again, so they do not render together with your own work. Your
own renders stay.

<a id="learn-basics"></a>
### Basics – how the app works

Seven short lessons on the test crane, for your first hour with the app. Each one starts a new project with the plain
crane:

| Lesson | What you learn |
| --- | --- |
| How the app works | the left panel, the side panel's sections 1 to 8, workspaces, Make, saving and the backups |
| Move the view | turn, slide and zoom the view with the mouse or a touchpad, look from the front, frame what is selected |
| Select parts | click a part in the view, pick a subassembly in 2 Structure, hide what is in the way |
| Move and turn a model | unlock the crane, move it 1 m and turn it a quarter turn with 2 Structure > Place, lock it again |
| Place a camera and save a view | a camera from a ready-made side, then a saved scene to come back to |
| Animate a camera | two more cameras, an animation whose camera flies a path through them, Build & play |
| Render a picture | Render this view: a picture of what the 3D view shows |

**Move the view** watches the view itself, not your keys: any way that turns, slides or zooms it counts (the mouse,
a touchpad, the gizmo at the top right of the view, the View menu).

Some steps only show you something – a part of the screen glows and the card says what it is for. In **Build it
yourself** such a step waits as long as you like; press **Got it** in the Lesson panel when you have read it.

<a id="learn-workspaces"></a>
### Workspaces – one short lesson each

The folded chapter **Workspaces** has a three-step lesson for every workspace (not All functions and not the Client
view): switch to it, look at the one thing it is for, and switch back to All functions. It has no View: open the
lesson with **Show me** or **Build it yourself**. Any way you switch counts – the Workspace switcher on the left panel,
or a project that is already in that workspace.

<a id="learn-samples"></a>
### Sample projects

These sample projects have lessons. The other samples have **View** only.

- **Crane** (21 steps) – a light look, **Find joints…**, a rotate joint and a joint on it, the review of the motions,
  a camera, a saved scene, an animation with a step, **Build & play**, a camera on the time line, an exploded view,
  a picture in the render queue, a lead motion, the boom’s real speed, a film note and a check before sending.
  The last two steps show how to share a film with a colleague and prepare a question for your AI.
- **Milling a slot** (14 steps) – three slide axes, the bit and the workpiece, raw steel, chips, a close-up, the cut
  in two steps and **Build & play**. After **A picture of the cut** comes **Take it apart**.
- **Weather and time of day**, **Parts you can resize**, **Lay vessel**, **Winch, sheaves and a moving end** and
  **A short film with three cameras**.
- **Drums and carousels**, **Tensioners**, **Cable into the sea**, **The ship at sea**,
  [**The second end over the quadrant**](#learn-second-end) and [**A lay as a client film**](#learn-lay-film).

<a id="learn-parts"></a>
**Parts you can resize** – lesson (13 steps) on the test crane with the [parts library](#parts-library): a beam typed as a
size, made longer with its green arrow, a size that does not exist, a bolt in every hole of the pedestal, a pipe with a bend
and flanges, a motor with a gearbox on its shaft, gears that get their joints with **Make it turn**, a part kept as your own
and placed again, and all of it out as a STEP file. Show me and Do it for me use temporary folders for the kept part and the STEP file.
When you use **Keep this part…** or **Save as STEP…** yourself, the part stays under **My own** and the file stays in
the folder you picked. You can remove them afterwards.

<a id="learn-lay"></a>
**Lay vessel** (10 steps) lays one power cable from a workboat: import the lay line, a turning joint for the loading
arm, the cable drawn from the carousel over the guide sheave and the inlet chute, through both tensioners and over the
stern chute, the sea and the cable's end on the seabed (20 m deep, a 35 m layback you type), both tensioners gripping,
a cable motor named Lay that pays out 2 m (12 m/min for 10 s), a camera under water that looks at the touch-down point
with the sea cut away, Build & play, a Draft picture in the render queue, and the tightest bend and the pull along the
cable (a smallest bend typed from a data sheet names where the cable bends tighter). While it plays the carousel turns, the arm
swings with the layers and the tensioners' tracks run with the cable. The model is the lay line alone (no quadrant):
the import gives exactly what the lesson works on.

The steps explain the cable-lay words where they first come up: carousel, tensioner, stern chute, touch-down, layback
and the cable's smallest bend (MBR). The lesson's cable passes its own bend check – the guide sheave and both chutes
are larger than its MBR of 1.2 m (10 × its 120 mm), so no bend line turns red. Steps 4 and 6 wait until their numbers
are set (the layback 35 m, not the 30 m default; 12 m/min for 10 s in the animation named Lay) and say what is still
off.

<img src="img/lesson_lay.jpg" alt="Lay vessel: the touch-down camera under water in the solid view – the stern with its chute at the top, the cable hanging down to the seabed and lying along it towards the camera">

The camera comes before Build & play, so Build keeps it: after **Save** and **Open**, **Build & play** still looks
through **Touch-down**. Do it for me also leaves a second camera, **Whole lay**, above the cut-away: the workboat,
carousel to chute, and the cable down to the seabed in one picture – click it in the camera list of 5 Scene & Render >
Camera.

<a id="learn-winch"></a>
**Winch, sheaves and a moving end** (12 steps): this lesson works on two test models side by side: the winch with its A-frame and
the small davit with its swivel head beside it. You turn the A-frame on its hinge pin (the moving end – the pin shows
only its flat end, so click the middle of that disc) and the drum, draw
the winch wire from the drum over the A-frame's two sheaves down to the chute, make it the wire part itself (the CAD
rope is swapped for the drawn wire), keep it tight when the A-frame moves, turn the davit and its swivel head, read the
davit's own wire as a cable, let its sheave swivel with the head, put the A-frame and the davit on one lead-motion
slider (the A-frame first, then the davit, 20 % overlap) and build an animation of that slider. The wire is Ø 16 mm,
so its bend check over the small sheave stays green.

<a id="learn-film"></a>
**A short film with three cameras** (12 steps): a lesson on the test crane – a joint that lifts the boom with its trolley, a hero
camera and a saved opening scene, two more cameras (front and side), an animation that starts from that scene, a
6-second camera flight through the three cameras, the boom going up beside the flight (a step that starts *with* the
one before), a cut to the front camera *after* it, the boom going down again beside the cut, Build & play, and the
film in the render queue. Name the animation **Film**, keep all four steps enabled, set the return to **3 s** and queue the video at **Draft**.

<a id="learn-drums"></a>
**Drums and carousels** – lesson (12 steps) on the spooling test model – a winch whose wire rope runs from a grooved drum over a
level-wind sheave down to a weight, and beside it a carousel whose power cable comes off its coil round a guide sheave on
a slewing arm: a slide joint for the level wind, the wire read from CAD and given its kind **Wire rope**, **Add drum**
on the drum's barrel (the app makes the drum's joint and warns that the fleet angle is too large), the level wind
following the drum's layers (the fleet-angle warning goes), a nearly full drum (150 m on it at start), a turning joint for the arm, the
power cable read with kind **Power cable** and the standard size Ø 40 mm, the **Served** look, **Add carousel** with the
arm following the layers, and a Run motor step of the wire, built and played: the drum turns, the wire comes off wrap by
wrap and the level wind goes along with it.

<a id="learn-tensioner"></a>
**Tensioners** – lesson (8 steps) on the lay line of Lay vessel: the cable drawn along the line to the stern chute, then the
tensioners' four caterpillar tracks added one by one with **Add track** (four wheels, Enter, a chain link, a pad, Enter):
each track runs with the cable's own joint, the second track of a pair makes the tensioner **grip** – its pads close on
the cable's Ø 120 mm –, the second tensioner gives a second grip, the cable goes into the sea so the tensioners hold its
pull, a **Back tension** of 5 kN shows what each tensioner holds, and a Run motor step built and played: all four tracks
run with the cable.

<a id="learn-into-sea"></a>
**Cable into the sea** – lesson (8 steps) on the sea cable test model – a stern deck with three rollers and a horn: the cable
read from CAD, the open sea as the **North Sea** (it brings 35 m of water and a current), **Into the sea** with the water
depth (15 m) and the **Layback** (20 m) typed – the cable's box says how the current pushes the hanging cable –, its kind
**Offshore power cable** Ø 120 mm, whose standard smallest bend (20 × Ø = 2.4 m) is larger than the horn's 2.0 m (the
bend line turns red), a camera at the touch-down through the cut-away (**Keep the touch-down in view**, **Fit to the
camera**), a Run motor step built and played, and **Along the cable**: the tightest bend found with **Go to frame**, then
the cable's own smallest bend from its data sheet (1.8 m) typed – nothing is red.

<a id="learn-ship-at-sea"></a>
**The ship at sea** – lesson (8 steps) on the same stern, its cable already hanging into the sea when the lesson starts: Ocean type
**Baltic**, **Vessel motion** on (the stern heaves, pitches and rolls; the cable hangs from the moving horn), **Vessel at
work** Ahead at 4 knots (the wake), the lay built and played, then the sea changed after Build (**Shallow coast**): the
built cable is worked out again as a job with a progress line and **Cancel** – Cancel takes the Build off, and Build &
play makes it again for the new sea –, a Draft picture and the video **At sea** in the render queue. The stern has no
thrusters: the Learning hub's workboat (Vessel at work) shows those.

<a id="learn-second-end"></a>
**The second end over the quadrant** – lesson (8 steps) on the workboat with its lay line: the cable's
[second end](#second-end) comes off the carousel after 5 m, the quadrant is added as **a wheel it reaches later**, **holds
the end**, goes down 20 m of water and **lets go** at 20.4 s; the end settles on the seabed, Build & play. One cable all the
way; the app moves the vessel on by itself.

<a id="learn-lay-film"></a>
**A lay as a client film** – lesson (12 steps) on the finished lay of **Lay vessel**: a lead motion that pays the cable out,
an animation of it, a cut to the whole lay and a glide to the touch-down, the first tensioner opening, a caption, a label
on the stern chute, the Fresing logo, Build & play, the Draft video in the render queue and the 3D page with its Film.
For this sample, untick **Hide part names** and tick **Film: captions** and **Film: labels** before exporting.
Hiding part names also removes the Film text. **Do it for me** includes the sample names for this export and then
restores your previous setting. If you change the options, export again to update the page.

Show me and Build it yourself start a **new project** with the sample's plain model, as the import leaves it. Your open
project is not changed – save it first. You choose when to save, except for the automatic save step in **How the app works**.

<a id="learning-hub"></a>
### The Learning hub switch: View · Show me · Build it yourself

<img class="panel" src="img/left_hub.png" alt="The Learning hub on the left panel: View, Show me and Build it yourself, the sample's name">

At the top of the left panel's **Learning hub** three buttons switch between the three ways to learn, in one click. The
way you are in shows pressed, also after the project is opened again.

- **In a sample project** (one the Learning hub or a lesson opened): **View** opens the finished sample with its stops;
  **Show me** and **Build it yourself** start its lesson. Between Show me and Build it yourself the lesson switches at
  once, at the step you are on. Opening another project asks first when this one has unsaved changes. A sample without
  a lesson shows Show me and Build it yourself greyed: **Lesson coming**.
- **In your own project** the block has **Open the Learning hub**, and the three buttons open the **Learn** window with
  that way chosen – pick a sample there.

<a id="learn-show-me"></a>
### Show me

The app points at the button of each step – the button stands out in the side panel (the rest is dimmed, as set in
**Fresing > Settings… > Lessons**), the parts it works on are shown in the 3D view and
a card beside them says what happens. At the start, and at every step that works on parts, the 3D view turns to those
parts (or the whole model) so they fill its left part and the card stands beside them, never on them. After a moment the
app presses the button itself: a new joint swings out and back once so you see what it does, an exploded view comes
apart for a moment, and **Build and play** plays the animation (if it cannot, the card says to press **Build & play**).
Then it waits for **Next** in the **Lesson** panel – the top panel of the left side, above the Workspace switcher, so its **Back** and **Next** stay in sight when a step opens a panel below it.

<img class="panel" src="img/lesson_show_me.jpg" alt="Show me points at Add rotate joint: the button is clear in the dimmed side panel, the boom is shown, the card beside it says what happens">

- **Back**, **Next** and **Play on** sit at the top of the Lesson panel, above the step's text, and stay in the same
  place from step to step: you can click **Next** again and again without moving the mouse.
- **Play on** lets the lesson go on by itself after a short pause. The app remembers it for your
  next lessons.
- **More …** shows a longer text about the step; **This in the user guide** opens its section here.
- **Back** takes the last step back (the same as **Ctrl+Z**) and shows it again.
- **Go on as Build it yourself** goes on in the other way from the step you are on – the card and the Lesson panel say
  "Goes on from step 10 – Exploded view", and **Start again yourself** opens a new project with the plain model so you
  do every step yourself (what Show me made is not kept). **Stop the lesson** ends it – everything made so far stays in
  the project.

<a id="learn-build"></a>
### Build it yourself

The app points the same way, but **you** press the button – or do the step your own way: any way that leaves the project
showing the step done counts (a joint made from the list's **+**, a camera from another view, a scene under your own
name). The card turns to **Done** and the next step follows by itself. **Do it for me** does the step for you, as Show me
would. A step that only shows you something has **Got it** instead: press it when you have read the card.

The lesson checks that what you made does what the step asks. A joint that points the wrong way is not accepted: the
card says **Not yet:** and why – for example "'Boom' turns the boom down with a plus angle: click Flip" or "'Trolley'
does not run along the boom". A flat face gives the direction straight out of it, so for the trolley click the boom's
flat **end**, at its tip; a click on its top or side gives an axis across it. **Do it for me** puts your joint right
(flips it or gives it the lesson's direction) instead of making a second one. In the same way a Move joint step must
move the right joint the right way (the boom up; in the mill the head down on Z and the table along X).

What the lesson adds to your own work by itself: in the mill, once your three axes are right the two Y way covers follow
Y, and once the block is the workpiece the finished part and the second bit are hidden (the bit would cut them too). The
Raw steel step picks the block's group in the list first. The mill's cut is shown about 15 x faster than a real one; its
card gives the real numbers: a Ø10 four-flute carbide end mill in steel at 3,820 rpm (120 m/min), **0.05 mm per tooth**
(760 mm/min) and **5 mm depth per pass** – the 25 mm deep slot in 5 passes, about 37 s. **A picture of the cut** puts a quick **Draft** picture in
the render queue, and the card says so – only when you do that step in Show me or Build it yourself; View's finished
sample has an empty queue. Finish with **Take it apart**.

Where the lesson is, is read from the project: the first step it does not show done yet. So **Back** and **Ctrl+Z**
move the lesson back too, and a project you saved half-way and open again shows the **Lesson** panel with **Show me** and
**Build it yourself** to go on where you stopped (**Forget the lesson** takes the panel away).

From your [learning list](#learning-list) (**Show me**, **Build**) and from the question about a panel you never use
(**Show me in a lesson**), a function that has a lesson opens it at its own step: the steps before it are done for you.


<a id="learn-fresing-projects"></a>
### Fresing projects

When the **Fresing assets pack** is installed, the Learn window ends with a list **Fresing projects**: projects Fresing made
to learn from, each with an **Open a copy** button. The list sits right under the lessons; the long list of other sample
projects below it is folded (click its title to open it). **Open a copy** makes a **new file** in *Documents\Fresing Render\Learning projects*
and opens it – the file in the pack is never opened or changed. Change the copy and save it (Ctrl+S) as you like: opening
a copy again makes another file ("… (2)"), it never writes over the one you saved. Save your open project first: the
copy replaces it.

Without the pack (or with the pack switched off in the settings) the list is not there, and everything else in the Learn
window works as before. The sample projects of View, Show me and Build it yourself give the same steps and the same numbers
with and without the pack.

When the pack is there, the **small looks** also come from it, in a project that uses the pack's looks: the tool marks on
cut faces, the marine growth, the weld beads and heat zones, the chips and the ready-made stickers. A project made before
the pack keeps its looks. Without the pack the app draws all of them itself, as
before.

