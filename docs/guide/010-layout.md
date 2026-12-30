<a id="layout"></a>
## How the app is laid out

<img class="wide" src="img/app_after_import.png" alt="The Fresing Render window after an import">

- The big area in the middle is the **view**: your model in 3D.
- On its right edge is the **side panel** with the **Fresing** tab: the steps of the work. Hidden? Click the
  **Fresing** button in the view's header, or move the mouse over the view and press <kbd>N</kbd>.
- On its left edge is the **left panel** ([below](#left-panel)): Live preview, Build & play, your Workspace, the
  Learning hub, Favourites and What's next.
- The other areas (the lists top right, the timeline at the bottom) are Blender's own. You rarely need
  them.

<img class="panel" src="img/sidebar_sections.png" alt="The top of the Fresing tab and the eight sections, folded">

The side panel has eight sections, **1 Import** to **7 Render queue** in the order you work, and **8 Lifting
plan** for lifting plans ([below](#lifting)). Above them are only **Make**, the section tabs and (for a CNC
mill or a mechanism) **Set-up window…** – so the first step is always at the top.

Every section works the same way:

- Work from top to bottom: what you choose comes before the button that uses it.
- Each section has **one blue button**: the one thing the section is for (**Import STEP…**, **Sort parts
  into groups**, **Render image**, **Start queue**). **Live preview** and **Build & play** are on the left panel
  (top left), once. The main button of a sub-panel is big and grey.
- The steps of a panel stand apart, with a little space between them. A grey text is a hint; a red text
  is a problem.
- A numbered how-to is in a fold **How it works**. It is open the first time and folds away by itself
  once the project has the thing (a cut, a cylinder, a cable). Click it to read it again.
- Click an item in a list; its details appear right under the list. Double-click a name to rename it.
- Rarely used settings are in folds that start closed (for example **More**).
- Rest the mouse on a button or setting to see what it does.
- <kbd>Ctrl</kbd>+<kbd>Z</kbd> undoes almost everything, <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>Z</kbd>
  redoes it.

<a id="side-look"></a>
**How the side panel looks.** The eight steps are the lighter bars with a green edge on the left. Under an open
step its functions are darker rows, set in a little, each with a green **›**. Click a function's row to open it: it
sits in a frame with a green line down its left and a green **⌄**, and **the function that was open before folds**, so
only one function of a step is open at a time. A fold inside a function (**How it works**, **Set-up**, **More**) has a
green arrow too; while it is open a dashed line runs down its left edge and stops where the fold ends. A whole row is
one button: click its arrow, its icon, its name or the empty space after the name.

- Several functions open at once: <kbd>Ctrl</kbd>+click keeps only the one you click open ([below](#sections)); to
  keep every function you open, untick **Fresing > Settings… > Side panel > One function open at a time**.
- **Lines and shaded rows** (same place, ticked) draws the bars, rows and lines over the panel. Untick it on a slow
  PC: the steps are then plain boxes and an open function a frame, with the same green arrows. The app does the same
  by itself if the drawing ever fails (one line in the System Console says why) – the panel keeps working.
- The left panel stays quiet: only its arrows are green. The colours follow your app colour (Fresing > Settings… >
  Look) and the shades follow the Blender theme in use.

The same word always means the same thing: **Remove** takes something out of the project, **Clear**
empties a list or a result, **Delete** deletes a file in the library, **Show in folder** opens the folder
in Explorer, **Add** makes a new thing, **Use as** takes the part you clicked, **Back to …** says where
you go back to.

**Finding things in this guide.** The box at the top of the contents (left) searches the whole guide: press
<kbd>Ctrl</kbd>+<kbd>K</kbd> or <kbd>/</kbd> anywhere on the page, or click it, and type a word or two – a button's
name, a part of the machine, or your own word ("arrow" finds **Labels**, "STL" finds **Export mesh**). You can also
type a sentence: "put our logo on the machine", "where did my video go" – small words (put, our, the, did …) are left
out, "flying" counts as "fly", "moved" as "move", and a word nearly every section holds ("machine", "part") need not
be in it. Every other word you type must be in the section; the start of a word is enough ("cyl" finds
**Cylinders**). One letter alone finds nothing. Only when that finds little
does it also try words one letter off (two letters swapped in "turntable" still find **Turntable video**, with a line
"close to: turntable").
<kbd>↑</kbd> <kbd>↓</kbd> choose, <kbd>Enter</kbd> opens the section, <kbd>Esc</kbd> closes the list. The contents
show the chapters folded: the chapter you are reading opens by itself and your section is marked. Printed (or saved
as a PDF) the guide has the full contents, without the box.

<a id="left-panel"></a>
### The left panel

<img class="panel" src="img/left_panel.png" alt="The left panel: Live preview and Build & play, Workspace, Learning hub, Favourites, What's next">

Everything that is not a step of the work sits on the left of the view, top to bottom:

- **Live preview** and **Build & play** – always there, outside every fold. Live preview shows the real render in
  the view ("Live preview: on" while it is on); Build & play builds the selected animation and plays it (greyed until
  there is an animation: make one in 6 Animation). They are only here: 5 Scene & Render and 6 Animation do not
  repeat them. Under them a **message row** of two lines always stands (so nothing below it moves): it shows
  "In use by …" while a colleague has this project open, the note of a project from a newer app, and the last message
  of this session – a longer text ends in "…" and is whole in the tooltip of the ⓘ beside it. In the Client view,
  after a lead motion has set the Build aside, the Play button reads **Back to start**.
- **Update available** – only after an update is found ([Updates](#updates)).
- **Workspace** – which functions this project shows ([below](#workspaces)).
- **Learning hub** – View, Show me or Build it yourself in one click ([Learning hub](#learning-hub)); in a sample
  project also its stops, and the Lesson while a lesson runs.
- **Favourites** – your most used buttons ([below](#favourites)).
- **What's next** – what to do next in this project ([below](#whats-next)).

**Fold it away:** the small **◀** at the right of the top row folds the left panel to a narrow strip with three icons:
**▶** (opens it again), Live preview and Build & play – so they stay one click away. The app remembers it for every
project. Drag the panel's edge to make it wider or narrower; projects open with it as wide as you left it.

**Fold a part of it:** Workspace, Learning hub, its stops, Lesson, Favourites and What's next each have a small arrow
in their title row. Folded, only the title row shows (Favourites then says **1 question** when it has a question for
you). The app remembers each one for you: closed and opened again, in another project and after an update, they are
as you left them.

In **Full access** (Fresing > Show all of Blender) Blender's own tool buttons come back at the top of the left panel,
the Fresing parts stay under them. Hidden left panel (Blender's View > Toolbar or <kbd>T</kbd>)? The **Fresing**
button in the view's header brings both panels back.

<a id="sections"></a>
### Sections: folded at the start, tabs, Ctrl+click

<img class="panel" src="img/panel_top_tabs.png" alt="The section tabs All, 1 to 8">

- **Every time the app starts or a project opens, sections 1 to 8 are folded.** Each title row still
  shows the section's state on the right: the model, the number of parts, unsorted parts (in red),
  joints, the surroundings, the animations, the queue. So does every sub-panel ("2 cuts", "3 decals",
  "1920 × 1080").
- **Click a title** to open or fold it.
- **<kbd>Ctrl</kbd>+click a title**: only that one stays open, the others on its level fold. The quick
  way to a calm panel.
- **The tabs All · 1 … 8** under Make show one section at a time, opened. **All** brings them
  all back.
- Want the sections as you left them instead? **Fresing > Settings… > Side panel > Keep sections as I left
  them**. There too: **Keep How it works open**.

<a id="workspaces"></a>
### Workspaces: only the functions your work needs

<img class="panel" src="img/panel_top_workspace.png" alt="The Workspace row with the list of workspaces">

A crane project never needs milling; a mill demo never needs the sea. The **Workspace** row at the top of
the Fresing tab picks what the side panel shows:

| Workspace | Shows | Hides |
| --- | --- | --- |
| **Essentials** | what a first good picture and a simple motion need: import, sort into groups and materials, surroundings and light, camera views, a joint and a pose, Build & play, render a picture or a turntable, saved scenes (**new projects start here** until you choose another) | everything else |
| **All functions** | everything | – |
| **CNC & machining** | CNC machine, tools, tool changes, milling, way covers, clash check | sea, vessel, cables and drums, weather, exploded views |
| **Offshore & cable laying** | sea and seabed, vessel motion, cables, drums and carousels, weather | CNC machine, milling, way covers |
| **Product design & R&D** | looks, exploded views, assembly sequence, slice, turntable, web 3D model | CNC, milling, cables, sea, weather |
| **Client view** | surroundings, camera views, saved scenes, turntable, render, queue | everything else – and the project is locked (below) |
| **Education & training** | every kind of motion, animation, camera | web 3D model |
| **Lifting plans** | 8 Lifting plan, import, structure, looks, scene, animation, 3D page (in Make and in 5), render queue | CNC, milling, cables, sea, joints by hand |
| **Sales** | saved scenes, looks and paint schemes, logos, surroundings and weather, pictures, turntable, product video, video finishing, 3D page, render queue; **moving the joints** (sliders, poses, back to CAD) to show the machine working | import, structure, adding and setting up joints (the project is **not** locked: unlike the Client view you can still move joints and change looks, scenes and outputs) |
| **Quick render** | import a STEP, sort into groups and looks, surroundings, light, camera, one picture or a turntable | everything else |
| **Animator** | joints, cylinders, mechanisms, poses, animation steps, cameras and camera paths, light, saved scenes, weather and time (with its presets and the change at the playhead), turntable, Render this view, Save start scene, the weather extras (night lights, lightning, mist, hail, heat), the Vessel at work step, labels, video finishing, clash check, render queue and every paint scheme, the 3D page and its Film (the same tools as Video producer) | CNC, milling, cables, sea |
| **Reviewer** | saved scenes, slice, X-ray, poses and exploded views, labels, visibility sets, Build & play, clash check | import, joints, looks, outputs |
| **Welding** | import, structure, the parts' looks, Welds, surroundings, light, camera, picture, Render this view | motion, animation, video, queue |
| **Machine builder** | import, structure, place, joints, cylinders, mechanisms, way covers, hoses and drag chains, tracks, Set-up window, clash check, title card and logo; of the looks the materials, sorting rules, rule sets and Adjust a look | the other looks, the rest of video finishing, 3D page |
| **Video producer** | animation steps, camera paths, weather and time (with its presets and the change at the playhead), turntable, Render this view, the joint sliders, Save start scene, labels, picture cards, music, brand kit, watermark, captions, clash check, render queue | import, structure, making joints |
| **Houses** | House from House Planner, surroundings, weather and time, light, camera, picture, turntable, 3D page | machine motion, CNC, cables |
| **Full access** | everything, plus Blender's own tabs, toolbar and menus | – |

<a id="colleague-project"></a>
**A colleague's project opens in your workspace.** A project that someone else saved in another workspace opens in
**your own** workspace (the one you chose for new projects), so a sales person is never greeted by a machine builder's
panels. A small window says whose workspace it was (the name they were signed in to their PC with) and offers **Switch to theirs**; **Close** keeps yours – and **Switch to theirs** stays in the **Workspace** list afterwards. A project from a *newer* Fresing Render shows only the look-only note, not this window, and a copy made with Save As stays look-only too. Tick
**Don't show this again**, or turn the window off in **Fresing Settings > General > Say when a colleague's project opens
in my workspace**. A Client view project stays locked and keeps its own workspace. The right-click menu and **Make**
follow the workspace as well: Sales sees no *Add joint here…*, Make has **Render animation**, and the Client view
has a **Play** button once the animation is built.

<a id="essentials"></a>
**Essentials is the start.** Anyone who has not chosen a workspace yet starts new projects in Essentials. If you used
the app before Essentials came, nothing changes for you: the update writes down **All functions** as your
choice. A project keeps the workspace it was saved in. Essentials has no title card, logo or clash check: a
grey line in **6 Animation** says they are in **Animator**, and **Switch to Animator** takes you there.

<a id="task-workspaces"></a>
**Sales, Quick render, Animator and Reviewer** (and the four below) are made for one job each and show only that job's functions – hover
over a name in the list to read what it is for. Need one more function? Tick its family under **Functions in this
project**, or pick another workspace.

<a id="more-workspaces"></a>
**Welding, Machine builder, Video producer and Houses** (new in 0.2.242) are four more workspaces for one job, each
with its own icon in the list:

| Workspace | Shows | Does not show |
| --- | --- | --- |
| **Welding** | Import, the structure (to pick the two parts of a weld and hide what is in the way), 3 Looks with **Welds** (placement, types, looks, finish, rust), finishes, rust, paint faces, sorting rules; surroundings, light look, light, camera, background blur, **Render a picture**, **Render this view**, saved scenes | Motion, animation, video, the render queue, CNC, cables |
| **Machine builder** | Import, structure, move and place, copy, clean-up; joints, couplings, poses; cylinders, mechanisms, way covers, hoses and drag chains, tracks; the Set-up window; a first animation (Move joint, Run motor, Build & play), the **Clash check**, the title and end card and **Brand kit & logo** | The other looks (the groups' sorting rules, rule sets and Adjust a look stay), surroundings, the rest of video finishing, render queue, 3D page |
| **Video producer** | Saved scenes, poses, surroundings, light, camera, the weather extras (night lights, lightning, mist, hail, heat); every animation step, the Vessel at work step, the 3D page and its Film, camera paths, fades, trails, assembly sequence, product video, labels, title and captions, picture cards, music, brand kit, watermark, the render queue, the Clash check | Import, structure, adding joints and cylinders |
| **Houses** | **House from House Planner** (also by itself through the Toolbox folder), surroundings, weather and time of day, night, props for scale, light, camera, picture, Render this view, turntable, saved scenes, the 3D page | Machine motion, CNC, cables, video finishing |

The weld symbols and the weld list show in Welding too; 2D drawings come later. Switching to Welding opens 3 Looks at **Welds** at once.

<a id="workspace-stars"></a>
**Favourites on top.** Every workspace in the list has a star. Click the star and that workspace moves to the top of
the list, above a line, in the order you starred them; click it again to take the star away. The workspace for new
projects ("· new projects") is always on top too. The stars are kept for you, also after a restart.

<img class="panel" src="img/workspace_stars.png" alt="The Workspace list: All functions for new projects, Reviewer and Sales starred on top, a line, then the others – each with its icon, Welding, Machine builder, Video producer and Houses among them">

**Hiding never deletes or switches off anything.** What is set up stays in the project and keeps working
in renders, in the queue and after a model update; only the panels go away. Pick another workspace, or
**Show everything**, and it is all back as it was.

Blender's own row of tabs at the top of the window (Layout, Modeling, Sculpting …) is hidden in every
workspace except **Full access**: the word "workspace" means only one thing in the app.

The workspace is saved with the project. A project made before workspaces opens in your default
workspace **with everything it uses shown**. To choose the workspace new projects start in: open the
Workspace row (the small arrow) and press **Use for new projects**, or pick it in **Fresing > Settings… > General >
Workspace for new projects**.

<a id="families"></a>
### Functions in this project: families on and off

Open the Workspace row with the small arrow. Under **Functions in this project** every family of
functions has a tick: Motion, Machine motion, CNC machine, Milling, Cables, drums & sea, Animation, Video
finishing, Render queue, Web 3D model, Houses. Click a tick to show or hide that family in this project,
as often as you like. "in use" behind a name means the project has something of that family.

Hiding a family the project uses asks first. The question names what is set up – "This project has a CNC
machine, 3 tools and a G-code step. They stay in the project and keep working in renders; only the panels
are hidden." – with **Hide anyway** and **Cancel**. When something in use is hidden, a red line under
the Workspace row says so, with **Show**.

<a id="own-workspaces"></a>
### Your own workspaces

1. Pick the workspace that is closest and set the ticks the way you want them.
2. Press **Save as my own…**, give it a name ("Offshore cranes", "Mill demos") and press **Save**.

Your workspace is one file in your **Workspaces** folder ([Locations](#locations): your own one first,
`Documents\Fresing Render\Library\Workspaces` from the start). **A colleague gets it by copying that file into
his own Workspaces folder** and pressing **Refresh**. **Show in folder** opens the folder; **Rename…**
and **Delete…** work on your own workspaces only – the built-in ones cannot be changed. A workspace of
your own with the name of a built-in one is used instead of it, and the panel says so. A project keeps
its own copy of the workspace, so it opens the same on a PC that does not have the file.

<a id="client-view"></a>
### Client view: the project locked against changes

For showing a finished project, or handing the PC to someone who should only look and render. In the
**Client view**:

- every button that changes the project is greyed out (its tooltip says why), and the editing panels are
  hidden;
- no part can be clicked, moved or deleted – also not with Blender's own keys (<kbd>G</kbd>,
  <kbd>X</kbd>, <kbd>Delete</kbd>, <kbd>Tab</kbd>);
- Blender's Outliner and Properties editor at the right are hidden, also when you chose to see them
  (**Fresing > Show Blender's editors** is greyed: "Not in the Client view – Full access brings it back"); any other
  Outliner (Blender's list of objects) is replaced, and it stays away: picking it again in an area's
  editor menu, <kbd>Shift</kbd>+<kbd>F9</kbd>, a new window, another of Blender's workspaces
  (<kbd>Ctrl</kbd>+<kbd>Page Up</kbd>) or an area made full-size with <kbd>Ctrl</kbd>+<kbd>Space</kbd> all
  show the Info area instead, within a tenth of a second;
- <kbd>Ctrl</kbd>+<kbd>Z</kbd> never frees a part or the camera, also right after an import, and never takes the project
  out of the Client view (undo of earlier work still happens; only **Fresing > Unlock…** leaves the Client view);
- a **Lead motion** (top bar) can move the machine over a built animation: the animation is set aside while you
  move it, and **Back to start** (the button where Play stood) puts it back; while an animation plays the button
  says **Pause**;
- what you need to know – a project from a newer app (look only), a lead motion that set the animation aside – shows
  under **Live preview** in the left panel, in every workspace;
- <kbd>X</kbd> and <kbd>Delete</kbd> do nothing, also with <kbd>Shift</kbd>, and a part that was selected before you
  switched is no longer selected;
- <kbd>H</kbd> hides the part under the mouse, <kbd>Shift</kbd>+<kbd>H</kbd> shows only it and <kbd>Alt</kbd>+<kbd>H</kbd>
  shows everything again – in the view only, as the right-click menu's Hide, Show only this and Show all: renders and
  the project stay as they are. **Show all** always brings every part back (also one hidden with Blender's own hide in an
  older version, in a project saved that way); Blender's helper objects never show;
- the window stays as the app laid it out: Blender's editor keys (<kbd>Shift</kbd>+<kbd>F1</kbd> … <kbd>F12</kbd> –
  the Python console, Properties, the Text editor, the Dope Sheet …; <kbd>Shift</kbd>+<kbd>F5</kbd>, the 3D view, stays),
  <kbd>T</kbd> (left panel), <kbd>N</kbd> (side panel) and <kbd>Ctrl</kbd>+<kbd>Space</kbd> (one area full size) do
  nothing and give the lock's message (<kbd>T</kbd> and <kbd>N</kbd> do nothing in every workspace but Full access);
- <kbd>Space</kbd> does not play the timeline: **Play** in the left panel does. While a lead motion has set the
  animation aside, Space does **Back to start** and plays it (before, the playhead ran with nothing moving); on a
  running animation it pauses;
- the **File** menu has only **Save** (and **Unlock…**): New, Open, Open Recent, Revert, Save As, Import, Export and
  Quit are not there, and <kbd>Ctrl</kbd>+<kbd>N</kbd>, <kbd>Ctrl</kbd>+<kbd>O</kbd>, <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>O</kbd>
  and <kbd>Ctrl</kbd>+<kbd>Q</kbd> give the lock's message – the customer stays in this project. **Save** (also
  <kbd>Ctrl</kbd>+<kbd>S</kbd>) says "Saved – it opens in the Client view, with this pose": the project keeps the
  Client view and the pose the sliders left;
- **Looks you try here are not saved** (5 Scene & Render > Light look says so): a light look, background or camera
  you change in the Client view shows in the view only. A save writes the project's own look, and **Fresing > Unlock…**
  puts it back on screen;
- the left panel has no **Learning hub** and no lesson, and the Fresing and Help menus' Learning hub, Learn…, test
  tour and demo project are greyed: each would open another project in place of the customer's;
- right-click on a row of the parts tree (2 Structure) offers **Zoom to**, **Hide**, **Show only** and **Show all** for
  the row picked in the tree (in the view only, as in the 3D view). Blender adds its own lines below them (Reset to
  Default Value, Copy Data Path …) – they change nothing in the model;
- nothing can be renamed and Blender's Preferences do not open: <kbd>F2</kbd>, <kbd>Ctrl</kbd>+<kbd>F2</kbd> (Batch
  Rename) and <kbd>Ctrl</kbd>+<kbd>,</kbd> give the lock's message in the status bar, and the **Edit** menu has no Rename
  or Preferences entries (the app's own settings are under **Fresing Settings**).

<a id="client-addons"></a>
**Add-ons that let others in.** An extra add-on can open a way into the app for any program on the PC (Blender Lab's AI
server does, without a password), and the Client view's lock cannot stop it. When such an add-on is on, or anything in the
app listens on a network port, the line under **Live preview** says **Others can reach your project!** with its name (the
**i** button shows the whole sentence), and picking **Client view** is refused. To turn it off: **Fresing > Show all of
Blender**, then **Edit > Preferences > Add-ons**, untick it, and start the app again. The app looks when it starts, when
you open a project and when you pick the Client view. A project that was saved in the Client view still opens locked, with
the warning.

<a id="client-exploded-views"></a>
**Exploded views in the Client view.** The top bar's **Lead motions** lists every [exploded view](#exploded-views) of the
project under its lead motions: one row per view – its name, a slider from **Together** to **Apart** and **▶** (plays it
apart in 3 seconds; at Apart it plays it back together; ▶ again stops it). The slider shows the view as the app does –
a realistic take-apart round by round – one view at a time: moving one puts the view shown before back together. It
only shows: no view, row or setting of the project changes, and a save keeps the parts where the CAD file has them. On
a model of more than 20,000 parts the slider moves outlines first and the parts follow when you let go. The
**Exploded views** window closes when the Client view comes on; opened from a script or still open in another window,
everything in it is greyed and a value typed in is put back. A saved scene (**Use**) or the turntable that shows an
exploded view shows that scene's own view at its %, here too – without making it the window's active view. **Unlock…**
(back to Full access) puts the model back as it stood before the Client view.

Importing, the surroundings, camera views (also **New camera view**), saved scenes (also **Save scene**),
the turntable, **Render image** and the queue (also **Every paint scheme**) still work. A new camera is
locked like the rest. What still gets through on purpose: the settings of a Properties editor you opened yourself
in another area, and Blender's Python console.

<a id="client-unlock"></a>
**Leaving the Client view:** only **Fresing > Unlock…** (the last row of that menu; also at the bottom of the Workspace list and the File menu).
It asks **"Leave the customer view?"**; **Leave it** switches the project back to **the workspace you came from** (this session; the dialog names it –
for a project opened in the Client view, or when that workspace is gone, it is All functions), which undoes the lock
completely. The Workspace list in the Client view shows only workspaces that keep the lock (the Client view and your
own workspaces made from it) – no Full access, no other workspace. Pick **Workspace > Client view** to lock it again.
Without a PIN there is no password: it stops accidents, not people.

<a id="client-pin"></a>
**A PIN on the Client view (optional).** Handing your laptop to a customer? Open the Workspace list and pick
**Client view with a PIN…** (the row under **Client view**; it is not there inside the Client view). Type four digits twice
(shown as dots; the two entries must match, otherwise the window opens again and says so) and press **Lock with this PIN**.
The project is then in the Client view as always, and **Fresing > Unlock…** asks for the PIN in the same window. A wrong PIN says
"That is not the PIN." and the Client view stays; after five wrong tries in a row Unlock… waits 30 seconds and says how long
is left (nothing else is blocked meanwhile). Leaving the Client view takes the PIN away. **Client view** from the list still
locks with one click and no PIN.

What the PIN is: **it keeps a visitor in the Client view – it protects no data.** The PIN lives in the running app only: nothing
is saved in the project or in your settings, and it is kept as a scrambled value, not as the digits. So a forgotten PIN never locks you out of your own work – close
the app and start it again, and there is no PIN. That is also what a visitor can do: closing the window with its **X** and starting
the app again takes him out of the PIN (the project opens again in the Client view, without a PIN), and he can open the
file in another program. Do not use it to hide anything. **Open with the app's layout** is greyed while a PIN is on, because it
starts the app again. The Workspace list, Show everything and "Switch to theirs" never leave the Client view, with or without a PIN.

<a id="ai-apps"></a>
### Work with an AI app on this PC

An AI app such as **Claude Desktop** can help with the project you have open: find parts, explain a check, propose a joint, a
caption or a whole film. It **looks and proposes; you decide**: every change waits on a card until you press **Accept**.

**This is off from the start.** Fresing Render opens no connection until you switch it on, and never for another computer.
The part that adds Fresing Render to Claude Desktop comes in a later version; until then an AI app cannot find the app by itself.

<img class="panel" src="img/settings_ai_apps.png" alt="Fresing Settings, tab General: AI apps with the switch, what the link does now and what AI may see of this project">

1. Set what AI may see of this project first: [the next section](#ai-level). Is it a customer's model? Then it matters.
2. Open Fresing > **Settings** > **General** and go down to **AI apps**.
3. Tick **Let AI apps on this PC use Fresing Render**. The line below says **On: no AI app is connected**, and later the
   name of the app that is.
4. Ask your question in the AI app. A change it proposes opens as a card over the model, and stands under **Review** >
   [Proposed](#review-proposed). Press **Accept** or **Skip**.

- **You are away?** The AI app waits about a minute for your answer. After that it hears that the change still waits. The card
  stays until you decide.
- **You stop the AI app, or close it?** Within that minute its card goes, and nothing changes. After the minute the card stays,
  also when the AI app is closed: press **Skip** if you do not want the change.
- **Fresing Render is busy** (a render, an import, an animation that plays, a try that is open): the AI app hears that and
  changes nothing. It can still read.
- **Two Fresing Render windows are open?** The question goes to the one you used last, and the answer says so. When that one
  cannot be reached, the other one answers and says that too.
- **In the Client view** an AI app can read, and nothing else.
- **You open another project?** The AI app is told once, so it does not mix up the two.
- Untick the box, or close the app, and the connection is gone at once. Cards that wait stay: press
  **Accept** or **Skip**.

**Who can use it?** Only programs that run on this PC under your own Windows user, with a code that changes at every connection.
What an AI app reads goes to the company that makes the AI app, as everything you type there does.

<a id="ai-level"></a>
### What AI may see of a project

Every project says how much of it an AI app may get. The top bar shows it: **AI: none**, **AI: text** or **AI: text + pictures**.

| Level | What an AI app gets |
| --- | --- |
| **No AI** | Nothing. Every question about the project is refused |
| **Text only** | Words and numbers: part names, sizes, joints, settings. No picture |
| **Text and pictures** | Also small pictures of the 3D view, a camera or a film |

A project starts at **Text only**. The app itself refuses anything above the level, whatever the AI app asks.

<img class="panel" src="img/window_ai_level.png" alt="The window AI and this project: Customer's model, the three levels and the date of the answer">

**Is it a customer's model?** Many customers want to say themselves what an AI may see.

1. Click **AI: …** in the top bar.
2. Tick **Customer's model** and press **Set**. The project is at **No AI** now.
3. Ask your customer in writing what an AI may see.
4. When the answer is there, click **AI: …** again, pick the level the customer allows, type the **Date of the answer** (for
   example 30-12-2026) and press **Set**.

- The level and the date are saved in the project, so a colleague who opens it has the same.
- <kbd>Ctrl</kbd>+<kbd>Z</kbd> does not change the level.
- **Bring in something from a customer's project** (a model or a workshop with copy and paste or **Add model from project…**, or
  the project as a prop) and this project becomes a customer's model too, at the lower level of the two.
- **Models of two customers in one project?** The window says so, and one customer's date never counts for the other. While one of
  them has not answered, the project is at **No AI**. To go higher, type the date from which **all** of them allow it.
- **Look at AI: … yourself** after a STEP import, after Blender's own **File > Append**, with a crane, place or workshop you saved
  to your own library, and when you go back to an older backup: these do not say that a model is a customer's.
- Projects from older versions open as before and are not marked as a customer's model.
- In the Client view the level shows, and cannot be changed.

<a id="whats-next"></a>
### The What's next card

In a new project a small card at the bottom of the left panel says what to do next (import, sort the parts into
groups, then the surroundings and **Render image**) with a button that opens that section. It goes away after the
first render; the **×** hides it for this project. With only a house from House Planner in the project it points to
5 Scene & Render > House from House Planner instead (a house keeps House Planner's looks – nothing to sort). The small arrow in its title row folds it to that row – it stays
folded, also in other projects, until you open it again.

<a id="job-cards"></a>
**Job cards.** Once a model is in, the card ends with **Or a ready job:** – three whole jobs for a first day, each in a
small window with one or two questions:

- **A picture in morning light** – *Which light?* (a [brochure preset](#brochure), Morning mist first) and *Now, or
  with the queue?* Make sets the weather, fits a camera to the whole model and renders the picture in the background
  (or leaves it waiting in 7 Render queue).
- **A short turntable video** – *Which light?* (as it is now, or a brochure light). Make does the
  [Short clip for e-mail](#email-clip): the model turns once round in 5 seconds, about 4 MB.
- **Make a part move** – click the part in the view first; the window names it. *Does it turn or slide?* Make, then
  click a hole, a shaft or a face on the model: the part turns about it (or slides along it). Its slider is in
  4 Motion.

<a id="make"></a>
### Make: every picture, video and 3D page in one place

<img class="panel" src="img/panel_top_make.png" alt="Make: one row with the six outputs as icons, Render this view and Parts list (CSV) under it">

**Make**, at the top of the Fresing panel, is one row: the word **Make** and six large icons – **Picture**,
**Product video**, **Turntable**, **3D page** (the web 3D model), **Animation** and **Queue** (rest the mouse on an icon
for its name). Click **Make** for the list with names; click it again for the row. The app keeps your choice. Under
the row are **Render this view** ([below](#render-this-view)) and **Parts list (CSV)…** ([a parts list for
Excel](#parts-list)).

Each icon opens that output's **own window** with its settings and its Make button – the same settings as in
5 Scene & Render, 6 Animation and 7 Render queue: a change in one shows in the other. Drag the window anywhere, also
onto a second screen; it stays open while you work in the main window or another output window, until you close it
(**×** at its top). Pressing the same output again does not open a second one: on Windows it comes to the front, and
it opens where it was last time. The first time, a window opens just left of the side panel, under the top of the 3D
view (over the middle of the view when it does not fit there); each further window opens a little left and lower, so
none hides another. This goes for every window of the app: the set-up, Fresing Settings, Learn…, Restore a backup…, a
function's window and the Set-up window. **Product video**'s window shows its settings (length, take apart, motions,
cards, captions) open, above its Make button. A window left open is saved with the project. The same list is in the header of the
3D view (**Make**, top of the view): the main button there makes the output at once, the gear beside it opens its
window.

**Switching outputs in the window.** On the left of every output window is a strip with all six outputs; the one the
window shows is blue. Click another icon and the same window shows that output – no need to go back to the Fresing
panel. The strip is one icon wide; drag its right edge wider and the names show beside the icons (the settings beside
it get narrower; drag it back to make room again).

<img class="panel" src="img/make_strip_narrow.png" alt="The Picture window: the strip of six outputs on its left, Picture blue, the Picture's settings beside it">
<img class="panel" src="img/make_strip_wide.png" alt="The same window with the strip dragged wider: the names beside the icons, 3D page blue">

<a id="render-this-view"></a>
#### Render this view: no camera needed

Turn and zoom the 3D view until you like what you see, then press **Render this view** (under the Make row, or in
**Make** in the header of the 3D view). A small window **Render this view** opens first:

<img class="small" src="img/render_view_window.png" alt="The Render this view window: Quality, Size, Shape, Light, Denoise, File, Save to, with Cancel and Render">

| Setting | What it does |
| --- | --- |
| **Quality** | Draft (a quick check at half size), Preview, Final, Best |
| **Size** | As the Picture (as many pixels as Make > Picture), or Preview / HD / QHD / 4K / 8K (the short side) |
| **Shape** | Same shape as the view (exactly what you see), or the Picture's shape |
| **Light** | As the scene, or one of the light choices (Product studio, White studio, Dark studio …) for this picture |
| **Denoise** | Smooths the grain away (on), or the raw render (off) |
| **File** | PNG or JPEG |
| **Save to** | A folder for this picture; empty = where the Picture's pictures go (the line under it names it) |

Press **Render** (or Return) – Cancel or Esc closes the window. The app renders exactly that view – its angle and
zoom, perspective or orthographic – with these settings. **Your Picture settings are not changed**: Make > Picture
keeps its size, quality and file type, and the scene's light is put back after the picture. The picture is saved as
*project*\_View\_*date*\_*time* and shown as Render image shows it, with Open and Show in folder under Image size &
render.

- **The last choice is kept** in the project: the next time the window shows what you picked. The first time (and in
  a project made before this window) it starts from the Picture's settings.
- **Shift-click** Render this view to render at once with the last choice, without the window.
- **The picture's shape.** With *The Picture's shape*, when it is not the view's (a wide view, a square picture), the
  picture is fitted **around** the view: nothing you see is cut off, a little more shows above and below or at the
  sides.
- The status bar says what it renders: "Render this view: 1920 × 1080, Final". Render image, F12 and Make > Picture
  say which Picture settings they use: "Picture settings: 1920 × 1080, Final – change them under Make > Picture".
- **No camera is added.** The app uses a camera of its own for this one render and deletes it afterwards – also when
  you cancel the render or something goes wrong. The active camera, your saved cameras and the animations stay as they
  were.
- **In camera view** (Numpad 0, or a saved camera's view) it renders the camera you look through.
- It waits while a render, the render queue or a long job (House bake, web 3D export, clash check) runs, and says so.

<a id="parts-list"></a>
#### A parts list for Excel

**Make > Parts list (CSV)…** (under Make in the side panel, or in **Make** in the header of the 3D view) saves every
different part of the model as one row of a CSV file that Excel opens with a double-click – for a quote, a bill of
materials or a check.

1. Select a sub-assembly first (in the 3D view or in 2 Structure) if you want only its parts.
2. Press **Parts list (CSV)…**. A file window opens in the project's folder with the name *project* parts list.csv.
3. Choose **Whole model** or **Selected sub-assembly**. The window counts the parts going in, the hidden ones
   left out and those outside your selection. Tick **Hidden parts too** to include hidden placements in that scope.
4. Press **Save the parts list**. The box shows how many rows and parts went in and why any were left out.
   Choose **Open it** or **Show in folder**.

**Patterns count too.** A roller and 399 light copies give 400 rollers and 400 times the roller's mass.
Working copies also count under the original file and part name. A place left empty in a pattern has no part to
count. For a partial list, select the copies you want as well as the original. To check the total against the
**2 Structure** heading, choose **Whole model** and tick **Hidden parts too**.

| Column | What it holds |
| --- | --- |
| **Name** | The part's name in the CAD file (in Inventor usually the part file's name) |
| **File** | The STEP file the part came from. Files with the same name in different folders get separate rows with a number after the second file name and each later one |
| **Count** | How many times the part is placed. The same file + the same name is one row – never only the same shape |
| **Group** | The paint / material group the part is in (3 Looks); copies in different groups list them all |
| **Material** | The look of that group, as 3 Looks shows it |
| **Mass each / Mass total** | In your units (Fresing > Units); empty when the app does not know it |
| **Mass from** | Where the mass comes from: *estimate (volume x density)* – the part's solid volume times the density of its look (as the Lifting workspace estimates a load); *estimate (look not in the density table: steel assumed)* when the look has no density of its own (the list then counts it as steel, so check such a mass); or *entered*, from a lifting load of just that part. A shape that is not a closed solid has no volume: *unknown (not a closed solid)*, never a guess |

- The first line names the project and the date, the last one the totals: parts, different parts, and for how many
  rows the mass is known.
- The file uses your PC's list separator and decimal sign (Windows' Region settings), so Excel splits the columns and
  reads 12,5 or 12.5 as a number; ø, ü and – come out right. Rows are sorted by name.
- It only reads the model, and nothing is stored in the project. It is **not** available in the Client view: a customer at
  the PC cannot save the full list with its masses.
- A name that Excel would read as a formula, a date or a number (`-M12 nut`, `3-1`, `00123`) is written with a ' in front, so it
  stays text.

<a id="assembly-instructions"></a>
#### Assembly instructions (PDF)

**Make > Assembly instructions (PDF)…** turns a **Realistic take-apart** (Fresing > Exploded views…, Kind: Realistic
take-apart) into step sheets for your customer's fitter: the take-apart played backwards. Page 1 shows the whole
assembly with its parts list (item numbers, count, and in which step each part comes); then one page per step –
"Step 6 of 7 · Fit COVER and fasten" – with a picture and the step's parts.

<img src="img/instructions_step.png" alt="A step page of the assembly instructions: the spindle's cover and its screws just above their places, item balloons, the step's parts">

1. Make a Realistic take-apart of the sub-assembly (Fresing > Exploded views…). Its order is the steps' order: change
   it there (**Starts with** = step 1, Leaves together with, Keep in place, a row's From – To).
2. Press **Assembly instructions (PDF)…** under Make. A window opens:
   - **Exploded view** – only Realistic take-aparts are offered. A view of another kind gives no order: change its
     kind to Realistic take-apart in the Exploded views window.
   - **Camera** – the direction every picture looks from (the scene's camera, or a saved one). Each picture is framed
     on what it shows, so the step fills it and the model never seems to turn.
   - **Quality** (Draft is quick), **Paper** (A4 or A3, landscape), **Steps per page** (1 or 2), **Item numbers on
     the pictures**.
   - The line at the bottom says "7 steps · 8 pictures · about 2 min on this PC".
   - A line under it with a warning sign names pieces that would go through each other, with the step: "Goes through each
     other: PIN and ARM (step 4)". Put that right in the Exploded views window before you press Make.
3. Press **Make**. It renders in 7 Render queue (Stop works as for every job); when it is done the row says where the
   PDF is – Show in folder.

What a step shows:

- **Step 1** is the piece the view **starts with** (what the machine stands on, or the one you picked) and everything that does not come off (and the screws that hold only the base).
- Each further step fits one piece, or several of the same part that leave together ("Fit 4 x WHEEL"). The screws,
  nuts and washers that hold a piece come in that piece's step ("… and fasten").
- In the picture, what earlier steps fitted stands in its place, the step's new parts stand just off their place along
  their own way with the view's trail lines to where they go, and later parts are not there yet. Item balloons (the
  numbers of page 1's list) point at the new parts.
- The pictures have the project's own look and light.
- The pictures are also saved as PNG files in a folder beside the PDF (*project* – *view* – assembly
  instructions), for your own documents.
- At most 300 pieces: for a whole machine make a Realistic take-apart per sub-assembly, one PDF each.
- It only reads the project (it also works in the Client view); the project keeps only the window's choices.

This guide is in the app under **Help > Fresing Render user guide**, and as the shortcut **User guide** in the
app's Tools folder (**Fresing > Tools and checks > Open the app folder**).

<img class="small" src="img/help_menu.png" alt="Help menu with Fresing Render user guide at the top">

<a id="setup-window"></a>
### The Set-up window: one step at a time

<img class="panel" src="img/setup_window.png" alt="The Set-up window on step 1 of Set up a CNC mill">

Setting up a CNC mill or a mechanism takes a handful of steps in a long panel. The **Set-up window** shows
them one at a time, in a small window of its own that you can drag anywhere – also onto a second screen –
while you click parts in the main window.

1. Press **Set-up window…** (under the section tabs, in 4 Motion > CNC machine or in 4 Motion > Mechanisms).
2. Pick what to set up at the top: **Set up a CNC mill** (axes X, Y, Z → spindle → tool and workpiece →
   work zero → G-code program), **Set up a mechanism** (type → base → moving links → add it) or **Set up a vehicle**
   (the vehicle → wheels → steering → suspension → check and try: [Vehicles on their wheels](#vehicles-on-wheels)).
3. Do what the step says – its buttons are the same ones as in the side panel, so what you do here shows
   there too – and press the blue **Next**. **Back** goes back; the numbers at the top jump to a step. A
   green tick marks a step that is done.

The step you are on is saved with the project: the window opens where you left off, and a project saved
with the window open brings it back. **Close the Set-up window** (under Back / Next, on every step) closes it; on the
last step **Done** always closes it. Steps that are not done yet show in 4 Motion > CNC machine as **Still to set up:**
with a button per step (Axes, Tool, Program …); a button opens the Set-up window at that step. In the **Client view** the project is
locked against changes, so the window's buttons are grey: its last line says so (**Workspace > Full access** unlocks
them).

