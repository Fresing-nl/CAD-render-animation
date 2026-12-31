<a id="clash"></a>
### Clash check: parts that run into each other

<img class="panel" src="img/panel_6_clash.png" alt="Clash check with Check hoses ticked: ARM.A × ARM.B, frames 49–51, 6.0 mm; a near miss with the block 2.0 mm; In the model itself: 1"> <img class="panel" src="img/view_clash.png" alt="The two arms drawn red in the view">

A part that drives through another one ruins a video, and can hide a real design fault. The **Clash check**
fold goes through the built animation and lists every two parts that run into each other. Loads made with
**Box…** in 8 Lifting plan are checked with them.

1. Open **6 Animation > Clash check**. If the panel is hidden, switch to **Animator** in the Workspace row.
   Press **Build & play** first. After the build the panel shows **Check for clashes**.
2. **Check for clashes**. It shows how far it is; **Cancel** (or <kbd>Esc</kbd>) stops it. The panel's header
   then says **3 clashes**, **no clashes**, or **not checked** (the animation was built again since).
3. The list: the two parts (their names as in the tree), the frames from–to, and how deep they go into each
   other at the worst moment, deepest first. A marker on the time line shows where each clash starts.
4. **Click a row**: the time line goes to the moment they are deepest in each other, both parts are selected,
   drawn red and the view zooms to them. The red is only drawn in the 3D view: their material does not change
   and renders never show it. **No red** takes it off, **Show again** goes back to it.

What counts:

- **Clash depth** (0.5 mm): parts that go further into each other than this.
- Only parts that move against each other are compared for clashes. Parts that keep their place against each other
  the whole animation (a welded frame, a bolt in its hole, everything one joint carries) are not clashes; see
  **In the model itself** below.
- Parts that already touch or overlap in the CAD model at the first frame (a pin in its bore, a press fit) only
  count when they go clearly deeper: by more than the clash depth plus half of the overlap they start with.
- Hidden parts are left out while they are hidden (Show / Hide steps, visibility sets).
- A model the project marks as left out is never checked: the demo's wind park (it never comes near the ship, and its
  nine turning rotors would make the check several times as long) and a demo kit's own scenery. The mark is kept with
  the project, also after a model update.
- Milling: the cutting part of a tool (from its tip up to the end of its flutes, from the tool list) going
  through the workpiece is meant to cut: it is not a clash (a 45° face mill: as wide as the top of its inserts). The rest of the tool, its holder and the spindle are
  checked against the workpiece, the vice and the table. With milling on, the workpiece is checked as it is cut at
  that moment; without it the shank may follow the hole the flutes make. A tool in the spindle or standing in its
  changer pocket touches them on purpose.
- Chips, coolant, air, labels, logos and stickers, the toolpath, the surroundings and props are not parts:
  left out.
- Fast moves (G-code rapids, a turning arm) are checked between frames too, so a part cannot jump through
  another one in one frame step. Between two frames every part moves on its own joint, the way the joints move it:
  a telescope section slides straight out of the one around it while the boom luffs, a cylinder's rod slides along
  its barrel. So a coarse animation (a pose every few frames) gives the same answer as a smooth one (before version
  0.2.285 nested sections could show a few millimetres into each other between frames).
- A rod deep in a long, thin bore (a cylinder or a pendant bar many metres long) is not mistaken for being inside the
  bar, also when the bar's wall is thinner than its mesh's facets.
- A step that puts parts somewhere else at once on purpose is a cut, not a move: a **Put together** with nothing
  taken apart before it puts its parts out at its first frame, and that jump is not checked as a path through the
  other parts. Every frame itself is still checked.
- **Parts that turn in place** – rollers, sheaves, drums, a coil, a shaft or a pin in its bore – fill the same room
  at every angle. The check finds them by itself: a part that turns about an axis that stays put (against the world,
  or against the carriage it rides on) and is round about that axis is held where it is and only moves with what
  carries it. A part that turns but is not round – a flat or a key on it, a sprocket's teeth, a cam, a wheel turning
  off its round centre – is checked at every moment, as before; only a part resting against it well away from what is
  not round (the rope in the groove of a sheave with spokes) is checked once per turn. The same goes pair by pair,
  whatever carries the two: a sheave turning on its pin while the head carrying both tips over is checked against
  the pin once per turn. A part that is not round but repeats – a rim fence of posts turning past its drive
  gearboxes – is checked over one post step and then left alone, as long as nothing touched in that step.
- **Parts far apart** are passed over quickly: the check first proves how far apart two parts are at least, and
  then leaves them alone until they have moved that far against each other (a small part spinning metres from a
  big frame is not tested again at every frame). Together that makes the check of a cable-lay deck with hundreds of
  rollers minutes instead of hours. Every shortcut is exact for the rows it shows: a part pair is only left alone
  when the check can prove nothing changes for it.
- **Big models use all your cores.** On a model of a few thousand parts or more, the check first leaves out every
  standing part that no moving part can come near anywhere in the animation (on a ship whose deck crane moves, most of
  the hull, the cabins and the engine room). Then it shares the part pairs out over helper programs – Blender started
  empty in the background, one per core but one, at most 8, 0.3–1 GB each and only as many as the free memory holds –
  and works a share itself. The list is the same, row for row, as when the app works alone; a helper that fails only
  makes the check a little slower. **Cancel** stops the helpers at once.
- **Warn about near misses** (off at first): also list parts that come closer than the distance under it
  (5 mm) without touching, when they were further apart at the first frame.

<a id="clash-hoses"></a>
#### Hoses and ground cables in the clash check

Leave **Check hoses** ticked (on at first) to check **cables on the ground** from 4 Motion >
[**Cables and paths**](#ground-cables) against machine parts, including while lifting a cable from a rack.
The check skips the cable’s own wheels and guide and, for a lifted cable, its rack.
**Build & play** separately warns about tight bends and checks cables in the same guide against each other.
To find a cable hitting a part, press **Check for clashes**.

The same tick checks every hose and cable of 4 Motion > **Hoses and drag chains** with the shape it has
in the built animation at every frame. A hose that goes further
into a part than the clash depth gets a row – "Hydraulic hose × BLOCK", the frames and how deep – like two parts do;
click it to see both red.

- It is checked against every part **except the ones its ends and clips sit on** (and what those hang in): a hose goes
  into its fittings and lies in its clips on purpose. The short stretch where it leaves each fitting (one and a half
  times its diameter) is not checked either: it sits in the fitting's direction.
- On a big model only the parts that come near the hose somewhere in the animation are looked at, so it costs little:
  the places the check reads anyway tell which parts those are.
- A hose with **Avoid other parts** on keeps out of parts by itself; a row for it shows where its fittings, clips or
  via points force it in.
- Drag chains, tracks and other cable paths are left out of this check.
- Unticking **Check hoses** leaves out both hoses and ground cables. After changing it, press **Check for clashes** again.

<a id="clash-model"></a>
#### In the model itself

Parts that stand still against each other but are drawn into each other in the CAD model are
not a motion clash. The check lists them once per pair, at the first frame, in a fold **In the model itself** under the
clashes (with how many on its right); fold it shut to hide the list. Clicking a row shows the two parts as for a clash.

- A part that **turns in place** (a roller, a sheave, a drum) is always compared with what it sits on, once: a roller
  drawn 5 mm into the deck, or a post through a roller, is listed – they would rub as it turns.
- Tick **Overlaps in the model itself** (off at first) to compare **all** parts that stand still against each other
  too: a block drawn into a plate, a frame member too long. On a big model this takes longer, and models drawn
  simply (members pushed a little into each other instead of welded ends) give many rows.
- **Grouped by name.** Pairs of the same two parts are one row: "HEB 300 × DECK PLATE t8: 28 pairs", the deepest pair's
  depth on the right, the group with the deepest pair first. A copy's number, a frame member's length and number
  ("HEB 300 - 8072 (043)") and a long plate number do not count in the name. Click the row: the view shows the deepest
  pair, and the box under the list says how deep the group's pairs go (from … to …). Tick **Every pair** above the list
  to see each pair on its own row.
- The app's own models – the built-in cranes and the test loads – have no overlaps in the model itself.
- Not listed: parts that only touch (flat faces on each other, no deeper than the clash depth), bolts, screws, nuts
  and studs (a thread drawn at its full size in a hole drawn at its core), tools and the workpiece.
- These rows are not counted as clashes: the header and the render queue's note stay as they were.

The result is kept with the project. Building the animation again with other steps clears it (the same steps
built again keep it). Building again *while* the check runs drops its result ("…built again while the clash check
ran: check again"): it would belong to neither build. You can scrub the time line while it runs; milling and coolant
follow. **Render animation** checks a film by itself before it renders
([Clashes before the render](#clash-before-render)); only adding a film to the queue without starting it gives just a
one-line note in the status bar.

<a id="clash-before-render"></a>
#### Clashes before the render

**Render animation** (also <kbd>Ctrl</kbd>+<kbd>F12</kbd>), **Start queue**, **Start now** and **Start later** look for
clashes first when the film was not checked since you last changed it. You need not press Build & play or Check for
clashes before.

1. In place of the button you see how far the check is, with **Render without the check** beside it. The cross (or
   <kbd>Esc</kbd>) stops the check and renders nothing.
2. **No clash:** the render starts by itself.
3. **Clashes:** the app asks, for example "3 clashes, worst 38 mm: TOOL in WORKPIECE". **Look** opens the list on the
   deepest clash and goes to that moment; nothing renders. **Render anyway** renders the film as it is.

- Clashes you accepted with **Render anyway** are not asked about again until you change the film, a part or the clash
  depth. **Check for clashes** in the panel counts too: no second check for the same film.
- **Does the check take longer than about a minute?** Then the button says **Render now, check beside**: the render
  starts at once, the check goes on, and tells you afterwards if it found something. If it did, **Look** shows it and
  **Let it render** closes the question; the render itself goes on until you stop it.
- **Start queue** checks every waiting film of the open project, one after the other. Films of other projects in the
  queue are not checked, and neither is **Render again** on a stopped job.
- A film in which no part moves, a turntable, a picture, a Quick look and a Time test never ask. The Client view does
  not check either.
- When a Build would move keys you set by hand, the app does not build it for the check: the film renders unchecked and
  one line says so.

How long it takes, measured on the 4-core cloud test machine: the test crane's animations 2.5–3.5 s (its luffing
cylinder slides in its barrel; 0.1–0.3 s before version 0.2.101), the CNC
gantry's 2,983-frame tool-change program 7 s, the scissor lift and crank (49 parts that touch everywhere) 15 s,
the PC check's made-up 3,000-part machine 10 s long 73 s (its modules run through each other on purpose: 1,668
clashes), the old cable-lay demo's 73 s animation with its turning rollers, wheels, sprockets, sheaves and carousel
3.4 min (Draft meshes; 14 min before version 0.2.90), the demo "Vessel in a wind park" (its crane, propellers and
radars; the park left out) under a minute.
Expected on a PC with a fast processor: about half as long (not measured yet).

