<a id="train-drive"></a>
### Trains on tracks

A train goes over your tracks: pick it, click where it goes, and it finds the way through the turnouts. Every bogie follows the rails, every
wheel turns, and it starts and brakes as heavy as it is. First draw the tracks: [Railway tracks](#railway-tracks).

<img class="panel" src="img/panel_trains.png" alt="Trains on tracks: the ready-made trains, Put it on the track, Send it along the track, the list, Drive it yourself, the speed and the picked stop">

**Put a train on a track**

1. In 4 Motion > **Drive along a path**, open **Trains on tracks**. Pick a **Train** and how many **Wagons** it has.
2. Press **Put it on the track…** and move the mouse over a track. The outline shows the whole train. **R** turns it round.
3. Click. The train stands on the rails. When it is too long for the place, it moves along the track until it fits, or the text says why it cannot.

<a id="train-send"></a>
**Send it, in three clicks**

1. Select the train and press **Send it along the track…**. Without a selection, click the train first.
2. Click where it goes. The way, its length and its time show before you click. A place the train cannot reach is said in words.
3. Press **Enter**. The train is in your animation: press **Build & play**.

Click more places before Enter and it stops at each of them. It turns round by itself where the way needs it. **Backspace** takes the last
click back, **Esc** stops.

<img class="wide" src="img/view_trains.png" alt="A goods train and its way into the yard: a red dot where it ends, a box with metres and seconds">

**Change it in the view**

You need no button first, only the panel open or the train selected.

| Do this | It does |
|---|---|
| Press on the green dot and drag | The train starts somewhere else |
| Press on a stop and drag | The stop moves, also to another track |
| Press on the line and drag | A place it has to pass, also on another track. **Stops here** makes it a stop |
| Click a yellow dot, or turn the wheel over it | The train goes the other way at that turnout. The dot is there only where another way leads to the same place |
| Turn the wheel over a stop | How long it stands there |
| **X** over a stop | Takes the stop away |

Every change is one Ctrl+Z. Click a stop and the panel shows it: **To here** (its
speed on the way there; 0 = as fast as the train and the track allow), **Stands here**, and **Stops here**, which you switch off
when the train only has to pass. The blades of a turnout do not move with the train yet.

<a id="train-live"></a>
**Drive it yourself**

Press **Drive it yourself…**. **↑** goes, **↓** brakes and goes back, **Space** stops. **←** and **→** set the next turnout ahead; its way
is drawn on the track. A game controller works too. **Backspace** takes the last 5 s back, **Enter** keeps the drive, **Esc** throws it away.
Then pick what the film plays: the trip you clicked, or your drive.

A train is heavy: it needs time to get going and a long way to stop. It stops by itself at the end of a track.

<a id="train-own"></a>
**Your own crane or machine on rails**

Press **Send it along the track…** and click your model instead of a train. It is put on the track under it. Its wheels are found, set up in
4 Motion > [On its wheels](#vehicles-on-wheels) and turn with the way; when they cannot be, a line says why. A machine without wheels stands on
its length. If the wheels are not the right ones, correct them there first.

The tracks are as wide as a train's, also the kind **Crane rail**. A crane whose legs stand wider goes along the middle of the track: the rails
under its own wheels have to be in your model.

<a id="train-step"></a>
**In the animation**

The **Train** step is as long as the trip, so it has no **Lasts** row: change the speeds or the stops instead, and build again. Two trains that
would meet, on a track, at a turnout or on a crossing, are said when you build. Change the tracks and the trains stand on them again; build once more. **Sway** is how much the bodies rock and nod
over joints and turnouts; 0 keeps them still.

<a id="train-work"></a>
**Shunt a wagon and add train jobs**

Try **Test tour > Trains on tracks > Leave the wagons and come back**. Look at the first wagon while the locomotive draws clear.
Each job has its own bar in **6 Animation**. **Stop** puts the original train back together.

- In **Trains on tracks**, put a **Diesel shunter** and a **Container wagon** on the approach to a siding. Put the wagon between the
  locomotive and the siding so the locomotive can push it in and draw clear. Select the locomotive in the list.
- Press **Shunt a wagon…**, click the wagon, then the siding where its leading end should stop. **Esc** cancels. Check the steps
  in **6 Animation** and press **Build & play**. The locomotive couples at walking pace, moves the wagon, uncouples and draws clear.
  A short siding or another wagon on the way gives a message. The calculation does not plan a run around a trapped engine.
- On a **Move** bar change **Track**, **Stop (m)** or **Speed**. Give the track's identifier, for example **t2**, and metres from
  its start. To change the way through the turnouts, enter the tracks to **Avoid**, separated by spaces. The blades follow the new way.
  If two trains would meet, the message gives the time and where one train's front is. Move one bar later or choose another way.

For one job at a time, pick a **Vehicle**, choose **Job** and press **Add train job**. With Vehicle empty, the first vehicle in the
selected train is used. **Couple** moves its train to the **Other train**. For **Uncouple** pick the first vehicle to leave behind.
Use a vehicle in either half for its next **Move**. Keep adding jobs to the same animation. Use a **Train** trip before the first
change of row. Use **Move** for the changed train. Lamps follow the direction of travel.

<a id="train-load"></a>
**Load, unload or empty a wagon**

**Load** and **Unload** use three objects. Choose an empty **Container wagon** or **Coil wagon** and leave **Load** empty
to make a separate box or coil when you add the job. For your own load, put it on the wagon before you build and pick it under
**Load**. Choose the moving **Tool** (the crane hook, fork carriage or reach stacker's spreader).
The load must be a separate object. A box drawn as part of the wagon stays on it. Animate the tool so it meets the load at **Hand over**
(halfway through the bar at 0.5). For Load it carries the object until then. For Unload it carries it from then on. The suspension settles
as the weight changes. Use **Empty** on a full hopper or tipping wagon. The gates or tubs move, the material falls and a heap stays
beside the track. Allow room for it. The amounts and spring travel are for the picture.

<a id="train-doors"></a>
**Open the doors on the platform side**

For **Open doors** and **Close doors**, choose **Platform** left or right looking towards the train's front. Only that side opens,
also on a metro, tram or sliding wall wagon. Allow time between opening and closing. In a metro car or tram, use **Vehicles > Camera inside**
and choose **At the door** to watch the doors open from inside the car.

<a id="train-pantograph"></a>
**Raise or lower the pantograph**

**Raise pantograph** brings the collector to the overhead wire. With no overhead line it rises to the height set on the vehicle. **Lower pantograph** folds it down. If the wire is out of
reach, check the roof and the height of the wire.
