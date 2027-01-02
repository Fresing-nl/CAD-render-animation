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
5. **4 Make.** Press **Make this place**. You can go on working while the place is worked out. Trees and bushes grow
   once the crossings, paths and gardens are in place. Then the pieces are put down. The bar shows how far it is.
   **Cancel** leaves the project as it was. **Ctrl+Z** takes the whole place away in one step.
6. **5 The machine.** Press **Click where the machine goes** and click on the ground. **Level** keeps it upright, **With the
   slope** lets it lean with the ground. Making the place puts the machine on its ground too (over water: on the nearest dry
   ground). An animation you built is taken off by that: press **Build & play** again.
7. **6 The far land.** What lies behind the square: see [below](#far-land). It is fetched and made with the place.

<img src="img/real_place_map.png" alt="The Real place page beside the map drawn from above, with streets, buildings, water and woods and a green square with handles">

<img src="img/real_place.png" alt="The same village made: ground, streets with crossings, houses and trees from above">

**An older map** still opens. Press **Get it again** to fetch newer details such as building parts, cliffs and locks.
The map keeps these details even where the scene does not draw them yet.

Real place draws the gravel under the railway lines on the map. Tracks you drew before making the place settle into the new ground.

**On the ground** the grass stops at paving, walks and drives. A narrow path keeps its surface down the middle
and blends into the ground at the sides. On a two-lane motorway a dashed line separates the lanes. A single-lane
slip road has only edge lines.

Look near gates and entrances for worn approaches, and along ditches for a damp bank. People can cut the bend of a path.
A bench, stop or swing marked on the map can leave a bare patch even where the app has no model for the object yet.
These signs of use are estimates. The ground under a building or gate follows it when you move it. Marks from the
map itself stay where the map put them.

**On the Dutch coast** the dunes, the beach and the sea bed come from measured heights by themselves. Box 4 then shows where the
water stands: **Low**, **Mean** or **High** of the nearest tide gauge, or a level you type (above NAP). They are averages, never
today's water. Press **Make it again** after a change. Land that lies lower than the sea (a polder) is lifted to just over the
water; the page says how much.

<a id="real-place-netherlands"></a>
#### In the Netherlands: true ground, true roofs, a photo from above

A square that lies in the Netherlands altogether gets more by itself. The list in box 2 names each source, and because these
servers are new the app asks for your yes once more.

- **The ground** comes from heights measured from the air, one every metre (every 2 m in a square over 4 km²): a dyke has its crest, a ditch its depth, a farm its mound. The measuring
  leaves holes under buildings and on water; the app fills them in from the ground round them and says how much that is.
- **The roofs** are fitted to each building's own measured roof: flat, two slopes, hipped or one slope, as high as it is. An L-shaped or
  stepped building becomes two or more buildings side by side. All of them can be changed on the **Workshop** tab like any other. Under **What is not there,
  and what is a guess** you read how many it is: "812 of 1,150 roofs from data". The rest keep the app's guess. A roof steeper than 45° is
  drawn at 45°: its eaves a little higher and its ridge a little lower than the real ones; the page says how many there are.
- **Photo from above on the ground** (box 2, off from the start): the ground wears a photo from the summer of 2025 when
  the camera is high up. Tick it, then press **Get what is missing** once. The view shows it when it is set to **Rendered**.

**From what height the photo looks good:** below 60 m above the ground you see nothing of it, from 120 m on all of it. In a photo from above the
houses, the cars and their shadows lie flat on the ground, so close by the app's own grounds are better. Streets, houses, water and
plants are always the app's own. Untick it and the ground is as it was, without making the place again; the photo stays in your project, and the tick brings it back. A 3D page always shows the app's
own grounds.

**When a server does not answer,** the place is made without what it has, and the page says so. **Get what is missing** asks for it again.
**Get it again** asks for everything anew; what does not come then stays as you had it. After new roofs came, press **Make it again**.

On the border with Belgium or Germany, on land or at sea, nothing of this is asked for: the whole square is made the way it is made
anywhere else. A square larger than 25 km² gets the true ground, but not the true roofs.

<img src="img/real_place_nl.png" alt="An invented village behind a dyke from above: at the left with the app's own grounds, at the right with the photo on the ground">

**What is not there, and what is a guess** at the bottom names it: a bridge or tunnel that could not be built and why, some things the
map has that are not made, and which building heights are guesses because the map does not say them. For small homes, **Mapped building parts**
estimates doors, windows and wall finishes along the street. You can change the walls and add your own openings
on the **Workshop** tab. An opening you add takes precedence over an estimate.
A bridge marked on the map counts even over a narrow canal. A guess at the deck height stays out of the building
count. If the map names a crop, the page keeps the name even when it has to estimate how the ground looks.

<a id="real-place-details"></a>
#### Choosing the details

After **Get the map**, look in **4 Make**. Choices appear for the map you fetched.
**Rivers and falls**, **Footpaths and cycleways** and **Moor brook** start off.
The other detail choices start on. With **Local water colours**, tick **Moor brook**
to use brown peat water for streams marked as boggy. Otherwise they use the ordinary
brook colour. Opening a saved place keeps its appearance. The ticks take effect
when you press **Make this place** or **Make it again**.

- **Rivers and falls**, **Canals and locks** and **Local water colours** work separately.
  The water colour and clarity are estimates. A missing lock or waterfall may mean
  the map gives no position, or there is too little room for it.
- **Mountain rock and snow**, **Mountain roads**, **Inside tunnels** and **Long bridges**
  use the heights and crossings the map gives. **Detailed joins** fits the ends to
  the ground. A long bridge can have supports in water. These are pictures for the scene.
  Never use the heights, slopes or clearances to plan a lift or drive.
- **Footpaths and cycleways** and **Drives and front paths** add surfaces between
  the road and the buildings. A garden keeps its own path to the door. A path that leaves the square and comes back
  appears in both places. A plain footpath ending squarely at a street stops at the pavement or the edge of the road.
  Street trees leave room for fitted drives. If a separate path cannot be made, look for its surface on the ground.
- **Wear and wet ground** shows traffic and wet patches. On a long, rectangular runway marked as asphalt or concrete,
  the app estimates white edge lines and centre dashes unless the map says the strip is unmarked.
  These lines are for scenery only.
- **Mapped building parts** adds doors and windows to small homes and uses separate outlines such as the nave and tower.
  **Places of worship** adds details to the walls. The app estimates missing shapes,
  styles and doors. Check against a photograph if you need to recognise a particular building.
- **Trees and undergrowth** fills suitable plots and banks. **Month** runs from 1
  for January to 12 for December. It affects leaves, snow and water. **Distant buildings
  and woods** needs the far land.

On the same square, a moved or deleted detail keeps that change when you make the
place again. The new plants move together as one group. For changes to individual
vertices, save a separate copy before making the place again.

<a id="real-place-pieces"></a>
#### Bridges, quays, fences and gardens

A place comes with the things that make it look lived in:

- **Bridges** with a deck, piers and railings, joined to their streets, with room below for what passes under. An ordinary short bridge keeps its piers out of streets, tracks and water. A bridge that needs one there stays open and is named.
  Look for the narrow metal joint across the road. Where there is room, the rails go on past the deck and turn down
  into the verge. Wing walls hold the bank and a drain runs along the foot of the stone slope.
- **Tunnels**: with **Inside tunnels** the street can continue through the hill. The simpler version ends in a dark opening. Where there is no room for that it stays a gap and is
  named.
- **Quay walls** with bollards, rubber fenders and ladders, where the map says quay or where a harbour's water meets paving. A
  narrow jetty stands on piles. Where it meets a quay, the kerb opens to let you walk straight onto the planks.
  An open end of a quay turns back into the bank.
- **Fences, walls and hedges** where the map has them, with a gate where a street or path goes through.
  On an airfield a fence with no material or type marked on the map is usually mesh.
  A retaining wall reaches below the low side of the bank. Paved yards have a little gravel where they meet grass.
- **Gardens** behind houses that stand alone or in a row: lawn, a hedge or a low fence, a path to the door, now and then a shed. The
  map does not know them: **they are a guess**. Switch them off with **Gardens behind the houses** in box **4 Make** before you
  make the place. Harbours and industry get none.

To change one: open the fold **Bridges, quays, fences, gardens** at the bottom of the page, press **Click a piece in the view** and
click it. **Change…** shows what that piece has: a fence's kind, height, age and season, a quay's bollards, a bridge's railing, a garden's
hedge, path and shed. **Remove** takes it away, **Remove all gardens** takes all of them. **Ctrl+Z** brings everything back. A deck
that would hang too low over what passes under it is refused.

<img src="img/real_place_pieces.png" alt="Brick houses in a row with hedges, low fences, slab paths to the doors and a small wooden shed, seen from above the gardens">

**Kinds of fences, walls and hedges.** The list **Kind** (**Edge** for a garden) has three parts:

- **Fences**: boards upright or lying, woven panels, pickets, ranch and split rails, post and wire, sheep mesh, welded mesh, chain
  link, palisade, iron bars on a low wall, bamboo, reed, corrugated sheet, site fence, snow fence and a wooden crash barrier.
- **Walls**: brick in three bonds, dry stone, rubble in mortar, rendered, concrete panels, cast concrete, gabions, blocks, sleepers
  and a **retaining wall**: the ground on its left rises to its top.
- **Hedges**: privet, box, beech, conifer, laurel, hawthorn, a loose flowering one and ivy on wire.

**Age** goes from new (0) to neglected (1): wood turns grey, a post leans, a board is off or was put in new, steel rusts, moss and
weeds grow, a hedge gets thin places and a hole at its foot. **Season** on **Winter** turns beech brown and leaves hawthorn and the
flowering hedge bare. Hedges take the most triangles, so in a big place those far from its middle are drawn plainer.

<a id="real-place-things"></a>
#### Street things and land in detail

Two choices in box **4 Make**, both off until you switch them on. They count at the next **Make this place** or **Make it again**; a
place that stands already stays as it is.

- **Street things** adds lamps, give-way signs and their lines, parked cars and vans, trees, bollards, bins, street cabinets
  and occasional skips. Choose **Few**, **Usual** or **Many**. **Many** adds more cars, trees and bollards.
  Lamps and signs stand where the street needs them.
- **Land in detail** adds wheel tracks and ditches in the fields, fences and hedges round them, orchards in rows, rides and cleared
  spots in the woods, paths and old trees in the parks.

What the map does not say **is a guess**. Click a bin, lamp, car or single tree to move it or press **Delete**.
The app knows what you changed and asks before it makes the place again. Change fences under **Bridges, quays,
fences, gardens**. **What is not there, and what is a guess** counts the objects and lists any car parks or sports
ground lines that the place maker cannot draw yet. The trees stay off a 3D web page because they would fill it.

<img src="img/real_place_street.png" alt="A street of an invented village: cars parked along the kerb, a lamp and a bollard on the pavement, trees between the houses">

**Again, another size or a different spot.** Press **Make it again**. If your edits would go, the page lists them.
Even a colour you put on one face counts, a hedge you made higher or a waterfall you added. Press **Show changes in the view** to see where they are. **Keep mine** leaves
your work in place. **Put it down anyway** replaces it. If you change something else while the app works, the new place
waits for your answer before the old one goes. **Esc** cancels while it waits.

**Ctrl+Z** brings back the old place with your edits. Pick the building or part again after replacing, Undo or Redo.
The map and heights stay in the folder `<project>_place` beside your project. Give that folder to a colleague who wants to
make the place again.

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

Follow a road, railway, ditch or row of trees out of the square. Where the saved map goes on, the line follows it.
The app keeps the route clear and uses building outlines where it has them. Elsewhere, rows of roofs, towers, turbines
and the ships and cranes along a working quay are **guesses**. The woods have individual crowns along their edges
and a roof of leaves inside. In clear air, high ridges show through more clearly than low ground.

For a close view, make the square larger to include the spot. The far land adds at most 150,000 triangles to the project.

<a id="check-street"></a>
#### Check this street, house by house

<img src="img/check-street.jpg" alt="Check this street with two dormers, four windows on each upper level and a map value in amber">

1. After **Make this place**, press **Check this street** in **Real place…**. To compare a picture
   on this PC, start with the picture button beside it instead. Choose a local JPEG or PNG.
   The picture stays beside the drawing for this visit. It never goes onto a wall, into the project or to the AI link.
2. Pick the street with the top arrows or **Page Up** and **Page Down**. The longest list comes first.
   Follow the house names and map numbers. Only separate, editable houses with a known front appear.
3. Press **+** or **−**. The letter beside each row goes forward, **Shift** with it goes back.
   Count street level as one level. **Windows above** repeats on each upper level.
   **Street windows** leaves the door out. Pick the door as you see it from the pavement.
   **Shop** makes display windows. **Gable** shows the long roof slope and can carry dormers.
   **Peak** turns the gable towards you. Levels change the height too. Wall finish and colour apply to the house.
4. **Next** and **Back** or the arrow keys move between houses. Check the amber map values before you say **Yes**.
   **Reset** starts this house again. **Skip house** drops its changes and moves on.
5. Press **Apply street** or **Enter**. Review any remaining questions, then apply again if asked.
   **Ctrl+Z** takes the street back together. **Esc** drops the open check. See **Review > Changes** for the list.
   Making the place again keeps the edits and fits the ground around the doors again.

**AI suggestions** are optional. Link your app under **Settings > General > AI apps** and choose
**Text and pictures** with the necessary permission. Press **AI suggestions**, then **Yes** for this street.
Paste the copied request into that app. Give it your observations in house order. The app can only use evidence
it has separately. Anything you give it there can go to its provider. No street pictures are fetched here.
Check **sure** and **unsure** answers on each house. A blank label means there was no answer or you changed it.
**Stop AI** clears its suggestions. Your hand corrections stay. Hand entry works without a link or picture.

<a id="world-ai"></a>
#### Improve the place with an AI app

After **Make the place**, open **Improve with AI…** in **Real place…**. To try the cards without sharing
anything, press **Try one house**.

1. Press **Write a wish** and say what should change, for example “Give the sheds along the canal blue walls”.
   Or leave **Make it look real**.
2. Check the project's AI level. **No AI** blocks copying for AI and the link. **Text only** allows
   the wish, map centre, names, positions, sizes, current looks and your preferences.
   **Text and pictures** adds seven small solid views to the folder. Leave **Hide my model** on
   to keep your machine out of pictures. A linked app can still read project text such as part names.
   Your AI app may forward what it gets to its provider.
3. Choose how to ask.

   - **By hand.** Press **Copy for your AI…**, choose a folder and give the contents of the new
     **Fresing-…** folder to your AI. Include **wish.txt**, **place.json** and any pictures together.
     Copy just the JSON answer and press **Paste answer**. Keep the request id in the answer.
   - **With a link.** Connect your AI app under **Settings > General > AI apps**.
     Press **Copy wish for linked app** and paste it into that app. Ask there. Its proposals come back here.
     Leave **Stops when in doubt** off to check every change. With it on, a sure wall or roof finish
     can go straight onto a house.
   - **From a file.** Press **Open .frworld…** and choose a list for this place. Opening a list
     works offline. A file and a pasted answer always wait for your decision.

4. Use the arrows to read the cards. **Before and after** shows the first marked spot twice from the same
   position. Click again to close. The cost counts changes, including houses affected by an area.
   **Waits** means the app can keep the choice but cannot show it exactly yet.
   **More like this** gives your next request an example without accepting it. **Never here** skips cards
   on those pieces and keeps them out of later proposals until you clear your preferences, remake the place
   or reopen the project.
5. **Accept** or **Skip** one card, **Accept this street** for the waiting changes along one street,
   or use **Accept all** or **Skip all** for this request. A **Map value** always needs a separate yes.
   The same cards stand in **Review > Changes > Proposed**, linked to the numbers in the view.
6. **Look again…** makes a fresh folder with the accepted changes. If the answer adds nothing, stop.
   **Take back this run** removes one request's accepted changes together.

When you use **Make it again** on the same square, a house keeps the wall finish you accepted.
A finish you put on the house yourself takes priority. **Take back this run** leaves your own
changes in place and restores the previous finish on the other houses.

Heights, storeys and roofs need two pictures that show the piece from different spots. The app checks its
own views for this request. It leaves out trees it cannot identify in the picture. A text list alone
cannot establish what a picture shows. If the request is stale, use **Look again…** and ask with the new files.

Save the project to keep the choices. Keep its map folder too. If you have changed the place by hand,
read the list at **Make the place** first. Cancel to keep everything as it is. Making it again can
replace work such as paint on a single face. A change that no longer fits the map is set aside.

<a id="world-plot"></a>
#### Change a house plot, tree or ground by hand

1. Under **Real place… > Improve with AI… > Proposals**, press **Change by hand…**.
   This works with **No AI**. Pick **Change** first, then search **Piece** by name or position
   in metres east and north from the centre of the map.
2. Choose a value and confirm. **Move house** measures metres from the original map position.
   Positive moves back from the street, negative moves forwards. Use zero to return to the map position.
   Moving a house uses the month and details of the last Make. Any new settings wait for the next Make.
3. Check the result in the view. **Ctrl+Z** undoes a hand change. Your choices take priority when
   you accept later proposals. Keep the map folder to use them again at **Make the place**.

A rectangular building with a clear street front can have a drive on the right, a path to the
front door, a terrace, lawn and shed behind it, and one rear extension or garage.
Left and right are as you face the house from the street. Choose **Fence or hedge** for one side.
These choices replace the guessed garden. When you make the place again, the app keeps new street
trees and grass off your paths and drives. It estimates space from the house and nearby features.
It cannot tell you where a legal property line runs.

**Parked cars** counts cars in front of this building. Zero removes the ones you added.
Street parking stays separate. Each car costs one change, clearing costs one.
Each other choice costs one change. A choice that needs more room tells you what is in the way.

For a single tree choose **Tree kind**, **Tree height** or **Remove tree**. **Area material**
changes the ground of one named area. Roads and building pads keep their own surfaces.
You can ask the AI for these changes too. It must see the tree by name before proposing a change.
Use **Take back this run** to undo all accepted proposals from the request together.

<a id="real-place-credits"></a>
#### Whose map it is: the line in your pictures

The map and the heights are free to use, also for sales pictures, but whoever shows them must name their makers. The app
does that by itself: a small line at the top left of **every picture, video and PDF page** of a project with a real place, and
a line with links at the bottom of a **3D page**. Open **Credits** to see the full lines. When space is tight, the picture uses shorter labels
and keeps every source name. The credits go away when you take the place out.
