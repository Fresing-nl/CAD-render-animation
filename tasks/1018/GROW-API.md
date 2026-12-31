# 1018i · What houses grow

## Design and hand-over to 1018c

The builder owns `core/building_grow.py`, the automatically found families in
`core/building_grow_rules/`, the line sheet, the examples and this note.
The independent tester owns `tests/test_building_grow_break.py` in a separate worktree.
Use the public interface below and check the geometry independently on 20,000
random cases across all kinds in both Dutch thirties and Italian old town.

```python
from fresing_render.core import building_gen as G, building_grow as H
b = G.make("row", 217, "nl_thirties")
house = H.grow(b, country="NL", until=2026, neighbours=[], streets=[])
for item in H.items(house):
    print(item["id"], item["year"], item["outline"])
assert not H.check(house)
house = H.change(house, "rear_extension", {"year": 1985, "storeys": 1})
house = G.change(house, "plot/fence", "none")
house = H.change(house, "aerial", None)
house = G.again(house)
assert house.plot["fence"] == "none"
assert "aerial" not in {i["id"] for i in H.items(house)}
```

- A new 1018a Building each time. Use `B.to_data` and `B.from_data` as usual.
  On a grown house, `G.again` and `H.again` do the same thing.
  Pass local XY polygons for roads and neighbours
  (the latter can also have heights as in 1018a). Give the actual footprints wherever known.
- Draw the resulting parts, rows, roof dormers and chimneys as usual. Items in
  `H.items(house)` are in year order. Each has a stable `id` (the rule name),
  `year`, `family`, local `outline` in metres, `z0` and `z1` above building zero,
  `wall` (main edge, −1 for free roof positions) and `detail` for the drawing.
  `part` names an added 1018a volume if present. Draw its fabric just once.
  A `slot` identifies an opening the piece belongs to. Detail pieces use real
  footprints, including those too shallow to be habitable 1018a parts.
- Pass `fixed={id: options}` to grow, or use change. None removes, an empty
  dictionary requests a piece. Keep the house returned even when a wish does
  not fit. Its `left_out` says why, and the wish survives Again.

## What could be seen on 60 photographs

30 December 2026. Six exterior views from each city's Wikimedia Commons houses
category, including terraces and flats. Each link opens the file record with
its date and attribution. I counted a feature once per view on the main house
or group. A dash means none of **these nine** was clear in the thumbnail.
Hidden rears, small fittings and roofs out of shot will be undercounted.
Selection by eye, several streets and eras, including archive views. These
are observed shares in this small sample only.

C chimney or flue · D dormer · B projecting balcony or raised terrace ·
P porch, canopy or awning · G projecting bay or wing · S shutters ·
E outside steps · T prominent masonry bands, gable trim or cornice.
Flower boxes and planters are marked separately with F.

| Country and city | C | D | B | P | G | S | E | T | F | Six views and visible features |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NL Haarlem | 3 | 1 | 0 | 0 | 1 | 0 | 0 | 4 | 0 | [1 DT](https://commons.wikimedia.org/wiki/File:1-3-5,_gevels_Rozenstraat_-_Haarlem_-_20097854_-_RCE.jpg) · [2 -](https://commons.wikimedia.org/wiki/File:27,_voorgevel_%28Lange%29_-_Haarlem_-_20097731_-_RCE.jpg) · [3 C](https://commons.wikimedia.org/wiki/File:27-29,_achtergevels_-_Haarlem_-_20097730_-_RCE.jpg) · [4 GT](https://commons.wikimedia.org/wiki/File:3-5,_voorgevels_-_Haarlem_-_20098209_-_RCE.jpg) · [5 CT](https://commons.wikimedia.org/wiki/File:35,_aanzicht_Hoogstraat_-_Haarlem_-_20097265_-_RCE.jpg) · [6 CT](https://commons.wikimedia.org/wiki/File:58,_gevel_-_Haarlem_-_20096924_-_RCE.jpg) |
| IT Florence | 2 | 0 | 3 | 2 | 0 | 3 | 0 | 0 | 3 | [1 C](https://commons.wikimedia.org/wiki/File:Casa_baciata_dal_sole_-_Flickr_-_g_u.jpg) · [2 BSF](https://commons.wikimedia.org/wiki/File:Firenze-apartment-building-0899.jpg) · [3 PF](https://commons.wikimedia.org/wiki/File:Florence_%2829516249%29.jpg) · [4 BSF](https://commons.wikimedia.org/wiki/File:Florence,_morning._Italy.jpg) · [5 CS](https://commons.wikimedia.org/wiki/File:Via_bolognese_17,_casa,_01.jpg) · [6 BP](https://commons.wikimedia.org/wiki/File:Via_leornado_da_vinci,_fi,_edificio_con_targa_nel_giardino_01.JPG) |
| GB York | 5 | 0 | 0 | 0 | 5 | 0 | 1 | 1 | 0 | [1 CG](https://commons.wikimedia.org/wiki/File:1_Albermarle_Road_-_geograph.org.uk_-_8175727.jpg) · [2 CG](https://commons.wikimedia.org/wiki/File:100_and_102_East_Parade_York_Jun26_02.jpg) · [3 C](https://commons.wikimedia.org/wiki/File:102_Lawrence_Street,_York.jpg) · [4 CG](https://commons.wikimedia.org/wiki/File:11_Stockton_Lane_York_Aug26_02.jpg) · [5 CG](https://commons.wikimedia.org/wiki/File:17_%26_18_Elmfield_Terrace,_York.jpg) · [6 GTE](https://commons.wikimedia.org/wiki/File:18_Huntington_Road.jpg) |
| BE Bruges | 2 | 2 | 0 | 0 | 0 | 0 | 1 | 2 | 0 | [1 T](https://commons.wikimedia.org/wiki/File:20111226_Brugge_%282%29.jpg) · [2 DC](https://commons.wikimedia.org/wiki/File:20230812_Lissewege058.jpg) · [3 C](https://commons.wikimedia.org/wiki/File:20230812_Lissewege073.jpg) · [4 TE](https://commons.wikimedia.org/wiki/File:29575_De_Olifant_Oude_Burg_24_Brugge.jpg) · [5 -](https://commons.wikimedia.org/wiki/File:Arsenaalstraat_43_Brugge.jpg) · [6 D](https://commons.wikimedia.org/wiki/File:Arsenaalstraat_47%2B51_Brugge.jpg) |
| DE Hamburg | 1 | 4 | 0 | 0 | 2 | 0 | 2 | 4 | 0 | [1 DCT](https://commons.wikimedia.org/wiki/File:16255_Behnstrasse_59.JPG) · [2 DTE](https://commons.wikimedia.org/wiki/File:16339_Wohlers_Allee_17.JPG) · [3 DT](https://commons.wikimedia.org/wiki/File:16348_Ehrenbergstrasse_60.JPG) · [4 TE](https://commons.wikimedia.org/wiki/File:16794_Schillerstrasse_14.JPG) · [5 GD](https://commons.wikimedia.org/wiki/File:22335_Hamburg_Farnstra%C3%9Fe_43.JPG) · [6 G](https://commons.wikimedia.org/wiki/File:22335_Hamburg_Farnstra%C3%9Fe_49.JPG) |
| FR Strasbourg | 0 | 4 | 3 | 0 | 1 | 1 | 0 | 2 | 0 | [1 D](https://commons.wikimedia.org/wiki/File:1_Rue_de_Serruiers_Strasbourg_20200124_002.jpg) · [2 G](https://commons.wikimedia.org/wiki/File:12,_10,_8,_6_Rue_des_Orf%C3%A8vres_Strasbourg_20230528_0164.jpg) · [3 DBT](https://commons.wikimedia.org/wiki/File:13_Rue_de_la_Nu%C3%A9e_Bleue_Strasbourg_20230528_0169.jpg) · [4 DB](https://commons.wikimedia.org/wiki/File:13_Rue_Haute_Mont%C3%A9e_Strasbourg_20230528_0171.jpg) · [5 DS](https://commons.wikimedia.org/wiki/File:21_Rue_de_Tonneliers_Strasbourg_20200124_001.jpg) · [6 BT](https://commons.wikimedia.org/wiki/File:23,_rue_Gounod,_Strasbourg.jpg) |
| FI Helsinki | 0 | 0 | 3 | 1 | 3 | 0 | 2 | 0 | 0 | [1 E](https://commons.wikimedia.org/wiki/File:Arhotie_-_panoramio.jpg) · [2 BG](https://commons.wikimedia.org/wiki/File:Havukuja_-_panoramio.jpg) · [3 PE](https://commons.wikimedia.org/wiki/File:Huntukuja_-_panoramio.jpg) · [4 BG](https://commons.wikimedia.org/wiki/File:Inkeroistentie_-_panoramio.jpg) · [5 B](https://commons.wikimedia.org/wiki/File:Kellaritie_-_panoramio_%282%29.jpg) · [6 G](https://commons.wikimedia.org/wiki/File:Kiviportintie_-_panoramio.jpg) |
| PT Porto | 1 | 2 | 4 | 0 | 0 | 0 | 0 | 0 | 1 | [1 D](https://commons.wikimedia.org/wiki/File:2025-08-07_Houses_in_Porto.jpg) · [2 BC](https://commons.wikimedia.org/wiki/File:DSC_1884_%284707594769%29.jpg) · [3 B](https://commons.wikimedia.org/wiki/File:House_covered_with_azulejos_%287879166314%29.jpg) · [4 B](https://commons.wikimedia.org/wiki/File:Oporto_25_by-dpc.jpg) · [5 B](https://commons.wikimedia.org/wiki/File:P8062935crw_%287833278938%29.jpg) · [6 DF](https://commons.wikimedia.org/wiki/File:POR_Porto_Calcada_Virtudes_01.jpg) |
| PL Kraków | 2 | 0 | 5 | 0 | 1 | 0 | 0 | 2 | 1 | [1 B](https://commons.wikimedia.org/wiki/File:20240214_072428_Krak%C3%B3w_05.jpg) · [2 BC](https://commons.wikimedia.org/wiki/File:20250429_180755_House,_Piotra_Stachiewicza_street,_Pr%C4%85dnik_Bia%C5%82y,_Krak%C3%B3w.jpg) · [3 BG](https://commons.wikimedia.org/wiki/File:20250429_181056_House,_Niska_street,_Pr%C4%85dnik_Bia%C5%82y,_Krak%C3%B3w_01.jpg) · [4 C](https://commons.wikimedia.org/wiki/File:20250507_183120_houses,_Turecka_street,_Krak%C3%B3w_01.jpg) · [5 BTF](https://commons.wikimedia.org/wiki/File:5_Koletek_St._Krak%C3%B3w.JPG) · [6 BT](https://commons.wikimedia.org/wiki/File:8,_Zyblikiewicza.jpg) |
| CA Toronto | 2 | 0 | 0 | 3 | 3 | 0 | 3 | 0 | 0 | [1 PE](https://commons.wikimedia.org/wiki/File:108_Stayner_front_2010.jpg) · [2 CG](https://commons.wikimedia.org/wiki/File:119_Albany_Ave_Annex_Toronto.jpg) · [3 E](https://commons.wikimedia.org/wiki/File:120_Albany_Ave_Annex_Toronto.jpg) · [4 GE](https://commons.wikimedia.org/wiki/File:123_Albany_Ave_Annex_Toronto.jpg) · [5 CP](https://commons.wikimedia.org/wiki/File:125_Albany_Ave_Annex_Toronto.jpg) · [6 GP](https://commons.wikimedia.org/wiki/File:133_Albany_Ave_Annex_Toronto.jpg) |
| **Views** | 18.0 | 13.0 | 18.0 | 6.0 | 16.0 | 4.0 | 9.0 | 15.0 | 5.0 | 60 views |
| **Share** | 30% | 22% | 30% | 10% | 27% | 7% | 15% | 25% | 8% | 60 views |

Keep the repeated Dutch ridge and vary the small skyline breaks. A York bay
often has another window above. Florence balconies run along several openings,
while the Hamburg set shows how much even a narrow dormer and a raised entry
change a front. Keep fittings on an Italian street with zero setback above
or inside the wall line. Rear growth frequency comes from the owner's brief.
Use [0755's measured and reported sizes](../0755/SOURCES.md) and the existing
1018a floor, bay and opening sizes as scale references. Proposed depths and
chances are modelling choices, never measurements made from these pictures.

## Drawing the result

[Two streets of forty](growth.svg) · redraw with `python3 tasks/1018/grow_sheet.py`.
Green rectangles in plan are the space reserved for new pieces. Street 1023 has
13 new rear rooms, street 1024 has 12. The plans show what is hidden in elevation.

1. Draw the main house and the parts from 1018a. A room with an item `part` is
   already there, including its own windows, wall finish and roof. The wall shared
   with the house is edge 2. `moved` names former external slots at the join.
   Keep the outer roof continuous up to that edge with the given flashing in metres.
   Edge 0 drains away from the join. A carport uses the posts body. Only one
   new ground wing is tried successfully per house. Existing parts remain obstacles.

   A closed porch now gives its outside door in `slot`, for example
   `grow_closed_porch/0/0/0`. The two endpoints of `detail.front_door` are
   the jambs in local XY metres, in the order of the outside edge. Use that
   segment for the path and project it onto the street boundary for the gate
   and hedge gap. The points follow the final door width and bay. The former
   main wall slot stays in `detail.moved`. A conservatory requests
   `glass glass_home` for its roof. Send the second word to the material
   catalogue under field `glass`. A drawing that treats all roof words as
   opaque roof finishes still needs to route this request to glass.

2. On shallow projections, `outline` gives the envelope. `detail.u` gives the span
   along the wall. `slots` names the openings incorporated into a piece. Keep them
   open. For example, shutters occupy the two leaves outside the clear width,
   a porch has posts at the ends, an arcade has open arches. Use the actual balcony
   door in the new row. Use the item for its support and railing. An infill replaces
   one opening and retains its previous bounds. On a slope, expose the basement
   outline between `floor` and `ceiling`, using the two grade levels. At a light well
   the external rectangle is the excavation with a grate. Its window is given as
   left, right, bottom, top relative to the well's left edge and building zero.
3. Draw the main roof beneath all raised work. A dormer group already occurs in
   `roof.dormers`. `detail.dormers` identifies the same entries. The rear lift is
   a near-full-width shed dormer on the back slope. Its roof falls to the low lip,
   the high edge meets the existing slope. The chimney is already in
   `roof.chimneys`. Add the cap, pots and flashing from its item. Roof equipment
   has contact levels in outline order in `feet`. For a gutter, `run` is the
   span along the eaves and `head` gives the pipe position along the wall and
   its height. The outline reserves the downpipe. Match the eaves projection
   already drawn by 1018a. `fall` is rise per horizontal metre and `outlet` is XY.
4. Use `H.things(house)` for the life layer. It filters automatic duplicates
   of panels, aerials, roof windows, vents, awnings and flower boxes, including
   hand removals. Explicit edits to life still win.

## Rules and changes

`H.rules()` lists the ids and the default sizes, mounts, dates and chances.
The files [volumes](../../fresing_render/core/building_grow_rules/volumes.py),
[walls](../../fresing_render/core/building_grow_rules/walls.py) and
[roofs](../../fresing_render/core/building_grow_rules/roofs.py) define them.
A new family exports `RULES` and `place(site, rule)`. The package discovers it
by filename. Use `forbid=["solar", "aerial"]` for further exclusions. The style
exclusions and the country weights are in `building_grow.FORBID` and
`PREFERENCE`. Country defaults to the first place of the style.

Give an item a `year`, a `wall` where wall-mounted, or `w` and `d` in metres
where the width and depth are free. The bay, bands, arcade, infill and shutters
follow their opening or wall width. The slope sets a dormer's depth. Use
`storeys` 1 or 2 for a rear or side extension, L or T wing or bay. An impossible
choice remains in the recipe. A hand request reserves its space ahead of chance.
The original design comes first. The dated list records additions, including
their period's frames and opening pattern. The four periods change at 1920,
1960 and 1995. Dates and finishes are illustrative.

## Keeping changes together (1018q)

Start with `G.make`. After the first `H.grow`, always pass the returned
house to the next call. Use `G.change` for a building path, `H.change` for
a growth id, and `G.beside` to update neighbours for both the walls and the additions.
`H.grow` updates just the site options supplied. Its `fixed` replaces
the request for each id supplied. `H.change` patches the options of one
request, so changing only the depth keeps a chosen year. A removal
(`None` for a growth id or `""` for a life slot) is a choice too.

The recipe lives in the existing `more["growth"]`. Its `base` is the
ungrown building, including number, kind, style, site, fixed wishes,
edits and pending edits. Its `options` hold the site and growth choices.
The house and its dated `items` are the result. Both Again calls change
the source number first. If the year of construction moves past the
growth end year, the end year moves with it. To save and open, use
`B.to_data` and `B.from_data` as before. No extra save step is needed.

- A building change that cannot be placed stays in `house.dropped`.
  Show `G.said(house)` and `house.left_out` for the named changes and
  reasons. An edit to a grown part waits on the source until growth
  creates that part again. A thing on a deleted bay waits for the bay.
- A growth request that cannot be placed stays in `options["fixed"]`
  and is named in `left_out`. A hand-set chimney or dormer list takes
  precedence over additions, even when the list is empty. A row draws
  its optional annex per household. A hand-edited annex stays.
- Keep the complete house together. Before replacing a grown house,
  both modules check that replaying its recipe gives the house in hand.
  They also recognise the original 1018i result. A mismatch raises
  `B.BuildingError` without changing the input. Preserve that input and
  show the sentence. Do not retry on the older base alone.

`H.check` returns the usual list of faults, including a changed recipe or a
bad joint, fall or outlet. Supply road and neighbour polygons in the house's
frame. Without them the available site information is just the setback and
1018a's nearby wall spans. The checks concern the modelled additions. They do
not certify a drainage system, planning permission or structural compliance.
