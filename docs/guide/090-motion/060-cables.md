<a id="cables"></a>
### Cables and paths

A power cable or a steel wire rope runs over rollers, sheaves and chutes. In the CAD file it is one stiff solid,
drawn along its route. Here it **runs**: you give it one speed in m/min, the app draws the cable along its whole
route, and everything it touches turns at the right speed – the winch drum, the sheaves, the rollers. The
pattern on the cable (the yellow stripes of a power cable, the strands of a wire rope) runs along with it, so
you see it move. (A hose that hangs and bends is the other panel: **Hoses and drag chains**, above.)

<img class="panel" src="img/panel_cables.png" alt="Cables and paths: one wire rope in the list, the look, the list What it touches and the two ends">

<img class="wide" src="img/view_cables_rope.jpg" alt="The test machine: a wire rope from the winch drum over two sheaves on an A-frame, two V rollers and a chute">

<img class="wide" src="img/view_cables_winch.jpg" alt="Close up: the winch drum full of wire rope, layer on layer between its flanges, the rope coming off its top layer">

**Add a cable**

1. Click the cable or the wire rope in the 3D view. It is the solid that is drawn along the route in the CAD
   file. (Parts named like a cable or a wire rope are found by name: **Add all … found by name** adds them all.)
2. In 4 Motion > **Cables and paths**, press **Add cable**. (Nothing selected: press it and click the cable.)
3. The cable gets a line in the list, and the list **What it touches** fills. The cable is drawn with its
   look: black with yellow stripes, or steel strands.

<a id="draw-cable"></a>
**Draw a cable route** (no cable in the CAD model)

1. In 4 Motion > **Cables and paths**, press **Draw cable route**.
2. Click where the cable **starts**: a winch drum or a carousel (the cable starts wrapped on it, from where you click),
   or a point on a part. Is the wire on the drum a part of its own, click that wire: [the whole drum turns with
   it](#drum-turns), flanges and shaft too.
3. Click each **sheave, roller or chute** it runs over, in order, on the side the cable passes. Look at a sheave from
   the side, from the top or from a corner: its rim, its flat side, its hub, its pin and the hole in the frame it sits
   in all mean that sheave, and the cable lies in its groove on the side you click. (Right on its middle there is no
   side: click nearer the rim.) Wrong side? Click the same part again and the cable passes on its other side, or press
   **Flip side** in the list later. A **tensioner** (a part named like one, its tracks not added yet):
   **one click** on it – its frame, a track – takes the cable rollers between its tracks, in the cable's order.
4. Click a **flat face** of the part where the cable ends (one that is not a wheel) – it is drawn at once – or press **Enter** for a **free end**: the cable
   goes on from the last thing you clicked the way it runs there – off a **sheave** or a **drum** it hangs straight
   down; off a **chute** it follows the chute as far as its curve goes (at most a quarter turn) and runs straight on
   from where the chute ends; off a **roller** or a **tensioner** (its rollers, or its grip when it has none) it runs
   straight on in the line of the cable. While you move the mouse, the text beside it says what a click there does ("Flat face – a
   click here ENDS the cable", "a click takes the cable rollers between the tracks of 'TENSIONER'").

<img class="wide" src="img/view_drawn_cable.jpg" alt="A wire rope drawn by clicking the drum, two sheaves and the chute">

The app lays the cable tight over what you clicked and then reads it as it reads a CAD cable: it gets the same list
**What it touches** (rollers it lies on are found by themselves), every sheave, roller and drum turns with it, and
Build, the re-bake and the web 3D model work as for any cable. It starts as a **wire rope** of the standard size
nearest 20 mm: change its kind, colour and size under the list (see **Cable kinds** below), with **Speed from** as for
**Add cable**. Backspace, Ctrl+Z and Esc work as in **Draw hose** (Backspace after a tensioner takes back all its
rollers). A drawn cable can replace the CAD part of a simplified cable: see **Replace a simplified CAD hose, chain or
cable** above.

What to click next stays written at the top left of the 3D view while you pick. **A very big part** (a frame with
hundreds of holes and rounded edges): the first time the mouse comes over it, the app works out in short steps which of
its round faces it could turn about – the text beside the mouse says what a click does once that is known, a few
seconds on a part of 600,000 triangles, and the view keeps answering meanwhile. A click that comes before it is known says
so at the top of the view ("Looking at 'FRAME' (a big part: is it round all the way?) …  Esc stops") and is taken as
soon as it is known; **Esc** stops the looking and the pick goes on. The answer is kept for the part (and its copies)
until the file is closed. The navigation gizmo, the left panel, the side panel and the menus keep working during the pick: turn or zoom the view between clicks. **A route that would
run through a part you did not click** – a tensioner skipped, so the cable would go through its track – **is not
drawn**: the text says which part, between which two clicks, and what to do ("… 11 mm into 'TRACK PAD' (in
'TENSIONER'), 4.6 m after 'GUIDE SHEAVE' … Go back to 'GUIDE SHEAVE' with Backspace, click the cable rollers between
the tracks of 'TENSIONER' …"). Your clicks stay: press Backspace and go on. **When one wheel is passed on the wrong
side**, the app finds it – also when it lies two clicks back – and names it: "The cable passes 'GUIDE SHEAVE' on the
wrong side …". Press **F**, or the button **Other side of GUIDE SHEAVE** under the message in the panel: that wheel is
turned and the cable is drawn. When no single wheel puts it right, the button there is **Find stations…**: it opens the
[Lay line window](#lay-window), where the app looks for what the cable runs over. The whole sentence also stays at the
bottom of **Cables and paths** until the next message. The frame that holds a sheave you clicked may come close to the
cable near that sheave, and the free end's drop is not looked at.

Above **Add cable** is **Speed from**. Leave it empty and the app makes a new joint "Cable <name>" for the cable.
Pick a slide joint you already have there (for example the speed of a winch) and that joint becomes the speed of
the new cable: no extra joint is made, and everything that follows it follows the cable. When that joint moves the
part the cable is fixed on (a carriage, a handler that carries the cable's end), the cable pays out nothing: it is
**carried**, and its own motion – also on a ship that sails (Vessel at work) – is counted once.

**A cable carried by a moving part.** A cable clamped on a carriage, a handler or a quadrant that moves lies still on
it, but it is dragged over the rollers and sheaves it passes on the deck: they turn at the speed the cable slides over
them (Build & play writes their turn frame by frame). Pay out while it is dragged, or later in the same animation, and
they turn by what really runs over them at each moment: 3 m of drag turns a roller by 3 m of cable, whatever comes
after. A roller that rides along with the carriage, under a cable that does not slide on it, stands still; so does the
sheave on a trolley that travels with its load. **Stop** (Clear keys) puts the rollers back on the cable's speed.

The app reads the middle line of the cable and its diameter, finds where the cable bends, the sheaves it goes
round, the rollers it rests on (a pair of V rollers too) and the chutes it slides over. A stretch that is neither
straight nor one round bend – a spline or a coil with a pitch, as an Inventor sweep can have – is read as a row of short
bends that keep to it (before 0.2.271 such a cable was refused). If the middle line is rough, the app tries again with a smoothed copy. If it still cannot read the cable,
the message asks you to import the part at **Normal**. It makes a joint
"Cable <name>" whose value is the metres of cable paid out, and lets every roller and sheave follow it. A roller or
sheave that already has a joint of your own keeps it. A wire wound on a drum or a sheave at one end only is read from
that end, whichever end the CAD solid starts at: paying out moves it off the drum, and the sheaves turn that way. **When two cables share one sheave:** the sheave keeps one joint and
turns with the cable added first; the second cable's row under **What it touches** says so ("It also carries cable …
and turns with it"), and says in red when the two lie in one groove – give each cable its own groove or sheave.
Removing the first cable hands the sheave to the second (it then turns with that one). **From CAD cable again** reads everything again, for when
you changed the part in the CAD file (contacts you added by hand are kept; a start you made a free end is read
from the CAD cable again; a contact you took off comes back). A **model update** keeps what you did: a contact you
took off stays off, contacts you added or flipped stay, and an update with the same file changes nothing at all in
the cable's route, its drum or carousel – the next Build gives exactly the same animation. The same holds for every
cable whose own parts (the cable, its rollers and sheaves, its drum) came back unchanged and with no changed part
within about 1 m of it, also when other parts of the model changed; only the cables near a change are read again.

**Make it run**

1. Pick the cable in **Cables and paths** and click **Add a Run motor step**, which fills in the cable's joint.
   Or add **Run motor** in **6 Animation** and pick the joint shown by **Cable speed: joint …** in the cable panel.
2. In **6 Animation**, set the step's **Cable speed (m/min)** and how long it should run. A negative speed hauls the cable in.
3. Click **Build & play** at the top left. The cable runs, and the drum, sheaves and rollers turn with it.

You can also use a **Move joint** step on the cable's joint: "pay out to 25 m". The value of the joint is the
metres of cable paid out, so the same cable can be moved by hand in 4 Motion, like any slide joint.

<a id="lay-line"></a>
**A lay line with one cable** (a carousel, its loading arm, tensioners, a chute, into the sea)

A whole lay line is drawn with the same plain clicks, in the order the cable runs (or from a list of names: the Lay
line window below):

1. Give the loading arm its joint first (4 Motion > Joints, **Add joint**: a rotate joint about the arm's slew post).
2. In 4 Motion > **Cables and paths**, press **Draw cable route**.
3. Click the **flat top of the cable coil** in the carousel. The app finds the carousel round it, gives the carousel
   its own joint ("Carousel turn", on the carousel's assembly) and starts the cable on its top layer.
4. Click the loading arm's **guide sheave**, then each **tensioner roller** the cable rests on (click the roller
   between the tracks – zoom in until the hover names it), the **deck rollers** and the **stern chute**, in order.
   A roller that lies exactly in line with the others is fine: the cable runs straight over it.
5. Press **Enter**. The cable hangs from the chute's sea side; **Flip side** on the chute hangs it on the other side.
6. Set its look and size under the list (a power cable of 120 mm, for example) and under **More** its smallest bend.
7. Open **Into the sea** and press it: the cable hangs from the chute to the seabed, with the layback you type.

The carousel gets its layers at once (4 Motion > Drums and carousels) and turns as cable is paid out; the loading arm
swings with it, layer by layer. Add a **Run motor** step on the cable's joint (a lay is about 10 m/min) and press
**Build & play**: the carousel turns, the arm follows, the cable runs over every roller and the chute, and the
touch-down moves aft.

<a id="lay-window"></a>
**The Lay line window: name the stations, the cable follows**

You do not have to know where to click: **Lay line…** in 4 Motion > **Cables and paths** opens a window with the line's
stations in a list, from the carousel to the seabed.

<img class="panel" src="img/lay_window.png" alt="The Lay line window: the stations with their bend and pull, the check, the lengths">

1. Type the **Cable Ø** and a **Name**.
2. Press **Find stations**. The app lists what it is sure of: the cable coil in the carousel, the tensioners, and the
   sheaves, rollers and chutes that lie on their line. What it is not sure of it names under the list and does not add.
   Look at each row.
3. Add what is missing: **Pick in the view** (click the parts in the 3D view in order, **Enter** when done) or **From the
   list…** (type a part of its name). A new station comes after the row you picked. A **tensioner is one row**: it takes
   its cable rollers by itself.
4. Press **Into the sea** and type the **Water depth** and the **Layback**.
5. Press **Make the cable**. You get one cable, as if you had clicked it with Draw cable route; **Ctrl+Z** takes it back.

Under the list, with a row picked: **▲ ▼** move it, **Remove** takes it out, **Other side** lets the cable pass on the
part's other side, **Show in the view** zooms to it. A roller you take out that the cable still lies on comes back when
you press **Make the cable** or **Update the cable**; a line under the list says so.

**The check** is always in view, in one sentence:

- **A green tick**: the line fits.
- **A warning sign**: the line can be made, but it bends tighter than its smallest bend. Those rows are red under
  **Bends it to**. Until you type the data sheet's value in **Min. bend**, the app takes 10 × the cable's Ø.
- **Two red rows**: the cable would run into something between these two. The sentence says into what and what to do;
  when a station is missing, the button under it adds it there.

<img class="panel" src="img/lay_window_fault.png" alt="A tensioner is missing: the two rows the fault lies between are red, a button adds it">

**Route** is the cable's length along the line, from where it comes off its reel (the same before and after
**Make the cable**), **on the reel** what the coil in the carousel holds; a warning sign
there means the coil is too short. The **Pull** at the stations shows once the cable is made.

To change a cable later, pick it at the top under **Cable** – also one you drew by clicking –, change the list and press
**Update the cable**: its speed, its joints and its drum stay. The stations of a cable that comes from the CAD file are
only shown. The list itself is not saved: it is read from the cable again.

<a id="grip"></a>
**A tensioner that grips the cable**

A tensioner holds the cable between two caterpillar tracks. Once both tracks of a tensioner are made (4 Motion >
**Tracks and belts**, **Add track** for the bottom and for the top track) and the cable runs between their pads, the
tensioner **grips** the cable: it gets a line in the cable's list, **Tensioner 1**, **Tensioner 2** … in the order
the cable runs. The grip's place in the list follows the cable's route, also for a tensioner without inlet rollers:
two tensioners in a row stay in their order, and a list that got out of order is put right when the grips are found
again.

- The cable lies **straight** between the pads, over the whole length where the pads stand level, while you pose and
  at every frame of a built animation.
- The pads **close on the cable's Ø**. The app moves the track that can move: the lift joint you gave it yourself
  (a slide joint across the cable), else a joint it makes, "Tensioner squeeze". Change the cable's **Diameter** and
  the pads close on the new one; a model update closes them again.
- The tensioner's own **inlet and outlet rollers** join the route by themselves, so the cable comes in straight.
- It does not matter in which order you work: tracks first and then the cable, the cable first and then the tracks,
  or a click on a track's pad while you **Draw cable route** – each gives the same grip. A click on a tensioner whose
  tracks are not made yet is refused, with what to do first.

Under the list, with a grip picked:

- **Grips the cable**: untick it and the cable runs free through the pads again (it no longer has to lie on them).
- **Closes**: which track moves onto the cable – the top, the bottom or both (the cable then lies in the middle);
  **Switch side** swaps top and bottom.
- **Tension**: for a cable into the sea, the tension on each side of each tensioner. The tension at the top of the
  hanging cable steps down evenly over the tensioners to the **Back tension** (2 kN unless you type another) on the
  carousel's side.

When the cable bends into a tensioner (its inlet roller is not in the route), the cable says so: "bends 17° into
'Tensioner 1' at its first pads – its inlet roller is not in the route". Such a kink counts as a bend of radius 0
for the cable's smallest bend (**Min. bend (MBR)**).

<a id="along"></a>
**The bend and the pull along the cable**

Open the fold **Along the cable** in a cable's box (4 Motion > Cables and paths). It lists every place along the
cable, in the order the cable runs, always the same rows for one cable:

- **the inner turns** on its drum or carousel (the tightest turn still wound on it), every sheave, roller and chute,
  each tensioner (and its mouth when the cable kinks into it), and for a cable into the sea **where it leaves** the
  chute and **the touch-down**;
- **Bend**: the radius it bends round there (– where it runs straight, over a roller or between a tensioner's pads);
- **Pull** (a cable into the sea): the tension there, in kN. A tensioner's row also says what it **holds**.

A bend tighter than the cable's **Min. bend (MBR)** turns its row red. The first row names the **tightest bend** over
the whole built animation ("Tightest bend: R 0.16 m at 'CABLE ROLLER', frame 1"); **Go to frame** moves the playhead
there, and the eye beside it draws a red ring round that place in the 3D view. The cable warns with the tightest
first – "bends tighter than its smallest bend at 'CABLE ROLLER': 0.16 m – MBR 1.2 m" – and names the others in one
line, in order along the cable: "also bends tighter than its smallest bend at the inner turns on 'Carousel' (R 1.06 m)
and 'GUIDE SHEAVE' (R 0.8 m)". Build is never refused: the warnings say where to look.

How the pull is worked out: the pull at the touch-down and at the hang-off come from the hanging curve (see
**Into the sea**); along the deck the pull changes only with the height (the cable's weight in air times the height
it climbs) – friction is left out. The tensioners take the drop from the pull on their sea side down to the **Back
tension** on the carousel's side and share it evenly. So the pull is largest at the top of the stern chute.

Labels can show these numbers while a video plays (6 Animation > Labels, the label's words): **{start}** (the pull
where the line starts), **{grip1}** … **{grip4}** (each tensioner's pull on its sea side), **{held1}** … **{held4}**
(what each holds), **{chute}** (at the top of the chute it hangs from), **{bend}** (the tightest bend now, m) and
**{bendat}** (where). They are written in your units (Settings > Units).

A new cable's own joint – the slide joint whose value is the metres paid out – sits on the model the cable starts on,
at the cable's start: its arrow stands where the cable begins and reads "Cable … · 2.00 m paid out".

<a id="cable-kinds"></a>
**Cable kinds** (Kind · Colour · Size, above the look)

**Learn it:** [step by step](#learn-drums) in Fresing > Learn….

| Kind | Colours | Sizes |
| --- | --- | --- |
| **Machine cable** (PUR) | grey, orange, black, green | 6 … 28 mm, smallest bend 7.5 × Ø |
| **Power cable** | black, grey | 10 … 60 mm, smallest bend 10 × Ø |
| **Offshore power cable** | black with yellow stripes, or served yarn with yellow spirals (the looks below) | 100 … 300 mm, smallest bend 20 × Ø |
| **Wire rope** | bright, galvanised | 6 … 64 mm (the series makers list under EN 12385-4); judged by **D/d** (the sheave's or drum's diameter at the rope's middle over the rope's Ø): a sheave at least D/d 20, its drum at least 18 (ISO 4308-1 / FEM 1.001, group M5; now ISO 16625) |

A size sets the **Diameter** and the **Min. bend (MBR)** (in **More**); change one by hand and the size reads
**Custom**. Set the minimum bend radius of the cable in **Min. bend (MBR)**, in the unit shown beside it. A kind sets the **Look** that goes with it (the stripes, the served yarn, the strands, or a plain sheath
of the colour). **Own look** (every cable from before this version) keeps the look you picked.

<a id="cable-cad-rope"></a>
**A wire rope read from CAD** keeps the diameter the CAD part has (when it lies within the table, 6 … 64 mm): its
Size reads **As measured in the CAD file**, and the smallest bend follows the rope rule (D/d 20 on a sheave, 18 on
its drum; the panel shows "(D/d 20, drum 18)" beside **Min. bend** while nothing is typed there). The sheaves the CAD model itself wraps the rope round are its designer's choice: they are not
judged by that rule, so a new rope kind brings no warning there. A smallest bend you type yourself, a drawn cable
and sheaves the rope only reaches in the motion are checked, and the warning says which rope and sheave it checked:
"bends tighter than its smallest bend (MBR 240 mm) at 'SHEAVE 2': 180 mm (Ø 24.0 mm rope, sheave D/d 15.0; the rule
asks at least 20)" – pick a thinner size or bigger sheaves.

**The look**

The setting **Look** says how the cable looks. The look is a material (see 3 Looks), and the cable's part is put
into the group "Power cables", "Served cables" or "Wire ropes" for it.

| Look | Settings |
| --- | --- |
| **Power cable** | Black with yellow stripes at an angle. **Stripe distance** (from one stripe to the next), **Stripe angle** (90° gives rings round the cable), **Stripe width** (how much of the cable is yellow). |
| **Steel wire rope** | Twisted steel strands. **Lay length**: the length of one full twist of a strand – about 6 to 7 times the diameter. |
| **Plain** | The look the part has in 3 Looks. Nothing shows that the cable moves. |

<img class="wide" src="img/view_cables_looks.jpg" alt="The wire rope on a sheave: left as steel strands, right with the power cable look">

<a id="served-cable"></a>
**Served cable (yarn)**

**Learn it:** [step by step](#learn-drums) in Fresing > Learn….

Large export and array cables have an outer layer of black polypropylene yarn wound almost straight round the
cable, with two yellow marker lines painted on it. The lines run side by side as one spiral round the whole cable,
once round per metre. The look **Served cable (yarn)** draws that: fine grooves round the cable, some strands a
little darker or lighter, a little dust between them, and the painted lines with ragged edges. Like the stripes,
the lines and the yarn run along with the cable – also on its drum or carousel. The cable's part goes into the
group "Served cables".

| Setting | What it does |
| --- | --- |
| **Marker lines** | **Spiral** (default): continuous lines that wind round the cable. **Rings**: separate rings, as projects made with 0.2.116 have them. |
| **Pitch (one turn)** | The length of cable for one full turn of the spiral (1000 mm). With Rings: **Ring distance**, from one pair to the next. |
| **Hand** | **Right** (default): like a normal screw thread; held upright, the lines on the near side lean like the middle stroke of a Z. **Left**: the other way. |
| **Lines** | **Two lines** (side by side) or **One line**. |
| **Band width**, **Band gap** | The width of one line (35 mm) and the black gap between the two (30 mm). |
| **Band colour** | Traffic yellow; click it to pick another colour. |
| **Paint wear** | 0 = fresh paint with clean edges. Higher: ragged edges, paint gone from the grooves, black smudges. |
| **Yarn** (fold) | **Yarn pitch**: how far apart the strands lie (2.5 mm). **Lay angle**: 90° = straight round the cable (82°). **Yarn colour**. **Wear**: 0 = new, higher = dusty with lint between the strands. |

<img class="wide" src="img/view_cables_served.jpg" alt="Close-up of a served cable: black yarn and two yellow marker lines winding round it as one spiral">

The grooves are 2–3 mm apart: from far away they blend into a dark grey surface; close up they show. The demo
project's power cable has this look. The web 3D model draws it too.

**What it touches**

One line for each thing the cable touches, in order along the cable: a **sheave** (the cable bends round it and
turns it), a **roller** (the cable runs over it and turns it, but does not bend round it), a **chute** (the cable
bends round it and slides over it) or a **bend** (it bends here as it was drawn, no part carries it). Each line
shows the diameter Ø, how many degrees the cable goes round it (the wrap), and whether it runs over, under or
beside it.

- **Flip side** lays the cable round the other side of the chosen sheave or chute. Use it when the app chose the
  wrong side.
- **▲ ▼** beside it: the cable runs over the chosen sheave or chute one wheel earlier or later. The list is in the
  order the cable runs.
- **It is a sheave: it turns** (at a chute): the app took a wheel for a chute the cable slides over, or you clicked the
  frame a sheave sits in. Press it: the sheave takes that place in the list and turns with the cable.
- **Only when the cable reaches it** (a sheave or a chute): for a wheel the cable does not touch yet – a pulley on a
  frame that tilts up into the cable later. Tick it and the cable runs straight past the wheel until the wheel meets
  its line, then bends over it on the side it meets it – the side that faces the cable's straight run, whatever side
  the row had (a pulley under the cable: over its top); Build does not warn that the cable no longer touches it.
  Untick it and the cable goes round the wheel from the start again. A wheel the cable already goes round in the
  model's own pose is refused, with why.
- **Remove** takes the chosen part off the cable's list. It no longer turns with the cable.
- **Add**: press it, then click a roller, sheave or chute in the 3D view that the app did not find. A part you
  removed goes back to its old place in the list, on its old side.
- **Turns with the cable**: on for a roller or sheave that turns as fast as the cable runs over it. Switch it off
  for a guide that stands still.
- **Start on** / **End on**: the part each end of the cable is fixed to. Pick another part with the **pipette**
  button, clicking where the cable holds it: the end goes there. **Does the wire not reach its load?** – its end sits on
  a frame that stands still while the load under the last sheave goes up on its own joint – then the line turns red
  ("does not reach its load: it ends on 'PORTAL' … 'PUMP UNIT' goes up and down …"): press the pipette and click the
  load. The small **×** next to it makes the end a **free end** again, which stays with the last thing the
  cable touches – a sheave, a chute or a plain roller: move the machine and the end comes along. Its line says which. How far the cable runs straight on before the first or after the last thing is in the fold
  **More** (**Free at start**, **Free at end**).
- In **More**: **Diameter** (the cable lies higher or lower on its rollers when you change it), **Min. bend
  (MBR)** and **Runs the other way**.

**Sheaves that move**

A sheave on a luffing A-frame, or on a tilting arm, moves against the cable's other parts. The cable follows it
while you pose the machine, and **Build & play** works out the cable for every frame once; playing and
rendering then cost nothing extra.

<img class="wide" src="img/view_cables_luffed.jpg" alt="The same machine with the A-frame luffed forward by 12 degrees: the rope still lies in the grooves of the sheaves">

Switch **Stays as drawn** on (in **More**) for a cable that must not follow: it keeps the path it has in the CAD
file, whatever moves.

**Warnings**

A problem shows in the list row ("tight bend", "lifted off", "no path"), in the panel header and under the list,
in red.

- **"bends tighter than its smallest bend (MBR … mm)"**: the cable is bent round a sheave tighter than the maker
  allows; the warning names the sheave. Change **Min. bend (MBR)** (in **More**; the unit shown beside it) to the
  value of the data sheet (0 = the default, 10 × its diameter, on deck and in the sea alike: the field shows
  "(default)" beside it and the warning says "10 × Ø, from the diameter"), then use a bigger sheave or a smaller motion.
- **"no longer touches 'SHEAVE 2'"**: at that frame the cable lifts off a sheave and is drawn straight past it.
  Check the motion, or take the sheave off the list with **Remove**.
- **"goes 250° round 'SHEAVE 1' … check its side and the order of the contacts"**: the cable goes much further
  round the sheave than in the CAD file. Press **Flip side**, or check the order of the lines.
- **"This part is not a cable"**: the part you picked is not a long round solid. Pick the cable itself.
- **"the CAD cable is drawn 3 mm off it"** (grey, a note and no fault): the cable in the CAD file hovers a few mm
  above the roller or lies a little into it. On a sheave or chute the app lays the cable into the groove; on a
  roller the cable stays where it was drawn and the roller turns at the speed of the cable's skin there.

**Good to know**

- The speed of each roller and sheave comes from where the cable touches it: the cable's middle on a sheave, its
  skin on a roller. A big sheave turns slowly, a small roller fast.
- **Select** (the arrow button) shows which part a line is. **−** takes the cable off the list: the part shows as
  in the CAD file again and the joints the app made for it go. Nothing is deleted from the model.
- The cable takes the material of its look; paint schemes, hiding and fades keep working. The clash check
  (6 Animation) leaves the drawn cable out, because it lies on its rollers on purpose.
- The cable going into the sea: **Into the sea**, just below. The coil on a carousel or a drum: **Drums and
  carousels**, below. The tensioner tracks that grip the cable: **Tracks and belts**, after it.

<a id="ground-cables"></a>
#### From the ground into the ground

A machine that puts cables into the ground on land drives **under** its cables: they lie still before it, come up over its wheels or
quadrants, run through a guide and lie still again in the slot behind it. The app does the same with up to eight cables at once.

<img class="panel" src="img/panel_ground_cables.png" alt="The fold From / into the ground: kind and thickness of the next cable, the guide, the depth and the list of five cables in the guide">

<img class="wide" src="img/view_ground_cables.jpg" alt="A test machine drives under five cables of three thicknesses: they come up from the beach over its wheels and run together into one orange guide">

**Set it up**

1. In 4 Motion > **Cables and paths**, open the fold **From / into the ground**.
2. Pick the **Kind** (power cable or data cable) and type the **Thickness** of the first cable.
3. Press **Cable from the ground…** and click in the 3D view:
   1. the wheel or quadrant the cable comes up over first – its groove or its side; more wheels follow in the order of the cable;
   2. press **Enter** after the last wheel;
   3. the **top** of the guide, where the cables go in;
   4. the **foot** of the guide, where they come out near the ground.
4. The next cable: set its kind and thickness, press **Next cable…** and click its wheel. One click each: it runs through the same guide.
5. Let the machine drive: 4 Motion > [Drive along a path](#drive-path), or a slide [joint](#move-joints). For the joint, select
   all subassemblies that drive along, for example the carrier, the guide and the overhead frame (**Shift**+click the second and the
   next, in the view or in 2 Structure), then click **Add slide joint**. Not the machine's top row in 2 Structure: the app then
   says "The whole model cannot be a moving part". Then **Build & play**.

**Several cables…** lays one cable per wheel through a shared guide. Click the wheels in cable order, press Enter,
then click the guide's top and foot once. Type or paste diameters in millimetres and kinds in the same order,
for example `100 Power; 120 Power; 60 Data; 120 Power; 100 Power`. Press **Lay the cables**.
One Undo takes the list back. For several wheels along one cable use **Cable from the ground…**.

**The settings**

| Setting | What it does |
| --- | --- |
| **Moved by** | The drive or joint that moves the machine. Empty: the app finds it. |
| **Depth** | **From the machine**: as deep as the guide's foot goes – put the guide on a slide joint and the cables follow it. **Typed**: always the depth you type. |
| **Lies ahead**, **Lies behind** | How far the cables lie before and behind the machine at the start. Ahead 0 = as far as it drives: you never see an end. |
| **Up before** | How far before the wheel a cable leaves the ground. 0 = worked out. |
| **Gives way** | When the guide goes deeper more cable is needed: it is drawn from **before** or from **behind** the machine. |
| **In the guide** | The cables from left to right. The arrows change the order; **This order is mine** is then on. Off: as they come from their wheels, so none crosses another. |
| **They lie**, **Gap**, **Guide inside** | Beside or on top of each other, the room between them, how wide the guide is. What does not fit in the width goes on top. |

**Good to know**

- The ground is the terrain of the Outdoor tab or the floor. On a beach the cables go on under the water line without a break.
- **Build & play** warns when a cable bends too tightly or two cables in the same guide go through each other.
  For a tight bend, lower the guide over a longer way or drive a wider bend.
- To find a ground cable that runs through a machine part, leave **Check hoses** ticked under
  [Clash check](#clash-hoses) and press **Check for clashes**. This includes the lift from a rack.
- The cables in the slot lie under the ground, so you see them only where the ground is open.
- Not possible with these cables, and the app says so: into the sea at one end, let go, parts that ride on the cable.
- A copy of the machine does not take its cables along: add them on the copy.
- It looks right; it is no calculation of forces.

<a id="cable-lift"></a>
#### Lift a cable over with a crane

If the crane is part of the machine, click **its hook** at the crane pick. If only the joints are there,
check the proposed joints and press Enter to add it to Lifting equipment without a load chart. The crane
stays on its carrier. Esc after this stops the cable pick and keeps the crane.

Before a machine drives off, its cables have to come over it. The step **Lift a cable over** shows that: a crane takes a cable from its
rack, lifts it over the machine and lays it over its quadrant, then the next one, up to eight. From the picture the hook lets go, it is
the machine's own cable and goes into the ground when the machine drives.

<img class="wide" src="img/view_cable_lift.jpg" alt="A mobile crane lifts a black cable with two slings over a test machine with three quadrants; two more cables lie on a green rack beside it">

**You need**

- the machine with its cables laid [from the ground into the ground](#ground-cables) – one for every quadrant you want to use,
- a rack beside it: a model of its own, or a sub-assembly. The cables may be drawn on it, but need not be,
- a crane: one of the app's own from [Lifting](#lifting), or your own set up there.

**Set it up**

1. In **6 Animation**, press **+** and pick **Lift a cable over**.
2. In the step's box, press **Cable, rack, hook, quadrant…** and click in the 3D view:
   1. the **cable** on its rack – or the rack itself, there where a cable lies;
   2. the **rack**;
   3. the crane's **hook**. If several cranes share the same STEP, click the hook of the one you want. Its carrier stays separate;
   4. the **quadrant** or wheel the cable is laid over.
3. Press **Next cable…** and click the next cable on the rack. It goes to the farthest free quadrant.
   The app skips quadrants used by other steps that are switched on in this animation.
4. Put the step that drives the machine **after** this one, with its path starting where the machine stands. Then **Build & play**.

<img class="panel" src="img/panel_cable_lift.png" alt="The box of the step Lift a cable over: the crane, two slings of 2.5 m, the list of three cables with their quadrants, the height over the quadrant and the two times">

**The settings**

| Setting | What it does |
| --- | --- |
| **Held by** | **Two slings** hold the cable 1.2 m to both sides, so it keeps a wide bend. **One sling** or a **Cable grip** hold it in the middle. |
| **Length** | From the hook to the cable. |
| **In water (kg/m)** | Select each cable in the list and enter what a metre weighs in water. Leave it at 0 if you do not know. |
| **Goes over by** | How high the chosen cable goes over its quadrant before it is laid down. |
| **To the cable**, **Lift it over** | The seconds of the empty hook's way, and of the lift. **Propose times** works them out from the way: on average about 2 m/s empty and 1.3 m/s with a cable, and never faster round than 26 degrees a second with an empty hook. |

**Good to know**

- The rack stands best **along** the machine, with the middle of its cables beside the quadrants. The app says it when a cable is taken
  before or behind the rack, when two cables cross, or when the crane cannot reach.
- A cable lies straight on the rack. What sticks out past the last support goes on straight and sags by its own weight: the longer it is
  and the thinner the cable, the more. A rack that reaches to about half a metre before the cable's end looks best.
- The cable goes straight up until its loose end is off the rack, then over the machine. The loose end hangs and swings a little.
- The machine must stand still until the last cable lies. Else that cable is shown as it lies, and the app says why. On a ship that
  moves with the sea a cable cannot be lifted over: switch Vessel motion off.
- If **Build & play** skips a lift, read the reason beside the cable.
  If the machine starts elsewhere, start the drive where it stands. If the way bends too soon after pickup, move
  the first bend farther along the drive. The message gives the distance to the bend. A bend beyond the stretch
  needed for the lift can stay. If the height differs, match the machine’s resting height to its height at the start
  of the drive. Build again.
- Each cable on the rack can be lifted only once in a film. After copying a step, use **Click again…** to give the copy its own cable
  and quadrant. If the app refuses the picks, the old list and **Lies behind** stay as they were.
- The arrows beside the list change the order. The step's duration and the start of a drive set to follow it change with the order.
- If you scale the machine, the app reads the grooves again. If it cannot find one, check the wheel's scale and pick the groove again.
- After a change of the machine, the cables, the rack or the crane, press **Build & play** again.
- A cable that bends too tight while it hangs, or is held by something on its way, is named with the frame: use two slings, more height or
  more time.
- **Lies behind** of the guide is set to 0: before they are lifted over, no cable lies in the ground yet.
- The slings and the caps on the cables' ends are not on the [3D page](#web3d); the cables and the crane are.

**What the crane carries**

After **Build & play**, stop on a picture where the hook holds the cable. In [Lifting](#lifting) open **Hook & capacity**.
The chart and line pull count the length between the supports either side of the slings or grip, including any free end.
The app adds back the weight of the water displaced by the cable to estimate its weight in air. It adds the estimated weight
of the slings or the grip and wire. Any separate load selected in Lifting and its rigging count too.
**Lift path & checks** and the drawings use the same weight at each frame. On the sheet, **Crane use** and
**Line pull** can peak at different frames. The ship's motion checks cannot follow this changing cable weight.

At **0 kg/m**, both checks say **cable's weight not in it**. After reopening a film, press **Build & play** again to work out
where the cable rests. These estimates leave out the forces from motion and do not check the strength of the slings or grip.

<a id="into-the-sea"></a>
#### Into the sea

The cable leaves the vessel over its last contact – a horn, a chute or an overboarding sheave – and hangs in a
curve (a catenary) down to the seabed, where it lies behind the vessel. The app draws that curve with the cable's
exact length: as the cable pays out, more lies on the seabed; the cable leaves the horn exactly where the curve's
direction is the horn's, without a kink. Under **4 Motion > Cables and paths**, choose the cable and open the fold
**Into the sea**.

**Learn it:** [step by step](#learn-into-sea) in Fresing > Learn….

<img class="panel" src="img/panel_cable_sea.png" alt="The fold Into the sea: touch-down by layback, water depth, cable on the seabed, vessel speed, the numbers of the curve and the things on the cable">

1. In 5 Scene & Render > Background & surroundings, pick **Open sea** and set the **Water depth** (and the **Water level**, so the
   vessel floats where it should).
2. Choose the cable and press **Into the sea**. Its last contact must be the horn, chute or sheave it hangs from
   (add it under "What it touches" when it is missing). The end of the cable that is under water in the CAD file
   becomes its end on the seabed.
3. Set where it touches the seabed: **Layback** (how far behind the horn, measured flat; 26 to 39 m is usual in 20
   to 50 m of water) or **Bottom tension** (the pull along the seabed in kN) with the **Weight in water** (kg/m; 0
   = worked out from the diameter, about 38 kg/m for a 200 mm power cable). The box below shows the other numbers:
   layback, the angle at which it leaves the horn, the tension at the seabed and at the top, how much hangs and how
   much lies on the seabed. The top tension is what the tensioner holds: the cable under water counts at its weight
   in water, the piece between the waterline and the horn or chute at its weight in air (heavier – the water it
   pushes aside is not there to carry it).
4. **On the seabed**: how much cable already lies there behind the touch-down. **Water depth** 0 takes the sea's.
   Water depth, layback and the cable on the seabed are typed and shown **in your unit of Distances** (the label names it: "(m)" in Metric, "(ft)" in Imperial).
5. **Vessel speed**: **With the lay** – the vessel moves as fast as the cable pays out, so the touch-down stays the
   same distance behind it; or **Vessel speed of Weather & time** – the vessel's own speed, the one the wake shows:
   5 Scene & Render > Vessel at work **Ahead** at the vessel speed of Weather & time (on or off), 0 when the vessel
   lies still, pushes sideways or turns, and in a video what its **Vessel at work** steps set (Build follows them:
   a step to Still stops the seabed; change the vessel's speed or setting after such a Build and the built animation
   is taken off – press **Build & play** again). The touch-down then comes nearer or moves further back when the speeds differ.

The touch-down is set in the pose at the animation's first frame (with nothing built: the pose shown), whatever
frame is shown, so **Build** gives the same animation at any frame. **Touch-down here** sets it again (after you
paid out cable by hand).

**What moves.** The scene keeps the vessel where it is; the **seabed moves aft** under it, with the cable lying on
it – its yellow stripes stand still there, while they run down the curve. With **Vessel motion** on, the horn rides
the vessel and the curve follows it; the touch-down and the cable on the seabed stay on the seabed. Nothing of this
costs time while the animation plays: Build & play works out every frame once.

<a id="sea-current"></a>
**In the sea's current.** On an ocean type with a current (5 Scene & Render > Background & surroundings > Sea: North
Sea 0.6 m/s, North Sea storm 0.8, Severe North Sea storm 1.0, Shallow coast 0.4 – the current is one of the sea's
**More** settings) the hanging cable leans in it. The water pushes on the part of the current that runs across the
cable (Cd 1.2, the cable's Ø): a current across the lay leans the span sideways, downstream – in the North Sea's 0.6 m/s
a 200 mm power cable in 35 m of water hangs about 1.7 m to the side, in 1.0 m/s about 4.3 m –, and a current along the
lay moves the touch-down: with the lay it lies further from the vessel, against it nearer. The cable keeps its length
and stays on its contacts; the cable's box says it in one line ("Current 0.6 m/s across the lay: the span leans 1.7 m to
port"). It is worked out the same way while you pose by hand and at **Build** (one moment takes 20–30 ms; Build adds
about half a second for a minute of video). A current too strong for the cable to reach the seabed in is drawn in the
share of it the cable can hang in, and the line says so. When the current pulls the cable more than 10° off the side of
its chute or horn, the cable's problem line warns: "is pulled off the side of 'STERN CHUTE' by the current: 14°" –
in reality it would ride on the chute's side or jump it. A change of the current, the ocean type or Waves from hangs
the cables again; Calm, Rough and From the wind have no current: the cable hangs as before.

**Learn it:** [step by step](#learn-into-sea) in Fresing > Learn….

<a id="sea-bends"></a>
**Sea state and bend radii.** The fold's first line names the sea with its wave height and period ("Sea: Rough –
Hs 2.5–4 m, Tp 8 s"). Under the numbers a second box shows the cable's two bend radii and what they are checked
against:
- **Bend at '…'**: the tightest chute, horn or sheave the cable goes round (rollers it only runs over are left out);
- **Bend at the touch-down**: the radius of the curve where it reaches the seabed;
- **Smallest bend (MBR)**: the cable's minimum bend radius. Type it from the cable's data sheet in **Min. bend
  (m)**; at 0 the app takes 10 × the cable's diameter and says so ("= 10 × Ø, from the diameter", and "(default)"
  beside the field) – the same on deck.

**Learn it:** [step by step](#learn-into-sea) in Fresing > Learn….

A bend below the MBR turns its line red ("– under the MBR") and the cable warns at once, in the list and above the
fold: **"bends tighter than its smallest bend at 'SHEAVE': 0.5 m – MBR 1.2 m"**. Use a bigger sheave or chute, or
type the data sheet's MBR when the cable may bend tighter than 10 × Ø.

**Warnings** (in red, with the first frame it happens):
- **"bends over the end of 'HORN' – more bottom tension or a longer chute"**: the curve is steeper than the horn's
  end; the cable leaves at the end with a kink.
- **"hangs too flat to touch 'HORN'"**: the cable is pulled so hard that it would leave before the horn.
- **"is so tight that it lifts its end off the seabed"**: drawn as a curve between the horn and its end, with its
  length; pay out more or set the touch-down again.
- **"has … m more cable than the water is deep"**: it would pile up on the seabed under the horn (drawn with its
  length: the cable laid earlier stays straight, the extra lies in one bight next to the touch-down).
- **"is … m too short to reach its end on the seabed"**: drawn straight (said from 1 cm short).

**Things on the cable** (a CPS set, a bend restrictor, a pull head). Select their parts or their assembly in the 3D
view and press **Put selected on the cable**: they ride along with the cable over the rollers, over the horn and
down the curve, each segment a stiff piece lying on the cable. **Place**: **From the cable's end** (metres from the
end that lies on the seabed, with nothing paid out) or **At a payout mark** (its front passes the horn when this much
cable has been paid out). **Turned round** turns it end for end; **−** takes it off the cable again (its parts are
where the CAD file has them). A model update keeps it.

**Seeing it under water.** The sea's surface hides the cable. Under 5 Scene & Render > Background & surroundings tick
**Cut-away behind the stern**: a box of water behind the stern is taken away, placed by the cable (from the stern
to past the touch-down) or by its size and place when **Place it by the cable** is off. Its walls show the water's
colour, and **Water clarity** (2 to 40 m) sets how far you see into the water past them – the hull below the
waterline, the seabed further away, the cable beyond the box.

The box is open in the 3D view too – in Solid view and in Material Preview – not only in a render: inside it the sea,
its foam and (with the ground) the seabed and its stones are let down out of sight, with a straight wall along the box's
edge (only in the view; a render is made as before). It follows the box when you change its numbers, and with the
ground cut the plain seabed round the rippled patch (Detailed) stays open over the box however far the seabed slides
by under a sailing vessel.

<a id="cut-camera"></a>
**Keep the touch-down in view.** A camera above the water sees the touch-down only through the box. With **Keep the
touch-down in view** ticked (on by itself) the box grows sideways and aft – never forward under the hull – until
the camera sees the whole hanging cable and the touch-down through it: at **Build** for the animation's camera over
all its frames, and with **Fit to the camera** for the scene's camera now. The box grows to at most 4 × its width
and length; a camera almost at the water's surface cannot look down through it, and the line under the tick says
"The camera is too low to see the touch-down through the cut-away – raise it". Untick it and the box is placed as
before.

**Learn it:** [step by step](#learn-into-sea) in Fresing > Learn….

<img class="wide" src="img/view_sea_cutaway.jpg" alt="The cable from the stern horn down to the seabed, seen from above the stern quarter through the cut-away">

<a id="sea-ground"></a>
**The ground in the cut-away.** The cut can go on into the ground. Under 5 Scene & Render > Background & surroundings, with the
cut-away ticked, **Show the ground in the cut-away** opens the seabed inside the box and shows a soil section there:
layers from sand to clay, their edges a little wavy, down to 5 m under the lowest part of the machine. A pile, a
J-tube or any other part that reaches below the seabed is then seen down to its end – the water level over the
machine's lowest point is more than the **Water depth**, so the lowest part lies in the ground. Outside the box the
seabed stays closed and hides what lies under it. The setting goes on by itself when you tick the cut-away and a part
reaches below the seabed; a project from an older version keeps it off. The offshore wind turbine of the site's kit
uses it: its "Seabed" shot looks at the 45 m of monopile in the ground, with the scour protection on top.

<a id="moving-cable"></a>
#### A cable on a moving part

A sheave, chute or quadrant the cable goes round may sit on something that moves: a trolley, a tilting handler, a
block lowered on a wire. The cable then follows it at every frame – live while you pose, and worked out once for
every frame when you build the animation. Three things help with that.

**Keep it tight.** A rope from a fixed point over a wheel needs no drum. The panel shows the change in
length as the wheel moves. With a drum the box reads **Winch keeps it tight**. To keep the cable tight when the sheaves move, the winch must pay out more cable as
they move apart and take it back in as they come together. Tick **Winch keeps it tight** under the cable's speed: the app sets the cable speed itself so
the free length (from where the wire leaves its drum, or its start, to its end – or to where it arrives on the horn
it hangs from into the sea) stays as in the CAD file. The panel says how much the winch has paid out now; the drum,
the sheaves and the stripes turn and run with it. Draw the wire from the drum to the load: the cable is paid out at
the end you click first, and that decides which way the wheels turn. Build & play writes that payout for every frame. Do not move
that cable's speed with a step in 6 Animation as well: the app then leaves it to the step and says so.

**The cable hangs on from the next sheave.** A cable into the sea hangs from the last contact it still bends
round. When a quadrant or a block carries its sheave over the stern and down past the horn, the cable no longer
reaches the horn: it hangs from the sheave instead (the cable stays one piece, with its exact length). The fold
**Into the sea** says so in grey, for example "Hangs from 'SHEAVE': it left 'HORN' at frame 84" – no fault. Once
left, the horn stays left for the rest of the animation.

**Let go here.** Where the cable slides off a quadrant on the seabed, or its end is let go, go to that frame, choose
the contact under "What it touches" (or use the small button on the start or end line) and press **Let go here**.
From that frame on that contact or end no longer moves with its part: it stays where it was – for a cable into the
sea it stays on the seabed and passes aft with it, while the quadrant is lifted away. The line says from which frame
("It stays where it was from frame 231 on"); the button beside it, **Hold again**, takes it back. Build & play
reads the place at that frame again, so a changed motion is taken along.

**A chute or quadrant lying flat.** A quadrant tipped flat over the seabed holds the cable in its gutter: the cable
goes round to the gutter's end that points the way it lies on the seabed and leaves there, in a bend of the gutter's
radius down to the seabed. Lowered so close that a whole bend no longer fits, the cable comes onto the seabed in
one smooth S: it bends down, levels out on the seabed and turns there the way it lies on – it never kinks at the
gutter, folds at the seabed or curls into it (before 0.2.NEXT it stopped where it reached the seabed and folded
there) – a slack cable piling up under the gutter too. Where the cable comes to touch the gutter, or the gutter comes up out of the
seabed, while it tips through flat, the cable moves over in a few frames (about 1 s) instead of jumping.

**Rollers and sheaves the cable has left stand still.** A roller or sheave that turns with the cable's speed turns
only while the drawn cable touches it: one the cable has lifted off, runs past or no longer reaches stands still for
those frames (Build & play keys it frame by frame; its coupling is put aside until **Clear keys**).

Try it in the Learning hub ("A cable on a moving part"): a trolley carries a block with a sheave over the stern, the
lift wire stays tight and the cable end is let go near the seabed.

<a id="settle"></a>
#### A let-go cable settles onto the seabed

A cable into the sea that is let go above the seabed does not stay hanging in the water: what was let go – its end,
and the turn round a quadrant or sheave that was let go with it – sinks onto the seabed and lies there. A turn round
a quadrant lies down flat, the end goes with it. **Into the sea > Settles in** says how long that takes (4 s; 0 =
it stays exactly where it was let go, as before). The cable keeps its length; once it lies on the seabed the app
does not warn that it "piles up" or "bends over the end" – lying there is what it should do. Let it go just as the
quadrant or block starts to come up again, so the cable sinks while its carrier moves away.

The cable that already lies on the seabed when you let go **stays exactly where it lay**. Only the stretch that hung
in the water lies down: the end goes down and forward along the lay line together, so that stretch lies in line with
the cable before it, and what is left over lies in **one smooth bight** next to the end – never tighter than the
cable's **Smallest bend** (none set: 10 x its diameter). If the end cannot go forward far enough (it would hang from a
contact before it again), the bight grows sideways instead.

A project saved with version 0.2.109 or older opens with **Settles in** at 0 for a cable that was let go and never had
it set, so it stays where it was let go, as it did then; set it again to let the cable sink.

When you change the vessel motion, the sea state, the bow, the vessel speed (Weather & time) or the water level after
**Build & play**, the hoses and the cables into the sea are worked out again for the new motion by themselves, from
the animation's first frame as Build does – whatever frame is shown, the result is what a Build gives. Once the slider
rests it starts; 4 Motion > Cables and paths and the status bar show how far it is (on the small demo about a minute).
A camera step that rides on a part, flies a path or keeps a part in the middle is worked out again with them (the
part moves with the new sea), also in a project without hoses or sea cables. You can change another setting while it
runs: once it is done it runs again for the newest setting. **Cancel** (or Esc) stops it and takes the built animation off: press
**Build & play** again. Swivel and Let go of a
sheave stay through a model update, **From CAD cable** again and **Add contact**, and a renamed joint keeps its place in
the cable's settings – also a drum's or carousel's joint, a layer follower's joint, a track's speed or wheel joint;
a renamed cable keeps its drum or carousel.

A project saved built after a Build at a late frame with 0.2.104 – 0.2.112 opens with its touch-down set again at the
first frame (it was set in the pose of the frame shown then): Build it once more and the video is right. If such a
project was saved with Clear keys, type its layback again once.

<a id="second-end"></a>
#### The second end: off the carousel, over the quadrant, let go

At the end of a lay the cable's other end leaves the carousel, runs through the line, goes over a quadrant and is lowered
to the seabed. It stays **one cable** all the way: you do not swap it for another one.

<img src="img/second_end.jpg" alt="The quadrant takes the cable's second end down to the seabed behind the workboat">

You need a cable that comes off a carousel or drum and ends **Into the sea** ([a lay line](#lay-line)), and joints on the
quadrant (aft, across, up).

1. **Say when it comes off.** In the cable's box, at its start: **Second end** > type the metres paid out. From there on
   the carousel stands still and the end runs through the line. The rest stays wound, as if the cable was cut there.
2. **Add the quadrant.** Press **Add a wheel it reaches later** and click the quadrant's groove, wherever the quadrant is
   now. The cable passes it by until the quadrant comes up under it.
3. **Hold the end.** Pose the quadrant under the cable and pay out until the end lies on it. Pick the quadrant in the list
   of what the cable touches and press **Hold the end here**. When it cannot, the app says what to do ("The end is still
   0.80 m before 'QUADRANT': pay out that much more").
4. **Put everything back to its CAD position**, then make the steps in 6 Animation: the cable pays out, the quadrant comes
   up under it, the quadrant goes down.
5. **Let go here** near the seabed (in the quadrant's box, or the broken-chain button at the cable's start). The end and its
   quadrant let go together, and the last stretch [settles](#settle).

<img class="panel" src="img/panel_second_end.png" alt="The quadrant's box with Holds the end, Vessel goes on by itself and Let go here, and under it The end comes off after">

**The vessel goes on by itself.** While the quadrant goes down the app moves the vessel on just as far as it takes to keep
the cable's pull at the seabed as it was: nothing piles up, nothing is pulled straight. **Vessel goes on** shows how far.
Untick **Vessel goes on by itself** to do it with your own step on the cable's speed. When the cable's **Vessel speed** comes from Weather & time and the
vessel sails, the seabed moves with the clock and the app has nothing to add: the tick is grey and says **Weather & time**.

Good to know:

- The hold is told by the **metres paid out**, not by a frame: when you move steps in time, the end is still held at the
  right moment. Only the let go is a frame.
- The end is held where it lay when you pressed the button. When the quadrant stands somewhere else at the moment the hold
  comes, the end jumps to it and the cable's line says how far: move the quadrant's steps, or press **Hold the end here**
  again in the new pose.
- Type another number of metres for **Second end** and the end lies somewhere else: the hold is taken off, and the app says
  so. Press **Hold the end here** again.
- Keep the quadrant's top **lower than the chute's top** while the cable runs over both. A higher one lifts the cable clear
  of the chute, and the cable's line says it "no longer touches" the chute.
- Bring the quadrant in **below** the cable and lift it. When it swings in from the side the cable jumps onto it; the
  cable's line then says so.
- When the end runs past the quadrant with nothing holding it, one line says "nothing holds the end here". Build goes on.
- With more than one cable into the sea, the one whose second end comes off its carousel moves the vessel along.
- In the **Lay line window** the quadrant is a row of its own, **Quadrant – second end**, with the same three choices
  under the list. **Find stations** proposes it.

**Learn it:** [The second end over the quadrant](#learn-second-end).

<a id="swivel"></a>
#### A sheave on a swivel

A tipping wire runs up a post and over a sheave head that swivels about the post, on to the quadrant. Choose the
head sheave under "What it touches" and pick the swivel's rotate joint in **Swivel**: the app then turns the swivel
so the wire leaves the sheave in the sheave's own plane – live while you pose, and for every frame when you build
the animation (one key per frame on the swivel). A coupling the swivel had is put aside while the animation is
built and comes back with **Clear keys**. A step in 6 Animation that moves the swivel wins (the app says so).

Try it in the Learning hub ("Sheave turns to follow its wire"): a deck davit slews while its wire runs from a
fairlead on the deck over the swivelling sheave at the arm's tip; the head turns so the wire always runs straight
into the groove.


