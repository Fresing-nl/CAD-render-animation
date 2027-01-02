<a id="import"></a>
## 1 Import – bring in the STEP model

<img class="panel" src="img/panel_1_import.png" alt="1 Import after a model update">

Reads a STEP assembly from Inventor, Fusion or any other CAD program, with its assembly tree, part
names, colours and material names. Later it updates the model to a new revision without losing
your work.

**Import**

1. **Detail**: **Draft** (fast, coarse curves), **Normal** (good for most renders) or **Fine** (smooth
   curves for close-ups; slower, more memory). Round parts get their facets by size: a big carousel,
   drum or slewing ring stays smooth on its outline (the flat spots are at most 2 mm deep at Draft, 0.5 mm at
   Normal, 0.2 mm at Fine; a Ø10 m ring used to have 3.7 mm at Normal), while bolts, nuts and washers that
   the app recognises by name get fewer segments (about 12 / 20 / 32 round), which you cannot see in a render
   but which makes big models lighter. Other small parts (cutters, lamps, workpieces) stay as detailed as before.
   **Long cables and hoses** (a round section swept along a curve, recognised by shape) get their segments round
   by their diameter (a Ø20 mm cable: about 10 / 16 / 25 at Draft / Normal / Fine) and rings along only where they
   bend: a 30 m cable comes in with about a tenth of the triangles it used to have and looks the same, so a model
   with many cables imports, turns in the view, renders and exports faster.
   A project imported earlier keeps its meshes until its next **Update to new revision…**: then the round parts
   come in with the new facets, and painted faces, joints and looks stay.
2. **Up axis**: **Z up** for most files. **Y up** when the model comes in lying on its back. You can still
   change it after the import, per model (below).
3. Click **Import STEP…**, select your file and click **Import STEP** in the file window. You can also drag a
   STEP file from Explorer onto the view.
4. If **Ask for import settings at each import** is on, **Import settings** opens. Check **Detail**, **Up axis**
   and the choices for colours, welds and parts to leave out. Click **Continue**. See [Import settings](#import-settings)
   and [Import options](#import-options) below.
5. Wait for the progress bar. Big files are read on all processor cores but one, so the PC stays
   usable. <kbd>Esc</kbd> with the mouse over the view cancels.

<a id="model-name"></a>
The box under the button then shows the model: its name, the file it came from and the date, its parts (placed, and
how many different), its triangles and how long the import took. **A model is named after its file**: `crane_revB.step`
comes in as **crane_revB** – the name in this box, at the top of **2 Structure** and the name the first save of a new
project proposes; the name the CAD program gave the assembly stays on the parts below it. The line under the name says
where it came from and when: "from crane_revB.step · imported 3 Dec", after a model update "from crane_revC.step ·
updated 4 Dec". The same file imported twice is "crane_revB" and "crane_revB (2)", and the second **lands beside the first** (along X,
a tenth of its width between) instead of inside it. **Rename…** beside the name gives
the model a name of your own ("Crane rev B"); the file and the parts keep theirs. A project made before 0.2.373 keeps
the names it had. An unchanged file imports again in seconds, from a stored
copy (**More > Clear import cache** throws those copies away if disk space is short).

<a id="before-import"></a>
### Test pieces before importing a model

<img class="panel" src="img/before_import.png" alt="1 Import with the test piece menu">

All eight tabs are available in **All functions**. For a first picture, open **5 Scene & Render**, choose
the sea, set the time of day and add a camera. **Render image** uses that camera. You can also prepare looks
in **3 Looks**, try a camera move in **6 Animation**, queue pictures or practise with a crane in **8 Lifting plan**.
Close the starting hint with its × when you know your way around.

**1 Import > Put in something to test with** gives you a box, cylinder, plate with holes, test crane, test car,
truck or person. Try a look on the plate or a joint on the crane. **Remove test pieces** takes them all out.
Your imports stay. Undo brings the pieces back.

On the first import, keep the camera by leaving **Look at the model** off. Turning it on makes a new camera.
To replace the last test piece, tick the placement question. The model stands on the same spot, even if its
drawing origin is off to one side. When the sizes differ by a factor of ten or more, **Fit the scene** frames
the model with a new camera and fits the view. The model keeps its real size.
See also [Start scene](#my-start-scene).

<a id="import-settings"></a>
### Import settings – painted, bare and partly painted parts

<img class="panel" src="img/window_import_settings.png" alt="Import settings: the colours of a file, each Paint or Material">

Use this window to check the choices before bringing in the model. Press **Continue** or <kbd>Enter</kbd> to
start the import, or **Cancel** to close the window. **Update to new revision…** and **Import again** start with
the choices for that model. See [Import options](#import-options) to bring the window back if you skipped it.

- **Finish**: **Keep CAD paint** (the default) brings parts and faces that are painted in the CAD file in painted in
  their colour, and bare parts as their material. **CAD material only** brings every part in as its CAD material and
  leaves the CAD paint out (parts without a material in the file keep their colour: they have nothing else).
- **Paint look**: the look the painted colours get, in their CAD colour – **Paint, satin** unless you pick gloss,
  matte, powder coat or painted cast iron.
- **Colours in this file**: one row per colour, the most used first, with its colour in words (a close RAL colour by
  its name; hold the mouse over it for the CAD file's colour code) and **Paint** or **Material**. Click a row to see how many parts
  and faces have it and why it got its default; **Look of this colour** picks a look for every part and face of that
  colour – one of the paints (it keeps the CAD colour) or any material of the library, your own materials included.
  More than 8 colours: the list scrolls. While a big file is still being read the window says **Reading the file…**;
  **Continue** works already – every colour then gets its default.
- **Weld beads become welds** is on by default. With it on, you can paint and list the beads in **3 Looks >
  Welds**. Switch it off to leave the weld beads out of the import. The line under it says how many parts are named as welds; beads without such a name are
  found by their shape while importing.
- **Detail** and **Up axis**: as described above; they stay the starting values for the next import.

**How the colours get their default.** Inventor writes no appearance names, only colours: a bare part carries the
colour its material has in Inventor (S355J2: a light grey, #DFE0DB), a painted part its paint's colour, and a part
with painted faces keeps its material's colour on the rest. So, for every colour:

| The colour is on … | Default |
|---|---|
| single faces, different from the rest of the part | **Paint** – exactly those faces |
| a whole part, and it is not its material's own colour | **Paint** (a part painted as a whole) |
| a part in an assembly, set there (a component's appearance) | **Paint** |
| a part, and it is its material's own colour (bare steel, stainless, aluminium, cast iron, brass, copper) | **Material** |
| a part named with a paint appearance (Fusion: "Paint - Enamel Glossy …") | **Paint** |
| a part named with a metal, plastic or rubber appearance (Fusion: "Steel - Satin") | **Material** – the name wins |
| a plastic or rubber part | **Material** – its own look in its colour |
| a part without a material in the file (most supplier files) | as before: its name decides first (a cylinder's rod stays chrome), else its colour |

A light-grey paint (RAL 7035) and bare steel are told apart by the exact colour, never by "light grey". A face that is
a material's own colour on a painted part – a machined bore – comes in bare. Each paint colour has **one group** in
3 Looks (**Colour #…**), however its parts got it; switch it to another look there as usual. Fastener rules and your
own rules still come first. For a part with a material the CAD paint goes before the part types – a painted tube of a
weldment is paint like the rest, not a shaft; a part without a material is sorted by its name first, as before. A
colour whose parts are all cast iron gets **Cast iron, painted** while the Paint look is left at **Paint, satin**.

**A model imported before this version** keeps its looks: it has no import settings. To give it the CAD file's paint:
**Update to new revision…** (the same file is fine), choose **Keep CAD paint** in the window (it says **As before**
first) and click **Continue**. A new revision keeps the model's choices; a colour it did not have gets its default and
is named in the update report.

**Describe the looks** (optional): words such as `frame RAL 5010, cylinders chrome` give those parts their look on
this import, without a list first: the message after the import says what was left out or not understood. **Use last
words** puts in what you typed last (see [Describe the looks](#looks-words)).

<a id="import-options"></a>
### Import options – leave out small parts, bolts or sub-assemblies; very large models

<img class="panel" src="img/window_import_options.png" alt="Import settings: part size, bolts, nuts and washers, More options with the sub-assemblies to include and the two switches for very large models">

Under the colours, the same window has the options that make a big model lighter. Each starts at "everything as it
is", so a file comes in as before unless you change one.

- **Part size**: **All parts** (the default), or leave out parts smaller than **5**, **10** or **25 mm**, or **Own**: a
  number you type. A part's size is its largest side. When the file is in the import cache already (1 Import >
  Imported models), the line under it says at once how many parts that leaves out ("Leaves out about 1,240 parts of
  11,228"); otherwise they are counted while the file is read.
- **Bolts, nuts, washers** (found by their names, as the sorting finds them): **Include** (the default), **Simple** – each
  becomes a plain light shape: a hex or round head and a shank, a hex nut, a flat washer, about half the triangles or
  less – or **Leave out**. The line under it says how many the file has.
- **More options** (click to open):
  - **Sub-assemblies to include**: **Choose…** shows every sub-assembly of the file with a tick box, all ticked.
    Wait for the list to load, then untick a subassembly to leave out all its parts. The line above the list gives
    the number of parts left out.
    The arrows open and close a branch; type in the list's search field to find one by name. **Tick all** /
    **Untick all** under the list.
  - **For very large models** – two switches, both off unless you switch them on (or your saved settings have them):
    - **One object per sub-assembly** and its **Level**: every sub-assembly at that level comes in as ONE object –
      level 1 is the sub-assemblies right under the model, 2 the ones inside those, and so on; parts above that level
      stay as they are. The line under it says how many objects that makes ("3 sub-assemblies with 8 parts become 3
      objects: about 15 objects in all" for the test crane). Its parts keep their looks: every part is still sorted
      into its group, counted there and shown in its look, and 3 Looks changes them as before. What you give up: **the parts inside
      cannot move on their own** – no joint, pose, Take apart or move of one part inside it; the whole object can still
      get a joint, be hidden, placed or copied. A model update matches it as one part; an update with the switch off
      gives every part back as an object of its own (a joint on the object goes to its sub-assembly). The project file
      gets bigger: the object holds every copy of every bolt in it.
    - **Leave out parts hidden inside others**: after the file is read, parts that no view from outside the model
      reaches are not imported – parts inside a closed housing, the rollers inside a bearing. It is careful: a part
      counts as hidden only when it is closed in on every side, and a gap of about a centimetre that lets you look in
      counts as a view (checked with rays from each part outwards in thousands of directions). A room behind a closed
      door counts as closed, so its contents are left out too. It takes a few seconds more on a big model. The parts
      are listed in the import report as **hidden inside other parts** and come back with a model update with the
      switch off.
  - **Put the model on the floor, centred**: its lowest point on the floor, its middle over the centre of the scene.
    It is on for the first model of a project and off when the project already has a model – separate files of one
    machine keep their places from the CAD file to each other. A model update never moves a model.
- **Use these next time without asking** (bottom left): your choices become your defaults (not the colours – they
  belong to each file) and the window is skipped from then on: a picked or dropped file comes in with them, and the
  message says **Imported with your saved import settings – change them in Settings**. **Update to new revision…** and
  **Import again** then use the model's own settings. To show Import settings again, open **Fresing > Settings… >
  General** and tick **Ask for import settings at each import**. **Forget them and ask again** also clears your
  saved defaults.

**What is left out is not imported at all**: it is not read past the file's structure and not meshed, which is what
makes the import faster. The **import report** in 1 Import lists it by reason – sub-assemblies you unticked, bolts,
nuts and washers, parts smaller than the size, parts hidden inside other parts, weld bodies (Welds off), and parts
with only lines or points (no faces – nothing to show, whatever the settings) – with the most common names. A sub-assembly
that loses all its parts is not made. The model keeps these choices. To bring back parts you left out, turn on
**Ask for import settings at each import** if needed, then use **Update to new revision…** to change the choices. Pick the same STEP file if
you have no new revision. The returned parts appear as **New**. The report lists any newly omitted parts as
**Left out**.

**Supplier files: parts of several bodies, surfaces, loose patches.** A file from a supplier often has parts that
are not one closed solid: a part of several bodies (a multibody part, or a whole small machine saved as ONE part), a
composite of surfaces (a quilt, a surface body), or loose patches from a converted file. They come in like any part:
- **Each body keeps its colour**, as each face does: a face's own colour wins over its body's, a body's over the
  part's, and a colour set on the part in the assembly over all of them. A part whose bodies all have one colour is
  one coloured part (in the Import settings, in 3 Looks and in its group); a part whose bodies have different colours
  goes into the group of the colour most of its surface has, the other bodies' faces keep their own colours (as
  painted faces do – 3 Looks shows them under the part).
- **Patches that point different ways** (some inside out – they would show black or see-through) are turned one way:
  a closed set of patches outwards, an open sheet the way most of it points already. A sheet that points one way, and
  every solid, is left exactly as it is.
- **A part with only lines or points** (a sketch, a centre line) has nothing to show: it is left out, and the import
  report says how many and which.
- A part of several bodies is **one part** unless you split it (below): then its bodies cannot move on their own
  (it gets one joint, one look per colour).

<a id="split-bodies"></a>
**Split a part into its bodies.** When the bodies of such a part should move or look different (a supplier's whole
small machine saved as ONE part), split it:
- **At the import:** tick **Split parts of several bodies into parts of their own** in the Import settings (it says
  how many parts have several bodies; off at first, remembered like the other choices).
- **Later, on one part:** right-click it in the view > **Split into its bodies…**, or select it and click
  **Split into its bodies…** below the tree in **2 Structure**. Read the list of changes, then click **Split**.

The part becomes a **sub-assembly of the same name at the same place**, with one part per body: a body keeps its own
name from the file where it has one, else it is called "NAME body 1", "NAME body 2" … (biggest first). Colours,
material groups, hidden state and place stay as they were; loose surfaces stay together as one part "NAME surfaces".
Every copy of the part splits the same way. Bolts, nuts and washers among the bodies are found and sorted like any
other part. A part of more than 1,000 bodies asks first: the 1,000 biggest become parts, the rest stay together as
"NAME small pieces".

What hangs on the part moves with it: its **joint, cylinder, cable, pose and animation steps** stay on the new
sub-assembly; **labels, decals and painted faces** go to the body they sit on, and so does a group you picked for a CAD
colour. What cannot be carried (a weld bead on the part; a part that is a milling bit, the workpiece or a CNC tool –
pick one of its bodies again) is named in the window **before** you click **Split**, for every copy. When you copied the whole
model, its copies change with it. The window and the message after splitting name the work lost on each copy.

Select a body or its parent in **2 Structure**, choose **One part again…**, read the list and click **One part**
to put the bodies back together. Painted faces (also those painted on one copy only),
logos and labels go back onto the part. The part gets a **material group** you gave its bodies only when all bodies have
the same one; otherwise it gets the group it had as one part. What hangs on one body alone cannot stay, and the
window names all of it first: a joint, a cylinder, a hose end, a camera that rides on it, a pose's move, the milling
workpiece, a screen, a group of its own, a body you moved or hid. "Nothing of your work is lost" stands there only when
there is nothing of the kind. Afterwards the app compares the painted faces, logos and labels and says so if one did not
come back.

Both take a **built animation** off (its steps stay): the window says so, press **Build** again afterwards.

A **model update** to a new revision keeps the split and finds the same bodies again – also when the supplier added or
removed a body (they show as new or missing in the update report): a body with its own name in the file by that name,
a body without one (or with a name several bodies share, such as four "ISO 4017 - M10 x 30" bolts) by its shape and
the place of its middle (5 mm). A body whose shape **and** place both changed is not found again: it shows as missing
and a new one comes in, and its joint is removed (the report says so) – it never goes to another body. The choice is
kept per part name: parts with the same name split together; a part the supplier renamed stays split when its bodies
are the same (the report says "… is now called …"). The split needs the model's import cache (1 Import); without it
the window says to import again.

<a id="drop-a-file"></a>
**Drop a STEP file on the view.** Drag a .step or .stp file from Explorer to the 3D view or the Outliner. The side
panel opens on **1 Import**. If **Import settings** opens, click **Continue**. Watch the progress bar for the
import to finish. <kbd>Esc</kbd> over the view cancels an import in progress. The model's box appears once it
is in. One <kbd>Ctrl</kbd>+<kbd>Z</kbd> takes the import back. Drop files one at a time. If you drop several,
the app imports the first and says so. You can also drop a glTF, OBJ or FBX mesh model.

<a id="up-axis-after-import"></a>
**Fix a model lying on its side after import.** Open **1 Import** and find the model's box. Under **Up
axis**, click **Y up** if the CAD file uses Y for height, or **Z up** if it uses Z. The model turns at its own origin. Everything you made on it keeps working: joints,
cylinders, mechanisms, slices, poses, saved scenes, labels and cameras riding on its parts. When the project holds
only this model, its other cameras turn with it, so saved views still look at it. A built animation is taken off
(the message says **Build again**); built again it gives the same motion, turned. One <kbd>Ctrl</kbd>+<kbd>Z</kbd>
undoes it. A model update to a new revision keeps the chosen axis. The **Up axis** above **Import STEP…** stays the
choice for the next import.

<a id="imported-models"></a>
<img class="panel" src="img/panel_1_imported_models.png" alt="1 Import: the Imported models fold opened">

**Imported models** (a fold under the model boxes; its title row says how many are stored) lists every model in
the import cache, newest first: its name, parts, detail, size on disk, when it was stored and the file's name. A file
that was moved or deleted since is greyed with **File moved**; a changed file says **File changed since**. More than
10 stored: a search field narrows the list. Each row:

- **Import again** adds that model to this project. An unchanged file comes from the stored copy in seconds (nothing
  is read); a changed file is read again, and the message says so; a moved file comes from the stored copy.
- The folder button (**Show in folder**) shows the file in Explorer (a moved file: the stored copy's folder).
- The bin (**Remove from cache**) asks first, then deletes the stored copy and frees its space. Models already in a
  project are not touched; the next import of that file reads it in full again.

Where the cache lives: in the app's settings folder,
`%LOCALAPPDATA%\FresingRender\…\portable\extensions\.user\user_default\fresing_render\cache` (one folder per
stored model). How big it grows: about 40 bytes per triangle
(measured on the test crane: 5,890 triangles, 244 KB) – a model of a million triangles takes about 40 MB. Nothing
is thrown away by itself, except copies made by an older version of the app (at the next import) and the older copy
of a file that was read again. The fold shows the total; remove what you no longer need, or **More > Clear import
cache** for all.

**The same file twice** (two cranes on one quay): import it again. Each copy is its own machine: hiding
a part, visibility sets, poses, Show/Hide steps and model updates of one copy never touch the other.
Sorting rules and materials treat both copies alike. To make a second machine that follows the original
when you update its STEP file, use [Copy and Paste](#copy-paste) on the whole model. Projects made before 0.2.44 with a file
imported twice are sorted out when they are opened: the first copy keeps everything that was saved for it.

**Placing a copy:** select the model's top row (its root) and move or turn it in the 3D view (<kbd>G</kbd>,
<kbd>R</kbd>). The whole model stays where you put it: through Build & play, poses, saved scenes, the start
scene, **Everything back to CAD position** and model updates. A part moved by hand *inside* a model is different:
that goes back to its place at the next pose or Build, unless a pose or an animation step holds it.

<a id="update-model"></a>
**Update to a new revision**

1. In **1 Import**, click **Update to new revision…** below the model's name. Choose the new STEP file. If
   **Import settings** opens, check the saved choices and click **Continue**. A part with the same shape, face
   colours and Detail keeps its mesh and takes its position from the new file. The report says how many parts
   were kept. The first update of a project imported with an older version can read every part again.
   Only new and changed parts are made again, and only missing parts are deleted.
2. **Before anything changes, the app looks at what would be lost.** Is there something – a joint, a hidden part, a step
   of an animation, a label, a group you picked by hand – that has no part in the new file any more, or painted faces
   and logos whose face is another one there, the window
   **What the update would lose** opens and names it. It also opens when there is motion to check.
   **Parts** lists what is new or missing. **Motion** shows which joints, loops, cables, cameras and steps
   the app expects to keep, move with a part or lose. Check **Look at this** before you click **Update**.

   <img class="panel" src="img/window_update_look.png" alt="What the update would lose: two parts to pick, and the joint and the group that would go">

   - **Which new part is it now?** lists the old parts and assemblies with work on them that were not found, or that fit
     two new ones equally well (the app never guesses then). Pick the new one next to **Is now**: its work goes along,
     and the list under it gets shorter at once. In a row of equal modules one answer decides the rest of the row. Leave
     **None of these** when the part is really gone.
   - **Update** goes on, with your choices. **Cancel** leaves the project as it is.
   - Changed your mind after the update? <kbd>Ctrl</kbd>+<kbd>Z</kbd> brings the old model back with all its work, and
     the project as it was just before is in **File > Backups…**.
3. Your work stays: materials, painted faces, logos and stickers, hidden parts, joints, cylinders,
   mechanisms, way covers, slices, poses, saved scenes, animations, labels and the camera's sharp spot. Joints,
   cylinders and mechanisms that link this model to another one in the project (a crane on a ship's
   deck) stay too, whichever of the two you update.
4. **Moved and renamed in one go** is found too: when a whole assembly stands somewhere else and its parts have new
   names, the app compares the shapes at their places *inside* the assembly. The report says so in one line, for example
   "FEED UNIT: 4 parts moved about 250 mm and have new names. Same shapes at the same places inside it: they kept their
   work".
5. A report lists the parts that are **New** (**Select new parts** selects them, so you can give them
   a material) and **Missing**, the parts that **changed shape** (for example "14 parts changed shape: BOOM TIP
   SHEAVE, …" – their work is kept; **Select changed parts** selects them so you can look at them), parts whose
   faces changed so their painted faces are gone (paint them again) and labels whose part is gone (pick their point
   again), and what else went with a part that is gone. A part that **could not be read** from the new file is named
   there: the old one stays in your project (update once more to try again). Was the part also **renamed** in the new
   file? Then the app cannot know it is the same one: the old one goes and the report names it. With copies of the model in the project, the report also says what each copy lost, for
   example "Copy 'CRANE (2)': …". × hides the report. Click **Last model update** under **1 Import** to open it again.

   **Motion** now shows what happened. Check **Lost** and **Look at this** before playing or lifting.

   - A joint follows the hole, shaft or face you picked. When the face is gone, two holes could fit or
     a shaft and hole no longer line up, click **Pick axis for** the named joint. Click the right face
     in the view. Turn or slide the joint a little to check it. Check the travel limits too.
   - If a track or digging chain no longer fits, click **Make it again** and pick the new wheels.
     When asked, confirm **Remove and make** to remove the old loop's own joints. Your own joints stay.
   - For an extra lane with matching parts, click **Give it the same route** to draw the neighbouring
     cable's route on the new parts. It uses the same diameter and look. Check the new cable in **4 Motion**.
     If there is no clear match, pick the route yourself.
   - When the part under a lifting point or a guide changed shape, check the point on the new part.
     Pick it again if needed. A kept part can have its hole in a different place.
6. The model, its parts and their meshes keep their names: a part is called the same after the update as before it,
   never "….001". Copies of a standard part keep the CAD name in front ("ISO 4762 M24 x 60 - 12.9.001", not
   "ISO 4762 M24 x 60 - 12.001"), also in a fresh import.
7. If the update cannot finish (for example a damaged file, or the PC runs out of memory), the status
   line says **Model update failed** and why, and the project stays exactly as it was: nothing is
   half-updated.

<a id="mesh-models"></a>
### Mesh models (glTF, OBJ, FBX)

A model you did not draw yourself – a vessel or a truck downloaded from Sketchfab, a model a client sends as glTF –
comes in like a STEP model: an explorer tree, groups and looks, joints, poses, animation, clash check, renders
and the web 3D model.

1. **File > Import mesh model…** (in Full access: File > Import > Mesh model (glTF, OBJ, FBX)…), the button
   **Import mesh model…** under
   Import STEP, or drag a .glb, .gltf, .obj or .fbx file onto the view.
2. In the file browser (the gear at the top right) three settings:
   - **Units**: glTF is always in metres and FBX says its own units. An OBJ file does not: **Auto** guesses
     millimetres when the model is 500 units or more across, else metres, and says what it guessed in the
     status line and under the model's name. Wrong? Import again with the right units.
   - **Up axis**: most OBJ files are **Y up** (the Auto choice); pick **Z up** when the model comes in lying on
     its back. glTF and FBX say it themselves.
   - **Split by loose parts**: a model that comes as one big mesh gets every separate piece as a part of its
     own, so you can move it and give it a look. **Auto** does this when the file has fewer than 5 meshes. A
     mesh of more than 999 pieces keeps its smallest pieces together as one part "… small pieces".
3. The progress bar and <kbd>Esc</kbd> work as for STEP. An FBX file is read by Blender's own FBX importer in
   the background first (a few seconds more).

**What you get**

- **Parts and names** from the file's node tree; a part the file uses several times (four wheels) is stored
  once, like a repeated bolt. A mesh with several materials becomes one part per material.
- **The look "From file"**: every part shows the colour, shine and pictures (textures) its file gave it.
  The pictures are packed into the project, so it stays one file. The material groups are named after the
  file's materials; pick another material for a group (More materials…) and it replaces the file's look as usual
  (pick **From file (the model's own look)** under *Other* to have it back). A part that lands in a group an
  earlier model already made (a pin among your own machine's pins) takes that group's look; pick **From file** for
  that group if its parts should keep their file's looks (parts without one show the group's colour).
- **Faces like a CAD model**: a mesh has no CAD faces, so the app finds them – flat faces, round faces (a
  facetted shaft, hole or slewing ring of 16 sides or more) and the rest. Clicking a round face for a joint
  gives its axis through its centre, as with a STEP part; hover, painting faces and stickers work the same.
- **Credit**: many downloaded models are free only if you name their maker (CC BY). The app reads the credit
  line the file carries (glTF) or the *license.txt* next to it (Sketchfab) and shows it under the model's name.
  The text block **Model credits** in the project keeps the full text of every mesh model (Blender's Text
  Editor shows it). Put that line under any picture or video you share. When the line says "No credit line in
  the file", check the licence where you downloaded the model.

**Update to new revision…** under a mesh model's name reads a new version of the same file. Parts are matched by
their names; a part renamed in the new file is found by its shape and place, keeps its work and is named in the
report ("BOOM is now called MAIN BOOM"). Names the app makes itself – the numbers of split pieces
("WELDMENT 3") and "Node 7" for a node without a name – change when a piece is added or removed, so those parts are
matched by their shape and place, never by that number. A group without a name ("Node 5") follows its parts: work
on it – a Hide or Show step, the eye in 2 Structure, an Assembly sequence – stays on the same parts when another group
is added or removed, when the new revision moves the group (its parts with names of their own are found by
name wherever they went), and when only that group is left in the file. When the group moved and one of its parts
also changed shape, or its parts have no names either, its parts are found by their shape and the move they share;
a part that changed keeps its work too, and the report says what happened ("Node 4 moved 100 mm; 1 part changed –
its work is kept"). Names with letters such as å or ö stay as they are, also when another line of an older OBJ file
is in Windows' own code page. A change to the files next to the model – the OBJ's material
file (.mtl), a picture or a glTF's .bin – is noticed too: the model is read again, also by a new import. The file's
own looks stay in the project when no part shows them (a group with another look), so **From file** always brings
them back.

> **Projects on a shared drive:** when someone else has the project open, a red box "In use by
> *name* on *computer*" appears here. Save your changes under another name (File > Save As) – the app never
> saves over their project ([Never over a colleague's project](#save-in-use)).
> The same happens when you open one project in two Fresing Render windows on your own PC: the second
> window says "In use by you, in another Fresing Render window on this PC". Work on in the first
> window, or save the second under another name. When the first window closes (or crashed), the
> second one takes the project over within two minutes.

<a id="export-mesh"></a>
### Export mesh (STL, OBJ, glTF)

**File > Export mesh…** saves the model – or what is selected – as a mesh file for another program. Pick the file; on
the right of the file window choose:

- **Format**: **STL** (triangles only, no colours: 3D printing, CAD and FEA programs), **OBJ** (with the looks'
  colours as materials, a `.mtl` file beside it) or **glTF (.glb)** (one file with the looks' colours: web viewers,
  game engines, 3D programs).
- **What**: the **Selection** (a part, a subassembly, a model or several – everything under it) or the **Whole
  model**. Below it you read how many shown parts go in. Nothing selected: the whole model is picked for you.
- **Units**: mm or m. STL starts in mm, OBJ and glTF in m (glTF always counts in metres; other programs expect that).
- **One file per part** (STL only): a folder named after the file, with one STL per part (`BASE.stl`, `BOLT.stl`,
  `BOLT 2.stl` …). Each export gets a new folder. If `parts` exists, look for `parts 2`, then `parts 3` and so on.
  The message names the folder to send, even for one part. Earlier folders keep their files.

Only what the view shows goes in: hidden and left-out parts stay out, fasteners and welds go along as they show,
hoses, cables and tracks as they are drawn, every part where it stands at the frame shown. Stickers stay out. The
looks go as plain colours (with their metal and roughness) – never a picture of a look or of the Fresing assets pack.
On a big model the status bar shows how far it is; **Esc** stops it. In the Client view Export mesh is off.


<a id="print-model"></a>
### Print your machine – a model for a 3D printer that moves

**File > Model for 3D printing…** turns the machine in your project into a scale model for a 3D printer. The model
**moves like the machine**: every joint you made in [4 Motion](#motion) works in the print, with the joint's limits as
its stops – a crane slews, its boom goes up and bends, a hook hangs on a thread, a track set tilts.

<img src="img/print_machine.png" alt="A plain crawler crane as a printed model on its base plate">

You get files for your slicer (Bambu Studio, PrusaSlicer …), one file per piece for a print service, and a **picture
sheet** (PDF) with every piece, every joint, what to buy and how it goes together.

<a id="print-window"></a>
#### Make the files

1. Show what you want to print; hide the rest (scenery, people, the load).
2. Put the machine in the pose you want to see in the window. Joints you switch off are printed in this pose.
3. Click **File > Model for 3D printing…**. A window opens.
4. **How big**: pick a scale (**1 : 50** … **1 : 200** or **Own**), or **By length** and type the longest side in mm. The
   line below gives the **assembled size**. A model can be bigger than the bed. Make cuts large pieces and spreads
   the pieces over as many beds as needed.
5. Pick your **Printer**. The Bambu Lab H2S is ready; pick **Own numbers** to type another printer's build space.
6. **What moves** shows a tick for each joint. If a hinge is too small, compare the eye diameter with the space on the smaller side. **Print it fixed** joins the sides. **Thicker on the print only** lets the eye extend beyond that width for this print. Try the joints again to check that the hinge still has enough length and room to turn. The model keeps its original shape. Leave **The app picks** as it is, or choose how a joint is made (below).
   The line under **Own gap** says whether the joints work: a moment after your last change the app **tries them**, with
   the same work as Make – can the two sides be put together by hand, does the screwdriver reach the screw, does the joint
   run its whole way. **Tried: all 4 joints move freely** is what you want to read. On a big machine (more than 400
   parts) press **Try the joints** yourself.
7. Read **At this size** at the bottom: which joint **cannot move**, why, at which scale it did move when the app tried it and
   what you can buy instead; which one moves but needs your eye; which joints
   are printed stiff, what is left out and what gets thicker. A part that is there more than once counts copy by copy:
   "2 × PAD" means that two of them are too small. A part shorter in every direction than the minimum wall also
   drops out. For bolts the app checks the diameter against the small-part limit.
   The first thickness list is an **estimate**. When the joint trial finishes it shows the parts the trial actually
   made thicker. For example, the hook can need a thicker wall while thread replaces its rope. Check the final
   list after **Make**.
8. Read **Goes into**, the line above it: the folder, and what happens to a model that is there already (below).
9. Press **Make**. The status bar shows how far it is; **Esc** stops it. You can keep working meanwhile.

<img class="panel" src="img/print_model.png" alt="The window Model for 3D printing">

When it is done a second window lists the joints that work, what to buy and what was changed. **Open the picture sheet**
shows the PDF, **Show in folder** the files: `… plate 1.3mf` (all pieces of one bed, laid out, with their names and
colours), the folder `STL` (one file per piece) and `Gap test - print this first.3mf`.

**Make** reads back the STL and 3MF files and checks every triangle. If a piece appears under **Did not pass the check: do not print these**, leave it out and try another scale.

**Making it again.** The files go to a folder with the model's name. A new model takes the place of the last one only when
all its files are written and checked. When you stop it, or the disk is full, the last one is still there, whole.

- **Another scale** replaces the last one too; the window says so before you start. Type another **Name** to keep both.
- **Another project** with the same name gets a folder of its own, "… (2)". If the app recovers a print from an old
  assets pack and the folder name is taken, look for "… (own)" beside it.
- **A file of the last one is open** in your slicer: Windows may keep that folder as it is. The new model then goes into
  "… (2)", and the app says so. The same happens when a file of the new one did not pass its check.
- **Your own files** in that folder, such as a project of your slicer, stay: the app takes away only files it wrote itself.
  When you saved over one of the app's files, yours stays too, with "(yours)" behind its name.
- **A folder from an older version of the app** stays as it is, and the new model goes into "… (2)": the app cannot tell
  there which files are yours.

<a id="print-gap"></a>
#### First print the gap test: which gap your printer needs

Every printer leaves a slightly different gap. Print `Gap test - print this first.3mf` before the model. It takes one to one
and a half hours and has, for gaps of 0.1, 0.2, 0.3, 0.4 and 0.5 mm:

- a bar with five discs that sit loose in it, five holes and a peg;
- a bar with the holes your **screws or pins** go through, printed the way the model's eyes are; the last hole, without a
  number, is the one a screw cuts its own thread in;
- when the model has a slide, a short **slide** as the model gets it.

1. Take the pieces off the bed. **Free the discs**: turn each with a small screwdriver, both ways. That is what a joint
   printed in place needs too.
2. Try the peg in each hole and your real M2 screw (or the filament, or the rod) in each hole of the second bar.
3. The **smallest gap where all of them move freely** is yours. In the window tick **Own gap**, type it, and press **Make**
   again.
4. Drive a screw into the last hole. It must hold when you pull. Put the slide in from its open end and its screw in.

**What you may open, and what never.** Take supports and strings out of a slot, and run a 2 mm drill by hand through the hole
a screw goes *through*. Never drill or file the hole a screw *holds in*, and never file a slide's slot wider: the screw's head
lies on its two lips, and the sheet says on how many mm². A slide that sticks needs a bigger gap, not a file.

<a id="print-week"></a>
#### What to buy, and the order of the week

The second window and the sheet's first page list what the model needs: **To buy**, with the length of every screw. Buy a
few more than it says, and have ready: M2 screws of 6, 8, 10, 12 and 16 mm with nuts and washers, a small screwdriver, a 2 mm
drill, sewing thread, plastic glue, small nuts or steel balls as weight.

1. **First day:** the gap test. Type your gap, press Make again.
2. **Then one joint**, the smallest one: only its two pieces. Put it together, move it fifty times. If it is loose, tight or
   breaks, change the gap or the scale now, before the long prints.
3. **The small pieces and the arms**, printed solid with four walls.
4. **The big pieces** overnight.
5. **Put it together without glue**, every joint once, in the order on the sheet; then glue. No glue near faces that move.
6. Keep a day free for the piece that has to be printed again.

<a id="print-joints"></a>
#### How the joints are made

| In the list | What you get | For |
| --- | --- | --- |
| **Hinge** | a tongue between two cheeks, a pin through all three; it stays where you put it | booms, arms |
| **Loose pivot** | the same, but it swings freely and leans a little sideways | track sets that must lie flat on the ground |
| **Turntable** | a round seat with a screw through its middle | a crane that slews |
| **Slide** | a tongue in a slot with a stop at each end; it goes in from one end, the screw's head keeps it in | telescopic parts |
| *(by itself)* | a wheel between two plates turns all the way round on an axle | wheels, rollers |
| **On a thread** | an eye on both sides, a thread between them | a hook |

**Pins** says what holds them:

- **M2 screw and nut** (the standard): you can tighten it, so a boom stays up. Leave it loose on the track sets, with a
  drop of glue on the nut.
- **1.75 mm filament**: a piece of printing filament pushed through. Nothing to buy.
- **2 mm rod**: steel or brass rod.
- **Printed in place**: both sides come off the printer as one piece, with a gap between them. No pins, but loose, and it needs
  a gap of 0.3 mm or more. Free it by turning; there is nothing to glue.

Which screw goes where, and from which side, is worked out with the finished pieces: head, nut and screwdriver need room on
the joint's whole way. Where they have none, the app takes another length, sinks the head or turns the screw round, and when
nothing fits it says so and names what to buy.

An eye has to be about 5 mm to hold a 2 mm pin. Where the scale gives less, the app makes the eye bigger and the sheet
says how much ("1.3 × what the scale gives"). Where even that does not fit, the joint is printed stiff and the list names
a scale at which it moved when the app **tried** it, or says that it stayed stiff there too. A joint without **Limits** is made
for 45° each way – tick Limits on the joint for its own range; one with a single limit gets 45° (a slide 20 mm) on the open
side, and the list says so. When nothing on the print stops a joint at one end, the sheet says that too. A wheel without limits turns all the way round.

**A chain or belt over wheels that move apart** (a chain on a boom that slides out) is printed as one stiff piece, so it would
hold that joint. The window names the joint; tick **Leave these chains out** and the joint moves – buy a small chain or a
rubber belt for it. A chain whose wheels stay together is printed with its machine.

Every joint is checked in numbers over its whole range, on the files as they were written: the sheet shows the smallest room
on its way, and how much is left when the printer makes its gaps 0.15 mm tighter. A joint that would touch then gets an orange
line with what to change. A gap under 0.15 mm is too small to put anything together by hand. The list also names where a
joint, or what sits on it, runs into another part of the machine. What is **not** in the print: joints that follow another joint and motors are off until you tick them; cylinders,
hoses and cables between two parts that move against each other are left out, because a print cannot make them follow. That
goes for a cable that runs through a moving guide as well. One that is drawn as a sub-assembly, such as a tube with its
cap and gland, is left out with all its parts. The window names each of them before you press Make, and so do the list and
the sheet afterwards. A joint whose parts are all
hidden is not in the print and not on the sheet.

<a id="print-pieces"></a>
#### Pieces, thin parts and what falls away

- **Pieces**: **By colour group** (each piece one colour), **By sub-assembly**, **As few as possible** (one per moving part,
  cut only where it is bigger than the printer – cuts get pins and holes) or **All in one**. Pieces of one moving part are
  glued; each has a shallow pocket in the piece it goes onto. Pieces under 8 mm are printed in one with their neighbour. With more
  than 120 pieces that limit goes up by itself.
- **A piece that touches nothing** gets a small bridge to its neighbour when that is within 2.5 mm. Farther away it is named
  under "Look at this": glue a pin or a wire to it, or hide the part and make the model again.
- **Thin parts are made thicker**: with a 0.4 mm nozzle nothing thinner than 0.8 mm prints well, so a railing or a deck
  plate becomes 0.8 mm. Small holes close, open or inside-out faces are mended, surfaces without thickness get one.
- **On the bed** pieces lie **13 mm** apart and as far from the edge, so the skirt and the supports your slicer adds do not
  run into each other; with a wide brim type more under **More > Room between pieces**. A piece that would hardly touch the bed
  is laid on a broader side, or the sheet says: print it with a brim. Long undersides and slots that may get supports are
  named with their piece.
- **Two colours at a time** (under **More**): for a printer with two spools. Every colour of the machine is **Light** or
  **Dark** – press the button beside it to change that –, each on beds of its own. Small arms and eyes get beds of their own as
  well, because they are printed solid. The file's name says how: `… plate 2 - light, solid.3mf`.
- **What falls away**: bolts and loose parts under 2 mm on the print and parts nobody sees from outside. Change both under
  **More**.
- Everything that was changed or left out is on the sheet's last page.

<a id="print-base"></a>
#### Base plate and ground

Tick **Base plate** for a plate with the model's name, the scale and your **Logo** (a PNG or JPG), raised or sunk.
**Ground with a trench** makes the plate into ground: uneven on one side when the machine has track sets that tilt, with a
trench where an arm goes below the ground. **Trench at most** keeps the plate low; a boom that goes deeper then stops on
the trench's bottom.

The app works out whether the model stands by itself in every pose of the crane. When it does not, the sheet says how many
grams to put where.

The weights are worked out from the pieces' volume and the **Filling** under **More**; your slicer's number is the
better one. The app was tried with PrusaSlicer; a Bambu printer itself was not tried yet.

