<a id="real-place"></a>
### A real place from the map

**Real place…** makes the ground, streets, water, plants and buildings of a real spot, from a link you copy out of a map
in your browser. Everything it makes are the **Outdoor** tab's own pieces: you can move a building, change a street or paint
the ground afterwards, one by one.

1. **Fresing > Surroundings maker…**, tab **Outdoor**. In step **1** press **Real place…**. The page has six boxes, from top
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
7. **6 The far land.** What lies behind the square: see [below](#far-land). It is fetched and made with the place.

<img src="img/real_place_map.png" alt="The Real place page beside the map drawn from above, with streets, buildings, water and woods and a green square with handles">

<img src="img/real_place.png" alt="The same village made: ground, streets with crossings, houses and trees from above">

**On the ground** the grass stops at paving, walks and drives. A narrow path keeps its surface down the middle
and blends into the ground at the sides. On a two-lane motorway a dashed line separates the lanes. A single-lane
slip road has only edge lines.

**On the Dutch coast** the dunes, the beach and the sea bed come from measured heights by themselves. Box 4 then shows where the
water stands: **Low**, **Mean** or **High** of the nearest tide gauge, or a level you type (above NAP). They are averages, never
today's water. Press **Make it again** after a change. Land that lies lower than the sea (a polder) is lifted to just over the
water; the page says how much.

**What is not there, and what is a guess** at the bottom names it: bridges and tunnels are left open for now, some things the map
has are not made, and which building heights are guesses because the map does not say them. Houses have walls and a roof but no
windows or doors: add them on the **Workshop** tab where the camera comes close.

A bridge marked on the map counts even over a narrow canal. A guess at the deck height stays out of the building
count. If the map names a crop, Real place keeps the name even when it has to estimate how the ground looks.

**Again, or another size.** If you changed something by hand since the place was made, the page names it and asks: **Replace** or
**Keep it**. The map and the heights are kept in the folder `<project>_place` beside your project; give it along
when you give the project to a colleague who wants to make the place again.

**How long it takes** stands under **Make this place** once the map is there. On a 4-core machine without a graphics card a
village of 700 x 700 m took about 20 seconds, 1 km² of dense town a minute and a half and 4 km² of countryside about one minute; 4
km² of dense town takes nearly a quarter of an hour and over 10 GB of memory. Most of that is worked out while you go on
working. At the very end the window stands still for some seconds while Blender takes in all the new pieces.

<a id="far-land"></a>
#### The far land: hills, woods and towns to the horizon

Behind the square the real land goes on for 30 km: hills and mountains at their real heights, woods, fields, towns, lakes and
the sea. It is there to be looked at, not to work on: you cannot click it, it makes no shadows, and the clash check and **Fit** pass over it.

- **Land to the horizon** (box 6, on from the start): the far land is fetched and made with the place. Take the tick off and it goes
  away; the place stays.
- **Satellite photo on it**: the far land takes its colours from a satellite photo of 2021 in place of the app's own colours for
  woods, fields and towns. The photo comes from a server of its own, so the page asks you once more first; it is 10 to 30 MB. The
  ground close by never shows it. One point of the photo is 40 m wide or more: it is right from the air and for what is far away.
- **A place you made earlier** gets its far land with one button: **Get the far land**. Only what is missing is fetched, the place itself is not
  made again. With the photo's tick changed the button makes it anew.
- It joins your ground by itself: raise, lower or paint the ground at the square's edge and the land behind follows when you let go.
- The haze follows the project's weather: with fog or rain on **Weather** you see less far, and snow lies on the far land too. Beside
  the sea its shores follow the **Water level**.

<img src="img/real_place_far.png" alt="The invented village from above with the far land behind it: fields, a lake, a town and mountains in the haze">

Woods and towns out there are simple shapes: tree tops, single trees along the nearest woods, houses as blocks. Put the camera inside the
square, or make the square larger where it comes closer. The far land adds at most 150,000 triangles to the project.

<a id="real-place-credits"></a>
#### Whose map it is: the line in your pictures

The map and the heights are free to use, also for sales pictures, but whoever shows them must name their makers. The app
does that by itself: a small line at the top left of **every picture, video and PDF page** of a project with a real place, and
a line with links at the bottom of a **3D page**. The page's fold **Credits** shows the lines. They go away when you take the
place out.
