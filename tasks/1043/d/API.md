# Canal inputs and outputs

Keep [1035g](../../1035/g-API.md). All distances and heights are local metres.
Use the same ordered line, item IDs, slider from 0 to 100 and persistent edits.
Give the way a country, start_date, bank and optionally setup (1, 2 or 3).
Bank names include asphalt. Near detail draws the fittings. Normal is the town
pass and far keeps silhouettes. Use short near reaches.

For a lock give layout (single, double, staircase, lift, incline), gate (mitre,
guillotine, sector, rolling), gear (wind or hydraulic), ponds (0 to 3) and setup.
Length is per chamber. Double means side by side. The staircase shares gates.
Use straight approaches and allow space for the whole work. Pass one item per site.
For other works use kind, side, setup and slider. The new kinds are aqueduct,
swing_bridge, lift_bridge, basin, marina, boathouse and culvert. Keep pump,
weir and siphon. Give the user override in edits[id]. Unknown dimensions,
regional defaults and setups are visual guesses. Inspect notes for omissions.
Plan pieces hold named faces, colours and vertices. Rebuild at each slider value.
Ends still give level, width, cross fall, direction, line and surface for the world.

## Joining a place

The existing place options take an edit dictionary. Give a canal way an
`items` list there for additional sites and `detail` for the whole line.
Mapped gate pairs still supply the length. The earlier node gives the ID.
The pair carries its tags through. An edit under that ID takes precedence.
For example, use the following on an invented level canal at least 250 m long.

```python
edits = {'way/1': {'bank': 'sheet', 'setup': 3, 'detail': 'near',
                   'items': [{'id': 'branch', 'kind': 'marina', 'side': -1, 's': 50},
                             {'id': 'flight', 'kind': 'lock', 's': 155, 'length': 24,
                              'width': 5.3, 'layout': 'staircase', 'drop': 4.5}]},
         'branch': {'setup': 2}, 'flight': {'slider': 45, 'gear': 'wind'}}
```

Setup 1 / 2 / 3 spaces moorings at 32 / 24 / 18 m with timber / tyre / rubber
fenders and one / two / three rings. It gives two / three / four chambers on
a staircase, at least two / three / four axle stations per rail on an incline,
three / four / five hoist frames, one / two / three pipes, culvert cells, weir bays or wet
slips, three / four / five marina berths, and wider decks on crossings.
A lift or incline uses vertical gates. Ponds replace the bypass. A double
operates both lanes together. Use a single lock for side ponds. Choose the
gate and drive separately. Turn the slider backwards for the return trip.
The weir drop is stationary. A pump's outlet grows with the setting.

## Round two

A swing bridge closes its road arms over 0–15, withdraws the wedges over
15–25 and turns over 25–100. The reverse sequence reopens the road. Side
chooses the pivot bank. The bare ID still moves with the deck. Suffixes
bearing, rollers, wedges, lamps, arms, approaches and fenders name the rest.
Allow the whole swing on a straight reach and room for the two road ramps.

A lifting trough needs an approach at either end of 14 m or 65% of its
width, whichever is greater. The incline runs 4 / 5 / 6 m per metre of drop. The fixed
gates belong to the canal. The other pair travels with the tray. A dry
station between a gate and an inclined trough has no water level and raises
ValueError. Use the actual wet intervals in reaches. Work in metres.

Plan.sites records the fixed ground profile for each lock or lift. Use
land.fit for the terrain cut. Plan.trees supplies the shared plant builder
with positions in the canal's coordinate system. Pass month (1–12, default
June) to build for the tree rows. The joined place uses its green setting.
