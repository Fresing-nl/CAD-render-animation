<a id="track-sets"></a>
### Machines on track sets

A heavy machine often stands on several **track sets**: one, two or more tracks on a beam that tilts under the frame. **Set up a
tracked machine…** makes each set lie on the ground under it – a ramp, a beach, a terrain you drew – while the frame rests on the
pivots, and every track runs as far as the ground passes under it.

<img class="panel" src="img/setup_track_sets.png" alt="The Set-up window on step 2 of Set up a tracked machine: four track sets, each with its two tracks">

<img class="wide" src="img/view_track_sets.jpg" alt="A test machine on four track sets on a ramp and a rough beach, each set tilted its own way">

**Set it up**

1. First let the links run: add every track in 4 Motion > [Tracks and belts](#tracks). (Without them a set still tilts; its links stand still.)
2. In 4 Motion > **Machines on track sets**, press **Set up a tracked machine…** (the **+** beside the list
   adds another machine if one is set up already). The [Set-up window](#setup-window) opens.
3. **The frame:** click any part of the frame in the main window – not a track set – and press **Use clicked**. The app proposes the sets from
   the tracks. Front and rear mixed up? Press **Front is the other end** in step 2.
4. **The sets:** each line is a set with its tracks. A set is missing? Click its parts (Ctrl+click for more) and press **Add clicked as a set**. Selecting a track and its links together counts the track once. The
   minus takes a set out.
5. **The pivots:** the app looks for a pin through the frame and the set. Another place? Click the pin or a round hole, then press the pipette
   of that set. No pin in the model: the pivot is the middle of the set.
6. **How far they tilt:** front and rear up and down (±15° at the start), and sideways (±5°; 0 = not at all). The button under the list ("All as Front left")
   gives every set the first one's.
7. **Track tensioners:** only for a machine with a cylinder that keeps its tracks tight. Tick its sets – see
   [Hydraulic track tensioner](#track-tension). Otherwise go on.
8. **Check and try:** press **Set it up**. Something that does not fit is said in red, with what to do.

**What the frame does**

| Choice | What happens |
| --- | --- |
| Rests on its sets | The frame lies as well as it can on all pivots, so it leans with a slope. What is left – on rough ground four pivots never lie in one plane – is said per set in mm, for example "Front left 34 mm". |
| Stays level | The frame stays upright; a cylinder at each set takes up the difference, as far as its stroke. |
| No pivots | The tracks stand fast in the frame, as on an excavator. The machine lies as its tracks lie: it climbs a stone, balances and tips over. The app picks this by itself for two tracks without a pin. |

**Let it move**

- **Try it:** **Forward** drives it straight on, its tracks run; one slider per set tilts it. **Back to start** puts all back.
- **Along a path:** in 4 Motion > [Drive along a path](#drive-path), draw a path with a part of the machine selected. It drives as a tracked
  machine, also backwards and on the spot, and each track runs its own way in a bend.
- **On a joint of its own:** a machine that only slides along one [joint](#move-joints) needs no drive. Move that joint in 6 Animation, and its
  sets tilt and its tracks run in the same way.

The sets follow the ground when you press **Build & play**: nothing is worked out while it plays or renders.

<a id="track-stones"></a>
#### Over stones, planks and kerbs

<img class="wide" src="img/view_track_stones.jpg" alt="A test machine without pivots on a stone and a plank: the shoes lie over them between the rollers">

The shoes of a track lie on what is under them. A stone between two rollers lifts the shoes there by a few centimetres, until the
chain is tight; from then on it lifts the machine. The chain keeps its length: the upper run hangs in a bow and gets tight or loose.

- There is nothing to switch on: **Build & play** does it where the ground is uneven. On even ground a track stays as it was.
- Stones, planks and kerbs are any objects under the way: parts of a model, the app's own props, or a shape you made.
- It works for tracks from the CAD file and for tracks the app [made](#make-track).
- A machine without pivots tips over slowly at the top, never in a jump.
- **On the [live ground](#live-ground):** tick the tracks there with **Presses** on. They go in a little – 1 cm in gravel, 1.5 cm in
  wet sand, 2 cm in clay, 3 cm in dry sand, 6 cm in mud – and leave their print. The machine rides on the ground as it was before
  anything was dug, so its own share or bucket never lifts it.

It looks right, but it is no calculation of forces, ground pressure or stability.

<a id="track-tension"></a>
#### Hydraulic track tensioner

<img class="wide" src="img/view_track_tension.jpg" alt="A test track over a stone: the front wheel has given way, its fork and rod stand further in the orange cylinder">

On many machines a cylinder pushes one end wheel outward and keeps the track tight. Over a stone the shoes need more chain: the
wheel gives way inward, the shoes wrap further round the stone, and after it the cylinder pushes the wheel out again.

1. In **Set up a tracked machine…**, go to step 5, **Track tensioners**, and tick each set that has one.
2. **Stroke:** how far the wheel can slide in. **Soft – firm:** how much the wheel gives way; soft wraps the shoes further round a stone,
   firm lifts the machine sooner. **All as Front left** gives every set the first one's.
3. **Its parts**, for a track from the CAD file: click the parts in the main window – Ctrl+click for more, all tracks at once – and
   press the pipette of the line: **Wheel that slides**, **Fork and rod** (they slide with the wheel), **Barrel** (it stays).
4. Press **Set it up** in step 6, then **Build & play**.

- **Which wheel slides:** always the end wheel that does not drive. The app reads the driving one from the track (**Follows** in Tracks and
  belts). When nothing there says it, step 6 asks you to click the wheel that slides.
- A track the app [made](#make-track) needs no clicks: it draws a simple fork and cylinder.
- On even ground the wheel stands still. It never slides further than its stroke, nor against the roller beside it; step 6 says how far
  that is.
- One centimetre of the wheel gives two centimetres of chain, so even a big stone moves it only a few centimetres.
- It needs room to give: between rollers that stand close together the wheel moves only a few millimetres.
- With it the machine rides lower while a stone passes between two rollers, and is lifted when a roller rolls over it.

**Good to know**

- The ground is read under the whole track. A hollow shorter than the track is bridged, as with a real one.
- A set at the end of its tilt or stroke, or with nothing under it, is named after a Build with the frames in which it happens.
- A track that cannot reach down – the edge of a trench, a hump under the middle – is said with how far it hangs.
- The ground is read every 10 cm, and every 3 cm where something lies on it. On a sharp stone a shoe can still go in 1 – 2 cm.
- Much rough ground makes a Build longer: 60 seconds with 900 stones under eight tracks took 10 s on a test machine, 4 s before.
- Changed something in the steps, made the machine larger or smaller, or removed one of its joints? Press **Set it up again**. A Build
  says so too.
- Copy the machine and the copy is set up too; add its tracks again in Tracks and belts – tracks are not copied.
- After a [model update](#update-model) the set-up stays; what is gone from the new model is named.
- **Remove** (the minus beside the list) takes its joints off; the tracks run on their own again.
