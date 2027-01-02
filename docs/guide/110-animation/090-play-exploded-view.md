<a id="play-exploded-view"></a>
### Play an exploded view

An exploded view (4 Motion > Poses & exploded views) can be played in the video, shown in a still or a saved scene,
and shown all the way round a turntable.

1. Add a step **Explode to view** (**+** next to the steps) and pick the view under **View** (the one open in 4 Motion
   is picked for you). **From** and **To** (in %) say how far apart it starts and ends: 0 → 100 % opens it over the
   seconds beside **Lasts**, 100 → 0 % brings it together ("Together from …"), 0 → 50 % opens it half way.
   Add **Explode to view** again right after it for the same view. The new step starts where the last one ended.
   After a full opening it closes the machine. After a partial opening it opens the rest. You can still change both
   percentages. **Duplicate step** copies the original percentages instead.
2. The pieces move along their own lines, with the step's **Motion** (smooth, linear …). In most kinds of view they all
   move at once. In a **Realistic take-apart** they move **round after round**, each in its own part of the step: screws
   first, the last round at the end – and back to front when the step puts the machine together. Parts the view does not
   move get no keys at all – also on a model of many thousands of parts.
3. A **Back to CAD** step after it brings the pieces home again.
4. Rename the view and the step follows. Delete it and the box says "the exploded view '…' is gone": the step then
   moves nothing until you pick another one.

- **Joints, cylinders and mechanisms stand still while the view plays.** They keep the values they have at the step's
  start and move again after it, without a jump. A cylinder's rod and tube come apart like any other two parts.
- **Nothing goes through steel without a word.** Build tests every pair of pieces of a Realistic take-apart along the way
  they really go, over the whole step. Two pieces that meet are named with the frame: "'Together from Take-apart': goes
  through each other: PIN and ARM at frame 47". You see it when you moved a piece or typed its **From** and **To** by
  hand, when a joint does not stand at 0, or when a part outside the view is in the way. Look at that frame, then press
  **Reset this part** or give one of the two another part of the slider. The other kinds of view are not tested: they
  are a picture, not a way to build the machine.
- **For fitting instructions** use Make > **Assembly instructions (PDF)…** ([Assembly instructions](#assembly-instructions)):
  a page per step instead of a video.
- **A still or a saved scene:** set the slider to the % you want. To keep it, open **5 Scene & Render >
  Saved scenes**, click **+** and click **Save** in the **Save scene** window. The
  scene keeps the view's name and the %, not the places: **Use** shows it again, and an animation's **Start scene**
  list says it ("Front · Crane taken apart at 60 %"). An Explode to view step that starts at that % goes on without a
  jump. The scene's box in 5 Scene & Render > Saved scenes has the same two fields (**Exploded view** and the %)
  to change it later.
- **A turntable:** in 5 Scene & Render > Turntable video, pick a view and its % on the line **Exploded view**: the machine turns
  shown that far apart, the whole turn.
- **An Assembly sequence that ends in a view:** in a Take apart step, pick the view under **Ends in**. The parts still
  leave one after another in the sequence's order and timing, but each flies to where the view puts it instead of the
  sequence's own spread. A part that passes one still in place is said under Build, as always ("runs into").

Build takes away a view that is only shown in the window first, so every animation starts from the CAD places (or its
start scene) – never from what happened to be open.

