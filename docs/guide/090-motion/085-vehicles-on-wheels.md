<a id="vehicles-on-wheels"></a>
### Vehicles on their wheels

A car, a truck or a trailer comes out of the CAD as loose parts. **Set up a vehicle…** puts it on its wheels: they roll and
steer, the suspension moves up and down, and the vehicle drives by hand with two sliders. You do not have to pick any axis: the app finds the
wheels and the arms from their shapes.

<img class="panel" src="img/setup_vehicle_wheels.png" alt="The Set-up window on step 2 of Set up a vehicle: the four wheels of the test car ticked, each with its place, its parts and its diameter">

<img class="wide" src="img/view_vehicle.jpg" alt="The test car with its front wheels steered, one wheel up and one wheel down">

**Set it up**

1. In 4 Motion > **Vehicles on their wheels**, press **Set up a vehicle…**. The [Set-up window](#setup-window) opens.
2. **The vehicle:** click any part of it in the main window, then press **Use clicked**. The app takes the sub-assembly the part belongs to
   and says what it found, for example "4 wheels on 2 axles". Not the whole vehicle? Press **One level up**.
3. **Wheels:** each ticked line is a wheel. To see which wheel it is, click the button at the end of the line. Untick what is no wheel (a spare
   wheel, a pulley). A wheel is missing? Click its parts – Ctrl+click for more – and press **Add clicked as a wheel**. Front and back mixed up?
   Press **The front is at the other end**.
4. **Steering:** tick the axles that steer. Set the largest angle and how many turns of the steering wheel make one turn of the wheels
   (a car about 15). Steering wheel not found? Click it and press **Use clicked**.
5. **Suspension:** pick a kind per axle, and how far its wheels go up and down.
6. **Check and try:** press **Set it up**. Something that does not fit is said in red, with what to do.

**The kinds of suspension**

| Kind | What moves | What the model needs |
| --- | --- | --- |
| None | nothing: the wheels keep their height | – |
| Up and down (simple) | each wheel goes straight up and down | – |
| Double wishbone | an upper and a lower arm per wheel swing | two arms with round holes on the body |
| Strut | a lower arm swings, a damper holds the wheel at its top | the arm and the damper |
| Trailing arm | one arm per wheel swings about a hole across the vehicle | the arm |
| Rigid axle | the axle goes from wheel to wheel in one piece and tilts | the axle |

A kind that does not fit your parts says why, and **Its parts** under the axle shows what it uses: click the right part and press the
pipette of its line (**Use clicked**), or pick **Up and down (simple)** – that always works.

**Try it**

- **Forward** drives the vehicle: its wheels roll, and it follows its steering. No wheel slides – an axle that does not steer on a vehicle with
  three or more axles does, a little, in a tight curve, as on a real one; the check says how much.
- **Steer** turns the front wheels, each with its own angle, and the steering wheel with them.
- One slider per wheel moves it up and down.
- **Back to start** puts the vehicle back where it stood, its wheels straight.

The column **moved by** says what moved each one last: "hand", or the name of a [lead motion](#lead-motions).

<a id="vehicle-drive"></a>
**The wheels turn when it drives.** Give the vehicle a path in [Drive along a path](#drive-path), press **Add to animation**, then **Build & play**. It
steers along the path with its own front wheels, every wheel rolls as far as its own way goes, and the steering wheel turns with
them. There is nothing to set: **Drives as** shows the vehicle's own name.

- It takes no bend tighter than its own largest steering angle. The path turns orange where you drew one.
- Backwards, a stop, a second drive after the first: the wheels go on from where they stood. When it has to turn its wheels
  before it can start, it does that while it still waits; Build says when it waits too short for that.
- Pick a preset under **Drives as** for how fast it goes and speeds up; axles and steering stay the vehicle's own. **Without wheels** goes along any
  line, so its wheels may slip there, and Build says so.
- Another step or a [lead motion](#lead-motions) that steers it during the drive: Build names the two.
- **Crab steering**: where a path holds the nose to one side of the way, a crane set to **On site** turns all its wheels that way. Another vehicle cannot: its wheels slide there, and Build says so.
- Not yet: a trailer does not follow by itself.

<a id="vehicle-ride"></a>
**Over bumps and through bends.** On a drive the wheels follow whatever is under them – the floor, a ramp, a deck, an imported ground, the terrain – and its body rides on its springs: the nose dips when it
brakes, it leans out of a bend, and it comes to rest after it stops. **On a drive**, under the sliders of Try it, sets how that feels:

<img class="wide" src="img/view_vehicle_ride.jpg" alt="The test car drives up a ramp onto a deck of planks: every wheel on the wood, its nose up">

<img class="panel" src="img/panel_vehicle.png" alt="Vehicles on their wheels: the test truck in the list, Forward, Steer and the four wheels under Try it, and Load, Soft – Firm, Lean and Tyres under On a drive">

- **Load**: from empty to full. A loaded vehicle stands lower, swings slower and leans more.
- **Soft – Firm**: its springs. The middle is a usual vehicle of its kind; the panel says which kind it took, for example "Rides as a truck".
- **Lean**: how far it leans and dips. 1 is as a real one, 0 not at all, 2 twice as much.

Press **Build & play** again after a change. Build says it when a wheel leaves the ground: over a crest taken too fast the vehicle flies, as a real one
does – drive slower there. It names a step or a hole that is too steep to drive over too. **On the ground** in Drive along a path must say **Leans with it**; upright or at a kept height it goes
without its springs.

- **Top km/h**, **Back km/h**, **Speeds up** and **Brakes** belong to this vehicle: they start as a usual vehicle of its kind, and are saved in
  its preset.

<a id="vehicle-cab"></a>
**A truck's cab on its own springs.** The cab of the app's trucks stands on springs and dampers of its own. On a drive it nods when the truck
brakes or pulls away, leans out of a bend a little later than the frame, bobs over a bump and comes to rest. Its springs, dampers and hoses go along.
You do nothing for it: put a truck on its wheels, give it a path and press **Build & play**. Three things are yours, under **On a drive**:

<img class="wide" src="img/view_vehicle_cab.jpg" alt="The app's tractor with its front hatch open and its cab tilted forward: the cylinder pushed out, the engine and the frame free">

<img class="panel" src="img/panel_vehicle_cab.png" alt="Vehicles on their wheels with a truck of the app: Cab: Soft – Firm and Engine idles under On a drive, Tilt the cab and Put it back">

- **Cab: Soft – Firm**: the springs under the cab. Soft nods and leans more, firm less. The truck itself drives the same.
- **Engine idles**: cab and mirrors shake a little while it stands, less the faster it drives. It is off at the start.
- **Tilt the cab** adds two steps to the animation, after its last one: the front hatch opens, then the locks let go and the cylinder pushes the cab
  over. **Put it back** adds the way back. Is a door open, or does a roof or a crane stand in the way? Then it says which, and adds nothing.

To look at it without an animation, move **Front hatch** and **Cab tilted** under Try it. A cab on rubber mounts (the old one with a bonnet) moves only
a few millimetres and does not tilt. Trucks set to **Traffic** or **Far** keep their cab still, and so does a truck from an older project: put a new one
down to have it. The hoses to the cab cross the frame close to its hinge and hang in a loop, down as well as tilted.

<a id="vehicle-tyres"></a>
**Tyres that squash.** Pick **Hard**, **Normal** or **Soft** beside **Tyres**, under **On a drive**, then press **Build & play**. Each tyre now
stands on a flat and its walls bulge beside the ground. The more weight on a wheel, the flatter its tyre: the front ones when it brakes, the outer
ones in a bend. **Round** leaves the tyres as they are drawn.

<img class="wide" src="img/view_vehicle_tyres.jpg" alt="The rear twin tyres of the test truck: round on the left, on soft tyres with flats and bulging walls on the right">

- The vehicle stands lower by what its tyres give, and soft tyres ride softer than hard ones.
- It shows while an animation is built. **Stop animation** makes the tyres round again.
- Twin tyres bulge without touching each other, and a tyre made of several parts works too. Wheels that run in a
  [track](#tracks) stay round; Build says so.
- The clash check counts the ground under a tyre as no hit. The web 3D page shows the tyres round, a little way into the ground.

<a id="vehicle-presets"></a>
**Presets: a set-up for the next model**

<img class="panel" src="img/panel_vehicle_presets.png" alt="Vehicles on their wheels: Use a preset and Save as preset… under the list, and On the road and On site for the all-terrain crane">

- **Save as preset…** keeps a vehicle's wheels, steering, suspension, springs and speeds in a file (.frvehicle) – not the model. It goes into
  your Vehicles folder, or a company or department folder ([Fresing Settings > Locations](#locations)). A company set-up takes the presets along.
- **Use a preset**: click a part of the vehicle, then pick a preset. The list starts with the app's own test car and test truck. The app
  finds the parts by their names, sizes and places; a longer wheelbase or a version behind the name ("Tyre v8") does not matter.
- Not sure about a part? A window asks **which one it is**: pick it, or **Not in this model**. The arrow behind it shows the part in the main
  window. Then press **Use it**.
- A preset that does not fit says so and changes nothing. Then use **Set up a vehicle…**.

**Crab steering.** When every axle steers, step 4 of the set-up has a **Crab angle**: how far all wheels can turn the same way. The slider
**Crab** then drives the vehicle slantwise, without turning. Steering and crabbing at once: the wheels slip a few degrees.

On the [terrain](#outdoor-terrain) every kind of ground feels as it is: asphalt is flat, grass is a little rough, mud is rougher, and a muddy bend is
taken slower. Build draws that unevenness under the path too, so no wheel floats or sinks. Potholes, ruts and
speed bumps: [Bumps and ruts](#bumps-ruts). Through water the wheels stand on the bottom, and Build says how deep it is.

**In poses and animations.** The wheels, the steering and the suspension are ordinary joints, named after the vehicle ("Test car Steer"). Use them in
poses, lead motions and in the steps of **6 Animation**. The clash check and the web 3D page know them too. While an animation is built, stop it
to drive by hand.

**Good to know**

- Changed something in the steps? Press **Set it up again**: the joints keep their names and values, and the vehicle stays where you
  drove it.
- Copy the vehicle and the copy drives too. After a [model update](#update-model) the set-up stays; a wheel that is gone from the new
  model is named, and an axle whose arms are gone goes simply up and down.
- A wheel you turned with a joint of your own keeps that joint. **Remove** (the minus beside the list) gives it back. Has that joint
  limits? Then its wheel stops there: take them off to drive further.
- Springs ride along with the arm or the axle; they do not get shorter yet, and the clash check leaves them out. Only those under a truck's
  [cab](#vehicle-cab) do.
- Left and right wheels need slightly different turns, so a tie rod's inner end can stand a few millimetres off the steering
  rack at full lock.
- The lifting library's all-terrain cranes have wheel wells in their frame: their tyres steer to the end (38°) without touching it. A crane
  you placed before this version keeps its old shape: place it again.
- Two vehicles in one model: set them up one after the other, with the plus beside the list.
