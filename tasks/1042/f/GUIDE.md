# Looking at the first two carriers

[Open the comparison pictures](../../1042_page/f/README.md). Each pair uses one camera. The two drawings are available to the vehicle builder. The carrier picker comes later.

For an existing build script, select the container machine with `V.new("straddle_container", over="two", load="box20", lift=1.6, quality="full")` or the steelworks machine with `V.new("pot_carrier", tonnes="80", load="pot", quality="full")`. Leave out `quality` to keep distance-based detail.

For inspection in parts, move `access` for the driver's door and `service` for the engine cover. On the container machine `switch0`, `switch1` and `switch2` open the electrical bays. Zero is shut, one is fully open. The cab glass follows its door. Set the carrier's working position with its normal choices so both ends of each cylinder follow the pins. Moving a single joint by hand does not operate the other joints.

The [carrier](../../0889/CARRIER-API.md) and [straddle](../../0889/STRADDLE-API.md) notes describe the earlier choices. The two examples here show the review builds. They are for visualisation. Use the actual machine's ratings and instructions for lifting.
