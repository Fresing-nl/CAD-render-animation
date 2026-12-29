<a id="lead-motions"></a>
### Lead motions: one slider per function

<img class="panel" src="img/lead_motions_menu.png" alt="The Lead motions drop-down on the top bar: one slider per function">

A machine does a few things – the boom goes up, the crane slews, the outriggers go out – but each of them may need
several joints, some after others. A **lead motion** puts one such function on **one slider**. Anyone – a colleague
from sales, a client in the Client view – then opens **Lead motions** on the top bar (right of the Fresing menu) and
drags: the whole function moves, live, in the right order. The joint box and poses stay for detailed work.

**The drop-down** (one click in every workspace and in the Client view):

- one row per lead motion: its name, a **slider** from 0 % to 100 % (the ends show the joint's own values when it
  moves one joint, for example 0° … 35°), **▶** and **+**;
- **▶** plays it to 100 % in its own seconds; pressed again at 100 % it plays back to 0 %; **Ctrl+Z** while it plays
  stops it and undoes the play (the same for a stop chip and **Test**), **Ctrl+Shift+Z** brings it back where it stopped;
- **+** adds it to the animation picked in 6 Animation (0 → 100 % at the end, its seconds long). In the Client
  view the row shows the slider and play button only, with stop buttons below when there are named stops.
- **Back to start** puts every lead motion at 0 %; **Keep open** shows the same sliders in a small window that stays
  open (drag it beside the model or onto a second screen); **Show every function** adds one step per lead motion, out
  and back, one after another – a film of every function in one click (with **Captions** on, each shows its name);
  **Edit lead motions…** opens the editor.
- **Show in the menu**: the drop-down lists only the lead motions with this tick on (Edit lead motions…, under the
  name); the line **"3 more not shown"** says how many are left out. Untick it for a lead motion that is only a part of
  others – **Show every function** skips those too. A new lead motion is shown.
- **◆** before a name: this lead motion is made of other lead motions. Those that are not in the menu still move with it.
- **Stop chips**: a lead motion with named stops (Edit lead motions… > Stops) shows each as a small button under its
  slider. One click plays the slider from where it is to that stop, at the lead motion's own pace – also in the Client
  view. The chip of the stop the slider stands at is pressed; a long name is cut short, hover for the whole name.
- A note next to a name, **"moved by Boom up"**: a joint of it was moved since by another lead motion (the last one
  moved wins) – or **"moved by hand"** in the joint box. Drag its slider and it takes over again.

<img class="panel" src="img/lead_motions_editor.png" alt="Edit lead motions…: the list, the rows and their buttons, and the strip of bars at the bottom">

**Making one** (Edit lead motions…, a window of its own). **+** makes a new lead motion (the first is called "Lead
motion"); double-click to rename it; the arrows set the menu's order. Then give it its joints – or other lead motions,
as bars (below):

- **+ next to the Rows list**: a list of the joints opens – click one (or type a few letters to find it). It becomes a
  row from where it is now to its upper limit. So a lead motion of one joint is three clicks: **+**, **+** by the rows,
  the joint.

Three more ways are in the fold **More ways to give it joints** (folded once it has rows):

1. **From two poses**: pick a **Start** and an **End** pose (4 Motion > Poses) and press **Use these poses**. Every
   joint that differs between them becomes a row; the machine goes to the start pose.
2. **Record**: put the machine where the function starts, press **Set start**, move the joints (the joint box, or G /
   R on a joint's part) to where it ends, press **Set end**. The joints that moved become the rows.
3. **Pick a joint** in the list and press **Add joint**; it goes from where it is now to its upper limit. Type the
   values in its row, or move the joint and press the pipette next to **At 0 %** or **At 100 %**.

Each row: the joint, its value **At 0 %** and **At 100 %** (degrees or mm, as the joint box shows them), where on the
slider it **Starts at** and **Ends at**, and how it moves there (**Smooth**, **Constant speed**, **Slow start**, **Slow
stop**). Before its part of the slider the joint stands at its 0 % value, after it at its 100 % value – so one slider
can do things one after another: outriggers out over 0–40 %, then the boom up over 30–100 %.

**Order the joints**: give each row a **Stage** (1 first, then 2, 3 …) and press **Order by stages**: the stages share
the slider in that order, each running **Overlap** % into the next. **Test** plays the lead motion 0 → 100 → 0 %. It
moves the model, so a built animation comes off: while one stands, the button reads **Test (takes the Build off)** –
Build & play brings it back.

Good to know:

- Joints that follow another joint (couplings, tables, cylinders, mechanisms) move with it and are never a row.
- A joint may be in several lead motions: the last one moved wins (above).
- On a **built** animation a slider would be put back by the animation's keys at the next frame: moving one (also ▶
  and Back to start) takes the Build off first and says so ("The animation was taken off because a lead motion moved the model").
  Build & play again to play the animation.
- Saved with the project, in backups and Save as. A **model update** keeps them; a renamed joint is followed, a joint
  that is gone leaves its row marked **missing** in red (the rest still works).
- Only the joints of the lead motion you drag are touched: a slider change costs what moving those joints by hand
  costs (measured on a 4-core test machine, without drawing the view: 0.2 ms on the test crane and the test mill,
  about 21 ms on the PC check's Heavy machine of 3,000 parts).

<a id="lead-bars"></a>
#### Bars on the slider: lead motions made of lead motions

<img class="panel" src="img/lead_bars.png" alt="The lead motions window: the rows, the bars' buttons, the warning line and the strip of bars at the bottom">

A lead motion can run **other lead motions**: "Set up for work" = "Outriggers out", then "Boom up", then "Trolley out".
Its slider then plays them in the order and over the part of the slider you give them. In **Edit lead motions…** each
row is a **bar** in the strip at the bottom of the window – joint rows too – on a ruler from 0 % to 100 %:

- **Drag a bar** to move when it runs; drag its **ends** to change where it starts and ends (whole per cent; hold
  **Shift** to snap to the other bars' ends, the stops and the quarters). **Esc** while dragging puts it back; each drag
  is one **Undo**. A click on a bar picks its row: its details show above the strip.
- **Drag the ruler** to try the slider: the model follows, and so do the sliders of the lead motions it runs. The red
  line is where the slider stands now; the small green ticks on the ruler are its stops (drag one to move it); the light
  bands are pauses, where nothing moves.
- **Add**: pick a lead motion in the field left of it and press **Add** – it becomes a bar over the whole slider. The
  field's list shows only the lead motions this one can run (never itself, none that already runs it). A lead motion
  typed there that would end up running itself, or more than 4 inside each other, is refused and the line under the
  buttons says why ("“Set up” cannot run itself."). A bar's own **Lead motion** field lets you pick any one; a loop
  picked there is shown red ("This row is left out") and is left out when it plays – on both sides of the loop, and on
  the web 3D page too.
- **All at once**: every bar over the whole slider. **One after another**: the bars end to end in the list's order –
  with **Each at its own pace** ticked each as long as its lead motion takes at its own **Seconds for ▶** (6 s and 4 s
  give 60 % and 40 %), else all equally long; **Overlap** lets each run that much into the next. **Add pause after**
  puts a pause of the size beside it after the picked bar.
- **With each lead motion it runs at its own pace: 10.0 s · Use** – how long ▶ takes when no lead motion it runs moves
  faster than its own Seconds for ▶ would play it; **Use** sets it as Seconds for ▶. The list above counts such a
  lead motion's rows as "2 lead motions" (and "1 joint, 2 lead motions" when it also moves a joint itself).
- The window is a place to work in: **Return** does not close it and **Space** does not play the animation behind it
  (**Esc** or Close closes it).
- In a picked bar's details: **From** / **To** run part of its lead motion (20 → 80 %), **Backwards** swaps them.
- **Record bars**: press it, then drag the sliders of the lead motions it should run (Lead motions on the top bar, or
  Keep open) in the order and at the pace you want, and press **Stop recording**. Every stroke of a slider becomes a bar
  (a click that makes a slider jump still gets a bar), a wait becomes a pause, and Seconds for ▶ becomes how long you
  recorded. It replaces the bars – it asks first.
- **Make the way back**: a new lead motion "… – back" whose 0 % is this one at 100 % – at first the same way reversed,
  so you can reorder its bars (outriggers in last). It is a second slider, not a step of the film: for the film's way
  back see [And back again](#there-and-back).
- **Stops**: named places on its slider (Stowed 0 %, Transport 40 %, Working 100 %): **Add stop at Now**, **Stops at the
  bar ends** (one where each bar ends – rename them), the X removes one. A Lead motion step in 6 Animation can go to a
  stop.

**The rule.** A bar can run another lead motion – all of it, part of it, or backwards. Before its bar starts, that lead
motion stands where its bar begins; after the bar, where it ends. When two bars move the same joint, the bar that
started last has it: the joint stays where the last bar left it until the next bar starts, and then follows that bar.
If the next bar starts somewhere else, the joint jumps there – the warning line says so. Lead motions can sit inside
each other up to 4 deep.

**The warning line** under the buttons is always there: "No warnings: no joint is moved by two bars at once, nothing
jumps." – or, in red, the first warning ("“Boom up” and “Boom” both move Boom between 50 % and 70 %: from 50 % the later
bar (“Boom”) has it.", "Boom jumps at 50 % (by −3°): …"). **+1 more** shows all of them in its tooltip; **Put it after**
lets the later bar start where the other one ends.

**A multi-crane lift's slider.** A load lifted by two or three cranes together is one **multi-crane lift**, with ONE
slider in this menu under the lift's name. The slider runs each crane's own lead motions (one per crane and phase)
and moves the load where the cranes hang it. Moved a crane by hand afterwards (a slew, a pose)? The slider puts every
joint of the lift's cranes back where the lift has it. Under the slider each crane has a
bar: its share of the load (tonnes and %), how much of its tandem limit it uses (of its chart when no limit was
entered) and its rope off plumb in degrees. Between two calculated positions the bar keeps the worse of their
two colours. Red warns that a check is over its limit here or at a neighbouring position. A crane's hook load is its share of the
load (the contingency counted once), its own legs' part of the slings and shackles, and its hook block. The moments the app found (Off the
ground, each hand-over, set down) are the slider's stops, under the names you gave them. In the Client view the bars
are shown, read-only. The load follows the slider in an animation, in the render queue and with scripts off too.
After reopening a project the bars say **Working out the lift…** for a moment. Changed a crane's lead motion by hand?
The lift says so: Propose again to have them worked out. Deleting the lift's slider in **Edit lead motions…** asks
first and deletes the whole lift; its load is put back where it stood. A load in a multi-crane lift cannot be hung on
one crane with Rigging's **Hang on the hook**.

