<a id="print-model"></a>
### Print your machine – a model for a 3D printer that moves

**File > Model for 3D printing…** turns the machine in your project into a scale model for a 3D printer. The model
**moves like the machine**: every joint you made in [4 Motion](#motion) works in the print, with the joint's limits as
its stops – track sets tilt, a digging boom goes up and down, a crane slews, lifts and bends, a hook hangs on a thread.

<img src="img/print_machine.png" alt="The invented test machine as a printed model on its ground plate">

You get files for your slicer (Bambu Studio, PrusaSlicer …), one file per piece for a print service, and a **picture
sheet** (PDF) with every piece, every joint, what to buy and how it goes together.

<a id="print-window"></a>
#### Make the files

1. Show what you want to print; hide the rest (scenery, people, the load).
2. Put the machine in the pose you want to see in the window. Joints you switch off are printed in this pose.
3. Click **File > Model for 3D printing…**. A window opens.
4. **How big**: pick a scale (**1 : 50** … **1 : 200** or **Own**), or **By length** and type the longest side in mm. The
   line below says both: "1 : 100 = 325 × 84 × 84 mm".
5. Pick your **Printer**. The Bambu Lab H2S is ready; pick **Own numbers** to type another printer's build space.
6. **What moves**: every joint has a tick. Leave **The app picks** as it is, or choose how a joint is made (below).
7. Read **At this size** at the bottom: what gets thicker, what falls away, and which joint is too small – with the
   scale at which it would work. Nothing has been made yet: change the size and read again.
8. Press **Make**. The status bar shows how far it is; **Esc** stops it. You can keep working meanwhile.

<img class="panel" src="img/print_model.png" alt="The window Model for 3D printing">

When it is done a second window lists the joints that work, what to buy and what was changed. **Open the picture sheet**
shows the PDF, **Show in folder** the files: `… plate 1.3mf` (all pieces of one bed, laid out, with their names and
colours), the folder `STL` (one file per piece) and `Gap test - print this first.3mf`.

<a id="print-gap"></a>
#### First print the gap test: which gap your printer needs

Every printer leaves a slightly different gap. Print `Gap test - print this first.3mf` before the model: a small bar
with five discs that sit loose in it, five holes and a peg, for gaps of 0.1, 0.2, 0.3, 0.4 and 0.5 mm. It takes about half
an hour.

1. Turn each disc with a small screwdriver. Try the peg in each hole.
2. The **smallest gap that turns freely** is yours.
3. In the window tick **Own gap**, type it, and press **Make** again.

Then print one track set with its pivot, and the crane. When those move well, print the big pieces.

<a id="print-joints"></a>
#### How the joints are made

| In the list | What you get | For |
| --- | --- | --- |
| **Hinge** | a tongue between two cheeks, a pin through all three; it stays where you put it | booms, arms, cable guides |
| **Loose pivot** | the same, but it swings freely and leans a little sideways | track sets that must lie flat on the ground |
| **Turntable** | a round seat with a screw through its middle | a crane that slews |
| **Slide** | a tongue in a slot with a stop at each end | telescopic parts |
| **On a thread** | an eye on both sides, a thread between them | a hook |

**Pins** says what holds them:

- **M2 screw and nut** (the standard): you can tighten it, so a boom stays up. Leave it loose on the track sets, with a
  drop of glue on the nut.
- **1.75 mm filament**: a piece of printing filament pushed through. Nothing to buy.
- **2 mm rod**: steel or brass rod.
- **Printed in place**: both sides come off the printer as one, with a gap between them. No pins, but loose, and it needs a
  printer that keeps the gap open.

An eye has to be about 5 mm to hold a 2 mm pin. Where the scale gives less, the app makes the eye bigger and the sheet
says how much ("1.3 × what the scale gives"). Where even that does not fit, the joint is printed stiff and the list names
the scale at which it works. A joint without **Limits** is made for 45° each way – tick Limits on the joint for its own range.

Every joint is checked in numbers over its whole range with the finished pieces: the sheet shows the smallest room on its
way. What is **not** in the print: joints that follow another joint and motors are off until you tick them; cylinders,
hoses and cables between two parts that move against each other are left out, because a print cannot make them follow.

<a id="print-pieces"></a>
#### Pieces, thin parts and what falls away

- **Pieces**: **By colour group** (each piece one colour), **By sub-assembly**, **As few as possible** (one per moving part,
  cut only where it is bigger than the printer – cuts get pins and holes) or **All in one**. Pieces of one moving part are
  glued; each has a shallow pocket in the piece it goes onto. Pieces under 8 mm are printed in one with their neighbour. With more
  than 120 pieces that limit goes up by itself.
- **A piece that touches nothing** gets a small bridge to its neighbour when that is within 2.5 mm. Farther away it is named
  under "Look at this": glue a pin or a wire to it, or hide the part and make the model again.
- **Thin parts are made thicker**: with a 0.4 mm nozzle nothing thinner than 0.8 mm prints well, so a railing or a deck
  plate becomes 0.8 mm. Small holes close, open or inside-out faces are mended, surfaces without thickness get one.
- **What falls away**: bolts and loose parts under 2 mm on the print and parts nobody sees from outside. Change both under
  **More**.
- Everything that was changed or left out is on the sheet's last page.

<a id="print-base"></a>
#### Base plate and ground

Tick **Base plate** for a plate with the model's name, the scale and your **Logo** (a PNG or JPG), raised or sunk.
**Ground with a trench** makes the plate into ground: uneven under the track sets on one side, so you see them tilt, with a
trench where a boom goes below the tracks. **Trench at most** keeps the plate low; a boom that goes deeper then stops on
the trench's bottom.

The app works out whether the model stands by itself in every pose of the crane. When it does not, the sheet says how many
grams to put where.

The weights are worked out from the pieces' volume and the **Filling** under **More**; your slicer's number is the
better one. The app was tried with PrusaSlicer; a Bambu printer itself was not tried yet.

