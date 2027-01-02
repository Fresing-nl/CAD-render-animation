<a id="vessel-work"></a>
### Vessel at work

<img class="panel" src="img/panel_5_vessel_work.png" alt="Vessel at work">

**Learn it:** [The ship at sea](#learn-ship-at-sea) sails ahead with a wake.

What the vessel does shows in the water: sailing ahead it leaves a white wake that turns a pale, milky grey-green and
fades to a calm lane, and its waves fan out behind the bow, holding its place on its thrusters it throws white,
boiling jets out beside the hull – and the
propellers turn with it. It works on the **Open sea** and the **Vessel deck**, with **Foam** ticked (Background &
surroundings). Without a sea the panel shows one line and the button **Use the Open sea**.

1. In **5 Scene & Render > Vessel at work**, open **Thrusters** and press **Find thrusters**: the app looks for joints whose names say propeller (screw,
   schroef, Schraube) and reads what kind each one is – an **Azimuth** (a propeller in a pod that steers round on
   its own upright joint: that joint is its **Steer joint**), a **Tunnel** thruster (pushes water to port or
   starboard through a tunnel across the hull) or a **Shaft** propeller (only pushes ahead). Not found? Pick the
   propeller's joint in 4 Motion > Joints and press **+**. Up to 6 thrusters.
   - Below the list, for the selected thruster: its **Propeller** joint, **Kind**, **Steer joint** (an azimuth's
     CAD position must push the vessel ahead), **Full speed (rpm)** – how fast it turns at full power in the video
     (30 to 120 look right; real propellers turn so fast they flicker) – and **Turns the other way** when it turns
     backwards.
2. Pick what the vessel does:
   - **Still**: no wake, no jets, the propellers stop.
   - **Ahead** at **Speed** in knots (the same vessel speed as in Weather & time): a wake behind the stern (**Trail**,
     below), the waves of a ship – a wedge of about 19.5° each side behind the bow, narrower behind a
     [fast boat](#vessel-work-fast), their crests 2πV²/g apart (about 10 m at 8 knots). The waves rise above the sea and
     get lower the farther they run out. White water rolls off the bow and along the sides,
     as wide as suits the size of the hull. Thin threads of foam peel off, run along her side and break. The propellers
     push, the azimuths point aft: each leaves its own stream of white water right behind the stern, whiter and longer
     the harder it pushes; further back they run together. A narrow, ragged belt of foam lies along the
     hull, and loose white patches drift past along a line on each side of the wake.
   - **Sideways** (DP: holding or shifting the vessel's place): **Push to** port or starboard with **Thrust** (1 = full
     power). The azimuths swing round, the tunnel thrusters run; white jets stream out on the other side, where the
     water goes, as long and as white as the thrust makes them. Each jet slows down, spreads, breaks up into
     patches, turns milky and fades.
   - **Turning** on the spot: **Bow to** port or starboard. The thrusters forward push the bow one way, those aft the
     stern the other.

The line under it says what the water shows; the panel's header shows "Ahead 8 kn", "Sideways to starboard 60%" or
"Still". The steer joints turn at once; the propellers' turning is seen in a video.

<a id="vessel-work-trail"></a>
<img class="panel" src="img/panel_5_vessel_trail.png" alt="Vessel at work: Ahead with Speed and Trail">

**Trail** (under Speed) sets how long the wake is: how long the water shows where the vessel sailed. At 100%
it is as real: white water for about half a minute, a milky grey-green for one to three minutes, then a calm lane – smaller waves, no white caps – for
about ten minutes, far behind her. Lower it to make the wake behind the ship shorter, 0% shows none,
200% doubles it. It works at once, also after **Build & play**.

**When she slows down** in a video, the old waves keep their speed and spacing. The white trail stays in the
water and fades. Try a **Vessel at work** step from **Ahead** to **Still** over ten seconds, then shorten the
step to a second and a half and build again. On a planing boat the stern settles as she loses lift. With the
short step a following crest can lift her again and run past the bow. Start her off again to see her cross
the old waves. On a ship slowing over minutes you may see little more than the bow wave dying away.

To put the engines astern, [drive a ship](#drive-ship) with working propellers and hold **Down**.
As she loses way, look for white water spreading forward along her sides. The wake is an estimate for
deep water. Use the actual vessel’s data for stopping distances.

<a id="vessel-work-fast"></a>
**A fast boat:** set **Speed** up to 45 knots. A small, light hull at that speed no longer pushes through the water but
slides over it. The app reads her hull (length, beam, draught, weight, the V of her bottom) and works out how she lies:
she rises, her bow comes up a few degrees, and behind her transom the water stands open as a hollow that closes into a
hump of white water. Thin sheets of water fly out beside her. Two smooth ridges run out to both sides, as far as one can
see on calm water, and lie in a narrower wedge the faster she goes. The white begins where the spray lands: a band on each
side and one in the middle, which tear into lace and drift apart. In a bend the whole wake follows her, the outer band
thicker. It works at once when you move **Speed**, with **Vessel motion** on or off, and in a video whose **Vessel at work**
step changes the speed, and for a boat you **drive** in the video, at the speed she really sails. A long ship is not a fast boat at any speed she can reach: nothing changes for her.

- The lines under the buttons say how far her bow is up and how deep the hollow is. When a hull like hers does not
  usually go that fast, a line says so; she sails at that speed all the same.
- Put the **water level** where the boat really floats: too low, and she stands on her outboards.
- While you play the video in the 3D view the hollow is drawn coarser than in a render, to keep it quick.
- The 3D web page shows the narrow wedge, not the hollow, the ridges' height or the new white.

<a id="vessel-work-step"></a>
**In a video:** add a **Vessel at work** step in 6 Animation. It starts from what the vessel did before it (the
panel's setting, or the step before) and changes to its own over the step's time: from **Ahead** to **Sideways** the
vessel slows, the wake fades, the azimuths swing round and the jets grow. The water a propeller has thrown out stays
where it went: a thruster that stops leaves its white water to fade, one that swings round starts a new stream beside
the old one. **Build & play** turns the propellers – each
as fast as its load, speeding up and slowing down with the steps – and steers the azimuths. A propeller that another
step already moves (a Run motor step) is left to that step; Build says so. Saved scenes keep what the vessel does. Change the panel after
Build (what the vessel does, the speed, a thruster) and the built animation is taken off, as it would still show the
vessel as before: press **Build & play** again.

<a id="vessel-work-current"></a>
**In a current** (an ocean type with a current, Background & surroundings > Sea – Calm, Rough and From the wind have
none): the wake follows the water flowing past the hull, not the bow. A ship laying cable at 0.3 kn in the North Sea's
0.6 m/s current from the side leaves a trail that drifts off about 75° from the stern line, downstream, and its waves
belong to its speed through the water; the line under the buttons says so ("the wake drifts 76° to port, 1.2 kn
through the water"). The propellers' water goes along too: a jet bends over downstream and drifts away while it fades. A vessel lying still shows a faint trail drifting
downstream from its stern once the current is at least **Trail from** (in **More**, standard 0.5 m/s): raise
it to keep a still vessel's water clean, lower it to show the trail in a weaker current. Without a current all of this
is as before.

It plays with "Auto Run Python Scripts" off, in EEVEE and Cycles and in the render queue. Where the sea mesh is fine enough the waves lift its surface. Farther away you see them in the light on the water.
The jets colour the surface. There are no bubbles under water yet.

