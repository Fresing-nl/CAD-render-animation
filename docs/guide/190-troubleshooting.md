<a id="troubleshooting"></a>
## Troubleshooting

<a id="graphics-card"></a>
### Graphics card

Fresing Render always uses the **graphics card** – NVIDIA, AMD Radeon RX / Pro or Intel Arc – and not the small
graphics built into the processor, for the window (the 3D view, Live preview) and for renders.

- **Renders (Cycles)** use only the graphics card when the PC also has built-in graphics. An AMD processor's built-in
  Radeon and an AMD card are both "HIP" devices, and before this the app used both: the built-in one slowed the card
  down. A PC without a card keeps using what it has.
- **The window**: Windows chooses which GPU draws each program. The installer, **Update now** and the app's start set
  Windows' graphics preference for Fresing Render to **High performance** (Settings > System > Display > Graphics) –
  only where you have not chosen yourself. It counts from the next start of the app.
- **A calm notice** when the window is still drawn by the built-in graphics while the PC has a card ("Fresing Render is
  running on your processor's built-in graphics. Your PC has a faster graphics card: …"), or when the 3D view is
  clearly slow (several frames over 2 seconds): **Use the graphics card** sets the preference (start the app again
  afterwards), **Show me how** lists the steps below, **Cancel** = not now (asked again at the next start), tick
  **Don't ask again** to stop it for good – until a graphics card is added or changed. It shows at most once per start,
  never at a start that shows the welcome or What's new, and never in the background, the self-test or the PC check.
- **Fresing > Settings > General > Graphics** shows which GPU draws the window and which renders, Windows' preference
  for the app, and **Render on**: Automatic (the graphics card), one device, or the processor.

**Show me how** – when the window is still on built-in graphics:

1. **Monitor cable**: plug the monitor into the **graphics card** (the ports low on the back of the PC, in a horizontal
   row), not into the motherboard's video port next to the USB ports. Windows draws everything on the GPU the monitor
   is plugged into. The app tells you when it sees a monitor on the built-in graphics only.
2. Close Fresing Render. Windows 11: **Settings > System > Display > Graphics** (Windows 10: **Graphics settings**).
   Find Fresing Render, or **Add desktop app** / **Browse** and choose `Fresing Render.exe` in the app's Blender folder
   (`%LOCALAPPDATA%\FresingRender\blender-…\`). Click it > **Options** (Windows 11: the GPU preference list) >
   **High performance** > **Save**.
3. NVIDIA card: NVIDIA Control Panel > Manage 3D settings > Program Settings > Add > the same program > Preferred
   graphics processor: **High-performance NVIDIA processor** > Apply.
4. AMD card: AMD Software needs no change for this on a desktop PC; keep its driver up to date.
5. Start the app again and look at **Settings > General > Graphics**.

The self-test line "Graphics card used" and the PC check line `pc.gpu` say which GPU drew the window at the app's last
start and which renders; the PC check's report names both at its top.

<a id="newer-project"></a>
### Projects from a newer version

A project saved by a newer Fresing Render than the one on this PC opens to look at only, with the message "Made by
version 0.2.X, newer than this one (0.2.Y). Saving is off – Save As too – so nothing in it is lost. Update now to work
on it." **Save** and **Save As…** are refused – a copy would only be a look-only copy too –, with a small window
"Made by version 0.2.X – Update now" and an **Update now** button (it looks for the new version and offers to install
it). No automatic backup is made and the render queue and model update wait. Should the file be written over anyway
(Blender's own "Save changes?" when closing), the file as the newer version saved it is kept next to it first, as
"<name> (Fresing Render 0.2.X).blend", and any copy Blender writes keeps the newer mark. Update the app and open the
project again.

<a id="save-in-use"></a>
### Never over a colleague's project

When a colleague has the project open (their PC writes a small file "<name>.blend.inuse" next to it), **Save** – Ctrl+S
or File > Save – does not write over their project. A small window says "In use by anna.berg on WS-07 since 10:12 – not
saved: use Save As… to keep your changes", with a **Save As…** button: your changes go into a project of your own, and
nothing is lost on either side. Blender's own "Save changes?" question when you close the app (its blue **Save**) is
refused the same way: the app stays open so you can press **Save As…**, or **Don't Save**. Blender writes a red line
"Cannot open file … for writing" in the status bar then – that is the refusal, nothing is broken. **Save As…** with the
name of the colleague's project is refused with the same note before anything is written. When the colleague has
closed the project and you save again, the red line is replaced by "Saved".

A project whose "in use" file is old (a colleague's PC crashed or was switched off – no sign of it for 15 minutes) or
was left by your own window that crashed is saved as always.

When a save was cut off earlier (a crash, the network gone), Blender leaves an unfinished file "<name>.blend@" beside
the project. A refused save moves it aside as "<name> (unfinished save 2026-12-29 14-35).blend" and the message names
it: look whether you still need it, else delete it.

<a id="open-read-only"></a>
**Open read-only.** When you open a project a colleague has open, a small window says who and on which PC ("jan on
PC-7 since 10:12 has this project open") with an **Open read-only** button; the same button sits in the red "In use
by …" box of 1 Import and, as a lock, beside the message line at the top of the left panel. Read-only, the message line
says "Read-only – open by jan on PC-7 since 10:12": you can look, turn, render a picture in the view – but **Save**,
automatic backups, the render queue and a model update are off, and Blender's own "Save changes?" cannot write over
their file either, even after they closed it. **Save As…** still makes a project of your own to work on (then it is
yours, and read-only ends: the red strip and the "Read-only" line go at once). Opening another project ends it too.

<a id="self-test"></a>
### The self-test

**Fresing > Tools and checks > Run the self-test** (or **Self test** in the app's Tools folder) runs for a few minutes in
a window of its own and writes "Fresing Render self-test.txt" on the Desktop. Each line checks one thing: the STEP reader,
importing on all cores, CAD material names, the app start, the graphics card, a test import, a render
on the graphics card and one on the processor, joints and animation, the video encoder, the render
queue, the time test and the update check. A line with `[FAIL]` says what went wrong: send the file
along when you ask for help.

<a id="pc-check"></a>
### The PC check (after every update)

The PC check tests every main function of the installed version on your PC, with small test models
that come with the app (never your own files, unless you ask): import and sorting, painted faces, rule
sets, joints, couplings and motors, poses, model update, saving, surroundings, light looks, camera views,
blur, turntable, milling, pictures on the graphics card and on the processor, EEVEE, a video through the
render queue, the time test and the update check. It runs in the background; you can keep working.

**Start it**
1. In the app: **Fresing > Tools and checks > PC check…** (or **Help > Fresing Render PC check…**), pick **Quick**
   (about 3 minutes: import, a joint, a picture on the graphics card, a short EEVEE video) or **Full** (about 15
   minutes: everything), then **OK**. Or double-click **PC check (quick)** / **PC check (full)** in the app's Tools
   folder (**Fresing > Tools and checks > Open the app folder**).
2. A black window shows the steps as they run. Leave it open; it closes by itself.
3. At the end "Fresing Render PC check.html" opens in your web browser (it is on the Desktop too).

**Heavy: a real load test (10 to 20 minutes).** **PC check (heavy)** in the app's Tools folder, or
**Fresing > Tools and checks > PC check…** and pick **Heavy**, makes an invented machine of about
3,000 parts (it is deleted afterwards), imports it on all cores, works with it (structure list, search,
Show only, explode, save and open), renders Cycles pictures at HD and 4K, EEVEE per frame at HD and 4K,
and a real 10 second animation (250 frames, EEVEE, 1920 × 1080) plus a 3 second Cycles clip through the
render queue, then the machine in the CNC hall and on the open sea (Detailed), a long milling cut with
chips (more than 100 frames), and the playback speed of the joints and couplings. With your own STEP file
(see below) Heavy also renders it at 4K and as a 3 second EEVEE video. The first seven steps took 12 minutes
on a 24-core PC with an RTX 3090 (measured); the three new ones should add a few minutes. It uses the whole PC and the graphics card for that time, so start it when you do not need
the PC. The report page updates itself while it runs and shows which step is busy, for how long and how
long it should take. In the report the pictures are large, with their size and quality under them, the
videos come as a contact sheet (eight frames across the video) and the last frame. Under each step it
says what the step shows and what it does not show. Heavy has its own history: its times are compared
with your last Heavy run. In its text block you also find the peak memory. The step **Big machine: where the import
time goes** imports the machine once more and times each stage: the reader's parse, transfer, meshing (with how many
helper programs, the biggest part and all parts' meshing added up) and cache, then the app's meshes, objects, sorting,
structure, bounds, surroundings and the first picture of the Solid view. It also says which stages run on one core:
paste its numbers to the lead – they decide whether the reader is split over more cores. The step **Welded frame: how
fast the welds are found** makes an invented welded frame (100 cells, 300 welds as solid beads in the file, 301 parts;
deleted afterwards), imports it and then reads a second revision in with **Model update** (every tenth cell's fin
taller). It says how long finding and making the welds took at the import and at the update, how many helper programs
worked on it, and that all 300 welds were kept – on the 4-core test machine about 5 s at the import and 8 s at the update,
so your PC with more cores should be faster.

**To stop a Heavy check** that takes too long: in the app **Help > Cancel Fresing Render PC check**
(shown only while a check runs), or press **Ctrl+C** in the black window. A picture that is being
rendered is finished first. The report then opens with the steps that were done, marked "Cancelled".

**Turning the view (up to 10 minutes)** checks which lines and marks slow the plain view down.
1. Close other busy programs. Leave your usual screen size and text size in place.
2. Open **Help > Fresing Render PC check…** and choose **Turning the view (up to 10 minutes)**.
3. Click **Start**. Leave the two test windows alone. Each turns a made-up machine, first whole and then with half its parts hidden.
4. In the report, look at the view sizes and **ms saved**. A larger positive number means that change helped more.
   A switch marked **on** was already off. A difference smaller than the gap between the two unchanged turns may be noise.
5. Choose **For the lead chat > Copy** and paste the text into the lead chat. Nothing is sent automatically.

**Stress** gives more detail on three waits. For a large machine, it lists the time spent
preparing its feet separately from the time to take hold. In your project, select the whole
machine and pause before dragging it. Moving a part or changing the ground can mean a fresh calculation.
The sea test counts parts that share wet paint even when they stand still. The first Live picture
in this check is a Draft still. Setup comes before the clock starts. The clock includes drawing,
saving the file and finishing. The time until a picture appears on your screen can differ.

**Stress: where the app slows down on a very big model (10 to 20 minutes).** Not for every update: run it
when a version changes import, the side panel, joints or saving, or when you want to know how far your PC
goes. It makes a made-up offshore substation topside of about 11,000 parts (2,000 unique, 44 % bolts, nuts and
washers, long cables, a crane, a davit and doors with joints; deleted afterwards) and times every heavy action
on it: making it, import at Draft and at Normal, sorting, the Structure list and search, select all and the
hover highlight, the Solid view as F12 renders, turning the 3D view (how many pictures a second while you turn the
model with the mouse), the Live preview's first picture, the joints and
Build, dragging a joint, what a clicked joint moves, the clash check, save and open, a backup, Undo, Render image at 4K, the web 3D model
and a model update where about 1 % of the parts changed.
1. Close other programs; the check uses the whole PC and the graphics card.
2. In the app: **Fresing > Tools and checks > PC check…**, pick **Stress (10 to 20 minutes)**, then **Start**. Or
   double-click **PC check (stress)** in the app's Tools folder (**Fresing > Tools and checks > Open the app
   folder**). The black window says first how long it will take.
3. Leave the PC alone until "Fresing Render PC check.html" opens in your web browser. Next to it on the Desktop is
   **Fresing Render stress table.csv** (it opens in Excel). After the import, a second Fresing Render window opens with
   the made-up model, turns its 3D view round by itself for a few seconds and closes again: that is the step
   **Stress model: turning the 3D view** – leave it alone and do not move the mouse over it.
4. Copy the text block at the bottom of the report (**For the lead chat > Copy**) into the lead chat: the table is
   in it too.

**Reading the stress table.** One row per action: **mark** (*pass*, *slow* or *failed*), **seconds**, the
**limit** (a step that takes longer is *slow*), **peak memory MB** (the most memory the app itself used during that
step), **with helpers MB** (the most the app and its helper programs used together – the STEP reader and its meshing
helpers, the weld helpers; the two peaks need not come at the same moment, so it is the peak of the sum; a page that two
programs share is counted twice; empty when no helper program ran), **previous s** and **change** (your last Stress run
on this PC) and
**slower than before** = "yes" when a step took more than 15 % longer than last time. **numbers** holds the
step's own measurements (for example triangles, frames, file size, and for a step with helper programs how much of the
memory peak was theirs and how many ran at once). In **Stress model: save and open**, compare **memory before switch**
with **memory on small project**. The app saves the big project, opens an empty one for the second reading, then
reopens the big one. Memory still in use may be reused later. The first Stress run has nothing to compare
with yet. A *slow* or *failed* step is where the app needs work; the lead turns it into a task.
**Turning the 3D view** is the one step judged by speed instead of time: *slow* below about 15 pictures a second
(**turning** in its numbers; **renderer** names the graphics card that drew them). The **Solid view** step times F12
renders (**F12 pictures/s**), which are much slower than turning the view – do not read it as the view's speed.

**Stress on a whole ship (by hand, about 1 to 1.5 hours, needs 32 GB).** Stress can run on a made-up 130 m work vessel
of about 100,000 parts instead of the topside: in Windows search type **environment variables**, open **Edit
environment variables for your account**, click **New…**, name **FRESING_PCCHECK_STRESS_MODEL**, value **ship-100k**
(or **ship-25k** for a quicker look, about 25,000 parts), **OK**, **OK** – then double-click **PC check (stress)** in the
app's Tools folder. The ship is made once (a few minutes) and kept for the next run; its runs are compared only with
earlier ship runs, and a PC with too little free memory gets one line saying so instead of running out. Delete the
variable again afterwards (same window, **Delete**) to get the normal Stress check back.

**With your own model (optional).** Drag a STEP file onto **PC check (quick)** in the app's Tools folder,
or in **Fresing > Tools and checks > PC check…** tick **Also test my own STEP file** and pick it (the
model of the open project is filled in already). The check then also measures your model: import time,
parts, unique parts, triangles, the share sorted by the rules, a picture on the graphics card and the
time per frame for **Preview** and **Fast preview (EEVEE)** at HD.

**What the report shows**
- On top: all OK, or how many functions failed, and how many there are to look at.
- **New in this version**: the functions that came since your last PC check.
- **Look at these**: what failed (with the reason), what got more than 25 % slower than in your last
  runs, and pictures that look different from last time or are black or empty.
- **Every function**: OK / FAILED / skipped, the time, the time last time and the change.
- **Pictures**: small pictures of the test renders, to see at a glance that they look right.
- The times are compared with the last runs **on this PC** (they are kept with the app's settings), so
  the first run has nothing to compare with yet.
- **A PC without a graphics card** (only the processor's built-in graphics, as in many office laptops): Cycles cannot
  render on built-in graphics, so the graphics-card steps say **"skipped: built-in graphics only"** and the top of the
  report says that renders use the processor here. That is not an error – renders are only slower. A PC that **has** a
  graphics card the app cannot find still shows FAILED, with the driver to update for that card's maker.

**What to send back.** At the bottom, under **For the lead chat**, click **Copy** and paste the text
into the lead chat. It holds numbers only: version, processor, graphics card and driver, every line with
its result and time. No file names, part names or pictures of your model; the report itself stays on
your PC.

<a id="update-window"></a>
### The update window

From the moment you press **Update now** until the new version is open, a small window **Fresing Render update**
says where the update is – it stays on the screen while the app itself is closed. It has Fresing's look: a dark
window with the Fr mark, a green bar and a **Close** button.

1. **Downloading Fresing Render 0.2.… – 34 of 120 MB**, with a bar – the same number as the side panel's box, and the
   same sentence: "Then Fresing Render saves your project, closes and opens again with the new version."
2. **Saving your project …** (when you chose to save), then **Fresing Render closes to install …**.
3. **Installing … (20 s)** – usually about a minute. Do not start Fresing Render meanwhile.
4. **Starting Fresing Render … again**, then **Fresing Render … is open again** – the window closes by itself a
   few seconds after the app is open (also when you started the app yourself).

- **Close** hides the window; the update goes on all the same.
- **When something fails** the window says what failed and that the old version still works (it opens again by
  itself, or "Nothing was changed" when the update stopped before the install). It stays until you close it. The
  Fresing tab of the app that opens says the same, with **Show the update log**.
- If another Fresing Render is still open (a second window, a queued render, the PC check), the window says it waits for
  it to close.
- On Windows only. On Linux the left panel's download bar and the message after the restart are all there is.

<a id="allow-online"></a>
### Allow online access

The app checks for updates and fetches libraries (Poly Haven, libraries by address, a newer assets pack) only with
Blender's own **Allow Online Access** on. The installer switches it on. When it is off, **Fresing > Settings… > Updates**
and **Settings… > Assets** say "Online access is off" with a button:

- **Allow online access** switches Blender's setting on and keeps it for the next start (it saves Blender's
  preferences). The app then checks for updates and for a newer assets pack at once.
- **On a company PC** whose set-up file switches online sources off ([assets in a set-up file](#setup-assets)) there is
  no button: the line says the online access stays off and which set-up decides – ask whoever gave you that set-up.
- A Blender started with `--offline-mode` stays off line until it is started normally; the line says so.
- To switch it off again: **Fresing > Show all of Blender**, then **Edit > Preferences > System > Network > Allow Online
  Access**.

<a id="updates-not-arriving"></a>
### Updates do not arrive

- The self-test line "Update check" says whether this PC reaches the update address (GitHub) and which
  version is the newest there.
- "Could not reach the update server": the PC has no internet, or a firewall blocks github.com or its
  download servers. Ask IT to allow them, or run the newest installer by hand.
- "The update did not work" after a restart: the app is still the old version and works as before.
  **Show the update log** opens the log of every step; send it along when you ask for help. Then try
  **Update now** again, or run the newest installer.

<a id="renders-folder"></a>
### Where are my renders?

<a id="for-the-customer"></a>
- **Finished** pictures, videos and 3D pages of a saved project go to a folder **"*project* – for the customer"**
  next to the project file – that folder holds only what you send. Every Make says where: "Saved to Crane – for
  the customer: crane_Front_1920x1080.png", with **Show in folder** beside it.
- **Working files** stay in the folder **Renders** next to the project file: **Draft** pictures and videos, a
  From – to piece of a video, Time tests (`Renders\_time_tests`), quick looks, the single frames of a video and
  the 3D page's `.glb`.
- Not saved yet: everything goes to Pictures\Fresing Render, and the Web 3D panel says why (save the project to
  get the customer folder). To choose another location, open **5 Scene & Render > Image size & render > Files & graphics card** and
  pick **Save to**. If **Own folder** has a path, that folder takes priority. See [Exports](#export-places).
- Videos: an MP4 file (finished: in the customer folder) and a folder with the single frames (in Renders).
- A picture was rendered but you cannot find it: the picture's window says where it went, or why it was not saved
  ([Save picture…](#save-picture)). For help, choose **Help > Last picture for support…**. Check the time and
  the message, then click **Copy** and paste those two lines into your request. The app leaves out names and paths.
  Keep the full `fresing_pictures.log` private. It can name other customers. Check any attachments before sending.
- Quickest: **Show in folder** under Render image, on a finished job in the queue, or in the Web 3D panel.

<a id="whole-model"></a>
### Show the whole model

The button with the four corners at the right end of the 3D view's header (beside Blender's zoom buttons) frames
**the model** – every part shown – and leaves the surroundings out: the hall, the sea, the seabed, the quay and the
props for scale do not count. The same goes for a new camera's **Whole model** framing, the hero shots and Fit:
the workshop's walls and doors and a House Planner house are surroundings (a workshop crane stays in), so the camera frames the machine. Two quicker ways do the same:

- **Double-click the middle mouse button** (the wheel) anywhere in the 3D view – in every workspace.
- Press <kbd>Home</kbd> with the mouse over the 3D view. In **Full access** <kbd>Home</kbd> stays Blender's own
  **View > Frame All**, which frames everything, the sea too (outside Full access the View menu's entry is **Show the whole model**).

Lost the model after zooming far into a part or far away? One double-click brings it back. The view's near and far
limits are set to fit the model too, so a big model is not cut off at the back and a small part is not cut open at
the front when you then zoom in.

<a id="view-pointer"></a>
### Zoom and turn where the pointer is

- **The mouse wheel zooms into what the pointer is on** and keeps going: it does not stop in front of the part, and
  close to a surface it moves on in small steps – also into an opening or past a surface.
- **Dragging with the middle mouse button turns the view about the point under the pointer** when you start the drag:
  the part you look at stays where it is on the screen. Start the drag on empty space and the view turns about the
  last point.
- <kbd>Shift</kbd> + middle mouse drag moves the view sideways; the part under the pointer follows the mouse exactly.
  <kbd>Ctrl</kbd> + middle mouse drag zooms smoothly at the pointer.
- **A wheel tick over something far away never hides what is close.** Zooming over a far part (a turbine, the quay)
  keeps the parts near you drawn; close up, the view lets you come as near to a part as you like. While an animation
  plays, the wheel zooms about the last point on a very big model (the point under the pointer is found again once
  it stops).
- Your turn settings stay Blender's own (**Preferences > Navigation**: Turntable or Trackball and its speed).
- **Two switches** in Fresing > Settings… > General > **View**: **Zoom where the mouse points** (Blender's own setting,
  on from the first start) and **Turn and zoom around the point under the pointer** (on; off = Blender's own way,
  around the middle of the view). <kbd>Home</kbd> and the double-click with the middle mouse button are no switches:
  they always show the whole model.
- Looking through a camera, nothing of this changes: the wheel zooms the camera's frame and a drag leaves the camera
  as in Blender.
- On a big model (tens of thousands of parts) the first zoom after a change (a part hidden, a joint moved) zooms the
  way Blender does; once the view has stood still for a moment, it goes to the pointer again.
- **The view is empty or the wheel does nothing?** One wheel tick, a middle-mouse drag or <kbd>Home</kbd> puts a lost
  view right by itself: the line at the bottom says **The view was lost: …** and the view shows the model again (with
  no model: the workshop or the terrain you made). Zooming far out from very close to a wall used to leave the view
  blank with an error at every tick.

<a id="panel-gone"></a>
### The side panel or the Fresing tab is gone

- Click the small **Fresing** button at the right end of the 3D view's header (the bar above the view). It
  shows only while the side panel is hidden or another tab is open, and brings back the side panel on the
  **Fresing** tab.
- Or move the mouse over the view and press <kbd>N</kbd>, or choose **View > Sidebar** in the 3D view header.
  If another tab is showing, click **Fresing** on the right edge.
- A different tab at the top of the window (Modeling, Sculpting …)? Click **Layout**. A view made full
  screen with <kbd>Ctrl</kbd>+<kbd>Space</kbd>: press it again; the Fresing button works there too.
- The app puts the Fresing tab right by itself every time a project opens (your own, the Learning hub,
  the demo), and folds Blender's toolbar. Your own view of the model stays as you saved it.
- **Live preview** stays on or off as you last chose it while you go through the Learning hub and the demo.
  A project of your own opens as you saved it.
- Still missing? Run Install.bat again (it repairs the installation; projects and renders are not
  touched).

<a id="plain-blender"></a>
### Fresing Render opened as plain Blender (a cube)

Blender's own crash box ("Blender has stopped working") has a **Restart** button. It starts Blender again without the
app's layout: Blender's start screen, a cube, Blender's logo – the Fresing panels are there, the layout is not.
- Right after a crash you need to do nothing: Fresing Render closes that window and opens again by itself, with your
  project. If there is a newer backup, it asks about it there, as always.
- It does this once per crash. If the app stops again within two minutes, or the crash was more than ten minutes ago,
  the plain window stays.
- The left panel then says **Started without the Fresing Render layout**. Click **Open Fresing Render**: the app closes
  and opens again as usual, with the project that was open (unsaved changes: it asks first – save them or not).
- **New project** (File > New) in such a start already opens the Fresing start, not the cube.
- **Close** in the crash box and the **Fresing Render** shortcut work as well. Send the
  crash log (**View Crash Log**, or `%TEMP%\blender.crash.txt`) along when you report it.

<a id="import-problems"></a>
### Import problems

- The model lies on its back: import again with Up axis **Y up**.
- Round edges look coarse: Detail **Fine**.
- Everything grey and unsorted: the STEP file is probably AP203; export with AP214 (see Tips).
- **"Could not be read from the file: …"** after an import: the shape of those parts could not be worked out; the rest is
  imported. **Import again** in Imported models reads only those parts once more. Still not? Export the part again from
  your CAD program.
- After a **model update**, "1 part could not be read from the new file, the old one stays: BOOM": the part you had is
  still there, with its work, and the report does not count it as kept. **Update to new revision…** with the same file
  tries once more.

- The part was **renamed** in the new file as well: then the old one is gone (the report names both). **Ctrl+Z** takes the
  update back.

<a id="render-problems"></a>
### Render problems

- Slow: is **Graphics card** on (Image size & render > Files & graphics card)? The self-test line
  "Graphics card" should name your graphics card, and **Settings > General > Graphics** should say the window is drawn
  by it ([Graphics card](#graphics-card)). Lower the Quality or Size, or Clean-up parts nobody
  sees.
- "Add a camera first": click a view under **Camera** in 5 Scene & Render.
- Too dark or too light: **Exposure** and **Brightness** in 5 Scene & Render, or another **Light look**.
- **Live preview is black, but Render image works** – most often after the PC woke from sleep with the app
  still open: the graphics driver lost its link with the live view. Close the app and start it again
  (your automatic backups keep your work); Live preview then works again.
- If a job failed, select it in **7 Render queue** for its message. Click **Open log (time per frame, errors)**
  to see where it stopped.
