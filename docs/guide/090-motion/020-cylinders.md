<a id="cylinders"></a>
### Cylinders

<img class="panel" src="img/panel_4_cylinders.png" alt="Cylinders: a luffing cylinder driving the arm, stroke 100 mm">

A hydraulic cylinder or an electric linear actuator hangs between two pins: one on the machine (the
barrel's end) and one on the part it moves (the rod's eye). The app keeps both eyes on their pins: when
the arm moves, the barrel turns about its pin and the rod slides in or out.

**Add a cylinder**

1. Make the joint for the arm first (Add rotate joint above, on the arm's pivot).
2. In 4 Motion > **Cylinders**: click the barrel (the tube with its end cap and eye – in the view, or its
   row in 2 Structure) and press **Add selected** under **Barrel**. Then click the rod (with its piston and eye)
   and press **Add selected** under **Rod**.
   **Each can be several parts or subassemblies** (a barrel drawn as a tube subassembly plus a loose gland):
   Shift+click or Ctrl+click selects several, and Add selected adds to what is already there. Each pick shows
   as a row with **×** to drop it; the bin icon empties the item. A part is never in both: adding it to the
   rod takes it off the barrel.
   Under each item **Pick in the view…** takes the **part under the mouse** (a rod, not the whole arm it sits
   in): click as many parts as you need, <kbd>Esc</kbd> or a right-click ends. When parts sit fixed to the barrel
   (a ring, a hose fitting), the panel asks **Also take the parts fixed to the barrel?**; press the button so
   nothing stays behind when the arm moves.
3. Press **Add cylinder** and click the **barrel's pin** (on the machine side), then the **rod's pin**
   (on the moving part). Click the pin itself or the hole it sits in; the line at the bottom of the
   window says which one is next. <kbd>Esc</kbd> cancels.

If **Add cylinder** is grey or refuses, the line under it says why (for example a part that already moves
with a joint: remove it from that joint first).

Move the arm: the cylinder goes along (**Follows the arm**). Two cylinders side by side on one arm each
get their own entry. The list shows how far each rod is out. Scaling the whole model keeps the
stroke in the cylinder's own units in both modes.

**Set the stroke instead: Drives the arm**

Press **Drives the arm** and set the **Stroke** (how far the rod is out, 0 = fully in): the arm turns to
match, worked out exactly from the triangle pivot – barrel pin – rod pin. **Fully in**, **CAD** and
**Fully out** jump there. The arm's joint now stops where the cylinder does (its Limits are set from the
cylinder). A cylinder that pushes a carriage on a slide works the same way.

- **Closed length** (pin to pin with the rod fully in) and **Full stroke** come from the parts: how far
  the piston can go back to the end cap and out to the gland. "measured" means they were found that way;
  "rough guess" means the parts did not show it – type the values from the cylinder's data sheet.
- In 6 Animation, the step **Move cylinder** moves the rod from one stroke to another; the arm moves
  with it, at the cylinder's pace. If the cylinder, the joint limits or the reach of the arm cut the
  move short, the step check and **Build** show the stroke you asked for and the stroke the rod reaches.
  Poses and saved scenes keep the arm's position, so the stroke too.
- When drive mode is not possible, the reason is shown in red (for example: nothing moves the rod's pin
  yet, or the arm's joint does not turn about the pins' direction).

<a id="ball-ends"></a>
#### Ball ends: a cylinder or rod that points any way

<img class="panel" src="img/panel_4_ball_ends.png" alt="Cylinders: three cylinders with ball ends, a drag link and a tie rod of one part">

On two pins a cylinder swings one way only. With a **ball at both ends** it points any way: under a platform that tilts
sideways *and* forwards, on a gangway, between two parts that both move.

- **A cylinder with ball ends:** pick its barrel and rod as above, press **Add cylinder** and click a **ball** (or the
  socket it sits in) at both ends. Two balls: ball ends. Two pins: pins. **One of each, or a round shape with
  no socket round it** (a round pin head, a domed cap): a small menu asks which you mean.
- **A rod of one part** (a tie rod, a drag link, a stabiliser): press **Add rod** and click the rod. Its two balls and the
  parts they sit in are found by themselves. What sits on the rod itself (its lock nuts, screwed-on
  ends) goes along and is named in the message; other parts of the same subassembly stay. A rod has no stroke: it only follows.

**Which way up:** the rod turns the shortest way from how it was drawn, seen from the part its first end sits on. So it
never spins about its own line, and a label on the barrel stays on top. More than about 170° from how it was drawn there
is no shortest way any more; the app warns.

**Too long or too short** is always said, with the name and by how many millimetres: in the list and under it while you
move the joints, after **Build & play** (the worst moment, with its frame: it looks at the starts, middles
and ends of the steps) and in **Review**. The rod then stays on its first ball and
points at the other one; it is never stretched. For a steering, the second wheel must turn by the linkage's own table, not
one to one – see [Couplings](#couplings).

**After a model update** the ends move to where the new file draws the balls. A ball that is gone, or that no longer lies
in its socket, is named in the report.

**On the web 3D page** the animation and the film are exact. With **sliders**, a cylinder whose end is moved by two
different joints fits while one of them moves; with both moved it can be some millimetres to centimetres off. The line
under Export… says when a model has one.

A rod out further than its stroke allows shows a short red **Beyond stroke** on the Stroke row.

**Set-up: parts and pins** (the fold): the barrel's, rod's and stages' parts, each with **Add selected** and **×** per part (the
stroke is read again from all of them; the barrel and the rod keep at least one); **Stages** for a telescopic
cylinder (select its sections between the barrel and the rod, then press Add selected: each section slides out
the same share of the travel); which part holds each pin (select the part, then **Barrel pin** or **Rod pin**); **Pins again** (or **Ends again** for ball ends)
(click both ends again; clicking two balls turns a cylinder on pins into one with ball ends, and back); **Select parts**. The cylinder's pin markers show and hide with **Show joint
arrows in the view**.

Cylinders stay through a model update (1 Import) and in saved projects, also when the PC does not allow
scripts in project files. **−** next to the list removes a cylinder: its parts go back to their CAD place.

