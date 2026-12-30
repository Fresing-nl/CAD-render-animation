# 1024i – Offshore production ship | drawing reference for 0890e3

## What would fail first

**A turret through solid steel.** O · The ship to compare has yet to be built. The starting type in `core/boats/designs/production_ship.py:5–8` on detached `claude/trusting-clarke-1jattx` at `ef3886b3e` specifies an open deck and a single block 0.52 L long and 26 m high. W · At L = 285 m that is 148.2 m. If centred, its bow face is x = +74.1 m. A 20 m well at one quarter of L from the bow (x = +71.25) would put **12,850 mm** of its diameter under that block. With an uncut 29 m deep hull the riser path also crosses both deck and bottom. Cut a well, reserve a full-height clear bay and split the plant. This is a layout calculation, not a clash reported on a finished mesh.

**A rigid connection across a turning joint.** W · With anchor legs held on the seabed, a pipe fixed to both sides of the bearing tears away at the first change of heading. At radius 4 m the ends separate by 8 |sin(heading change / 2)| m, up to 8,000 mm at half a turn. Carry fluids through coaxial swivels, signals through rotary connections. Give each side its own supports. On a spread-moored alternative keep the risers on the side and remove the free turn.

**A floating factory with no load path.** G · Put heavy drums over real cross-frames. Show the saddle, skid, beam, stool and deep hull web in that order. Weigh permanent plant at its installed centre once and liquid at its changing tank centre. Filling a tank must change immersion without moving the installed plant relative to the deck.

O = opened and read or seen. S = search result only. W = worked out from stated inputs. G = guess for the drawing, including proposed dimensions and motion, never an operating limit.

O · Read both cutter reports, `tasks/0890_page/e3/texts.json`, the earlier 1024a differences, `tasks/0890/REF-ships.md` and `tasks/layout/0890e2.md`. The round-two cutter is the detail target. Keep the rope in the groove, give it a dead end, lead pipes into ports and keep moving parts when simplifying. There is no production ship entry to remeasure in `tasks/1023/FOUND-first.md`.

O · On that detached copy, `tasks/0890_page/e3/img/c/` side and above show uninterrupted sight lines between separate machines. Near and reeving show the open cheek, individual grooves and rope disappearing round a wheel. Valve and console show flanged joints, a wheel with stem, and live-looking displays at eye level. Use that detail at **3 m**, leave a readable route at **15 m**, show the watchkeeper a real working view from the control room. At distance leave sky between the tower, swivel, crane tips, exhausts and house. O · `SHIP-API.md` gives 400,000 / 80,000 / 8,000 / 400 triangles for the four levels. The cutter report records 187,541 / 56,940 / 5,875 / 396 maxima. G · Reuse units. Keep long rope spans, bearing, hook and active hose at Light, merge gratings and small tube banks. Far needs a raked flare and stepped skyline even if the floors go.

## Size before style

O · Published dimensions in metres. Storage in barrels. W · L/B at right. Names identify evidence only. Use no real name, lettering, badge or complete maker layout on the model.

|Reference|Length × beam × moulded depth|Draught|What actually went on it|L/B|
|---|---|---|---|---|
|Small · [Petrojarl I conversion](https://deltamarin.com/app/uploads/pregenerate_pdf/petrojarl-i-conversion.pdf), [2015 sheet p2](https://www.slideshare.net/slideshow/petrojarl-1-fact-sheet-hr-petrojarl-i/49891453)|215.25 overall × 32.01 × unlisted|12|180,000, turret, nine riser slots, 68 people|6.72|
|Middle · [Glen Lyon operator](https://www.bp.com/en-GB/press-and-publications/press-releases/new-glen-lyon-fpso-sets-sail-for-west-of-shetland), [project account](https://www.offshore-technology.com/projects/quad-204-project-north-sea/)|270 reported length × 52 × unlisted|14–20 operating in project account|800,000 and 130,000 barrels of oil per day per operator. Project account gives 125 people but a different storage figure. Prefer the operator.|5.19|
|Large · [Atlanta sheet p2](https://www.yinson-production.com/wp-content/uploads/our-business/pdf/Vessel_Brochure_FPSO_Atlanta_R1.pdf)|322 overall × 56 × 29.5|20.5 summer|1,200,000, four centre and eight side tanks, 20 spread lines, stern tandem export, 50,000 barrels of oil per day|5.75|

W · More storage need not mean more separator trains. An extra 52 m and 400,000 barrels in the last pair go with **less** daily oil production. O · For complete sections see A and K below. The earlier 270/287 length and 21.7 draught in the notes are not a single confirmed set of operating dimensions. The small reference exceeds the starting type's 6.2 slenderness limit. At 215.25 that limit needs at least 34.72 m beam. G · Use 35 for a constrained small drawing and call it a variant. For an exact small outline keep 32.01 and flag the fit.

## Evidence key for the drawing

O · Opened documents, including extracted text and drawing labels. Facts below are tied to the indicated section. Geometry inferred from these is G unless marked W.

- **A** · [Anasuria design details](https://werf-gusto.com/wp-content/uploads/2021/11/FPSO-Anasuria.pdf), Vessel, Topside Facilities, Mooring System and Product Export. 234.2 × 44.8 × 23.8, T 16.7. Seven centre cargo tanks, two slops, wing ballast, submerged pumps. Three-stage separation, water hydrocyclones, gas compression and drying, seawater injection. Aft refuge and helicopter deck. Main bearing about 7 m above keel, radial restraint at deck. Up to 14 risers. Two retrieval reels aft.
- **T** · [Terra Nova cutaway and equipment schedule](https://www.modec.com/project/sofec/pdf/Terra-Nova-Spec-Sheet.pdf), Internal Disconnectable Turret. Three groups of three legs, 17 × 8 m spider buoy, upper roller bearing and **18** lower bearing segments, power and optical paths. This reverses A's bearing choice. Use one system throughout.
- **S** · [Bacalhau mooring sheet](https://www.modec.com/project/sofec/pdf/Bacalhau-Spec-Sheet.pdf), four groups of five, chain and polyester to suction piles, production and service risers, spares and umbilicals. [Winches and fairleads](https://www.macgregor.com/globalassets/picturepark/imported-assets/81909.pdf) describes chain jacks. [Ghana example](https://www.yinson-production.com/wp-content/uploads/our-business/pdf/Vessel_Brochure_FPSO_JAK_R1.pdf) has 12 spread points and a **bow** hose wheel. Do not assume every spread unit exports aft.
- **D** · [UKOOA design guidance](https://files.engineering.com/files/fbe27fa0-6563-452c-afb7-4bd878c38b2c/UKOOA_FPSO_Design_Guidance_Notes_2002.pdf) §§1.3.2–6, 2.9.1. Forward turret favours natural turning. Near-midships can require heading thrust. Converted tankers often retain aft quarters. Flare opposite quarters. Check wind, hot exhaust and helicopter approaches. Raised production deck, typically 2.5 m in this note. Historical layout guidance only.
- **L** · [Barossa FEED, Topsides Layout key plan](http://static.conocophillips.com/files/resources/fpso-presentation-technipfmc-shi.pdf). Six central walkway bays, eight modules per side, power aft, separators and compression further forward, flare knockout drum by forward end. Concept drawing for gas service. Use its grouping logic only.
- **M** · [Terminal handbook rev 9](https://www.inpex.com.au/media/z3ebifhv/offshore-terminal-handbook-rev-9-march-2026.pdf) §§3.4, 6.3 and arrangement C.16. Condensate example. Stern hawser, load sensing hook, messenger and pick-up. Separate starboard floating hose to tanker starboard midships, emergency release valves, CCTV and control-room shutdown.
- **C** · [Pedestal crane sheet](https://kenzfigee.com/wp-content/uploads/2022/10/P324_TS.pdf) lines 5–10, 94–105. Hydraulic lattice crane, main 2/3/4 falls, auxiliary one, boom two sets of six. G · The sheave paths below are a proposed arrangement.
- **H** · [CAP 437](https://www.caa.co.uk/media/3ccjonps/cap437-standards-for-offshore-helicopter-landing-areas-edition-9-amendm-1.pdf) §§3.50–55 on nets, access and monitors. [Offshore free-fall davits](https://www.palfingermarine.com/en/boats-and-davits/davits/free-fall-lifeboat-davits) includes multiple-boat installations.
- **F** · Films via opened transcripts only. [Recovery and yard work](https://www.youtube.com/watch?v=ATU458IJ1uY) distinguishes anchors, flowlines, cables and midwater arches recovered separately. [Process walkthrough](https://www.youtube.com/watch?v=iscC_Cw9JhU) follows the mixed stream to separation and water treatment. No frame dimensions inferred.
- **K** · S · [Skarv hull](https://www.offshore-technology.com/projects/skarv/) 292 × 50.6 × 29. O · [Aoka Mizu data](https://www.bluewater.com/wp-content/uploads/2019/06/AokaMizu_FPSO.pdf) 248.12 × 42 × 21.2, T 14.9. Exportable crude 95,000 m³.

W · Cross-check the scale on picture 02 below. At 900 px wide the hull runs approximately x 215–797, so 292/582 ≈ 0.50 m/px. About 200 px from aft deck to flare tip gives **100 m**, the stern wheel about 20 px gives **10 m**. The round helideck projects about 70 px across the view, roughly **35 m** including edge structure. In 08 the pale roll stands about 80 px high against about 355 px of transom. Using full beam gives 42 × 80/355 ≈ **9.5 m**. Perspective, the narrower transom and the cover limit precision. G · Use a roughly 10 m wheel, avoid scaling it like a small winch.

## Set out the middle drawing first

G · All following dimensions and counts are **drawing guesses** unless identified O or W. Take the cited source as evidence for the feature only. Coordinates here in m follow `SHIP-API.md` (+x forward, +y port, sea z = 0). Use **h** for height above main deck. Set L = 270, B = 52, depth = 27, T = 18, so z = h + 9. Bow +135. This combines features from several ships. No stability, process, lifting or escape certification.

|From aft to forward, x|Port|Centre|Starboard|
|---|---|---|---|
|−135 to −116|Stores and recovery winch|Hawser lead|Reel, chute, hose|
|−112 to −84|High helideck, escape station below|Refuge and control room|Escape station and rescue boat|
|−84 to −76|Open muster route|Screen, protected crossing|Laydown access|
|−76 to −54 · 1|Electrical room and workshop|Services start|Generators and uptake|
|−54 to −32 · 2|Seawater lift, filters, injection|Service bridge|Cooling, heat and air|
|−32 to −10 · 3|Produced water cleanup|Drain risers|Final oil separation and metering|
|−10 to +12 · 4|Second-stage separator and heater|Oil crossover|Gas drying and export|
|+12 to +34 · 5|First-stage separator and test vessel|Feed split|Scrubbers and compressors|
|+34 to +56 · 6|Inlet manifold and chemicals|Relief header|Flare knockout and closed drains|
|+56 to +100|Access around well|Turret x +79|Return pipe bridge|
|+100 to +135|Handling gear|Flare foot x +114|Fire main and foredeck|

G · Each 22 m bay holds a 20 × 14 m frame at y = ±12. Inner edge |y| = 5, outer 19. Centre rack width 8. Keep the 1 m gaps for inspection, cross them with supported spools. Outer walks between |y| 19 and 21. Cranes at (−34,+23.5), (+26,−23.5). Floors h 4, 10, 16, local roofs 22. Leave open sky over the biggest drums. Put tall process columns inboard, clear of the parked booms.

D + G · This aft-house arrangement keeps the biggest ignition source far from the refuge, with an open separation strip, shielded process face and inlets on the clean side. It does **not** guarantee clean air. A forward turret may point the bow into weather, so a bow flare can blow back along the ship. Show wind across the deck for the default view. Check the same wind on cloth, plume and smoke. Avoid helicopter operations in the plume or during crane work. For a bow-house variant put the flare aft, reserve the turret **behind** the house, move intakes, boats and refuge together and keep the export path clear. Spread mooring holds a chosen heading, so select its orientation against the local wind before placing quarters.

### Build in this order

Numbers in **mm**. L × W × H unless Ø. Counts per middle ship unless “per” is stated. **N** = Normal and Close-up, **C** = extra Close-up. G · Painted welded marine steel throughout unless another material or joint is given. Grey zinc grating, yellow safety edges, dark treads and rubbed hand contact. Fresh paint except for wear named below. P numbers refer to the photo log.

|Row|Where and what to draw|Count|Level|Basis|
|---|---|---|---|---|
|01|Hull, 270000 × 52000 × 27000. Nearly parallel middle 165000, turn sides under on 4500 bilges. Taper last 45000 forward to a raked stem, close stern on a transom with 2500 corner radii. Dark red bottom.|1|N|P01,02,08,10|
|02|Raise bow deck 3800 over forward 32000. Flare plating out, curve shoulder back down, weld 1600 bulwark and triangular knees at 1800 pitch inside.|1 pair|N|P02,10|
|03|Round aft knuckles into an immersed flat run. Leave 19000 working length behind house, two 2200 deep boxed deck extensions on 4 tapered webs, clear centre chock.|2|N|P08|
|04|Shell bands 2600 high with 12000 staggered butt joints. Orange-red topside above 1300 dark boot band. Rust below scuppers and a green-brown tide stain within 450 of loaded water.|10 courses|N|P01,03|
|05|Cut through hull at (+79000,0), clear Ø20000, watertight inner wall to bottom, ring webs 1000 deep every 3200 tied into longitudinal girders. Continue deck around it.|1|N|A,T|
|06|Under plant x −76000 to +56000 place transverse tank boundaries at 22000 pitch, paired 17000-wide centre oil cells, wings to inner skin for ballast. Aft of cells split off two 4500-long slop wells. Close double bottom at 2200.|12 oil, 12 wing, 2 slop|N|A,Atlanta|
|07|Deck penetrations over cells, rust-edged Ø900 bolted covers on 250 coamings, Ø350 pump trunks to sump bell 250 above inner bottom. Tuck between support lines.|12 sets|C|A|
|08|Side scuppers 450 × 240 with sloped lips and 160 downpipes, worn draught ticks 280 high painted to curve of bow, middle and stern.|24 drains, 6 scales|C|P03,08|
|09|Foredeck towing leads, oval 1100 × 650 clear cast chocks recessed into cut rail, polished throats, paired Ø500 bitts on 2200 × 900 doublers in line behind.|2 sets|N|P10|
|10|Turret version. Earth-facing chain table Ø17600 × 1800 under keel, box spokes to Ø15000 cylinder through well. Three reinforced ears per sector outside riser bundle.|1 + 9 ears|N|A,T|
|11|Running ring centred 7000 above keel as in A. Stepped flanges projecting from both walls, common pitch Ø17400, captive axial rollers and upper radial guide shoes at deck. Leave a dark running seam.|2 levels|N|A|
|12|Nine black chain legs in fans at 0°, 120°, 240°, rays ±9° within each. Ø135 bar, 810 long alternating studless links near table, transition to dark continuous line far away. Lead through pivoted fairlead to pinned stopper.|3 × 3|N|T|
|13|End each leg at seabed padeye halfway down exposed collar of Ø5000 suction can, buried barrel, vent cap and two lifting eyes. Lay last chain length onto bed without a kink.|9|N|S,F|
|14|Route Ø350–500 dark flexible risers inside chain ring. Ø750 guide tubes on radius 4800, tapered 3500 bend stiffeners at bottom, split hang-off flanges on manifold floor. Cap spare guides.|10 active, 2 spare|N|A,S|
|15|Upper turret Ø17000 open ring floors at h 4500, 10000 and 15500 on eight 600 box posts. Segmented yellow rails, grating and grated stairs within circular limit.|3|N|T,P02|
|16|Central stack Ø3600 × 13500 above first floor, alternating deep drums and stainless joint bands. Fixed inner passages rise, rotating collars discharge radially into hull-supported frame above outer ring.|1 stack, 7 collars|N|A,T|
|17|Manifold deck, six Ø400 inlet elbows from hang-offs with isolation bodies, paired flange rings and actuators below inner paths. Return connections for gas, water and controls on opposite arc.|6 + 4|C|A,T|
|18|Ship-side pipe support, straddle on legs 24000 apart, bridge at h 21000. Hang outer swivel arms from it. Carry returned lines over swept floors then down stationary rack at x +60000.|1|N|T,P02|
|19|Turret pull-in gear, 2200 drum with cheek plates and geared end bolted to inner frame, wire through head wheel to removable pull-in line down spare tube. Pin hook when idle.|1|C|A|
|20|Spread alternative deletes 05 and 10–19. At four shoulders x ±96000 weld 16000 × 3200 deep chain shelves to side frames, with five separate Ø2600 fairlead wheels and stopper jaws per corner.|4 × 5|N|S|
|21|Route spread legs down and outward, 140 chain, socket, Ø240 polyester middle, socket, ground chain and pile. Group by corner, vary azimuth within each fan. Rubbed grey links only at jaws.|20|N|S|
|22|Spread riser balcony x −20000 to +34000 outside port side. Cantilever 4800 on deep gussets, slot Ø950 guide collars every 2200. Hang black risers with blue bend sleeves, elbows climb directly to inlet rack.|20 active, 4 capped|N|S,P03|
|23|Pair of hydraulic cylinders Ø340 with 1600 travel above chain jaw, sliding grip, lower fixed dog and guarded chain tail to pocket. Move portable unit between aligned sockets.|1 per group in service|C|S|
|24|Each process foundation, six tapered 1500 square stools over reinforced webs, shim plate and keeper, transverse 1200-deep girders to first floor at 4000. Leave visible light under plant.|72 stools|N|D,L,P07|
|25|Each 20000 × 14000 module, posts on three longitudinal stations and two sides, 550 I-sections. Tie at 6000 floor intervals, alternate Ø240 diagonals, small gusset plates at ends.|12 frames|N|L,P01|
|26|Recess 1200 × 3000 mesh panels into floor angles. Fit solid 8 plate drip trays with 120 lips under oily skids and 100 drain at low corner. Cut every pipe opening.|2–3 floors per frame|C|L,A|
|27|Centre pipe bridge, 8000 wide portal every 5500, paired 400 posts and 500 beams. Service walk on h 4000 with clear width 1800, pipes on h 7500, 11000 and 14500 tiers.|25 portals|N|L|
|28|Run six Ø300–650 silver or dull white mains low, four Ø200–450 gas lines middle, sloping Ø900 relief line high. Saddle shoes at portals, curved expansion offsets in free bays. Stop at connected branches.|11 runs|N|A,L|
|29|At module breaks add 1000 removable spool with two 65 flange rims, dark gasket line, bolts and drain boss. Cross on extended steel brackets, offset vertically to pass over occupied lane.|2–5 per bay|C|P01,L|
|30|Separate electrical route along outer rack edge. Twin perforated galvanized 600 × 120 trays, 1500 bracket pitch, 600 radius bends, black bundles drop to gland plates at local boxes.|2 trunks, 12 drops|C|A,T|
|31|Bay 1 port. Pale sealed electrical cabin 12500 × 7000 × 4600 on skid, raised thresholds, double outward doors, hooded intake away from plant, red exterior emergency stops.|1|N|L|
|32|Bay 1 starboard. Pair of 15000 × 5000 × 5200 lined turbine-generator enclosures, split panels and lifting lugs. Large filtered intake at aft end, alternator cables drop to 30.|2|N|L,Atlanta|
|33|Behind turbine ends, broad 2800 square insulated ducts turn up to paired Ø2300 dark stacks h 31000, braced collars, soot on lips and brown heat staining only high up.|2|N|P08,Atlanta|
|34|Service diesel on separate aft machinery flat, 5800 × 2400 × 2900 bed, flywheel housing to alternator, small day tank with bund, dedicated Ø400 silenced exhaust clear of air intakes.|1|C|Atlanta|
|35|Bay 2 port. Sea lift caissons Ø1200 through dedicated sleeves down to submerged strainers. Top motor and discharge elbow feed 7000-long duplex filters with bolted head doors.|2 trains|N|A|
|36|Same bay. Ø3200 × 18000 vertical deoxygenation vessel on skirt with two ring platforms, upper vent, lower suction drum and paired long multistage injection pumps.|1 + 2 pumps|N|A,K|
|37|Bay 2 starboard. Plate cooling packs, 4200 × 1600 × 2600 each, dark ribbed stack compressed between blue plates by eight tie rods. Four flanged ports split sea and closed circuits.|2|N|A,L|
|38|Beside coolers. Air compressor enclosure 3200 × 1800 × 2100, twin Ø700 dryer columns, Ø1400 vertical receiver, bottom drain and small brass relief valve. Bolt to common rails.|2 skids|C|A|
|39|Bay 3 port. Produced water drum Ø3200 × 10000, dished ends, two curved saddles. Three Ø1000 × 4200 hydrocyclone housings with clamp lids, reject and clean manifolds on opposite sides.|1 + 3|N|A|
|40|Bay 3 starboard. Final separator Ø3400 × 12000 on two saddles with boot sump below, low-pressure gas top, two liquid exits, inspection hatch and guarded level glass.|1|N|A|
|41|Under 40. Two motor-driven oil pumps on steel beds, Ø350 suction strainers, checks on rising discharges into parallel Ø300 meter runs with isolation at both ends. Provide drain to closed pot.|2|N|A,Atlanta|
|42|Bay 4 port. Intermediate separator Ø4000 × 14000 with domed ends along x on 900-high supports, banded insulated heater beside it, nozzle pair in and out at each end of heater.|1 pair|N|A|
|43|Bay 4 starboard. Drying contactor Ø2600 × 21000 on 3000 skirt in open floor cutouts, side reboiler Ø1400 × 5400, ring landings at nozzles, small rich and lean return lines.|1 train|N|A,L|
|44|Bay 5 port. High-pressure inlet separator Ø4400 × 16000 with torispherical heads, saddle centres 9500 apart. Shorter Ø2300 × 8000 test drum alongside on separate valved feed.|2 vessels|N|A,L|
|45|Bay 5 starboard. Two 13500 × 4900 compressor skids, barrel casing, horizontal drive, coupling guard, oil console and Ø2200 vertical suction scrubber with mesh pad access cover.|2|N|A,L|
|46|Above 45. Finned bundles 9000 × 5200 × 1200, two Ø3900 fan rings each, blades below wire mesh, header plugs exposed, V-braced support clear of motor lift.|2 banks|N|L,P07|
|47|Bay 6 port. Six Ø350 branch runs with block valves into twin Ø600 headers, one normal and one test. Pale 2000 cube chemical totes in containment, metering pumps to injection quills.|1 manifold, 3 totes|N|A,F|
|48|Bay 6 starboard. Relief knockout drum Ø4000 × 12000 with full-size top outlet and bottom liquid pumps. Lower closed drain receiver Ø2100 × 7000 on separate bed.|2 drums|N|L,D|
