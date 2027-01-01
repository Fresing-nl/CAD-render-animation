# 1019a · Connections at the truck frame

The body and crane makers keep their drawings. The frame supplies the fixed half of each union. Use one connection per pipe or wire and leave a loop between anything that moves and the fixed half. No changes to saved choices. The first handover is the joint at the subframe.

## What the body makers should provide

- **1037d** · Fire pump and ladder pack need oil pressure and return where driven hydraulically, a 24 V feed and an earth. Identify the inlet shaft separately for a mechanical pump. Keep the water and foam lines on the body.
- **1037e** · Give the tail lift, tipping valve, hook lift, recovery gear, compactor and loader crane their oil feed and return or an electric supply for a self-contained power pack. Identify which. A fridge, side lights and work lamps need 24 V and earth. For a moving platform give the pivot and both limits.
- For each, report the module id, part name, moving node, centre of the socket face (metres), outward unit vector, outside diameter and clear space for the first bend. Use the body's own coordinates before placement. Keep room at the forward end of the left subframe rail for a union block. Report exceptions here or in the body report. No need to import the frame or draw a second feed down the chassis.
- **1017d** · Reuse the routes and fittings from 1019a when adding fine detail. Clip to the rail web with a stand-off. A hole through a crossmember needs an actual opening or a bulkhead union.

## Interface on task/1019a-lines-two-ends

In core/vehicles/lines.py a Port has name, part, node, kind, at, direction and diameter. A Line names its start and end ports and has kind, diameter, minimum bend radius and points. Use metres, x forward, y left, z up. The direction points out of the fitting at both ends. The last leg runs against that direction. Use body for a fixed attachment. Moving names include the piece prefix, e.g. axle2.beam. The truck layout supplies the actual module placements. Never infer a connection from the nearest shape or a shared colour.
