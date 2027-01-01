# PRORAIL – the Netherlands' railways at their true places (task 0906c)

For 0906b (the tick in the app), 0904f (masts, signals, platforms drawn), 0905 (trains). Read `REAL-RAILS.md` first: what comes out is
the same `Rails`; this file says only what is different where ProRail's own data was read.

## In one example

```python
kept = place_store.load(folder)                  # fetched by blender/place_fetch.py with rail_nl among what was asked
place = kept.make(rails=True)                    # ProRail's tracks where ``kept.prorail`` holds them, else the map's
r = place.rails
r.given                                          # {track id: its metres as ProRail has them}; {} = the map's railway
r.notes                                          # "26 tracks lie where ProRail has them: 0.01 m off on average, 0.10 m at most." …
```

## The way of the data

| Step | Where |
| --- | --- |
| the source, its credit, when it is wanted (`rails=True`, in the Netherlands) | `place_store.RAIL_NL`, `wants(sq, pol, rails=True)` |
| the question: the square's corners in whole metres RD, 18 lists, page by page | `place_prorail.question` / `page`; `blender/place_fetch._rail_nl` (the only network code) |
| kept beside the project, one packed file per list | `Kept.prorail` |
| lists → tracks, turnouts, masts … in the place's metres | `place_prorail.read` → `Railway` |
| laid over the map: what a track is for, bridges and tunnels come from the map, and every line ProRail does not own | `place_prorail.with_map` → lines, points, `Known`, notes |
| tracks exactly as given: straights, arcs, transitions as rows | `real_rails_given` (`Given`, `Row`, `corners`), `real_rails.make(…, given=Known)` |
| heights and cant as given | `real_rail_heights._Work.change`, `real_rails._given_cants` |

Three lists must come (tracks, heights, turnouts); without one the map's railway is drawn and a note says so. Each other list may
fail by itself: `about["without"]`.

## Good to know

- **The turnout's place** is list 14 of "Spoorgeometrie" (`PVS_Mathematisch_punt`): the mathematical point and 1 : n. The lists 28 / 29
  give points up to 20 m beside it.
- **Heights** are metres NAP of the rails; taken as the **lower** rail's (assumed: no text of ProRail's says it). `Place.zero` is taken off.
- **Slopes:** a real yard is steeper than `rail_types.USES` allows. A track with given heights keeps its own slope, up to 60 per mille
  (`GIVEN_SLOPE`), and follows no neighbour.
- **Turnouts are the app's own rows** (1 : 9, 1 : 12, 1 : 15 …): the point and the number are true, the branch between is ours for some
  30 m and then runs on ProRail's line.
- **`Rails.beside`** has with ProRail: `mast` (a point), `mast_beam`, `mast_arm`, `mast_stay`, `signal_gantry` (lines), `signal`, `platform`,
  `platform_roof` (areas), `platform_edge`, `crossing_floor`. An area's `rings`: the largest first; a ring inside is an opening
  (stairs, lift). **No heights of masts, beams or platforms are in the lists**: the sizes are 0904f's guess.
- **Not used:** the sleepers' list has no licence text. The rail's profile, the sleepers and the ballast stay the country's usual ones,
  and `facts` says "guess".
- **Trams, metros and works' sidings** are not ProRail's: the map's. A rest of a map's line between two of ProRail's tracks, shorter than
  120 m, joins nothing and is not drawn.
- **What the tracks say goes above the turnout list**: the side by how the two ways bend, the kind and place by where the branch's own line runs
  (`_Together.side`, `real_rails._as_it_leaves`; a real list and its tracks agree within 3 cm).
- **A row that contradicts itself** (its length and bends do not lead from one measured end to the other, `_agrees`) is left out and counted in
  `notes`; the map closes the hole.
- **Two given tracks more than 2.5 m apart in height** where they cross are no crossing (`real_rails.OVER`), also without a bridge in the map.
- **At the square's edge** a branch whose turnout lies outside, or does not fit before the edge, is not drawn; `notes` says how many metres.
- **Credit** "Railways: ProRail, CC BY 4.0" in `Kept.credit_lines` and `Place`'s credit only when its data was used.

## For 0906b

`rails=True` in the question asks ProRail too; the words for the yes are the source's `about` in `place_store.SOURCES`. The page needs nothing
else. A place kept before has no ProRail lists: "Get it again".

## The invented railway

`tools/make_test_prorail.py` writes `tests/data/place/prorail_nl.json` and `prorail_nl_map.json` (double track in a bend with cant and a slope,
crossover, siding, slip, crossing, bridge, masts; in the middle of the IJsselmeer). `made()` gives answers, map and truth.
