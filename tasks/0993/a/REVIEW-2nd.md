# 0993a · Large ship launches for 0900a

[Opened yard notes](https://github.com/Fresing-nl/CAD-render-animation/blob/d99b5a0bf/tasks/0900/REF-yard.md#2-ships) are the source for O below. The earlier reviewer opened the linked originals. I could read the notes only. S means a search extract recorded there. E means an estimate for pictures only. Dimensions in metres, mass in tonnes.

## Transfer onto a sinking dock

|Source and status|Outside L × B × depth|Clear width|Lift / light mass|Blocks|Maximum draught|
|---|---|---|---|---|---|
|[Dock 07768](https://medialibrary.damen.com/asset/bc9f1098-8daa-4954-89b2-912b2fc1eb4b/floating-dock-for-sale-damen-trading-07768.pdf) O via notes|175.27 × 32.92 × 13.41|25.80|12,000 / 3,392|about 153, height 1.30|12.20|
|[Dock 07769](https://medialibrary.damen.com/asset/5f6490b6-e127-4cb3-a3d0-2e437f40ae7a/floating-dock-for-sale-damen-trading-07769.pdf) O via notes|159.36 × 30.62 × 12.76|23.80|9,500 / 2,843|129|11.70|

Check the vertical fit as well as width. [First dock](https://github.com/Fresing-nl/CAD-render-animation/blob/d99b5a0bf/tasks/0900/REF-yard.md#2-ships) E gives 12.20 − 3.71 centre deck − 1.30 block = 7.19 m water above the blocks before clearance. A deeper hull could still be touching when the dock reaches its limit. These examples establish dock scale only. End access and deck loads for transporters need separate checks.

## Choose by yard and hull

Each row links its basis. E includes suggested scene layouts and speeds taken from animation controls. All runs are straight, so there is no turning radius. Portal reach follows the trolley. None of the masses are safe working recommendations.

|Layout|Envelope and loads|Supports, drive and motion|
|---|---|---|
|[Building dock](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2)|O 405 × 90 in that range. S Rosyth 1,000 t portal, span 120, clear height 68. Brazil 2,000 t over 210.|[E](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/fresing_render/core/shipyard/bigyard.py) for 350 × 50 hull allow 380 × 65, 150 centre blocks at 2 pitch under middle 300 plus bilge rows. Portal travel 0.5 m/s, cross 0.4, hook 0.15.|
|[End launch](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#3-launching)|S gradient 1:12–15, timber lengths 6–8, section 0.30 square. E for 200 × 30, 12,000 t, allow 240 × 45 at 1:16.|E twin 160 × 0.9 beds, 20 lengths each at 8. Mean 42 t/m² exceeds S 19–24. For that mass try 4 beds, mean 21. Trigger releases together, gravity drive.|
|[Side launch](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2)|S near 100 length, pitch about beam/3. E hull 100 × 18, 2,000 t, apron 110 × 40 at [1:8](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#3-launching).|E 15 tipping ends at 6 pitch across 84 of bearing length. No haul winches in free slide. Allow roll and recovery space opposite.|
|[Cross haul](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2)|S 1:8–16. [E](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/fresing_render/core/shipyard/bigyard.py) hull 140 × 22, 6,000 t, bed 155 × 96 at 1:12.|E 16 wedge cradles, 32 rails, 8 winches, 3 pads per cradle. At 0.06 m/s a 72 m stroke takes 20 min. Reverse to dock.|
|[Transporters](https://github.com/Fresing-nl/CAD-render-animation/blob/fb20ef23e/tasks/0889/REF-heavy.md)|O via notes 2.43 or 3 wide modules. [S](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2) 260 m dock itself carried on 380 lines, 18,000 t. That was cargo.|[E](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/fresing_render/core/shipyard/moving.py) 120 × 19 hull at 6,000 t on 4 trains of 48 lines, 31.25 t cargo/line before gear. 0.08 m/s across a level bridge, unload between stool rows, withdraw at 0.30.|
|[Lift and transfer field](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#2-ships)|O via notes [platform](https://shiplift.com/news/pearlson-shiplift-corporation-bae-systems-ship-repair-announce-25000t-shiplift-facility/) about 152 × 34, 25,000 t. S separate 80 × 22 platform has 12 hoists and travels 0.22 m/min.|E for 140 × 24 ship use 20 opposed pairs along the larger platform, 60 stools, 3 parallel repair lanes at 36 centres with transverse carriage. Level and lock before crossing.|
|[Jacked rail transfer](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2)|S 6,000 t transfer. E hall track 180 × 26 for 130 × 20 hull, 2 parallel tracks on each side.|[E](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/fresing_render/core/shipyard/moving.py) 10 stations × 4 cars, average 150 t per jack, 0.08 m/s. Jack down onto fixed stools before pulling cars out.|

**A named yard for the largest scene.** [Opened dock survey](https://github.com/Fresing-nl/CAD-render-animation/blob/53f722b82b0abfa610877373afd83aab6963135c/tasks/0635/SOURCES.md#L107-L120) records Belfast’s 556 × 93 building dock and two portal cranes spanning 140, each rated 840 t. E for a centred 350 × 50 hull leaves 103 at either end and 21.5 each side, before stairs, gate and staging. The same survey gives a 1.8 block pitch, so a 300 bearing run can show 167 positions including the first. For the reverse sequence it gives 90–165 min to pump down, with at least 2 main and 3 drainage pumps. Keep the final drainage stage visible after keel contact. The survey’s 80 outreach applies to a separate rail-mounted jib crane.

## What reads at each distance

|Scene|2 m|5 m|30 m|
|---|---|---|---|
|Building|block wedges, tide scale|stair flights, pump outlets|stiff leg opposite hinged leg, floating gate|
|End|grease streak, release pin|fore poppet braces, chain heaps|continuous ribbons under hull, stern first|
|Side|hinge pins, shoe lips|rocking beams, common release|broken line of tips, broad splash|
|Cross|rope grooves, rail clips|paired wheels, wedge tops|comb of tracks and winch row|
|Transporter|tyre sidewalls, hose loops|pendulum arms, bridge seam|multiple trains, dock wings|
|Lift|wire falls, lock pins|drums and sheaves|twin towers of machinery along pit, tracks across yard|
|Rail|flanges, jack collars|equaliser beams, stool gaps|straight corridors from shed|

## Animation clock

All times and speeds here are E, linked to the layouts above. Start after preparation. These are sample cuts, without tide or operational holds.

* [End launch](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#3-launching) minute −2 take up restraints, −1 clear supports, 0 trip. E average 4 m/s over 160 m gives 40 s. Stern lifts as buoyancy grows, bow bears on poppet, then clears. Minute 1 chains pay out and arrest, 2 tugs steady. [Side](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2) same countdown, 0–10 s slide 20 m at mean 2 m/s, tip and heel, 10–60 s roll back, minute 1 take lines. A controlled cross haul stays supported until buoyant.
* [Building dock](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#2-ships) E minute 0 start filling, each minute add 0.10 m. With 1.8 blocks and 6.2 launch draught expect first free float near minute 80. At 90 equalise with 9 m outside, 91–100 remove gate, 101 begin tow. To dock, secure over blocks before pumping down and check first contact before exposing the floor.
* [Transporter or rail](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/fresing_render/core/shipyard/moving.py) E minutes 0–30 advance 144 m, 30–35 lower, 35–43 return empty, 43–45 disconnect bridge. At 0.0008 m/s sink 0.048 m each minute, so 7.2 m travel ends at minute 195. Float depends on actual water over stools. [Lift](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#2-ships) E instead start descent at 45, 0.24 m/min for 30 min gives the same travel by 75.

**Missing evidence.** No independently opened yard photos or logged launch times. For a photo check seek a gate-end view for the portal, bow underside for the poppet, riverbank broadside for the tips, high oblique for cross rails and transfer field, quay end for bridge and jack clearances. Actual block plans, drum radii, jack stroke, dynamic pressure, tide windows and tug speeds remain unknown. The [round two notes](https://github.com/Fresing-nl/CAD-render-animation/blob/9e43dccd0e75a987066021fda78a6434881482e7/tasks/0900/REF-yard.md#4-large-yards-round-2) give search extracts without individual result URLs. Do not extrapolate river launch lengths to the largest hull.

GPT-6 Codex · effort setting unavailable. The limiting factor was source access.
