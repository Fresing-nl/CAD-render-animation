# Outdoors: terrain, plants, roads, real places, surroundings

Read this for: terrain, grounds, plants, roads, buildings and yards, soil that is dug, real places from map data, backgrounds, props, Drag over the ground. See also: `workshop` for the buildings themselves; `docs/SURROUNDINGS.md`.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/surroundings.py** (layouts of the sea, deck, quay, halls; props for scale),
- **core/open_ground.py** (task 0638: the ground to the horizon – a mesh with a hole where the terrain lies,
  its border's heights met, lower under a workshop, hills at the rim –, rows of trees),
- **core/quay_place.py** (task 0815: what stands on and behind the real quay – ``Place`` = where the road,
  ditch and drain run, read by the shapes AND the ground's look (``fr_quay`` on the floor object) –,
  the broken edge, fence, gate, vehicles, trees; ``things`` 0 … 1 = "Things around"),
- **core/props_detail.py** (props for scale in detail, task 0155: the person – a skeleton posed by joint
  angles, lofted skin, face without a likeness, hands, shoes, outfits; heights 1.65/1.75/1.85, put
  on the floor after posing – and the detailed container, pallet, barrier, IBC, gas rack, tool
  trolley; every prop in DETAILED and LIGHT; ``Loft`` shape in surroundings.py)
- **core/geo.py / sun.py** (task 0801: a real place – ``read_place`` (a pasted link / typed coordinates → ok,
  "ask" or a refusal, never a guess), ``Local`` = lat / lon ↔ the scene's metres (+y true north);
  the sun for a date, clock time and place; tasks/0801/PLACE-API.md)
- **core/mapdata.py + real_place.py** (task 0863a: a real place from map data – ``mapdata.read`` = Overpass JSON /
  ``.osm`` → ``Thing``s, ``MapError`` in words; ``real_place.make(map, lat, lon, width, ground=, cover=)`` →
  ``Place``: the Outdoor tab's OWN data (terrain with road / water / building stamps, scatter, workshop),
  plus crossings, bridges, tunnels, ``left_out``, ``facts`` = where each number comes from; real_tables.py =
  the class tables, real_shapes.py = outlines and masks in NumPy, real_roads / _water / _houses.py = the
  parts; no network; samples: tools/make_test_places.py, any place's faults: tests/map_faults.py;
  hand-over note tasks/0863/PLACE-DATA.md)
- **core/place_store.py** (task 0863b: a fetched real place – ``SOURCES`` = the ONE table of what is asked of whom
  (the question, docs/COMPANY-USE.md, the credits and the check on every address read it), ``Square``,
  the map's question, file names, ``policy`` = the set-up files' off / ask / on + own servers; the folder
  ``<project>_place/``: ``write`` (whole or not at all), ``load`` → ``Kept.make()`` without a network,
  ``from_files``; hand-over note tasks/0863/FETCH-API.md)
- **core/place_nl.py** (task 0873b: the real Dutch coast – ``plan`` = what to fetch and how many MB, ``to_rd`` / ``from_rd`` = the
  Dutch grid, ``TIDES`` / ``tide_at`` = average water levels of 33 gauges, ``join`` = land every 0.5 m and
  sea bed every 20 m as one ground (walls upright, gaps filled and said, ``Coast.sea``), ``make`` → a ``Place``;
  no network; hand-over note tasks/0873/COAST-NL.md, invented sheets: tools/make_test_coast.py)
- **core/soil.py** (task 0861a: the live ground that moving parts cut, push and heap, no Blender – ``Field`` (soil, cell,
  hard ground, "falls in again") in tiles that come as a tool goes, never changed in place, ``Tool``
  (any mesh; ``press``, ``takes``), ``Sim.step(places, dt)``, ``amount()`` = the soil's books (0),
  ``Film`` = a jump gives what playing gives, to the bit; looks right, is no calculation;
  hand-over note tasks/0861/SOIL-API.md; pictures: tasks/0861/make_sheet.py; task 0869a: ``Slot`` = a
  part that digs a deep, narrow slot: walls that stand, shut behind it by metres (never by time), heaps;
  ``Field.walls`` = where to draw them, ``Field.profile`` = bottom, walls, disturbed soil, also when shut)
- **core/ground_catch.py + ground_place.py** (task 0797: a thing dragged over the background – ``ground_catch`` = faces and
  edges that catch, typed distances, 0756's rules for any outline; ``ground_place`` = put
  down on what is under it: ``Underside`` (feet + hull), ``settle`` upright or leaning on ≥ 3
  contacts with the heading kept, largest gap, the words; metres, no Blender)
- **core/geotiff.py** (task 0802: heights and land cover of a real place from big free files – ``Request`` says which
  bytes it needs (``needs`` / ``feed``, never the network itself), ``Heights`` / ``Cover`` = the pieces on an
  ``Area``'s points without seams, holes filled and counted, ``put_on`` a terrain; PNG height tiles; every
  other kind of file refused in words; hand-over note tasks/0802/HEIGHT-API.md; its test files are
  written by rasterio: tools/make_test_geotiff.py, by hand)
- **blender/outdoor_looks.py** – task 0638: the materials of the open ground, the ship and the quay in use (KEYS), the haze (a node
  group: Cycles sends the ray on with Ray Portal, EEVEE has a twin), POROUS for the wet look;
  ``surroundings.wanted`` = "GROUND" under Sky / a 360° photo not picked, ``env_look`` Real / Plain
  (unset = an older project = plain; ``props._background_changed`` sets Real with a click)
- **blender/surroundings.py** – surroundings and props: meshes, procedural materials (hall cut-away), sea waves, photo ground
- **blender/maker_scatter.py ops_maker_scatter.py** – task 0628b: plants on the terrain (core/scatter.py's layers) – the collection "FR plants" (its
  JSON in `fr_scatter`), one point object per layer (tag `fr_scatter_layer`, points written only
  for the layers whose tiles changed: `maker_terrain.AFTER_UPDATE` → `on_tiles`), the "FR
  scatter" Geometry Nodes (camera culling + reach, a ring for shadows, Far, LOD, view shapes,
  Cull in view / Full in view) and "FR grass" (per tile near the camera, 15–45 m thinning, a
  hash of the place: no shimmer); point meshes emptied in `save_pre`, refilled after; a picker
  prop as a layer's source; task 0814: the shapes are grown by core/plant_shapes.py
  (every leaf on a twig) – a changed shape or material = raise `SHAPES_VERSION` / `MAT_VERSION`:
  `renew_shapes` gives an older file the new ones, places kept; the travel check's grey box / leave out (`travel_check.GREY_HOOKS`);
  `set_up_test` = tour stop outdoor_plants, PC check scene.plants; task 0818a: a **region** of the
  world (`set_region`) gives every plant layer its plants (core/plant_regions.py: `region_at(lat,
  lon)` from data/plant_regions.npz, no network; `mix`, `pick` = what a map says), grown by
  core/plant_ways.py (16 ways as rows of numbers, `MOST` = what a shape may cost) from the rows in
  core/plant_sets/<set>.py (found by name); versions switch by size in the picture; how to add a
  kind: tasks/0818/PLANT-API.md; look: tools/plant_sheet.py; the grid: tools/make_plant_regions.py
- **blender/ground_looks.py ground_pieces.py ground_view.py** – task 0800: the terrain's grounds and how they meet. core/ground_looks.py = the rules without Blender:
  a ground stands at ``base + rise x order`` (its picture's alpha), the highest shows; ``levels`` = the
  painted share, spread and frayed (made ground keeps its painted edge but beside loose ground), worked
  out once per terrain point (``fr_tz0/1``, ``fr_tt``, ``fr_tv``: derived; the paint is never changed).
  The shader takes ONE ground per sample by a toss; no Principled BSDF in it (Cycles counts the parts of
  all eight: 64 is the limit). ground_pieces.py (+ core/) = tufts, short grass, stones, clods and true
  relief near the camera as Geometry Nodes, made just before the app's renders (``ready``), taken out before a
  save and an undo (``plain``). ground_view.py = the solid view's border. The pictures in data/ground/
  (< 15 MB) come from tools/make_ground_tiles.py – numbers, no photos; they are never packed into a
  project, only into a copy that leaves the PC (``ground_looks.taken_along``)
- **blender/maker_terrain_overlay.py** – task 0732: when a terrain stroke is written – ``Writing``: at every mouse point, or (a write
  with its scene update takes 60 ms or more: ~11,000 parts and up) when the mouse rests 0.25 s and at
  the end, with ``Skin`` drawn over the maker's view until then (numbers only, nothing in bpy.data); an
  undo during a stroke puts the ground back first (``_undo_pre``)
- **blender/ops_maker_roads.py ui_maker_roads.py maker_roads_view.py** – task 0629c: the Outdoor tab's step 6 Roads (core/roads.py + maker_roads.py's ribbons) – the plain
  functions the page, tour, PC check and tests share (`draw`, `extend`, `shift` = one drag worked out
  from a `snapshot`, so only its end counts; `toggle_pin`, `delete_point` …), Add road's modal, the Map's
  shapes; `maker_roads_view` = editing with no button first (hover, drag, X, right click: `point_under` is
  asked by the app's own X and right-click menu too); a ribbon keeps what it was written from on itself
  (`fr_road_key`), so undo brings it back and nothing is written while a page draws
  **Crossings and roundabouts (task 0629d):** ``core/road_junctions.py`` = one stamp each (order 35, after
  the roads): its roads are those with a point exactly on its middle, its surface is ONE plane that every
  road blends into (``Road.nodes``) = no step at a seam, its outline exact arcs (``Geo.field``), its ribbon
  ``mesh``; every change goes through ``roads._change`` (settings written, the ground worked out once,
  refused = as it was), ``roads.state`` / ``restore``; the page's functions in ops_maker_roads.py
  ``core/road_look.py`` = how a junction looks per country (``COUNTRIES``: one row of values each; the
  page's Country row, ``J.dress``): cycle paths, zebras, islands, lorry strip, signs, lamps, flowers
- **blender/maker_site.py ops_maker_site.py ui_maker_site.py** – task 0630b: buildings and yards on the terrain (core/workshop_site.py's numbers; all in the ONE
  workshop): `after` (in `maker_workshop.AFTER`) = the "building" / "yard" stamps synced + the dirty
  tiles; `add / move / place / fit / set_level / remove / draw_yard`; the machine's building has its floor
  at the machine's feet (``machine_floor``)
  and takes the machine along; `set_up_test` = tour set outdoor_buildings, PC checks maker.buildings +
  heavy.move_building; the page = Outdoor's step 8 Buildings; aprons' and yards' looks in
  maker_looks_yards.py (`maker_workshop.PART_LOOKS`: a part's own look BEFORE its object stands – a
  slot added later costs a second whole update, ~1.6 s at 25k objects)
- **blender/maker_site_view.py** – task 0630b: a building moved by hand with no button first (tasks/0756/MOVE.md): hover outline
  (`frmaker.hover`, Window keymap), press-drag (`frmaker.grab`, 3D View) → `Hold` = the light form only
  (core/site_move.py: catching, typed numbers, red on overlap), R turns, the release = `maker_site.move`,
  one undo step; the Workshop tab's Pick holds a whole building through the same `Hold`
- **blender/place_fetch.py** – task 0863b: **the only file that fetches a real place** (map, heights, land cover) – ``question`` /
  ``agree`` (nothing is sent before a yes), ``start`` → ``Job`` (a thread; ``cancel`` closes the connection),
  ``_once`` = the one request, refuses an address outside ``place_store.SOURCES``; ``folder`` / ``kept`` /
  ``missing_words`` / ``credits``; the scene's ``fr_real_place``; Save As takes the folder along. A new file that
  reaches the network: ``tests/test_place_store.py`` ``MAY`` + a row in docs/COMPANY-USE.md; its test
  server: tests/place_server.py
- **blender/ground_drag.py ops_ground_drag.py** – task 0797: Drag over the ground – ``what_moves`` (the top of what is selected; a locked
  part offers its machine), ``Ground`` = everything shown it can stand on (terrain heights + one BVH
  per mesh, only what the drag passes), ``Drag`` (``put`` = one mouse step, nothing written before
  ``release``, which goes through ``place.move``), the choice + what it stands on per thing in ONE
  property ``fr_ground`` (JSON), ``changed`` / ``stand_again``; ops: the press-and-drag (CLICK_DRAG
  in the select tools' keymaps; passes on what is not its own), ``Hold`` = the plain Python state the
  drawing reads (Blender frees an operator by itself), ``set_up_test`` = tour + PC check
- **blender/props_scale.py** – props for scale in detail (task 0155): one mesh per prop holding both levels (face attribute
  ``fr_lod`` 1/2), the Geometry Nodes modifier "FR prop detail" keeps one by the distance to the
  active camera or the scene's ``props_detail``; a person's ``Object.fresing_person`` settings
  rebuild its mesh in place (task 0350a: no load-time upgrade of older projects' props);
  ``line_up`` / ``check_line_up`` shared by the tour stop "props" and the PC check's scene.props

## Learned the hard way

- A flat panel's visible side follows the right-hand rule of its corners: hall walls were drawn
  facing out, so a hall looked solid grey from outside and see-through from inside. Test the
  normals (`tests/test_surroundings.py`), and always look at renders from several camera spots.
- **Look at a changed ground on the test sites of others too** (task 0800): six pairs of grounds were looked at for five
  rounds on one site; the tour's terrain showed a black spot at once. Two grounds' borders, each pushed by its own noise,
  can both draw back at one point and leave nothing there: `core/ground_looks.levels` lifts them alike. And a Principled
  BSDF inside eight mixed shaders came past Cycles' 64 closures although only one of them is used at a time.
- **A terrain's stamps are asked tile by tile, never all for every tile** (task 0863a: a village's 300 building pads made opening
  it 61 s, now 1.7 s, the same ground bit for bit). A new kind of stamp says in `areas()` where it works (small boxes along
  a line, not one round it all) and `keep_near = True` when it keeps plants off only near those boxes.
