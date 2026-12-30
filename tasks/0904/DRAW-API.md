# 0904c – tracks drawn on the Outdoor tab: what the next tasks call

Read `RAIL-API.md` (the net) and `LOOK-API.md` (the look) first. Everything here works on the scene's one net; metres, radians, z up.

## Blender: `blender/maker_rails.py` – the only door that changes the net of a scene

- `kept(scene)` the `Net` (an empty one of the chosen country before the first track) · `worked(scene)` the `Worked` · `country(scene)`.
- **`apply(scene, net, changed, like=None, cross=True)`**: a net you changed yourself: heights taken from the ground again for the tracks that
  follow it, crossings put in, terrain, roads and drawing after it. **No undo step**: the button pushes one (`REGISTER, UNDO`), a view tool `OW._push`.
- `draw(scene, clicks, want, start, end, closed)` · `yard(scene, on, m, tracks, reach, side, way, both, want)` · `move` `insert` `delete_point`
  `set_radius` `set_kind` `set_height` `set_follow` `set_apart` `set_row` `set_look` `set_country` `split` `loose` `remove`. `want` = `rail_draw.Want(use,
  type, count, apart, floor, heights)`; `start` / `end` = `rail_draw.Hit` (what lies under a click). They raise `RailError` in plain words and leave the scene as it was.
- `surface(scene, depsgraph, ray)` → ((x, y, z), on a floor or the user's model) or None · `ground(scene)` heights **without** the tracks' own stamp.
- Calls `refit(scene)` when the ground changed under the tracks, `into_ground(scene)` when a terrain was made after them.
- `example(scene)` / `check_example` / `example_view`: the tour's, the PC check's and the guide picture's scene.

## What is picked, and room on the page

`ops_maker_rails`: `picked(scene)` (a track's or point's id), `track(scene)`, `node(scene)`, `name(net, id)`, `label(worked, x)`; a view tool on the
pattern of `_RailTool`. The page is `ui_maker_rails.draw`: a new thing for the picked track goes at the end of `draw_track`, a new button
under Yard…; the row at the bottom always stands there (the panel stays still).

## Core

- `rail_draw`: every edit as a function net → net, no Blender. `handles(worked, tid)` = the points that can be dragged.
- `rail_offer`: `GROUPS` (what it is for) and `KINDS` (name, sentence); a new row of `rail_types.TYPES` needs its row there, a place in a group and
  a picture: `~/venv/bin/python tools/make_rail_pictures.py <type>` (tests/test_rail_draw.py goes red without them).
- `rail_ways`: `clip(rails, mesh)` cuts a road's ribbon at a track's bed, `uncover` leaves the ground in the gap, `near_key` goes into the road's key.

## For the tasks after this one

- **0904e, level crossings:** a road is cut off beside the stones and the bed shows between (`rail_ways.clip`); your boards, paving and signs fill
  that gap. For tracks in paving the road reaches up to the rails already. Where both lie at one height: `rail_ways.at(rails, X, Y)`.
- **0904g, bridges:** a road whose ribbon lies 5.5 m or more over a track (4 m or more under it) is left whole, but nothing makes the bridge: a road over a
  track on a high dam climbs the dam. `rail_bed.put(open=…)` is not used by the page yet. A track over a pond or river fills it in.
- **0904d / f:** a yard's `buffer` points are in the net and in the list (when picked); nothing is drawn there yet.
- **A track on the user's model does not go along with a joint** (`Track.floor`: heights typed in world metres).
