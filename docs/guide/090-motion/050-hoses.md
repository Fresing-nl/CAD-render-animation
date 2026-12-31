<a id="hoses"></a>
### Hoses and drag chains

In a CAD file a hydraulic hose, a cable or a drag chain is stiff: it stays in the pose you drew it in. When
the machine moves, it would stretch, float or run through parts. Here they **bend along**: both ends stay on
their fittings, a hose keeps its length, and a drag chain rolls over its bend, link by link.

<img class="panel" src="img/panel_4_flex_empty.png" alt="Hoses and drag chains before anything is added: the steps and the buttons"> <img class="panel" src="img/panel_4_flex.png" alt="Hoses and drag chains: three hoses and a cable in the list, one hose chosen with its settings">

<img class="wide" src="img/view_flex_before_after.jpg" alt="The test arm up 15 degrees with the slide out. Left, the items switched off: the stiff CAD hoses no longer meet their fittings. Right, on: the three hoses and the cable are bent along">

**A hose or a cable**

1. Click the hose in the 3D view. (Not sure which part it is? **Find hoses and chains** selects the parts that
   are named like a hose, a cable or a drag chain, so you see what was found.)
2. In 4 Motion > **Hoses and drag chains**, press **Add hose**. For a soft cable that hangs down, press **Add
   cable** instead. For a wire rope that runs over a winch or sheave, go to [Cables and paths](#cables).
   Several hoses: click them one by one, or select them all, then press the button.
3. The hose gets a line in the list. Move a joint (or a cylinder, or play an animation): the hose follows.
   A tick in its row means it works; the row says "too short" or "tight bend" when it does not.

The app reads everything from the CAD part: the middle line of the hose, its diameter, its length, and for
each end the part it touches (the fitting). **Find and add all** (shown while the list is empty) does all of
this for every hose, cable and drag chain it finds in one go.

**The settings of a hose** (under the list)

| Setting | What it does |
| --- | --- |
| **Stiffness** | 0 = a soft cable that hangs down, 1 = a stiff hydraulic hose that keeps wide bends. Move it until the hose looks like the real one. |
| **Sag** | How much the hose hangs down under its own weight. 0 = it only bends, 1 = a heavy hose. A stiff hose sags less. |
| **Smallest bend** | The tightest bend the hose may make, as a radius (from the maker's data sheet). 0 = no limit. You get a warning when the motion forces a tighter bend. |
| **Length** | How long the hose is along its middle. It stays this long. Read from the CAD part; make it longer when the machine needs more. |
| **Diameter** (in the fold **More**) | The outside diameter, read from the CAD part. Change it to draw a thicker or thinner hose. |

**End A** and **End B** say which part each end sits on. When the app picked the wrong part (or says "no part"):
click the right fitting in the 3D view, then press the **pipette** button next to that end. The end stays where
it is now and from then on moves with that part. **Fit to the CAD pose** reads the hose from the CAD file
again (length, diameter, ends); stiffness, sag and the smallest bend stay as you set them.

**A drag chain**

<img class="panel" src="img/panel_4_flex_chain.png" alt="Hoses and drag chains: a drag chain chosen, with Upper run, Bend radius, Links and its two ends"> <img class="wide" src="img/view_flex_chains.jpg" alt="The test gantry with X, Y and Z moved: the three drag chains have rolled">

1. Click **one link** of the chain in the 3D view and press **Add drag chain**. The app takes the whole row
   of links by itself.
2. It reads the link length, the bend radius, and which end is bolted to the part that stands still (the
   **Fixed end**) and which rides with the axis (the **Moving end**).
3. Move the axis: the chain rolls over its bend and the moving end stays on its bracket.

A chain that is drawn as **one solid** works too: select that part and press **Add drag chain**. The app then
draws links along it, and in the fold **More** you set the **Width** and **Height** of a link.

| Setting | What it does |
| --- | --- |
| **Upper run** | **Straight**: the run from the bend to the moving end goes straight (a chain that carries itself, hangs, stands or lies on its side). **Lies on the lower run**: a long chain whose upper run slides on the lower one. |
| **Bend radius** | The radius of the bend, to the links' pins. The bend keeps exactly this radius while it rolls. |
| **Links** | How many links there are (only for a chain the app draws). |
| **Link length** (in **More**) | One link from pin to pin. Read from the CAD. |
| **Fixed end / Moving end** | The part each end sits on, with the pipette button as for a hose. **Swap ends** makes the other end the fixed one: use it when the chain rolls the wrong way. |

**Warnings.** A problem shows in the list row, in the panel header ("1 of 4") and under the list, in red:

- **"too short at frame 120 (needs 35 mm more)"**: at that frame the ends are further apart than the hose is
  long. Make **Length** longer, or check the parts the ends sit on.
- **"bends tighter than 80 mm"**: the motion forces a tighter bend than **Smallest bend** allows. Make the hose
  longer or the motion smaller.
- A chain that **"cannot reach"**: its moving end goes further than the chain can follow – beyond its length, so far
  that the bend is pulled almost flat, or to the wrong side of the fixed run. Give it more **Links** or less travel;
  if the chain rolls the wrong way round, press **Swap ends**.

**Good to know**

- It works while you move joints and cylinders, in **Build & play**, in the render queue (also in the
  background), in saved scenes, with G-code programs, in turntables. The same frame always looks the same,
  whichever frame came before.
- After **Build & play**, changing a slider (stiffness, length …) is applied to the whole animation at once;
  you do not build again.
- A hose with some slack can lie in two ways, for example in a loop up or down. **Build & play** keeps one
  of them through the whole animation; a still of a single pose may show the other.
- The tick in the list switches an item off: the stiff CAD part shows again, exactly as imported. **−** takes it
  off the list; nothing is deleted from the model. **Select** (the arrow button) shows which part it is.
- The hose or chain takes the material of its CAD part, so paint schemes, hiding and fades work as before – until
  you pick a **Kind** (below): then it takes the kind's look.
- A model update (1 Import) keeps your hoses and chains, and the settings you changed.
- The clash check (6 Animation) leaves hoses and chains out.
- Not in yet: hoses that push against other parts or each other, hoses with three ends, and bundles of cables.

<a id="draw-hose"></a>
#### Draw a hose your CAD model does not have

If a hose is missing from the CAD model, draw it by clicking its two ends and any points it must go through.

Most CAD models have no hoses or cables. Draw them here, with a few clicks:

1. In 4 Motion > **Hoses and drag chains**, press **Draw hose** (or **Draw cable** for a soft cable that hangs).
2. Click the **fitting at end A**. The face under the mouse lights up in magenta with the line the hose will leave
   along: on a round stub or gland the hose leaves along its axis, from the end you click near; on a flat face (a
   fitting's end face, a port) from the middle of the face, straight out of it.
3. Click the **clips** the hose runs through, in order – as many as you like, or none. On a flat face the hose lies
   on the face; in a round bore it runs through along the bore.
4. Click the **fitting at end B**, then press **Enter**.

<img class="wide" src="img/view_drawn_hose.jpg" alt="A hose drawn with four clicks: from the valve block's fitting through two clips on the base to the arm's fitting">

The hose appears in the list (named "Hose 1", double-click to rename it) and follows the motion like a hose read
from CAD. Its **diameter** comes from a round fitting you clicked (else 20 mm; a cable 12 mm), its **length** is the
shortest smooth line between its ends and clips that keeps its bends wide, plus 5 %. When the joints that move its
ends have **limits**, the length is long enough for their whole travel; without limits it fits the pose you drew it
in (the message says so) – give the joint its limits and press **Length as drawn**, or make **Length** longer by hand.

While clicking: **Backspace** (or Ctrl+Z) takes the last click back, **Esc** or a right-click stops without drawing,
the middle mouse and the wheel move the view as usual. A hose, cable or chain itself cannot be clicked (it shows red):
click the part it is fixed to.

<a id="draw-chain"></a>
#### Draw a drag chain between two brackets

A drag chain in CAD is often one simplified block, of no use for an animation. Draw a real one:

1. Press **Draw drag chain**.
2. Click the **bracket of the fixed end** (on the part that stands still), then the **bracket on the part that
   moves**. It is drawn at once.

The runs lie along the travel of the slide joint that moves the second bracket, the **bend radius** is half the gap
between the two runs, and the link length, height and width follow from it; the number of **Links** is enough for the
joint's travel (with its limits; else the distance between the brackets now, either way). The app draws the links;
they roll with the axis like a chain read from CAD. Under the list: **Flip bend** puts the bend on the other side,
**Swap ends** makes the other bracket the fixed one, **Links for the travel** works the number of links out again.
Change **Bend radius**, **Links**, **Link length**, and in **More** the **Width** and **Height**, as you like.

<a id="replace-cad"></a>
#### Replace a simplified CAD hose, chain or cable

A drawn hose, chain or cable can **replace** the simplified CAD part: that part is then hidden for good – in the view,
in renders, in the clash check and in the web 3D model – and shows again when you remove the drawn one.

- Click a part that is named like a hose or a drag chain: the panel offers **Draw a hose to replace it** (or a drag
  chain). While you click, that CAD part is hidden, so the fittings or brackets under it can be clicked.
- Or later: choose the drawn one in the list, click the CAD part in the 3D view, press **Replaces selected CAD part**.
  One link of a CAD chain is enough: its whole row is replaced. The eye button beside it shows the CAD part again.

<a id="flex-kinds"></a>
#### Kind, colour and size

Every hose, cable and drag chain in the list – read from CAD or drawn – can get a standard **Kind**, a **Colour** of
that kind and a **Size** from its list (under the list, above Stiffness). The kind brings the look; the size sets the
numbers at once.

<img class="wide" src="img/view_flex_kinds.jpg" alt="Six drawn arches on the test arm's base, one per kind: hydraulic hose, steel-braided hose, pneumatic tube, spiral sleeve, machine cable, power cable">

| Kind | Colours | Sizes |
| --- | --- | --- |
| **Hydraulic hose** – black rubber with a white printed line | black, grey | DN 6 … DN 51 of EN 853 type 2SN (outer Ø and smallest bend from makers' data sheets for that standard) |
| **Steel-braided hose** – a woven stainless braid | stainless steel | the same as the hydraulic hose |
| **Pneumatic tube** – matte polyurethane | blue, black, clear (see-through), red, yellow, green, silver | outer Ø 4, 6, 8, 10, 12, 16 mm (bend radius: one maker's typical values) |
| **Protective sleeve** – a spiral wrap, the black hose showing in its gaps | black, orange, yellow | 16 … 63 mm |
| **Machine cable** – a PUR cable made to move in a drag chain | grey, orange, black, green | 6 … 28 mm, smallest bend 7.5 × Ø |
| **Power cable** – a fixed cable with a smooth sheath | black, grey | 10 … 60 mm, smallest bend 10 × Ø |

- **Size** sets the **Diameter** and the **Smallest bend**. Change either number by hand and the size reads
  **Custom**: your own numbers. The line under Size says what the size gives ("Ø 19.0 mm, smallest bend 130 mm").
- A kind also sets a sensible **Stiffness** and **Sag**; change them as you like.
- One look per kind and colour, shared by every hose that has it: in 3 Looks it is a group ("Pneumatic tube,
  blue"), so you can still change that look there for all of them at once.
- **Kind: As in the CAD file** (every hose read before this version) keeps the part's own look and your numbers.
- A hose drawn with **Draw hose** starts as a hydraulic hose, a cable drawn with **Draw cable** as a machine cable,
  each with the standard size nearest the fitting you clicked. A drawn hose whose length is still "as drawn" gets the
  length that keeps the new size's smallest bend.
- The sizes without a public standard (cables, sleeves, drag chains) are invented round numbers, not a maker's
  catalogue.

<a id="flex-id-band"></a>
**ID band.** A hydraulic hose has one more choice under Size: **ID band** – None, red, yellow, blue, green or white.
It draws a coloured band round the hose near each end, as makers mark hoses to tell circuits apart (the band starts
about 1.2 × the hose's Ø from the fitting and is as wide; at least 20 mm). It is part of the hose's look – no extra
part – so hoses with different bands still share one material in 3 Looks, and the band shows in renders, the render
queue and the Client view. The 3D web page shows the hose kinds' plain colour (no printed line, braid, sleeve wrap or
band yet).

<a id="flex-avoid"></a>
#### Avoid other parts

A hose or cable bends between its ends and does not see the rest of the machine: where it would hang down, it goes
straight through a part in its way. Tick **Avoid other parts** (under the list, below Length) and it stays outside
the parts near it – it **lies on them and slides along** while you move the machine, and in the built animation.

<img class="wide" src="img/view_flex_avoid.jpg" alt="The avoid test model: the lift is down, the hose lies on the grey block instead of sagging through it">

- **Which parts count:** every part that shows near the hose – within its length of its two ends, in the pose it is in
  when you tick it (and again at every Build). Not counted: the parts its ends and clips sit on (it goes into its
  fittings), other hoses, cables and chains, and parts you have hidden. A part that comes near only later in a motion,
  from further away, is not seen: tick the box again in that pose, or press Build & play again.
- The hose keeps its **radius** (+ 0.5 mm) from their surfaces. Where it bends round a sharp edge it can cut the
  corner by a millimetre or two (it is a row of short straight pieces).
- It comes out of a part **on the side of its ends**: a hose that sagged into a block lands on top of it. Once it lies
  somewhere it stays on that side while the machine moves.
- It costs time: on the test model about 0.1–0.15 s per pose while the hose lies on a part (while it is clear of
  them, as before: under 20 ms) and about 4 s for a 4-second animation. Switch it on only for the hoses that need it.
- A wall about as thin as the hose (a sheet-metal guard) can still be crossed where the hose sags into it.
- A hose that **must** go into a part (its fittings, clips or via points force it) shows where in the clash check
  (6 Animation > Clash check, **Check hoses**, on at first) – as every other hose does.

<a id="flex-route"></a>
#### Shape the route between the ends

The hose takes the shape its ends, length and weight give it. To lead it another way – round the far side of a
part, higher up, out of the camera's view – shape its route:

1. Choose the hose in the list and press **Shape the route** (under Avoid other parts). Its middle line shows as a
   thin white line, its ends and clips as grey dots.
2. **Click on the line** where it should go elsewhere: a **via point** (a white dot) appears there. Keep the mouse
   button down and **drag** it: the hose follows. A dot can be dragged again later; it moves square to your view, so
   turn the view to move it in depth.
3. **X** (or Delete) over a dot removes it. **Enter**, Space or a right-click: done – one step for Ctrl+Z. **Esc**:
   the route as it was.

The line under Avoid other parts says what the route runs through ("Route: 1 via point"); the **X** button beside
Shape the route takes every via point off. A via point sits on no part: it moves along with the parts the two ends
sit on – near end A with A's part, near end B with B's, in between part of each. The hose passes it smoothly, in the
direction from the point before to the point after.

**Automatic length** (ticked) works the length out again every time you change the route – long enough for the
joints' travel, as a drawn hose's first length. Unticked, the **Length** stays as it is and only its split over the
stretches between the points follows the route. Via points are kept when you save, and through a model update (where
they were in the view).

<a id="chain-types"></a>
#### Drag chain types

A drag chain the app draws (drawn with **Draw drag chain**, or a CAD chain that is one solid) has a **Type**, a
**Colour** and a **Size**:

<img class="wide" src="img/view_chain_types.jpg" alt="The test gantry: the drawn X chain as a closed chain, lids top and bottom, beside the CAD Z chain's open links">

- **Open chain** – two side links and a crossbar at the top and the bottom: the cables inside show.
- **Closed chain** – lids top and bottom: a closed tube.
- **Half-open chain** – a lid on the outside of the bend, crossbars on the inside.
- **Steel chain** – steel side plates with round crossbar tubes, for heavy duty.

Plastic chains come in black, grey and orange; the steel chain in steel. A **Size** ("Chain 50 x 25": inside width
x inside height, in your unit of Sizes) sets the link's width, height and length and the bend radius nearest the one it has; the
number of links changes so the chain keeps its length. A drawn chain keeps a bend no bigger than half the gap
between its brackets (a bigger one could not come back to the moving bracket). A drawn chain starts as an open chain
of the nearest size.

<a id="chain-fill"></a>
**Cables inside.** An open, half-open or steel chain the app draws is drawn with a row of cables inside (dark grey,
as many as fit side by side; two rows in a tall chain), so it does not look empty – they run from the fixed bracket
to the moving one and roll with the chain. Untick **Cables inside** (under Size) to draw it empty, for example when
the CAD model has its own hoses in it. A closed chain hides them (the tick is grey). New chains start with it on;
a chain from an older project keeps its look until you tick it. The cables are one material, the group "Cables in
drag chains" in 3 Looks.

<a id="chain-cad-links"></a>
**A chain of real CAD links** keeps its links' own shape: it has no type or size. The panel says what was read from
the links – "Read from its links: link 40 mm, 60 x 20 mm (width x height), bend 80 mm" – and the nearest standard
size, as a guide when you draw a chain like it.

