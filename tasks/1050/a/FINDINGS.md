# What went wrong before the fixes

## Lost or doubled paths

The following controls use a square 120 m wide, one ground point per metre. The origin is at the centre. Make with the starting settings, then tick Footpaths and cycleways.

* A footpath from (−80, 0) to (80, 0) returning through (80, 20) to (−80, 20) stops Make with “duplicate way id way/1”. Both clipped lengths claim the same name.
* A residential street east to west with sidewalks on both sides meets a primary road at their shared middle node. Make stops with “duplicate way id way/1/sidewalk:left”. Each side road keeps the same map source.
* A north to south railway crossing a sandy path loses its gravel at the crossing. The gravel share at (0, 0) drops from 100% to zero. The path pass puts back grass where the gravel was.

## The airport and the goods yard

The airport's [roadside](airport-1-all-eye.jpg) has a garden board fence and grass over the outer edge of the gravel. Even with all details the three paved areas lack runway or taxi markings. No connecting taxiway is in this map.

The [yard](rail-1-defaults-drone.jpg) has eight tracks on the map. Real place makes gravel for all eight on top of a gravel polygon. The result is a single patch. The message says “Not made: 8 the rails themselves (their gravel bed is drawn)”. The warehouse centred on the crossing road at (0, 92) is a deliberate input clash for the checker. It reports one building in a street there.
