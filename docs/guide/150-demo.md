<a id="demo"></a>
## Demo project – Vessel in a wind park

The **demo project** shows what the app can do on a big model, ready to show to others: an invented ship (about
120 m, with her own deck crane and a plain working deck; about 200 parts) holding her place in an invented
**offshore wind park** (nine turbines and a substation, about 760 parts more), with the park's power cable lying on
the seabed right under her. It is **not** a real ship, park or anyone's design: the app draws it itself, from
general sizes.

<img class="panel" src="img/demo_overview.jpg" alt="The demo ship on the open sea in the wind park, seen from the bow">
<img class="panel" src="img/demo_crane.jpg" alt="The demo ship's deck crane: pedestal with ladder and platform, the cab, two luffing cylinders under the boom, the ball hook">

**Make it (once per version)**
1. **Fresing > Make demo project…**, pick **Vessel in a wind park**, then **Make it**. It is made in the background in a
   minute or two; the bottom line of the window shows how far ("Writing the model 1/3", "Importing", "Joints 10/13",
   "Animation"). You can keep working.
2. To stop it: **Fresing > Cancel beside Make demo project**. The unfinished project is removed. Earlier demos stay. The bottom line says "Stopping the demo
   project …" until every program the build had started has ended (a few seconds); then **Make it** works again, as
   often as you like. If a model cannot be read, the message names its file, and the folder keeps "Make demo log.txt"
   with what happened, line by line.
3. When it is ready a small window says so: click **Open demo project**. Later: **Fresing > Make demo project… > Open demo project**, or **Demo project** on the start screen and in your favourites: it opens the demo of this version when it is made (the start screen has **Make again** beside it) and the Make window only when it is not. Save
   your own project first: changes that are not saved are lost when another project opens.

Each build gets a new **Build-…** folder under **Documents\Fresing Render\Demo** or the folder you chose.
Inside it, the version folder holds the project and a **model** folder with its STEP files. **Open demo project**
picks the newest finished build of this version. Earlier builds and your own files stay where they were.

**What is in it** – set up the way you would, with the app's own buttons:
- **The ship:** a shaped hull – a raked bow with flare and a bulbous bow, a sheer forward, a flat transom with a
  skeg, bilge keels –, a plain deck with a bulwark all round, an accommodation block with rows of windows, a bridge
  with wings, two funnels, a mast with two radars, antennas and lights, lifeboats in davits, railings, bollards,
  fairleads, hatches, windlasses with their anchors in the hawse pipes, and a rubbing strake along each side. Under
  water: two **azimuth thrusters** at the stern (a propeller in a nozzle, each turns about its upright axis) and two
  **bow tunnel thrusters** (openings through the bow, a propeller inside each).
- **Her deck crane:** on the port side amidships, its boom parked up and forward, a **hoist** on the boom – a drum at
  its foot, the wire along under the boom over a sheave at its head and down to a ball hook. She stands on a round
  pedestal with a door, a ladder and a platform with railings; on it turn the machinery house and the driver's cab, and
  two **luffing cylinders** (4 Motion > Cylinders) hold the boom: move the slider of **Luff** and they follow.
- **Looks:** the hull dark blue with light run-down streaks, a black boot-top band round the waterline, red
  antifouling below with **marine growth** under the waterline, the name "DEMO LAYER" on both bows and draft marks
  fore and aft (text decals), a non-slip deck, a white superstructure with tinted glass, a yellow crane with an orange
  ball hook, galvanised railings and davits, orange lifeboats, bronze propellers; the rubbing strake and the deck
  fittings are worn down to bare steel at their edges.
- **4 Motion:** 13 joints on the ship and 19 in the wind park, plus the crane's wire speed. The ship's own: each
  azimuth thruster's **Steer** and **Propeller turn** (riding on the steer), each bow thruster's **Propeller turn**,
  the two radars' turn, and the deck crane's **Slew**, **Luff** (0 = parked; negative lowers the boom), **Hoist drum
  turn**, **Head sheave turn** and **Hook lower**. The crane's hoist wire is a cable of 4 Motion > Cables and paths on
  its own speed joint, **DECK CRANE: Hoist wire travel** (metres of wire paid out): it is wound on the drum in
  layers (4 Motion > Drums and carousels; the drum turns as the wire comes off) and its end rides on the ball hook,
  whose **Hook lower** follows the wire one to one – pay out 20 m and the hook goes down 20 m.
- **The wind park:** nine turbines on monopiles in three rows – 1.2 km apart along a row, 1.5 km between the rows –
  and an offshore substation between the rows (a jacket on piles, three decks under cladding, a helideck, a crane,
  J-tubes up to its cable deck, a boat landing). The turbines are sized from the IEA 15 MW reference turbine's public
  numbers (240 m rotor, 150 m hub height); each has a transition piece with its platform, boat landing, ladder, davit
  and J-tubes, and scour rock round its foot. They are their own model, **DEMO WIND PARK** (file demo_park.step),
  that stands on the seabed; **5 Scene & Render > Vessel motion** keeps it **Still**, so it never heaves or rolls with
  the ship. 4 Motion: per turbine **WTG nn: Yaw** and **WTG nn: Rotor** (a motor; every rotor faces the same wind and
  turns clockwise seen from the front, each at its own phase), and **Park: on to turbine B** (moves the whole park
  along the cable). The park is scenery: the model's size, the floor and vessel motion still measure the ship. It is
  left out of the clash check (see [Clash check](#clash)). **Lights:** red aviation lights on every nacelle and yellow
  marine lights on the platforms and the substation's corners flash together; the substation's floodlights burn
  steadily.
- **The power cable** (Ø 200 mm) comes up the J-tube of turbine **WTG 05**, runs over its scour rock down to the
  seabed and lies on along it – right under the ship – to its sealed end beside turbine **WTG 06**, 1.2 km on.
- **5 Scene & Render:** the open sea (the waterline where the ship floats), 30 m deep, with a **cut-away** of 150 m ×
  30 m behind the stern (its size typed in) so you see the seabed, the cable and turbine WTG 05's foot; the Sun light
  look, Weather & time; saved cameras **Overview**, **Stern thrusters** (under water, looking at the azimuth
  thrusters), **Hull side** (along the starboard side from ahead of the bow), **At the seabed** (along the cable to
  WTG 05's foot), **Deck crane**, **Beside turbine A**, **Park overview** and **Park at night** (saved with the night weather: **Use** it and render, and you get the dark picture with the lights), and a second saved
  scene **At the quay** (the ship moored starboard side to). The brand kit "Demo".
- **Vessel motion:** on the open sea the ship heaves, pitches and rolls gently with the swell (Calm).
- **6 Animation > What it can do today** (about a minute, plus the title and end card): she sails in at 6 knots (a
  wake, her waves, a bow wave) in a flight round her that ends riding with her on the swell; **beside turbine
  WTG 05**: its boat landing and J-tube, the cable going down into the sea; then she holds her place over the cable on
  her thrusters (**Vessel at work**, dynamic positioning) and her **deck crane** slews outboard and lowers its hook,
  the wire coming off the drum; along the **hull side** and, under water, the **stern thrusters** turning and pushing;
  **at the seabed**: the cable coming down WTG 05's J-tube and lying on under the ship; the **park from above**; last,
  **the park at night**: a Weather & time step to Night shift, the red and yellow lights flashing together across the
  park. The rotors, propellers and radars turn all the time. Click **Build & play**, or put it in the render queue.

<a id="demo-kits"></a>
### Demo kits

A **demo kit** is a demo project someone made for the app – its own model and animation – in one **.zip** file. The
app's own demo needs no kit; a kit adds a demo of its own to the list.

1. **Fresing > Make demo project…** lists the demos: the app's own, then every kit you added (its name and kit version).
2. **Add a demo kit…** under the list: pick the kit's .zip. The app checks it and keeps a copy in its settings folder;
   the kit is now in the list. Adding a newer zip of the same kit replaces the older one.
3. Pick the kit in the list and click **Make it**: its demo is made in the background like the app's own (the bottom
   line shows how far, **Fresing > Cancel beside Make demo project** stops it). It goes to
   **Documents\Fresing Render\Demo\Kits\<kit>\Build-…\<version>**, next to the app's own demo. **Fresing > Make demo project… > Open <kit name>**
   opens it. A kit with films puts them in the render queue once ([A demo kit's films](#kit-films)).
4. **Remove** (next to Add a demo kit…, with the kit picked) takes the kit off the list; a demo already made from it
   stays.

**Versions:** a kit is made for some versions of the app ("made for 0.2.180–0.2.199", shown under the list). After an
update that is outside them, the app says so – download the kit's newer version and add it again.

**A demo kit is Python code that runs in the app:** add only kits you made yourself (see the company notes,
`docs/COMPANY-USE.md`). In the **Client view** Add a demo kit… and Remove are switched off.

