<a id="props"></a>
### Props for scale

<img class="panel" src="img/panel_5_props.png" alt="Props for scale">

Things everyone knows the size of, made in detail so they hold up in a close shot: **Person**, **20 ft
container** (ribbed walls, door bars), **Euro pallet** (two layers of taped boxes), **Safety barrier**, **IBC tank**
(1,000 litres in its cage), **Gas bottle rack** (four bottles, shoulders coloured by gas), **Tool trolley**, **Speed bump** and **Kerb stones** ([wheels feel them](#speed-bumps)). No
brand names or logos anywhere.

**Placing a prop**

1. Open **5 Scene & Render > Props for scale**. Click a prop button or **More…** to browse the library. When you add
   a prop it stands next to the machine **on the camera's side**, on the floor, facing the camera, and is selected.
   When it would be cut off – or, next to a small product, fill the picture – the camera moves back until both fit (the
   person keeps its real size). Without a camera it stands in a row along the machine's right-hand side.
2. Move it with the arrows in the view (or press G); R turns it, X deletes it. **Fit model in frame** (5 Scene &
   Render > Camera) counts the props that are shown.
3. Once you add a prop, **Show props** hides or shows them all (a saved scene remembers it). **Remove all** opens a
   confirmation to take the props out of the project.

<img class="shot" src="img/props_lineup.jpg" alt="Every prop and three people">

**A person** is a figure in work clothes, safety shoes and (if you like) a helmet and gloves – a face without
anybody's likeness. Click the person in the view and choose under **Selected person**:

- **Pose**: Standing, Walking, Pointing, Hands on a panel, Kneeling, Operator at a machine. The feet stay on the
  floor (kneeling: the knee), and the person keeps its place and turn.
- **Height**: 1.65, 1.75 or 1.85 m (top of the head, without a helmet).
- **Clothes**: Workshop (navy overalls), Offshore (orange coverall with reflective bands), Office / visitor (shirt,
  trousers and a yellow high-visibility vest).
- **Helmet**, **Gloves**, and **Look** (0–3: another skin tone and hair, so two people side by side differ).

<img class="shot" src="img/props_people.jpg" alt="The people's poses and clothes">

<a id="props-detail"></a>
**Detail** (fold): each prop has a detailed and a light version in one object. **Auto (by distance)** shows the
light one for props further than **Light beyond** (30 m) from the camera, so a quay full of props stays quick, and
the detailed one close up. **Always detailed** or **Always light** overrides it for every prop. The row below it is the prop you
clicked: its own choice wins. A tool trolley close to the camera gets an even finer shape in pictures: [From near](#close-up).

<a id="keep-open"></a>
#### Keep open: one after another

Ten vans, ten bolts, ten pallets: tick **Keep open** and you open the window once.

1. Tick **Keep open** where you choose the thing: on the page of the [vehicles](#add-vehicles), on the tabs **Props** and **Parts** of the
   [Assets window](#assets-window), and above the buttons of Props for scale, the Parts library, People, ready-made screens and stickers. It
   is one tick for all of them, and it stays as you left it.
2. Choose, then click in the 3D view. The same thing hangs on the mouse again: click the next place, and so on. **R** still turns a prop, a
   part or a vehicle, and a size you typed for a part stays for the next ones.
3. The window stays open beside the view. Pick another picture and that one hangs on the mouse.
4. **Ctrl+Z** takes the last one back and you go on placing. Each thing is one step.
5. **Esc** (or a right-click) stops; **Esc** once more closes the window.

<img class="shot" src="img/keep_open.jpg" alt="Trucks put down one after another, the page of the vehicles open beside the view">

For vehicles, tick **Each next one at random** too: each next one is another one, and what you locked stays the same.

In a project with more than 3,000 objects what you clicked waits a moment, so that the next one can hang on the mouse at once. It is drawn at its
place and goes into the project when the mouse rests for a second, or when you stop. The app is busy for a few seconds then: longer in a
very big project.

With the tick off the window closes at the first click, as before.

<a id="screens"></a>
#### Screens

A video playing on a display of your machine – an HMI panel, a control desk, a monitor – in the view and in renders.
In **5 Scene & Render > Screens** press **Add screen…** and click a flat face of a part: the screen is made as large as
fits on that face (16:9, upright, clear of holes) and plays its video from the start of the animation. A round face is
refused ("Screens go on flat faces"). On a part used several times the screen goes on every copy; tick **Only this
copy** first for one copy only.

The list shows every screen of the project; click one to open its settings below it: its video, **Shape** (16:9,
16:10, 4:3, 21:9 or your own) with the turn button for a portrait screen, **Fit** (black bars, fill or stretch),
**Glass** (matt, glossy, film, rugged cover glass, dark tint or bare), **Brightness**, what it shows **At the start**
(the video from **Start at**, at a **Speed**, looped or not; a standby picture; a still; off) and **Off**. Without a
video a screen shows a calm standby picture. A video up to 100 MB is kept inside the project, so it travels with it;
a larger one is kept beside it. When such a video is not there where the project opens (the folder was not sent
along), its screen shows the standby picture and its row says "missing": put the video back beside the project and
open it again.

<img class="shot" src="img/screens.jpg" alt="The test mill's control panel with a screen playing a machine display">

<img class="panel" src="img/panel_5_screens.png" alt="5 Scene & Render > Screens with a screen picked">

<a id="screens-shape"></a>
**Shape.** A new screen fills the largest rectangle of its face. To make it smaller, move it or give it another shape,
press **Shape in the view** under its settings: handles show on its four corners, its four edges and its middle.

1. Drag a **corner**: the screen grows or shrinks and keeps its shape (16:9 stays 16:9); the opposite corner stays.
   Hold **Shift** for any shape.
2. Drag an **edge**: only that edge moves (the shape changes). Drag the **middle**: the whole screen moves.
3. It **snaps** to the face's corners and edges and to the face's middle lines (a small ring shows it); hold **Ctrl**
   for no snap. It never leaves its face and never covers a hole: the handle stops at the border. It is never
   smaller than 20 mm a side.
4. While you drag, the bar at the bottom shows its size, e.g. "485 × 303 mm · 22.5″". **Esc** or a right-click while
   dragging puts that drag back.
5. **Ctrl+Z** takes one whole drag back. **F** makes it as large as fits again. **Enter**, or a click beside the
   screen: done.

After a drag with Shift or of an edge, the screen's **Shape** reads **Own** with its width and height in mm, so a new
video or **F** keeps that shape. A model update keeps the shape you gave it.

<img class="shot" src="img/screens_shape.jpg" alt="A screen on a door panel with its nine handles, the top-right corner lit">

<a id="screens-ready"></a>
**Ready-made screens.** No display in your model? **Add ready-made screen** (next to **Add screen…**) makes one:
- **Monitor ▸** – a *desktop monitor* on its foot, an *HMI touch panel* with a sturdy frame, a thin *wall TV*, a
  hand-held *pendant / tablet* with its emergency stop and grip, or a small *status display*. Click where it goes: on
  a table or the floor it stands on its foot facing you; on a wall or the side of a part its back lies on that face.
- **Control desk…** – a sloped console with an HMI in its top and two or three monitors on a shelf behind.
- **Video wall…** – 3 × 3 wall TVs with thin black seams, flat on a wall or on two feet on the floor.

Each is one part of its own (in the collection "Ready-made screens"; the sorting and a model update leave it alone).
Its screens are ordinary screens: pick its video, glass and brightness as above. Click it in the list to change it:
type its **Size** – "24" (inches), "610 mm" or "2 ft" – or press one of the usual sizes; it is made again in place and
keeps its videos. The list and the Screens window name it with both sizes ("Desktop monitor 24″ · 610 mm"). **Shape**
(16:9, 16:10, 4:3, 21:9), **Turn 90°** (flat on a face: landscape ↔ portrait, the picture stays upright; on its
foot: it faces the next way round), **Put elsewhere…** and the bin. A control desk has 2 or 3 monitors; a video wall
1 – 6 columns and rows and **One video over the whole wall** – off, each TV plays its own video. A video on a wall of many
TVs plays in EEVEE one frame per picture: several TVs with the same video all show the same frame, as they should.
The frame keeps its millimetres when you change the size, so a 7″ HMI keeps its sturdy edge and a 55″ TV its thin one.

<img class="shot" src="img/screens_ready.jpg" alt="Ready-made screens: the five monitor styles, a control desk and a video wall">

<a id="screens-window"></a>
**The Screens window.** **Fresing menu > Screens…** opens a window with every screen of the project, grouped by the
part it sits on. Click a screen: its picture shows what the screen shows at the frame you are on – the video's frame,
the standby picture, your still or dark glass – and its settings (video, glass, brightness, what it plays at the start)
are beside it. **View** puts the 3D view straight in front of that screen, so you can judge it where it sits. Nothing
you click in the window selects a part or moves the camera, except View.

**When.** Under a screen's settings the window shows its **When**: the Screen steps of the animation you are in
(6 Animation > Screen step), one row each – the time, then what the screen does ("0:01 Play from 0:03", "0:02 Pause").
Click the time to go there: the playhead jumps to that moment, the picture shows what the screen shows then and the
step's fields open under its row. **X** removes the step; press **Add a step at m:ss** to put a new one at the frame you
are on (it pauses a playing screen and goes on with a paused one). "**N more in other animations**" counts the screen's
steps in your other animations. Nothing shows until the animation is built: press **Build & play** in 6 Animation.

<img class="panel" src="img/screens_window.png" alt="The Screens window: When with two steps, the Pause opened">

<a id="screens-pause"></a>
**Pause the screens.** Showing a model to a customer and want to talk about what one screen shows? Open **Lead motions**
on the top bar and press **Pause the screens** (⏸): every screen of the project holds the picture it shows now, while
the time line and the model go on. **Play the screens** (▶) lets them play on with the animation, exactly as before.
It works in every workspace, the Client view too. A pause is never saved: the project always opens playing, and
**Build & play** or **Stop** lets the screens play again.

After a model update a screen moves with its part. When its face changed it stays in the list, off, with a line in the
update's report: press **Place again** and click a flat face of its part.

<a id="add-vehicles"></a>
#### Vehicles

<img class="panel" src="img/panel_5_vehicles.png" alt="Vehicles">

Vans, trucks, trailers and buses that look real from close by, with lamps that work. The app makes them itself: legal lengths and heights, no badges, and
number plates that exist nowhere.

When you frame a close view, you can see the clearance above a van’s front tyres and the gap between a diesel forklift’s front guards and the fork bars. On a container wagon, look behind the wheels for the brake rods and their levers.

1. **Add vehicle…** opens a page. Pick the **type** on top, then a **design** from the pictures – or one of the **Ready-made** ones.
2. Set its choices on the right, group by group: cab, front, axles and length, what is on the frame, the body, crane, things, wheels, paint, condition.
   Press the button of a choice and the left side shows **a picture of every option on your vehicle**; click one. The large picture follows. A greyed
   choice does not fit with the others – its tooltip says why. **Auto** lets the app work a number out. On a truck you can also change single parts of
   the front: bumper, headlamps, fog lamps, grilles, hatch, sun visor, mirrors, steps, wheel arch edges and air deflectors, each with its own colours.
3. Or press **Random**, as often as you like. **What is it for?** and **Where?** make it a builder's truck, one for a port, one that fits in a town …
   **Random: only …** in a group changes that group alone. The small locks keep what must stay. **Back** brings back the last ten steps.
4. **Place it: click where it goes.** The vehicle hangs on the mouse and stands on the ground, leaning with a slope. **R** turns it 15° (Shift+R the
   other way); beside a road of the terrain it turns with the lane. Click puts it down, Esc stops.
   With **Keep open** ticked the next one follows: [one after another](#keep-open).

<a id="vehicle-paint"></a>
**Ready paints, your own name or logo.** A concrete mixer, the refuse trucks, tanks, sweeper, gritter, mobile winch, cable-drum carrier, workshop and the like have more under **Paint**:

- **Ready paints** – cab, frame and body in colours that go together, each shown as a picture of your vehicle. Every colour can be changed after that.
- Colours of their own for parts of the body: the drum, its second colour, the hopper and chute; the container, its frames, the tail. The mixer's
  **Drum's paint** chooses the look: one colour, two colours, bands, rings, fields, a stripe that winds round, bare steel.
  A **mobile winch** and a **cable-drum carrier** have the machine in a colour of its own, when
  **The machine's colour** is **As the truck**.
- **Your logo or name** – type a name, or press **Logos…** and click the logo of a brand kit. **Stands on** says where: the sides, the doors, the rear, the
  drum (it turns with it), the water tank, the mud flaps. Only places this vehicle has are shown: a water tank that stands upright at the side has none. When a
  change takes the last place away, the logo goes to the drum or the sides, and the line under the picture says so.

**Special trucks at work.** Many bodies – refuse, vacuum, sweeper, suction excavator, feed, gas – have **Stands** under **Body**: on the road, at work or emptied. Doors and lids open with
their own choices. Two bodies work with the truck's own crane: **Glass and bottle banks** and **Refuse, with crane for underground containers**. Set **Crane** to a loader crane first, with
its boom at work and turned to 0°, then **Stands** to emptying. When the hook hangs too low or beside the hopper, the line under the picture says which height or reach it needs.

<a id="fire-trucks"></a>
**Fire and rescue trucks.** Under **Body** stand five of them: **Fire engine**, **Turntable ladder**, **Rescue truck**, **Tank engine for rough ground** and
**Command vehicle**. The truck under it changes by itself to one that suits (two or three axles).

- **Shutters**, **Footboards**, **Rear shutter** open on what a real one carries: hoses, breathing sets, a generator, cones, tools, the pump with its panel.
- **At work:** the ladder's legs come out, the ladder turns, rises and draws out, its last piece bends down; water cannons turn and rise; the light mast goes
  up; the command vehicle has a door with steps and an awning. What cannot be is refused, and the line under the picture says why.
- To see the pump, open the **Rear shutter** and look in from behind. In Close-up you can follow the red hose through the rollers to its nozzle.
- On the **Turntable ladder**, choose **At work** to extend the feet. Draw the ladder out until the top joint clears the section below it before bending
  the tip. If the cage goes too far, draw the ladder in or raise it. These limits are estimates for the picture. They cannot tell you where a real ladder is safe.
- A full **Tank engine** needs room for its crew and equipment as well as water. A larger tank can change which chassis fits.
- **Blue lights** – a bar on the cab, two beacons, lamps in the grille, along the roof and at the rear – exist on these trucks only. They light when you set the
  **Working** lamps on, never by themselves.
- **Ready paints** under **Paint**: German, Dutch and British ways of marking, and plain ones. The word on it (FEUERWEHR, BRANDWEER, FIRE, RESCUE) and the made-up
  place name can be changed.
- The crane of a rescue truck is the truck's own choice **Crane**.

**The first time takes longer.** A truck's cab or a van's body that this PC has not made yet takes about 10 to 60 seconds, a long row of different vans
a few minutes. The pictures of a van's choices also take a while the first time. The app does this beside your work: the bar at the bottom shows how far it is, **Esc** stops it. The next time the shape is there at once.

<img class="shot" src="img/vehicles_page.jpg" alt="The page: type, a picture of every body on this truck, the choices">

<a id="full-detail"></a>
**A truck in full detail.** **Quality** on the page is at **Automatic**: each vehicle is drawn as finely as its size in the picture asks for. For the one truck the
film is about press **Full detail**. Then everything stands inside the cab – floor, seats, dashboard, bunk –, the panels have both their sides, and an open door shows the real cab
behind it. What it costs stands beside the button. Vehicles that share parts share that cost, and **Automatic** takes it away again. Trucks, metro cars and trams have it. Under **Condition**, **Driver's door open** opens the door; under **Cab**, **Steering wheel** puts it on the right.

**Vehicles in a film.** When you build the film, **Automatic** looks at the whole camera move. If the camera comes close even once,
the vehicle keeps its near shape for the entire film. A vehicle that stays far away can use a lighter copy with the same paint and lamps.
This keeps wheels and mirrors from changing shape in the middle of a shot. A long lens or a larger picture can keep detail from farther away.
The same rule applies to boats at their normal setting. Build again after changing the camera move or picture size. Vehicles saved without
the extra shape keep their old distance settings.

**Inside the cab.** Choose **Full detail**. In **Whole cab** pick **Work truck**, **Comfort** or **Show truck**.
The choice covers the driver's place, seats and belts, floor and roof, sleeping area and the fittings behind the panels.
To mix them, pick a set for one part. For example, choose **Comfort** for the cab and **Show truck** for the driver's seat,
then choose its upholstery and belt colour. Choosing another whole set clears these individual changes.
**Automatic** keeps the choices for the next time you press **Full detail**.

Under **Cab**, **Steering wheel** moves the driver's place to the other side. The accelerator stays to the right of the brake.
The gauges and second screen show example readings. Try the dipped beam and the position lamps at night.
In a sleeper, choose the curtains, beds, drawer and cooler. The roof height determines whether there is an upper bed.
Look behind the service hatch for the pipes and wiring, inside the doors for the window lifts and under the steps for their brackets.

Under **Personal things** choose **A few**, **Lived in** or **Full**. Change **Arrangement number** to try another layout.
Use **Add accessories** to put individual things where you want them. The page tells you if a place is full.
Fit up to four **Windscreen name plates**. Choose the lettering and finish for each. The letters shrink to fit long names.
Typed names stay in the project. Saved presets use invented names. The plates and personal things stay in place when you change **Whole cab**.

**Under the cab.** **Full detail** also shows the whole engine, fan and coolers. Return to **Automatic** to use the setting you kept under **Condition** → **Under the cab**.
An older truck keeps its shape at Normal until you change how it is built.

**Drive.** Choose the engine, gearbox and power take-off here. On a battery truck choose **Electric motors at the axle** under **Engine** to put the motors on the driven axles.
For a central motor, choose the electric drive in the frame. Under **Axles and length**, choose which axles drive, the reduction and the springs for the front and rear.
The shafts move with the axles. A driven front axle needs a higher frame so its differential clears the oil pan.

**Cab parts.** On the long-distance and building-site cabs you can change the bumper, headlamps, grille, hatch, visor, mirrors, steps, wheel arches and air deflectors separately.

<a id="truck-doors"></a>
**Doors and windows in a truck's body.** On a box, a refrigerated or a furniture body open **Body** and press **Add…** beside **Doors and windows**: a
hinged, double or sliding door, a roller shutter, a hatch, a flap, a window, a vent, a lamp, a ladder, an awning or a step. It takes a free place by itself. Then set
its **Wall**, how far **From the front** it stands (in the rear and front wall: from the left), its size and how far it is **Open**; the X takes it out. Up to 16 in one body. What cannot stand there is refused, and the line
under the picture says why. For things in the rear choose **Closed wall** at **Rear** first; for a window above the cab the body must be higher than the cab. **More of the body** has the lashing
rails, lamps inside, a partition, a second floor and a roof that lets light in. Inside lamps move clear of roof openings.
With **Sheets between posts**, posts move clear of work lamps. If there is too little room, move a fitting or choose fewer posts.

**Inside a truck.** Choose **Race team truck**, then under **Body** set **Stands** to **Fully set up**. Look in from the rear to see the spare wheels and tool drawers. The jack and fuel can fit beside the rack when there is enough free wall. For a close view of the straps over a car’s tyres, choose **Closed car box** and **Open at the rear**. In a box or refrigerated truck, a side door leaves an aisle through the load. A short stretch of floor beside the door may no longer fit a pallet or roll cage.

**Paint.** The button beside **Scheme** shows your vehicle in every scheme: one colour, stripes, a swoosh to the rear, two colours that fade … Each
colour can be typed as a RAL number or picked. Give it a **company name** that exists nowhere, or **your logo**: the logo of a brand kit, or a picture file,
as large as you like. **Parts with a colour of their own** paints the frame, the wheels, the crane or
the curtain differently. **Condition** goes from new to muddy.

<a id="own-vehicles"></a>
**Save as mine…** keeps the vehicle for every project: type a name and choose a place – yours, your department's or your company's. Its
picture is made by itself. Your own ones are under **Mine** on the page, and first in the Assets window's tab **Vehicles**, where a click puts them on the
mouse. When you scroll, the pictures in view are drawn first. The arrow beside a name copies, renames or deletes it, or shows its file: one small file (`.frvehicle`) that you can send to a colleague, who
presses **Bring one in…**. **Your logo goes along in that file**; the line after saving says how large it is. At your colleague's it becomes a brand kit of
that name, or "Sample (2)" when there is another logo called Sample. The app also says so when a logo could not come along, or when a newer Fresing Render
saved the file. A vehicle you saved before this version has no logo in its file yet: take it, press **Save over**, then send it.

If two files use the same name for different logos, **Save as mine…** copies the picture from the file you chose.
Once you place the vehicle, its picture stays with it when you change the paint or body, even if the original file is gone.

**Save over** changes the saved one; vehicles that already stand in a project stay as they are. After **Random** there is another vehicle on the page, so it is
greyed; **Back** brings yours again. **Random: only mine** picks
from what you saved, **half mine** every second time. This works for every type of vehicle.

<a id="truck-and-trailer"></a>
**Truck and trailer together.** With a truck on the page, press **Add a trailer…** in the box at the top and pick one of the pictures. What does not fit now is
grey; hold the mouse over it for the reason. Pick it anyway and the truck gives way where it can – its box goes, for example – and a line says what changed.

<img class="shot" src="img/vehicles_row.jpg" alt="The page with a truck and its trailer: a row for each, the bend from above, both in one picture">

- **Which one do you change?** Click its name in the box: the choices and the paint below are then for that one.
- **Another…** swaps the trailer, **X** takes it off.
- **Random** beside a name makes only that one anew; **Random: truck and trailer** makes both, always two that fit. The lock beside a name keeps that one as it is.
- **Truck's paint on both** lets the truck's paint run on over the trailer. Paint the trailer, and it has its own again.
- **The bend** shows the tightest circle from above. The figures beside it show the road this pair needs inside a circle 25 m across.
  If it needs more than 7.20 m, the trailer cuts into the island, even when the distance from the king pin to the axles meets the legal rule.
- **Save as mine…** keeps both as one; **Only the one I change** saves the truck or the trailer alone. Under **Ready-made** stand ten combinations to start from.

**Place it** puts both down with one click, coupled and on their wheels, ready to [drive along a path](#drive-path). To change it later, click either of them and press
**Change…**. You can swap the trailer or take it off and keep the truck's tyre settings. If a part would go that a driver or a camera
uses, read the warning before pressing **Change** again. When you couple two vehicles already in the scene, the same fifth-wheel load limit applies as on the page. While it drives along a path only its paint, dirt and lamps can be changed. The first time a design is
coupled on your PC its shapes are made first, up to a minute; the bar at the bottom shows it.

<a id="trains"></a>
**Trains.** Pick the type **Trains** on top. The box at the top is the whole train, its front first, a line for each kind of vehicle.

<img class="shot" src="img/vehicles_train.jpg" alt="The page with a goods train: its lines, the pictures of what can be coupled on, the choices of the wagon">

- **Start** from a train under **Ready-made**, or choose under **What is it for?** – container, bulk, mixed goods, regional, intercity, work train and more – and press
  **Random** as often as you like. A use that is greyed has no vehicles in this version yet.
- **Click a line** to change it; the choices and the paint below are then for that one. **How many** makes the line longer or shorter; a train in one piece has buttons for its cars.
- **Add behind it…** shows every locomotive, wagon and train. What is grey does not couple there; hold the mouse over it for the reason. **Designs** puts another in the place of the line.
- The arrows turn a line round, **X** takes it out.
- **Change all alike** gives your choice to every vehicle of that kind, and a paint to the whole train in one piece. **Only this one** and the arrows beside it step from wagon to wagon.
- The words under the list say how long and heavy it is, how fast it may go and whether the locomotive can pull it.
- **Save as mine…** keeps the whole train as one.

<a id="inside-a-train"></a>
**A camera inside a metro car or a tram.** Click the car in the 3D view, press **Camera inside** in the panel **Vehicles** and choose a place:

- **From a seat** looks across the car, **At the door** along it past the posts, **Along the whole car** from one end to the other, **Behind the driver** over the desk at the way ahead
  (in a car that has a cab).
- The car then gets **Full detail**: seats with their cloth, posts and straps, doors with their buttons, lamps, signs, the driver's cab. The first time takes 10 seconds to 3 minutes; the bar at the
  bottom shows how far it is. The other cars of the train stay light.
- Press **0** on the number pad to look through the camera. It rides along when the train drives. Move it as any other camera.
- People: press **Change…** and choose how many under **Inside**. For the evening set the lamps of the car with **Lamps**.
- **Automatic** beside **Quality** on the page takes the inside away again; the camera stays.

**Place it** puts the whole train down with one click; the first vehicle hangs on the mouse. Near a [railway track](#railway-tracks) of the project it stands on the rails, also in a bend; **R** turns it round
there. When the track is too short the line at the mouse says by how much. All of it is selected afterwards. To come back to it later, click one vehicle and press **Select the whole train**;
**Change…** opens the whole train from any of its vehicles and keeps its front where it is. A wagon you move away is no longer part of it. A train does not drive along the tracks yet: that comes later.

It looks right, but it is no design tool: sizes and weights are those of usual vehicles, and nobody has checked it against railway rules.

**Change it later:** click the vehicle and press **Change…**. It keeps its place, its direction and its lamps; from here you can save it as yours too.
**Another at random** changes it at once. With several selected, only what you choose on the page changes on each of them; **Give** gives them one whole
group instead, for example all the paint, or everything. Tick **Each its own, at random** to make them all different.
**Lamps** sets the lamps of everything selected. A vehicle that stands on its axles with joints but has no trailer keeps its shape: its paint, dirt and lamps can be
changed; Delete in the view removes it. Drag a vehicle over the ground as you drag a machine; **X** deletes it.

Vehicles in a project stay as they were made. When a newer version of the app has a better shape of that design, the button **Newest shape** appears.

<a id="buses"></a>
**Buses and coaches.** Pick the type **Buses** on top: city bus, coach, double-deck city bus and coach, and an older city bus and coach.

<img class="shot" src="img/vehicles_bus.jpg" alt="The page with a bus: the picture, its choices, what it is for">

- **What is it for?** – city line, regional line, express line, school, holiday, airport shuttle, crew bus, in place of trains, driving school, sightseeing, mobile library, camper or a restored
  old one. **Where?** – in town, at a station, a hotel, an airport, a port, a building site, on the road to a wind farm … **Random** then makes only what you would see there, with the paint,
  the dirt and the sign that go with it.
- **Signs** – type what the **destination sign** shows, such as `12 Station`, and choose amber or white letters. It shines at the front, the side and the rear. Leave it empty and the sign is dark.
  Random writes invented lines and places. **Fleet number** is the number on the body.
- **Scheme** under **Paint** shows what suits a bus: one colour, a line, a broad stripe, a sweep to the rear, two halves, large lettering, or your company's colours and logo. All names are invented.
- **Ready-made** has twelve buses to start from; **Save as mine…** keeps yours.
- **Many at once…** knows them too: tick only **Buses** for a coach park or a row at a terminal. Buses in one row share up to 24 builds, each with its own paint, dirt and plate.

A bus this PC has not made yet takes about half a minute. A bus has no people in it yet, and the regional and the articulated bus are still being made.

<a id="many-vehicles"></a>
#### Many vehicles at once

**Many at once…** puts a whole row of them down:

- **Along a road** – on the lanes of the terrain's roads (Outdoor tab), driving the right way with their lamps on. You choose the distance between
  them. Heavy vehicles keep to the outer lane. On a motorway that’s the lane beside the hard shoulder in each direction, whether traffic drives on the left or the right.
- **Queue at a gate** – choose how many, then click the gate and where the tail goes. On a road the queue follows its lane.
- **In parking bays** – click both ends of a line; the bays lie beside it, square or slanting. Lamps off. What is wider than a bay stays out.
- **On the quay** – along the back of the real quay (Background & surroundings > The real quay).
- **Wagons in rows** – railway wagons, coupled in short groups, in rows beside each other: click both ends of the first row.
- **Wagons on the tracks** – the same on the yard, port and factory tracks of your project, clear of the turnouts. Choose goods wagons, container wagons, or coaches and trains.

Choose which types are among them and how they are painted: as on the road, all white, one colour, or your company's brand kit. Vans in such a row have
four different bodies per design, so you wait for them only once; colours, number plates and dirt differ on each. For another body, change that van.

Each set has its own box in the panel. **Shuffle** makes other vehicles on the same places, each time you press it; what you changed or moved yourself
stays, and what you deleted stays away. A small change counts too: its lamps switched, a few millimetres aside, a slight turn. A vehicle that carries
something of yours – a load, a machine, a lamp, a camera – stays as well. **Settings…** changes the set.

**What you put on a vehicle is yours.** Change the vehicle and it stays on it, in the same place. A part you gave movement, such as a mixer's drum that turns, keeps
it with another paint or shape. Has the new vehicle no such part, the app says so first and changes nothing; press **Change** again to go on.
Remove the vehicle or its whole set and what you put on it stays where it stood; one line tells you what was let loose.
A thing that also has a parent of its own keeps it and still follows it: the app then leaves a small empty, "… stand", where the vehicle held it. Keep that empty.
The same goes for a thing with keys, or a camera, that follows a vehicle by one of Blender's own constraints (Copy Location, Track To …): the constraint stays and points
at such a stand, so nothing jumps at any frame.

**Change the quay's plain vehicles** appears when the real quay has its simple vans and flat-beds: it makes them vehicles of this page, on the same
places. Tick **Plain vehicles** to have the simple ones back.
