<a id="way-covers"></a>
### Way covers

A **way cover** is the row of steel sections that slide into each other and cover a machine axis, so chips
and coolant stay off the guide ways. Here the sections follow the axis by themselves: you pick them once, and
every move of the axis – by hand, in a pose, in a Move joint or Run motor step, from a G-code program – opens
and closes the covers.

<img class="panel" src="img/panel_4_waycover.png" alt="Way covers: two covers on the X axis, five sections each, the last one on the carriage"> <img class="wide" src="img/view_waycover.png" alt="The test machine with a way cover on each side of the carriage, the carriage 600 mm along">

**Set it up**

1. Open **4 Motion > Way covers**. With a slide joint already made, press **Add way cover**. If there is no
   slide joint yet, select the carriage and press **Add the axis joint**, then click a hole or face to set the
   direction. This adds the first cover and picks its axis for you. Every cover of the machine is one line in the
   **Covers** list: a cover on each side of the table is two covers (name them "X left" and "X right" with a
   double-click), and covers on other axes are more lines. **+** next to the list adds the next one, **−** removes
   the chosen one. Everything below the list belongs to the chosen cover.
2. Step **1 Axis**: pick the **slide joint** the cover follows (the machine axis,
   made in Joints above). If the field is empty, you can make a slide joint here: click the carriage and press **Make one from the
   selection**, then click a hole or face for the direction. Two covers on one axis both pick the same joint.
3. Step **2 Sections (fixed end first)**: press **Add section**, click the parts of one cover section in the 3D view – any number of
   parts or subassemblies – and press Enter (Esc cancels). Do the same for every section, starting at the **fixed end** and working towards the
   moving end (the carriage). The arrows next to the list change the order; **−** takes a section out; **Select
   the section's parts** shows which parts it holds. A part can be in one section (of one cover) only, and a
   part that already moves with a joint (or follows one) is refused, with the reason.
4. **The biggest plate bolted to the carriage.** When the last section is fastened to the carriage – its parts
   are already moved by the axis joint – press **Add section** and click those parts as the last one. The list
   shows it with a pin and "carriage": it counts as a section (with five sections over 500 mm the others
   slide 100, 200, 300 and 400 mm), but it needs no joint of its own, because the axis moves it. It must stay
   the last section: adding a section after it, or moving it up, is refused with the reason. Remove it first,
   add the other section, then add the carriage parts again.
5. Step **3 Travel**: **Total movement** is how far the axis moves in all; **Read from the axis** takes it from
   the axis limits (Min and Max). **Flip direction** makes the sections slide against the axis' direction
   (rarely needed: a cover on the other side of the table still slides *with* the carriage, so it needs no
   Flip – it closes where the first one opens).
6. **Drawn at.** Was the cover drawn in CAD with the machine at mid-travel, not at the axis zero? Type that axis
   position in **Drawn at** (mm; 0 = the axis zero, the default), or pose the axis where the CAD shows it and
   press **Drawn at: read from the axis**. At that axis position every section stays exactly on its CAD place; the
   sections' shares are counted from there. The line under it says where the sections stand at 0 mm, and warns
   when "Drawn at" lies outside the axis limits. Every cover has its own "Drawn at".
7. Press **Make it**. The panel says what it made, for example "5 sections · 100 mm each · follows 'Y axis'".
   With several covers, choose each one in the list and press its **Make it**.

**How the travel is shared out.** Every section slides the same distance relative to its neighbour. With the
axis moving 500 mm and five sections, the sections stand 100, 200, 300, 400 and 500 mm from their CAD place
when the axis is at 500 mm – 100 mm each. With three sections it is 167, 333 and 500 mm. The line under
the travel fields always says what you get, in plain words.

Some covers are drawn with the **housing** (the part on the fixed side that never moves) as the first section.
Tick **Housing counts** for those: the first section stays, the others share the travel in one step less –
five sections over 500 mm give 0, 125, 250, 375 and 500 mm.

**Changing it later.** Adding, removing or reordering sections, changing the travel, Flip and Housing counts
re-share the travel at once. Press **Make it (new sections)** for any new sections. The button then reads **Make it again**. **−** next to the
Covers list (**Remove this cover**) removes the chosen cover: its sections' joints go and their parts go back;
the axis joint, the carriage and the other covers stay as they are.

**Projects from before 0.2.61** had one way cover: they open with it as the first line of the Covers list,
moving exactly as before.

Under the hood each section is an ordinary slide joint ("Way cover Section 1"; with several covers "X left
Section 1") that follows the axis (see
couplings, above), so the covers move in animations, in saved scenes and in the render queue, also on a PC that
does not allow scripts in project files. They stay through a model update (1 Import) and in saved projects.
To move the covers in a video, use the animation step **Move joint** on the axis – nothing else is needed.

