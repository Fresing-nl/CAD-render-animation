<a id="sequence"></a>
### Take a subassembly apart (or put it together)

<img class="panel" src="img/panel_6_sequence.png" alt="An Assembly sequence step: Take apart, Outside in, along +Z">

"How it is built" in one step: the parts of a subassembly fly out one after another to an exploded place, or come in
from there and go together, instead of many Show, Hide and pose steps.

1. Select the subassembly (in the view or in 2 Structure) and add a step **Assembly sequence** (**+** next to the
   steps). The box says how many parts move and how long the step takes.
2. **Take apart** or **Put together**. Put together is the exact reverse: the same paths backwards, and every part
   ends exactly where it belongs.
3. **Order**: **Outside in** (bolts, nuts and washers first, then the parts nearest the outside; a part waits while
   another part is still in its way), **Tree order** (as in 2 Structure) or **Reverse**.
4. **Direction**: **Along an axis** of the subassembly (**+X** … **-Z**: its own axes from CAD, so it still works when
   a joint has turned it), **Up**, or **Away from the centre**. Parts going the same way end in a neat column: the
   first one out goes furthest, so nothing flies through a part that is already out (also away from the centre: parts
   nested in each other do not end up inside each other).
5. **Distance by size** (far enough to clear the whole subassembly), or untick it and set **Distance**.
6. **Per part** (seconds each part takes) and **Overlap** (50 % = the next part starts half way through the one
   before). The step's length follows from these.
7. **At the end**: **Stay**, **Hide** (each part disappears once it is out; put together: it appears as it starts
   to come in) or **Fade**. A Put together always shows its parts again as they come in, also with **Stay**, when a
   Take apart before hid or faded them. **Trail lines** draws each part's path as a thin blue line (one trail line per part; change
   their look in **Trail lines** below).
8. Drag **Preview** to see the step in the view without building; back to 0 % (or **Build & play**) puts the parts
   back. A built animation is taken off when you start dragging (the box says so): build it again when done.

The step starts from wherever the parts are at that moment (after a joint has turned the subassembly, say) and leaves
every joint as it is, so a later step still works. Logos ride along; hoses and cables follow the parts they hang on;
hoses and chain links themselves stay out of the sequence (the box says so). A part you hid with the eye in
2 Structure stays out too and stays hidden (the box counts it). Saving a pose or a scene, or **Make product video**,
while the Preview is above 0 % puts the parts back first: the preview is never stored.

**Steps inside steps.** You can take a subassembly apart, then the whole machine, and put them together in the
reverse order: each Put together brings the parts back to where the matching Take apart found them, so the
subassembly's parts wait outside where its own Take apart left them until its own Put together. Any other order works
too: a Put together always undoes the Take apart of its own subassembly (or of one inside it), so Put together of the
small subassembly first brings it home, and the later Put together of the whole machine leaves it there. Mind what the
parts come home through: a part that stays out (a base plate the whole machine's Take apart lifted) can be in the
way – the **Clash check** shows it. Parts that sit flush
keep the same order at every Build, in the render queue and in the product video.

**Parts round the subassembly.** The rest of the model counts too: a part whose way out would run through a frame,
a beam or a wall that is not in the subassembly goes another way instead – along another axis of the subassembly
(sideways before backwards) that is clear of that part and of the parts still in place. A hidden part is not in
anybody's way. Only when no way is clear, a warning at Build names the part and what it runs into: pick another
direction or a shorter distance. A part whose straight way out runs into another part of the subassembly is named the
same way: pick another order or direction. Check the result with the **Clash check** below.

**Parts that ride on another part.** A part a joint carries on another part of the subassembly (a gripper block on a
carriage, a block in a robot's gripper) flies on its own: it leaves before the part it rides on, from where that part
has put it, and stays where it flew while the part it rode on flies out under it. Put together, it comes back last –
from where it waits, also when the Put together has other settings than its Take apart (it glides onto its new way
in, no jump).
The box counts them ("… ride on another part and leave before it").

