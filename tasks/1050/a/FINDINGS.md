# What went wrong before the fixes

## Lost or doubled paths

The following controls use a square 120 m wide, one ground point per metre. The origin is at the centre. Make with the starting settings, then tick Footpaths and cycleways.

* A footpath from (−80, 0) to (80, 0) returning through (80, 20) to (−80, 20) stops Make with “duplicate way id way/1”. Both clipped lengths claim the same name.
* A residential street east to west with sidewalks on both sides meets a primary road at their shared middle node. Make stops with “duplicate way id way/1/sidewalk:left”. Each side road keeps the same map source.
* A north to south railway crossing a sandy path loses its gravel at the crossing. The gravel share at (0, 0) drops from 100% to zero. The path pass puts back grass where the gravel was.

## The airport and the goods yard

The airport's [roadside](airport-1-all-eye.jpg) has a garden board fence and grass over the outer edge of the gravel. Even with all details the three paved areas lack runway or taxi markings. No connecting taxiway is in this map.

The [yard](rail-1-defaults-drone.jpg) has eight tracks on the map. Real place makes gravel for all eight on top of a gravel polygon. The result is a single patch. The message says “Not made: 8 the rails themselves (their gravel bed is drawn)”. The warehouse centred on the crossing road at (0, 92) is an input clash, useful as a control for the checker. It reports one building in a street there.


* A 94 m footbridge referred to the long span pass returned a reason. The receiver tried to read a different field and lost the whole Make. A second path on the same square also needs its own ground restored.
* At a 10 × 9 m home centred at (1, 16), the path met the opening but the garden still put its door 1.5 m to the side. The centre of the adjacent drive at (4.55, 8.02) had full grass density. The plan had reserved only its worn marks.
* At a 7.5 m road with 1.5 m gravel shoulders the last quarter metre blends with a grass-bearing vertex. Test both vertices of that last metre. Keep the verge past it.
* The [polder](polder-1-defaults-drone.jpg) now carries the tagged bridge. The snow mountains in its [eye view](polder-1-defaults-eye.jpg) come from the invented horizon used in the test. The square end of the broad river still shows where the supplied river ends.

## The crossing that was reported missing

The [river](bridge-1-all-drone.jpg) has a 250 m truss in both runs. Make still said “1 bridge left open” because the simpler deck could not cross it. The summary counted zero. The control builds the same span once without the detailed bridge and once with it. Only the first should warn. A namesake and a second half still missing must keep their warnings.

## Green across both lanes

In the [eye view](bridge-1-defaults-eye.jpg), at the near joint a green band crosses two lanes. The road edge is 8 cm below the level ground. Each surface hid only its own ground, leaving the last cell at the joint. The [repeat](after-bridge-1-defaults-eye.jpg) shows a dark joint and two small green flecks at the ends. The through band is gone. Check only a straight meeting of complete surfaces at grade. Keep the bed below and the side banks.

## At the foot of a path

A footway from (0, −90) ending at (0, 0) in the centre of an east–west residential street has 32 mesh vertices in the carriageway. Its last 4.55 m duplicate existing paving or run into the lanes. Reversing the map line gives the same result. A named crossing and a path continuing beyond the road need to keep their route.

## The last tree pass

In the [suburb with all details](suburb-1-all-drone.jpg), a tree stands on the orange approach to a white house, just right of centre. The drive mask is already passed to the grass and undergrowth. The later street trees do not see it. There are also short dark lines under some front aprons.

## The road without a kerb

The [wood with all details](wood-1-all-drone.jpg) exposed a second version of the footway fault. Both reviewers could trace the light strip into the near lane. The test road is 5.5 m wide, with its centre at y = −17. The mesh begins at −17.00 instead of −14.25. The first pavement repair only handled streets with a raised kerb.
