# 1023e – Ship findings before and after

On the [ship branch](https://github.com/Fresing-nl/CAD-render-animation/tree/task/1023e-ships-mended), 484 raw warnings fell to 172 across 20 Close-up drawings. Of these, 465 before and 170 after were visible by the checker's 3 m test. Repeated parts count separately. The remaining warnings are not 172 confirmed faults.

The [1023b method](FOUND-all.md) on main 224de922d with 1023a merged in, then with the repairs. Use the same full specs, repeated units included, one pose each, detailed inspection without allowances. Each cell gives visible / total before → after.

| Kind | Default | 10231 | 10232 | 10233 |
| --- | --- | --- | --- | --- |
| Heavy | 0 → 0 | 0 → 0 | 39/40 → 24/25 | 0 → 0 |
| Cargo | 111/111 → 34/34 | 57/58 → 32/33 | 22/22 → 22/22 | 22/22 → 22/22 |
| Carrier | 25/25 → 6/6 | 19/19 → 7/7 | 0 → 0 | 0 → 0 |
| Offshore | 7/7 → 1/1 | 76/76 → 22/22 | 10/12 → 0 | 7/8 → 0 |
| Platform | 10/12 → 0 | 20/24 → 0 | 20/24 → 0 | 20/24 → 0 |

## What the repeat found

- The platform and installer shared the cab clash and four missed wire seats per crane. A level boom also showed a gap at the small block's falls. The service crane had six free hose ends. Its remaining flag is the jib at the boom joint.
- The hopper’s 54 cleared flags include the frame, pump and hoist connections, 16 girder pipe ends, ten deck pipe ends and three jet line ends. The 22 others are wall pipes, drains, lifeboat sprays and platform rails.
- The four bulk cranes accounted for 24 wire ends. Of 12 open deck pipe ends, eight came from the foredeck in cargo_gear.py. The tanker had the same eight in addition to the 16 on its tank deck. The remaining cargo warnings include rail ends, wall pipes, sprays, ladders, doors, deck-edge cables and crane joints.
- The default carrier lost both beam crossings, eight wire-end flags, two lamp clashes, six deck pipe flags and the unsupported whistle. The second carrier also had three free pipe ends under the car deck ceiling. The remaining flags are sprays, drains and a small wall lead at the bridge deck edge.
- Heavy 10232 had eight exposed doors, two tray cable crossings, four deck pipe ends and the bell. Other warnings include small wall leads at deck edges, pipes, sprays and crane joints. The wall leads are separate from the 100 mm cable through the beams.

## Overlapping work

0890c at 530c8c4d4 uses offshore_crane and 0890e1 at 3fb97871a uses leg_crane and knuckle_crane in place of the earlier defaults. Their new cranes stay with those tasks. The original selectable makers still needed the repairs. 0890f at 869d90880 added ramp flaps but retained the wire paths. The ramp and pipe makers expressly use fixed wires for stills and no spanning wires for films. A manually posed joint does not re-reeve a fixed drawing.
