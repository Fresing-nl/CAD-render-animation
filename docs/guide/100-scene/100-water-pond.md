<a id="water-pond"></a>
### Water on the ground: ponds (dig one), rivers and lakes

<img src="img/maker_water.png" alt="Step 7 Water: the buttons Pond, River and Lake, the line about the sea, the list with a pond, a river and a lake, the picked lake's level and Remove, and the message row">

In **Fresing > Surroundings maker… > Outdoor**, make ground in **1 Ground area** first. Then open **7 Water**
to add water on the land.

<img src="img/maker_water_view.jpg" alt="A rendered view of the test ground with a round lake, a pond with straight banks and a river behind the test crane">

**A pond**, with banks dug into the ground:

1. Click **Pond**.
2. Click its outline in the view, corner by corner (at least 3).
3. Click the first point again, or press **Enter**. The pond appears, picked.

While drawing, press **Backspace** to take the last point back. **Esc** or a right click drops the points, and a
second one ends the tool. To undo a pond you drew, press **Ctrl+Z**. This works for a river or lake too.

<a id="water-river"></a>
#### Drawing a river

1. Click **River**.
2. Click along its way, **downstream** (the first click is the top).
3. Press **Enter**.

The river's water follows the ground and never runs uphill. Where its path crosses a hill the channel cuts through, and
the message row says where and how much. Draw it round the hill to keep it shallow. A river that ends in a lake or pond
ends at that water's level.

<a id="water-lake"></a>
#### Filling a lake

Click **Lake** and then one spot in a hollow of the ground. It fills three quarters of the way up to where it would run
over. A hill top or flat ground is refused in words: make a hollow first (**2 Shape**, **Lower**), or draw a pond.

**Changing water.** Click a name in the list. Its **Level** shows, for a pond also **Depth**, for a river **Width** and
**Depth**. A pond or lake also has the button with two arrows beside its level: click it, then press on the ground at the
water's edge and drag – the water follows the ground's height. **More** adds the banks' slope (**Bank**), a pond's
**Berm** and **Dig the ground** (off: only the ground's own hollows inside the outline fill). **Remove** (at a river: **Remove
the river**) takes the picked water away. The row at the bottom of the step shows the last refusal or warning, else "No problems".

<a id="water-falls"></a>
#### Falling water: a waterfall, a weir or a rapid

<img src="img/maker_falls_look.jpg" alt="A rendered stream falling 2 m over a ledge of dark, wet rock, white water between the stones and foam drifting off below">

Where a river drops, the app can let the water fall. It never does so by itself: you choose.

1. Click the river in the list of step **7 Water**. Its box says how many drops it has, with a row for each.
2. Click a drop's row, or the **blue mark** over it in the view. The picked one is orange.
3. Click **Nothing**, **Rapid**, **Waterfall** or **Weir**. It stands there after a few seconds.

No drop where you want one? [Make one](#water-drop).

<img src="img/maker_falls.png" alt="Step 7 Water with a river picked: Make a drop with its height, the two drops, Nothing, Rapid, Waterfall and Weir, the rows Water and Detail, and Remove the river">

- **Rapid** – white water between stones, for a low drop or a slope.
- **Waterfall** – over a ledge of rock, with foam and mist at the foot. Below 0.8 m it is drawn as a rapid.
- **Weir** – a concrete wall across the river, with the water running over it.
- **Water** – how much comes down: **Little**, **Normal**, **Much** or **Flood**.
- **Detail** – **Detailed** for a fall near the camera; **Simple** renders quicker, for one far off.

**More** adds **Stones**, **Mist**, a weir's **Gate** (none, shut, half or open) and **Shuffle**, which lays the rocks another way.
Every click is one step for **Ctrl+Z**.

<img src="img/maker_falls_view.png" alt="The river in the view from above with two marks over it: a blue one at the waterfall, an orange one with the height 1.00 m at the picked weir">

The water moves as soon as you press **Space**, and you can jump to any frame: there is nothing to calculate first. In the view you
see fewer drops than in the picture. **Motion blur** in the render settings turns the drops into streaks, as on a photo.

The fall follows its river. Drag the river's level or shape the ground, and the fall is made again. When nothing drops there any
more it goes, and comes back with the drop. On a long, gentle slope you always get white water, whatever you pick, and **More**
says so. From about 10 m high it looks right only from some distance. Plants may stand on its rocks: **Erase** them there.

On the [3D web page](#web3d-around) (tick **Ground**) the fall stands still, without its drops and mist.

<a id="water-drop"></a>
#### Make a drop in a river

1. Draw a river, or click one in the list.
2. Type the **Height** beside **Make a drop** (0.3 to 10 m).
3. Click **Make a drop**, then click on the river where it has to fall. Click again for another drop; **Esc** ends the tool.
4. Pick what stands there: a waterfall, a weir or a rapid.

The app levels the water above the drop and digs the river deeper below it, until the river has come down that far by itself.
On flat ground that makes a long, deep channel: a drop fits best where the ground falls too. Close to the river's start or end
a drop is refused in words. A river that ends in a lake cannot go deeper than the lake, so its water rises instead. It can then
cover part of a drop higher up; the message row says how much is left.

In a [real place](#real-place) this works on streams and narrow rivers. A wide river from the map is drawn as a lake with one
level all over, so it takes no drop. **Making the place again removes its waterfalls**, weirs and rapids.

<a id="water-shore"></a>
#### The wet edge, and the sea

The ground just above the water is wet: a narrow, darker and glossier strip. With a sea background (**Open sea**, deck or
quay) the strip runs up the beach as far as the waves wash. The sea is not set here: the row reads **Sea: yes** or **Sea: none**. The **Background & surroundings** button beside it opens **5 Scene & Render** > **Background & surroundings**. A change of the sea or of the wind shows on the water at
the next change of the ground or of the water. Water on the ground does not move with the machine and is not part of the
Travel check or the clash check. On the [3D web page](#web3d-around) it goes along with the tick **Ground**.
