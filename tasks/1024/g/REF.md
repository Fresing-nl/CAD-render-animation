# 1024g · Railway bridges and tunnels beside the real ones

## What cannot work as drawn

Detached `claude/determined-brown-3yiers` at `a047d7872`, for 0904i. O = opened (picture, document or source), W = worked out from it, S = search only, G = guess for drawing. Dimensions below the rail top are positive depths. B = `fresing_render/core/rail_bridge_shapes.py`, R = `rail_works.py` in the same folder. Measurements, no test run.

1. **Two trusses occupy the same steel at a pier.** W · Straight, level 120 m truss, span 60, clear ground well below. R378–396 puts the pier at 60. B51–54 leaves 20 mm either side, but B445–460,557 extends each bottom chord 250 mm past its node. At either truss face the two chords coincide from 59.770 to 60.230 m, **460 mm**. End floor beam flanges (340 wide along track, B463–465) also overlap by **300 mm**. Start from two bearing axes, draw the end steel inwards from the joint, keep a free gap through the full section.
2. **The load stops above the shoes.** W · Same span, B171–183,226–227,446–464,550–579. Let the top of the bearing be zero. Lower node +420 mm. The end floor beam bottom is +100 (1,350 − 1,250). Even that beam misses the shoe in plan at the pier (ends 190 mm from centre, top plate starts at 190). At ground step 0.5 m, node spacing between end floor beams of 59.375 m gives a chord width parameter of 456.73 mm. Chord bottom +191.6 (section up points sideways), side gusset bottom +164.2. No end stool carries the chord down. Draw an end diaphragm with a full-width sole plate on each shoe. Check the end seats too.
3. **Road clearance can read 24 mm too large.** W · Level plate girder, road at midspan. R163–174,399–406 uses the bottom flange. B307–308 adds a 24 mm thick plate centred 12 mm below it over 22–78% of beam length. Where the calculated air is exactly 4.700 m the drawing gives **4.676 m**. Take the lowest local steel including covers.

4. **Open deck timbers cut into their supports.** W · B369–391, R156–162,263. Set 54E1 rail (159 mm), timber girder. Beam top −429, nominal tie bottom −445 (−159 −10 −18 −260 +2), **16 mm inside** the flange, away from bevels. On the truss, stringer top −439 (B477–480), **6 mm** inside, with 16 at floor beams where a tie crosses one. Tie top −189 leaves 2 mm to the seat plate at −187. Either detail a real housing in the timber or stack from one seat datum.
5. **The requested pitch can conceal a much bigger unsupported span.** W · R378–396, R `problems`, B24–28,313. Take a 60 m girder, 20 m pitch. Give `supports` a no-pier interval 5–55. Trial piers 20 and 40 move to 3.399 and 56.601, both discarded by the 5 m end rule. One 60 m bay remains against the kind's 40 m maximum, still drawn with 20/11 = 1.82 m webs. Validate every actual bay after avoidance, then recalculate soffit and headroom. Even without an obstacle B197–198 omits the entire pier including bearings if ground averages less than 400 mm below its cap. At 500 mm under the beam this leaves 500 mm of air.
6. **Access hardware ends in space.** W · Straight girder walk B404–427. Relative to grating datum, panel −34…−2 mm, bracket top −40, **6 mm gap**. Post base −120…−104 ends **64 mm below** the upright edge at −40. Posts spaced about 1,900 do not all land on 1,500 brackets. Give them a continuous outer channel. At both tunnel mouths the three cable runs and handrail end at the inside face of the portal (575 mm inside the work at 0.5 m ground step, R43–45, `rail_tunnel_shapes.py` 68–97). No return, downlead or level escape path is drawn there. The first clamp centre at 800 leaves 225 mm to the open ends.

7. W · The **two tracks need their own seat heights**. R77–116 accepts a second track 4 m away and 0.40 m higher and stores the lower level for both. R125–151 and B378–390 translate ties sideways only. On a level NL timber bridge the upper rail foot at +241 mm lies **410 mm above** its plate at −169 mm, including the nominal 10 mm pad allowance. Add separate stepped stringers with their own cross seats or reject unequal decks. Preserve lane-specific gauge and rail height too.

### Known wire issue, and where else to look

O · [1007g](../../1007/g/REVIEW-2nd.md) first, then 0904g report, page, WORKS-API and REF-track §7 on the detached revision. The earlier 3 km line, six misplaced posts, high Dutch overlap, bank issue after dragging, deferred movable spans and crane are **prior work**, excluded from the new fault count. No `tasks/1023/FOUND-first.md` available at the first push. The checks here use the geometry directly. The branch has static works only. No moving joint exists to exercise.

W · Companion 0904f `2282de379`, `core/rail_wire_types.py` 31–106, `rail_wire.py` 32,583 and `rail_wire_parts.py` 134–148,472–499. Repeat by laying a normal support section over a straight single 2.90 m half-bore, crown 6.20 (R181–192). Heights in m above level rails. Last column is **intrusion above even the crown** at the support, before wire radius, insulation or electrical margin. Negative means spare there only.

|Line|Contact|Highest running wire centre|Post offset|Excess|
|---|---:|---:|---:|---:|
|nl_portal, nl_old|5.50 ×2|7.10|3.10|+0.90|
|de_main|5.50|7.10|3.10|+0.90|
|nl_fast, fr_main|5.50|6.90|3.10|+0.70|
|be_main|5.30 ×2 + helper|6.95|3.10|+0.75|
|uk_main|4.70|6.00|3.10|−0.20|
|us_main|6.70|8.10|3.10|+1.90|
|plain|5.50|7.00|3.10|+0.80|
|tram_arm, tram_ropes|5.50|5.50|2.10 / 4.20|−0.70|

W · The UK raised intermediate adds 0.50, so **+300 mm**. A UK beam where used starts at 6.42. Even the inner tram post at y = 2.10 hits the arch. The smooth upper bound at y is 2.4 + 3.8√(1 − (y/2.9)²), only 5.02 there against 6.50 post top. Check the actual 24 facets, both tracks at their own offsets, cant, curve throw, both ends of each overlap, feeder, fittings and swept pantograph. `third_open` and `third_covered` have no roof wire. On 1,435 gauge their nominal centres sit 1,122.5 and 1,417.5 mm out. A timber girder walk starts at 1,480, leaving just **62.5 mm from covered rail centre** before allowing for hood and edge. Reserve the entire section, choose the safe side for egress. With no power system omit electrical kit.

**Also check a lower electrified railway.** W · R25,336–355,399–406 and `blender/rail_works.py` 59. Cross a level lower track at right angles under the middle of a concrete span with soffit at +6.00 m. The existing 1007g table notes this allowance. The three sampled strips at −2.20, 0 and +2.20 all use rail top, so the calculated deficit is zero. At an ordinary Dutch wire support centred on the crossing the bearer would be **1.10 m into the span**. Even the US contact centre would be **700 mm in**. Keep the lower line's actual supports and wire profile in the crossing section as well as the upper line's equipment.

**The short truss has a lower ceiling still.** The updated 1007g also reports a strike on a longer truss. Here even contact height is affected. W · B436–445,490–517, level 40 m single timber span, NL 54E1. Node −1.359 m, frame rise 7.00. The transverse I-beam underside is **5.491**, 9 mm below nominal Dutch contact centre even before the wire radius. The end frame centre is −1.359 + 0.94 × 7 = **5.221**, 279 mm below it. The 6.35 room variable cannot guarantee clearance. A roof clip alone cannot fix this. Raise the frame, use a genuinely open top with braced sides, or decline the combination.

O/W · [Low-profile conductor sheet](https://furrerfrey.ch/app/uploads/2026/08/FF_Factsheet_Deckenstromschiene_DSS_CR4_e_2026.pdf) identifies tunnels and moving bridges as applications. For a fixed bore take the feed through an isolator to insulated roof supports and a continuous contact face, return via bonded running rails. Transition before the obstruction, keep tension weights and ordinary overlaps outside. Support the truss run on cross frames. Keep the vehicle's required contact range and check electrical separation independently. A higher bore or an incompatible-pair warning is preferable to silently lowering an American freight wire. No claim of electrical approval.

### Opened evidence

These are links to the individual files. P01–31 are O, separate still photographs I looked at. These details establish appearance only. P21 is a drainage analogue. The drawings and film frames below are additional.

|Photo|Place or view|What survives at picture size|
|---|---|---|
|[P01](https://commons.wikimedia.org/wiki/File:PlateGirderBridgeUType.jpg)|Half-through railway|Low rust-red side plates, guard rails between running rails, ballast shoulders fan out before steel.|
|[P02](https://commons.wikimedia.org/wiki/File:RRTrussBridgeSideView.jpg)|Through truss, side|End posts slope, narrow lower walkway with much lighter posts, braced bays read through to the opposite face.|
|[P03](https://commons.wikimedia.org/wiki/File:Railroad_Truss_Drawbridge_across_Buffalo_Bayou_--_Houston.jpg)|Buffalo Bayou, approach|The wall of trees breaks exactly at the opening. A dark extra rail continues along the ballast shoulder.|
|[P04](https://commons.wikimedia.org/wiki/File:RhB_Ge_4-4_II_614_Glacier_Express_on_Landwasser_Viaduct.jpg)|Landwasser, Switzerland|Slender tapering piers follow a bend straight into a rock face. The rail edge is a hairline above the rings.|
|[P05](https://commons.wikimedia.org/wiki/File:Ribblehead_Viaduct_1.jpg)|Ribblehead, England|Long curved sequence with heavier pier breaks, low parapet and dark vertical marks on the face.|
|[P06](https://commons.wikimedia.org/wiki/File:G%C3%B6ltzschtalbr%C3%BCcke_Gr%C3%B6%C3%9Fenvergleich_mit_Auto.jpg)|Göltzsch, Germany|Stacked openings of different widths and bands across piers. Cars below show the true scale.|
|[P07](https://commons.wikimedia.org/wiki/File:Brunel%27s_railway_bridge_at_Maidenhead_from_the_Thames_Path_National_Trail%2C_geograph_5893373_by_Dave_Kelly.jpg)|Maidenhead, England|Very flat twin red rings, contrasting springing blocks, trees at the waterline and wires above.|
|[P08](https://commons.wikimedia.org/wiki/File:Glenfinnan_-_Arches.jpg)|Glenfinnan, Scotland|Broad pale continuous concrete arches with dark streaks and green at foot, no individual wedge blocks.|
|[P09](https://commons.wikimedia.org/wiki/File:Hell_Gate_Bridge_%28246687626%29.jpg)|Hell Gate, US|Two deep curved trussed ribs and a thin suspended deck, repeated vertical hangers, massive end towers.|
|[P10](https://commons.wikimedia.org/wiki/File:Boxcabs_under_the_wires_%28inside_the_bridge%29_%2851282999984%29.jpg)|Hell Gate, track level|High cross framing, wires under it, strong vertical shadows and much thinner services than the main members.|
|[P11](https://commons.wikimedia.org/wiki/File:HSL-Zuid_bij_Zoetermeer.jpg)|HSL-Zuid, Netherlands|Pale straight parapet band, thin rail, repeated supports, catenary arms, reeds and a ditch directly below.|
|[P12](https://commons.wikimedia.org/wiki/File:Oresundsbron_jarnvag_20140515_0252_%2814379975915%29.jpg)|Øresund, DK/SE, rail level|Road deck overhead, diagonals outside two side paths, centre concrete upstand, separate ballast beds and edge rails.|
|[P13](https://commons.wikimedia.org/wiki/File:De_Hef.jpg)|Rotterdam lift, open|Towers stay, approaches stop, shorter raised truss hangs high between. Top link distinct from moving span.|
|[P14](https://commons.wikimedia.org/wiki/File:Sporen_Hef.jpg)|Rotterdam, along deck|Narrow strips down the middle and sides, guard rails, cross members overhead, abrupt change of deck at the joint.|
|[P15](https://commons.wikimedia.org/wiki/File:De_Hef_below.jpg)|Rotterdam, underside|Rivet grids, gussets, underbracing, short railed ledges around masonry heads and a black-green tidal band.|
|[P16](https://commons.wikimedia.org/wiki/File:Arthur_Kill_Lift_Bridge_by_Dave_Frieder.jpg)|Arthur Kill lift, US|Two independent tower tops and an open waterway, no top link required for this silhouette.|
|[P17](https://commons.wikimedia.org/wiki/File:El_Ferdan_Railway_Bridge.jpg)|El Ferdan, Egypt|Two separate arms parked back along opposite banks. Each has a tall pivot region and a tapered nose.|
|[P18](https://commons.wikimedia.org/wiki/File:BNSF_Bridge_9.6_swing_span_turned.jpg)|BNSF 9.6, US|Open swing end seen beyond the fender line. Exposed end floor beam, gap to fixed approach and corner rails.|
|[P19](https://commons.wikimedia.org/wiki/File:Kinsol_trestle.jpg)|Kinsol, Canada|Timber forest below a slender continuous top through trees, deeper centre crossing.|
|[P20](https://commons.wikimedia.org/wiki/File:Kinsol-Trestle-Timbers.JPG)|Kinsol, close|Paired diagonal boards pass on opposite faces of uprights, horizontal ties in storeys, silver edges and dark cores.|
|[P21](https://commons.wikimedia.org/wiki/File:Feccia_Culvert_2011_SE.jpg)|Feccia, culvert analogy|Rows of exposed round pipe lips, eroded bed and silt. Hydraulic detail only, no railway loading inferred.|
|[P22](https://commons.wikimedia.org/wiki/File:BoxTunnelWest.jpg)|Box west, UK|Large projecting pale stones, deep dark rings, shoulder equipment and small people against a very tall opening.|
|[P23](https://commons.wikimedia.org/wiki/File:BoxTunnelEast.jpg)|Box east, UK|Same tunnel, dark plain ring, long retaining sides and a steep stair on the right, pale cabinets by track.|
|[P24](https://commons.wikimedia.org/wiki/File:Seikan_Tunnel_entrance_-_dual-gauge_track.jpg)|Seikan, Japan|Broad square concrete face, round opening, beam with insulators in front, dual gauge, fence, equipment and covered strips.|
|[P25](https://commons.wikimedia.org/wiki/File:Inside_seikan_tunnel.JPG)|Seikan, inside|Continuous side shelf with separate repeating white lamps, roof suspension silhouettes and dark longitudinal lines.|
|[P26](https://commons.wikimedia.org/wiki/File:WAB_Allmend_Lawinengalerie_Sommer.jpg)|Wengernalp, Switzerland|Open downhill edge, narrow uprights, tilted roof, high fence above, signal at opening, wires under roof.|
|[P27](https://commons.wikimedia.org/wiki/File:BNSF_Scenic-Sub-1700-Cascade-Tunnel.jpg)|Cascade, US, plant end|Hut joins portal, freestanding signal, two small warning groups, square concrete face with staining.|
|[P28](https://commons.wikimedia.org/wiki/File:Cascade_Tunnel.jpg)|Cascade, same plant|Red and white door part across the bore, service building and large duct beside it.|
|[P29](https://commons.wikimedia.org/wiki/File:CascadeTunnelWestPortal.jpg)|Cascade, other end|Curved single line, poles, graffiti on a wing, trackside barrier, gravel and thick trees.|
|[P30](https://commons.wikimedia.org/wiki/File:Nordportal_Gotthard-Basistunnel.jpg)|Gotthard base, north|Portal sits low in a wide engineered apron with parallel approach routes, roads and planted slopes.|
|[P31](https://commons.wikimedia.org/wiki/File:AlpTransit_NEAT_-_Gleisarbeiten_-_Baustelle_Erstfeld_UR_%2822010895298%29.jpg)|Gotthard works, Erstfeld|Trackwork beside a fenced service lane with vans, overhead supports and work areas.|

**Drawings, manual, sheet and film**

- O · D1 [stay seat](https://commons.wikimedia.org/wiki/File:Kabelf%C3%A4ste.jpg) and D2 [anchor pier](https://commons.wikimedia.org/wiki/File:Anchor_pier.jpg). Inclined ducts buried in a shaped block, force carried below the deck, no cables ending on the parapet. D3 [Box longitudinal drawing](https://commons.wikimedia.org/wiki/File:Network_Rail_Virtual_Archive_Box_Tunnel.jpg) shows shafts and ground profile above the grade.
- O · M [Railroad Bridge Inspection Manual, April 2012](https://portal.ct.gov/dot/-/media/dot/publications/railroadbridgeinspectionmanualpdf.pdf) §§6.1.2, 6.2.6.2–5, 6.2.7–8. Tie plates on timber directly on steel, pivot versus rim machines, wedges, miter rails, level lift, locks, braking and inspector access. H [Half-through bridges](https://steelconstruction.info/sectors/bridges/half-through-bridges), particularly the alternating cross girders and stiffeners forming U frames to brace the top flange. E = conductor sheet above. S · [Chiltern portal design](https://learninglegacy.hs2.org.uk/document/design-of-chiltern-tunnel-south-portal), porous extension for high speed. Slot sizes below are G.
- O · F1 [Landwasser flight](https://commons.wikimedia.org/wiki/File:Landwasserviadukt,_aerial_video.webm), sampled around 15, 45, 75 and 85 s. The train turns from open meadow to the wooded ledge, crosses the curved arches and disappears directly into rock. F2 [La Crosse swing crossing](https://commons.wikimedia.org/wiki/File:Barge_train_bridge_La_Crosse_swing_bridge.webm) at 0, 7, 14, 21 and 28 s. Tow passes beside the parked swing span and lit protection. The span is already open. F3 [Portage Lake lift](https://commons.wikimedia.org/wiki/File:Portage_Lake_Lift_Bridge_lift_video.webm) at 0, 60, 120, 180 and 240 s. Level rise between fixed towers, hold and return. Motion reference only, no claim of present rail service.
- O · Scale anchors from the opened articles, distinct from the example sizes below. [Landwasser](https://en.wikipedia.org/wiki/Landwasser_Viaduct) six limestone arches, 1901–02. [Göltzsch](https://en.wikipedia.org/wiki/G%C3%B6ltzsch_Viaduct) 1846–51. [Glenfinnan](https://en.wikipedia.org/wiki/Glenfinnan_Viaduct) 1897–1901. [Hell Gate](https://en.wikipedia.org/wiki/Hell_Gate_Bridge) through arch 310 m. [De Hef](https://en.wikipedia.org/wiki/De_Hef) built in 1927. [El Ferdan](https://en.wikipedia.org/wiki/El_Ferdan_Railway_Bridge) 340 m opening, exceptional twin swing. [Kinsol](https://en.wikipedia.org/wiki/Kinsol_Trestle) 44 m high, 188 m long overall. [Box](https://en.wikipedia.org/wiki/Box_Tunnel) completed 1841. [Gotthard base](https://en.wikipedia.org/wiki/Gotthard_Base_Tunnel) opened 2016.

### More opened close and approach views

|Photo|Place or view|What to draw|
|---|---|---|
|[P32](https://commons.wikimedia.org/wiki/File:PlateGirderUnderTracks.jpg)|Deck girder underside|Dark tops of bays and timber ends, light catches lower bracing and flange edges, rail posts bolted down outside.|
|[P33](https://commons.wikimedia.org/wiki/File:Expansion_bearing%2C_Metro_bridge%2C_Newcastle_-_geograph.org.uk_-_1584905.jpg)|Newcastle metro, expansion bearing|Deep gap at abutment, thin stack under end plate, staining just below the joint, screened upper edge.|
|[P34](https://commons.wikimedia.org/wiki/File:Pre-cast_concrete_box_culvert.jpg)|Precast box, road analogue|Rectangular barrel, splayed side walls and a pale apron of large angular stones that continues up both slopes.|
|[P35](https://commons.wikimedia.org/wiki/File:Clayton_Tunnel_%28north_entrance%29.jpg)|Clayton, UK|A pointed outer surround and a deep, differently shaped inner throat. Distinguish façade and bore.|
|[P36](https://commons.wikimedia.org/wiki/File:Hoosac_Tunnel_2024.jpg)|Hoosac, US|Stone wall tight against rock, slim coping and a wet ditch along the approach.|
|[P37](https://commons.wikimedia.org/wiki/File:Interior_view_of_Beacon_Street_subway%2C_1932.jpg)|Boston, Beacon Street, historical|Narrow cast side ledge follows curve, repeated wall recesses and bands across the soffit.|
|[P38](https://commons.wikimedia.org/wiki/File:Boston_-_Tremont_Street_Subway_-_20200108123639.jpg)|Boston, Tremont|Arched division between tracks with repeated openings, continuous cables, individual pools of light and marked concrete.|
|[P39](https://commons.wikimedia.org/wiki/File:S%C3%BCdportal_Blick_Norden_3.JPG)|Katzenberg south, Germany|Two raked concrete openings separated by a deep central wall, paved rescue approach and separate overhead supports.|
|[P40](https://commons.wikimedia.org/wiki/File:Nordportal_Katzenbergtunnel_mit_ICE.JPG)|Katzenberg north|Long shallow planted cutting, masts continue to the lip, pale end frame against trees.|
|[P41](https://commons.wikimedia.org/wiki/File:S%C3%BCdportal_Katzenbergtunnel_Blick_Basel.JPG)|Katzenberg approach|Long hard strip between tracks, gated cross access, nearby utility buildings and a road crossing above.|
|[P42](https://commons.wikimedia.org/wiki/File:TGV_TMST_3011-2_-_Sortie_Tunnel_sous_la_Manche_%C3%A0_Coquelles.jpg)|Coquelles, France|Multiple portals along one long pale face in a deep cut, parallel road and sloping banks.|
|[P43](https://commons.wikimedia.org/wiki/File:Image_Moffat_west2a.jpg)|Moffat, Colorado|Train fills much of the opening. Fence continues on the slope, projecting end piers and dark exhaust band.|

## Which family fits

**G · Visual selection ranges**, informed by the linked examples and M, not inventory statistics or structural limits. Country examples indicate a plausible setting. Use the actual longest clear bay after fitting the obstacles. In the bridge table S is clear span per opening, D is rail top down to low steel or arch soffit at crown, H is additional rise of truss, arch or tower where useful, all in metres. Choose a feasible depth within the range that grows with span. T = open timber ties, B = ballasted, F = direct fasteners on slab. Keep unpowered lines unwired. Dates describe the appearance of a build or reconstruction.

|Bridge|Setting and era|S / D, other sizes|Track and overhead support|Basis|
|---|---|---|---|---|
|01 Deck plate girders|US, DE, NL 1880–today|6–32 / 1–3.6|T or trough B, span across from banks or piers|P32, M|
|02 Half-through plate|UK, NL, DE 1890–today|10–38 / 0.9–1.6, side webs 1.4–3.4|B or F, independent portals clear of top flanges|P01, H|
|03 Pratt through|US, NL 1880–1950|32–90 / 1.3–2.4, H 7–13|T, later B, hang from transverse frames|P02–03, P14|
|04 Warren with verticals|NL, JP, DE 1920–today|35–105 / 1.5–2.6, H 8–15|B or F, under cross ties|P12, P16, M|
|05 Curved top truss|UK, DE 1860–1930|45–120 / 1.5–3, H 9–19|T or B, short roof hangers only where deep enough|P02, M, shape G|
|06 Stone arch|UK, CH 1840–1910|5–25 / 1.1–2.5, rise S/4–S/2|B, mast sockets in spandrel over piers|P04–05|
|07 Brick arch|UK, DE 1840–1910|4–20 / 1–2.4, rise S/5–S/2|B, wall brackets with backplates or independent poles|P06–07|
|08 Many-arch viaduct|CH, UK, DE 1840–1920|6–30 bays of 10–26 / 1.3–2.8|B, wider pier bays for masts, follow curve|P04–06, F1|
|09 Steel through arch|US, AU 1910–today|75–310 / 1.8–4, H ≈ S/5|B or T, cross beam suspensions, independent end portals|P09–10|
|10 Concrete arch|UK 1890–1920 solid, CH or ES 1950–today ribbed|12–35 solid or 45–180 rib / 1.4–4|B or F, posts on deck edge over supports|P08, open ribs G|
|11 Precast concrete beam|NL, JP, FR 1950–today|8–35 / 1.2–2.9|B or F, socket on extended diaphragm|P11, beam layout G|
|12 Prestressed box|NL, FR, JP 1970–today|25–70 / 2.1–5|B or F, edge base over web, barriers behind|P11, R, section G|
|13 Cable-stayed|DK/SE, CN 1990–today|150–500 / 3–10, tower above deck ≈ S/4|F or B, inner edge posts or suspend from upper deck|P12, D1–2|
|14 Vertical lift|NL, US 1910–today|35–150 / 1.6–3.5, lift 10–40|T or F, unwired or isolatable rigid section on span|P13–16, F3, M, E|
|15 Centre swing|US, NL 1870–today|two arms of 15–75 / 1.4–3|T or F, normally unwired here, split supply if powered|P17–18, F2, M|
|16 Buried box or pipe|NL, UK, US any era, precast after 1950|0.6–5 / 1–3 incl. fill|ordinary B above, earth-founded poles to sides|P21, P34|
|17 Timber trestle|CA, US, AU 1870–1940 or heritage|3–7 per bent / 0.8–1.6|T, usually none, separate poles off timber|P19–20, M|

**G · Tunnel mouths.** S = clear width, H = clear crown above rail, D = length of treated entrance along track, C = cover above roof just behind it, in m. One track unless indicated. H must grow for the complete wire and train envelope. Take the twin bore option before widening a high-speed single arch.

|Mouth|Setting and era|S × H / D / C|Track and power|Basis|
|---|---|---|---|---|
|A Brick horseshoe|UK, BE, NL 1840–1910|5–6 × 5–6.5 / 0.8–3 / 2–15|B, steam or diesel, rigid roof retrofit if it fits|P23, P35, G material|
|B Dressed stone|UK, CH, US 1840–1910|5–6.5 × 5.5–7 / 1–4 / 3–25|B, none or short insulated arch hanger|P22, P36|
|C Concrete and wings|JP, DE, US 1920–today|8.5–11 × 6.5–8 twin track / 4–18 / 2–12|B or F, portal beam to roof droppers|P24–25, P27|
|D Rock ledge|CH, NO, CA 1880–today|5–7 × 5.5–8 / 1–6 / 5–40|B, none or anchors in sound inner lining|P04, F1, exposed cut G|
|E Sloping hood|DE, JP, UK 1990–today|7–10 × 7.5–10 per track / 15–100 / 0–10|F or B, external mast to roof-mounted registration|P39–40, Chiltern S|
|F Cut and cover|US, NL, FR 1900–today|9–12 × 5–7.5 two tracks / 10–50 / 1–5|F or B, third rail or rigid underside conductor|P37–38, P42|
|G Snow or rock gallery|CH, AT, JP 1900–today|5–7 × 5.8–8 / 20–200 / 0–2 cushion|B, downstands on uphill wall or soffit|P26|
|H Metro ramp|US, DE, NL 1890–today|8–11 × 4.8–6.5 two tracks / 80–350 open / 1–4 at lid|F, covered side rail or roof bar transitioning outdoors|P37–38, P41, ramp G|

## Beside our pictures

O · [0904g picture tool](https://github.com/Fresing-nl/CAD-render-animation/blob/a047d78722c7fa2795c87a71a7a0c08517f5d641/tasks/0904_page/g/make_pictures.py) in Blender 5.2.3, its ground, track, add, light and shot functions, outputs outside the repository. I opened the existing distant views and rendered nearer comparisons. Match by side and apparent distance. W · Camera distances below are to the named target. The real standpoints are estimates from framing, with no surveyed camera positions. Only the three fixed bridge forms and one bore profile exist here.

|View|Real|Ours and the visible difference|
|---|---|---|
|Far across valley|P02, P04, P08, P11|[Truss](https://github.com/Fresing-nl/CAD-render-animation/blob/a047d78722c7fa2795c87a71a7a0c08517f5d641/tasks/0904_page/g/img/truss_eye.jpg), [girder](https://github.com/Fresing-nl/CAD-render-animation/blob/a047d78722c7fa2795c87a71a7a0c08517f5d641/tasks/0904_page/g/img/girder_eye.jpg), [concrete](https://github.com/Fresing-nl/CAD-render-animation/blob/a047d78722c7fa2795c87a71a7a0c08517f5d641/tasks/0904_page/g/img/concrete_eye.jpg). Clear shapes and distinct pier finishes. Identical green open ground and blank skyline flatten the height. Put a ditch, tree group, water or road and its approach equipment in the same frame.|
|Far oblique approach|F1, P29, P40–42|[Mouth](https://github.com/Fresing-nl/CAD-render-animation/blob/a047d78722c7fa2795c87a71a7a0c08517f5d641/tasks/0904_page/g/img/tunnel_far.jpg). A single lip in smooth grass. The real cut extends well out in front, with an access route, rock, services or multiple mouths.|
|15 m, low three-quarter at first seat|P15, P32, P33|The girder stiffeners, truss gussets, sloped concrete web and shelf already read. The dark void at the ends lacks an inspection route. The three types share almost the same approach wall, almost no view of how water gets away.|
|15 m straight in|P22–24, P27, P36|Single brick shows a clean ring, end pilasters, cap and top rail. The unbroken central view through the hill is bright. On the photos a ditch, wall return, stair or signal leads into shadow before the ring.|
|3 m at the bearing|P15, P32–33|Single truss shows a dark gap between seat and steel. Girder and box each show two regular black pads and blank vertical concrete. Distinguish the fixed and sliding ends, give the inspector somewhere to stand, stain below the joint.|
|3 m at the reveal|P23–25, P36|Brick courses and clamps are clear but stop abruptly. The dark cable ends point out at the viewer. Carry them down to a chamber, turn the handrail and join the lip to a paved ledge.|
|Standing on each side walk|P02, P12, P14|The truss frames cast strong stripes, the girder shows timber ends and inner guard rails, concrete has a curb and ballast. Long smooth strips, no removable panels, no bay to step aside, no route off the ends. [Along our two tracks](https://github.com/Fresing-nl/CAD-render-animation/blob/a047d78722c7fa2795c87a71a7a0c08517f5d641/tasks/0904_page/g/img/truss_in.jpg) the guard rails end abruptly.|
|Standing inside|P25, P37–38|From the side of the brick bore the near handrail and cable supports disappear into black almost immediately. No lit markers, refuges or visible wall base path. Use a lamp rhythm and one lit recess to read distance on a fitted bore.|

W · Reframe in metres, x along, y left, z up. The 15 m bridge views use the page double track and valley, span setting 60 on truss, first end x = −50. Eye (x+12,−13,−2) towards (x,−4,−2). For close views use one straight track centred y = 0 from −140 to +140. Bridge rails z = 1.8. Aim at (x+0.875, bearing offset, rail z − under + 0.02) from (+2.4,+1.8,0) relative. Walk at x+5 and eye 1.6 above paths at y = 3.75, 1.86, 3.048 for truss, girder, concrete respectively. Brick hill rail z = 0.8, x = −45. Aim down track from x−15 at z = 2.8 or at jamb (x,2.9,2.4) from (x−2.4,4.7,2.4). Inside at (x+5,2.52,1.95), where the escape ledge should be. 28 mm lens outside, 22–23 mm walking.

## How it should work

**Follow one axle.** O/W · M, H, P01, P04–12, P19–20. Rail → clip and pad → tie → ballast in a drained trough, or square-cut timber seated on two longitudinal girders, or slab fastener directly into a plinth. On a through truss the intermediate stringers end at cross beams at panel nodes. Those feed both side frames and the end shoes. Lateral wind and braking need bracing and a restrained bearing line. A half-through girder has no roof ties, so keep its cross beam ends stiffly connected to the vertical stiffeners. A box feeds its webs through end diaphragms to bearings, cap and foundations. Allow expansion at the opposite end. Leave jacking flats clear to unload and slide out a bearing without demolishing the walk.

**Other load paths.** W · Masonry ring takes compression into broad springings and abutments resisting outward thrust. Keep fill and drainage behind the spandrels. Concrete deck arch columns stand on ribs. A through arch hangs cross beams from the ribs, with thrust taken by foundations or by a continuous tie on a tied version. Stay pairs lead from deck diaphragms to tower saddles or anchor boxes and back to side spans, tower foundations and end restraints. Trestle stringers land on caps over braced bents, with sills on firm footings. A buried pipe or box carries soil over its crown and bears on bedding. A gallery takes the uphill impact through a cushion and roof into the back wall and downhill columns. In a cut, show soil retained by the wall and a water outlet below the waterproofing. Keep unlined rock for a stable face, use mesh, bolts or a collar where fractured.

### Movable spans, if offered

O · M §§6.2.6.2–5 and F2–3. W/G · One possible machine of each kind. The two travel examples are checks on proposed envelopes, independent of the static defects above.

- **Tower drive lift.** Utility supply → switchgear and standby transfer → synchronised motors at both tower heads → brakes, reducers, pinions, sheave rims. Each corner rope rises from a socket on the end girder, over its own groove and vertically down to the guided weight. Guide shoes at four corners hold the span square. As it lifts by h, weights descend h. For a 20 m travel with 1.6 m sheave radius, 0/10/20 m means 0/6.25/12.5 radians and equal opposite weight travel. A 5 m high weight needs at least 26 m clear shaft for 500 mm at each limit. Include rope sockets, balance chains and the upper truss in the tower clearance. If the span top is 9 m above the seat, a fixed tie at 28 m penetrates it by **1 m** fully up. Allow ≥29.5 m here. Skew cut-out, slow limits, brakes, end buffers, centring pin then span locks. Air buffers cushion the last movement, separate from the drive.
- **Centre-bearing swing.** Utilities enter via the pivot to a geared motor, brake and pinion walking round a stationary rack. Central bearing takes dead weight when open, balance wheels run on a circular track. On closing, slow to the latch ramp, centre, drive end and centre wedges home, lower the miter rails and prove locks. On opening lift rails and withdraw wedges before rotating. A rim-bearing version spreads weight through a drum and wheel ring. Keep its central pin for guidance. For a 60 × 7 m moving rectangle, outer corner radius √(30² + 3.5²) = 30.203 m at **6.65°** from shut. A square approach face only 100 mm beyond the nominal end is fouled by **103 mm** before the bridge looks open. Check the entire 0–90° sweep including both walks, sockets, lamps and rail overhangs. Radius-cut ends or retract the interface, provide bridging rail ends. Keep vessels outside the moving envelope. Park the leaf along protected fenders with an open lock.
- **Both.** Track occupation and approach locking → rail signals at stop, train clear, gates closed and staff clear → isolate supply and prove movable conductor clear if fitted → unlock → open and secure → navigation clear. Reverse with waterway clear, prove seating, rail alignment, locks and power before releasing the train route. Keep fixed masts outside travel. No live continuous wire, rigid handrail or drain across a moving gap. Fixed and moving cable boxes need a travelling loop or rotary collector. Local grease/oil goes to bearings and enclosed reducers with drip trays. The selected electric drives need no hydraulic rams. Route collected water off motors and seats. From locked shore gate take stairs to guarded landings, then tower ladder to enclosed sheave platform or down to pivot ring. Isolate, support the leaf and restrain the weight, then use removable guards, lifting eyes and a maintenance beam for motor, shoe or rope replacement. Never use a hanging counterweight as the only support.

## Build list for 0904i, in order of visibility

G · All following build-row dimensions in **mm**, quantities, age treatments and finishes are proposed drawing values. O references support the form, W numbers refer to the sections above. N = Normal including silhouette and shadows. C = Close-up additions. Carry the N form through C. Quantities are per selected instance or per stated interval. Give each end its own condition. No lettering from the examples, maker shapes, names or badges.

|No.|Where the picture differs|Draw, attach and age it|Count|Level|Basis|
|---|---|---|---|---|---|
|01|Empty valley, river|Cut a 20,000 channel below the clear bay, bank slopes 1:2, dark silt at toe, pale gravel above water, 2,000 reed clumps rooted on shallows|1 channel, 3–9 clumps|N|P07,11|
|02|Road crossing lacks scale|Carry 2 × 3,250 asphalt lanes through, pale concrete 150 kerbs, steel barrier 750 on driven posts at 2,000, wheel-darkened lanes|1 road, 2 verges|N|P06,41|
|03|Yard under span|Set two sidings at 4,500 centres in dark crushed stone, 3,500 service strip alongside, dull grey wheel ruts. Keep supports out of both gauges|1 group|N|P31, G placement|
|04|Flat high speed viaduct|Precast pale I units 1,650 high, 600 flanges, 180 webs at 1,600 centres, cast into end diaphragms, dark joints|4–8 per bay|N|P11, G underside|
|05|Box has same rhythm as beams|Instead use continuous trapezoid 7,500 top, 4,000 sole, 2,600 deep increasing to 4,000 over supports, dark segment seams at 3,000|1 per deck|N|B79–107, P11|
|06|Missing half-through outline|Set two 2,400 × 20 outer webs with 500 × 35 flanges beside low trough. Connect 650 cross girders at 1,500 to 160 knee plates, faded blue with rusty feet|2 sides, U frame every 3,000|N|P01, H|
|07|One truss pattern|For Pratt keep paired 450 box chords, 300 verticals and 280 diagonals descending to centre, riveted gussets, smoke-grey steel, rusty lower seams|2 faces, 6–12 bays|N|P02, B554–591|
|08|Alternative open web|Warren uses 380 welded box diagonals in alternating triangles between 550 chords, 220 hangers over floor beams, faded green, chipped node corners|2 faces, 8–16 bays|N|P12,16, G sizing|
|09|Different skyline|Bow top rises from 3,500 at ends to 12,000 centre in straight 6,000 panels. Pair 500 built-up channels on gussets, oxide under peeling paint, raise ends if cross ties required|2 faces|N|M, P02, G profile|
|10|No masonry bay|Build pale 750 deep radial stone ring under compacted fill. Project spring course 120 onto battered 2,500 piers, dark intrados|1 per opening|N|P04–05|
|11|Brick version|Use 4 concentric 220 red brick rings bonded to full barrel, cream projecting 180 coping on 450 spandrels, lime blooms under joints|2 faces per barrel|N|P06–07|
|12|Repeated arches|Carry ring to ring on tapered stone shafts, 2,400 head to 3,600 base. Broaden every sixth to 4,500, stain below ledge, follow bend|6–30 bays|N|P04–05, F1|
|13|High steel arch|Two curved 2,500 deep latticed ribs on pinned end stools, 160 hangers on deck nodes every 6,000, dark red paint, faded crowns|2 ribs, paired hangers|N|P09–10|
|14|Concrete arch|Solid grey 1,200 barrel for short bay. For long bay use two 2,000 × 2,800 ribs cast into spring blocks and 850 uprights to deck every 7,000, wet bases|1 barrel or 2 ribs|N|P08, G rib variant|
|15|Wide navigation crossing|Pair tapered pale 5,000 tower legs either side of deck on common pile cap. Sheathed light 220 stays from internal anchors to deck webs at 10,000, grey boots|2 towers, 8–16 stays per fan|N|P12, D1–2|
|16|Lift silhouette|Build paired towers with four 800 lattice legs per tower on concrete seats. Set moving truss between guides, 3,000 deep cream motor rooms bolted on top, dark window band|2 towers, 1 leaf|N|P13,16, F3|
|17|Swing silhouette|Balance two 30,000 arms on 7,000 centre drum, lighter ends, dark green lower chord, treated timber fender noses fixed to separate dolphins, worn rub faces|1 turntable, 2 noses|N|P18, F2, M|
|18|Trestle through trees|350 square brown treated posts splayed under 400 × 500 caps at 4,500, two-level 100 × 280 X braces bolted on opposite sides, pale end grain|4–6 posts per bent|N|P19–20|
|19|Short brook gets full bridge|Set 2,000 × 1,600 clear grey box sections with 220 walls on gravel bed, 300 headwall, flared returns, silt stripe, wet stone outlet|1–3 cells|N|P21,34|
|20|Identical tunnel outlines|Brick horseshoe on short straight legs, 650 red ring with stepped header courses, 250 cap seated on headwall, soot fan only on exhaust route|2 mouths independently|N|P22–23,35, G brick|
|21|Stone surround|Rough grey 600 × 350 courses tied into rock, 900 deep wedge band with key proud 100, moss along cap, one side extended uphill|1 surround per end|N|P22,36|
|22|Concrete wings|Cast 500 thick pale walls returning 6,000 at 25° into cutting with 120 projecting cap. Form lines and runoff down outer corners|2 wings per end|N|P24,29|
|23|Rock opening|Break cliff edge in 500–2,000 angular beds outside gauge. Recess dark sprayed lining 1,200 into cut, bolt through fractured edges, wet seams|1 mouth, 8–16 facets|N|F1, P36, G|
|24|Fast line|Twin raked concrete hoods projecting 8,000 above toes, 600 wall, extend back along alignment. On porous version cast 1,200 × 3,000 roof slots, dirt on sills|2 tubes, 6–14 slots each|N|P39–40, Chiltern S|
|25|Urban shallow cover|Flat 900 concrete roof on 600 parallel walls, central 500 blade columns at 5,000 if wide. Black waterproof lip, streaked pale soffit|1 lid, 1 divider row|N|P37–38,42, G|
|26|Avalanche route|700 sloped grey slab keyed into uphill wall, 500 gravel cover retained at lip. Downhill posts 500 × 650 at 4,000 on continuous sill, chipped edges|1 roof, 5–50 openings|N|P26|
|27|Metro emerges|Lower 10,000 clear U trough between 600 concrete walls, top follows street, base follows rail. Dark joints each 8,000 and mesh coping bolted outside|2 walls, 1 invert|N|P37–38,41, G|
|28|Approach too bare|Return 450 retaining wall 12,000–45,000 down cutting, stepped 1,000 panels into hillside with darker weep mouths|1 uphill or 2 sides|N|P23,29|
|29|Wire at roof or through steel|Anchor 180 × 220 plates to lining or beam clamps, short insulated drop to 110 aluminium carrier with copper underside. Brown weathering only at transition|1 per powered track, supports about 9,000 apart|N|E, P10,25, W|
|30|Transition before mouth|Grey 300 steel posts on independent 900 concrete plinths, 350 head beam and angled registration tube. Taper flexible to rigid contact over 12,000, worn running strip|1 set per electrified entrance|N|P24,39, E|
|31|Long exposed deck|Bolt 2,000 high grey absorptive cassettes between H posts every 2,500 outside walk, pale translucent top band, dark seams and splash line|1–2 sides facing homes|N|P33, G acoustic use|
|32|Portal plant|Set 6,000 × 9,000 ribbed pale fan house on pad outside gauge, duct to crown plenum, dark grille and runoff. Model door only with matching operating machinery|1 at ventilated end|N|P27–28|
|33|No worksite lifting gear|Temporary yellow gantry with 9,000 clear beam on two 5,000 legs and flanged wheels on separate rails, chipped lower guards. No live wire in sweep|1 on construction apron|N|P31, G crane|
|34|Service approach|Connect a 3,500 compacted gravel road from yard to a 10,000 turning pad, twin tyre tracks, olive weeds only off swept area|1 per accessible end|N|P29–31,41|
|35|No trackside boundary|Galvanised 1,800 mesh fixed to 60 posts at 2,500, double gate 3,600 to pad, scuffed concrete post bases, never cross active track|2 runs, 1 gate|N|P31,41,43|
|36|Missing falls protection on slope|Steel mesh net 3,000 high on uphill drilled 120 posts each 3,000 with back stays, dull zinc and trapped brown leaves|1 line above exposed face|N|P26, G catch net|
|37|Monotone embankment|Root 600–2,500 bushes behind fence and clump around wet abutment corners. Blend olive and straw, thin at maintenance strip|3–8 patches per end|N|P07,11,29|
|38|Unprotected outlet|Lay irregular 250–700 grey angular rock on filter bed from pipe to stream for 3,000, dark lower halves and sparse weed seams|30–80 pieces per outlet|N|P34|
|39|Unreachable end seat|Fit 900 clear grey concrete stair on slope with 160 rises, 300 treads and 1,200 landing, moss outside worn centre|1–2 flights per accessible bank|N|P23|
|40|Open steel walk|Bolt 900 × 1,500 × 35 zinc grates to outriggers through continuous 150 channel, brown grime below tread line, fit 100 toe strip|1 or 2 runs|N|P12,14, B404–427|
|41|Long walk without refuge|Flare outward to 1,500 × 2,000 grated bay on two triangular outriggers tied back to nodes, zinc handrail returns and rust by drains|1 every 30,000–50,000 where needed|N|P15, M, G spacing|
|42|Unconnected rails at ends|Continue 48 top rail at 1,100 height down stairs, two 32 midrails, grey 65 posts at 1,800 on bolted bases, bright grip line|each exposed edge|N|P02,11,15|
|43|Services missing outside|Seat 350 × 300 precast grey trough outside ballast on compacted bed. Lay 750 lids, 10 seams, chipped corners, flexible steel crossing at fixed-span joint|1 main route, 2 in busy yard|N|P24,31, G section|
|44|Loose cable ends at jamb|Turn three dark 44–60 conduits through 500 radius bends to sealed 600 × 800 pull box bolted to wall, dust on top. Join trough via buried duct|1 set per equipped side|N|P23–25, W|
|45|No clear walking surface inside|Cast or bracket an 850 wide shelf at −150 with slip-resistant grey 600 covers, wall handrail 1,000 above, dark edge stripe. Widen bore first if tight|1 continuous safe side or 2|N|P25,37|
|46|Dark wall gives no distance|Set 1,200 wide × 2,200 high opening with 1,100 clear recess behind face and 250 return walls, pale lined back and dirty threshold. Keep outer lining closed|1 per 25,000–50,000 on old lines|N|P37, G refuge|
|47|No lit route|Bolt 900 × 100 white diffusers at 2,300 above path on 60 brackets with dark conduit to local board. Cooler light under clean lenses, soot above|every 10,000–20,000, denser at exits|N|P25,38|
|48|No controlled approach|Black 300 lens hoods on 3,500 grey post outside gauge, back ladder, cable into base and dull relay case. Reuse route signals, never imply clear without state|1 per controlled direction|N|P26–27|
|49|Bare jamb|Fix small 300 × 450 enamel safety panel and 600 × 200 distance plate to two rails, faded symbol or invented digits, no copied text|1–3 per equipped end|N|P24,27|
|50|Water has no exit|Crossfall to 250 channel behind curb, 150 grey downpipe in saddles every 1,800, elbow into gully beyond seat. Brown arc below joint, no free discharge on traffic|1 per low point, about every 20,000|N|P33,36, G route|
|51|Low ramp fills with water|Cut 300 grated transverse channel to 1,500 square sump outside rails, two 100 risers up wall to valved outfall and grey power cabinet above flood level, stained grating|1 sump, duty and standby pump|N|P36,41, G plant|
|52|Side span end steel collides|Stop chord and 340 flange at least 20 short of joint plane on own side, set node back 360, weld 20 end diaphragm and seat stool to 540 × 340 × 35 sole, dark shop paint|2 transverse ends per bay|N|W1–2, P15|
|53|Indistinguishable bearings|On grouted pad put black laminated 480 × 280 × 90 block and paired steel spreaders. Fixed end has side keepers, guided end stainless travel strip with bright witness mark|1 per girder end, 2 per box end|C|P33, M|
|54|No way to change bearing|Cast a clear 450 square flat beside shoe for jack, embed 300 × 300 steel target in diaphragm, yellow alignment ticks, clean square within dirty concrete|1 pair per end|C|M, G|
|55|Steel looks same across eras|Older lap uses paired 100 angles, 32 dome heads at 90 pitch on 12 gusset. Modern variant 8 fillet and 24 bolt groups only on field splices, rust under heads|2 rows per riveted seam|C|P15,32, [plate construction](https://en.wikipedia.org/wiki/Plate_girder_bridge)|
|56|Tie and plate height mismatch|Seat 2,700 × 240 × 260 dark squared tie on flange, 18 plate plus 10 pad under rail. Add two hooked 20 rods under flange, polished nuts and split end grain|every 600, 2 seats per tie|C|W4, M|
|57|Guard rails stop square|Take paired worn rail sections about 250 inside running rails beyond fixed deck, taper over 4,000 to blunt tied nose on extended ties, black clips|1 pair per fitted track|N|P01,14, B392–401, G nose|
|58|Moving end has continuous rails|Use machined mating steel tips on 1,500 plates with short links to transverse actuation shaft. Polished contact face, oily dark guides. Separate all check rails too|2 running joints per track per end|C|P14, M|
|59|Lift lacks reeving|Use 3,200 grooved sheave on split pedestal bearings, 6 × 48 ropes in parallel to socket beam and 2,000 × 5,000 guided grey counterweight face, shiny grooves|1 pack per corner|N|M, P13, F3|
|60|Drive disappears|Fit paired 700 motor and enclosed 1,200 reducer on bolted tower bed, pinion to rim, 600 brake disc and guarded coupling. Grey fins, dark lubricant at hub|1 synchronised set per tower with shafts to corners|C|M|
|61|Leaf cannot locate|Fix 180 guide channels to legs with paired 250 rollers, tapered 140 centring pin into end pocket, retracting latch and 300 stroke buffer below. Polished rubs|4 guides and buffers, locks at both ends|C|M|
|62|Swing support and drive|Attach 6,000 pitch rack to pier ring, span-mounted 400 pinion and braked reducer, centre pivot with 6 balance rollers on level race, oiled dark track|1 pivot set|N|M, P18|
|63|Swing ends unsupported|Slide steel 500 × 300 wedges under mating cast seats using rod links to crank. Guide cheeks on sole, bright wear ramp, black grease below|2 per end and 2 central|C|M|
|64|Control and protection absent|Anchor 3,000 × 4,000 glazed grey cabin off moving zone, flexible black power loop in protected trough, hooded red/green marine lamps bolted to fender ends, faded lower paint|1 cabin, 2 approaches|N|F2–3, M|
|65|Uniform clean piers|Wrap water contact contour with dark 350 wet band and broken 180 olive growth above. Follow actual water elevation, pale scars against fenders|each immersed pier|N|P15|
|66|Random ageing|At downpipes and leaking joints trail 60–250 wide lime or brown streaks for 700–2,500. Feather ends, bleed over formwork breaks, keep sheltered zones dry|1–4 per weathered opening|C|P08,33,36|
|67|Repairs missing|Flush 500 × 900 cool grey patch with saw-cut rim and two pale filled tie holes, or brush 800 fresh paint rectangle across rusty web near a splice|1–3 per repaired face|C|P08,15, G repair|
|68|Every low wall alike|Place invented muted 1,800 × 750 layered paint strokes on reachable dry face over older dirt, partly washed foot. Off switch, no real tag or wording|0–3 per reachable end|N|P29,38|
|69|No signal or pump feed|Fix 600 × 400 × 1,200 pale locked cabinet on 200 raised plinth with rear entries and short sealed conduit drops to separated cable ducts, rust only at feet|1–2 per serviced entrance|C|P23–24, P31|
|70|Deck walk unsupported at joint|Fit hinged 950 × 450 chequer cover over fixed-deck walk gap, pin to one side and rest on slide angle. Bright tread, dirty hinge. For a moving leaf use a locked gate and retracting flap|1 per walk crossing|C|P14, M, W|

## How often and what belongs together

**G · Suggested shares per 100 eligible scenes**, intended to give the lead a repeatable mix. The real references were selected for variety, so their counts would mislead as population frequencies. Hold era, country, electrification, care and exposed side constant along the line. Pick a family once per work and vary its ends. Use a stable choice tied to the work and end so a camera move does not change it.

1. Respect real terrain, rails, navigation, roads and clearances first. Only for a blank demonstration choose **35 road / 25 stream or river / 15 yard or lower line / 15 dry valley / 10 path or field drain**. A small buried crossing gets 80 box / 20 pipe. No bridge pier, ladder or new bank in a travel lane or required waterway. Allow real river supports only outside the reserved channel, with scour protection and an actual foundation.
2. **Modern ordinary fixed** 55 concrete beam / 30 box / 10 deck plate / 5 half-through. **Restricted depth over streets** 65 half-through / 25 shallow slab or beam / 10 through truss. **Historic European short** 35 brick / 30 stone / 25 deck plate / 10 half-through. **Old rural North American** 60 plate / 25 timber / 15 Pratt. **Long repeated valley** 40 many-arch / 25 concrete arch / 25 box / 10 trestle. **Long clear opening** 30 Warren / 20 Pratt / 10 curved top / 15 steel arch / 15 concrete arch / 10 stayed. For a required opening span with both arrangements feasible use 55 lift / 45 swing. No random moving bridge on a dry route. Filter impossible sizes and renormalise. If nothing fits, change span arrangement or flag the conflict.
3. **Older hill route** 45 stone / 30 brick / 15 concrete replacement / 10 bare rock. **Modern upland** 65 concrete wings / 20 cut and cover / 15 stable rock. **High speed** 65 sloped hood / 25 concrete wings / 10 covered approach. **Urban** 55 covered / 35 metro ramp / 10 retained masonry. Where exposed to falling debris along the alignment pick gallery 70 / open cutting with protection 30. A gallery may precede a different inner mouth. For paired ends 65 same finish / 25 one rebuilt end / 10 one attached plant or gallery where justified. P22–23 and P27–29 show why ends can differ.
4. **Finish within one steel line** 45 dull green / 25 charcoal / 20 blue-grey / 10 oxide red. Pre-1940 use 85 riveted / 15 replaced welded, modern 90 welded with bolted splices / 10 retained riveted. Older steel 65 open ties / 35 trough, modern concrete 65 B / 35 F, dedicated fast route 25 B / 75 F. Choose care once, 20 recently renewed / 60 used / 20 deferred. Keep guard rails, loading gauge, interval of supports and seat type physically consistent throughout.

**G · Placement per eligible work or entrance.** Percentages in order Few / Usual / Many. A percentage controls the presence of the group, then use the counts in the build rows. Do not scatter individual nuts, lamps or pieces of a safety system independently. Where a feature is required, always supply it. These choices concern visible equipment on a generic scene.

|Situation|Chance %|Group and exclusions|
|---|---|---|
|All supported bays|100 / 100 / 100|Seats, load path, joint and drainage. Integral frames, buried boxes and masonry do not acquire rubber shoes.|
|Exposed deck|100 / 100 / 100|At least one access route and protection at exposed drops. Second walk 20 / 55 / 85, more on double track. Guard rails on track 45 / 75 / 95 for open decks, 10 / 25 / 50 ballasted.|
|Long exposed walk|25 / 60 / 90|Refuge and a widening of the rail together. Clear the swept train and allow a path to each end.|
|Accessible bank|25 / 65 / 90|Inspection stair, landing, lockable gate and matching fence. Otherwise provide another access route.|
|Equipped route|45 / 85 / 100|Visible cable trough with downleads and boxes, else buried ducts. Raised path in equipped tunnel always.|
|Fixed deck or portal|30 / 75 / 95|Visible drain pipes with gully and damp streak. Otherwise use concealed run to toe drain or abutment.|
|Ordinary approach|10 / 25 / 45|Signal only at real route control point. Local signs 35 / 75 / 95. Movable approach always protected in both directions.|
|Public approach|45 / 85 / 100|Boundary fence with access gate. At homes add noise wall 15 / 50 / 85 on affected side. Over busy roads add debris screen 20 / 55 / 90.|
|Steep cutting|40 / 80 / 100|Retaining return, crest drain, steps on accessible side. Fractured rock gets net or covered protection throughout hazard. Stable cutting optional net 5 / 25 / 45.|
|Flood-prone ramp|100 / 100 / 100|Interception drain, sump or gravity outlet and maintenance gate. Cabinet out of water.|
|Operational site|0 / 0 / 0|Temporary portal crane absent. In a separate construction or heavy overhaul scene 10 / 35 / 65 with pad, delivery road and isolation.|
|Wet or shaded face|25 / 65 / 95|Moss on rough cap and foot, streaks under joints 40 / 80 / 100. Tidal stripe follows water in all levels.|
|Vegetated margin|30 / 70 / 95|Bush groups beyond sight triangles. Loose stones 35 / 70 / 95 near a cut, placed apron always at an eroding outlet.|
|Reachable urban wall|5 / 30 / 65|Optional invented paint, rural 0 / 5 / 15. Never on a fresh isolated crown, signal or running face.|
|Older work|15 / 45 / 75|Patch or repaint around one seat, spall or leak. Soot only with a previous or current exhaust source.|
|Long equipped bore|100 / 100 / 100|Escape lighting, cable route, position markers and exit path together. Old short open bore may have daylight only. Mechanical plant only when the ventilation scheme calls for it.|

### Service continuity and upkeep

W/G · Follow the water from crest interceptor and deck crossfall via accessible silt traps to a gravity outlet. Below outfall level provide screened sump, floats, two pump feeds, non-return valves, alarm to control and discharge above flood line. Keep water off ballast shoulders at the mouth, bearing pads, road users and electrical cabinets. For a damp face add darkening below the leak and pale mineral deposits at its drying edge. A wet rock face can carry 30–80 mm deep green cushions on horizontal ledges, never an even green film on sunny webs.

W/G · Route mains to a locked board, separately protected light and pump circuits, backup-fed escape lighting, low-voltage signal and detection cables in divided troughs, cross under track in ducts. On the plant option, fresh air enters a louvred plenum through fans and dampers into the bore, exhaust leaves at the other end. If a closing ventilation door is shown, provide retracting leaves with side pockets, drive, end switches and a clear-opening interlock. A 5,600 aperture needs two leaves travelling at least 2,800 each plus overlap and clear pockets. Use detector logic to prevent approach with either leaf out. A normal open portal needs no fan room or door. For a work gantry, power by trailing festoon, drive both end carriages along independent rails to limit switches and buffers. Hoist rope over trolley drum to a guided hook block with brake and upper/lower limits. Park clear and secure before restoring service.

W/G · From the service pad a person can unlock the gate, descend railed steps, reach the inspection ledge and jack points or follow the covered trough to a refuge. Provide removable grates above chambers, a bolted access hatch with ladder into deep boxes, a guarded platform under a serviceable joint and anchors for temporary access where no ledge fits. Take up a damaged panel between brackets, withdraw the lid or replace a lamp from the safe side without putting a ladder in the running envelope. On a tight bore without room, enlarge the section or explicitly require a possession. Keep hinged gates and cabinet doors clear through their full swing. A 750 leaf in an 850 path leaves only 100 at 90°, so recess or slide it.

**Normal on a 200 m bridge.** W/G · At 1,500 spacing allow about 134 walk panels per side. Draw the supporting channel and silhouette continuously with seams in the material. Reserve individual grating holes, hardware, head patterns and clips for Close-up. Use shared bays along curves with separate joints at real supports. At far distance retain the opening, primary members, walk edge, line, walls and crossing below. The branch's [earlier timings](../../0904_page/g/numbers.txt) are for its own scene. No new performance or structural rating inferred.

### Scope and confidence

O/W · Detached branch, measurements and picture work only. No tests, strength calculation, live operating sequence or sign-off on railway clearances. The extra 40 m case extends the earlier wire check. The later 1007g findings about a split bridge and missing supports in provided wire layouts are separate. No 1023a list was present when checked. The gap and overlap figures cover the sections described above. Other collisions may remain. No outside images or copied designs supplied. Use generic fittings and invented markings throughout. Codex GPT-6. The brief requests GPT-6.3 Astra · High. Exact picker variant and effort are unavailable here. The detailed geometry pass was worthwhile.

## Ten rows that change the picture most

|Rank|Row|First visible change|
|---|---|---|
|1|29|Clear roof and truss with a believable contact line through them|
|2|12|Repeated arches and heavy piers turn a flat crossing into a valley railway|
|3|06|Low U-shaped half-through bridge over a tight street|
|4|01|Water, broken banks and reeds below the span establish scale|
|5|24|Two projecting fast-line mouths with a real approach|
|6|16|Lift towers and a separate moving deck on navigable water|
|7|26|Open gallery with light between the downhill posts|
|8|28|Retaining returns carry the cut beyond the face|
|9|40|Supported inspection walk alongside real timber ends|
|10|47|Spaced wall lights give the dark interior depth|

READY FOR THE LEAD: 1024g
