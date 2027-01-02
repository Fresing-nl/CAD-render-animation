# Words people type – the user guide's own list

<!--
NOTES FOR THE CHATS (task 0537a)
The user guide's search box (Ctrl+K in the guide) finds a section by the words of its title, the names of the functions
it explains (fresing_render/core/functions.py) and this list. Add a line here when a section's everyday word is not in
its title – the word a colleague would type ("arrow" for Labels, "STL" for Export mesh) – and add the question to
tests/data/guide_questions.json. Our own list only: no word lists from elsewhere.

Left: what people type (several words with commas, each one on its own counts). Right: what it means – words that stand
in a section's title or its functions' names (every section with all those words gets the typed words), or #anchor for
exactly that section. A meaning that fits no section fails tests/test_user_guide.py. Keep it short: a word that is in
the title already needs no line. The app's own search (task 0537c) reads the same list.
-->

| people type | it means |
| --- | --- |
| 3d print, 3d printer, 3d printed, print the machine, printed model, scale model, maquette, slicer, Bambu, Bambu Studio, 3mf, filament, resin | #print-model |
| gap test, which gap, gap of my printer, clearance, tolerance for printing, play in the joint | #print-gap |
| place many, one after another, put down ten bolts one after another, ten times, repeat placing, again and again, several bolts, window stays open | #keep-open |
| my own parts, own library, standard parts of our company, reuse a part, favourite part | #parts-own |
| step export, export step, stp, part to Inventor, part to Fusion, solid for a supplier | #parts-step |
| hinge in the print, pin, M2 screw, printed joint | #print-joints |
| too thin to print, wall thickness, glue the pieces | #print-pieces |
| name plate, logo on the plate, ground plate | #print-base |
| lay a cable, cable-lay lesson, cable laying lesson, lay from a carousel | #learn-lay |
| lesson sea cable, cable lesson, lesson cable into the sea, learn to lay a cable into the sea, sea cable lesson, cable into the sea lesson | #learn-into-sea |
| monitor, tv, television, hmi, touch panel, pendant, tablet, control desk, console, video wall, display | #screens-ready |
| play the video on the screen, pause the video on the screen, stop the video, switch the screen off, screen off, standby, go on, play from, video starts at, screen step, control the screen in the film | #screen-step |
| render without the check, render anyway, clashes in my video, collision in the film, check before the render | #clash-before-render |
| good camera, best camera, best angle, camera angle, suggest a camera, camera suggestion, composition, automatic camera | #propose-shots |
| cut between cameras, camera cuts, change camera in the film, several cameras in one film, close shot in the film | #shots-in-film |
| way back, there and back, backwards, reverse the film, go back, return movement, close again, undo the movement | #there-and-back |
| arrow, arrows, pointer, callout, callouts, leader line, annotation, text arrows, text arrows pointing at parts, pointing at parts, text on the parts | #labels |
| label with a line, label with a line to a part, a line from a label to a part | #how-labels |
| preset, presets, template film, quick film, one click film, ready made, readymade | #ready-made-steps |
| colour, color, recolour, change colour, colour of a part, paint, repaint | #looks, #material-picker, #faces, #looks-words |
| close-up, close up, macro, fine shape, more detail, detail of a shackle, level of detail, LOD, low quality in the view | #close-up |
| aluminium, aluminum, steel, stainless, chrome, glossy, matte, plastic | #material-picker |
| texture, pattern | #finishes |
| offshore crane, deck crane, pedestal crane, crane on a ship, crane on a vessel, crane moves with the ship, the ship's own crane | #deck-cranes |
| no-go area, no-go sector, slew limit, slewing range, boom over the house, forbidden sector | #deck-crane-areas |
| winch speed, rope speed, off-lead, side-lead, sidelead, wave height chart, Hs chart, sea state chart, significant wave height | #deck-crane-winch |
| heave compensation, active heave, AHC, passive heave, PHC, constant tension, hook moves with the waves, load goes up and down | #winch-at-sea |
| offshore lift check, dynamic amplification factor, DAF, off-lead check, resonance of the load, pendulum period, splash zone, winch too slow for the waves | #ship-crane-checks |
| two cranes of one ship lift together | #multi-crane-sea |
| foundation tools, monopile, upend a monopile through a gripper, upending, pile hinge, flange head, transition piece, boat landing | #foundation-tools |
| A-frame, stern frame, gantry over the stern, tilting frame, launch frame, load per tilt | #a-frame |
| fixed hook, boom hook, hook without rope, second hook, two hooks on one crane, which hook | #lifting-two-hooks |
| bevel, chamfer in the picture, sharp edges, razor sharp edges, edge highlight, line of light, rounding, looks like cg | #round-edges |
| stl, obj, fbx, gltf, 3mf | #export-mesh |
| floor plan, hall plan, layout drawing, dxf, dwg, workshop drawing, building plan | #surroundings-maker |
| hall, shed, building, factory hall, walls, wall, draw walls, draw the walls of my hall | #workshop |
| ship, vessel, boat, paint the ship, hull colour, red ship, ship's name, helideck, lifeboat, bulwark, funnel, ship's crane, bridge aft, another ship | #ship-setup |
| parked cars, vans, forklift on the quay, fence, clutter, empty quay, fewer, fewer things, less on the quay | #quay-things |
| landscape, terrain, hills, hill, land, soil, ground round the machine, sculpt | #outdoor-terrain |
| raise ground, lower ground, dig, mound, level the ground | #terrain-brushes |
| gravel, grass, sand, asphalt, mud, ground texture, paint the ground, border between grounds, edge, photo ground, Poly Haven, ambientCG | #terrain-paint, #terrain-photo |
| contour lines, height lines, top view map | #terrain-map |
| beach, coast, dunes, sandbank, sand bar, tide, low tide, high tide, shoreline, seaside, strand, duin, duinen, eb, vloed, küste, landfall | #outdoor-beach |
| road, street, kerb, pavement, sidewalk, path, lane, track, driveway, junction | #outdoor-roads, #roads-join, #roads-pin |
| crossroads, intersection, stop line, roads cross | #roads-crossings |
| highway, freeway, autobahn, autoroute, snelweg, dual carriageway, guard rail, crash barrier, hard shoulder | #roads-motorway |
| overpass, flyover, viaduct, underpass, road over a road, brug, viaduct, brücke | #roads-bridges |
| junction of motorways, slip road, on-ramp, off-ramp, exit, cloverleaf, trumpet, diamond, knooppunt, klaverblad, autobahnkreuz | #roads-interchanges |
| which interchange fits here, what fits here, how big is an interchange, smallest interchange, room for an interchange | #roads-fits |
| turbine interchange, stack interchange, whirlpool, four-level, spaghetti junction, service area, rest area, motorway services, verkeersplein, Raststätte, verzorgingsplaats | #roads-interchanges |
| slope of a slip road, clearance under a bridge, headroom, how high is a flyover, doorrijhoogte | #roads-size |
| rotary, traffic circle, ring road, splitter island, give way, rotonde, kreisverkehr | #roads-roundabouts |
| Dutch cycle path at a crossing, cycle path, cycle lane, bike lane, fietspad, zebra, crosswalk, shark teeth, haaientanden, road signs, drive on the left, left-hand traffic, Netherlands, Germany, United Kingdom, France, United States | #roads-country |
| pond, pool, river, stream, canal, lake, reservoir, shore, wet edge, water on the ground | #water-pond, #water-river, #water-lake, #water-shore |
| cascade, dam, barrage, sluice, sluice gate, white water, waterfalls, spray, falls | #water-falls |
| step in the river, river falls, height of the waterfall | #water-drop, #water-falls |
| moving water, water round a part, splash, spray, bow wave, water follows, water simulation, fluid, foam behind a part, muddy water, wet parts, spray drops | #moving-water |
| draw a yard, shed, store, office, warehouse, buildings, yard, apron, levelling, move a building, place a building | #outdoor-buildings |
| open the garage door in the animation, garage door | #maker-doors |
| concrete mixer, mixer truck, cement mixer, truck mixer, refuse collector, garbage truck, bin lorry, dustcart, own logo on a truck, company name on a truck, livery, paint scheme, vuilniswagen, betonmixer, Fahrmischer, Müllwagen | #vehicle-paint |
| parking, car park, parking lot, parking garage, multi-storey, parking bay, lorry yard, truck parking, carpark, parkeerplaats, parkeergarage, Parkplatz, Parkhaus | #car-parks |
| railway, railroad, rails, rail track, train track, tram, tramway, light rail, metro, crane rail, narrow gauge, sleepers, ties, ballast, spoor, spoorlijn, rails in de straat, kraanbaan, Gleis, Schiene, Bahn, Straßenbahn | #railway-tracks |
| turnout, American railway, switch stand, British track, Japanese track, desert railway, ore line, railway switch, points of a track, frog, railway crossing, diamond crossing, wissel, kruising van sporen, Weiche | #railway-turnouts |
| which railway bridge over a river, kinds of railway bridge, viaduct, arch bridge for trains, truss bridge, lift bridge, swing bridge, trestle, tunnel portal, old stone tunnel entrance, spoorbrug, viaduct spoor, tunnelmond, Eisenbahnbrücke, Tunnelportal | #railway-bridge-kinds |
| railway yard, shunting yard, marshalling yard, sidings, ladder of tracks, emplacement, rangeerterrein, Rangierbahnhof | #railway-yard |
| industrial yard, factory yard, random yard, harbour, port, wharf, meadow, countryside, random surroundings, hafen, haven, kade, bedrijfsterrein | #outdoor-generate |
| concrete slab, paving, asphalt, quay wall, bollard, fender, fence, gate, sheet piles, hek, zaun, kaai | #outdoor-surfaces |
| foundation, driveway to the hall, access road, level the ground under the hall | #outdoor-workshop-down |
| parking slots, slots, bays on a deck, parking on my own model, car deck | #slots-here |
| tree, forest, woods, vegetation, foliage, shrub, bush, rock, boulder, pebbles, meadow, scatter, scattering | #terrain-plants, #plants-brush |
| region, climate, country, tropical, palm trees, mediterranean, desert plants, from a place, coordinates, map link, other trees | #plants-region |
| resolution, 4k, hd, full hd, pixels, picture size | #image-size |
| spin, spinning, rotate, 360, all round, turn around, draaitafel, drehteller, rondje, rondgang, spinning video, spinning video of the machine | #turntable |
| movie, film, clip, mp4, recording | #animation, #product-video |
| explode, explosion, disassemble, take apart, dismantle | #exploded-views, #poses |
| How can I slide a bearing out along its axis? | #exploded-views |
| unscrew, screw out, bolts turn, nuts turn, thread, turning bolts, screwing | #unscrew-fasteners |
| overnight, batch, later, background | #queue |
| does render again wait for the queue | #queue-stop |
| timeline, sequence, gantt, one after another, order of motions, combine motions | #lead-bars |
| which way is plus, positive direction, plus is up, goes down instead of up, reverse direction, rides on, mounted on | #motion |
| blender button, full blender, blender switch, switch to blender, back to fresing, pill | #blender-switch |
| fan, noise, noisy, loud, hot, temperature, gpu, nvidia, cool down, shut down, shutdown, sleep, power | #render-pace |
| server, render farm, other computer, second pc, two graphics cards, several graphics cards, remote, network render, tailscale, vpn | #render-server |
| sticker, nameplate, type plate, lettering, text on a part | #decals |
| hydraulic, ram, piston | #cylinders |
| tie rod, track rod, drag link, stabiliser, ball joint, rod end, spherical bearing, hexapod | #ball-ends |
| gangway, walk to work, motion compensation, motion compensated, stewart platform, tilting table, six cylinders, three cylinders | #platforms |
| compensated, heave compensation, stays level, stays still on a ship | #platform-still |
| swashplate, helicopter, rotor head, collective, cyclic, pitch link, blade pitch, tail rotor, wobble plate | #swashplate |
| linkage, scissor, four bar, lever | #mechanisms |
| closed loop, closed chain, inverse kinematics, IK, parallel, loop closure, mate | #closed-rings |
| bellows, telescopic cover, chip cover | #way-covers |
| cable carrier, energy chain, e-chain, igus, cable chain | #draw-chain, #chain-types |
| winch, reel, spool, hoist drum | #drums |
| what turns with the drum, flange stands still, brake disc, only the wire turns | #drum-turns |
| conveyor, crawler, caterpillar, sprocket | #tracks |
| track shoe, grouser, track pad, rubber track, undercarriage, crawler track, replace a block with a track | #make-track |
| trencher, digging boom, cutter chain, ditch, trenching, dredging ladder, bucket chain | #make-digging-chain |
| tensioner, tensioners, caterpillar, squeeze, pads, grip, grips | #grip |
| mbr, minimum bend radius, bend radius, tightest bend, tension, line pull, back tension, pull at each station, tension at each station | #along |
| touchdown in view, camera sees the touchdown, cut away, cutaway too small | #cut-camera |
| gcode, nc, nc program, cnc program | #cnc, #run-gcode |
| waves, sea waves, swell, ocean, offshore | #ocean-types, #surroundings |
| sea waves | #ocean-types |
| sun, sunny, daylight, night, rain, fog, snow, storm, change the time of day in Weather & time | #weather |
| lamp, lights, studio, lighting, hdri | #light-look, #light |
| polyhaven, ambientcg, ambient cg, free sky, free textures, cc0, cc0 textures, credit line | #poly-haven, #ambientcg |
| pbr, albedo, normal map, roughness map, texture set, diffuse map | #texture-folder |
| transparent, see-through, see through, ghost, inside | #xray, #fade |
| find a function, where is the button, look up, lookup, find a button | #app-search |
| cut, section view, cross section, cutaway | #slice |
| ruler, distance, measure distance, distance between two parts, dimension, dimensions | #measure |
| website, web page, browser, html, glb, online, viewer, share 3d | #web3d |
| hide camera names on the 3D page, number saved views, numbered camera views | #web3d-view-names |
| quay on the page, ground on the page, hall on the page, people on the page, how long does a 3d page export take | #web3d-around |
| wake on the page, ship trail on the 3d page, water behind the boat on the web page | #web3d-wake |
| ship sails on the page, moving ship on the 3d page, view goes with the ship, follow the ship, floating things on the web page | #web3d-sail |
| gpu, nvidia, cuda, optix, rtx, video card | #graphics-card |
| real speed, ramp, accelerate, acceleration, motor speed, faster than real, data sheet speed | #real-speed |
| slow, speed, quick, quicker, render time | #faster-renders |
| solidworks, inventor, fusion 360, creo, catia | #inventor-export |
| stp, step file, iges | #import |
| supplier file, composite, multibody, multi-body, several bodies, surfaces, quilt, inside out, black faces | #import-options, #split-bodies |
| shortcut, shortcuts, hotkey, hotkeys, keyboard | #keys |
| autosave, recovery, recover, lost work, crash | #backups |
| output, output folder, saved pictures, saved videos | #renders-folder, #export-places |
| upgrade, new version, newer version | #updates |
| tutorial, tutorials, lesson, course, training, exercises, which lessons first, learn in order, where to start | #learn, #learn-basics, #learn-practice-path |
| collision, collide, interference, overlap, crash into | #clash |
| ship, boat, vessel, rolling, pitching | #vessel-motion, #vessel-work |
| water jet, spray, sprayer, sprinkler, fire hose, fire monitor, water cannon, deluge gun, nozzle water, mist cannon, dust suppression, water truck, wet road, high pressure cleaner, pressure washer, burst pipe, leak, foam jet, waterstraal, spuiten, brandslang, waterkanon, Wasserstrahl, Wasserwerfer, spritzen | #sprays-water |
| float, floating, buoy, bob, sink, sinks, afloat, buoyancy, thrown overboard, let go in the water, drijven, schwimmen | #let-it-float |
| bump, bumps, hit, hits, push aside, pushed away, ship hits container, bow wave, wash, rocked, squeezed, float through each other | #float-hits |
| current, sea current, tide, tidal stream, drift, drifting, lean, leaning cable | #sea-current, #vessel-work-current |
| small boat, workboat, big ship, harbour, ocean type motion, waves from | #vessel-on-type |
| person, human, worker, mannequin, scale figure | #props |
| floor, factory, hall, workshop, ground | #surroundings |
| zoom, pan, orbit, look around, zoom without a middle mouse button, magnifier | #navigate |
| licence, license, gpl, copyright, open source | #about-licences |
| favorites, favorite, bookmarks | #favourites |
| program, toolpath, cam | #toolpath |
| spindle, end mill, cutter, drill | #tools |
| tool change, atc, magazine | #tool-changes |
| lift plan, rigging plan, lifting plan, kraan, hijsplan, kran, hebeplan | #lifting |
| capacity, load chart, swl, wll | #lifting-hook |
| sling, slings, shackle, shackles, spreader bar | #lifting-rigging |
| beam with slings round it, slings round a part from a spreader, sling round a beam hung from a spreader | #lifting-wrap-spreader |
| basket across two padeyes, sling under a beam to two padeyes, one sling both ends on a spreader, cradle sling, sling with two ends up | #lifting-wrap-across |
| new revision, new model version, changed model, reimport | #update-model |
| undo, back to start | #back-to-cad |
| centre of gravity, cog, center of gravity | #lifting-cog |
| heave compensator, passive heave compensator, passive heave unit, gas spring, shock absorber on the hook, ship motion damper | #lifting-heave-unit |
| lifting at sea with vessel motion, offshore lift, lift from a ship at sea, clearance on a moving ship | #lifting-at-sea |
| e-mail, email, whatsapp, small video | #email-clip |
| watermark, company logo | #watermark, #brand-kit |
| hero shot, marketing picture, sales picture, catalogue picture, clear noon lighting, clear noon brochure button | #brochure |
| customer colours, colour code, colour numbers | #scheme-from-ral |
| several weathers, all weathers, weather variants | #each-weather |
| first job, beginner, quick job, newcomer | #job-cards |
| spreader beam, lifting beam, lifting frame, yoke, own spreader, my own spreader, make my own spreader, make my own spreader beam, padeye, lifting tool | #lifting-own-gear |
| bridge crane, gantry in the hall, EOT crane, travelling crane, hall crane, hoist on a beam, wireless controller, radio remote, pendant, crane colour | #overhead-crane |
| add a crane to my workshop, crane runway, crane rail height, crane span, overhead travelling crane, crane brackets, two cranes on one runway, crane follows the hall, crane in the way of a door | #maker-cranes |
| swinging load, load swings, pendulum, sway, hook sways, swaying hook, rope leans, swing out | #load-swings |
| does the lifting plan count a swinging load, crane use while the load swings | #lifting-load-swings |
| jib crane, pillar crane, column crane, slewing crane, wall crane, swing arm crane, gantry crane, portal crane, goliath crane, semi-gantry, semi-portal crane, crane on rails on the floor, crane in the yard, move a crane by dragging | #maker-jibs |
| garage crane, light crane, workstation crane, monorail, chain hoist, crane in a garage, small workshop crane, low ceiling, crane under the roof, portable gantry, mobile gantry, crane on castors, crane on wheels | #maker-small-cranes |
| crane background, workshop background, fabrication shop, welding shop, welding bays, welding curtains, steel rack, gas bottles, machine in a workshop | #bg-workshop-crane |
| random workshop, random hall, workshop generator, generated hall, another workshop, workshop number, seed | #workshop-generate |
| template hall, standard hall, our hall, ready-made hall, save my workshop, company workshop, workshop as environment | #workshop-presets |
| where used, used where, which lists, which joint moves it, part in lists, find part | #find-in |
| step sheets, step by step, assembly manual, build instructions, fitting instructions, bill of materials per step, assembly drawing | #assembly-instructions |
| level, assembly level, select parent, select the whole assembly, select sub-assembly, pick level, breadcrumb, page up, page down | #pick-row |
| imperial, inch, inches, feet, foot, metric, millimetres, decimal comma, comma, knots, kn, kt, company units, department units, standard units, copy to mine, unit in brackets, in my units | #units, #units-organisation, #setup-units |
| part could not be read, could not mesh, part missing after the import | #import-problems |
| exhibition, trade fair, fair stand, booth, showroom, stand, messe, messestand, beurs, beursstand, logo on the wall | #showroom |
| worn floor, dirty floor, used floor, clean floor, tyre marks, tire marks, oil stains, racks, shelves, pallet racks | #hall-floor |
| make the machine look old, old machine, aged, weathered, old crane, rusty crane, dirty crane, used crane, worn crane, crane condition, crane age, dirty rope, rusty rope, worn paint, faded paint, slightly worn, worn out, brand new, mud, muddy, dusty, how dirty, dirt off, hide the dirt, clean machine, paint chipped, greasy | #condition |
| disappear, vanish, hide a cover, hide the cover, see through, transparent cover | #fade, #how-fade-cover |
| collide, collision, hit, hits, hitting, interference, touch each other, crash into, botsing, kollision, aanvaring | #clash, #how-clash-check |
| rotate, rotation, turn a part, swing, move the arm, pivot, make the arm rotate, rotate the arm | #move-joints, #how-move-a-part |
| orbit, loop, push in, zoom in, pull out, crane shot, hero shot, slide past, top down, camera preset, ready made camera, endless video, repeats without a jump, camera goes round the machine | #camera-moves |
| camera flying around the machine, fly, flying, fly around, camera flight, drone shot, camera move, camera moving | #camera-path, #how-camera-move |
| where is my video, where did my video go, output folder, my renders, finished video, saved video, output | #renders-folder |
| new version, revision, new revision of the step, changed step file, new version of the step file, new step file | #update-model, #how-new-revision |
| white background, plain background, studio background, cut-out, cutout | #brochure, #how-brochure-picture |
| bill of materials, bom, part list, parts count | #parts-list |
| background music, soundtrack, song, audio | #pictures-music, #how-title-card-music |
| customer colour, customer color, client colour, ral colour of the customer | #how-customer-colour, #schemes |
| company logo on the machine, sticker, our logo, logo on the machine, aufkleber | #how-customer-logo, #decals |
| vessel at work step, vessel work step, the vessel step, step of the vessel at work | #vessel-work-step |
| wake, trail, water behind the ship, turquoise water, churned water, calm lane, length of the wake | #vessel-work-trail |
| speedboat, planing, planes, bow up | #vessel-work-fast |
| heavy lift ship, semi-submersible ship, float-on, float on float off, ship sinks, load floats in, tugs, car carrier ramp, roll on roll off, ro-ro, jack-up legs, gangway to a platform, hatch covers open | #big-ships |
| wet hull, waterline, splash, foam round a pile, wet band, quay wall | #sea-edge |
| second end, other end, last end, end of the lay, cable end over the stern, quadrant, quadrant lowering, second end lay | #second-end |
| kabel, kabels, slang, slangen, sleepketting, kabelrups, schlauch, schläuche, kette, schleppkette | #cables, #hoses, #draw-chain |
| render is black, black render, black picture, picture is black, video is black, black screen | #render-problems |
| password, passcode, pin code, code for the client view, lock the laptop, hand over the laptop, customer cannot leave, lock with a pin | #client-pin |
| person for size, person next to the machine, show a person next to the machine for size, human for scale | #props |
| select other, part behind, behind another part, hidden part, part behind another, alt click, select menu, select the part behind | #pick-from-list |
| without a model, no model yet, before the machine, place first, empty project, hall first, machine later, render the place | #surroundings-first |
| door in the wall, window in the wall, opening in the wall, roller door in the wall | #workshop-doors |
| seabed, sea floor, sea bottom, stones, boulders, gravel, mud, rock, seaweed, shells, scour | #ocean-floor |
| beam, HEB, IPE, bolt, screw, nut, flange, bearing, sprocket, pulley, standard part, content center, toolbox, profile, H-beam, coupling, electric motor, gearbox | #parts-library |
| make it longer, other size, resize a part, wrong size | #parts-size |
| all parts, kinds of parts, HEA, UPN, DN 100, DN 200, M16, M20, handrail, stairs, ladder, walkway, grating, safety fence, gate valve, ball valve, control cabinet, signal lamp, castor, bollard, fender, mooring cleat, hatch cover | #parts-kinds |
| bolt pattern, bolts in every hole, bolts on a flange, fill the holes | #parts-holes |
| pipe with bend, pipe with flanges, pipe line, gearbox on motor, motor and gearbox | #parts-drive |
| on a slope, on a hill, stand on the ground, drag the machine, stand level, uneven ground, place on the terrain | #ground-drag |
| find joints, automatic joints, joints by itself, detect joints, recognise joints, gelenke finden, scharnieren zoeken, auto rig | #find-joints |
| find limits, joint limits, min and max, end stop, how far, free way, travel of an axis, anschlag, eindstop, slaglengte | #joint-limits |
| review, check my joints, does every joint move right, go through all joints, checked mark, tick off motions, test move, mark fell off, what did I check already, motions checklist | #review-motions |
| leave a note on the film, film notes, comment on a frame, open notes, review the film, notes for a meeting | #review-film |
| look through my film, check the film before sending, camera too fast, never say this, pause too long | #film-remarks |
| try a limit, try another value, what if, test a limit without changing, put the old value back, apply or reset | #review-try |
| accept a change, proposed by claude, what does the ai want to change, skip a proposal, accept all, ai changes my project | #review-proposed |
| saw-tooth, sawtooth, north light roof, shed roof with glass, roof teeth, glazed roof, daylight through the roof | #workshop-sawtooth |
| trusses, truss, rafters, purlins, roof steel, portal frame, lattice girder, steel under the roof | #workshop-steel |
| mezzanine, platform, entresol, stair, stairs, steel floor, work platform, guard rail, chequer plate | #workshop-mezzanine |
| walkway, floor marking, yellow lines, zone on the floor, hatched area, keep clear, painted lines, road markings in the hall | #workshop-markings |
| picture not saved, did not save, render not saved, it didn't save, lost my render, output folder is empty, empty folder | #save-picture, #renders-folder |
| array, row of machines, several machines in a row, grid of pallets, copies in a circle, duplicate along a line, many copies, multiple copies, repeat | #pattern |
| car, truck, lorry, trailer, van, tyre, tire, wheels, steering, steer, axle, suspension, wishbone, strut, leaf spring, kingpin, Ackermann, drive a car, rolling wheels | #vehicles-on-wheels |
| vehicle preset, frvehicle, same truck again, reuse a set-up, use on another model, top speed of a vehicle | #vehicle-presets |
| crab, crab steering, all-wheel steering, drive the crane, mobile crane on the road, travel position, all-terrain crane drives, road mode | #crane-road |
| idler, idler gives way, track adjuster, tension the track, grease cylinder, loose track, slack track | #track-tension |
| drives over a stone, climbs a stone | #track-stones |
| crawler, crawler machine, bogie, bogies, track frame, tracked vehicle, trencher, tilting tracks, tracks follow the ground, uneven ground, beach, machine on tracks | #track-sets |
| make the wheels turn when the car drives, wheels turn, wheels roll, rolling wheels, spinning wheels, front wheels steer, wheels slip, wheels slide, steer along a path | #vehicle-drive |
| springs, suspension on a drive, bumps, bumpy ground, rough deck, ramp, nose down, braking, leaning in a bend, body roll, bouncing, load on the truck, soft springs, stabiliser, crest | #vehicle-ride |
| disk full, no room, not enough space, hard drive full, video does not play, video broken, broken video, cut off frame, corrupt video | #queue |
| pothole, potholes, hole in the road, rut, ruts, wheel tracks, muddy track, rough road, bumpy road, uneven ground, dirt road | #bumps-ruts |
| speed bump, speed hump, sleeping policeman, drempel, kerbstone, curb stone, cable ramp | #speed-bumps |
| follow the road, stay in lane, traffic, drive on the road, take the roundabout, choose which way out of a roundabout, turn left at the crossing, ford | #drive-road |
| path, route, drive over, let a truck drive, vehicle, forklift, moves along a line, follow a path, waypoints | #drive-path |
| drive myself, arrow keys, keyboard, steer it, at the wheel, game, chase camera, drive with the keys, record a drive | #drive-live |
| game controller, gamepad, joypad, joystick, xbox, stick, trigger, controller settings, dead zone, steering wheel, pedals, stick drift, turns by itself, the stick turns the car while I hold nothing | #drive-controller |
| test track, drive ground, try a car, try the controller, play, driving game, parking, cones, figure of eight, start driving | #test-drive |
| take, takes, second try, drive again, do it again, redo a stretch, re-drive | #drive-takes |
| drive step, how long does the drive take, length of the drive, play the drive | #drive-step |
| headlights, headlamps, indicators, blinkers, beacon, flashing light, brake lights, navigation lights, side lights, truck lights, car lights at night | #vehicle-lamps |
| keyframe, keyframes, diamond, diamonds, key pose, pose to pose, drag a key, States, move a pose in time | #keys-on-the-time-line |
| ball joint, ball and socket, spherical joint, tow hook, universal joint, cardan, Hooke's joint, propeller shaft, screw, spindle, lead screw, nut, thread, pitch, jack, vice, cylindrical joint, quill, planar joint, slides on a table, pin in a slot, slotted link, latch | #ready-joints |
| cam, camshaft, follower, tappet, valve, dwell, Geneva wheel, Maltese cross, indexing, latch, planetary gear, epicyclic, planet carrier, sun gear, ring gear, differential, end stop, two inputs | #follow-curve |
| a joint that stops at its limit | #follow-curve |
| sun position, sun path, real sun, coordinates, latitude, longitude, map link, google maps, time zone, summer time, daylight saving, north, compass, shadow study, sunrise time, sunset time | #real-sun |
| weather of that day, weather forecast, wind report, wave forecast, MET Norway, past weather | #day-weather |
| underwater, under the sea, below the surface, thrusters from below, hull from below, diving, submerged camera, god rays, sun beams in the water, caustics, murky water, half in half out, split shot, look under water, underwater style, deep blue, turquoise water, clear water, harbour water | #under-water |
| under water sliders, more sunbeams, water colour greener or bluer, make the water bluer, make the water greener, less murky, brighter water, floating particles, reset the look under water | #under-water-sliders |
| light theme | #look |
| length on the reel | #lay-window |
| how do I make a lifting plan | #how-lifting-plan |
| a joint that stops at its limit while the other goes on | #follow-curve |
| wire rope drum | #drums |
| crane in the hall | #overhead-crane |
| type the colours, colours in words | #looks-words |
| label arrow | #labels |
| free hdri | #poly-haven |
| render the place before the machine is imported | #surroundings-first |
| make hills | #terrain-brushes |
| drive into the water, how deep can the machine go, wet tracks | #drive-into-sea |
| cable run | #cable-run |
| landfall | #cable-run |
| open pit | #cable-run |
| smallest bend | #cable-run-tight |
| the bend is too tight for my cable guide | #cable-run-tight |
| turn on the spot | #cable-run-tight |
| dig, digging, trench, trencher, excavate, excavator, bucket, sand, soil, earth, mud, clay, gravel, plough, plow, dredge, dredging, furrow, tracks in the sand, ruts | #live-ground |
| wet sand, kind of soil, hard ground, rock below, trench fills up again, backfill, soil falls back | #live-ground-soil |
| add to the animation, film without typing numbers, make a film with clicks, pose on the time line, Add here | #add-to-the-animation |
| pale paint, paint looks pale, washed out, faded, wrong colour in the render, old colours, agx, khronos, tone mapping, colour view | #true-colours |
| google maps, openstreetmap, osm, map link, coordinates, latitude, longitude, real location, real site, my town, city, terrain from a map, height data, satellite, village, dutch coast, beach, tide, NAP | #real-place |
| map credit, copyright line in the picture, line at the top of my picture, contributors | #real-place-credits |
| many buildings make the project slow | #many-buildings |
| small line about openstreetmap in my picture | #real-place-credits |
| parked cars and lamps along the streets of a real place, parked cars, street lamps, traffic signs, ditches, orchards, crops, farm tracks | #real-place-things |
| keep the cable tight when sheaves move, winch payout over moving sheaves | #moving-cable |
| floor wear follows the machine, floor wear after placing a machine | #workshop-machine |
| send a draft to a customer, draft nobody can reuse, mark a picture as a draft, mark a video as a draft | #how-draft-watermark |
| 360° photo in Background & surroundings, 360° photo option | #surroundings |
| bury a cable, burial, trench, slot, cable into the ground, underground cable, lay cables on land, land cable, data cable, fibre, plough, cable guide | #ground-cables |
| not all my steps show on the time line, make the time line higher, time line too low, time line is too small | #more-rows |
| saved scene in a film, visibility set in a film, label during one step, move the music, picture on the time line, title card on the time line | #scenes-and-music-on-the-time-line |
| the wheels seem to turn backwards in my film | #drive-blur |
| lorry, articulated truck, hitch, tow, fifth wheel, king pin, drawbar | #trailers |
| pick up a trailer, drop a trailer | #trailer-fetch |
| rear steering, steer the back axles, crab | #trailer-steer |
| reverse a truck, dock, loading bay, parking a trailer | #trailer-back-in |
| loader crane, knuckle boom, lorry crane, HIAB, unload, crane on a truck, offload, legs, outriggers | #truck-crane |
| swept path, turning space, does it fit round the corner, transport check | #trailer-room |
| how much room does the transport need | #trailer-room |
| how far can a joint go before it hits something | #joint-limits |
| cross section of the ground, cutaway of the soil, look under the ground, inside the trench, burial depth, depth of burial, how deep is the cable, how deep the cable lies, show the depth of the cable, cable in the ground, underground, depth line, depth scale | #look-into-the-ground |
| soil layers, strata, ground layers, earth layers, ground water, water table, geology | #look-into-the-ground-layers |
| change the colours of the marks in the ground, ground mark colours, depth line colour, change ground mark colours, colours of the marks in the ground | #look-into-the-ground-marks |
| dust, dust cloud, dust behind the machine, crumbs, clods, lumps, tread print, track print, ground water, wet ground, turbid water, murky water, cloud of sand, stirred up, visibility under water | #live-ground-look |
| spmt, modular transporter, self-propelled, transporter, heavy haul, move a ship section, many wheels, axle lines, load-out, load onto a barge | #heavy-transporters |
| put my machine on a transporter, stool, saddle, cradle, lashing, chain down, tie down, centre of gravity, tonnes per line, supports under a load, monopile, transformer transport | #carry-my-model |
| supports by hand, stacked blocks, timber stack, crib, concrete block, HEB beam, size of a stool, material of a support, load on each support, automatic again | #supports-by-hand |
| car, truck, lorry, van, trailer | #add-vehicles |
| put a truck beside the machine | #add-vehicles |
| side door, truck door, truck window, serving hatch, awning, market truck, sliding door of a truck | #truck-doors |
| put a trailer behind my truck, how wide a road does a truck with a trailer need, truck with a trailer, truck and trailer, semi-trailer truck, articulated lorry, artic, tractor unit, change the trailer, hang a trailer on, combination, turning circle of a truck, oplegger, vrachtwagen met oplegger, Sattelzug, Auflieger | #truck-and-trailer |
| put a train together, make a goods train, add a wagon to a train, random train, container train, ready-made train, put a train on the track, locomotive with wagons, railway wagons in a yard, freight train, passenger train, trein samenstellen, goederentrein, wagons, Zug zusammenstellen, Güterzug, Rangierbahnhof | #trains |
| train, goods train, locomotive, animate a train, train animation, trein, Zug, bogies turn, set the points, turnout position | #train-drive |
| shunt a wagon, couple, uncouple, train jobs, siding, load a wagon, open train doors, pantograph, rangeren, aankoppelen, Rangieren, Stromabnehmer | #train-work |
| gantry crane on rails, portal crane on rails, rail crane, machine on rails, kraan op rails, Kran auf Schienen | #train-own |
| save my own truck, my own vehicle, keep a vehicle, save as mine, vehicle library, ready-made truck, frvehicle | #own-vehicles |
| traffic, traffic on the road, cars on the road, traffic jam, parked cars, car park, parking bays | #many-vehicles |
| why is the sand wet, wet sand, surf, breaking waves, breakers, swash, wash, waves on the shore, waves run up, branding, nat zand, golven op het strand | #beach-waves |
| lift cables, hoist a cable, cable rack, cable over the machine, quadrant, crane lays a cable, slings on a cable, cable grip, load the machine | #cable-lift |
| moor, berth, dock a ship, come alongside, crew transfer, bump and jump, tug and barge, towing, tow rope, station keeping, DP | #ready-manoeuvres |
| sail a boat, steer a ship, ship along a line, captain, boat driving, manoeuvre | #drive-ship |
| Claude, Claude Desktop, ChatGPT, artificial intelligence, assistant, chatbot, MCP, AI helper, connect an AI, let AI in | #ai-apps |
| customer does not want AI, confidential model, privacy, secret model, no AI, AI permission, what does the AI see, NDA | #ai-level |
| put a bus in the scene | #buses |
