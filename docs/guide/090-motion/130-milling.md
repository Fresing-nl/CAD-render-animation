<a id="milling"></a>
### Milling

<img class="panel" src="img/panel_4_milling.png" alt="Milling: a bit, the workpiece and the state of the cut">

Show a CNC machine at work: you pick the **milling bit** and the **workpiece** (the raw block), and
wherever the bit moves through the block in the animation, material disappears – in the view, while
you scrub or play, and in the render queue. No modelling needed. The motion comes from the
animation (6 Animation): joints that move the head, the table or both.

1. Click the bit in the view. "Clicked: …" shows the part; click the bit itself, not its holder.
2. Click **Use as bit**. Under the list you read what was recognised, for example "Flat end mill
   Ø10.0 mm, 40 mm long". Flat, ball, corner radius, V-bit and drill are recognised; any other shape
   is used as it is. Several bits are allowed (for example two spindles).
3. Click the raw block and then **Use as workpiece**. It keeps its looks; from now on it shows the
   milled shape.
4. Build an animation in 6 Animation that moves the bit through the block (**Build & play**). A moment
   later the cut follows the timeline: drag the time slider back and forth, or play. The line with
   the frame number shows how big the milled shape is and how long one frame took.

<a id="milling-cnc"></a>
**A CNC machine with a G-code program** (4 Motion > CNC machine): when the machine has its tool in the spindle
and its workpiece, but Milling has neither, the Milling panel offers **Use the CNC tool and workpiece**.
One click: the tool becomes the bit (the program's other tools cut while they are in the spindle) and the CNC
machine's workpiece the block; then **Build & play**. Without it the program's path runs through the block and
nothing is cut away; the CNC machine panel says so under the workpiece and has the same button. A program that
should only move the machine and never cut: set Milling up and untick **Cut material**.

Good to know

- **Shape**: **From its shape** reads the shape from the part. When the part is drawn simplified (or
  with its holder), pick the type and type in **Diameter**, **Corner radius** or **Tip angle** and
  **Length** yourself. **Tip at the other end** turns the bit round when the wrong end cuts.
- **Finished part (optional)**: click the CAD model of the finished part (in the same place as the
  block) and **Use as finished part**. The bits never cut below its surface, so the end result is
  exactly the CAD part even when the motion goes a little too deep. It is hidden: it is only the
  limit. The **X** next to it stops using it and shows it again.
- **Detail**: **Fine** for close-ups (the bit's circle has 64 corners), **Normal**, **Fast** for long
  programs.
- **Cut material** off shows the block as it came from CAD; the set-up is kept.
- **Cut faces**: the faces the bit makes get a look of their own, the block keeps its look outside.
  **Automatic (fresh cut)** makes it from the block's material in 3 Looks: any aluminium (sawn plate,
  anodised, profile) cuts to bright *Aluminium, machined*; raw, ground or plated steel to *Steel,
  machined*; stainless to machined stainless; cast iron to bare grey machined iron; brass, bronze and copper
  to the same metal, brighter; plastics to the same plastic, a little more matte. A painted block – every
  imported part is painted until its group gets a material – cuts to *Aluminium, machined*: the metal under
  the paint. Glass, wood, rubber and concrete stay as the block. **Same as the block** shows the cut in the block's own look; **Pick a material…** takes
  any ready-made material (one that takes a colour uses the block group's colour). The line under it says
  what the cut faces show. A face of the block that is only partly cut keeps the block's look. Renders in
  the queue show the same. Cut faces also show the marks of the tool: see **Tool marks** below.
- A logo or text on the block (3 Looks > Logos & stickers) stays where it is while milling, and can be
  changed as usual.
- After a change to the animation the cut is read again by itself (in the render queue too, before
  it renders). **Reset workpiece** starts again from the uncut block if something does not look right.
- **More > Remove the milling set-up** removes the set-up: the block is whole again.
- A model update (1 Import) keeps the set-up when the bit and the block are still in the model.
- Straight moves are cheap; curved moves (arcs) cost more. Measured on the 2-core test machine with a
  200 × 200 mm block: about 4 ms per frame for a zig-zag pocket with a flat Ø10 bit, 11 ms with a
  ball Ø10, about 11 ms for a round pocket made of short pieces.

<a id="milling-fast"></a>
#### Long programs: Fast 3-axis

A finishing program from CAM (or from **Make a toolpath**) is thousands of short moves. Cut exactly, one
move after the other, such a program took minutes to work out. With **Fast 3-axis** ticked (4 Motion >
**Milling**, under **Detail**; on by itself, also in projects from an older version) a long program is worked
out as a height map instead: the lowest point the tool reached above every spot of the block.

- **What it takes:** programs of 3,000 moves or more, and shorter ones (from 300 moves) whose passes lie close
  together; of those the moves where the tool points straight at the block along one of the block's own axes,
  with a flat, ball or corner-radius mill that reaches above the block's top.
- **What stays exact, as before:** short programs; V-bits, chamfer mills and drills; side cuts with a T-slot
  cutter or any bit that undercuts; tilted and rotary moves (4th and 5th axis); a tool so short that it would
  tunnel under the surface. One program can have both kinds of moves: they are joined.
- **What you see:** the same block, the same cut faces and tool marks. Measured on the 4-core test machine
  with a finishing program of 40,000 points (ball Ø6, 100 × 60 mm, passes 0.3 mm apart): the whole cut in
  3.5 seconds instead of 2.4 minutes, 30,000 faces instead of 256,000. The line under the settings says how
  many moves went into the height map ("… 14,008 cutting moves, 14,008 as height map, 0.2 mm grid"). A program
  with many walls and steps (roughing) is as much faster, but gets more faces than the exact cut.
- **How exact** (Detail **Normal**, a grid of 0.2 mm; all of it halves at **Fine**; a block larger than about
  0.3 × 0.4 m gets a coarser grid, the line says which):
  - surfaces and walls are within 0.03 mm of the exact cut; walls stand upright where the tool went;
  - the fine ridges between two finishing passes are left out when they are lower than about 0.012 mm (with
    a Ø6 bit 0.015 mm, with a Ø10 0.026 mm: the exact cut's own many-sided bit is that much off the round one):
    the face is smooth there and shows the tool marks;
  - the steep, rounded strip under a rim or at the foot of a wall (a ball cutting deeper than two thirds of
    its radius, the fillet a corner-radius mill leaves, where the ramps of a flat bit start) is up to about
    0.1 mm off, mostly less;
  - a sharp outside corner of a wall can be up to 0.2 mm off; a rib of material left between two cuts is kept,
    also when it is thinner than the grid;
  - with **Finish at the CAD part**, where a finishing pass ran right on the finished part, the surface shows
    0.0125 mm over the part (the fine ridges' height); where the bit went deeper, the part's own faces show.

  For a close-up of such a spot pick Detail **Fine** or untick **Fast 3-axis**: every move is then cut exactly.

<a id="tool-marks"></a>
#### Tool marks

<img class="wide" src="img/milling_marks.jpg" alt="Close-up of the milled test block: the wide arcs of a face mill on a faced strip, a pocket with finer arcs on its floor and lines on its walls, a drilled hole with rings">

A cut face shows the marks of the tool that made it, in the direction the tool went – like a real part off
the machine. The picture is the test mill after a Ø50 face mill, a Ø10 end mill and a drill, with the marks
drawn 7 times further apart than real.

What you see

- A **faced top** shows arcs with the tool's radius that follow the path and bulge the way the tool went. A
  **pocket floor** shows the same arcs, finer and smaller.
- **Walls** show fine upright lines, one per tooth. A wall cut in several depths shows a level line where
  each depth starts, as on a real part.
- A **drilled hole** shows rings, on its wall and on its bottom (one ring per turn of the spindle: F / S). So
  does a spot where a tool only went straight down.
- A ball end mill and a corner radius leave fine lines across each pass, a chamfer mill lines along it.
- **Walls** and **floors** are bright satin metal: a wall cut with the side of the tool scatters the light, so it
  never turns into a dark mirror of the room – also in EEVEE, where a pocket's walls used to show black. A floor
  is a little satin too and keeps its crisp arcs.
- The **sheen** follows the marks: on a faced top the bright band swirls with the arcs when the camera or the
  light moves. Cut faces no longer show dark patches in reflections. A floor stays flat up to the edge where it
  meets a slope, also where the slope is only a little steeper (the strips a ball end mill leaves).
- An area that a later tool cuts again shows the new tool's marks; everything else keeps the old ones.

The settings are in 4 Motion > **Milling**, under **Cut faces**. They show whenever the cut faces have a look
of their own (not with **Same as the block**):

- **Tool marks**: on by itself, also in projects from an older version. Untick it for the plain machined look
  on every cut face.
- **Mark size**: **1** is real when you look close. Real marks are often only 0.05 to 0.3 mm apart – finer
  than a pixel from half a metre. So the app never draws them closer together than a few pixels: further away
  it draws every second, fourth, eighth … mark, and blends smoothly from one to the next while the camera moves.
  The arcs and lines stay readable at any distance, without stripes that wander over a wall (moiré) or a sandy
  shimmer; in a picture of the whole machine they fade into the sheen. You do not need to set anything. Raise
  Mark size (up to **10**) only when you want bigger marks, also up close.
- **Strength**: how deep the marks look. **1** is a normal fresh cut; lower for a fine finishing cut, higher
  for a rough one. The material counts too: crisp on aluminium, finer on steel, dull on cast iron, faint on
  plastic.

Changing Mark size or Strength shows at once; nothing is worked out again.

Where the distance between the marks comes from

- With a **Run G-code program** step: from the program's feed (F) and spindle speed (S) and the tool's number
  of teeth. F900 at S3000 with a face mill gives one arc every 0.3 mm; an end mill with 3 flutes at the same
  feed and speed gives a mark every 0.1 mm.
- Without a program (the bit is moved by joint steps): a typical feed for what the block is made of, for
  example 0.05 mm per tooth in aluminium, 0.03 mm in steel.
- The line under the settings says which one is used: "Marks from the program: F900 S3000, 5 inserts" or "No
  program: typical feed for aluminium (0.05 mm per tooth)".

Good to know

- The marks need no **Auto Run Python Scripts** and show everywhere the cut shows: in the view (rendered
  view), while you scrub or play, in pictures, turntables and renders in the queue.
- A save, a reopen and a model update keep them.
- Look at them in rendered view: the grey solid view shows no materials.
- A block that is still **painted** (as it is imported) shows bare machined aluminium where it is cut: the
  metal under the paint. For steel, brass or plastic give its group that material in 3 Looks; the line
  "Cut faces: …" says what the cuts show.
- While you scrub or play, the block is shaded the quick way, so scrubbing is as fast as before. A moment
  after the frame stands still – and in every render – it gets its exact shading, without dark patches.

<a id="chips"></a>
#### Chips

<img class="panel" src="img/panel_4_chips.png" alt="Chips: how many, what they are made of, Clear chips">

While the bit cuts, chips fly off it – in the spindle's turning direction, up out of the cut – and land
on the block, the table and the machine bed, where they pile up. They look like the real thing for the
workpiece's material and the bit:

| Material | End mill | Ball end mill | Face mill | Drill | Engraving / V-bit |
| --- | --- | --- | --- | --- | --- |
| Aluminium | shiny curls | small commas | flat commas, thrown far | long spirals out of the hole | fine dust |
| Steel | blue-brown commas (temper colours) | small commas | commas | spirals | dust |
| Stainless steel | longer commas, a little golden | small commas | commas | spirals | dust |
| Brass / bronze / copper | small crumbs | crumbs | crumbs | short commas | dust |
| Cast iron | grey crumbs | crumbs | crumbs | crumbs | dust |
| Plastic (POM, PE, nylon, acrylic) | long ribbons in the block's colour | ribbons | ribbons | spirals | short ribbons |
| Wood / MDF | shavings with dust | dust | shavings | shavings | dust |

1. Set up milling first (above), so the bit cuts in your animation.
2. Open **Chips** (under Milling) and pick **Few** or **Realistic**. The chips are worked out at once;
   the line under the settings says how many and how long it took.
3. Scrub or play: the chips fly while the bit cuts and stay where they land. Renders in the queue show
   them too – the queue works them out by itself before the first frame.

Good to know

- **Material**: **From the workpiece** reads it from the block's name ("BLOCK AlMg3", "Plaat RVS 316",
  "POM blok", "MDF plaat" …), then from its material in 3 Looks; the line under it says what was found and
  why. Pick a material to choose yourself.
- **Few** shows about one chip in eight (at most 3,000 at a time) and is quick. **Realistic** makes as
  many chips as the removed material would (at most 25,000 at a time; when there are more, the oldest
  lying ones shrink away).
- Chips lying on the block are gone when the bit cuts there later. Chips on the table move along with the
  table; chips that fall off the table stay on the machine bed (or the floor).
- **More > Spindle turns**: clockwise (M3, the usual) or counter-clockwise (M4): the chips fly the other way.
  **More > Coolant mist** adds a fine mist of drops around the bit that fades after a moment.
- **Clear chips** removes every chip from the project and sets Chips to None.
- The same set-up gives the same chips every time, on every PC, whatever frame you look at first.
- Chips land on what is below them seen from above: they do not land on the head or a part that hangs over
  the table, and they do not bounce off the head.
- Working them out and rendering them takes time. Measured on the 2-core test machine (test mill, rendered
  on the processor at 640 × 360, Preview):
  - working them out: under 1 s for a short cut; about 4 s for a 46-second pocket program (1,158 frames);
  - one rendered frame, slot 50 × 10 × 5 mm in aluminium: 26.0 s without chips, 26.5 s with Few (150 chips),
    28.8 s with Realistic (1,218 chips in the picture);
  - a bigger cut (90 × 10 × 15 mm): 24.4 s without chips, 32.2 s with about 6,200 aluminium curls (+32 %),
    29.9 s with 25,000 brass crumbs (the limit, +23 %);
  - showing a frame in the view: 8–17 ms on top of the milling.

<a id="air-blast"></a>
#### Air blast

<img class="wide" src="img/air_blast.jpg" alt="The test mill after a pocket: without air the block is covered in chips, with air blast it is clean">

On a real machine, air blows the chips away while it cuts, and the operator blows the part clean at the end.
The app does the same, so the finished part stays visible. Air needs a **Run G-code program** step (the
program says when air is on) and chips (above).

1. In 4 Motion > **CNC machine**, open the fold **Air blast**.
2. **Air on code** / **Air off code**: the M-codes your machine uses – **M7** and **M9** on most machines
   (M9 always stops M7 and M8), or a user code **M100 … M199**. The air blows from the on code to the off
   code. **Air always on while the spindle turns** is for programs without an air code.
3. **Air from**:
   - **Through the spindle**: the air comes out at the tool's tip, blows down along the tool and moves with
     it. Where it hits the floor of the cut it fans out and blows the chips away round the tool.
   - **External nozzle**: click the nozzle part in the view and press **Use as nozzle** (its tip is read
     from its shape: the end nearest the workpiece), or press **Click point** and click the spot where the
     air comes out. It blows towards the middle of the workpiece; **Aim at the workpiece** aims it again,
     the arrows button turns it round, and the fold **Nozzle tip and aim** lets you drag the direction. The
     nozzle moves with the part it is on (the head, or it stands still on the frame).
4. **Strength** (Soft / Normal / Strong), **Cone angle** (how wide the jet spreads) and **Reach** (how far it
   blows). Normal blows most chips off the part from a nozzle within about 10 cm of the cut; from further
   away use Strong.
5. **Show air** draws the jet as a faint cone while the air blows (off by default: real air is invisible).
6. Build the animation in 6 Animation. The step says when air is on ("Air: on 1 time, 3.1 s in all"),
   **Details** too, and 4 Motion > Milling > Chips shows it.

Chips that fly through the air are pushed away, chips lying in the jet are picked up again and land further
away – on the table, the machine bed, in the corners – not back on the part. The same frame gives the same
chips every time.

**Blow the part clean at the end**: tick it in the Run G-code program step and set **Time at end** (2 s,
0.5–10 s). The step gets that much longer: the tool goes up (15 mm over the highest cutting move), the air
blows with the valve fully open, and the last frames show the clean part. Through the spindle the tool goes
over the cut area in passes; an external nozzle blows from where it is. It works with or without air codes
in the program.

Measured on the test mill (a 60 × 40 mm pocket, 4 mm deep, in 4 s of video, chips Realistic, about 6,200
chips, on the 4-core test machine, as in the picture above): 1,560 chips lie on the block at the last frame
without air; with air through the spindle (Normal) 0; from a nozzle on the head (Strong) 8; with only **Blow
the part clean** (2 s) 0. Working the chips out took 0.7 s without air and 0.9 s with air and a 1 s clean
blast; showing a frame in the view 14 ms without and 12 ms with air; one rendered frame (processor,
800 × 560, 32 samples) 19.7 s without and 18.7 s with air.

<a id="coolant"></a>
#### Coolant

<img class="wide" src="img/coolant.jpg" alt="The test mill cutting a pocket with flood coolant at 15,000 rpm: two blue hoses squirt milky coolant at the tool, the jets' ends bend round with the turn, a fine spray flies off flat, the block is wet">

A milling video with coolant looks like the real machine: when the program says **M8**, milky coolant squirts
from the nozzles onto the tool, splashes where the tool cuts, the block, the table and the vise get a wet sheen
and the chips come out wet. **M9** stops it and the parts dry a few seconds later. Coolant needs the CNC machine
set up (above) and a **Run G-code program** step; milling and chips are not needed, but they get wet too.

<img class="panel" src="img/panel_4_coolant.png" alt="CNC machine > Coolant: automatic hoses, liquid, flow, wet sheen, drying, draft, the M-codes">

1. In 4 Motion > **CNC machine**, open **Coolant** and tick **Coolant** in its title.
2. Where it comes from:
   - **Automatic** (the default): the app adds flexible hoses (the blue Loc-Line look) on a ring round the
     spindle, aimed at the tool's cutting edges. **Hoses**: 1 to 4 (2 is the default). **Turn hoses** turns
     them round the spindle, for example so they do not hide the tool from the camera. After each tool change
     they bend again to the new tool's length. **Show hoses** off: only the liquid shows (when your model has
     its own hoses in about the same place).
   - **Parts of the model**: click a nozzle part in the view and press **Use as nozzle** (the coolant comes
     out of its end nearest the tool), or press **Click point** and click the spot where it comes out. Add every
     nozzle this way. For the nozzle selected in the list, **Aim at the tool** aims it again, the arrows button
     turns it round, and the fold **Nozzle tip and aim** lets you drag the direction. A nozzle moves with the
     part it is on.
3. **Liquid**: **Emulsion** (milky white, see-through – most machines) or **Cutting oil** (clear, slightly
   yellow). **Flow**: low gives thin streams and few drops, full gives thick streams and a lot of splash.
4. **Wet sheen on block, table and vise**: they get a little darker and a clear, glossy wet film with drops on
   the sides while coolant flows (milled walls and floors stay bright metal under the film); **Dries in** (4 s) is how long they stay wet after M9. The parts that get wet are found by themselves
   at **Build & play**: the workpiece and the parts round it and under it (not the head).
5. **Draft**: plain streams without splash and drops, for working in the view; switch it off for the video.
6. In 6 Animation, the Run G-code program step has a **Coolant** setting:
   - **From the program** (the default): **M8** floods, **M7** mists, **M9** stops both. The step says what it
     found, for example "Coolant: flood 1 time, 4.7 s".
   - **Flood while cutting** / **Mist while cutting**: for programs without coolant codes – coolant whenever
     the spindle turns.
   - **Off**: no coolant in this step, whatever the program says.

   Then press **Build & play**.

<img class="panel" src="img/panel_6_gcode_coolant.png" alt="The Run G-code program step with its Coolant setting and the line Coolant: flood 1 time">

**Mist** (M7) shows a fine cone of tiny drops from each nozzle instead of a solid stream, and wets the parts
less. **M7 and the air blast**: Air blast also uses M7 by default. With coolant on, M7 then switches on mist
**and** the air (mist is air with drops), and M9 stops both, as on LinuxCNC. To keep them apart give Air blast
another code (for example M100), or set **Mist code** to 0 so M7 is only air. The codes are in the fold
**Codes** (Flood code, Mist code, Off code), for machines with their own numbers.

**The spindle speed and the tool's size set the splash.** Coolant that touches a turning tool leaves it at about the
speed of the tool's rim (a Ø10 mm tool at 1,000 rpm: 0.5 m/s; at 6,000 rpm: 3.1 m/s; at 15,000 rpm: 7.9 m/s; a Ø50 mm
face mill at 3,000 rpm: 7.9 m/s), in the turning direction (M3 clockwise seen from above, M4 the other way), in a
flat band at the height where the jets meet the tool:

- **Slow (rim below about 1 m/s):** the liquid wears the tool as a film that turns with it and runs down the flutes
  to the tip, and drops off in a few streams of big drops from the flute edges.
- **Faster:** the drops fly off flat and get finer the faster the tool turns – big drops up to about 2 m/s, a fine
  spray from about 5 m/s, a mist above about 15 m/s. Fine drops are slowed by the air within a few centimetres; big
  ones fly further and fall.
- **Fast (rim above 5 m/s):** a fast tool turns a layer of air with it. It bends the end of each jet round a few
  mm before the tool and breaks part of it into a fine mist that swirls round the tool, so less reaches the tool and
  less splashes off it. The faster the tool and the weaker the jet (a low **Flow**), the more is turned away:
  a Ø10 mm tool with full flow, none at 9,000 rpm, about a quarter at 15,000 rpm, two thirds at 40,000 rpm.

The speed comes from the program's **S** words, read again at every **Build & play**. Projects built with an
older version show the splash as before until you press Build & play once.

The splash is strongest while the tool cuts and weaker while it moves through the air with coolant on. Wet chips
leave the tool slower, hardly bounce and stay closer to the cut (on the test mill the pile was about a quarter
narrower), and they look darker and shinier until the parts dry.

Every frame of the coolant comes from the frame number alone – there is no simulation to run first – so the
render queue can render frames in any order and a frame always looks the same.

Measured on the test mill (a pocket with flood, two automatic hoses, 800 × 450, Cycles 64 samples on the processor
of the 4-core test machine): 42.0 s per picture without coolant, 47.1 s with it (+12 %: the jets, splash and hoses
about 7 %, the wet sheen about 5 %); EEVEE showed no difference. Working out a frame's coolant in the view takes
about 3.5 ms (with the speed-driven splash of 0.2.200: 3.2–3.6 ms on the 4-core test machine).

Not yet: coolant through the spindle (through the tool), mist or steam in the air. Coolant that collects in the
cut and runs off the table: **Liquid on the machine**, next.

<a id="coolant-liquid"></a>
#### Coolant liquid on the machine

<img class="wide" src="img/coolant_liquid.jpg" alt="The test mill after a pocket and a slot were cut with flood coolant: milky coolant fills the pocket, lies on the table and in its T-slots, and has run off the table's end into the chip tray">

With **Liquid on the machine** ticked (in the Coolant panel, under Draft) the coolant does not vanish when it
lands: it **fills the pockets and slots** the bit cuts, **spills over the block onto the table**, runs **along the
T-slots and off the table's ends into the chip tray**, and the tray runs **down its drain**. It moves with the
machine: when the table stops hard the liquid sloshes, and it is thrown off the spinning tool. After **M9** a
closed pocket stays full (as on a real machine), the table and the tray run dry, a thin film stays as the wet
sheen.

1. Set up the CNC machine, **Milling** (4 Motion > Milling: the liquid fills what the bit cuts) and **Coolant**
   as above.
2. Tick **Liquid on the machine**. Next to it: how much flows (Flow 0.7 = about 14 l/min, a VMC's flood pump;
   Flow 1 = 20 l/min).
3. **Detail**: **Draft** (4 mm squares on the table, 10 mm in the tray) to try things, about 4 times quicker;
   **Normal** (2 mm and 5 mm) for the final video.
4. Press **Build & play**. A moment later the app works the liquid out by itself; the panel shows how far
   ("Working it out: 45 %") and you can keep working. **Cancel** stops it (it then waits until you build again,
   change a setting – Flow, Detail or the like – or press **Work out**). **Esc** does not stop it: it stops
   the playback, as everywhere else.
5. **EEVEE look** (Cycles always shows the liquid milky and see-through): **Clear** (see-through with ray-traced
   refraction, the closest to Cycles, may look grainy at few samples), **Milky** (smooth at any sample count, the
   table does not show through) or **Blended** (smooth, the table shows through faintly). Pick the one that looks
   best on your graphics card; changing it needs no new work-out.

What the liquid lies on is found by itself: the parts that move with the block (the table, clamps, the block
itself as it is cut) and the parts that stand still under them (the chip tray, the bed). A part named
**COOLANT DRAIN** is the drain (else the liquid stays in the tray). In the 3D view in Solid shading the liquid is
a light grey sheet.

The work-out is kept in a folder next to the project (`<project>_liquid`) and used again as long as nothing it
depends on changed (the program, the model, the coolant or the liquid settings) – opening the project again,
rendering in the render queue or changing the EEVEE look does not work it out again. Every frame is read from it,
so a frame always looks the same.

How long it takes, measured on the 4-core test machine with the test mill's 16 s test program (385 frames, the
whole table wet): Draft about 16 s, Normal about 50 s; on disk about 0.8 MB (Draft) and 2.4 MB (Normal) per second
of video. A PC with more cores is quicker (the work is shared over all its cores); how long a 10-minute program
takes on your PC is the PC check's Heavy line "Milling: coolant liquid of a 10-minute program".

**On a 4th axis** (a bar turning on a rotary table) the liquid lies on the bar itself – in four strips round it
(top, front, bottom, back as it stands at the start) that turn with it – and on the table under it. It fills a
pocket cut in the bar, runs round the bar and drips onto the table; when the bar turns, a pocket tips over and
empties, and what is underneath drips off. **On a trunnion** (a cradle that tilts, a C table that turns) it lies on
the C table with the block, on the cradle and on the table: when the cradle tilts, the pools run to its low side
and spill onto the cradle, the table and into the tray. Nothing to set: the app finds the levels from what moves
the block.

On the turning bar a full flood stands as a film a few mm thick (more than on a real bar): the liquid is worked out
as layers on surfaces, and 14 l/min on a bar 50 mm across is a lot for that. A lower Flow shows a thinner film.

**The six checks** of the liquid (test tour, set "Coolant liquid – six checks"): a closed pocket fills and holds
its volume, an open slot drains at its end, a plate tilted slowly spills at the angle geometry says, a sloped
tray empties down its drain, a box stopped hard sloshes at its natural period, nothing gets through a wall one
square thick. Each stop shows its number.

Not yet: chips carried by the liquid, the air blast pushing it out of a pocket, liquid in a T-slot's undercut (only
what the top shows counts), the web 3D model.


<a id="toolpath"></a>
#### Make a toolpath

<img class="panel" src="img/panel_4_toolpath.png" alt="Make a toolpath: stock and finished part, the roughing and finishing tool, leave stock, step-down, stepover, scallop height, pass direction, Detail, Coolant, Make toolpath and its result">

The app can write a roughing and finishing program for a video of your part.
**Before machining, always check the program in the control’s own simulation first.**
Check the start position above the raw block, work zero, tool lengths, tool changes, travel and clamps.

<img src="img/view_toolpath.png" alt="The toolpath test model after the program the app made: the block cut down to the part with its rounded boss, dome and pocket; the stock under the overhanging cap stays">

1. **Milling** (above): the raw block as **workpiece** and the CAD part it becomes as **finished part** (both at
   their place in the model: the part inside the block).
2. **4 Motion > CNC machine**: the X, Y and Z joints, the tool in the spindle, the block as **Workpiece** and the
   work zero (usually the top centre of the block). Add your tools to its **Tools** list (a face mill or end mill
   for roughing, a ball or bull-nose end mill for finishing).
3. Open **Milling > Make a toolpath**, pick the **Roughing** and the **Finishing** tool from the list. Allowed:
   flat, ball and bull-nose end mills, and face mills (for roughing). Pick **None** to leave a pass out.
4. Check the settings (below) and press **Make toolpath**. A progress line shows; **Cancel** (or Esc) stops it and
   changes nothing.
5. The program is written next to your project (`<project> toolpath.ngc`) and added as a **Run G-code program**
   step to the animation shown in 6 Animation (a new animation "Toolpath" when there is none). It plays in 30 s
   (**Fit into**; change it in the step). Press **Build & play**: spindle, tool change, coolant, chips and the
   drawn toolpath work as for any program.

<a id="toolpath-file"></a>
**Show in folder** (under Make toolpath) opens the folder with the program selected, to copy it to the machine.
**Save as…** writes it under a name and in a folder you pick (a USB stick, the network); the step keeps its own file
next to the project. Before you save the project, each program has its own temporary folder.
If the file is missing or differs, playback and Save as… use the copy kept in the project.

The settings

- **Leave stock** (0.3 mm): what roughing leaves on the part for the finishing tool.
- **Step-down** (3 mm): how deep roughing cuts per level. Flat faces of the part (pocket floors, tops of bosses)
  get a level of their own, so they are roughed evenly.
- **Stepover** (50 %): how far apart the roughing lines are, as a share of the tool's diameter.
- **Scallop height** (0.01 mm): the ridges a ball or bull-nose tool may leave between two finishing lines on a flat
  face; the lines are set that close (a Ø10 ball: 0.63 mm apart).
- **Pass direction**: the direction of the lines (0° = along X).
- **Detail**: **Draft** is quickest (fewer lines and moves); **Normal**; **Fine** follows round shapes closest. The
  finish follows the surface within the selected tolerance.
- **Coolant**: flood (M8), mist (M7), the air-blast code of the CNC machine, or none.
- **Speeds and feeds** (fold): left at 0 they are worked out from the stock material (aluminium, steel or POM,
  read from the stock's material in 3 Looks or picked) and the tool's diameter and flutes, at most 15,000 rpm.
  Positive values you enter are used directly. A ramp runs at half the feed.

How it cuts

- **Roughing** covers the full width of the block. Each level is cleared in lines across (zigzag), then the tool
  goes once round the walls. It uses a 3° ramp where there is room. With **Roughing** set to **None**, the stock
  outside the finishing passes stays. Start with a block already roughed to shape in that case.
- Rapid moves stay above the raw block. The tool approaches the cut and lifts out at feed speed.
- **Finishing** runs lines across the whole part at the pass direction. The tool follows the part's top within the
  detail's tolerance; on the test model it went at most 0.007 mm into it (the limit is 0.01 mm).
- **Holes through the part** are not drilled: the tool goes over them, the stock in them stays.
- **Undercuts** (faces that look down, under an overhang) cannot be reached from the top: the stock under them
  stays, and the result says so ("Undercut: … mm²").
- Only 3 axes, from the top (+Z of the work zero). Before writing, the app reads back the moves and checks
  the holder selected in **Tools** against the stock. It counts uncertain material as still there. If the holder
  might touch, check the tool and its stick-out. Run 6 Animation > **Clash check** on the built animation
  for the spindle, fixtures and other machine parts.

Make toolpath again after changing a setting. The same step gets the new program. If a different file already
exists at the destination, the app asks before replacing it, even on the first Make.

Earlier measurements before the extra clearance moves on the 4-core web test machine, test model (block 120 × 80 × 40 mm with a pocket, rounded boss, dome and
an overhanging cap; flat Ø10 roughing, ball Ø10 finishing; reading the path before the cut: 1–2 s):

| Detail | Moves | Making it | Cut to the end in the view |
| --- | --- | --- | --- |
| Draft | 4,541 | 8 s | 39 s |
| Normal | 7,326 | 14 s | 59 s (75 s with the finished part kept as the limit) |
| Fine | 8,993 | 29 s | 106 s |

