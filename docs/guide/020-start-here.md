<a id="start-here"></a>
## Start here – the Fresing menu

At the top of the window, after **File, Edit, Render, Window, Help**, there is a menu **Fresing**. It holds the app's
own things in one place, whatever workspace you are in (also in the Client view):

- **Open the Learning hub** – opens the [Learning hub](#tour) of this version; when it is not made yet, it is made first
  (in the background: the bottom line of the window shows how far it is, and **Cancel making the Learning hub** appears
  in the menu while it runs).
- **Learn…** – the sample projects to learn on: View, Show me, Build it yourself ([Learn](#learn)).
- **Search…** – one search over the app's functions, this guide and the lessons ([below](#app-search)).
- **Unlock…** – the last row. It is always there so no row moves; it is greyed except in the Client view, where it
  leaves it (it asks first). Help's **Test the app – OK / Problem…** is the tester's own entry, with OK / Problem marks.
- **What's new in 0.2.…** – what this version brings (see below). A dot after it means you have not opened it yet.
- **Show the Fresing panel** – brings the side panel back on the Fresing tab ([If the Fresing panel is gone](#panel-gone)).
- **Show Blender's editors** / **Hide Blender's editors** – Blender's Outliner and Properties editor at the right
  ([below](#blender-editors)).
- **Show all of Blender** / **Back to the Fresing window** – all of Blender's own menus, tools and tabs, and back
  ([below](#quiet-window)).
- **Make demo project… / Open demo project** – the [demo project](#demo).
- **User guide**, **Check for updates** – the same as in the Help menu (the Help menu keeps them).
- **Tools and checks** – **Run the self-test**, **PC check…** and **Open the app folder** (the Tools folder with the
  shortcuts that used to be in the Start menu; [One shortcut](#tools-and-checks)).
- **Restore a backup…** – the automatic backups of the open project, and Restore ([below](#backups)).
- **My usage…** – what the app counted about your work: Fresing Settings on its tab My usage ([below](#my-usage)).
- **Settings…** – all of the app's own settings in one window ([below](#settings)).
- **Set up again…** – the [first-start set-up](#first-start) again: your work, your PC, your folders, the Learning hub.
- **Welcome screen…** – the welcome below, again.

<a id="app-search"></a>
### Search the app: functions, the guide and the lessons

<img class="small" src="img/search_window.png" alt="The search window: turntabel typed, Nothing exact – close to: turntable, the Turntable video first with Go there, Show me and Guide">

**Fresing > Search…** opens a small window with one field. Type a few words – *turntable*, *hose*, *logo*, *where are
my renders* – and the rows come while you type, in three groups:

- **Functions** – what the app can do, with where it sits ("Side panel: 5 Scene & Render > Turntable"). **Go there**
  opens that section of the side panel and points at the button for a few seconds. For a function of a menu
  (Settings…, My usage…) it opens that menu and says which line it is ("It is in the File menu › Save") – it never
  runs the line itself: you click it.
- **User guide** – sections of this guide that explain no single function ("Where are my renders?"). **Guide** opens
  the guide in your web browser at that section; a function's row has **Guide** too.
- **Lessons** – steps of the lessons on the sample projects. **Show me** opens the lesson at that step in a new
  project and the app does the step while you watch (your open project is not changed – save it first). A function
  without a lesson that the Learning hub shows gets **Show me** too: it opens the Learning hub at its stop.

It finds the way this guide's own search box does – sentences too (*where did my video go*), the same words, the same
list of words people type (*colour*
finds the materials, *see-through* the X-ray look), and help with a typing slip (one letter wrong, missing or two swapped) only when the exact
words find little ("Nothing exact – close to: …"). When the guide's best answer is a section without a function, the User
guide group comes first.

**Keys:** type in the field; **Return** ends the typing, then **↑ ↓** pick a row (a small arrow marks it) and
**Return** does its first button. **Esc** with the mouse over the window closes it. The window stays open beside your
work like the other function windows; Fresing > Search… again brings it to the front.

The **Learning hub** on the left panel has the same search as a field: type and press Return – the window opens with
your words.

**Workspaces:** Go there opens what your workspace shows. For a function your workspace hides, Go there first asks
"Switch to the workspace “All functions”?" – with **Switch and go there** the project shows every function and the
function opens (Workspace at the top of the left panel switches back). In **Full
access** every function shows. In the **Client view** Go there and Guide work; Show me is greyed – it would open another
project, and the Client view stays in the customer's project.

The search never looks at your model: it takes a few thousandths of a second also on a very big project.

<a id="fr-mark"></a>
### The Fr mark in the top bar

At the far left of the top bar, where Blender shows its own logo, stands the green and white **Fr** mark – in every
workspace, also in Full access and the Client view. Click it for a short menu:

- **About Fresing Render…** – version, licence and third-party licences ([About](#about-licences)).
- **Fresing Settings…** – all of the app's own settings in one window ([below](#settings)).
- **Blender** – Blender's own menu, unchanged: Splash Screen, About Blender, Install Application Template…, System.

The **Fresing** menu after Help stays as it was. When the Fresing Render extension is switched off, Blender's own
logo comes back.

<a id="settings"></a>
### Fresing Settings

**Fresing > Settings…** (or the gear button at the top of the left
panel) opens one window with all of the app's own settings – a box of its own, with nothing of Blender's in it. Click
a tab along its top to change page; the window
opens on the page you had last, also after a restart. Drag it where it suits you – also onto a second screen; it stays
open while you work in the main window, until you close it with its **X**. Opening it again brings it to the front.
On Windows it opens where it was and as big as you left it. It also opens in the Client view.

| Tab | What is there |
| --- | --- |
| **General** | The **text size** (100 / 125 / 150 %, kept over a restart), the default template, the default rule set, the workspace for new projects, the highlight while you pick on the model; **Graphics**: which GPU draws the window and which renders ([below](#graphics-card)); **Render server**: a computer of your own that renders for this PC ([how](#render-server)) |
| **Locations** | The folders the app reads from – STEP models, materials, logos, stickers, 360° photos, templates, rule sets, workspaces, brand kits, lifting equipment – of your company, your department and your own; set-up files ([below](#locations)) |
| **Exports** | Where pictures, videos and 3D pages go; the default place; also a copy to a second place ([below](#export-places)) |
| **Assets** | The Fresing assets pack on this PC: version, size, place, licence, **Check the pack**, and the switch for new projects ([below](#assets-pack)) |
| **Keys** | Every key of the app in one list, Fresing's own keys changeable, a printable key sheet ([below](#keys)) |
| **Controllers** | The [game controller](#drive-controller) you drive with: which stick, trigger or button does what, with bars that move with it |
| **Side panel** | One function open at a time, Lines and shaded rows ([how the side panel looks](#side-look)), keep sections as I left them, keep How it works open, the favourites bar (on/off, how many buttons), the quiet questions about unused panels (hide, teach, after how many starts) and **Suggest what to learn next** |
| **Look** | Dark, Fresing Light or Follow Windows; the app colour (Fresing Green, Blue, Violet, Blender blue or your own) and the highlight colour ([below](#colours)); **Show the Blender switch** at the top right ([the switch](#blender-switch)) |
| **Lessons** | How a lesson shows the button, a folded section and a part; **Play on** (its colour is the highlight colour on **Look**) |
| **Backups** | The [automatic backups](#backups): on/off, every how many minutes, how many are kept |
| **Updates** | The check at start-up, **Check now**, the installed version, the last result; a newer **Fresing assets pack** with **Download** ([below](#assets-update)) |
| **My usage** | What the app counted about your work ([below](#my-usage)) |
| **About** | Version, licence, third-party licences, using it in a company ([About](#about-licences)) |

<img class="panel" src="img/settings_general.png" alt="Fresing Settings, tab General: the tabs along the top, template, rule set, workspace for new projects">
<img class="panel" src="img/settings_panel.png" alt="Fresing Settings, tab Side panel: sections, How it works, the favourites bar and the questions about unused panels">
<img class="panel" src="img/settings_colours.png" alt="Fresing Settings, tab Look: Dark / Fresing Light / Follow Windows, the four colours, your own colour, the highlight colour, Back to Fresing Green">
<img class="panel" src="img/settings_lessons.png" alt="Fresing Settings, tab Lessons: button, folded section, part, Play on, the colour on Look">
<img class="panel" src="img/settings_backups.png" alt="Fresing Settings, tab Backups: the switch and the three numbers">
<img class="panel" src="img/settings_updates.png" alt="Fresing Settings, tab Updates: check at start-up, Check now, the installed version, the Fresing assets pack box">
<img class="panel" src="img/settings_locations.png" alt="Fresing Settings, tab Locations: set-up files, Different from standard, a fold per kind with its folders">
<img class="panel" src="img/settings_assets.png" alt="Fresing Settings, tab Assets: the pack's version, size, place and licence, Check the pack, the switch for new projects">
<img class="panel" src="img/settings_exports.png" alt="Fresing Settings, tab Exports: the export places, the default, Also save a copy to">
<img class="panel" src="img/settings_about.png" alt="Fresing Settings, tab About: version, licence and the licence buttons">

**Your settings are kept for you – nothing to save.** Whatever you change here (and choices the app remembers by
itself, such as Live preview on or off, or the tab this window opened on) is written within a second to the app's own
settings file and is back at the next start, also after an update. **General** says so at its top. If that file was
ever damaged (a crash of the PC while it was written, a copy that went wrong), the app starts with the default
settings, keeps a copy of the damaged file next to it and says so in one red line on **General**; set your settings
again and they are kept as before. Where the file is, and how IT can give the same settings to every PC:
[using it in a company](#about-licences).

**Edit > Preferences > Add-ons > Fresing Render** now only says where the settings are and has a button **Open
Fresing Settings**. Your settings from before stay as they were.

<a id="units"></a>
#### Units – metric or imperial on your screen

**Fresing > Units ▸** shows the units in use ("Units: Metric") and switches them in one click: **Metric**, **Imperial**
or one of your own named sets. The choice is yours, on this PC: every project you open shows your units, and nothing in
a project changes – a project sent to a colleague opens in the colleague's own units. Blender's own number fields (part
sizes, places, the camera) follow your unit of sizes (millimetres, or inches with Imperial).

**Imperial** shows sizes below 1 m in inches (0.531 in) and distances in **feet + inches** – a 1.61 m distance reads
**5′ 3 3/8″** (to the nearest 1/16″; **Feet + inches to** below makes it finer). The older Imperial in plain feet with
decimals ("5.3 ft") is one choice in **Per kind… > Distances** (ft), and so is plain **in** (63.4 in) – both can be kept
in your own set. Very small masses, forces, speeds and volumes keep two digits that count ("0.012 kN", not "0.0 kN").
When you type a mass, "t" is a tonne and "sh tn" a US short ton: a bare "ton" or "tons" is refused with a line that
asks which one you mean.

**Per kind…** opens Fresing Settings on its tab **Units**:

- **In use** – the set and where it came from. Change one kind and it reads *Metric (changed)*: **Save** keeps the
  change in your own set of that name, **Save as…** under a new name. Metric and Imperial themselves never change. Your
  own sets show beside them, with a pencil to rename and × to delete.
- **Decimal sign** – *Follow* (your organisation's standard, else your PC's Windows setting), **Comma** (12,5 mm) or
  **Point** (12.5 mm). With a comma, remember: Blender's own number fields always want a point – type 2.5, not 2,5
  (that reads as 2 + 5 = 7). The app says so once on the What's next card.
- **Knot symbol** – kn (ships, offshore) or kt (aviation, weather). kn is knots, kN is kilonewton.
- **Feet + inches to** – 1/16″, 1/32″ or 1/64″, when Sizes or Distances are in feet + inches.
- **Per kind of measurement** – 13 kinds, each with its unit and decimals: Sizes, Distances, Mass, Force, Moment,
  Ground pressure, Speed, Sea speed, Feed, Turning speed, Angle, Volume and Acceleration.
- **This project: Units for outputs** – *As my units* (whoever makes the output), or a set kept in the project: then
  the plan sheet, drawings, 3D page and video labels stay in it on every PC – a US client's plan stays in feet.
  Changing it is one undo step (Ctrl+Z takes back only that change).

**Which fields follow your units.** Two kinds of number field show your units:

- **Part-scale sizes** (a part's size, an offset, a hole, a decal) are Blender's own fields: they follow your unit of
  **Sizes**, and you can type another unit in them ("100 mm", "2 ft 3 in").
- **Fields with the unit in brackets** – "Water depth (m)", "X rapid (mm/min)", "Mass (t)" – show their number in your
  unit of that kind: site lengths (water depth, layback, cable lengths, vessel length and beam, sling legs,
  clearances, the zone margin, the outdoor terrain) in **Distances**, masses in **Mass**, CNC feeds and rapids in
  **Feed**, spindle speeds in **Turning speed**, axis accelerations in **Acceleration**, the tension in **Force**,
  vessel speeds in **Sea speed**. Type a plain number in the unit in brackets (2.5, or 5/2); a unit word is not read
  there. With Metric's standard unit of a kind, a field keeps the unit it always had (a slide's speed stays in mm/s,
  a cable's speed in m/min).

Nothing stored changes: switching back shows the same numbers as before. The lens of a camera stays in mm.

<a id="units-organisation"></a>
**Your company's units.** A company or department can bring its own unit presets in its [set-up file](#locations)
(e.g. "US site" – imperial, kip). They show in **Fresing > Units ▸** and on the tab under their badge (**Company** or
**Department**) with a lock: use one as it is, or press **Copy to mine** (the copy icon) to get your own "<name> (copy)"
that you can change and save. The set-up file can also name a **standard**: as long as you have not chosen yourself,
you use it (a department's standard before the company's), and a new project's **Units for outputs** start on it. Your
own choice always wins on your screen. The decimal sign goes the same way: yours, else the department's, else the
company's, else your PC's Windows setting. When the set-up file is removed while you use one of its presets, your
units stay as they were – kept as your own preset "<name> (kept)", and the app says so once.

**What follows your units, and what stays metric** (with this update):

- **Follows your units:** part sizes and places (Blender's own fields), the fields with the unit in brackets, the
  texts that name a measured number (warnings, rows, lists, the Lifting plan's words, cable, sea and milling texts),
  and – in the project's **Units for outputs** – the plan sheet (PDF), the drawings (DXF: in inches for Imperial),
  the 3D page's measure tool and the video's labels. Tooltips of those fields name no unit: the label beside the field
  does. **The render queue renders in your units too:** a measurement label set to *As my units* in a queued picture or
  video shows the units on your screen when you put it in the queue (before, a queued video's label read "1.61 m" while
  your screen said 5′ 3 3/8″). A screen on a part shows its size in your units ("11.9 × 6.7 in"). The lifting plan's
  forces in tonnes-force read "tf", the plan's "(x, y) m" places and "a × b m" sizes convert every number, and a pull
  or a reaction is shown as a force, not a mass.
- **Stays metric on purpose:** the **Learning hub** (lessons, test tour, "Show me", "Build it yourself" – their numbers
  are the same on every PC; the lesson cards say so), the **PC check** and the guide's pictures; a camera's **lens**
  (always mm); what a file format fixes (glTF is in metres, STL in mm by default); a model's own names (a chart's
  "boom 10.8 m", a part called "M12").
- **Not yet:** the dialogs of the lifting and terrain operators and the workshop maker's fields (they type in
  their old units), rates of turning in degrees per second, unit-less factors and percentages (a comma user still types
  a point there), and a cable's speed in Imperial shows in mph – a ft/min preset per kind can be chosen in **Per
  kind…**.

<a id="look"></a>
### Look: Dark, Fresing Light or Follow Windows; the app colour and the highlight colour

**Fresing > Look** or the top of **Fresing > Settings… > Look.** How the whole app looks – kept for you like every
setting, never in a project:

- **Dark** – dark grey panels with light text, as Blender looks. Every new user starts here.
- **Fresing Light** – light grey panels with black text: Blender's own light theme with a slightly lighter side panel
  and blacker text, so the grey hints still read. Make's icons get dark ink and the Fr mark at the top left its
  colours; the app colour and the highlight colour stay yours.
- **Follow Windows** – Fresing Light while Windows' own apps are light, Dark while they are dark (Windows **Settings >
  Personalisation > Colours > Choose your mode**). The app reads it at the start and looks again every 10 seconds
  while Follow Windows is picked, so a change in Windows shows within about 10 seconds. The menu says what it shows
  now ("Follow Windows (now: Light)").

<img class="panel" src="img/look_fresing_light.png" alt="Fresing Settings > Look in Fresing Light: light grey panels with black text">

Good to know:

- Ctrl+Z never changes the look back, and opening a project never changes it: the look is yours, not the project's.
  Renders, videos and web pages do not use it.
- The guide's pictures are taken in Dark.
- Like the app colour, the look is written into Blender's theme: the **plain Blender inside the Fresing Render install
  folder** (not the Fresing Render shortcut) starts with the look you used last.

<a id="colours"></a>
**The colours: Fresing > Settings… > Look**, under the look – two colours, kept for you like every setting:

- **App colour** – the colour of the picked rows in lists, ticked boxes, the blue buttons (**Import STEP…**, **Render
  image** …), the active tab, Make's icons and the "Continue" buttons on the model. Click one of the four –
  **Fresing Green** (the start colour), **Blue**, **Violet** or **Blender blue** (plain Blender's own) – or pick **your
  own colour** with the colour field. The grey line under it says which shades are used: a button is drawn a little
  darker when white text would not read on your colour, lines and arrows a little lighter.
- **Highlight colour** – the colour of what the app points at **in the model**: the parts a joint moves when you
  click it in the list (a lighter shade for parts that ride on another joint) and the lesson highlight. **Highlight
  in the app colour** is ticked at first; untick it to give the highlight a colour of its own (the same four, or your
  own). The colour you had picked for lessons before this version is kept as the highlight colour.
- **Back to Fresing Green** puts both back. When your company's set-up file brings a company colour
  ([Locations](#locations)), the button says **Back to <company>'s colour** and puts that one back.

Good to know:

- **Blue** stays apart from clash red and warning amber also for people with red-green colour blindness; Fresing Green
  comes near them then, and the grey line under the colours says so.
- A colour close to a meaning colour (error red, clash red, warning amber, OK green) gets a red line: the app would
  still work, but a warning would no longer stand out.
- A colour that looks like the lessons' own markers (pure magenta, cyan, yellow …) is drawn a few steps off it, so a
  lesson still finds its buttons; your choice itself stays as you typed it.
- The colours are yours, not the project's: a project looks the same on a colleague's PC with other colours. Renders,
  videos, web pages and the key sheet do not use them.
- The app colour is written into Blender's theme. If you ever start **the plain Blender inside the Fresing Render
  install folder** (not the Fresing Render shortcut), its buttons show your app colour too.

<a id="joint-arrows"></a>
### Joint arrows: how a clicked joint's arrow looks

**Fresing > Settings… > Look > Joint arrows.** How the arrow of a joint you click in 4 Motion > Joints is drawn
in the view – six settings, kept for you like the colours (never in a project); a company's set-up file may bring
them. The arrow stays yellow: yellow means "this moves".

| Setting | Choices (★ = at first) |
| --- | --- |
| **Slide joint** | **Both ways + limits ★** (heads at both ends, a bar at each limit, a dot at now) · **Line arrow** (the thin arrow of earlier versions) · **Solid 3D arrow** (a shaded shaft and cone from where the joint is now, like a CAD move handle) · **Travel bar** (a rail from the lowest to the highest limit, filled up to now, a mark at now and a + at the positive end) |
| **Rotate joint** | **Curved + limits ★** (a ¾ curved arrow, a cross at the pivot, the range as a see-through wedge, a line at the angle now) · **Curved arrow** (no range) · **Axis arrow + ring** (the straight arrow and ring of earlier versions) · **Solid curved arrow** (a shaded band with a head, like a CAD turn handle) |
| **Dark edge round it** | **On ★** – a thin dark rim, so the yellow reads on yellow and green paint · Off |
| **Where it passes behind parts** | **Fainter ★** – about a third of its strength where a part is in front · **Over all** – over everything, as in earlier versions |
| **Label beside it** | **Name + value ★** ("Trolley · 300.0 mm") · None |
| **Size** | **Auto ★** (about a third of the moved parts' size) · Small (60 %) · Large (160 %) |

Without limits a slide joint's arrow points both ways round where it is now, and a rotate joint shows the curved
arrow alone. The arrow is only drawn in the view: never in a render, a video or the web 3D page.

**The same six settings sit next to the arrows:** in 4 Motion, under **Show joint arrows in the view**, the closed fold
**Arrow look** draws them – change one and watch the arrow of the joint you clicked change, without leaving the
panel. It is the same setting as in Fresing Settings: one place's change shows in the other.

**Heads and numbers.** A turn arrow gets **a head at both ends** when the joint can still turn both ways from where it
is now (no limits, or room on both sides); at a limit it keeps the head of the way it can go – the positive way at the
lowest angle, the negative way at the highest. The **limit wedge and the travel bars carry their two numbers** at their
ends, in your units ("−10°" and "60°"; "0 mm" and "450 mm") – so you can read the range without opening the joint.
The wedge and the line "now" always lie in the same place on the part, whatever angle the joint had when you clicked
it.

<a id="part-show"></a>
### A list row shows its parts

**Click a row in a list and its parts light up in the view** – a picture drawn over the model, never a selection: a
following click, <kbd>G</kbd> or Delete still acts on what you selected yourself. At the top of the view a label says
what is shown: **"Boom · 3 parts · 1 hidden"**. For half a second the parts pulse brighter, so you find them in a big
model.

<a id="part-rows"></a>
**Every list that stands for parts does it** – each kind of list in its own look:

| Kind of list (its setting) | The lists |
| --- | --- |
| **Structure** | 2 Structure: the parts tree – it **selects** the row's parts, as always (a look chosen: the picture instead; in the Client view always the picture) |
| **Paint & look groups** | 3 Looks: the groups, the sorting rules (the parts each rule catches) and the Find & sort results |
| **Welds & decals** | 3 Looks: the welds (the two parts welded) |
| **Joints & mechanisms** | 4 Motion: joints (with their arrow), mechanisms and cylinders (barrel, rod and stages) |
| **Lead motions & steps** | the lead motions and their rows (the parts their joints move), and the steps of 6 Animation (what a step moves, shows, hides or fades) |
| **Cables, hoses & chains** | 4 Motion: hoses and drag chains, cables with their contacts and riders, drums with their followers, tracks with their wheels, way covers with their sections |
| **Cuts** | 5 Scene & Render: the cuts (the parts a cut opens) |
| **Lifting** | the lifting plan's cranes, loads and their lift points |
| **Visibility** | the visibility sets (the parts a set hides), the vessel's parts that stay still and its thrusters |
| **Single parts** | labels, trails, milling bits, CNC tools and pockets, coolant nozzles and a person's actions (the part it works on) |

A row whose parts are gone, or that stands for no part (a camera step, a walk), shows nothing. Lists that stand for
the whole model – poses, saved scenes, paint schemes, the render queue, animations – show nothing either. A click on
the row that is already chosen does nothing (Blender ignores it) – so the chosen row has a small **magnifier** at its
right end: click it and the parts show again (after Esc, for instance) and the view **zooms to them**. A plain click
never moves the view. The magnifier also works in the Client view.

**Fresing > Settings… > Look > Show a row's parts** sets the look for each kind of list – kept for you like the
colours (never in a project); a company's set-up file may bring them:

| Look | What you see |
| --- | --- |
| **Tint + edges** | The parts tinted in the [highlight colour](#colours) with their edges round them; where a part is in front, the edges show through, fainter |
| **Edges only** | Only the edges, the paint stays exactly as it is – for paint and look groups, where the colour is the point |
| **Tint only** | The tint, no edges (as before this version) |
| **See-through** | The parts tinted also where other parts are in front of them – for parts deep inside a machine |
| **Rest faded** | Everything else under a grey veil, the parts in their own colours – the way a lesson points at a part |
| **Selection** | Structure only: the row selects its parts, as always |

At first: **Structure** = Selection, **groups** and **welds** = Edges only, every other list = Tint + edges.
**Reset to standard** puts these back.

<img class="small" src="img/settings_part_show.png" alt="Fresing Settings, Look: Show a row's parts – one look per kind of list, Reset to standard">

<img class="small" src="img/view_part_show_looks.png" alt="The test crane's orange boom and pedestal shown in the five looks: Tint + edges, Edges only, Tint only, See-through, Rest faded">

Good to know:

- **It ends** when you press <kbd>Esc</kbd> over the view, select something, fold the list's panel, press play, start
  a render, open another project, or a lesson points at parts.
- **Never in your outputs.** Renders, videos, the queue and the web 3D page never show it.
- **A very big row is drawn simpler**, so the view stays quick: past about 300,000 edge pieces the edges become a box
  round each part ("edges as boxes – too many to draw quickly" in the label), past about 6 million triangles the parts
  are drawn as boxes only ("shown as boxes – …").
- A part hidden while it shows is left out at once and counted in the label; a part you move takes the tint along.
- On a model imported with "One object per sub-assembly", only the faces of the part you clicked light up, not the
  whole sub-assembly object.
- It works in the Client view too.

<a id="function-windows"></a>
### Function windows: forms that stay open

A function that asks you for a few things first – **Make a crane…**, **Save as my own workspace…**, **Save pose…**,
**Save scene…**, **Copy… / New, empty…** rule set, **Make demo project…**, **Learn…**, **My learning list…**,
**Restore a backup…**, **About**, the **PC check**'s choices and the others in the table below – opens them in a
**window of its own**, like [Fresing Settings](#settings):

- It **stays open** while you click in the main window: select a part, turn the view, look something up – your
  values stay in it.
- **Drag it anywhere**, also onto a second screen. Next time it opens **as big as you left it** (on Windows also
  **where** you left it).
- Its button at the bottom (**Make**, **Save**, **Start** …) does what it is for **with what is in the project at that
  moment** – the part selected then, the model as it is then – and the window closes. When it cannot (no name typed, no
  model, a job still running, the Client view), the window stays open and says why in red.
- **Cancel**, the **X** or **Esc** with the mouse over the window closes it; **Return** there is its button.
- Press the function's button again while its window is open: the window comes to the front, with what you typed.
  Two different function windows can be open at once.
- Opening another project closes them (their values belonged to the project before).

<img class="panel" src="img/form_workspace_save.png" alt="The window Save as my own workspace: Name, Note, where it goes, Cancel and Save">

A short question that needs one click – "Remove this?", "Switch to rule set …?", "Clear my usage data?", the question
about a newer backup when a project opens – stays a small popup that closes when you click elsewhere.

| Opens in a window | Where |
| --- | --- |
| Make a crane… · Box… | 8 Lifting plan > Equipment · 8 Lifting plan > Load |
| Save pose (+) · Save visibility set (+) · Save scene (+) | 4 Motion > Poses & exploded views · 2 Structure > Visibility sets · the saved scenes' list |
| New group (+) · Save paint scheme (+) | 3 Looks |
| Copy… (Save as new rule set) · New, empty… · Rename | 3 Looks > Rule set |
| Details (of a program) · Go to line … | 4 Motion > CNC machine |
| Save as my own workspace… · Rename my workspace | Workspace (left panel) |
| Export profile | Fresing > Settings… > My usage |
| Make the Learning hub… · Note… | Fresing menu · a stop of the Learning hub |
| Learn… · My learning list… · Restore a backup… · About Fresing Render | Fresing menu |
| Make demo project… · Fresing Render PC check… | Help menu |

<a id="locations"></a>
### Locations: the folders the app reads from

Every place the app takes things from – **STEP models, materials, logos, stickers, backgrounds (360° photos),
templates, rule sets, workspaces, brand kits, lifting equipment, sea presets, vessels, environments and props** – can have
**several folders**, each with a badge:

- **Company** and **Department** folders come from a **set-up file** that whoever looks after the app at your firm
  gives you (one file, `<name>.frsetup`).
- **Mine** are your own folders. From the first start you have one per kind, ready to use:
  `Documents\Fresing Render\Library\Logos`, `…\Rule sets`, `…\Lifting equipment` and so on – nothing to set up.
  If you had set a **Shared library** folder in an older version, that folder is your own one now (with its
  sub-folders as before); nothing is moved.
- **Environments** (a `.blend` with one collection – a yard, a workshop, a quay the machine stands in) and **Props**
  (a `.blend` with objects – things for scale) are two kinds of their own: `…\Library\Environments` and
  `…\Library\Props` are ready to use as soon as the app makes them at the next start. Nothing moves. Each such folder is also a Blender **asset
  library** ("Fresing Mine Props" …), so Blender's own Asset Browser sees the files in it that carry an asset mark.
  Items you add with [+ Add my own…](#add-my-own) or **Keep…** each get a folder of their own with an `asset.json` beside
  them – where they came from and their licence (a company can search its share for `"pass_on": false`).

Every list in the app – logos and stickers, rule sets, templates, 360° photos, brand kits, your workspaces, lifting
equipment – shows the items of **all** these folders together, sorted by name, each with its badge
(**Acme · Company**, **Acme · Mine**). The same name in two folders shows twice: nothing hides anything.
**Saving** something new (a rule set, a workspace, a crane) goes into the first folder you can write to, your own
first; when you can write into more than one, the window asks **Save in**.

**Fresing Settings > Locations** shows, from the top:

1. **Set-up files.** Each with its badge and version (**Company v4**), linked or copied, and the buttons
   **Show changes**, **Edit this set-up file…** and **Remove**. Under them **Add a set-up file…**, **Save as a set-up
   file…** and **Look again** (every folder is looked at again).
2. **Different from standard** (a fold): every setting and folder that is not as the app comes, with where it comes
   from (Company v4, Offshore department v2, Mine); your own rows have **Back to standard**.
3. **Folders**, one fold per kind: each folder with its badge and path. Your own ones can be switched off and on
   (an off folder is not read and nothing is saved into it), moved up and down (the top one is where new things go)
   and removed (nothing in it is deleted); **Add a folder…** adds one. **Show in folder** opens it in Explorer.

**A folder that cannot be reached** (the network is down, the VPN is off) shows greyed with one line why; its items
are left out of the lists until it is back. The app never waits for it: it is looked at in the background, so the
start and the panels stay quick.

**Bring a set-up file in:** **Add a set-up file…**, or drop the file on the 3D view. **Keep it** chooses: **link** (the
app reads the file where it lies – a network folder or a synced one – and takes a changed one at its next start; the
default for a network path) or **copy** (the app keeps its own copy). Its folders, export places and settings are then
in use. A set-up file put by IT next to the approved version (see [Using it in a company](#about-licences)) is
picked up by itself. **When such a set-up was there before your first start**, your own folders are made but
**switched off**, and one note says so: **Switch my folders on** turns them all on, or switch them on per kind.

**A newer set-up file**, whatever its file name: the app knows it is the same set-up (by its id) and shows
**Update Offshore department from version 3 to 4?** with the list of what changes – settings, folders, content added,
changed or removed. **Update**, or Cancel to keep the old one. An older file says so first. A linked set-up that
changed on the network is updated by itself at the next start, with one line "Company set-up updated (3 → 4)" and
**Show changes**.

**Save as a set-up file…** makes one from your own settings, folders and export places: give it a name, a level
(Company or Department) and a label, tick what goes in, and which of your folders' **content** is packed inside the
file (so a colleague without the network share gets the logos or rule sets too). Saved over a file of the same
set-up, its version goes up by itself. **Edit this set-up file…** does the same on a set-up in use and writes it back
where it lies – only when Windows lets you write there.

<a id="setup-units"></a>
**Units in a set-up file.** The **Units** row of the same dialog: tick which of your own [unit
presets](#units-organisation) go in (editing a set-up, its own presets are ticked already), pick the **Standard units**
(Not set, Metric, Imperial or one of the presets – it goes in by itself) and the **Decimal sign** (Not set, comma or
point). Everyone who uses the set-up gets the presets read-only, with its badge; whoever has not chosen his own units
uses the standard and the sign. In the file it is the block `"units": {"presets": [...], "standard": "US site",
"decimal": ","}`; a preset with a unit this version does not know is left out and named under the set-up, never the
whole file.

<a id="setup-assets"></a>
**Assets in a set-up file.** Two more ticks: **My libraries by address** puts your [libraries by
address](#libraries-by-address) in as the organisation's own – every PC that uses the set-up gets them with the set-up's
badge (**Company**) and cannot remove them; **Only Fresing + own assets** switches the online sources (Poly Haven,
ambientCG, Blendkit) and the libraries a user adds himself off on every such PC – the app then sends them no request
at all, and **+ Add a library…** is greyed with one line why. Fresing's own assets, the organisation's folders and its
own libraries stay. The strictest set-up wins: one Company or Department set-up that switches them off is enough, and
a user cannot switch them on again. In the file it is the block `"assets": {"online": false, "addresses": [{"name":
"Our parts", "url": "https://…/"}]}` in `setup.json`; an older app reads such a file without a fault and leaves the
block out.

<a id="export-places"></a>
### Exports: where pictures, videos and 3D pages go

**Fresing Settings > Exports** lists the **export places**: **Next to the project (Renders)** – the standard, as before
– and **Pictures\Fresing Render\<project>** come with the app; a set-up file can add places (e.g. "Marketing
share"), and **Add an export place…** adds your own (with or without a folder per project). The ticked one is the
**default**. **Also save a copy to** saves a second copy of every picture, every video from the queue and every
3D page into another place, after the output itself is saved.

Each project's outputs show **Save to** – in 5 Scene & Render > Render image > Files & graphics card, in 7 Render
queue and in the Web 3D model panel: **Default** or any place of the list. A folder typed into **Own folder** (as in
older versions) wins over it.

<a id="assets-pack"></a>
### The Fresing assets pack

Fresing's own looks come as a **pack** – a folder named *Fresing Assets* next to the app. **Fresing Settings > Assets**
shows whether the pack is on this PC: its **version**, how many looks it holds, its **size**, its **place** and its
**licence** (**Open the folder** and **Open the licence** open them). **Check the pack** reads every file of the pack and
compares it with the pack's own list; it takes a few seconds for a big pack, changes nothing and says "all there and
unchanged" – or which file is missing or has changed.

Under **New projects** the switch **Use the Fresing assets pack for new projects** is ticked when a pack is there. Untick it
for a slow PC or for testing: new projects then start with the app's built-in looks. A project you **open** keeps the looks
it was made with whatever the switch says; under the switch the page names what the open project uses.

With no pack the page says so and the app works as before, with its built-in looks. In the **Client view** the page shows
the facts only; the switch and **Check the pack** are greyed.

**Surroundings, props and people from the pack.** In a project that uses the pack, a hall the pack has takes the pack's
floor tiles, benches and wall finish in the app's own layout (sized to your machine as before); a prop the pack has (a
pallet, for example) is the pack's model, and a person wears the pack's figure on the app's own skeleton – poses,
heights, walking and hands work the same. What the pack does not have stays the app's own. The project keeps its own copy
of each, so it opens complete on a PC without the pack. A project made without the pack keeps its look; **Use the new
Fresing looks** lists the halls, props and people the pack would change.

**Materials and finishes from the pack.** In a project that uses the pack, a material or finish the pack has (paints,
cast iron, a knurl …) takes the pack's look under the same name in the Material list. Everything you set on the group
stays the app's own around it: its **colour**, **Wear**, **Rust**, the **Adjust** sliders and the finish's **Size** and
**Angle**. In the **Materials** window such a material shows the pack's picture and a small **Fresing** mark next to its
name (and *Fresing* under the large picture). A material the pack does not have keeps the app's built-in look. The
project keeps its own copy of each pack look, so it renders the same on a PC without the pack; opening it never builds its
looks again. A project made without the pack keeps its looks; **Use the new Fresing looks** lists the groups the pack
would change.

**Where the pack comes from.** **Install.bat** puts the pack beside the app (`%LOCALAPPDATA%\FresingRender\Fresing
Assets`): the version this app version was tested with, downloaded from GitHub and checked by its checksum, or – on a PC
without internet – the file `FresingAssets-<version>.zip` you put next to Install.bat ([Install](#install)). A repair
keeps the pack; **Update now** never touches it. When the installer cannot get it, the app is installed anyway and offers
the pack under Updates (below). A company can keep one pack on a share for every PC: its set-up file names the folder
(docs/COMPANY-USE.md).

<a id="assets-update"></a>
#### A newer assets pack

**Fresing Settings > Updates** has a box **Fresing assets pack – installed 1.0.0** (or *not installed*). A few seconds
after the start the app asks the update address whether a newer pack is out (with **Check for updates at start-up** on;
**Look for a pack update** asks now). When there is one, the box says so with its size – for example *Fresing assets 1.1.0
– new paints and coatings (240 MB)* – and **Download**:

1. Click **Download**. A bar shows the download, then the check of every file of the pack. **Cancel** stops it; nothing
   changes then.
2. The box says *Fresing assets 1.1.0 is ready: it is put in place when you start Fresing Render again*. Until then the app
   keeps using the pack it has.
3. Close Fresing Render and start it again: every file of the new pack is checked once more, then it is in place (the box
   says so once). A pack that got damaged meanwhile is thrown away and the old one stays. Files you put into the pack's
   folder yourself go along, also when a name is taken: yours becomes *name (own)*. With another Fresing Render of this install still open it waits for a later start.

Your projects keep their looks – they hold their own copies. **Use the new Fresing looks** brings the newer looks into a
project when you want them. A pack that needs a newer Fresing Render says so: update the app first. On a company PC whose
set-up brings the pack (a shared folder, or "no downloads"), the box says so and offers nothing. **Help > About** names
the pack in use.

<a id="libraries-by-address"></a>
#### Libraries by address

A company, a supplier or a partner can offer its own asset library on the web – machines, props, materials – at an
address such as `https://example.com/assets/`. **Fresing Settings > Assets** has a box **Libraries by address** at the
bottom:

<img class="panel" src="img/settings_libraries.png" alt="Fresing Settings, tab Assets, the box Libraries by address: a library with its switch, name, 4 assets, listing of 5 Dec 2026, its address, X to remove it, and + Add a library…">

1. Click **+ Add a library…**. A window asks for a **Name** (how it shows in the list) and the **Address** you were given.
2. Click **Add**. The app asks the address whether a library is there (at most 10 seconds, in the background; online
   access must be on). A wrong address gives one plain line and adds nothing; what you typed stays for the next try.
3. Once added, the row shows the name, the address and *N assets, listing of 5 Dec 2026*. The pictures come in the
   background; an asset downloads the first time you use it.

Each row has a switch (off: the library is left out and nothing is fetched for it) and an **X** to remove it (it asks
once; what it downloaded stays on this PC). **Without internet** a row says *offline – N on this PC*: what was downloaded
before still works, and no "Internet Access Required" window ever comes up. The list is kept in the app's own file, so
it comes back even when Blender's preferences are lost. In the **Client view** the box shows the facts only.

**Blender's own "Online Essentials" library is switched off** the first time the app starts (once per user – switch it on
again in Blender's Preferences > File Paths > Asset Libraries if you want it; the app then leaves it on). Without that, a
start without internet or behind a company firewall showed a red line *Could not read asset listing "Online
Essentials"*. A company can switch the libraries you add off for everyone and give everyone its own libraries in its
set-up file ([Assets in a set-up file](#setup-assets)); its own rows show a lock and the badge **Company** and have no X.

<a id="add-my-own"></a>
#### + Add my own… and Keep…

**+ Add my own…** – the **+** beside the photo picker in 5 Scene & Render > Background & surroundings (Background
**360° photo**) – puts a file of your own into your library in one go:

1. Click **+**. A file window shows `.exr`, `.hdr` and `.blend` files.
2. On its right, **Put it in**: **Mine** (your own folder), or **Department** / **Company** when your organisation has
   such a folder and you may write to it.
3. Pick the file and click **Add my own…**. A photo goes to your 360° photos and shows in the photo list at once with
   the badge **Mine**; a `.blend` goes to **Environments** (one collection) or **Props** (objects) – when it fits both,
   one question asks which.

Each item gets a folder of its own named after the file (the same name twice becomes *name (2)*: nothing is ever
overwritten), with an `asset.json` beside it that says it is your own. A `.blend` brings the pictures that lie beside it
along; when it uses pictures that are not found, it is not added and one line says so – pack them in Blender first
(File > External Data > Pack Resources). A picture you then use carries its facts into the project (where it came from,
its licence), so the check before a project leaves the PC knows it.

**Keep…** does the same for an asset of a [library by address](#libraries-by-address) that is on this PC: it copies it
into your folder of its kind with an `asset.json` that names the library, the author and the licence – so it stays
usable offline, after a restart and when the library drops it ("no longer online (kept, still usable)"); when the
library has a newer version, the picker says "newer version online – Update". Nothing is ever deleted from your
folders. **Keep…** is in the [Assets window](#assets-window), on the right under a picked library item.

<a id="travel-check"></a>
#### Before it leaves your PC: the travel check

Some assets may not be passed on: a model whose licence says so, a Blendkit model under its Royalty Free licence in a
public page, or an asset nobody knows the licence of. Before a file leaves your PC the app looks at what came from a
library and lists those:

- **Web 3D model > Export…** – the page is public: it lists assets whose licence says no, Blendkit Royalty Free models,
  and assets whose licence is unknown ("unknown – check its licence").
- **File > Save Copy…** – the copy you send, e.g. to a client: it lists only assets whose licence says no. A Blendkit
  Royalty Free model may go to a client as part of the project (Blendkit's terms) – one line in the message says so.

When something is listed, one window shows it ("These 2 Blendkit models may not be put in a public web 3D page") and
asks what to do:

1. **Leave them out** – they are not in the page or the copy. A look or a picture becomes a plain grey; a 360° photo
   stays out of the page (the page draws its own sky).
2. **Replace by a grey box** – a plain grey box stands where each model stood.
3. **Export anyway (your responsibility)** – everything goes in as it is.

Click **Go on**: the export or the copy goes on as always. Your open project never changes – what was left out is back
as soon as the file is written. When nothing in the project came from a library, there is no window and no wait (on a
model of 11,000 parts the look takes a few milliseconds).

What it looks at: only what the asset libraries wrote down – the facts each asset carries into the project (where it
came from, its licence; see [+ Add my own… and Keep…](#add-my-own)) and linked `.blend` files that lie in a library's
download folder or beside an `asset.json`. Your own models, Fresing's looks and CC0 assets are never listed. It does not
upload, report or ask anything on the internet. A background render or the render queue has nobody to ask: it exports
as it is.

<a id="make-a-library"></a>
#### Make a library for Fresing Render

For a company or supplier that wants to offer its own assets:

1. Put each asset in a `.blend` file of its own, with its pictures packed inside (File > External Data > Pack
   Resources), and mark it as an asset (right-click > Mark as Asset). Fill in its **Author**, **License** (for example
   `CC0-1.0` or `CC-BY-4.0`) and **Copyright**. The app also reads these custom properties when they are there:
   `fr_kind` (prop, material, world …), `fr_size_m` (width, depth, height in metres), `fr_licence_url` and
   `fr_pass_on` (may a project with it be given to a client).
2. Put the files in one folder and run Blender once on it: `blender -c asset_listing generate <folder>`. It writes the
   listing (`_asset-library-meta.json` and the folder `_v1`).
3. Open `_asset-library-meta.json` and change its name **"Your Asset Library"** (what Blender writes) to your library's
   name – the app shows it.
4. Put the whole folder on any web server that serves plain files (https), and send the folder's address. Run step 2
   again after every change.

<a id="use-new-looks"></a>
### Use the new Fresing looks

A project keeps the looks it was made with: installing, updating or removing the pack, opening the project or a model
update never changes them. **Use the new Fresing looks…** changes them when *you* choose. It is in the **Fresing** menu,
on **Fresing Settings > Assets** (under *This project*) and, as a one-line hint at the bottom of **3 Looks**, whenever a
project made with the built-in looks is open and a pack is on this PC (or a newer pack version is there).

<img class="panel" src="img/use_new_looks.png" alt="Use the new Fresing looks: the two pictures and the list">

The window shows two small pictures from the project's camera – **Now** and **With the new looks** – and the list of
what changes: the **groups** whose look the pack has, the **world**'s light picture, the **environment** and **props**,
or for a project that already uses the pack "**3 looks have a newer version**". The pictures take a few seconds; they
are made from a copy of the project, so the project itself does not change while you look.

- **Cancel** changes nothing.
- **OK** first saves a backup of the project (as **Fresing > Restore a backup…** shows), then changes it. Every group
  keeps its own colour, wear, rust, Adjust and finish settings. **Ctrl+Z** brings the old looks back in one step.
- New groups follow the project from then on: they get the pack's looks.
- With no pack on this PC, or with the switch on the Assets page unticked, the button is greyed and its tooltip says
  why. In the **Client view** it is not offered.

<a id="blender-editors"></a>
### Blender's Outliner and Properties (hidden)

The 3D view reaches the right edge of the window: Blender's **Outliner** (its list of objects, top right) and its
**Properties editor** (below it) are hidden in every project – also in one saved with them. Fresing Render does not
need them: the Fresing tab has the parts tree and every setting the app uses. They are for users who know Blender.

- **Fresing > Show Blender's editors** brings both back at the right of the 3D view (Outliner on top, Properties
  below, Blender's usual width). The same entry then says **Hide Blender's editors**.
- Your choice is kept: every project you open, the Learning hub and the demo follow it, also after a restart (it is
  stored in Blender's settings folder, not in the project).
- In the **Client view** they are always hidden and the entry is greyed; **Full access** brings back what you chose.
- Only the Outliner and Properties editor right next to the 3D view are hidden. A layout you split yourself stays.

The side panel is **solid**: it no longer lets the 3D view shine through, so its texts and boxes stay readable on a
light background. (The app switches Blender's preference **Region Overlap** off once. You can turn it on again in
**Edit > Preferences > Interface > Editors > Region Overlap**; the app keeps your choice.)

<a id="quiet-window"></a>
### A quiet window: what is hidden and how to get it back

Fresing Render runs inside Blender, a program for modelling and animation. The parts of Blender that edit a model
are hidden, so the window shows only what you need to look at your model and make pictures:

<img class="wide" src="img/quiet_header.png" alt="The 3D view's header in the quiet window: View, shading, Make">

- **The 3D view's header** has the **View** menu, gizmos, overlays, X-ray and the shading buttons (Solid, Material,
  Live preview) and the app's own **Make** button. Blender's **Object Mode**, **Select**, **Add** and **Object** menus
  and its modelling settings (orientation, pivot, snapping, proportional editing) are not drawn – they were about
  460 px of the header (measured on the 1,800 px test window).
- **The tool row** under the header (select-box buttons, Options) is off.
- **The top bar** has no **Scene** and **View Layer** fields on the right.
- **The start-up screen** shows the app's own lines: **New project**, **Open…**, **Recover Last Session**, your
  recent projects, **Open the Learning hub**, **Demo project** and **User guide**. Blender's templates and web links are
  not shown.
- **File > New** (and **Ctrl+N**) offers only **New project**: a new project starts exactly like the app does –
  millimetres, Cycles and the app's layout. (Blender's **General** template opened in metres with another render engine.)
<a id="quiet-menus"></a>
- **The top-bar menus** hold what the app uses:
  - **File**: **New project**, **Open…**, **Open Recent**, **Revert**, **Recover**, **Save**, **Save As…**,
    **Save Copy…**, the app's **Import STEP…** and **Import mesh model…**, **Quit**. Blender's Link, Append, Data
    Previews, its own Import / Export lists, External Data, Clean Up and Defaults are not shown. (The Client view has its
    own, shorter File menu.)
  - **Edit**: **Undo**, **Redo**, **Undo History** and **Fresing Settings…** – no Rename, Batch Rename, Blender's
    Preferences or Menu Search (<kbd>F2</kbd>, <kbd>Ctrl</kbd>+<kbd>F2</kbd>, <kbd>Ctrl</kbd>+<kbd>,</kbd> and
    <kbd>F3</kbd> do nothing either: Menu Search finds every one of Blender's menu entries – Add a cube, Delete … – and
    in the Client view it could change the locked project). <kbd>F4</kbd>'s file menu has New, Open and Open Recent.
  - **Render**: the app's **Render Image** (the blue Render image button, <kbd>F12</kbd>), **Render Animation** (the
    selected animation through the render queue, <kbd>Ctrl</kbd>+<kbd>F12</kbd>), **Render Queue…** (Make's queue window)
    and **View Last Render** (<kbd>F11</kbd>). **Render Animation** and <kbd>Ctrl</kbd>+<kbd>F12</kbd> start only that
    animation: jobs already waiting in 7 Render queue stay waiting (a queue that is already rendering takes it in its
    turn). In **Full access** the Render menu, <kbd>F12</kbd> and <kbd>Ctrl</kbd>+<kbd>F12</kbd> are the app's too;
    Blender's own render (Render Image, Render Animation, View Render … with the scene's own settings, nothing saved
    by itself) is in the sub-menu **Render > Blender** at the bottom.
  - **Window**: **Toggle Window Fullscreen**, **Show Status Bar** and **Save Screenshot…** – no new windows and no Next /
    Previous Workspace.
  - **Help**: Fresing's lines as before; Blender's own (Manual, Support, User Communities, Release Notes, Report a Bug,
    Save System Info …) are in the sub-menu **Blender** at the bottom.

  <img class="wide" src="img/quiet_menus.png" alt="The File, Render, Window and Help menus in the quiet window">

- **The side panel** shows only the **Fresing** tab: Blender's tabs Tool, View, Animation, **Item** (also while a part
  is selected) and glTF Variants are hidden. A tab of another add-on you installed still shows.
- **No "Adjust Last Operation" box** at the bottom left of the 3D view after a button (picking a workspace, Build & play
  …): it only offered the same choice again.
- **After a render** (the blue **Render image** button or <kbd>F12</kbd>) the picture shows whole, fitted into its
  window, and the window's top row says what was saved: **Saved: <file name>** (or **Not saved** and why, with
  **[Save picture…](#save-picture)**), **Open**, **Show in folder**,
  **Close** (and **View** / **Fit** to zoom) – in a narrow window as icons only, so every button stays whole. Blender's
  slots, view layer, passes and its *Frame / Time / Mem* line are not shown.
- **No text over the 3D view** (Blender's *Camera Perspective* and *(1) Scene Collection | <part>*), and no
  *Anim Player* in the status bar while an animation plays (**Space** stops it). Full access shows them again.

<img src="img/quiet_splash.png" alt="The start-up screen with the app's own lines">

**To get it all back:** **Fresing > Show all of Blender**. It switches the project to the workspace **Full access**:
Blender's menus (also its full File, Edit, Render, Window and Help menus), tools, workspace tabs, side-panel tabs, the
Scene and View Layer fields, its start-up screen and File > New list come back at once. Nothing in your project is changed. The entry then says **Back to the Fresing window**: it hides them
again and puts the project back in the workspace it was in before – and the window back in the app's layout, also
when you picked one of Blender's own tabs (Animation, Modeling, Shading …) meanwhile, with the app's editors: a
Graph Editor you put in the timeline's place is the timeline again. Picking **Workspace > Full access** at the
top of the Fresing tab does the same; leaving it hides everything again.

- In the **Client view** the entry is greyed (Workspace > Full access unlocks the project first).
- If you are in Blender's **Edit Mode** (or another mode) when you go back, the header stays Blender's own until you
  are in Object Mode again, so you never lose the menu that gets you out.
- Switching is no undo step (as Blender's own workspace tabs): <kbd>Ctrl</kbd>+<kbd>Z</kbd> after it undoes your
  last change to the model and leaves the window as it is.

<a id="blender-switch"></a>
### The Blender switch at the top right

<img class="wide" src="img/blender_switch.png" alt="The right end of the top bar: the pill Fresing Render | Blender, the Fresing Render half green; below it in all of Blender, the Blender half green after Scene and View Layer">

If you know Blender and switch often, turn on **Fresing Settings > Look > Show the Blender switch** (or tick **I
already know Blender** in the [first-start set-up](#first-start)). A pill **Fresing Render | Blender** then sits at the
right end of the top bar, in every workspace and in all of Blender. The green half is where you are:

- Click **Blender**: the green slides across (150 ms) and all of Blender shows – exactly as **Fresing > Show all of
  Blender**.
- Click **Fresing Render**: the green slides back and the Fresing window returns, in the workspace you were in.
- In a narrow window (1920 px with Windows' display scaling at 125 %) it reads **Fresing | Blender**.
- It is not shown in the **Client view**, and it is off by default: then nothing is drawn there. **Fresing > Show all
  of Blender** always works, with the switch or without it. Your choice is kept for you (not in a project).
- The green follows the [app colour](#colours). The switch costs the same on a model of 11,000 parts as on a small
  one: about 2 ms (measured on the 4-core test machine).

<a id="keys-and-right-click"></a>
### Keys and the right-click menu

Blender has a key for almost everything, and a few of them delete or change your model in one press. Outside
**Full access** those keys do nothing to the project; the status bar at the bottom says *"That is a Blender key –
Fresing > Show all of Blender gives you Blender's keys"*:

- **Shift+D**, **Alt+D** (copies), **Ctrl+J** (join), **Ctrl+P**, **Alt+P** (parent),
  **Ctrl+A** (apply), **M**, **Shift+M** (collections), **Shift+A** (add), **Ctrl+H**, **Ctrl+0 … Ctrl+5**, **Tab**,
  **Ctrl+Tab** (Edit Mode and the other modes), **Ctrl+Page Up / Page Down** (Blender's workspaces) and **I**,
  **Alt+I**, **K** (keyframes – they would mix with the keys Build makes), **F2** and **Ctrl+F2** (rename, batch
  rename), **Ctrl+,** (Blender's Preferences – the app's own settings are in **Fresing Settings**), **F3** (Blender's
  Menu Search: it reaches every one of Blender's menu entries), **Shift+F1 … Shift+F12** but **Shift+F5** (they turn
  the main view into another of Blender's editors), **Ctrl+G** (new collection), **Ctrl+L** and **Shift+S** (Blender's
  link and snap menus) and **F9** (Blender's Adjust Last Operation).
- **F11** shows the last render once something was rendered; before that it says *"No picture yet in this session: F12
  renders one"* (Blender opened an empty picture window).
- **Delete** and **X** (also with Shift) open the app's **Remove** window for what is selected: it lists what goes,
  and nothing is lost until you click Remove ([Remove](#remove-model)).
- **Ctrl+C** copies what is selected and **Ctrl+V** pastes a copy beside it, with its joints and mechanisms
  ([Copy and paste](#copy-paste)).
- **These stay:** **G** / **R** move and turn what is selected ([Moving and turning parts](#moving-parts)), **H** hides the selected part, **Alt+H** is the app's Show all and brings back every part that Hide took away, **A** selects all, **Home** and the
  number pad move the view, **Z** and **Ctrl+Space** for the shading and a bigger view, **Space** plays, **Ctrl+Z**
  undoes, **Ctrl+S** saves, **Ctrl+O** opens.
- **Ctrl+Z while you click in the view** (a pin, a point, the work zero, a nozzle, a lift point, where a crane goes, a
  path's dots): the clicking ends first, then the undo runs. What the clicking already did – parts picked, a decal or
  a crane moved, points added – is one step, and that step is what Ctrl+Z takes back; **Ctrl+Shift+Z** brings it
  back. When it had done nothing yet, Ctrl+Z undoes the step before it, as always. In the **Client view** H, Shift+H and
  Alt+H hide in the view only (the part under the mouse), and Space does not play ([Client view](#client-view)).
- **F12** renders a picture with the app – the same as the blue **Render image** button. **Ctrl+F12** renders the
  animation picked in 6 Animation in the background, as Make's **Render animation** does – only that job starts; jobs
  already waiting in the queue stay waiting. Both stay the app's in **Full access** (Blender's own render: **Render >
  Blender**).

**Right-click on a part** in the 3D view: the part becomes the selected one (as a left click makes it – with the pick
mode "Subassembly", its subassembly) and a short menu titled **Fresing** opens:

<img src="img/view_right_click.png" alt="A right-click on the boom: Find in, Zoom to it, Hide, Show only this, Add a label here, Add joint here, Unlock so it can move, Move / turn, Copy, Remove">

- **Find in ›** – every place the app knows this part, one click to its row ([Find in](#find-in), below).
- **Zoom to it** – the view fills with that part (the camera does not move).
- **Hide**, **Show only this** – as the buttons in 2 Structure; **Show all** appears when something is hidden.
- **Add a label here** – a label that points at the spot you right-clicked; type its words in 6 Animation > Labels.
- **Add joint here…** – Add joint starts with this part: click its pivot (a hole, a shaft or a flat face) next.
- **Unlock so it can move** – unlocks the part's subassembly, so **G** moves it and **R** turns it
  ([Moving and turning parts](#moving-parts)); once unlocked the entry reads **Lock in place**.
- **Move / turn…** – [Place](#place) in a window of its own: X / Y / Z, turns, steps, Put on the floor.
- **Copy** – remembers the part's model, subassembly or parts (what is selected); **Paste here** – once something
  was copied – puts a copy of it where you right-clicked ([Copy and paste](#copy-paste)).
- **Remove…** – the window that lists what goes with it ([Remove](#remove-model)).

**Right-click on empty space:** **Zoom to all** (the whole model, as Home: the sea and the hall are left out) and **Show all** (and **Paste** once something was copied: the copy goes
beside the original). In the **Client view** the menu has only Zoom, Find in (when a list it shows holds the part), Hide, Show only this and Show all (no Move / turn…, no Copy, no Remove…) – and its Hide only hides in the view: renders, the built animation and
the project stay as they are, and leaving the Client view shows those parts again.

<a id="find-in"></a>
#### Find in – where is this part used?

Point at **Find in ›** in the right-click menu: a short list opens beside it with every place the app knows the part,
in sections:

<img src="img/view_find_in.png" alt="Find in on the crane's boom: Structure, its paint group, the joint that moves it, a sorting rule and an animation step">

- **Structure** – its row in 2 Structure, and the sub-assemblies above it (*… › BOOM.ASM › BOOM*).
- **Paint group** – the group that paints it in 3 Looks.
- **Painted faces** – the face groups painted on some of its faces (*4 faces · Red*); a click picks that group and the
  view shows only those faces.
- **Joints** – the joint that moves it (*Boom – moves it*) and the joints further up that carry it (*Slew – carries
  it*); mechanisms too.
- **Other lists** – every other list it is in, with the list's name first: *Welds · W12*, *Hoses · Hose 1*, *Labels ·
  Boom tip*, *Steps · Boom up › Turn* …

A click on a line opens its panel in the side panel (and the panel or fold above it), picks the row and shows the row's
parts in the view, as a click on the row itself does; the status bar says where it went (*"Boom: picked in 4 Motion ›
Joints"*). A part in more than 12 places shows the first 11 and **All n places…**, which opens a small window with
every place and a filter box. A list the workspace hides is greyed: its tooltip says *"In <panel> – not in this
workspace"*. In the **Client view** Find in lists only what the Client view shows. A part that is in no list says
**Not in any list**.

**Blender's keys and menu back:** **Fresing > Show all of Blender** (or Workspace > Full access) gives every key but
F12, Ctrl+F12 and Alt+M and Blender's own right-click menu back at once; **Back to the Fresing window** takes them away again. If you moved one of
these actions to another key in Blender's Preferences, that key is not swallowed: only the keys above are.

<a id="keys"></a>
### All keys in one list – change Fresing's own

**Fresing > Keys…** (also at the end of **Help**) opens Fresing Settings on its tab **Keys**: every key and mouse
action of the app, in five groups – **Move the view** (turn, pan, zoom with the mouse and a touchpad, the number pad
views, Home), **Select**, **Fresing's own keys**, **Blender keys that still work** and, greyed, **Blender keys that do
nothing outside Full access** ("works in Full access"). Each row says what the key does and where it works. Type in the
search field at the top (for example *render*, *F12* or *hide*) to see only the rows that hold it.

<img class="panel" src="img/settings_keys.png" alt="Fresing Settings, tab Keys: the search field, Print key sheet and the groups of keys">

**Change one of Fresing's own keys:** click its key (for example **F12**) – it reads *Press a key…* – then press the
new key, with Ctrl, Shift or Alt if you like. It works at once and is kept over a restart (in the app's settings file,
like every other setting). **Esc** or a click elsewhere leaves it as it was.

- A key that another Fresing key already has is refused, and the line under the group's title says which one.
- A key Blender uses for something in the 3D view is taken, with a warning naming what Blender does with it: outside
  Full access your Fresing key wins; in Full access the key is Blender's again.
- The round arrow beside a changed key puts it back; **Reset all** puts all of them back.
- The right-click menu and **G** / **R** / **S** cannot be changed: they are Blender's own moves with a check first.

<img class="panel" src="img/settings_keys_changed.png" alt="Fresing Settings, tab Keys: Measure changed to Ctrl+Alt+K, the line that says so and the round arrow to put it back">

**Print key sheet** makes one A4 page with every key – your changed ones marked "yours" – and opens it in your web
browser: print it there or save it as a PDF.

**Blender's own key settings** opens Blender's Preferences > Keymap. That is Blender's list: it changes Blender's keys
(used in Full access), not Fresing's. It works only in **Full access**: in every other workspace the button is greyed,
as Edit > Preferences is hidden there (Fresing > Show all of Blender, or in the Client view Workspace > Full access).

<a id="saving"></a>
### Saving a project – its name

- **The first save of a new project** (**Ctrl+S**, **File > Save** or **File > Save As…**) opens the file browser with
  the name already filled in: the name of the **first model you imported**, without an Inventor version such as " v8"
  and without its file ending (characters Windows does not allow in a file name become "_"). It opens in the folder
  of that model's STEP file (no model file there: your Documents). A model that comes with the app (a learning set, a lesson, a sample) is named after the set ("Test crane") and proposed in your **Documents > Fresing Render** folder, never inside the app's own folder. Nothing imported yet: **Untitled project**. Change
  the name or the folder if you like, then **Save As**.
- **Save As… on a saved project** (**Ctrl+Shift+S** or **File > Save As…**) opens a small box with the name and **(1)**
  – the next number free in the project's folder: (2), (3) …; a project called "Crane (1)" proposes "Crane (2)". The
  name is already selected: type a new one over it, or keep it, and press **Save** (or Return twice). The **folder** field under the name
  shows where it is saved; its folder button picks another folder, and **Save** then saves there – once. A name that is there already is never overwritten: the file
  browser opens so you choose. The project then goes on under its new name; the old file stays as it was.
- **A saved project keeps its name:** Ctrl+S saves it where it is. The app never renames it.
- **Setting:** Fresing > Settings… > **General** > **Name of a new project**: **First model's name** (standard) or
  **Leave empty** (the browser opens without a name and you type one). Kept over a restart.
- The backups of a project you never saved carry the same name (below). Blender's own auto-save (File > Recover >
  Auto Save) keeps its own names – a number, not the project's name: Blender does not let an add-on choose it.
- In the Client view only Save is there (Save As is off).
- **New project, Open or Quit with changes not saved** asks first: see **Save changes before closing?** below.
- **A new empty project** greys sections 2–8 in the tab row; a line under the tabs says "Import a model first – 1
  Import". The top row of 2 Structure shows the model's name as 1 Import names it ("Crane A").

<a id="close-ask"></a>
### Save changes before closing?

**New project**, **Open** and **Quit** (File menu, the splash) ask this when the project has changes you have not saved:
**Save** saves (a project that has no file yet opens the save browser with the model's name – never "Untitled.blend")
and then goes on to what you asked for; **Don't save** goes on without saving; **Cancel** stays where you are.

<a id="backups"></a>
### Automatic backups – your work is saved every few minutes

While you work, Fresing Render saves a **backup copy** of the open project every **5 minutes** – only when something
changed since the last backup or since you saved. Your project itself is not touched: its name, its "not saved yet"
mark and Ctrl+Z stay as they were. The bottom line of the Fresing tab says **Backup saved 14:35**.

- **Where:** in a folder **Backups** next to the project file, named `<project> backup 2026-11-20 14-35.blend`. A
  project you never saved gets its backups in **Documents\Fresing Render\Backups\Unsaved projects**, named after its
  first model (as its first save would be – see [Saving a project](#saving)); with nothing imported yet "Unsaved
  project" – always on this PC, also with a backup folder of your own (below). When the folder
  next to the project cannot be written (a read-only network folder), they go to
  Documents\Fresing Render\Backups\Projects\<project> … and the app says so once; the same when a colleague has
  the project open (their backups next to it are theirs: not offered to you, not cleaned by you) or when the path next
  to the project would be too long for Windows. When OneDrive keeps your Documents folder, it uploads these backups
  too.
- **How many:** the **last 5**, plus the **newest one of each of the last 7 days**. Older backups are deleted; the
  app deletes only files with exactly that name pattern – nothing else in the folder, never the project.
  What a **Save** or a **Restore** put aside (labels **before Save**, **before Restore**) does not count among these: the
  newest few of each stay for the kept days as well.
- **When not:** in the **Client view**, while a render, the render queue, a clash check, a web 3D export, a House bake,
  a cable re-bake, an import or the animation is running (it tries again half a minute later), and when the disk has
  less than twice the project's size free (said once).
- **Fresing > Restore a backup…** lists this project's backups (time, size, **newer than your saved project**).
  **Restore** first saves your current work as a backup marked **before Restore**. If it cannot save that copy,
  it stops. Then it opens the chosen backup as a check, out of sight (a few seconds, longer for a big project): a
  backup that does not open is refused with a message and your project stays as it was. Otherwise the backup replaces
  the project file and opens; the project file as it was last saved is kept as well, when it is not the same as your
  current work. **Not while saving is off:** in a project opened read-only, one a colleague has open or one from a
  newer Fresing Render, Restore says why and changes nothing. The same for a backup that a newer Fresing Render made.
  The folder button shows the backup in its folder. For a project you never saved, look for **before Restore** in
  **Documents\Fresing Render\Backups\Unsaved projects**. The chosen backup opens as a new file in
  Documents\Fresing Render\Recovered projects. Its first **Save** (Ctrl+S) asks where
  to keep it, as for a new project; until then its pictures and videos go where a new project's go, never next to
  the recovered copy.
- **A question when you open a project:** when its newest backup is newer than the saved file (Blender or the PC
  stopped before you saved), a small window asks: **Open the backup** or **Cancel** (keeps the saved project; the
  backup stays in Restore a backup…). At the start of the app, work that was never saved (from the last 24 hours) is
  offered the same way. **After a sudden stop** (the app killed, the PC switched off) the start also offers the project
  that was open then, with its newer backup: **Work that was not saved** – one question with both choices when there
  is also unsaved work; Open puts the chosen one back, the other stays in Restore a backup…. When Blender's own
  autosave of that session is newer than the app's last backup, the question says so in one line – **Fresing Render
  closed by itself at 08:08 – your work from 08:08 is here** – and opens that copy. A backup is asked about
  once per start. When the welcome or What's new shows, the question waits until it is closed.
- **Recover Last Session** on the start screen opens Blender's own copy of the last session when the app was closed
  the usual way; after a crash (no such copy) it opens the newest autosave or backup of that session instead and says
  which, in one line. Work that was never saved opens as a new file: its first Save asks where. So does a copy that
  does not say for certain which project it holds – it is never written into the project you had open last. Work that
  is open and not saved is kept as a backup first, and the line names that file. A damaged copy is passed over for the
  next one. What it opens counts as not saved: closing asks. Blender's own
  **File > Recover > Auto Save** works too – the file it opens also asks where at its first Save.
- **Settings:** Fresing > Settings… > **Backups**: the switch (on), **Every
  (minutes)** 1–30 (a value set earlier above 30 is read as 30), **Keep the last** 1–50 and **One a day for (days)** 0–60. The box shows how much room this
  project's backups take. A big project (the demo is about 226 MB) takes that much per backup. **Back up now** makes
  one at once.
- **A folder of your own (for a team):** **Backup folder** in the same box sends the backups to a folder you pick –
  for example a folder on the company share – instead of the Backups folder next to the project. Each project gets a
  folder of its own inside it, so two colleagues' projects of the same name do not mix. When that folder cannot be
  reached (the share is not there), the backups go to the usual place and the app says so once; they move back by
  themselves when the share is back. Leave it empty for the usual place. **A project you never saved keeps its
  backups on your own PC** (Documents\Fresing Render\Backups\Unsaved projects): a colleague never sees them, and
  their clean-up never deletes yours. The box shows where this project's backups go; opening the page writes nothing
  on the share.
- **Labels:** every backup says why it was made – **automatic** (the timer), **saved** (Back up now), **before
  Restore**, **before model update** (updating a model with a new STEP file), **before new looks**, **before app
  update** (Update without saving), **before Save** (a colleague's version: next point). The label is in the file's name, in brackets.
- **Someone else saved the project while you had it open** (they opened it, saved and closed it, or your PC slept): your
  next **Save** first keeps their version as a backup marked **before Save** and says so. When it cannot be kept, nothing
  is saved and **Save As…** is offered. **Save** and **Restore** check the contents even when the file size and
  time match. If the file server changes only the time, the next **Save** makes no extra backup.
- **NOT SAVED … is the disk full?** – the project could not be written whole. The message says whether the
  file is as it was before, and where your work was kept instead: as a backup in Documents (**Restore a backup…** lists it); make room and save again, or use **Save As…**. After **Save changes before closing?** the
  app then stays open with your work. A backup that cannot be written whole is not kept, and the older ones stay.
- **After a sudden stop** the question tells you how old the newest backup is ("from 14:35 (3 min old)").
- Open a backup only through **Restore**: a backup keeps the project's own links to its files (cache, pictures), so
  opened straight from the Backups folder it may miss them. Opened that way, its first **Save** asks where to keep it
  (its project's folder is filled in); nothing is saved into the backup itself.

<img class="panel" src="img/backups_window.png" alt="Fresing > Restore a backup…: this project's backups with their time and size, Restore and a folder button">

Blender's own auto-save (File > Recover) still works as before.

<a id="first-start"></a>
### First start: the set-up

The first time the app starts on a PC (in a new settings folder) a window **Set up Fresing Render** opens – instead
of Blender's own first-start window (language, keys, theme), which no longer shows: the app sets Blender's keys and
theme itself and saves them. Six steps, a step bar on top (click a number to jump), **Back** and **Next** at the
bottom, and **Skip set-up** at the top right on every step. What you choose is kept as you go; every choice is also
in **Fresing > Settings…**.

1. **Welcome** – what the app is for, **Light or dark?** (Dark, Fresing Light or Follow Windows – the same three as in
   [Look](#colours); it changes the app at once and you can change it any time) and the **language**. Fresing Render's own buttons and texts are in English;
   Nederlands or Deutsch changes only Blender's own menus under them.
   <a id="text-size"></a>On a screen **wider than 2000 px** it also asks the **text size**: **100 %**, **125 %** or
   **150 %**. The side panel changes at once, so you see how it reads; it sets Blender's Resolution Scale and keeps it for
   the next start (change it later in **Fresing Settings > General > Text size**, which has the same three buttons). If you had the app before, a small window asks this
   once after the update – only on such a screen and only if you never changed the scale yourself.

   <img class="panel" src="img/first_setup_welcome.png" alt="Set up Fresing Render, step 1 Welcome: what the app is, the language, Back and Next">

2. **Your work** – tick what you do (CNC & machining, Offshore & cable laying, Product design & R&D, Lifting plans,
   Education & training, Sales / presentations, Animation, Just pictures of my models, Looking at models others
   made, Welding and fabrication, Making machines move, Videos of machines, Houses from House Planner).
   <a id="joined-workspace"></a>It sets the **workspace new projects start in**: no tick – **Essentials**; one tick – that kind of work's
   own workspace; two or more – **one workspace with just those kinds joined**, named after them ("Sales + Animator") and
   saved as your own workspace (change it later with the Workspace switcher). The project that is open switches with it while it is still the
   empty start project (the line under it says "This project (still empty) uses it already"); a project with a model
   in it keeps its own workspace and the choice is for your next new project. The Learning hub then opens on the
   chapter of your work (CNC opens Machining) – the line under the ticks names it; a family whose stops sit inside a
   chapter says which ones (Lifting plans: Motion, the Lifting stops). Your ticks stay on this PC. **Back** and **Next** stay at the same
   place on every step, also when you tick a box. Under the ticks, **I already know Blender** turns on the
   [Blender switch](#blender-switch) at the top right (off unless you tick it; Skip set-up leaves it off; change it any
   time in Fresing Settings > Look).

   <img class="panel" src="img/first_setup_work.png" alt="Step 2 Your work: nine ticks and the workspace new projects start in">

3. **Your PC** – a second Blender in the background looks at your PC (the first lines of the PC check: the graphics
   card, which card draws and renders, the test crane imported and one picture rendered on the card – about 20
   seconds to a minute). Then in plain words: graphics card found or not, what renders on, how long the picture
   took, who draws the window (the graphics card, or the processor when there is none – the 3D view is then slower),
   the processor and memory, a suggestion for **Live preview** (set for you) and the render quality, and a red
   line when big models will be slow on this PC. You can go on while it looks.

   <img class="panel" src="img/first_setup_pc.png" alt="Step 3 Your PC: no graphics card found on the test machine, renders on the processor, the suggestion and a red line that big models will be slow">

4. **Your company and your folders** – a Fresing **set-up file** (`.frsetup`) from your company, department or a
   colleague: one your IT put next to the approved version is found by itself; else **Open set-up file…** or drop
   it on the window. With one, **Different from standard** lists what it sets. Then your **STEP models** folder
   (**Add my STEP models folder…**: it goes above the ready-made, empty Library folder, so **Import STEP…** opens
   there) and **where renders go** (standard: next to the project, in a folder Renders; **Choose a folder…** makes a folder of
   your own – a team share – the place renders go to).

   <img class="panel" src="img/first_setup_company.png" alt="Step 4 Your company and your folders: the set-up file in use and what it sets, your STEP models folder, where renders go">

5. **The Learning hub** – **Make it now** makes it in the background (the card in the main window shows how far it
   is; go on with Next meanwhile), or later with **Fresing > Open the Learning hub**.

   <img class="panel" src="img/first_setup_hub.png" alt="Step 5 Learning hub: Making the Learning hub, project 1 of 54, go on with Next meanwhile">

6. **Done** – with **Houses from House Planner** ticked, **Open a House Planner scene** (blue; with other ticks too,
   **Import your first STEP…** under it), else **Import your first STEP…**, **Open the Learning hub** (greyed while it is being made) or **Open the
   demo project** (**Make the demo project…** when it is not made yet), each closing the set-up. **Save my set-up as
   a file…** writes your folders and settings into one `.frsetup` file for a colleague. **Close** just closes it.

   <img class="panel" src="img/first_setup_done.png" alt="Step 6 Done: Import your first STEP, Open the Learning hub, Make the demo project, Save my set-up as a file, Close">

**Zoom where the mouse points.** The app switches on Blender's **Zoom to Mouse Position** once (at the first start, and
once after the update for an older install): the mouse wheel zooms towards the part under the mouse. If you switch it
off again in Blender's Preferences > Navigation, it stays off.

The window stays open until you press **Next** to the end, **Skip set-up** or **Close** (or its own ×). **Fresing >
Set up again…** runs it again any time. Closed with the window's own X or by opening a project, it opens
again at the next start where you left it (at most three starts). **Skip set-up** closes it for good. It never shows
after an update (you are set up already: What's new shows instead), in the Client view, or on a PC whose company
set-up file says to skip it (see `docs/COMPANY-USE.md`).

<a id="welcome"></a>
### The welcome window

**Fresing > Welcome screen…** shows a short welcome: what the app is for, and the Learning hub with how long making
it takes ("about 12 minutes" – measured on the 4-core test machine; once you have made the tour, the time it took on
your PC). While it is made, the time left is worked out from the projects made so far. **Open the Learning hub** makes the tour in the background and offers to open it when it is ready. (Before
0.2.235 this welcome showed at the first starts; the set-up above took its place.)

<a id="whats-new-start"></a>
### What's new after an update

The first start of a newer version (after **Update now**, or a new installer) shows **What's new in 0.2.…** – or
"What's new since 0.2.…" when you skipped versions – once, at the top of the start-up screen. **Show What's new…**
opens it:

1. **New functions** – the functions this version adds, at most eight lines: first what you meet first (workspaces,
   the Client view, the folded sections, the Fresing menu), then the newest. The line above the list says "N new, M
   better". **Better since …** is a second short list of functions that got visibly better. **Show in guide** opens
   this guide at that function. **All release notes** opens the release page with every change.
2. **The Learning hub** – "Learning hub: 2 new lesson models, 1 changed", with their names. Pick **Only the new and
   changed lesson models** (much quicker to make than the whole hub) or **The whole Learning hub**, then **Update the
   Learning hub – 1 lesson model changed** (the button names what it makes). When it is
   ready, open it: the Learning hub panel marks the new stops "– New" and the changed ones "– Changed", and says
   which test models are new or changed since the version you had.
3. **Cancel** = later: What's new stays in the **Fresing** menu (with a dot) until you open it.

It never shows after going back to an older version or installing the same version again.

