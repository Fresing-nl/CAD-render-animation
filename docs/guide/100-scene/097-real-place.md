<a id="real-place"></a>
### A real place from the map

**Real place…** makes the ground, streets, water, plants and buildings of a real spot, from a link you copy out of a map
in your browser. Everything it makes are the **Outdoor** tab's own pieces: you can move a building, change a street or paint
the ground afterwards, one by one.

1. **Fresing > Surroundings maker…**, tab **Outdoor**. In step **1** press **Real place…**. The page has five boxes, from top
   to bottom.
2. **1 Where.** In your browser: open OpenStreetMap, Google Maps, Bing or Apple Maps, click the spot, copy the page's address and
   press the paste button at the end of the row. Coordinates work too ("53.5373 N 9.918 E"). If the numbers can mean two
   places, both are shown: click yours. Under it the **Width** and **Depth** of the square, and how much is fetched and how long
   that takes. From 4 km² the line warns you: it still works, it takes minutes and the project gets big.
3. **2 Get the map.** The first time the page lists which servers it asks and what each one is sent: the corners of the
   square, never your project or your name. **Nothing is sent before you press Yes, fetch it.** **Cancel** stops it at any
   moment. Without a network, or when your organisation switched this off (the page says so), **From files…** takes a
   downloaded map (`.osm`) and height files (GeoTIFF).
4. **3 Is this the spot?** The map is drawn in the window's view with a green square on it. **Drag** the square to move it, a side
   or a corner to size it (**Esc** while you drag: as it was). Then press **Get what is missing**: only what is new is
   fetched.
5. **4 Make.** Press **Make this place**. First everything is worked out while you go on working, then the pieces are put down;
   the bar shows how far it is and **Cancel** leaves the project as it was. **Ctrl+Z** takes the whole place away in one step.
6. **5 The machine.** Press **Click where the machine goes** and click on the ground. **Level** keeps it upright, **With the
   slope** lets it lean with the ground. Making the place puts the machine on its ground too (over water: on the nearest dry
   ground). An animation you built is taken off by that: press **Build & play** again.

<img src="img/real_place_map.png" alt="The Real place page beside the map drawn from above, with streets, buildings, water and woods and a green square with handles">

<img src="img/real_place.png" alt="The same village made: ground, streets with crossings, houses and trees from above">

**On the Dutch coast** the dunes, the beach and the sea bed come from measured heights by themselves. Box 4 then shows where the
water stands: **Low**, **Mean** or **High** of the nearest tide gauge, or a level you type (above NAP). They are averages, never
today's water. Press **Make it again** after a change. Land that lies lower than the sea (a polder) is lifted to just over the
water; the page says how much.

<a id="real-place-netherlands"></a>
#### In the Netherlands: true ground, true roofs, a photo from above

A square that lies in the Netherlands altogether gets more by itself. The list in box 2 names each source, and because these
servers are new the app asks for your yes once more.

- **The ground** comes from heights measured every half metre: a dyke has its crest, a ditch its depth, a farm its mound. The measuring
  leaves holes under buildings and on water; the app fills them in from the ground round them and says how much that is.
- **The roofs** are fitted to each building's own measured roof: flat, two slopes, hipped or one slope, as high as it is. An L-shaped or
  stepped building becomes two or more buildings side by side. All of them can be changed on the **Workshop** tab like any other. Under **What is not there,
  and what is a guess** you read how many it is: "812 of 1,150 roofs from data". The rest keep the app's guess. A roof steeper than 45° is
  drawn at 45°: its eaves a little higher and its ridge a little lower than the real ones.
- **Photo from above on the ground** (box 2, off from the start): the ground wears a photo from the summer of 2025 when
  the camera is high up. Tick it, then press **Get what is missing** once.

**From what height the photo looks good:** below 60 m above the ground you see nothing of it, from 120 m on all of it. In a photo from above the
houses, the cars and their shadows lie flat on the ground, so close by the app's own grounds are better. Streets, houses, water and
plants are always the app's own. Untick it and the ground is as it was, without making the place again. A 3D page always shows the app's
own grounds.

On the border with Belgium or Germany, on land or at sea, nothing of this is asked for: the whole square is made the way it is made
anywhere else. A square larger than 25 km² gets the true ground, but not the true roofs.

<img src="img/real_place_nl.png" alt="An invented village behind a dyke from above: at the left with the app's own grounds, at the right with the photo on the ground">

**What is not there, and what is a guess** at the bottom names it: bridges and tunnels are left open for now, some things the map
has are not made, and which building heights are guesses because the map does not say them. Houses have walls and a roof but no
windows or doors: add them on the **Workshop** tab where the camera comes close. The ground ends at the edge of the
square.

**Again, or another size.** If you changed something by hand since the place was made, the page names it and asks: **Replace** or
**Keep it**. The map and the heights are kept in the folder `<project>_place` beside your project; give it along
when you give the project to a colleague who wants to make the place again.

**How long it takes** stands under **Make this place** once the map is there. On a 4-core machine without a graphics card a
village of 700 x 700 m took about 20 seconds, 1 km² of dense town a minute and a half and 4 km² of countryside about one minute; 4
km² of dense town takes nearly a quarter of an hour and over 10 GB of memory. Most of that is worked out while you go on
working. At the very end the window stands still for some seconds while Blender takes in all the new pieces.

<a id="real-place-credits"></a>
#### Whose map it is: the line in your pictures

The map and the heights are free to use, also for sales pictures, but whoever shows them must name their makers. The app
does that by itself: a small line at the top left of **every picture, video and PDF page** of a project with a real place, and
a line with links at the bottom of a **3D page**. The page's fold **Credits** shows the lines. They go away when you take the
place out.
