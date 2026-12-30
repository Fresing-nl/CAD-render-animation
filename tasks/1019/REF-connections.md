# 1019p – Under the truck

## The electric drive stops halfway

**Worked out, Close-up.** Put the frame motor behind the battery truck's power unit. Both are placed at the same joint, without tilt. Follow the orange pair to x = 0, y = 285 mm. On the power side the heights are 160 and 125 mm. On the motor side they are 275 and 240 mm. Each corresponding pair misses by **115 mm**. Even the nearest mismatched pair misses by 80 mm. The cable radius is only 13.5 mm. There is no jumper. On the fuel cell truck the same misses are **205 and 205 mm** (70 and 35 to 275 and 240). No polarity markings establish which is positive.

**Opened** [placement, lines 214–221](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/truck_drive.py#L214-L221) · [motor 86–89, power unit 164–166, fuel cell 214](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/electric.py#L86-L89).

The axle version has a second fault. Selecting `electric_axle` keeps the 235 mm radius fan but **drops both radiators and their hoses**. The axle motor return at line 219 skips the cooler at 234–237. Compare [engine choices 22–24](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/engines.py#L22-L24) and [fan 131–139](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/electric.py#L131-L139). The power unit still needs heat rejection.

## Reading key

Opened in detached checkout M = main `497ed1621`, with A = 0896a `7e86ea74f` and B = 0896b `45445612d` read separately. No merge or test run. Dimensions below in mm. Forward +x, left +y, up +z. File names relative to `fresing_render/core/vehicles/`. [Drive notes](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/tasks/0896/DRIVE-API.md) · [Axle notes](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/tasks/0896/AXLE-API.md).
