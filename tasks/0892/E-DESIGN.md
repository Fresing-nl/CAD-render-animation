# 0892e – the split (offshore supply, coasters, barges, jack-ups)

Stands on 0892b's `boat_kit.py` and 0892d's `harbour_kit.py`, `_harbour.py`, `_barge.py` (merged from `claude/amazing-bohr-n6hhff`): it can land after both.
Every ship = a class with her own numbers (`X(m)` = metres from the stern on the drawing → x now), a `hull(…)` with all that is fixed to her, a `house(…)`; one file per family, one type per file in `designs/`.

| Who | Files | Types (id · kind) |
| --- | --- | --- |
| worker | `ship_parts/_offshore.py` (shared: lines of a ship, windows in a curved side, mast, rescue craft, davit, cargo with slings), `supply.py`, `supply_house.py`, `standby.py`, `offshore_drives.py` | `supply_ship`, `supply_ship_flared`, `supply_ship_back`, `anchor_handler`, `standby_ship` · offshore |
| subagent A (a fork) | `ship_parts/coasters.py` | `coaster_low`, `coaster_box`, `coaster_wide` · cargo |
| subagent B (a fork) | `ship_parts/flat_barge.py`, `ship_parts/jackups.py` | `flat_barge` · workcraft (plain, with ramp, with walls); `jackup_barge`, `jackup_ship` · offshore (legs that move) |

Shared files stay with the worker: `_offshore.py`, both kits, `tools/boat_pictures.py` (`OWN`: each subagent hands its close-ups in its report), tests, page, `TASKS.md`. Nobody but the worker commits.

- **Sizes:** supply 71 – 80.1 – 89.8 m (flared 54.9 – 65) · anchor handler 61.3 – 66 – 74 · standby 41 – 48.2 – 60 · coasters 78 – 88.8 / 80 – 89.75 – 100 / 86.6 – 98.8 – 110.5 · flat barge 23 – 41.4 – 63 · jack-up barge 27 – 50 – 60 · self-propelled 61 – 81.
- **Limits:** the whole boat ≤ 200,000 / 80,000 / 8,000 / 400 triangles, light and far too, with all her things.
- **Set-ups:** supply: deck empty / mixed cargo / pipes, crane at work · anchor handler: wire out over the roller with a buoy, anchors on deck · standby: a rescue craft in its davit over the side · coasters: hatches shut / one open with the cargo in it, gantry crane, bridge up / down, masts down · barge: empty / stone / machines, ramp up / down · jack-ups: afloat with the legs up / standing with her hull clear of the water.
- **Never:** any gear for cables, in no form; names, badges, a line's colours; pictures of real ships in the repository.
