<a id="drive-path"></a>
### Drive along a path

A machine, a vehicle, a pallet: anything you can select as one thing goes along a path over the ground. It follows the
ground, speeds up and brakes by itself and slows down for bends. It moves in a film as you see it in the view.

<img class="panel" src="img/panel_drive.png" alt="Drive along a path: the trolley's path in the list, its speed, its tightest bend, how it follows the ground, the picked point">

**Draw the path**

1. Select the machine, the vehicle or the prop. In 4 Motion > **Drive along a path**, press **Draw a path…**.
2. Click along the ground. The path starts where the thing stands; press **S** to start at your first click instead.
   **Backspace** takes the last click back, **C** closes the path into a loop, **Esc** stops without drawing.
3. Press **Enter**. The path lies on the ground, with a point at every click.

**Change it in the view**

You need no button first. The path shows while the panel is open, or while the thing is selected.

| Do this | It does |
|---|---|
| Press on a point and drag it | The point moves over the ground |
| Press on the line and drag | A new point there |
| **X** over a dot | Takes the dot away |
| Right click on a point or on the line | **Stop here**, **Speed dot here**, **Turn dot here** |
| Turn the mouse wheel over a speed dot, or drag it along the line | Changes the speed, or where it starts |
| Turn the wheel over a stop | How long it stands there |

**Shift** with the wheel makes small steps. Every change is one Ctrl+Z. A dot you click shows its value in the panel: type
it there when you know it exactly. **Turn dot here** is there for a vehicle that can look another way than it goes: a
crane with crab steering, a tracked machine.

<img class="wide" src="img/view_drive.png" alt="A trolley's path over the terrain: the mouse over a point, the trolley's outline there, a box that says how far and when">

The box beside the mouse says how far that place is, when it comes there and how fast it goes. The outline shows the thing at
that place, its front with a point.

**An orange line** beside the path is where it really goes: the path bends tighter there than the thing can turn. The text
says how wide it runs. Move the points apart, or make **Bend radius** smaller.

**Its settings**

- **Drives as**: a thing without wheels goes along every bend you draw; a car, a truck, a forklift, a crane on wheels or a
  tracked machine steers as the real one does, with its own turning circle. A
  [vehicle on its wheels](#vehicle-drive) drives as itself: you pick nothing.
- **Speed**: how fast it goes where no speed dot says otherwise, in km/h (mph in Imperial).
  Changing between land machines keeps the speed you typed. The new machine can go slower at its limit or in a bend.
  For a [cable run](#cable-run), change **Speed** in each section.
- **Bend radius**: the tightest bend it can drive (a thing without wheels; a vehicle has its own).
- **On the ground**: **Leans with it**, **Stays upright**, or **Keeps its height** for a load that hangs.
- **Turn the front 90°**: when it drives sideways. Press until the point of the outline is at its front.
- **Use selected**: gives the path to another thing.
- **Add to the end of the path…**: goes on where the path ends. Click behind it and it stops there and drives backwards.

A copy of a machine stands still: draw it a path of its own.

<a id="drive-road"></a>
**Along a road**

A machine or a vehicle can follow a [road](#outdoor-roads) by itself, in its own lane.

1. Select the vehicle. Is it the only one on its wheels? Then nothing has to be selected.
2. Right click on the road where it starts and pick **Drive along this road…**. Or press **Along a road…** in the panel and click the
   road. Click in the lane it should drive in: that also says which way it goes. It keeps to the side that road's country drives on, and off red cycle strips.
3. The path runs ahead to the first crossing or roundabout. Every way out has a dot with its words, for example "left – Street 2".
   Click one, and the path goes on that way.
4. Click on the path to make it stop there. **R** turns it round, **Backspace** takes the last choice back.
5. Press **Enter**, then **Add to animation**.

A vehicle on its wheels drives as a car or a truck, at 30 km/h on a street and slower on a small road; change **Speed** as always.

Move the road in the [Surroundings maker](#outdoor-roads) and the path moves along; its speed dots keep their place on the way. Drag a point
of the path yourself and the path is yours: from then on it stays where it is. When a road on the way is removed, the panel
says so and the path stays as it was.

<a id="drive-step"></a>
**In the animation**

Pick the path in **Drive along a path** and press **Add to animation**. A **Drive** step appears in **6 Animation**.
Click **Build & play** at the top left. The step lasts as long as the drive takes. To change how long the drive lasts,
change the speeds or the stops, then build again.

Before its step the thing stands at the start of the path, after it at the end. **Stop animation** puts it back where it stood.
When two steps move the same thing at the same time, Build says which two and which one takes over.

<a id="drive-blur"></a>
**Motion blur for this drive.** In a film, the rims of a fast vehicle can seem to stand still or to turn backwards. Tick **Motion blur for this
drive** in its Drive step, in 6 Animation: what moves gets soft along its way, as a real camera shows it. The text under the tick says from which
speed it helps this vehicle.

- **Render image** and the film show it; the 3D view does not.
- Pictures of this drive take about a third longer. The rest of the film takes no longer.
