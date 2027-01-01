# 0993b · Metro and tram comparison

[Opened model measurements][ours] against [opened reference notes][rail] and [shape notes][shape]. O means read in those files, with no independent check of the original publication. E means an estimate. Units are m, t empty, km/h. A dash means unverified.

|Reference and status|Length × width × height|Mass|Minimum radius|Speed|Comparison with [our page][ours]|
|---|---|---|---|---|---|
|[Amsterdam long metro][rail] O|116.2 × 3.005 × 3.770|190|—|90|Both bodies 0.005 narrower. Floor 1.100 and wheels 0.840 match.|
|[London deep tube][rail] O|133.3 × 2.680 × 2.883|197|—|—|Width 0.001 under. [Car range][shape] 16.585–16.883 includes ours at 16.660.|
|[Low floor family][tram] O|32–45.4 × 2.30–2.65 × 3.51–3.60|—|[18–25 E][railall]|80|Our 0.360 sill passes the mixed comparison. It is 0.040 above this family's highest 0.320 floor. Check which variant the platform serves.|
|[Old single body][tram] O|14–15.4 × 2.54–2.74 × —|16–19|[18–25 E][railall]|—|The rounded table hides a small difference. At 14.000 ours falls 0.020 short of the [more precise lower bound][shape].|

[ours]: https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/index.html
[rail]: https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905/REF-trains.md#metro
[railall]: https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905/REF-trains.md
[tram]: https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905/REF-trains.md#tram-and-light-rail
[shape]: https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905/REF-looks.md#metro-and-trams-task-0905d2

## Fifteen changes to look for, largest first

I opened the linked renders from the requested branch. The [next commit](https://github.com/Fresing-nl/CAD-render-animation/commit/76ac5485a06af451c3f09971910297dad4ff471c) describes its shapes as based on photos and changes the geometry while leaving those renders unchanged. These are visible differences from those targets, pending a direct photo check. Some are alternate fittings. Avoid filing them again as missing from the new geometry.

|View opened|What stands out in ours → target from the linked branch files|
|---|---|
|[Old front](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/old_nose.jpg)|1. Single central light → [paired low housings][front]. 2. Narrow bright strip → deep wraparound bumper. 3. Single centre pillar → bent glass with extra upright.|
|[Tube front](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/tube_nose.jpg)|4. Dark continuous glazing across escape path → [contrasting central door between shaped panes][cab]. 5. Display spread across glass → compact box directly above exit. 6. Bare coupling recess → step with a bright edge [over the head][front].|
|[Tram front](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/tram_nose.jpg)|7. White strip separating dark top panel and windscreen → [continuous glazing to roof][front]. 8. Pale front corner → dark return into cab side.|
|[Metro front](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/metro_nose.jpg)|9. Broad centred screen → [offset driving pane][cab] on closed-front option. 10. Smooth lamp inserts → individual light points behind lenses.|
|[Old side](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/old_side.jpg)|11. Light roof linkage → [full diamond frame][roof]. 12. Straight cut-outs at wheels → [raised edging and long waist moulding](https://github.com/Fresing-nl/CAD-render-animation/blob/76ac5485a06af451c3f09971910297dad4ff471c/fresing_render/core/vehicles/trains/body_tram.py).|
|[Tram above](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/tram_roof.jpg)|13. Flat grey lids dominate → [open resistor cages, ribbed boxes][roof] interrupt the surface.|
|[Tram running gear](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/tram_bogie.jpg)|14. Clear space over rail under side beam → [magnetic brake and suspension links](https://github.com/Fresing-nl/CAD-render-animation/blob/76ac5485a06af451c3f09971910297dad4ff471c/fresing_render/core/vehicles/trains/gear_city.py).|
|[Metro side](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/metro_side.jpg)|15. Unbroken upper side → [high brake and door lights](https://github.com/Fresing-nl/CAD-render-animation/blob/76ac5485a06af451c3f09971910297dad4ff471c/fresing_render/core/vehicles/trains/side_city.py), separate from the button below.|

[front]: https://github.com/Fresing-nl/CAD-render-animation/blob/76ac5485a06af451c3f09971910297dad4ff471c/fresing_render/core/vehicles/trains/front_city.py
[cab]: https://github.com/Fresing-nl/CAD-render-animation/blob/76ac5485a06af451c3f09971910297dad4ff471c/fresing_render/core/vehicles/trains/cab_metro.py
[roof]: https://github.com/Fresing-nl/CAD-render-animation/blob/76ac5485a06af451c3f09971910297dad4ff471c/fresing_render/core/vehicles/trains/roof_city.py

## Parts worth keeping by distance

|Vehicle|2 m|5 m|30 m|
|---|---|---|---|
|Metro|shoe cable, sill lip, door switch|[shoe beam](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/metro_bogie.jpg), [hanging grips](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/m_inside.jpg), cab partition|door rhythm and roof pods|
|Tube|door rod, grille and wiper pivots|[bench ends](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/t_inside.jpg), curved glazing, step|[low arch and buried wheels](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/tube_side.jpg)|
|Low floor|mirror stalks, brake hangers|[bellows and low threshold](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/tram_side.jpg), wheel boxes, driver desk|suspended sections and roof trough|
|Old|bumper seams, lamp rings, [springs](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/old_bogie.jpg)|steps, split panes, route card|[round ends, short overhang and roof pickup](https://github.com/Fresing-nl/CAD-render-animation/blob/a50fbccf9d3676a14c0178b17b4ec3300517df1c/tasks/0905_page/d2/img/old.jpg)|

**Photo gap.** The [first reference list][shape] explicitly records failed downloads. Commons returned HTTP 403 at the cloud proxy. No independent photo verification yet. Missing views for each are front, broadside, elevated roof, bogie, saloon, driving desk, door threshold and opposite end. The links above open project renders or source files only. No minimum metro curve, low-floor empty mass for the same variant or old-car overall height verified.

GPT-6 Codex · effort setting unavailable. Photo access limits this comparison.
