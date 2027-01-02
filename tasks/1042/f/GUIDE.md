# Looking at the first two carriers

[Open the comparison pictures](../../1042_page/f/README.md). Each pair uses one camera. The two drawings are available to the vehicle builder. The carrier picker comes later.

For an existing build script, select the container machine with `V.new("straddle_container", over="two", load="box20", lift=1.6, quality="full")` or the steelworks machine with `V.new("pot_carrier", tonnes="80", load="pot", quality="full")`. Leave out `quality` to keep distance-based detail.

For inspection in parts, move `access` for the driver's door and `service` for the engine cover. On the container machine `switch0`, `switch1` and `switch2` open the electrical bays. Zero is shut, one is fully open. The cab glass follows its door. Set the carrier's working position with its normal choices so both ends of each cylinder follow the pins. Moving a single joint by hand does not operate the other joints.

On the portal, use the normal hoist control after setting up the moves. The six red supply links fold automatically. The vertical ropes shorten while the turns around the lower wheels stay with the spreader. See the [front and side views](../../1042_page/f/drawings/port.jpg) for the spacing of the wheel sets.

On the steelworks machine the large cylinders lift the arms. The separate circular unit on each arm end turns the pot around its trunnions. Follow the black line to the grey housing behind the orange ring in the [close view](../../1042_page/f/full/pot-drive.jpg). The grey centre turns with the pot. The [side and front views](../../1042_page/f/drawings/pot.jpg) omit the load so you can see the empty frame.

The [carrier](../../0889/CARRIER-API.md) and [straddle](../../0889/STRADDLE-API.md) notes describe the earlier choices. The two examples here show the review builds. They are for visualisation. Use the actual machine's ratings and instructions for lifting.
