# Seconds per ready vehicle in Assets

One pass per checkout on shared Linux with four CPUs available, Blender 5.2.3 through bpy and one OpenBLAS thread.
Each started with empty picture and shape folders. I called `vehicle_pictures.make` in the order of `ops_truck_page.all_ready()`,
one at a time. This includes starting the helper, reusing shapes within the pass and writing PNGs.
The saved vehicle “Our swoosh” in the UI test is an extra row. It already has a preview.
These are elapsed seconds under varying load, so the columns show the cost of waiting for the whole list.
They do not measure a speed change between branches or the time to see the first screen in Blender.

| Picture | main · f1f272b2c | 1036a · a27cfc8db | 1036b · 6f8a76f4f |
| --- | ---: | ---: | ---: |
| **Ready pictures** | 28 | 34 | 40 |
| **Total seconds** | 609.710 | 849.986 | 866.962 |
| **Mean seconds** | 21.775 | 25.000 | 21.674 |
| **Longest seconds** | 79.767 | 146.630 | 61.800 |
| Moving house, long distance | 23.259 | 37.626 | 56.264 |
| Heavy haulage tractor, 6 x 4 | 21.391 | 36.600 | 33.752 |
| Parcels in town | 16.518 | 22.538 | 56.629 |
| Road works, flat bed | 0.747 | 1.090 | 1.260 |
| Builder's merchant, with a crane | 20.493 | 32.290 | 48.147 |
| Long-distance tractor | 62.895 | 28.531 | 22.443 |
| Sand and gravel, 8 x 4 tipper | 31.496 | 28.706 | 26.120 |
| Building site, flat bed with a crane | 2.513 | 2.154 | 2.506 |
| Port tractor, electric | 25.810 | 34.653 | 45.816 |
| Supermarket tractor, electric | 0.061 | 0.068 | 0.035 |
| Veteran tipper | 52.532 | 47.507 | 21.694 |
| Showman's box, old bonnet | 1.741 | 1.682 | 1.341 |
| Curtain sides, long distance | 2.438 | 2.355 | 2.411 |
| Cold transport | 2.179 | 4.240 | 2.241 |
| Parcels, overnight | 1.926 | 2.893 | 1.758 |
| Container from the port | 2.563 | 2.759 | 1.625 |
| Supermarket delivery | 2.042 | 1.980 | 1.268 |
| Fuel for the filling stations | 1.419 | 2.584 | 1.080 |
| Steel on a flat bed | 1.240 | 4.187 | 1.276 |
| Cement in a silo | 2.010 | 5.788 | 1.742 |
| Sand and gravel, tipping trailer | 3.791 | 3.697 | 1.404 |
| Machine on a low loader | 2.382 | 4.664 | 1.614 |
| Container train, 90 ft and 60 ft | 79.767 | 146.630 | 56.695 |
| Regional train, two coupled | 41.515 | 49.011 | 26.000 |
| Double deck intercity | 72.621 | 53.265 | 33.569 |
| Intercity behind a locomotive | 57.563 | 29.755 | 21.573 |
| Night train | 11.387 | 9.769 | 6.594 |
| High speed train | 65.411 | 100.636 | 26.683 |
| Container shuttle from the port | – | 47.728 | – |
| Tank train | – | 2.151 | – |
| Ore train with two locomotives | – | 20.235 | – |
| Mixed goods train | – | 36.344 | – |
| Steel train | – | 14.401 | – |
| Work train with ballast | – | 31.472 | – |
| City bus, electric | – | – | 61.800 |
| City bus with three doors | – | – | 44.240 |
| Double-deck city bus | – | – | 54.551 |
| Regional line | – | – | 1.409 |
| Airport shuttle | – | – | 0.745 |
| Holiday coach | – | – | 49.356 |
| Long coach with a ski box | – | – | 38.299 |
| Double-deck express coach | – | – | 33.599 |
| Crew bus for a building site | – | – | 41.908 |
| School bus | – | – | 17.699 |
| Restored city bus | – | – | 18.203 |
| Camper made of an old coach | – | – | 1.610 |
