<a id="animation"></a>
## 6 Animation – make a video

<img class="panel" src="img/panel_6_animation.png" alt="6 Animation">

An animation is a list of **steps** on a timeline. Steps that overlap in time play together.

1. Make the joints and poses first (4 Motion), and a saved scene to start from (5 Scene & Render).
2. Click **+** next to the animation list. Double-click its name to rename it.
3. **Start scene**: the saved scene at the first frame (the one made last is at the top of the list). **Frame rate**:
   25 fps is usual in Europe.
   **Hold at end**: how many seconds the last picture stays.
4. Add steps with **+** next to the list of steps and pick the kind of step. A new step starts **after the one
   above** it, and moves along when that one gets longer (see **Steps that start together** below):

    - **Move joint**: a joint goes from where it is (or **From** a value) **To** a value. A new one takes the first
      joint no step moves yet (in 4 Motion's order); when every joint has a step, the joint selected in 4 Motion.
      A **To** beyond the joint's limits is said on the step's **Limits** line in red ("To 400° is beyond them: it
      stops at 38°") – Build stops the joint at its limit. Any other step that asks a joint for more than its limit
      (Go to pose, Lead motion, Run G-code program) says it after Build at the bottom of its box: **"Clamped by the
      joint's limit at 10 mm – the step takes 'X' to 20 mm"**; for a program also the line it happens on and **"The
      machine's travel check: CNC machine > Machine"**. The joint's own Angle / Distance row in 4 Motion shows
      **Clamped** too. The step list shows a step that lasts **To the end** with the film's hold after it ("0–4 s ·
      1 s hold" in a 5 s film).
    - **Go to pose**: everything moves to a saved pose.
    - **Camera**: **Cut to** a camera, **Move to** a camera (a smooth flight) or **Orbit** (turn around
      the model by an angle); **Ride along** a moving part, **Fly a path** through points, or **Watch part**
      (see **Camera that rides along, flies a path or watches a part** below).
    - **Show** / **Hide**: a subassembly appears or disappears (select it, then **Use selected**).
    - **Fade out** / **Fade in**: a subassembly fades away (or turns X-ray) or comes back, over the
      step's duration (see **Fade a housing away** below).
    - **Run motor**: a motor turns at a speed (**Speed (rpm)**; a slide joint: **Speed (mm/s)**) for
      the step's duration. Joints that follow it move along (see couplings in 4 Motion).
    - **Move cylinder**: a cylinder's rod goes from where it is (or **From** a stroke) **To** a stroke;
      the arm moves with it. It takes the cylinder selected in 4 Motion > Cylinders. With
      **Constant speed** the rod moves at an even pace, as a real cylinder does.
    - **Lift height**: a scissor lift's platform goes from where it is (or **From** a height) **To** a
      height (pin to pin); every arm follows. It takes the lift selected in 4 Motion > Mechanisms.
    - **Run G-code program**: the CNC machine runs a program (see **Run a CNC program** below). Its
      length follows from the program.
    - **Assembly sequence**: a subassembly comes apart part by part, fasteners first, or goes together (see
      **Take a subassembly apart** below). Its length follows from the number of parts.
    - **Back to CAD**: every joint goes back to where the CAD file has it, and moved parts back to their places,
      over the step's duration (see **Back to CAD** below).
    - **Weather & time**: the weather and the time of day change over the step – day to dusk, the rain
      starting, the fog lifting (see **Weather & time** in 5 Scene & Render).

5. For each step: **Starts** and **Lasts** with their times in seconds, **Motion** (**Smooth** = slow start and
   stop, **Constant speed**, **Slow start**, **Slow stop**) and a **Label**. Untick a step to leave it
   out. The arrows change the order; the copy button copies a step (the copy starts when the original
   ends). A step for a joint that follows another joint is red: pick the joint it follows instead.

<a id="steps-together"></a>
**Steps that start together and last to the end**

<img class="panel" src="img/steps_together_crop.png" alt="Starts With above, Lasts To the end">

Each step has two choices beside its times, so you rarely type a time:

- **Starts**: **After above** – when the step above it ends (a new step starts so); **With above** – together with
  the step above it, so the two play at the same time; **At a time** – at the time you type.
- **Lasts**: **Own time** – the time you type; **To the end** – from its start to the end of the last other step (the
  whole animation); **As above** – as long as the step above it.

A time set by a choice is grey: it shows the worked-out number and follows by itself. Make the lift longer and the
step after it moves later, and a camera that lasts **To the end** rides to the new end. Your own changes to the
camera's keys stay at the next Build, as when you type a new time. "The one above" is the nearest step above that is
on and does not last to the end – so a step under a riding camera still follows the lift above the camera.

Example (the test crane): a **Move joint** step for the boom, then a **Camera** step **Ride along** on the boom with
**Starts: With above** and **Lasts: To the end**. Make the boom step 3 s long and press **Build & play**: the camera
rides on the boom to the last frame.

Projects made before version 0.2.375 open with every step **At a time** and **Own time**: nothing moves by itself.

<img src="img/steps_together.jpg" alt="The whole window at 2560 px: the crane, and 6 Animation with a camera step that starts with the boom and lasts to the end">

<a id="steps-on-the-time-line"></a>
**Steps on the time line**

<img src="img/step_bars.png" alt="The time line under the 3D view: the crane's steps as bars – the boom going up in the app colour, the trolley running out after it in grey">

The time line under the 3D view shows the animation's steps as bars, from each step's start to its end, with its
name. The step selected in 6 Animation is in the app colour, the others grey; a step that starts **With above** is a
little lighter. Steps one after another share a row; steps that play at the same time get rows of their own. Hold the
mouse over a bar to see its name, start and length.

- **Move a step:** drag its bar. Hold **Shift** to make its start or end jump to another step's start or end. A step
  that started **After above** or **With above** starts **At a time** from then on; the steps after it that follow it
  move along.
- **Make it longer or shorter:** drag the bar's right end. A step that lasted **To the end** or **As above** gets its
  **Own time**. A G-code step lasts as its program and an Assembly sequence as its parts – their ends say so.
- **Play only this step:** drag the small light handle at the bar's left end. The frame follows the mouse inside the
  step, and only that step moves; the other steps (and the animation camera, for a step that is not a camera step)
  stay as they were when the step began. Let go: the whole animation shows again. Before a Build – or when steps
  changed after it – the handle shows the plain frame inside the step.

A press on a bar also selects its step in 6 Animation. **Esc** while dragging puts it back; **Ctrl+Z** undoes a move.
A built animation is built again at once, and your own keys go along with their steps; when that would move keys you
set with I, press **Build & play** (it asks first). A click anywhere else on the time line does what it always did.

The app's time line is short: when not every row fits, it says **Drag the time line's top edge up to see all … steps**
– drag the line between the 3D view and the time line upwards. **6 Animation > Steps on the time line** switches the
bars off.

<a id="run-motor"></a>
**Run a motor**

<img class="panel" src="img/panel_6_motor.png" alt="A Run motor step: 12 rpm for 5 s with 0.5 s ramps, 0.90 turns">

1. Tick **Motor** on the joint in 4 Motion (needed for more than 10 turns).
2. Add a step **Run motor**. It takes the motor (or the selected joint) and lasts 5 s.
3. Set **Speed (rpm)**; negative turns the other way. The line under it says how far it goes:
   12 rpm for 5 s at **Constant speed** is "1.00 turns in this step".
4. **Motion** sets the ramps: **Smooth** speeds up at the start and slows down at the end, **Slow
   start** / **Slow stop** only one of them, **Constant speed** none. **Ramp (s)** is how long speeding
   up and slowing down take; with ramps it turns a little less (0.90 turns with 0.5 s ramps).
<a id="run-gcode"></a>
**Run a CNC program**

<img class="panel" src="img/panel_6_gcode.png" alt="A Run G-code program step: the program file, its lines, moves and time on the machine, the fit into a video, air blast, the fold Lines, tool changes, toolpath">

<img class="panel" src="img/panel_6_gcode_air.png" alt="A Run G-code program step with Blow the part clean at the end ticked">

1. Set the machine up in 4 Motion > **CNC machine** (above).
2. Add a step **Run G-code program** and pick the program file (`.ngc`, `.nc`, `.tap`). The line under it
   says how many lines and moves it has and how long it takes on the machine – with acceleration on also how
   long it would take without ("2 min 14 s on the machine (1 min 51 s without acceleration)"). A copy is kept in the
   project, so the render queue and another PC have it too. Tip: keep the program (and the tool table)
   in the project's folder or a folder below it, after saving the project: it is then stored next to the
   project, and found there when the folder moves to another PC.
3. **Speed**: **Real time**, **Faster** (for example 10 × faster), or **Fit into** a number of seconds.
   **Rapids faster** lets the moves through the air go quicker again, so the video spends its time on the
   cutting. The line under it says how long the step lasts in the video.
4. **Build & play**. The tool follows the program exactly – also the arcs, between frames too, and while the
   spindle turns (the tip is put on the axis the spindle turns about). Milling reads the tool at every corner of
   the program as well, so a sharp corner is cut right into the corner even at a high feed. With
   **Show toolpath** the path is drawn on the block: cutting moves orange, turning green once cut, rapids
   dashed blue (**Toolpath in renders** shows it in pictures and videos as well).

The fold **Lines, tool changes, toolpath** holds:

- **From line** / **To line**: play only part of the program; the machine starts where the program would
  be at that line.
- **Tool changes**: **Pause at M6**, **Show hand** and **Caption** (manual), **Changer** and **ATC speed** (tool
  changer; a double-arm changer has **ATC speed** only) – see **Tool changes** in 4 Motion above.
- **Spindle**: a real 10,000 rpm spindle looks still or turning backwards in a video of 25 pictures per
  second, so it is slowed down to look right (at most 1/7 turn per picture). **Real speed** turns it at
  the program's S.
- **Go to line …** puts the timeline where the program starts a line.

Under the step's length: **Air: …** says when the program has air on (see **Air blast** in 4 Motion >
Milling), **Coolant** when coolant flows (shown when coolant is on, see **Coolant** in 4 Motion > Milling), and
**Blow the part clean at the end** with **Time at end** adds a final blast that leaves the part clean.

What the app reads (LinuxCNC's G-code, as CAM programs and hand-written programs use it): G0 G1, arcs G2
G3 in all three planes (I J K or R, helical, several turns), G4, G17–G19, G20/G21 inch and mm, G90/G91,
G90.1/G91.1, G93/G94/G95, work offsets G54–G59.3 and G10 L2/L20, G92, G28/G30, G53, the drilling cycles
G81 G82 G83 G73 G85 G86 G89 (G98/G99, repeats), F S T M3 M4 M5 M6 M30, M7 M8 M9 (air and coolant, see Air blast and Coolant), parameters (`#1`, `#<name>`),
expressions in `[ ]`, and O-word subroutines, loops and if/else (also a subroutine file `<name>.ngc` next
to the program). **Details** lists everything the app does not show, with its line numbers: cutter
compensation G41/G42 (the tool follows the programmed line), rotary axes A/B/C, threading, probing and
user M-codes.

How the moves are timed (with **Speed up and slow down** on, 4 Motion > CNC machine > Machine): each move runs at
most at its feed (rapids: its slowest axis at its rapid speed) and speeds up and slows down as fast as the slowest
axis that moves allows (its **accel.**); on an arc it goes no faster than √(acceleration × radius). Where moves meet:
**G61** / **G61.1** stops at every corner; **G64** (the default) slows down at a corner only as much as its angle
needs – a line cut into many short pieces runs straight through, a sharp corner is taken slowly, turning back
stops – and **G64 P** (a tolerance) slows down more at corners, as on the machine. Before and after a dwell, a tool
change, a pause or a spindle run-up (**Spindle run-up**, every M3 / M4 / speed change) the machine stops. The head visibly speeds up and slows down in the video, and the milling, chips,
coolant and tool marks follow it. This is close to LinuxCNC but not its exact planner (no jerk limit, corners not
rounded off in the picture): time one program on your machine and compare with the step's time.

Measured on the 4-core cloud test machine (test gantry): a program of 20,000 lines (short moves and arcs,
about 30 minutes on the machine, 45,349 frames at 25 fps) builds in 2–3 s, toolpath included; reading
60,000 lines takes under a second.

<a id="program-on-timeline"></a>
**The program on the time line.** After **Build & play** the time line has a mark at every tool change ("T2 (M6)"),
and the step shows the line the machine runs at the frame you are on – "line 29: T2 M6" – changing while it plays
("Not running at this frame" before or after the step). A line the app does not show as on the machine (cutter
compensation G41, an M-code it does not know, a tool change without G43) says so under it while it runs; a problem on
a line without a move (G41 on its own line) shows with the next line that moves, with its own line number. **Next
tool change** jumps to the next mark (after the last one, back to the first).

<a id="look-at-the-tool"></a>
**Look at the tool** (beside it) takes the view close to the tool where the time line stands, from a little above, with
everything see-through (X-ray), so the stock and the spindle head no longer hide it – put the time line where you want
to see the drill's depth and press it. It changes only the view, never a picture or the project. The button then reads
**Back from the tool**: the view, its zoom and its shading come back as they were. The parts keep their own colours,
see-through enough to read (not a grey X-ray). The step's box also lists the tool changes with their times ("Tool
changes: T1 at 0.0 s · T2 at 12.4 s"), as the time line's marks can hide in its short strip.

6. **Build & play** (top left, on the [left panel](#left-panel)) builds the animation and plays it in the view;
   <kbd>Space</kbd> plays it again. Here the section says **Built · Space plays it again** (**Built with your own keys**
   when it kept a key you changed, or right after you changed one), and the **X** beside it takes the animation off
   the model, so the joints can be moved by hand again (before it is built: "Not built yet"). The X also lets go of
   the keys you changed by hand in this animation (other animations keep theirs): its tooltip names them. Change a
   step's **Start**, **Duration** or **Motion** while it is built and the line says **Built · changed – Build &
   play**: the view, the clash check ("Check as built before your change") and the video estimate show the animation
   as it was built until you build it again; an old **Time test** result goes (run it again). While an animation is
   built, the keys set the joints: a joint's value in 4 Motion shows where the keys put it, and a value you drag
   there is gone at the next frame – unless you key it ([Your own keys with I](#hand-keys)). Stop animation to move a
   joint by hand without keys.
7. **Fit camera to the whole motion** zooms the start camera out so nothing leaves the picture. In a workshop it says
   so when the camera ends above the roof or inside or behind a wall (the picture would show the roof, not the machine).

<a id="own-keys"></a>
**Your own keys.** Build & play fits the timeline to the whole animation. A key of the built animation you change by
hand (in Blender's Graph Editor or Dope Sheet, Full access) stays at the next Build & play of that animation – also in
the render queue and with F12 – as long as the steps that made that key stay the same; the warnings say "Kept your own
change to the keys of …", the message line under the panel's top says "your own keys of … kept", and this section
says **Built with your own keys**. A curve you add on a channel the steps do not key (the camera's f-stop, a new curve
on a joint's helper) stays too. Everything that takes the animation off – a lead motion slider, Make turntable, Hide
selected, Go to a saved scene, Fit camera, building another animation – keeps your changes for the next Build & play
of this animation (here: "Your own keys of … come back at the next Build & play", with **Forget** beside it to let
them go without building). Renaming the joint keeps them too. The keys are matched by their frame: a key you added or
deleted stays added or deleted, and when a lead slider, a saved scene or a hand move put the joint elsewhere before
the Build, only the keys the steps now make differently (its start) are made anew – the warnings and the message line
say "Build replaced (part of) your own change … the joint stood elsewhere when Build started". Change a step's start
or **Duration** and the keys you changed inside it move along with it (a key 4/5 into the step stays 4/5 into it). A
key you moved past the end of the steps makes the animation longer: "Your own key at frame 76 is past the end of the
steps (frame 51): the animation now runs to frame 76". To go back to the steps' keys: the **X** (Stop animation – it
lets your changes of this animation go), then Build & play again. Build & play leaves **Quality** and **Size** of 5 Scene &
Render as you set them, even when the animation's start scene was saved with others (only Go to that scene puts
them back). Keys of your own on a part (keyed by hand before Build) play along while the animation is built – also
on a part a Fade step fades – and are back as they were after the X; where a step moves the same thing, the step wins
while built and the warnings name it.

<a id="hand-keys"></a>
**Your own keys with I.** While an animation is built you can key a joint yourself, as in any animation program:

1. Build & play the animation, then stop it where the joint should be somewhere else (the timeline's playhead, e.g.
   frame 38).
2. In 4 Motion > Joints pick the joint (the boom) and drag its **Angle** / **Distance** (or type it, or **CAD (0)** /
   **Min** / **Max**).
3. Press **Key at 38** under it – or <kbd>I</kbd> with the mouse over the value, in every workspace. The joint now
   passes through your value at that frame: the keys play at once (the key icon turns solid while the playhead is on
   one of your keys). Where the joint was holding still, it now moves smoothly into your key and on to the steps'
   next key – no jump.
4. **Build & play** keeps your key: it lays the steps' keys first and your keys on top (a key of yours on a frame
   where a step had one replaces it). Hoses, cables and mechanisms that follow the joint catch up at that Build: until
   then the section says **Built · changed – Build & play**.

**×** next to Key (or <kbd>Alt</kbd>+<kbd>I</kbd> over the value) takes your key at the playhead away; the next Build
puts the steps' own key back there. Your keys belong to the animation: **Stop animation** keeps them – with the value
you gave them last, also when you dragged one up or down in the Graph Editor – and with the
animation not built, 6 Animation says "Your own keys of joint 'Boom' come back at the next Build & play" with
**Forget** beside it, which lets them go. Change a step's start or **Duration** and your keys inside it move with the
step (a key halfway through stays halfway through; also a key you set in the Graph Editor on a piece an Explode to view step or a take-apart moves: it rides with that step) – **Build & play asks first**: "Build moves your own keys: joint
'Boom': your key at frame 51 → 76 (its step got another time)"; Undo (<kbd>Ctrl</kbd>+<kbd>Z</kbd>) after the Build
puts them back. Build & play asks only when a key really lands on another frame: a step that kept its time moves
nothing (also a Back to CAD step after a Take apart, which moves the joints only in its last part). When a step is
added, removed or switched off, or moved so far that your keys before it would have no room left (a step moved to
start at 0 s), your keys stay on their frames, in their order. A key past the end of
the steps makes the animation longer. A joint that follows another one has no keys of its own (key the one it
follows); a joint no step moves gets a curve of its own from your first key.

**Show its keys** (beside Key) opens Blender's Graph Editor over the whole window on that one joint's curve – the
steps' keys and yours, the joint's parts selected so you see which they are when you go back with <kbd>Esc</kbd>, with
**Back to Previous** at the top, or with **Show its keys** again – the strip at the bottom is the timeline again (frame
field, play). Drag a key there and the next Build keeps that change too, as above.

To change a key (Full access):

1. Build & play the animation, then select the part whose motion you want to change (or nothing, for every joint).
2. Press **Edit keys in the Graph Editor** (under Fit camera). Blender's Graph Editor fills the window with the keys
   of the built animation in it; the joint's curve is selected – its keys sit on the joint's hidden helper ("Joint Boom
   (motion)"), which the button shows and selects. An animation that only moves the camera opens with the camera's
   keys. <kbd>Esc</kbd> (or **Back to Previous** at the top) puts the window back as it was, with the timeline.
3. Click a key and drag it (<kbd>G</kbd>), or type its value in the Graph Editor's side panel (<kbd>N</kbd>) – a turn
   is in radians.
4. <kbd>Space</kbd> plays the changed motion. The helper is hidden again when the animation comes off.

<a id="camera-path"></a>
**Camera that rides along, flies a path or watches a part**

<img class="panel" src="img/panel_6_camera_ride.png" alt="A Camera step Ride along: rides on the boom, Keep level ticked">

<img class="panel" src="img/panel_6_camera_path.png" alt="A Camera step Fly a path: a path through the saved cameras, looking at the trolley">

Add a **Camera** step and pick one of the three buttons on its second row:

- **Ride along**: the camera sits on a part and moves with it – on the carriage while it cuts, at the boom tip,
  on the vessel. Select the part (click it in the view, or pick it in 2 Structure), then **Use selected**.
  It rides from where the camera is when the step starts; to put it somewhere else on the part, save a camera
  there first (with the model as it stands at the start) and pick it as **Seat camera**.
  **Keep level**: the camera stays upright when the part tilts or rolls (a vessel at sea, a boom that lifts); it
  still turns with the part seen from above. **Look**: **With the part** keeps its view on the part; **At a part**
  turns it so another part stays in the middle of the picture.
- **Fly a path**: the camera flies along a smooth curve through points, at an even speed.
  **Make path from saved cameras** puts a point at every saved camera (5 Scene & Render > Camera), in the order
  of that list. Or fly the view to a spot and click **Add this view**, then the next spot, and so on (the minus
  removes the last point, the bin all of them). The path shows as a thin line in the view – never in pictures or
  videos. **From where it is** (on) starts the path where the camera is, so it never jumps. **Look**:
  **Ahead** (like a drone), **At the model** or **At a part**. A new path is flown at an even speed; tick
  **Slow start** and / or **Slow stop** for a gentle start or stop over **Ramp (s)**. **Closed loop**: the path
  runs on from its last point back to the first and closes smoothly, so the camera goes round and round without a
  jump (an orbit of a whole turn made a curve gets it by itself). A path needs two points (one with **From where it
  is**): remove points below that and the animation is taken off, with the reason on the message line – add points
  and Build & play again.
- **Watch part**: the camera stays where it is and turns, so the part you pick stays in the middle of the
  picture – a hook, the tool, the carriage.

<a id="camera-curve"></a>
**Edit the path as a curve.** Pick the Fly a path step and click **Edit in the view**: the path's points show as
white dots on its line in the 3D view.

1. Drag a dot: the point moves with the mouse (square to the view). The line follows – and when the animation is
   built, the camera too, at once: look through the camera or play to see it. No new Build is needed.
2. Click on the line to add a point there (drag it right away); **X** over a dot removes it.
3. **Enter** (or a right-click) when done – one step for Undo. **Esc** puts the path back as it was.

**Make it a curve** (under a built **Move to**, **Orbit** or **Ride along** step): the step becomes a Fly a path
step whose path runs through a few points fitted to where its camera went, so you can drag it. It looks at the
model (a Ride along: ahead, or still at its part); change it under **Look**. Each point keeps the zoom (lens) and the
roll the camera had there, so a Move to step that zooms in keeps its zoom. The message line says how close it stays:
"Now a curve through 5 points (within 3 mm, its zoom within 0.0 mm, its roll within 2.5° of the old camera)" – the
roll can differ a little because the curve looks at the model. An **Orbit** of a whole turn becomes a **Closed loop**
("… – a closed loop"): no gap where it closes. Build the animation first – the curve is fitted to the built camera. A
step you leave as it is keeps its own camera motion.

**Blend in (s)**: how long the camera takes to glide from where it was into the step's view (0: it jumps). After
the step the camera stays where the step left it; the next camera step starts from there. With background blur on,
the sharp spot follows the part the camera looks at. Like all steps, they work in the render queue and with scripts
switched off.

<a id="fade"></a>
**Fade a housing away (or to X-ray)**

<img class="panel" src="img/panel_6_fade.png" alt="A Fade out step on the cover with Fade to X-ray ticked">

The most common shot in a machine video: the housing fades away to show the mechanism working inside, then comes
back.

1. Select the housing (a subassembly or a part) in the view or in 2 Structure.
2. Add a step **Fade out subassembly** (**+** next to the steps). It takes the selected subassembly and lasts
   1 s; set **Start**, **Duration** and **Motion** as for any step.
3. **Stop at**: how much stays visible at the end. 0 % = gone: the parts are hidden from the end of the step
   on, so they cost no render time and cast no shadow any more. 20 % = a faint ghost stays.
4. Or tick **Fade to X-ray**: the parts turn see-through with glowing edges in the **X-ray colour** (light blue
   by default) instead of vanishing; **Strength** sets how strongly.
5. To bring it back: a step **Fade in subassembly** later on. With **Start at** 0 % a part that was showing is
   hidden until the step starts.
6. **Build & play**. The fade shows in the rendered view (Z > Rendered), in pictures and in videos, in both
   Cycles and EEVEE. The grey solid view does not show see-through parts.

Each part fades on its own: other parts with the same material stay as they are. Logos and stickers on a part
fade with it. A fading frame renders about as fast as the same frame without the fade.

<a id="sequence"></a>
**Take a subassembly apart (or put it together)**

<img class="panel" src="img/panel_6_sequence.png" alt="An Assembly sequence step: Take apart, Outside in, along +Z">

"How it is built" in one step: the parts of a subassembly fly out one after another to an exploded place, or come in
from there and go together, instead of many Show, Hide and pose steps.

1. Select the subassembly (in the view or in 2 Structure) and add a step **Assembly sequence** (**+** next to the
   steps). The box says how many parts move and how long the step takes.
2. **Take apart** or **Put together**. Put together is the exact reverse: the same paths backwards, and every part
   ends exactly where it belongs.
3. **Order**: **Outside in** (bolts, nuts and washers first, then the parts nearest the outside; a part waits while
   another part is still in its way), **Tree order** (as in 2 Structure) or **Reverse**.
4. **Direction**: **Along an axis** of the subassembly (**+X** … **-Z**: its own axes from CAD, so it still works when
   a joint has turned it), **Up**, or **Away from the centre**. Parts going the same way end in a neat column: the
   first one out goes furthest, so nothing flies through a part that is already out (also away from the centre: parts
   nested in each other do not end up inside each other).
5. **Distance by size** (far enough to clear the whole subassembly), or untick it and set **Distance**.
6. **Per part** (seconds each part takes) and **Overlap** (50 % = the next part starts half way through the one
   before). The step's length follows from these.
7. **At the end**: **Stay**, **Hide** (each part disappears once it is out; put together: it appears as it starts
   to come in) or **Fade**. A Put together always shows its parts again as they come in, also with **Stay**, when a
   Take apart before hid or faded them. **Trail lines** draws each part's path as a thin blue line (one trail line per part; change
   their look in **Trail lines** below).
8. Drag **Preview** to see the step in the view without building; back to 0 % (or **Build & play**) puts the parts
   back. A built animation is taken off when you start dragging (the box says so): build it again when done.

The step starts from wherever the parts are at that moment (after a joint has turned the subassembly, say) and leaves
every joint as it is, so a later step still works. Logos ride along; hoses and cables follow the parts they hang on;
hoses and chain links themselves stay out of the sequence (the box says so). A part you hid with the eye in
2 Structure stays out too and stays hidden (the box counts it). Saving a pose or a scene, or **Make product video**,
while the Preview is above 0 % puts the parts back first: the preview is never stored.

**Steps inside steps.** You can take a subassembly apart, then the whole machine, and put them together in the
reverse order: each Put together brings the parts back to where the matching Take apart found them, so the
subassembly's parts wait outside where its own Take apart left them until its own Put together. Any other order works
too: a Put together always undoes the Take apart of its own subassembly (or of one inside it), so Put together of the
small subassembly first brings it home, and the later Put together of the whole machine leaves it there. Mind what the
parts come home through: a part that stays out (a base plate the whole machine's Take apart lifted) can be in the
way – the **Clash check** shows it. Parts that sit flush
keep the same order at every Build, in the render queue and in the product video.

**Parts round the subassembly.** The rest of the model counts too: a part whose way out would run through a frame,
a beam or a wall that is not in the subassembly goes another way instead – along another axis of the subassembly
(sideways before backwards) that is clear of that part and of the parts still in place. A hidden part is not in
anybody's way. Only when no way is clear, a warning at Build names the part and what it runs into: pick another
direction or a shorter distance. A part whose straight way out runs into another part of the subassembly is named the
same way: pick another order or direction. Check the result with the **Clash check** below.

**Parts that ride on another part.** A part a joint carries on another part of the subassembly (a gripper block on a
carriage, a block in a robot's gripper) flies on its own: it leaves before the part it rides on, from where that part
has put it, and stays where it flew while the part it rode on flies out under it. Put together, it comes back last –
from where it waits, also when the Put together has other settings than its Take apart (it glides onto its new way
in, no jump).
The box counts them ("… ride on another part and leave before it").

<a id="back-to-cad"></a>
**Back to CAD: undo a pose**

<img class="panel" src="img/panel_6_back_to_cad.png" alt="A Back to CAD step for the boom only (Whole model unticked)">

A saved pose (Go to pose) stays where it ends. The step **Back to CAD** brings the machine home again: every joint goes
back to its CAD value and every moved part back to its place, smoothly over the step's **Duration** (**Motion** as for
the other steps).

1. Add a step **Back to CAD** (**+** next to the steps) after the pose.
2. **Whole model** (ticked): every joint of the model. Untick it, select a subassembly and press **Use selected**: only
   the joints that move its parts (and its moved parts) go back; the rest stays where it is.
3. A motor (a joint that turns without end) goes to its nearest whole turn: it looks the same as in CAD and does not
   spin back through every turn it made.
4. **Right after a Take apart** of the same subassembly (or with Whole model ticked), Back to CAD plays that Take
   apart backwards, as Put together would: the same paths, the last part out comes in first, so no bolt flies through
   a cover. The box says so. Joints that also have to go back move after that (the last 30 % of the step). In every
   other case all parts go home together on straight lines.

The step only writes keys on the joints, as a Move joint step does: it works with scripts switched off and in the
render queue.

<a id="play-exploded-view"></a>
**Play an exploded view**

An exploded view (4 Motion > Poses & exploded views) can be played in the video, shown in a still or a saved scene,
and shown all the way round a turntable.

1. Add a step **Explode to view** (**+** next to the steps) and pick the view under **View** (the one open in 4 Motion
   is picked for you). **From** and **To** (in %) say how far apart it starts and ends: 0 → 100 % opens it over the
   step's **Duration**, 100 → 0 % brings it together ("Together from …"), 0 → 50 % opens it half way.
2. Every piece of the view moves at once, along its own line, with the step's **Motion** (smooth, linear …). Parts the
   view does not move get no keys at all – also on a model of many thousands of parts.
3. A **Back to CAD** step after it brings the pieces home again.
4. Rename the view and the step follows. Delete it and the box says "the exploded view '…' is gone": the step then
   moves nothing until you pick another one.

- **A still or a saved scene:** show the view at the % you want (the slider in 4 Motion) and press **Save scene**. The
  scene keeps the view's name and the %, not the places: **Use** shows it again, and an animation's **Start scene**
  list says it ("Front · Crane taken apart at 60 %"). An Explode to view step that starts at that % goes on without a
  jump. The scene's box in 5 Scene & Render > Saved scenes has the same two fields (**Exploded view** and the %)
  to change it later.
- **A turntable:** in 5 Scene & Render > Turntable, pick a view and its % on the line **Exploded view**: the machine turns
  shown that far apart, the whole turn.
- **An Assembly sequence that ends in a view:** in a Take apart step, pick the view under **Ends in**. The parts still
  leave one after another in the sequence's order and timing, but each flies to where the view puts it instead of the
  sequence's own spread. A part that passes one still in place is said under Build, as always ("runs into").

Build takes away a view that is only shown in the window first, so every animation starts from the CAD places (or its
start scene) – never from what happened to be open.

<a id="ready-made-steps"></a>
**Ready-made steps: a good film in one click**

The **+** next to the steps lists every kind of step and, under **Ready-made**, four groups of steps that make a good
film at once. Each adds ordinary steps after the last one – change any of them afterwards, or remove them – and is one
Ctrl+Z.

| Ready-made | What it adds | How long |
| --- | --- | --- |
| **Take apart · hold · back** | the sub-assembly selected (in the 3D view or 2 Structure; nothing selected: the whole model) taken apart part by part, fasteners first; a hold; then put together again (two Assembly sequence steps – the second starts at a set time, 2 s after the first ends: make the take-apart longer and move Put together's start too – its box says so in red while it starts before the take-apart ends) | about 4 s each way (the time per part follows the number of parts, at most 1 s a part) + 2 s |
| **Explode · hold · back** | three Explode to view steps: 0 → 100 %, held at 100 %, 100 → 0 %. Pick the view from the list, or **Make one now** – a new view of the whole model by assembly level, ready to edit in Fresing > Exploded views… | 3 s + 2 s + 3 s |
| **Turn around** | a Camera step that goes once round the model (Orbit 360°) at an even speed | 8 s |
| **Fly through the cameras** | a Camera step that flies a smooth path through your saved cameras (5 Scene & Render > Cameras) in their order, looking at the model. Needs two saved cameras | 3 s from one camera to the next |

The times are fixed starting values, not worked out from the film: the film grows by the group's length. A take-apart
that runs a part into another says so under Build ("runs into …"): pick a smaller sub-assembly, or change the step's
Direction or Order. Nothing moves when you click: the steps play at **Build & play**.

<a id="lead-motion-step"></a>
**Lead motion: a whole function in one step**

<img class="panel" src="img/panel_6_lead_step.png" alt="A Lead motion step: Boom up and out, from where it is to 100 %">

The step **Lead motion** moves one of the machine's lead motions (above, 4 Motion > Lead motions) – pick it from the
short list, set **To** (in %) and the **Duration**: "Boom up and out, 0 → 100 % in 6 s". **From where it is** starts
where the joints are at that moment of the animation (after the steps before it): the step finds the slider position
their places fit, and starts there. Untick it to type **From**. The box lists the joints it moves, and the line under
it says where the step starts – before you build: "Starts at 45 % – where the joints are".

- The quickest way: **+** next to a slider in the Lead motions drop-down adds the step (0 → 100 %, its seconds), and
  **Show every function** adds every lead motion out and back.
- Build gives every joint exactly the value the slider gives at that moment (a key per frame): it works with scripts
  switched off, in the render queue and in saved projects.
- **Two steps on the same joint at the same time** (a Lead motion step and a Move joint step, or two lead motions that
  share a joint): the step that starts later takes over from its start. The step's box says so in red, and Build
  warns "Two steps move … at the same time".
- **A joint that is off the lead motion** when the step starts (a Move joint step put the boom at 37°, and the lead
  motion only goes to 35°): with **From where it is** the step starts at the nearest slider position and eases that
  joint onto the lead motion over its time – nothing jumps, and the earlier step's motion stays as it was. The line
  under the joints says so in red and names the earlier step: "'Boom' stands at 37° after 'Boom → 37°', off 'Boom up
  and out': the step starts near 60 % and eases it on". With **From** typed in, such a joint jumps when the step starts:
  the line says so too, and so does Build.

<a id="screen-step"></a>
**Screen step: play, pause or switch off a screen**

A screen on your model (5 Scene & Render > Screens) can follow the film. **+** next to the steps > **Screen** adds a
step that says what one screen does *from that moment on*. Pick the **Screen** and what it **Does**:

| Does | What the screen shows from this step on |
| --- | --- |
| **Play from** | its video, starting at the time you type in **From** (m:ss into the video), at the **Speed** you set (1 = the video's own speed) |
| **Pause** | the video stands still on the frame it shows |
| **Go on** | the video plays on from where it was paused, at the speed it had |
| **Show a picture** | the screen's own still picture |
| **Standby** | the calm standby picture |
| **Off** | dark glass |

A Screen step has a start but no length: **it lasts until the same screen's next step**. Before its first step a screen
shows what you chose for its start (5 Scene & Render > Screens). A film with "Play from 0:03" at 1 s and "Pause" at 2 s
shows the video running from its third second for one second, then standing still to the end.

- **Only a built animation moves the screens.** Press **Build & play** to see it. **Stop** (or taking the Build away)
  puts every screen back to its own start.
- After a Build, change a step (its **Does**, **From**, **Speed** or its time) and the screen follows at once – no new
  Build needed.
- Steps for one screen can lie in several animations; each animation plays its own. The Screens window shows the steps
  of the animation you are in (it says "N more in other animations" for the rest).
- A step whose screen is gone says so at Build ("Its screen is gone"); the step stays until you remove it.

<a id="people"></a>
**People: walk, carry and meet**

<img class="panel" src="img/panel_6_people.png" alt="6 Animation > People: Anna selected, her path and four steps"> <img class="panel" src="img/people_meet.jpg" alt="Anna puts the toolbox down by Ben, they shake hands">

People who walk along a path and do things: carry a toolbox in, put it down, shake hands, talk, point at the
machine, work at a panel. **Build** turns it into keys like the rest of the animation.

1. **Add person** and click on the floor (or the deck) where the person stands (when the person would be cut off in the
   camera's picture, the camera moves back – the person keeps its real size). Its **name**, height, clothes,
   helmet, gloves and look are in the box below the list. **Example: two people meet** sets up a ready example
   beside the machine (Anna with a toolbox and Ben) – a quick way to see how it works.
2. **Draw path**: click the points the person walks through, then **Enter** (or right-click); **Backspace** takes
   the last point back. The points are numbered in the view: **0** is where the person starts. **Edit points**
   lets you drag points (**G**), add one between two (right-click > **Subdivide**) or delete one (**X**); click
   **Done editing** (or press **Tab**) when finished. Corners are walked round smoothly. To move the start (**0**),
   move the person with **G** – also after **Build**: the next Build keeps the new start.
3. **Steps** (the person does them from top to bottom; **+** adds one after the selected step):
   - **Walk** to a point or to the path's end with a **gait**: **Stroll**, **Walk**, **Brisk**, **Carry-walk**
     (something heavy in both hands; a plain Walk becomes it by itself) or **Run**. The step length goes with the
     speed, so the feet never slide.
   - **Stop**, **Idle** (shifts weight, looks round), **Turn to face** a part, a person or a point.
   - **Pick up** an item lying within reach, **Put down** the carried item on whatever is in front – the floor, a
     table, the top of a part.
   - **Wave**, **Greet** (a handshake: both people need a Greet step with each other), **Talk** (they face each
     other, take turns, nod and gesture), **Point at** and **Look at** a part, a person or a point, **Operate**
     (both hands on a panel: **Pick point** and click on it).
   - Every step can happen **where the person is**, **at a point** or **at the end** of its path – the person walks
     there first.
4. **Waiting for each other.** A Greet or a Talk starts when both people are there: whoever arrives first waits and
   looks at the other. Any step can also **Wait for** another person's step (its number in that person's list).
5. **Items**: **Add item** puts a toolbox, clipboard, tablet, hard hat, cable drum, crate, spanner or hose on the
   floor in front of the selected person; move it like any object. **Holds** gives a person an item from the start.
6. Drag **Preview** to see the people at any moment without building, then **Build & play** above.

The people's own time counts in the animation's length: an animation shorter than the people's steps gets longer.
Build warns when a path runs into a part (keep about 0.25 m clear on each side) or climbs over something, and the
**Clash check** below checks people that act like parts. People are made with their bones (a rig): they keep the
detail switch of props for scale (light far from the camera).

<a id="clash"></a>
**Clash check: parts that run into each other**

<img class="panel" src="img/panel_6_clash.png" alt="Clash check with Check hoses ticked: ARM.A × ARM.B, frames 49–51, 6.0 mm; a near miss with the block 2.0 mm; In the model itself: 1"> <img class="panel" src="img/view_clash.png" alt="The two arms drawn red in the view">

A part that drives through another one ruins a video, and can hide a real design fault. The **Clash check**
fold goes through the built animation and lists every two parts that run into each other.

1. **Build & play** the animation first. Until then the panel shows one line and a **Build & play**
   button; **Check for clashes** appears after the Build.
2. **Check for clashes**. It shows how far it is; **Cancel** (or <kbd>Esc</kbd>) stops it. The panel's header
   then says **3 clashes**, **no clashes**, or **not checked** (the animation was built again since).
3. The list: the two parts (their names as in the tree), the frames from–to, and how deep they go into each
   other at the worst moment, deepest first. A marker on the time line shows where each clash starts.
4. **Click a row**: the time line goes to the moment they are deepest in each other, both parts are selected,
   drawn red and the view zooms to them. The red is only drawn in the 3D view: their material does not change
   and renders never show it. **No red** takes it off, **Show again** goes back to it.

What counts:

- **Clash depth** (0.5 mm): parts that go further into each other than this.
- Only parts that move against each other are compared for clashes. Parts that keep their place against each other
  the whole animation (a welded frame, a bolt in its hole, everything one joint carries) are not clashes; see
  **In the model itself** below.
- Parts that already touch or overlap in the CAD model at the first frame (a pin in its bore, a press fit) only
  count when they go clearly deeper: by more than the clash depth plus half of the overlap they start with.
- Hidden parts are left out while they are hidden (Show / Hide steps, visibility sets).
- A model the project marks as left out is never checked: the demo's wind park (it never comes near the ship, and its
  nine turning rotors would make the check several times as long) and a demo kit's own scenery. The mark is kept with
  the project, also after a model update.
- Milling: the cutting part of a tool (from its tip up to the end of its flutes, from the tool list) going
  through the workpiece is meant to cut: it is not a clash (a 45° face mill: as wide as the top of its inserts). The rest of the tool, its holder and the spindle are
  checked against the workpiece, the vice and the table. With milling on, the workpiece is checked as it is cut at
  that moment; without it the shank may follow the hole the flutes make. A tool in the spindle or standing in its
  changer pocket touches them on purpose.
- Chips, coolant, air, labels, logos and stickers, the toolpath, the surroundings and props are not parts:
  left out.
- Fast moves (G-code rapids, a turning arm) are checked between frames too, so a part cannot jump through
  another one in one frame step. Between two frames every part moves on its own joint, the way the joints move it:
  a telescope section slides straight out of the one around it while the boom luffs, a cylinder's rod slides along
  its barrel. So a coarse animation (a pose every few frames) gives the same answer as a smooth one (before version
  0.2.285 nested sections could show a few millimetres into each other between frames).
- A rod deep in a long, thin bore (a cylinder or a pendant bar many metres long) is not mistaken for being inside the
  bar, also when the bar's wall is thinner than its mesh's facets.
- A step that puts parts somewhere else at once on purpose is a cut, not a move: a **Put together** with nothing
  taken apart before it puts its parts out at its first frame, and that jump is not checked as a path through the
  other parts. Every frame itself is still checked.
- **Parts that turn in place** – rollers, sheaves, drums, a coil, a shaft or a pin in its bore – fill the same room
  at every angle. The check finds them by itself: a part that turns about an axis that stays put (against the world,
  or against the carriage it rides on) and is round about that axis is held where it is and only moves with what
  carries it. A part that turns but is not round – a flat or a key on it, a sprocket's teeth, a cam, a wheel turning
  off its round centre – is checked at every moment, as before; only a part resting against it well away from what is
  not round (the rope in the groove of a sheave with spokes) is checked once per turn. The same goes pair by pair,
  whatever carries the two: a sheave turning on its pin while the head carrying both tips over is checked against
  the pin once per turn. A part that is not round but repeats – a rim fence of posts turning past its drive
  gearboxes – is checked over one post step and then left alone, as long as nothing touched in that step.
- **Parts far apart** are passed over quickly: the check first proves how far apart two parts are at least, and
  then leaves them alone until they have moved that far against each other (a small part spinning metres from a
  big frame is not tested again at every frame). Together that makes the check of a cable-lay deck with hundreds of
  rollers minutes instead of hours. Every shortcut is exact for the rows it shows: a part pair is only left alone
  when the check can prove nothing changes for it.
- **Big models use all your cores.** On a model of a few thousand parts or more, the check first leaves out every
  standing part that no moving part can come near anywhere in the animation (on a ship whose deck crane moves, most of
  the hull, the cabins and the engine room). Then it shares the part pairs out over helper programs – Blender started
  empty in the background, one per core but one, at most 8, 0.3–1 GB each and only as many as the free memory holds –
  and works a share itself. The list is the same, row for row, as when the app works alone; a helper that fails only
  makes the check a little slower. **Cancel** stops the helpers at once.
- **Warn about near misses** (off at first): also list parts that come closer than the distance under it
  (5 mm) without touching, when they were further apart at the first frame.

<a id="clash-hoses"></a>
**Hoses in the clash check.** With **Check hoses** ticked (on at first) every hose and cable of 4 Motion > **Hoses and
drag chains** is checked too, with the shape it has in the built animation at every frame. A hose that goes further
into a part than the clash depth gets a row – "Hydraulic hose × BLOCK", the frames and how deep – like two parts do;
click it to see both red.

- It is checked against every part **except the ones its ends and clips sit on** (and what those hang in): a hose goes
  into its fittings and lies in its clips on purpose. The short stretch where it leaves each fitting (one and a half
  times its diameter) is not checked either: it sits in the fitting's direction.
- On a big model only the parts that come near the hose somewhere in the animation are looked at, so it costs little:
  the places the check reads anyway tell which parts those are.
- A hose with **Avoid other parts** on keeps out of parts by itself; a row for it shows where its fittings, clips or
  via points force it in.
- Drag chains, tracks and the cables of **Cables and paths** are not checked as hoses.
- Untick **Check hoses** to leave every hose out, then press **Check for clashes** again.

<a id="clash-model"></a>
**In the model itself.** Parts that stand still against each other but are drawn into each other in the CAD model are
not a motion clash. The check lists them once per pair, at the first frame, in a fold **In the model itself** under the
clashes (with how many on its right); fold it shut to hide the list. Clicking a row shows the two parts as for a clash.

- A part that **turns in place** (a roller, a sheave, a drum) is always compared with what it sits on, once: a roller
  drawn 5 mm into the deck, or a post through a roller, is listed – they would rub as it turns.
- Tick **Overlaps in the model itself** (off at first) to compare **all** parts that stand still against each other
  too: a block drawn into a plate, a frame member too long. On a big model this takes longer, and models drawn
  simply (members pushed a little into each other instead of welded ends) give many rows.
- **Grouped by name.** Pairs of the same two parts are one row: "HEB 300 × DECK PLATE t8: 28 pairs", the deepest pair's
  depth on the right, the group with the deepest pair first. A copy's number, a frame member's length and number
  ("HEB 300 - 8072 (043)") and a long plate number do not count in the name. Click the row: the view shows the deepest
  pair, and the box under the list says how deep the group's pairs go (from … to …). Tick **Every pair** above the list
  to see each pair on its own row.
- The app's own models – the built-in cranes and the test loads – have no overlaps in the model itself.
- Not listed: parts that only touch (flat faces on each other, no deeper than the clash depth), bolts, screws, nuts
  and studs (a thread drawn at its full size in a hole drawn at its core), tools and the workpiece.
- These rows are not counted as clashes: the header and the render queue's note stay as they were.

The result is kept with the project. Building the animation again with other steps clears it (the same steps
built again keep it). Building again *while* the check runs drops its result ("…built again while the clash check
ran: check again"): it would belong to neither build. You can scrub the time line while it runs; milling and coolant
follow. Adding an animation to the render queue that has clashes, or was never checked, gives a
one-line note in the status bar; the video is rendered anyway.

How long it takes, measured on the 4-core cloud test machine: the test crane's animations 2.5–3.5 s (its luffing
cylinder slides in its barrel; 0.1–0.3 s before version 0.2.101), the CNC
gantry's 2,983-frame tool-change program 7 s, the scissor lift and crank (49 parts that touch everywhere) 15 s,
the PC check's made-up 3,000-part machine 10 s long 73 s (its modules run through each other on purpose: 1,668
clashes), the old cable-lay demo's 73 s animation with its turning rollers, wheels, sprockets, sheaves and carousel
3.4 min (Draft meshes; 14 min before version 0.2.90), the demo "Vessel in a wind park" (its crane, propellers and
radars; the park left out) under a minute.
Expected on a PC with a fast processor: about half as long (not measured yet).

<a id="queue-time-test"></a>
**Make the video**

1. **Size** (from 960 × 540 to 4K), **Shape** (**16:9**, **1:1**, **4:5** upright for LinkedIn and Instagram
   – 1080 × 1350 at 1080p –, or **9:16** upright for phones; the
   **Finishing** fold has the framing for the last two),
   **File** (**MP4 video**, plus the single frames; or **PNG frames only**) and **Quality**.
2. First check the motion with Quality **Fast preview (EEVEE)**: minutes instead of hours. Render the
   real video with **Preview** or **Final**.
3. **Time test (2 frames)** renders the first frame and a typical one with these settings, then shows
   how long the whole video will take. The test frame is kept, so you can check the look. While it renders the box
   says "frame 1 of 2" with the time left, and **Stop the Time test** (or Esc over the side panel) ends it. If you
   change Quality, Size or the piece afterwards, the old result turns grey with "Changed – test again". When it says
   more than half an hour, **Too long?** offers **Quick look** and **From – to** right beside it.
4. **Render animation** puts the video in 7 Render queue and renders only that video; other jobs waiting there stay
   waiting (**Start queue** renders them all).

<a id="film-piece"></a>
**Only a piece of the film: From – to**

In **Make > Animation**, tick **Only a piece of the film** under **File**. **From (s)** and **To (s)** are filled from
the timeline's **Start** and **End** (the whole film when they cover it); change them to the seconds you want. The line
under them says what will be rendered: "Renders 12.0 – 14.5 s (60 frames)". **Draft** and **Final** both render only
that piece, the **Time test** times only the piece, and the file gets the piece in its name
(`…_12.0-14.5s.mp4`), so it never overwrites the whole film. The title and end card, picture cards and music belong to
the whole film and are left out of a piece; captions keep their times. **Build & play** still plays the whole film.
Untick it to render the whole film again. A **Time test** of the whole film stays good for a piece of it: the line then
gives the piece's own time ("130.0 s per frame: about 17 min for 8 frames"), and Render animation uses it. Only a test
of another piece, another quality or another size says **Changed – test again**.

<a id="quick-look"></a>
**Quick look: the motion as an MP4 in seconds**

**Quick look (MP4 in seconds)**, above **Time test** in **Make > Animation**, saves the 3D view's own drawing through
the animation's camera as an MP4 in the Renders folder – the whole film, or only the piece above. It is the 3D view's
look (Solid or Material preview; a **Live preview** view is recorded as Material preview), not a real render: use it to
check the motion, the camera and the timing, or to send a colleague a first look. It is 540 px on its short side in the
video's shape, without the view's grid and arrows. It builds the animation first when it is not built yet; the 3D view
is put back as it was afterwards, and **Ctrl+Z** takes that Build back. **Open** beside the button opens the last quick look. Measured on a 4-core test
machine without a graphics card (its 3D view drawn by the processor): the test crane's 4 s film (97 frames) in 17 s, a
piece of 1 s in 4 s; the 11,228-part stress model's 5 s film in 4.7 min – a real Draft render of it would take about
2 hours there. With a graphics card the 3D view draws much faster (not measured yet). It needs the app's window: in a
background run (the PC check on a server) it says so and makes nothing. Since 0.2.384 the quick look has the
finished video's title card, end card, logo, captions and labels on it, in the same places (a piece leaves the cards
out, as Render animation does).

<a id="email-clip"></a>
**Short clip for e-mail**

**Short clip for e-mail**, in **Make > Animation** and under **Render animation** in 6 Animation's Video box, makes a 5-second video small enough to send: 960 × 540, about 4 MB
(the line under the button says the size before you click). When the project has a film it asks one question:

- **Turn round the model** – the camera goes once round the model in 5 seconds;
- **Start of my film** – the first 5 seconds of the animation selected in 6 Animation, with its own steps.

The camera is fitted to the **whole** model: every part, at every moment of the clip, so a boom that swings up later
stays in the picture. (A film whose own camera steps move the camera in those 5 seconds keeps its camera.) The clip
gets the brand kit's title card (the film's title, or the project's name), the end card with the logo and contact line,
and the logo in the bottom right corner. It says its time first, as every Make does, then renders in the background
(7 Render queue); the MP4 is in the Renders folder. It is an ordinary animation called **E-mail clip** in 6 Animation,
with its camera **E-mail clip camera** and its saved scene **E-mail clip**: change it there if you like; the button
makes it again from your model and film.
The time comes first: nothing is made until you say Start. On a slow PC, where the time is long, the question offers
**Half size (270p)**: the clip at 480 × 270, about a quarter of the work; the project keeps that choice for the next clip.
**It works in the Client view too**, with **Turn round the
model** (your built film stays as it is); **Start of my film** needs the full app.

<a id="time-first"></a>
**The time first**

Every Make that takes a while says before it starts how long it will take: **Render image**, **Render animation**, a
picture added to the queue, **Start queue** and **Turntable** add "about 14 min on this PC" to the line that says they
started (the **Time test** renders only two frames). The
number comes from a short measurement of the camera's picture at the chosen quality (two small renders, a few seconds,
kept for half an hour while the scene does not change) – for a video from the last **Time test** of the same
animation when it is still right. A quick Make (under a minute) says nothing extra. A picture that would take more
than about 10 minutes, or a video or a queue that would take more than about an hour, asks first:

- **Start** – start it as it is;
- **Make it smaller** – **Only a piece** (the timeline's Start – End, or the first 5 seconds), **Draft** or **Half
  size**, each with its own new time; a click changes that setting and asks again with the new time;
- **Cancel** – nothing starts.

The estimate is an estimate: it is never saved in the project, and the line under **Render animation** shows the last
one ("Last estimate: about 2 h 30 min on this PC").

<a id="trails"></a>
**Trail lines: the path of a point**

<img class="panel" src="img/panel_6_trails.png" alt="6 Animation > Trail lines with a line on the trolley">

A line that draws where a point of the machine goes: the hook of a crane, the tip of a tool, a carriage.

1. Select the part, open 6 Animation > **Trail lines** and click **+**. A milling bit or CNC tool draws from its
   tip; other parts from their origin.
2. **Point**: **Part's origin**, **Tool tip**, or **Clicked point** (then **Click the point…** and click the
   spot on the part, e.g. the hook's eye; the face lights up first).
3. **Animation**: the animation that draws it (empty: every animation). **Colour** and **Thickness**.
4. **Draw as it goes**: the line grows behind the point as the video plays; off, the whole path shows from the
   first frame. **In pictures and videos**: off, the line shows only in the view.
5. **Build & play** draws the line (it is read again at every Build). A project can have several lines.

The line glows in its colour without lighting the scene, so it costs almost no render time.

<a id="finishing"></a>
**Finishing: ready to post or send**

<img class="panel" src="img/panel_6_finishing.png" alt="Finishing">

The **Finishing** fold at the end of this panel turns the MP4 into a video you can post or send as it is.
The look comes from the brand kit (6 Animation > **Brand kit & logo**). It applies to MP4 videos, not
to PNG frames.

- **Shape** and **Framing**: for **1:1** and **9:16** videos, **Extend** keeps everything you see from side
  to side in the 16:9 picture and shows more above and below; **Crop** keeps what you see from top to
  bottom and cuts the sides. The cameras are not changed: only the copy that is rendered.
- **Logo**: a corner (top left, top right, bottom left, bottom right) and a **Logo size**, over the whole
  animation.
- **Title card**: a card with a **Title** and **Subtitle** in the kit's colours in front of the video;
  **Seconds** says how long it stays.
- **End card**: a card with the logo and the contact line at the end; **Seconds** says how long.
- **Captions from the step labels**: the **Label** of each step is shown at the bottom while that step
  happens, with a short fade. Only steps that have a label typed in get a caption; a caption stays
  at least a second and a half, and never runs into the next one.

<a id="finish-in-view"></a>
**Show in the camera view** puts what the video will have on top of the 3D view while it looks through the camera
(Numpad 0, or the camera button): the labels, the logo in its corner and a caption, in the place, size and colours of
the finished MP4 – both are drawn from one description, so they match. Pick **Title card** or **End card** under it to
see that card over the view while you set it up, **Still** to see the logo (corner and size) of a still image
instead of the video's, **Film** to go back. Only what is switched on is drawn; untick it to
keep the camera view clean. The **Time test** picture has the logo and labels of that frame too. (The same switch is
in 6 Animation > Labels.)

The last line shows how long the finished video is: the cards come on top of the animation's own
length.

<a id="pictures-music"></a>
**Pictures and music**

<img class="panel" src="img/panel_6_cards.png" alt="Pictures fold: one picture in the bottom left corner with a caption"> <img class="panel" src="img/panel_6_music.png" alt="Music fold: sound file, start, volume, fades">

The **Pictures** fold shows a photo or a diagram for a few seconds over the video; the **Music** fold puts
a music file under it. Both only go into MP4 videos.

- **Add a picture**, pick the file (PNG, JPG, TIF, BMP or WebP). **Starts at** is counted from the start of
  the animation (a title card is put in front of that), **Seconds** says how long it stays, with a short
  fade in and out. **Shown**: **Full screen** (the picture fills the video, in the card colour) or **In a
  corner** (a small picture; the animation goes on). **Caption** is an optional line of text.
- To show a picture *between* two steps, leave a gap between them (start the second step a few seconds
  later) and start the picture at the end of the first one, full screen.
- **Music under the video**: pick a **Sound file** (WAV, MP3, OGG, FLAC or M4A). **Starts at** is where
  in the video it begins, **Volume** how loud, **Fade in** / **Fade out** how long it takes to come up and
  to go away. It is cut at the end of the video; a file shorter than the video just ends early.

Use music you have the rights to: the app does not check. The video gets a normal sound track (AAC), so it
plays everywhere.

<a id="brand-kit"></a>
### Brand kit & logo

<img class="panel" src="img/panel_6_brand.png" alt="Brand kit &amp; logo">

A brand kit is a company's look for its videos and pictures: the logo, two colours, a font and a contact
line. You work for your own company and for others, so there is one kit per company; every project uses
one, and a kit is stored in your **Brand kits** folder ([Locations](#locations)); **Load a kit** lists the kits of
every Brand kits folder – the company's too – each with its badge.

The kit **Fresing** comes with the app (Fresing's logo and colours). It is always in the list of kits and cannot
be changed or deleted: load it, give it another name and **Save kit** to make a copy of your own.

1. Type a name in **Kit** (the company).
2. **Logo**: pick the logo picture. It must be a **PNG or JPG** (a PNG with a see-through background looks
   best). A logo in another format, such as SVG, cannot be used: export it as PNG first.
3. **Card colour** is the background of the title and end card, **Text colour** the colour of the words on
   them. **Font** is optional (a .ttf or .otf file); empty uses the app's own font. **Contact** is the line
   under the logo on the end card, for example the website and e-mail address.
4. **Save kit** puts it in the library. The arrow next to **Kit** lists the saved kits: pick one to fill in
   everything at once. This project keeps its own copy, so it still opens the same on a PC without the
   library. **Delete** removes the saved kit from the library only.

**Logo on images** puts the logo in a corner of every still image you render (**Corner**, **Size**).

<a id="labels"></a>
### Labels

A label is a few words in a box with a thin line to a spot on a part: "Gripper", "Cylinder Ø63", "Max.
25 t". It shows in stills and in MP4 videos, in the brand kit's colours and font.

<img class="panel" src="img/panel_6_labels.png" alt="Labels fold: two labels, the second one picked">

1. Press **Add a label**, then click the spot on the machine that the label should point at. (Esc cancels.
   The face under the mouse lights up with the part's name before you click.)
2. Type the words in **Words**. The label is in the list; the tick in front of it switches it on or off.
3. The box goes beside the machine by itself, near its spot, never on top of another label. You do not
   place it.
4. The spot belongs to the part you clicked: when that part moves in an animation, the line follows it in
   every frame. When the part is hidden (a **Hide** step, or its subassembly is hidden), its label is hidden too.
5. **Only during**: pick an animation step and the label shows only while that step happens, fading in
   and out. Empty: all the time. In stills every label that is on shows.
6. **Move the point** clicks a new spot; **Select part** shows which part the label points at.
   **Text size** makes all words bigger or smaller; **Draw labels in renders** switches them all off.
   **Show in the camera view** draws them over the 3D view's camera view as the video has them
   ([more](#finish-in-view)).

Labels do not look behind parts: a spot that is hidden behind another part still gets its line.

**Several lines and live numbers.** Type **\n** in **Words** where a new line should start: the box grows with the
lines, which are lined up on the left ("Lay data\nTop tension …"). A label on a **cable that hangs into the sea**
(4 Motion > Cables and paths > Into the sea) can show that cable's numbers, worked out again for every frame of a
video: type **{top}** (top tension, kN), **{bottom}** (tension at the seabed, kN), **{layback}** (m), **{angle}** (how
steeply it leaves the horn, degrees), **{depth}** (water depth, m), **{speed}** (how fast its speed joint pays it out,
m/min), **{laid}** (m on the seabed) or **{hanging}** (m in the water). For example
`Top tension {top} kN\nLayback {layback} m` shows "Top tension 18.9 kN" and "Layback 32.0 m". On any other part
these words stay as typed; a number the cable does not have yet shows "–".

**Labels follow "Units for outputs".** In videos, stills and the 3D page's Film the live numbers are written in the
project's **Units for outputs** ([Fresing > Units](#units)): with **Imperial** "Load {load} t" reads "Load 27 558 lb" and
"Layback {layback} m" reads "Layback 105.0 ft" – the unit you typed after the field is replaced by the output's own (a
cable's {speed} in ft/min). With metric units the label keeps the unit you typed (m/min stays m/min); only the decimal
sign and the grouping of long numbers follow the choice. The words you type yourself are never changed.

<a id="watermark"></a>
### Watermark

<img class="panel" src="img/panel_6_watermark.png" alt="Watermark">

Words or a logo across the picture, for a draft you send before the final render.

1. **Watermark**: the words **DRAFT**, **CONFIDENTIAL** or **Own text**, or a logo: **Fresing logo** or
   **Brand kit logo** (the logo of the kit above). **Size** is how tall the letters are (for a logo: how big it
   is), **See-through** how strong it is (1 = solid).
   A logo has two more choices. **Place**: **Centre** (one logo in the middle), **Tiled** (a pattern of logos
   across the whole picture, turned like the words) or a small one in a **corner**. **Logo colour**: **Colour**
   (as it is), **White** (for dark pictures) or **Dark** (for light pictures).
2. Switch **Watermark on the next renders** on. Every image or video you render, or add to 7 Render queue,
   while it is on gets the watermark; the job remembers it (its name says "with watermark").
3. Switch it off again, add the same render to the queue once more, and the final comes out clean. The
   project does not change.

It works for stills and for MP4 videos (not for PNG frames).

<a id="product-video"></a>
### Make a product video

<img class="panel" src="img/panel_6_product_video.png" alt="6 Animation: Make a product video, options open">

One button makes a first complete film from what your project already has. Open the fold **Product video settings** at the top of
6 Animation, set the options and press the blue button **Make a product video** under it.

- **Length**: about 20 (a short clip for social media), 30, 60 or 90 seconds, title and end card included. The steps
  share the time; at 20 s the two cards take 6 s of it, so the line under the button says what was left out, if anything.
- **Take apart**: **Biggest (automatic)** takes the biggest subassembly (at least 5 parts, not the whole model); or the one selected in 2 Structure; or none.
- **Motions to show**: how many joints (longest travel first; each goes to its far limit and back) and then saved
  poses, followed by a **Back to CAD** step that brings the machine home before the take-apart. 0 shows none. The
  motions are the model's joints, made in **Machine builder**: a model without joints gets none (nothing is guessed from
  part names), and the line under the button says "they come from Machine builder – ask who set up the model".
- **Title card**, **End card** and **Captions** use the brand kit (6 Animation > Brand kit & logo). **Title** empty: the
  project's name (its file name; before the first save, the machine's name made readable, e.g. "Test mill enclosed").
  A new Product video puts the brand kit's logo in the bottom right corner (choose another corner or No logo afterwards).

The start camera is fitted so the **whole machine** stays in the picture all the way round the turn and while its joints
move (a boom that swings up stays in); only the subassembly's camera and the close-ups come closer. In a workshop
(Surroundings maker) it frames the machine, not the hall, and the line under the button says so when the turn goes above
the workshop's roof or behind a wall. Its **Time test** keeps every step you changed (any setting of a step, its Motion too);
in the **Client view** it tests the video as it is and never makes it – there is none yet: it is made in the full app.

The new video takes the **music**, the **logo** (corner and size), the subtitle and the picture framing from the animation
you were working on (the one selected in the animation list), so you do not set them again. The line under the button gives
the whole length, cards included, for example "31 s with title and end card". Pressing the button again keeps the Product
video's own choices.

The video is a new animation called **Product video**: a turn round the machine, the motions, the subassembly taken
apart and put together again (an Assembly sequence) and two close-ups. The close-ups come from your first two saved
cameras that show part of the machine close (a view of the whole machine, such as the one the import makes, does not
count). Without such cameras the app picks the spots itself: a type plate or another logo first, then the moving parts
round each joint (a boom at its hinge), each seen from the side that shows most of it. A part the project has nothing
for is left out (no joints: no motions; no subassembly: no take-apart); the line under the button says what.

**Time test (2 frames)** under the button renders two frames of the product video with its quality and size and says
how long the whole film will take (progress, **Stop**, the result and "Changed – test again" as in the
[Video box](#queue-time-test)). It makes the video first if it is not there; steps you changed are kept.

Every step is an ordinary step: change it, add one, switch one off. Press **Make a product video** again to make it
anew; the app asks first if you changed its steps. Then **Build & play**, or **Add to queue** in 7 Render queue as for
any animation. Other animations are never touched.

