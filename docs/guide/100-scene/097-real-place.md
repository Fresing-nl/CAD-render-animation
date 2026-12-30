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

<a id="real-place-railways"></a>
**Railways.** With the tick **Railways** in box 4 the map's railways, trams and metros above the ground come as real tracks: rails,
sleepers, stones and turnouts, on dams and in cuttings where the ground asks for it. The line under the tick
says what the map has before you press Make, for example "5 tracks (3.3 km), 1,500 V overhead line, 5 turnouts, 5 level crossings.
Sleepers: a guess, concrete".

- The map says where the tracks lie, never what they are made of. The sleepers and rails are the usual ones of the country, so they are
  always **a guess**. The app finds the country by the place; pick another one under **Country** if its railway should look different.
- Each track is an ordinary one of step **10 Railway tracks**: click it in the view to change its kind, its bends or its height, or to take
  it away. See [Railway tracks](#railway-tracks).
- **Bridges** of a railway are left open for now: the track goes on without anything under it. Tunnels are left out. At a
  level crossing the street stops at the tracks; its boards and barriers, buffer stops and the overhead line are not drawn yet. **What is not there, and what is a guess** names each of them.
- Without the tick a railway is only a strip of gravel.

<img src="img/real_place_rails.png" alt="Half a station made from a map: two tracks opening out into many through turnouts, houses on both sides">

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
