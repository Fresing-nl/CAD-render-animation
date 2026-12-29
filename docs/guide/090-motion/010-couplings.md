<a id="couplings"></a>
### One joint moves others: couplings

<img class="panel" src="img/panel_4_coupling.png" alt="A wheel that follows the trolley: 2.2918° per mm, a wheel of Ø50 mm rolling along">

A joint can **follow** another joint: when that one moves, this one moves with it. One joint then
drives a whole mechanism – and one animation step moves it all. To make a wheel roll along a slide,
use the wheel diameter in the last row of the table.

| Mechanism | Leader → follower | Ratio to type |
| --- | --- | --- |
| Gear pair, belt, chain | rotate → rotate | **turns per turn**: −0.5 for a meshing gear twice as big (meshing gears turn the other way); 1 for a belt over two equal wheels |
| Telescope section, gripper jaws | slide → slide | **mm per mm**: 1 for a telescope section; −1 for the second jaw |
| Spindle, ball screw, rack and pinion, winch rope | rotate → slide | **mm per turn**: the pitch (5 for a 5 mm screw); π × Ø for a pinion or drum |
| Rolling wheel, pinion on a fixed rack | slide → rotate | **° per mm**: 360 ÷ (π × Ø) |

1. Select the joint that should follow (the gear, the second jaw, the nut, the wheel) in the joint list.
2. Under the joint details in **4 Motion > Joints**, click **Follows a joint**. It picks a joint to follow.
   Check its name in **Joint** and change it there if needed.
3. Choose **By a ratio** and type the ratio (its label says the unit, e.g. **° per mm**). The line under it says it in other
   words: "One turn every 157.1 mm: a wheel of Ø50.0 mm rolling along". **Offset** is where it stands
   when the joint it follows is at 0 (usually 0).
4. Move the leading joint: the follower moves along. Its own value is purple and cannot be dragged.

- **Chains** work: a motor drives a spindle, the nut carries a trolley, the trolley's wheels roll.
- **Telescope**: add the second section's joint to a section that already moves with the first one
  (it rides on it, see above), then **Follows a joint** picks the first section by itself. With
  ratio 1 the second section goes twice as far.
- Joints that follow each other in a circle are refused, with the reason in red under the field.
- A following joint is not moved by hand, by poses or by animation steps: move the joint it follows.
  Poses only store the joints that move by themselves.
- Its **Limits** do not stop it: they warn – a short red **Beyond limits** on its Distance / Angle row (rest the
  mouse on it for the whole text) – and so does Build & play. The rows under it do not move, so the field you are
  dragging stays where it is. To make it really stop there, tick **Stops at its limits** (below).
- **Moves by itself** ends the coupling; the joint stays where it is. The leading joint shows
  "Drives '…'".

<a id="follow-curve"></a>
**By a curve: cams, Geneva wheels, valves, latches**

<img class="panel" src="img/panel_4_follow_curve.png" alt="A tappet that follows its shaft by a curve: a cam that lifts 40 mm, rests and goes down, again at every turn">

Not everything moves evenly with its leader. A cam lifts a tappet, holds it up and lets it down; a Geneva wheel stands
still and then takes a quarter turn.

1. Let the joint follow as above, then press **By a curve** instead of **By a ratio**. The curve starts with the ratio
   you had, so nothing jumps.
2. The leader turns? Press **Ready shape…** and pick one: **Cam with a rest**, **Geneva step**, **Valve lift** or
   **Sine**. Type how far it moves and where in the turn, then **Use it**.
3. Or type your own points in the list: left where the leader stands, right where this joint stands then. **+** adds a
   point between the picked one and the next, **−** takes it away. The joint goes smoothly from point to point and never
   shoots past one: two points at the same height are a rest.
4. **Repeats each turn**: tick it for a cam on a shaft that keeps turning. After a whole turn the curve starts again –
   and when its last point is higher than its first (a Geneva wheel) it goes on from there, turn after turn. Without
   it the joint waits beyond the first and the last point.

**Offset** still shifts the whole curve. When the points cannot work (two at the same place, a repeating curve longer than a
turn) the line under the list says so in red, and the joint keeps its last good curve until they do.

**Two leaders at once**

<img class="panel" src="img/panel_4_follow_two.png" alt="A planet carrier that follows the sun and the ring: 0.2857 and 0.7143 turns per turn">

Pick a second joint in **Also follows** and type its own ratio. The two moves are added up. That is how a planetary gear
and a differential work:

| Part | Follows | Ratio | Also follows | Ratio |
| --- | --- | --- | --- | --- |
| Planet carrier | sun gear | S ÷ (S + R) | ring gear | R ÷ (S + R) |
| Axle cage of a differential | left wheel | 0.5 | right wheel | 0.5 |

S and R are the teeth of the sun and the ring. A planet that rides on the carrier follows the same two joints: −c and +c,
with c = S × R ÷ (P × (S + R)) and P its own teeth.

**It stops at its limit**

Tick **Limits**, type them, then tick **Stops at its limits**: the joint goes along until it reaches one, waits there while
the leader goes on, and comes along again on the way back – a bolt against its stop, a telescope section that is fully
out. Without the tick it goes on past the limit and warns, as before. A joint in an older project keeps moving as it did.

Curves, second leaders and stops work everywhere a ratio does: with motors, animation steps, poses, lead motions,
cylinders and mechanisms behind them, copies, a model update and the web 3D page. A joint that gets too much at once – more
than two curves added up, or a curve of a curve with two leaders – is refused in words: give one of them to a joint of its
own.

**Motors**

Tick **Motor (turns without end)** on a rotate joint (a drum, a fan, a drive): it has no limits and
the angle is also shown in turns ("= 2.50 turns"). In 6 Animation, the step **Run motor** turns it at a
speed you set.

Couplings, motors and their settings stay through a model update (1 Import) and in saved projects,
also when the PC does not allow scripts in project files.

