# 1043b · Hand-off

Keep the [road](../../1035/b-API.md) and [footway](../../1035/c-API.md) contracts, horizontal metres and Z up. No project fields or controls.

* Pass an optional vector height sampler as `ground=` to ways_small.build for the shoulder toes. The line remains the fitted walking height. A path owns the worn top and both shoulders as one editable mesh. Station events stay with that path. Changes by id override tags and guesses. Use the existing near limits of 500 m and 1,200 m² per piece.
* Give surface forest, sand, gravel, chalk, clay, wood, cobblestone or grass. For a farm track use highway=track, for stone steps highway=steps and material=stone. Use wet, puddle or root events for known locations. The map can still specify edges and cross fall.
* Road fit takes country and construction year or start_date. Keep named groups, station windows, barriers, wall, gullies and bay types. Surface wear and verge detail follow the same stable parts. Normal for whole places, near for the camera, far for the horizon.
* Examples are scenery guesses. Road design, routing, flood simulation and inference of soil from geology are outside the generator.
