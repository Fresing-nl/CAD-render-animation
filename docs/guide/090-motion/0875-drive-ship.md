<a id="drive-ship"></a>
### Drive a ship

A ship goes along a line you draw, or you sail her yourself with the arrow keys. She gathers way slowly, slides through a bend
and is carried by wind and current. Her propellers, the white water behind them and her wake follow by themselves.

<img class="wide" src="img/render_drive_ship.jpg" alt="A workboat seen from above in a bend: white water behind her propellers and a curved wake">

You need the **Open sea** or the **Vessel deck** (5 Scene & Render > Background & surroundings), at the right water height.

For a still, set the position of the car ramp or suction pipe before building the ship.
The wires meet the fittings in that position. To move the equipment in a film, set its
wires to **None**. Fixed lines would stay behind.

When you change a boat to **Light**, its moving parts keep their keys and anything you attached to them.
At this level the paddlers and their paddles are hidden. Switch back to **Normal** to see the strokes again.

**Along a line**

1. Select the ship. In 4 Motion > **Drive along a path**, press **Draw a path…**, click over the water and press **Enter**.
2. Under **Drives as**, pick **Vessel** and the kind that is nearest: a harbour tug, a supply vessel, a cable-layer … The app
   sails that kind at the length of your ship. A ship that is in the list of [Vessel motion](#vessel-motion) already is taken
   as a vessel by itself.
3. Set the **Speed** in knots, press **Add to animation**, then **Build & play**.

Points, stops and speed dots work as on [any path](#drive-path). She may keep a little beside a sharp bend: the panel says how
far, as she cannot turn tighter than her kind does.

**With the arrow keys**

Select her and press **Drive it yourself…** The view goes with her, and everything on board comes along.

| Key | It does |
|---|---|
| **Up**, **Down** | The lever goes ahead or astern, and **stays** where you let go |
| **Left**, **Right** | Steer |
| **Q**, **E** | Push her sideways, with a kind that has thrusters for it |
| **A**, **D** | Turn her where she lies |
| **Space** | Stop. A kind with dynamic positioning then keeps her place in wind and current |

**Enter** keeps the drive as a take, **Esc** throws it away; the other keys are those of [Drive it yourself](#drive-live).

**Good to know**

- She gathers way and brakes like a real ship. On a short line she does not reach the speed you set: draw a longer one to see
  her at full speed.
- Before a drive she lies at its start, after it at its end. Two Drive steps after each other are one voyage: draw the second line
  from the end of the first.
- With thrusters set up in [Vessel at work](#vessel-work) those propellers turn and steer. Without them the white water comes from
  where her kind has its propellers.
- The sea shows **one** wake. With two ships that are driven, Build says which one has it.
- A ship with a line of her own in Vessel motion **and** a Drive step follows the Drive step. Vessel at work steps do nothing while
  she is driven.
- A line you draw does not mind quays or other ships. Build tells you when two ships run into each other; a [ready manoeuvre](#ready-manoeuvres)
  finds her place beside a quay for you.

<a id="ready-manoeuvres"></a>
#### Ready manoeuvres

What ships often do, ready made. Select the ship, and in 4 Motion > **Drive along a path** press **Ready manoeuvre…**

<img class="wide" src="img/view_ready_manoeuvres.jpg" alt="A blue crew boat with her bow fender against the yellow foot of a wind turbine">

| Manoeuvre | What you do | What she does |
|---|---|---|
| **Come alongside…** | Click the quay, or another vessel's side, where her middle is to lie | Comes up to it, lies along it without touching, and waits |
| **Push on…** | Click a turbine's foot or a quay, just above the water | Puts her bow against it and pushes on, as a crew boat does while people step over |
| **Turn on the spot** | Say how far; more than 0 is to the left | Turns with her thrusters where she lies |
| **Tow…** | Click the barge, any imported model | Takes it on a line; it follows her through the bends |
| **Hold place** | Say how long | Stays where she is, whatever current and wind do |

The numbers are in the small box at the lower left of the view, right after the click. **Each is added to the end of her path**, so
one follows the other: alongside, then a turn, then on. When she lies against something, she first goes clear of it.

**Change it afterwards** as any path: drag the points, use the dots. A turn has a dot at her bow: drag it round, or turn the mouse wheel
over it. A wait has a dot too: the wheel changes how long. Then press **Add to animation** and **Build & play**.

- **Another way round:** delete the points between, or drag them; she still ends at the quay.
- **Her line runs through something:** the message at the bottom says what. Drag its points round it.
- **She pushes with her stern:** the app took the wrong end for her bow. Undo, turn her bow in
  [Vessel motion](#vessel-motion), and do it again.
- **Pushing in waves:** her bow keeps its height on the turbine and her stern goes up and down. When the waves would lift her bow more than
  about 0.75 m, it slips, as it does with a real boat.
- **The tow:** the panel shows **Tows '…'** with the length of the line; click the length to change it, the **X** lets the barge go.
  A tow goes at most 6 knots. The tug does not feel the barge's weight, and the barge stops when the tug stops. A barge that lies further off than
  the line is long, gets a longer line. The 3D web page does not show the line.
- A small open boat or a yacht has no thrusters to push her sideways: she comes alongside in a slow bend, and goes off again bow first.
