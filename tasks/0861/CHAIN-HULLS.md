# CHAIN-HULLS – what the soil gets from a made track or chain

Task 0868b, for **0861b**. The chains of 4 Motion > Tracks and belts that the app makes (`FRTrack.make.on`,
`blender/chain_make.is_made(item)`) are one drawn object of thousands of teeth. The soil gets one simple body instead.

```python
from fresing_render.blender import chain_make, tracks
from fresing_render.core import soil

for item in tracks.items(scene):
    if chain_make.is_made(item) and item.enabled:
        v, t = chain_make.hull_of(scene, item)                    # out to the tooth tips / grousers
        tool = soil.Tool(v, t, press=item.make.what == "TRACK", name=item.name)
        M    = chain_make.place_now(item)                         # 4 x 4, world; take its scale out:
        M[:3, :3] /= np.linalg.norm(M[:3, :3], axis=0)            # hull_of has the scale worked in
```

- **The body:** the loop's outside, as wide as the chain, closed and convex, about 100 triangles, metres, in the chain's
  own axes (x and y in the plane of the loop, z along the wheels' axes).
- **`teeth=False`** ends at the shoes' plates: for a track whose grousers should leave their own marks.
- **`press`:** True for a track (it packs what is under it), False for a digging chain (it cuts).
- **A boom that gets longer changes the body, not only its place.** `hull_of` gives it for the slide joint's value now. A
  `soil.Tool` has one fixed shape: for such a boom make the body at its longest reach, or a few tools for a few lengths and
  hand `None` for those that are away.
- **Where it stands per frame:** `place_now(item)` after `scene.frame_set(f)`; it follows the boom's tilt.
- **How fast it runs:** `item.make.speed` is what the panel shows; what an animation really does is
  `chain_make.travel_now(scene, item)` (metres of chain gone round, with its sign).
- The app's test: `tests/test_chain_make.py::test_the_hull_for_the_soil_is_a_tool_it_takes`.
