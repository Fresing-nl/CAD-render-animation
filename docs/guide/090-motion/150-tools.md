<a id="tools"></a>
### Tools

<img class="panel" src="img/panel_4_tools.png" alt="Tools: the tool list with T1 and T2, the selected tool's type, sizes and shape">

One **tool list** per project (4 Motion > CNC machine > **Tools**). Every tool of a program has a row: its
**T** number, a type and its sizes. Each tool **looks like the real one and cuts with its own shape** – also
after a tool change (M6): while T3 is in the spindle, the workpiece is cut with T3's sizes. (Cutting needs
4 Motion > Milling with the tool in the spindle as its bit and the block as workpiece.)

<img src="img/tools.jpg" alt="The eight tool types drawn from their sizes: flat end mill in an ER collet, ball, bull-nose, spot drill, drill, face mill in an SK40 holder, thread mill, T-slot cutter">

**Fill the list**

- In 6 Animation, pick a **Run G-code program** step with a program file. Then open **Tools** and press
  **Tools from the program**. It adds missing tool rows, using sizes from the program comments or the tool
  table. If you have another step selected, it uses the first program step with a file in that animation.
- **Read a tool file (Fusion, LinuxCNC)**: a **Fusion tool library** (`.json`, or `.tools` as Fusion exports it – vendor
  libraries too) or a **LinuxCNC tool table** (`tool.tbl`). New T numbers are added; a tool already in the
  list gets the file's sizes. Fields the app does not know are skipped; a type it does not have (a lollipop
  mill, a reamer, a tap) is read as the nearest type, with a note in the row (the **i** at its end).
- **+** adds a tool of the type you pick, with sizes a common tool of that type has, so it works at once;
  **−** removes it, the two buttons below copy it and sort the list by T.

**Types and their sizes**

| Type | Sizes |
| --- | --- |
| Flat end mill | Diameter, flute length, flutes |
| Ball end mill | Diameter, flute length, flutes |
| Bull-nose end mill | Diameter, corner radius, flute length, flutes |
| Spot drill / chamfer mill | Diameter, tip angle (90°) |
| Drill | Diameter, point angle (118°), flute length |
| Face mill | Diameter (at its tip), inserts, insert size, lead angle (90° square shoulder, 45°) |
| Thread mill | Diameter, pitch, flute length |
| Slot / T-slot cutter | Diameter, cutting width, neck diameter |

**Flute length** is how far up the tool cuts; a size left at 0 is what the type usually has. **Stick-out** is
how far the tool comes out of its holder (tip to the holder's nose). **Holder** draws a simple **ER collet**,
**SK40**, **BT30**, **BT40** or **HSK63** holder above the tool; leave it at **None** when your model's spindle has
its own. The line under the sizes says what the row is, for example "Flat end mill Ø8 mm – sizes from the program
comment", and the line below it the tool's **length for G43**: from the tip to the holder's gauge line (where it
meets the spindle), that is the stick-out plus the holder's length.

With **Tool lengths move the spindle** ticked (as a tool length offset G43 does), a tool that is longer than the
one in the spindle moves the spindle up by the difference, so every tool's tip is where the program says; the
spindle adjusts at the change, so no tool ever goes lower than the program says: a longer new tool is put in with
the spindle already up (when the head stays where it is), and on the way back from the change position the head
comes down onto the program's point with the new tool's length. Tools in different holders work too: a face mill 40 mm out of a 45 mm BT40
arbor (85 mm) and an end mill 38 mm out of a 60 mm BT40 chuck (98 mm) differ by 13 mm. For a tool shown by a part
or a STEP model with its holder inside, type the **Gauge length** (tip to gauge line, as on the tool's data sheet
or the presetter) into the row: it wins over stick-out + holder. Projects from before 0.2.38 whose tools all sit in
one kind of holder move the spindle as before.

**M6 without G43 for the new tool**: when the program has used G43 and a tool change has no `G43 H` for the new tool
before the next tool change, the old tool's offset stays, as on the machine: the new tool's tip runs the difference
below (or above) the program. The Build says so, for example "T2 (M6 on line 9) is 27.7 mm longer than T1 and has
no G43 H2: T1's length offset stays, so its tip runs 27.7 mm below the programmed points, as on the machine - add
G43 H2 after the M6"; the step's **Details** too, and 6 Animation > **Clash check** lists it as a clash between the
tool and the workpiece. A program without any G43 keeps every tool's own length.

**G43 a few lines after the M6** (Fusion's posts write `T2 M6`, the spindle, `G0 X.. Y..`, then `G43 Z15. H2`): the
G43 counts from its own line on, as on LinuxCNC. The rapids before it only move sideways (or up), so nothing is said:
on the machine the head is still high up at its change position there. The app brings the head back to where the M6
was, so in those rapids the new tool's tip is never drawn below the program's point; a shorter new tool runs above it
until its G43. The move with the G43 takes the spindle in a straight line to the new tool's length. Only a cut or a
rapid down **before** the G43 really runs at the old tool's length – then the Build names that line, for example
"line 31 runs at T1's length - G43 H2 comes on line 32: T2 (M6 on line 29) is 12.0 mm longer, so its tip runs 12.0 mm
below the programmed points until then, as on the machine - put G43 H2 before line 31", and the clash check shows it.

Sizes that look wrong (a tool wider than 250 mm, longer than 300 mm, flutes longer than the stick-out) give a
warning above the row – nothing is refused.

**What it looks like**

- **Drawn from the sizes** (no part, no STEP): flutes along a helix, inserts round a face mill, teeth on a
  thread mill or slot cutter, and the holder if one is picked.
- **Import STEP of the tool**: a manufacturer's STEP model of the tool, or the tool in its holder (from the
  maker's website). The app reads it like any STEP file, finds its axis and its tip, and reads its sizes into
  the row as a first guess: the **outer diameter over the flutes**, the stick-out up to where the holder starts.
  The tip: for a model lying along X with its gauge line (or the shank's end) on the file's origin – the way
  ToolsUnited and Hoffmann models come – the end the tool reaches out to from there; for a holder alone, the
  nose side (the flange sits next to the gauge line); otherwise the end on the file's origin, else the narrower
  end. **Tip at the other end** turns it round.
- **Use as this tool**: a part of your model (for example a tool standing in the carousel). At the tool change
  it disappears from there and shows in the spindle. Its sizes are read from the part too.
- **×** goes back to the shape drawn from the sizes.

Whatever it looks like, **the tool cuts with the sizes in the row**: check them after a STEP or a part was read
(fluted end mills are read on their outer diameter since 0.2.36; before, one was read too small).

**Shank, holder sizes, place** (fold): the shank diameter, the holder's nose diameter and length (from its nose
to its gauge line), the **Gauge length** of a drawn tool (0: stick-out + holder), and where the tool is when the
program starts (**Spindle**, a changer **Pocket**, the
**Bench**) – used by the tool changer.

**A tool the program uses is not in the list**: the program step in 6 Animation says "T7 (line 42) is not in
the tool list". Pick a type next to **Add T7 as** and press it: the row gets the program's sizes when the
program has a tool comment for T7. Until then T7 is drawn from the program's sizes (or as a Ø6 mm flat end mill)
and Build warns.

**A tool is in the list but has no part**: the same step also says "T3 has no part in the model" (up to three lines)
with a button **Which part is T3? Click it**. Press it, click the tool's part in the 3D view (for example the tool
standing in the carousel; Esc cancels) and T3 is shown by that part, its sizes read from it as a first guess. You no
longer have to go to 4 Motion for this.

The chips (4 Motion > Milling > Chips) follow each tool's type: a face mill throws flat commas, a drill makes
spirals; a thread mill and a slot cutter make chips like an end mill.

