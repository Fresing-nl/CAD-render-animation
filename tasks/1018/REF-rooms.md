# 1018s – Inside a building | Reading for 1018h

**Start at the openings.** A door seen open in the street shot must lead to the same floor, stair and first pool of light as the inside camera sees. For a product film reserve the product, its working space and the shot before spending space on optional furniture.

## From the outside in

1. Use [the building form](BUILDING-API.md) in metres. Take the part's actual outline minus yards, wall thickness and shafts. Floor level is its base plus the preceding storey heights. Keep the building frame through planning and transform once at the end. On a rear wall the along-wall direction can run right to left.
2. Take each placed opening and its slot from `B.openings`. Keep the actual jambs, head and sill. Reserve reveals and opening leaves. Project piers back into the plan as possible partition ends. A partition must land on solid wall or a designed mullion. Never centre it on a pane. Do this at **both** ends of a through partition. Skip party and buried joint walls as daylight sources.
3. Put entrance, landing and stair first. Connect a gallery door to the common route, a balcony door to a room, a stair light to the stair. Give each habitable room usable outside glass. Use the style's `light` depth to rank occupied positions. A blind slot or a borrowed view through a hall is poor evidence of daylight.
4. Reserve a vertical path beneath each roof chimney. Keep the foul stack separate. Fit a shared wet wall across floors before moving bedrooms around. Never cut a hole through a stair, a yard or another dwelling to rescue a layout.
5. Keep hand choices fixed. Try the other hand of the plan, then fewer subdivisions. If neither works, retain the outside and explain the failed constraint in `left_out`. Mark generated interiors guessed.

[Study 0755](../0755-study-building-generator.md) §6 found shallow houses troublesome with a straight stair. Keep its hall and walking check, but verify the **whole** route past the stair and through the furnished room, including a return trip with doors open. A clear rectangle just inside the entrance is insufficient.

## Seven plans to generate

**Evidence key.** Each numbered link is a different project PDF opened through Exa. I read the extracted drawing text, dimensions, plan descriptions where available and accompanying particulars. I could not inspect the original PDF pixels independently. A label establishes a room, not necessarily its exact position. Treat uncertain OCR, scale, hinge arcs and concealed services accordingly. These are real project drawings, including sales types, fit-outs and planning proposals, with no assertion that each was built as drawn. A date by a terrace is its reported vintage. Current extensions are part of the evidence.

**Rules below each set are proposals.** Sizes in metres are starting clear dimensions, adjustable independently, never a set to add up as a surveyed building. Sizes on a source line are reported unless marked converted. All shares, clearances, defaults and budgets in this reading are design choices unless attributed. Use for images only. Check local access, fire, structure, ventilation and service requirements separately for any real project.

### T · 1930s terrace

| Plan opened | What survives a change of size |
| --- | --- |
| T1 [Vught, 1935](<https://cloud.funda.nl/valentina_media/238/987/167.pdf>) | Entrance and hall both 1.79 wide, cellar store beside the stair, dining and sitting in one long strip, 2.00-wide kitchen on the other. Allow a downstairs bath. |
| T2 [Hooftstraat, Dordrecht, 1935](<https://cloud.funda.nl/valentina_media/238/954/753.pdf>) | Hall with meter cupboard and stair, store off hall, WC, kitchen 2.92 × 1.80 and living length 7.03. Do not combine maximum room widths as a cross section. |
| T3 [Nijmegen, 1930](<https://cloud.funda.nl/valentina_media/239/049/987.pdf>) | Bay, paired rooms with cupboards at the division, stair at entrance. Living and dining height 2.76 against kitchen 2.59. A later garden slider can coexist with the old front. |
| T4 [Woodgrange Gardens, Enfield, 1930s](<https://media.onthemarket.com/properties/20282648/1656126238/document-0.pdf>) | Front reception bay and rear dining bay, kitchen on the stair side. Three beds, bath by stair. Read the listing's mid-terrace designation over the ambiguous exterior caption. |
| T5 [Downhills Way, London, 1930s](<https://media.rightmove.co.uk/property-brochure/45b0c2f3a/96566838/45b0c2f3a58387497e82b8e7a5e3c48a.pdf>) | Stair beside a 7.49 × 3.66 reception, extended kitchen/dining 5.18 × 4.98 opens to garden. Upstairs the small bedroom is only 2.57 × 1.80. |

- Find the small door bay. Run a 0.90–1.05 passage down that party side with a parallel 0.85–0.95 stair for the middle part. Place coats then the stair cupboard. Fit WC 0.95 × 1.55 under the **high** end only with standing height. Front leaf opens into hall against side, WC out into a recess, cupboard toward hall clear of the main sweep.
- Give the broad bay to sitting 3.3 × 3.8, dining 3.3 × 3.5 behind, sliding pair between or one through room. Keep full width across an actual rear extension. Otherwise kitchen 1.9 × 3.1 behind hall, back door out to clear garden or slide. Living leaf turns into living against cross-wall.
- On the landing fit front and rear doubles about 3.2 × 3.5, single 1.9 × 2.6 over door **only with a window**, bath 1.9 × 2.3 over kitchen/WC side. Bedroom leaves turn in toward blank wall. Bath slides or opens to clear landing recess. Box the stack on this side. Project a confirmed party-wall chimney into sitting/dining as a shared breast, continue through bedrooms with alcoves. A capped stack can survive a removed downstairs hearth. Never infer a live fire from a pot.

### A · Flat

| Plan opened | Reading |
| --- | --- |
| A1 [Maldon, Quarter Jack Park](<https://www.placesforpeople.co.uk/media/g0tpaefm/maldon-new.pdf>) | 62.87 m², entry inward to central hall, two outside bedrooms, bath off hall, kitchen adjoining living/dining. Glazing varies by plot. |
| A2 [Hayes, buildings A/B, one-bed sheet detail](<https://planning.hillingdon.gov.uk/OcellaWeb/viewDocument?file=dv_pl_files%5C73238_APP_2018_1145%5CHAY-FAR-AB-DR-PA-07103.PDF&module=pl>) | Utility between bath and day space, store beside bath, balcony from living. The second type even has a curved perimeter. |
| A3 [Wandsworth, plot 01, layout 03](<https://wandsworth.gov.uk/media/3cqlsmfe/cda128_booker_2278-gha-01-xx-dr-a-70551_p02_plot_01_proposed_accessible_apartment_layouts_2b4p.pdf>) | Accessible variant gives bath 6.6 m², bedrooms 12.6 and 16.1, day space 29.2. Reserve turning space before furniture. |
| A4 [Big Shed D16](<https://www.placesforpeople.co.uk/media/qbyou0o0/the-big-shed-apartment-16.pdf>) | Living/kitchen 8.22 × 4.00 maximum, bedrooms share 3.32 depth with widths 3.08 and 2.75, bath 3.50 × 1.96 plus an en suite. |
| A5 [Barking and Dagenham, first two-bed type](<https://lbbd.moderngov.co.uk/documents/s94225/Typical%20unit%20types-%201%20orf%202.pdf>) | 26 m² living/kitchen/dining connects to 5 m² balcony, bedrooms 14.31 and 11.17, bathroom 4.59. |

- Common stair and lift land outside unit. Entry swings in beside 0.65-deep coats. Keep 1.1-wide internal hall. Lay rooms along the light edge, living first at balcony, then bedrooms 3.3 × 3.6 and 2.8 × 3.4. A corner permits a second aspect. With only two usable bays choose one bedroom. Keep exterior balcony slider and approach free.
- Put kitchen on the inner end of a 4 × 6.6 day room, dining between cooking and window seats. Pair bath 2 × 2.35 and laundry 0.75 × 0.8 on a common shaft against corridor, stacked between floors. Bedroom leaves in, small bath slider in a dry wall, utility doors out into alcove. No private chimney by default. For accessible layouts start with A3 and protect a 1.5 turning circle and transfer space at fixtures. Flag unverified access.

### F · Detached house

| Plan opened | Reading |
| --- | --- |
| F1 [Three Acres Court, Churchill](<https://media.onthemarket.com/properties/17238909/1561861861/document-0.pdf>) | Stair hall between lounge 5.77 × 4.44 and kitchen/diner 9.12 × 4.41. Utility 2.05 × 1.84, WC 1.84 × 0.93. Separate stair at garage. |
| F2 [Crouch Fields, plot 2](<https://media.onthemarket.com/properties/4102817/doc_0_0.pdf>) | Central hall and stair with WC, garage, central landing to four bedrooms, dressing area and bathroom. Utility sink, laundry provision and under-unit lighting specified. |
| F3 [Brearley](<https://www.seddonhomes.co.uk/wp-content/uploads/65560-CG-brearley-A4-house-type-rendered-1.pdf>) | Integral single garage, lounge measured into bay, combined day room 12′7″ × 26′6″ (about 3.84 × 8.08 converted). |
| F4 [Overton](<https://www.redrow.co.uk/-/media/divisions/redrow-south-east/developments/greenways-betteshanger-devr212788/floor-plans/0327652-greenwaysoverton-egoverdm2--approved.pdf>) | Lounge 4.82 × 3.23 beside a programme with 7.43 × 3.90 family/kitchen/dining, bath 2.37 × 2.04. House can be handed. |
| F5 [Hartford](<https://www.seddonhomes.co.uk/wp-content/uploads/2024/04/the-moorings-84100-A4-hartford-house-type.pdf>) | Both lounge and main bedroom dimensions include bay, kitchen/dining 21′9″ × 11′3″ (6.63 × 3.43 converted). Do not use bay depth for the entire bed wall. |

- Centre a 2.2 × 4.4 stair hall on entrance if clear of front glass. Front leaf in, lounge 3.6 × 4.8 on wide window, study 2.6 × 3 or garage 3.2 × 6 at the other bay according to gate. Give rear glazing to kitchen/diner 6.8 × 3.8. Garden slider, separate utility 2 × 2 with outside leaf in against dry wall. Keep internal leaves turning into rooms and out of the kitchen work triangle.
- Half-turn stair up to central landing. Fit 3.5 × 3.8 main room over bay, two or three 3 × 3.2 bedrooms on remaining windows. Side glazing can light landing or bath. Group WC 1 × 1.8, utility, bath 2.4 × 2.1 and optional en suite 1.6 × 2.3 vertically or use two genuine stacks. WC out to recess, baths in only if clear. Optional external gable flue follows roof position past upper wardrobe. No stack means no invented masonry breast.

### O · Office floor

| Plan opened | Reading |
| --- | --- |
| O1 [Newater House, Birmingham](<https://newaterhouse.co.uk/wp-content/uploads/2024/06/Newater-House_Floorplans.pdf>) | Two rows of desks across the corridor from enclosed meetings, kitchen with stools, two stair enclosures. 32 workstations in the schedule. |
| O2 [Berkeley, Soda, option 1](<https://people.eecs.berkeley.edu/~sequin/soda/NewPlans/PAR_Lab_furn.pdf>) | Desks in clusters, small meeting rooms among them, admin beside meeting rooms, bikes/coats by kitchenette. Keep access clearances even at cluster ends. |
| O3 [80 Strand, full third floor](<https://eighty-strand.co.uk/wp-content/uploads/2024/09/50608_WillsonProperties_80Strand_Website_Downloads_SpacePlans_3F_ALL_v8.pdf>) | Same 1,441 m², creative versus professional fit gives 138 versus 174 open desks and six enclosed single offices in each. Occupancy changes without changing the core. |
| O4 [HYLO, furnished layouts](<https://media.onthemarket.com/properties/12882998/1662143509/document-3.pdf>) | Twelve-seat table faces display, central kitchenette with stools and soft seats beside stair. A stair can anchor a lounge without becoming seating space. |
| O5 [Christie Street, St Leonards](<https://www.hillierparker.com/media/phybh3jt/floor-plan-gf-120-christie-street-st-leonards.pdf>) | 23-person open area, kitchen/breakout, existing accessible WC and lift. Construction notes give actual partition and socket detail below. |

- Keep an invariant common core, e.g. 7 × 6 for lift, risers, toilets and lobby plus a 2.8 × 5.5 return-stair bay and a separated second stair where the plan needs it. Keep both approaches. Take a 1.5 circulation loop past reception 3 × 4. Set a first desk count from usable tenant area at 8–12 m² per seat including shared space, then reduce to fit actual access.
- Work in mullion groups. Put a 3.4 × 4.8 six-seat room on two or three modules with its door turning in to a solid return. Set 4.5–6 deep desk strips with screens perpendicular to glazing. Dark centre takes print 2 × 2, calls 1.2 × 1.4 and tea 2.4 × 3. Connect tea and WCs to service riser, distribute in ceiling and raised floor. No fireplace. Use outward escape leaves into recessed landings, cubicles clear of basins and a sliding lobby entrance.

### W · Workshop office

| Plan opened | Reading |
| --- | --- |
| W1 [ESB, drawing 0037](<https://www.pleanala.ie/publicaccess/Case%20Documentation/502686/Applicant%20Documents/Application/Drawings/11.%20Planning%20Drawings/P000471-CE21-01-0037-001-000.pdf>) | Double-height workshop/store. Office between reception and workshop, workshop-side door opens into workshop. Corridor, WC, lift and stair stay in support strip. |
| W2 [Workspace Interiors, as built 221415](<https://cdn.novaloca.com/docs/12702_389295_8a000a51-1554-426b-b2ce-c7f82e69e132.pdf>) | Workshop with spray booth and crane, separate admin, accounts, MD, sales and aftersales, tea point and toilets. Enough programme for a second office row. |
| W3 [Cyrus Way, Mukilteo, 400 C](<https://img-resized-cache.catylist.com/o/OG/media/user_uploads/68d2da67b174696f81afee7c_12130_cyrus_way_mukilteo_flyer.pdf>) | Entry beside office, office beside restroom, open work bay, up stair. Upper 500 C is L-shaped mezzanine. Preserve the void. |
| W4 [Newhall, Naas, 17032](<https://kildarecoco.ie/AllServices/Planning/Part8Schemes/RoadsandTransportation/ProposedNewMachineryYardandRegionalSaltBarnatNewhallNaasPlRefP8201901/17032200PL1%20%20ADMIN%20BUILDING%20%20WORKSHOP%20GROUND%20FLOOR%20GA.pdf>) | Four bays, office/store, store counter, yard, main and workshop entrances, accessible WC/shower. Roller doors have a different job from the people doors. |
| W5 [Copland Way unit 1, existing plan](<https://assets.savills.com/properties/GB0404L360403/35f182f82a78d034155b4fc2f963aaa8-unit1-coplandway-03-001-asbuiltdrawings-clean.pdf>) | Office and factory entrances, two mezzanine stair labels, engineers' workshop, changing, medical and server rooms. A visitor need not cross production. |

- Keep the existing hall generator. Attach a clean strip by the small pedestrian glazing, never across a gate. Front door into reception 3 × 3, admin 3.6 × 4.2 on outside light, supervisor 3 × 3.6 with additional glazed panel overlooking the work floor. Internal door in toward blank wall, shop-side door toward a protected apron outside machine and vehicle paths. Keep a second staff route from yard via changing 3 × 4.
- Group shower/WC 2.2 × 2.4 and tea 2 × 2.4 on one riser with service access. Flue only to actual plant, process ducts separate. One storey needs no stair. With mezzanine run 1.1-wide stair along solid edge to guarded landing over office, clear of crane travel and raised doors. A high strip of hall lights cannot justify a seated view.

### S · Shop

| Plan opened | Reading |
| --- | --- |
| S1 [Barking and Dagenham, pharmacy, existing](<https://lbbd.moderngov.co.uk/documents/s68780/1148%20Pharmacy%20Floor%20Plans.pdf>) | 43.70 m² shop with stores 3.2 and 6.8 and toilet 3.0, stair beside shop, dwelling above. Keep existing and enlarged options separate. |
| S2 [Sandgate, Ayr](<https://gisext.south-ayrshire.gov.uk/licensingDocumentation/Licensing%20Archive/2010/LiqApp1100047LAPREV/1100047LAPREVLYP1.PDF>) | Perimeter shelves, counter before back store and WC. Curved stair to cellar stock rooms. |
| S3 [Bright Street, shop 2](<https://committees.bolsover.gov.uk/documents/s12050/Appendix%202%20Plan%20of%20Premises.pdf>) | Double-door retail entrance, tea area with sink, WC and stair, 145.3 m² total. A separate flat entrance is shown on the wider plan. |
| S4 [Copeland, A1.0](<https://www.copeland.gov.uk/sites/default/files/planning-applications/ground_floor.pdf>) | Homes above, no rear entry. Proposed frontage has distinct building and retail entrances. Do not silently add a back door. |
| S5 [Kirn, revision B](<https://www.argyll-bute.gov.uk/moderngov/documents/s193354/Kirn%20Variety%20Store%20-%20Layout%20Plan.pdf>) | Street entry, sales counter and grocery shelving. Listed sales area 85.92 m² against 126.49 m² store area overall, about 68% by division. |

- Reserve display 0.6–1.1 deep behind shop glass, except for entrance. Sales space about 5.5 × 8. Start at 65–80% of net area subject to exits. Door slides alongside fixed pane or opens outward within a setback. Leave 1.5 clear inside. Keep tall shelving on solid sides and islands low across sightlines to counter. Keep a 1.2 route to farthest bay.
- Put stock 3 × 3, tea 1.8 × 2 and WC 1.2 × 1.8 at rear with common service chase, away from public view. Stock leaf in toward wall, WC out to private recess. If there is a second front door for homes, take an independent side passage and enclosed stair from it. Cellar only with a real void and guarded head. Keep inherited party breast behind shelving, extract separately. No new chimney for a till.

### P · Port office

| Plan opened | Reading |
| --- | --- |
| P1 [Galway Harbour Company, 01-0110, 2014](<https://www.pleanala.ie/publicaccess/Case%20Documentation/PA0033/Applicant%20Documents/01.%20Application%20Documents/Planning%20and%20Environmental%20Drawings/Drawings/01-0110%20Harbour%20Company%20Offices.pdf>) | Reception/waiting, general office, harbour master, pilots, vessel traffic work, filing and canteen across four floor plans. Separate watch from visitor functions. |
| P2 [Gibraltar Port Authority, proposed third](<https://www.gibraltar.gov.gi/new/sites/default/files/HMGoG_Documents/Government%20applications/Archives/BA12720/Proposed%20Third%20Floor%20Plan.pdf>) | Duty officer and two operators, manager, three offices, store, stair and lift together, toilet and kitchen/rest on a corridor. |
| P3 [Antwerp Port House, level 00](<https://constructalia.arcelormittal.com/files/ZHA_Port%20House%20Antwerp_PLANS-L00_WITH%20KEYS--e5df82b2cbb0793369402aafd5096cbc.pdf>) | Key distinguishes courtyard, entrance hall, lift lobby, control, lockers, archive, print and coffee. Respect the open court when calculating room depth. |
| P4 [Blairgowrie, Scott's Shed, sheet 2](<https://bys.asn.au/PDF/7c.-P40_002-Scotts-Shed-Rev-E-Floor-Plan.pdf>) | Small harbour office and sail training, deck, sliding doors and 17-step flight. A deck can be the approach. Distinguish existing levels from proposed extension. |
| P5 [Monkstown Bay, drawing 08 16 04, 2008](<https://assets.gov.ie/static/documents/monkstown-bay-marina-company-monkstown-marina-building-booklet.pdf>) | Second-floor marina offices 35 m² with security, sales, toilets and stair/lift core around central space. A curved outline need not force curved desks. |

- Select **two directions** independently. Landside entrance leads through 2.2 × 2.4 weather lobby to 3 × 4 counter and waiting. Quay-facing broad or corner windows go to 5 × 7 watch room. Verify a seated eye at 1.2 sees water over sill and past mullions. Otherwise move watch up beside the common stair, or label it admin. Do not assume front equals water.
- Keep a staff door turning into secure office clear of consoles, manager 3.2 × 3.6 and briefing 3.6 × 5 beside it. Group WC 2.2 × 2.4, rest/pantry 3 × 4 and wet gear 2 × 3 on landside shaft. Separate dry cable route to console backs. No hearth, only a designated plant exhaust. Ground entry slider or outer leaf out to sheltered landing, inner leaf into waiting clear of queue. Secure return stair beside lift with dry landing, never up through the public counter. For a small single-storey post omit lift/stair and combine admin with watch.

## What the camera sees at one metre

All dimensions here in **mm**, above finished floor unless stated. A linked figure is an example from an opened sheet. The surrounding construction is a suggested visual assembly. Choose a regional kit once per renovation, not per door. Keep old reveals when changing new fronts.

| Assembly | Parts and junctions to draw |
| --- | --- |
| Wall | House partition 70 stud + 2 × 12.5 board = 95, paint over fine texture. Include end returns. O5 specifies 64 stud + 13 each side = 90, flat 100 skirting and 25 top bar. For office glass O5 gives 10.38 laminated panels, silicone butt joints and 75 frosted band. |
| Skirting | 15 × 90 painted, or 20 × 145 older stepped cap with 8 bead. 1–2 edge radius. Scribe internal corners, mitre external, die into slightly thicker architrave. Break at doors, fixed cabinets and tiled plinth. Keep furniture at least the projection off wall. |
| Internal door | [Howdens DIM7360/7370](<https://www.howdens.com/-/media/howdens/assets/clh_asset_products/clh_asset_levela_108973/clh_asset_levelb_110622/ass_25446637.pdf>) leaves 762 or 838 × 1981 × 35. Alternative tall contemporary leaf 830 × 2315 × 40. Two 28 jambs and head the depth of finished wall, planted stops 12 × 32, architrave 18 × 65 with 5 reveal. Allow 3 sides and head, 9 bottom, 10 fitting each side and at head. Example rough opening from finished floor for 762 leaf is 844 × 2031 (762 + 6 + 56 + 20, 1981 + 3 + 9 + 28 + 10). Clear passage is smaller than leaf. |
| Hardware | Three 89 × 30 hinge leaves recessed, knuckles Ø12 just outside opening face. Top and bottom centres 180 and 240 from ends, third near middle. Lever 125 long, Ø19 grip on Ø52 × 9 rose, 60 projection, spindle at 1000 and 55 backset. Pair both sides, latch tongue faces strike, 24 × 70 strike plate on jamb. Mirror hinge, stop, handle and swing **together**. Reserve sector including handle and latch-side hand space. |
| Window | Reuse outside frame, glass and opening. Plaster return to frame with 3 seal. Board 22–32 thick, depth from inner frame to wall + 35 projection, 25 horns either side, round front 3. No board across floor-level slider. Rail 100–180 forward of wall, 80 above head, curtains 15 off floor or 20 above board. Leave room for tilt/turn sash and pull. |
| Heat | [Stelrad Compact Horizontal K2](<https://www.stelrad.com/wp-content/uploads/2015/04/Stelrad-Radiator-Book-DPS.pdf>) body depth 100. Try 1000 × 100 × 600, bottom 120, brackets give 30 rear air gap and leave 100 above. Folded grille, side caps, two pressed panels with fins between. Flow and return Ø15 with elbows into end valves, thermostatic head Ø45 × 85 to accessible side, lockshield opposite, bleed plug at top, Ø50 collars at floor. For low sill shorten or move to pier. Do not pipe into glass. |
| Power | UK plate 86 square or 146 × 86 double, 8 projection, 2 edge, screws and rocker. Continental option 80 square with Ø45 recess and 71 centres in groups. [England M1, 2015 with 2016 amendments](<https://assets.publishing.service.gov.uk/media/5a7f8a82ed915d74e622b17b/BR_PDF_AD_M1_2015_with_2016_amendments_V3.pdf>) gives 450–1200 band for relevant dwelling controls. Try socket centre 450, switch 1050 and 150 beyond latch trim, paired controls at stair ends. Kitchen outlets 200 above worktop on dry prep wall. O5 workstation starter 350. Keep wet zones free. |
| Ceiling | Cut 12.5 board at perimeter, plain 2 caulk or period 75 × 75 cove with two stepped edges. Ceiling rose Ø100 × 25, cord Ø6. Office option suspended 600 grid, 24 tees, 595 × 595 × 15 tile, 300 void. Align diffuser, light and access panels, trim perimeter equally and return grid to wall angle. |
| Service wall | Start with 250 × 400 boxed riser for Ø110 soil and Ø15–22 supplies, Ø32 basin and Ø40–50 sink/shower branches with traps. Add 300 square access hatch at service face. Keep descending drains within available build-up. Reserve a separate 400 × 900 breast with 1000 × 350 hearth ledge where supported by roof. Align shafts in plan across floor thicknesses. |

**Floor joints.** Start from one datum per connected finish, trim to actual boundary including reveals, terminate transition strip under shut leaf. Vary boards by batch, carry grain along length and avoid a repeating dark outline.

| Finish | Layout and edge |
| --- | --- |
| Laminate | [Quick-Step IM1849](<https://www.quick-step.co.uk/en-gb/laminate/impressive/im1849_classic-oak-brown>) 1380 × 190 × 8 on suggested 2 underlay. Stagger ends ≥300, fine bevel 0.6, hide 10 perimeter allowance under trim. |
| Parquet / old boards | 70 × 350 × 15 herringbone at right angles with 100 border, or 135 × 20 boards running across joists, 1–2 seams and occasional paired nail marks. |
| Carpet / office tile | 9 pile over 7 underlay tucked under edge, seam at least conspicuous line. Office 500 square × 6, butt tight, alternate nap by 90°, expose cut edge only at threshold. |
| Sheet vinyl / concrete | 2 sheet, 2000 rolls, 4 weld and optional 100 coved upstand in utility. Workshop slab bays about 4500 with 5 filled saw joint. Interrupt at columns and carry joints around pits. |
| Ceramic | 298 square floor on 300 module, 98 × 198 wall on 100 × 200, 8–10 body + 4 bed. 2 pale grout recessed 0.5, 4 flexible corner seal, 10 edge profile. Align niche and taps to grid where possible. [Marazzi installation guidance](<https://www.marazziusa.com/style-and-design/resources/how-to-install>) shifts centre by half a tile to avoid narrow edge cuts. Follow product joint width for other formats. Fall shower surface toward actual gully. |

### Stairs are a section before they are furniture

- Take finished floor difference. For 2800 use 16 equal rises of 175, 15 goings of 250 to upper floor, run 3750, angle about 35°. Reserve 900 clear width plus strings and rail projection, 1000 clear landing at each end. [England K, 2013, Table 1.1 and handrails](<https://assets.publishing.service.gov.uk/media/60d5bdcde90e07716f516cfd/Approved_Document_K.pdf>) gives private rise 150–220, going 220–300, pitch ≤42°, rail 900–1000 above pitch line. Use 0755's separate NL starting limits (188 rise, 220 going, 800 width), without claiming approval.
- For a return use two flights of eight rises and seven goings each, 1000 half-landing, straight envelope length 2750 plus end approach and finishes. Allow two clear widths plus strings, rail and well. For a quarter turn put the same landing at right angles. For public rooms start wider at 1200, 160–170 rises and 290 going, recomputing an integer count from actual height.
- Strings 38 × 250 up slope, treads 32, risers 18, projecting rounded nose 22 with radius 5. Going is nose to nose. Newels 90 square, balusters 32 square with ≤95 clear, handrail Ø45 at 950 with 50 wall clearance, level guard at opening. Return rail ends. Finish underside over cupboard.
- Check every tread and pitch line against underside of floor, roof and beams. With 250 floor zone the soffit at 2550 permits only 550 ascent under it for a 2000 headroom target. By the fourth 175 rise the opening must already be clear. Cut slab and ceiling together. Reject a door falling across the top tread. Recheck below when making the turn.

### Kitchen and bath as fitted groups

- [METOD base example](<https://www.ikea.com/nl/nl/p/metod-onderkast-wit-50205626/>) 600 wide × 590 deep (600 with rail) × 800 high, 18 sides. Build from 300, 400, 450, 600, 800 widths with 18–22 fronts, 2–3 reveals. Recess 80 plinth by 60. With 30 top, height 910. Depth 640 covers door and 20 lip. Leave 30–70 fillers against wall for handles, 50 at blind corner, finish exposed end with panel. For a 3100 run use 50 filler + 600 drawers + 600 hob/oven + 600 prep + 600 sink + 600 dishwasher + 50 filler. Keep sink trap out of drawer bank.
- Upper cabinets 350 deep × 720 high, bottom 540 over worktop, light strip 50 behind leading edge. Hood aligned to hob with clearance per appliance. Tall fridge module 600 × 650 × 2100 at run end, hinge away from prep, allow opening beyond 90° and vent path. Reserve 1050–1200 aisle, more where two doors face. Give every 600 pull-out a swept or extended box plus standing room. Sink cutout, rim 6, tap, backsplash and 3 sealed joint at top-to-wall contact.
- Bathroom group on a common wet face. 600 × 480 vanity, rim at 850, trap below, mirrored cabinet 600 × 130 × 700 starting 200 above rim. WC pan 370 × 540, seat at 430, centre ≥400 off side, cistern boxing 200 deep, flush plate 240 × 160. Try 750 clear in front, 900 by basin. Keep drawers off pan and towel rail.
- Bath 1700 × 750 with 550 rim, apron 20, access by waste, 4 silicone at wall. Or 900-square shower with 8 glass, 20 channel, 600 entry and 30 tray, mixer at 1050, head 2100, drain Ø90. Slide when outward arc would strike basin. Fit screen to finished tile, leave 5 at glass edge for seal. Compact WC gets a shallow 360 × 240 basin. Accessible version needs its own transfer area, rail backing and door check.

## Room photographs

I opened the linked Wikimedia Commons photographs as thumbnail sheets. The note beside each is the cue I took from that view. These include lived-in homes, shared housing, older archive views, workplaces and some staged examples. They show combinations and sightlines, not population frequencies. Counts are of photographs, not independent households. No reference images to ship.

### Living and dining

- [01 · Worn table shelf below the top, seating turned to hearth](<https://commons.wikimedia.org/wiki/File:Sittingroom-edit1.jpg>)
- [02 · Exposed pale floor across the seating corner](<https://commons.wikimedia.org/wiki/File:7.5_Wohnzimmer._Poliert.jpg>)
- [03 · Loose chairs form a conversation ring, fan near screen](<https://commons.wikimedia.org/wiki/File:A_standard_living_room_in_Accra.jpg>)
- [04 · Long low back leaves corner glazing visible](<https://commons.wikimedia.org/wiki/File:Brier_Living_Room.jpg>)
- [05 · Wall lamps sit off the seating axes](<https://commons.wikimedia.org/wiki/File:Bungalow_N%C2%B010_-_Living_room_(16575188626).jpg>)
- [06 · Boxes gather at wall ends, switches remain visible](<https://commons.wikimedia.org/wiki/File:Empty_Wall_in_Living_Room.jpg>)
- [07 · Patterned curtain behind one chair, light at sofa end](<https://commons.wikimedia.org/wiki/File:Garden_Apartments_Interior_Oak_Ridge_1949_(9465986998).jpg>)
- [08 · Screen and hearth compete on adjacent walls](<https://commons.wikimedia.org/wiki/File:Gfp-family-room.jpg>)
- [09 · See the stair through a bright door opening](<https://commons.wikimedia.org/wiki/File:Gfp-room-in-house.jpg>)
- [10 · Bags and boxes conceal lower furniture in the extreme case](<https://commons.wikimedia.org/wiki/File:Hoarding_living_room.jpg>)
- [11 · Pendant centred on table under sloping ceiling](<https://commons.wikimedia.org/wiki/File:HP_Wohzimmer_oben_3.jpg>)
- [12 · Sideboard supports display beside dining group](<https://commons.wikimedia.org/wiki/File:Interieur_woonkamer_-_Living_Room_Interior_(5260603882).jpg>)
- [13 · Cabinet end and cushions break up long bench seat](<https://commons.wikimedia.org/wiki/File:Interieur_zitkamer_-_Living_Room_Interior_(5260601912).jpg>)
- [14 · Colour repeats in curtain folds, cushions and chairs](<https://commons.wikimedia.org/wiki/File:JPAD_living_room.jpg>)
- [15 · Ceiling line carries through from lounge to kitchen](<https://commons.wikimedia.org/wiki/File:Kitchen_and_Living_Room_Singlewide.jpg>)

### Sleep and play

- [16 · Clothes heap at the bed edge](<https://commons.wikimedia.org/wiki/File:A_Bedroom_with_a_wooden_bed.jpg>)
- [17 · Lamp base shares width with bedside drawers](<https://commons.wikimedia.org/wiki/File:Bed_%26_Nightstand_(49875912823).jpg>)
- [18 · Warm pendant and pale window, radiator under sill](<https://commons.wikimedia.org/wiki/File:Bedroom_in_apartment;_Dnipro,_Ukraine;_15.12.19.jpg>)
- [19 · Wall panels stop short of ceiling spots](<https://commons.wikimedia.org/wiki/File:Bedroom_king_size.jpg>)
- [20 · Two low lights even with central light on](<https://commons.wikimedia.org/wiki/File:Bedroom_large_double_bed.jpg>)
- [21 · Desk and cubbies tuck beneath raised bunk](<https://commons.wikimedia.org/wiki/File:Bedroom_with_loft_(2012).jpg>)
- [22 · Throw hangs over foot, reading light on folding table](<https://commons.wikimedia.org/wiki/File:Beispiel_Elternschlafzimmer.jpg>)
- [23 · Twin beds share narrow bedside lamp space](<https://commons.wikimedia.org/wiki/File:Blue_bedroom.jpg>)
- [24 · Soft toy on child bed by the window](<https://commons.wikimedia.org/wiki/File:Child%27s_bedroom_(427382851).jpg>)
- [25 · Quilt pushed back, reading matter on floor](<https://commons.wikimedia.org/wiki/File:Gfp-bed.jpg>)
- [26 · En suite visible beyond bed corner](<https://commons.wikimedia.org/wiki/File:Gfp-bedroom-2.jpg>)
- [27 · Door casing and wall vent above twin beds](<https://commons.wikimedia.org/wiki/File:Gfp-bedroom1.jpg>)
- [28 · Metal head and foot rails frame the bedding](<https://commons.wikimedia.org/wiki/File:HP_Schlafzimmer_unten_hinten_1.jpg>)

### Kitchen and utility

- [29 · Freestanding cooker ends before doorway, short high shelf](<https://commons.wikimedia.org/wiki/File:2_Church_Cottage_West_Runton_30_01_2010_(14).JPG>)
- [30 · Sink faces daylight, pots on worktop](<https://commons.wikimedia.org/wiki/File:Birch-plywood_kitchen_by_Barber_Osgerby_Associates,_London_1999.jpg>)
- [31 · Telephone at end of dividing counter](<https://commons.wikimedia.org/wiki/File:Carr-Saunders_Hall_Flats_Interior,_c1972.jpg>)
- [32 · Narrow aisle aimed at end window](<https://commons.wikimedia.org/wiki/File:Ferens_Hall_(Upstairs_Kitchenette)_A.jpg>)
- [33 · Knives cluster on board, plug interrupts tiles](<https://commons.wikimedia.org/wiki/File:Kitchen_051119_(65080182).jpg>)
- [34 · High glazed cupboards above small sink area](<https://commons.wikimedia.org/wiki/File:Kitchen,_1960s_house_(7966526224).jpg>)
- [35 · Metal upstand behind commercial cooking line](<https://commons.wikimedia.org/wiki/File:Kitchen,_New_Inn,_Wetherby_(22nd_August_2021)_001.jpg>)
- [36 · Tall cold storage ends run opposite dining](<https://commons.wikimedia.org/wiki/File:Newport_Student_Village_kitchen.jpg>)
- [37 · Sofa back separates lounge and long kitchen](<https://commons.wikimedia.org/wiki/File:Northernhay_House_shared_kitchen_(9622567534).jpg>)
- [38 · Cereal boxes above cabinets near ceiling](<https://commons.wikimedia.org/wiki/File:Rachel_in_the_kitchen_(92858373).jpg>)
- [39 · Galley opens to much brighter sitting space](<https://commons.wikimedia.org/wiki/File:Rotunda_Apartment_01.JPG>)
- [40 · Centre table leaves edges busy with cookware](<https://commons.wikimedia.org/wiki/File:The_kitchen_at_Dolgoch_Wilderness_Hostel_-_geograph.org.uk_-_3771030.jpg>)

### Bath and washrooms

- [41 · High light over cubicles, visible gap below partitions](<https://commons.wikimedia.org/wiki/File:A_bathroom_a_local_peter_pan%27s_play_area.jpg>)
- [42 · Overhead door closer and black base trim](<https://commons.wikimedia.org/wiki/File:A_bathroom_at_local_peter_pan%27s_play_area.jpg>)
- [43 · Small shower floor tiles around square drain](<https://commons.wikimedia.org/wiki/File:A_good_lighting_in_a_Bathroom.jpg>)
- [44 · Shower screen beside WC, towel on rail](<https://commons.wikimedia.org/wiki/File:A_modern_styled_hotel_bathroom.jpg>)
- [45 · Tile stops at contrasting upper wall](<https://commons.wikimedia.org/wiki/File:Alexbathroom1.jpg>)
- [46 · Bath apron meets differently scaled floor grid](<https://commons.wikimedia.org/wiki/File:Badezimmer_02.JPG>)
- [47 · Bottles on ledges, curtain hung inside bath](<https://commons.wikimedia.org/wiki/File:Badezimmer.jpg>)
- [48 · Heater high beside little window](<https://commons.wikimedia.org/wiki/File:Bath_room_at_dc_hotel.jpg>)
- [49 · Grab rails and dispenser flank pan](<https://commons.wikimedia.org/wiki/File:Bathroom_04-02-2021.jpg>)
- [50 · Mirrored box projects beyond wall plane](<https://commons.wikimedia.org/wiki/File:Bathroom_2.jpg>)
- [51 · Visible plumbing below basin next to tub](<https://commons.wikimedia.org/wiki/File:Bathroom_in_Tallinn_2.jpg>)
- [52 · Bottles along window ledge behind screen](<https://commons.wikimedia.org/wiki/File:Bathroom_Number_London_Cheerberry.jpg>)

### Working at home

- [53 · Desk in dormer recess, shelf on full-height end](<https://commons.wikimedia.org/wiki/File:Interieur,_tweede_slaapkamer_met_dakkapel_op_de_tweede_verdieping_-_Leiden_-_20411140_-_RCE.jpg>)
- [54 · Screens at different angles against blinds](<https://commons.wikimedia.org/wiki/File:BluShark_Home_Office-Graham.jpg>)
- [55 · Printer and paper occupy the return beside window](<https://commons.wikimedia.org/wiki/File:Dad_at_his_desk_2.jpg>)
- [56 · Monitor arm reaches into unused side space](<https://commons.wikimedia.org/wiki/File:Home_Office_(2020)_(49517006647).jpg>)
- [57 · Improvised laptop riser, charging lead loops forward](<https://commons.wikimedia.org/wiki/File:Home_office_-_suporte_de_laptop_feito_com_caixa_de_papel%C3%A3o_(4875987444).jpg>)
- [58 · Drawer pedestal doubles as printer stand](<https://commons.wikimedia.org/wiki/File:Home_office_small_office.JPG>)
- [59 · Headphones hang at screen, cables collect behind lamp](<https://commons.wikimedia.org/wiki/File:Home_office_with_computers.JPG>)
- [60 · Clothing obscures task chair, window unit behind](<https://commons.wikimedia.org/wiki/File:Home_Office.jpg>)
- [61 · Full shelves wrap around paper-covered desk](<https://commons.wikimedia.org/wiki/File:Interieur_overzicht_van_studeerkamer_-_Amersfoort_-_20426290_-_RCE.jpg>)
- [62 · Piles spread to second support](<https://commons.wikimedia.org/wiki/File:Messy_table_at_a_home-office.jpg>)
- [63 · Lamp and telephones cluster in window corner](<https://commons.wikimedia.org/wiki/File:Small_Office,_Home_Office_Nostalgia.jpg>)

### Offices and shops

- [64 · Screens silhouette against tall arched light](<https://commons.wikimedia.org/wiki/File:Amazing_Office.jpg>)
- [65 · Low partition rhythm differs from lighting grid](<https://commons.wikimedia.org/wiki/File:Cubicle_land.jpg>)
- [66 · Personal items on desk divider ends](<https://commons.wikimedia.org/wiki/File:Cubis.jpg>)
- [67 · Columns interrupt otherwise repetitive desk banks](<https://commons.wikimedia.org/wiki/File:Imec_dpto.jpg>)
- [68 · Waiting chairs face individual counter openings](<https://commons.wikimedia.org/wiki/File:Inside_Cardiff_Jobcentre_Plus_2026.jpg>)
- [69 · Storage and bins beneath shared worktops](<https://commons.wikimedia.org/wiki/File:New_office.jpg>)
- [70 · Frosting masks lower glass, ceiling stays visible](<https://commons.wikimedia.org/wiki/File:Office_darkon_2023.jpg>)
- [71 · Queuing rails and notices keep passage legible](<https://commons.wikimedia.org/wiki/File:Office_interior_2022_queue.jpg>)
- [72 · Heater and socket runs under successive windows](<https://commons.wikimedia.org/wiki/File:PC_Magix_Office..jpg>)
- [73 · Exposed high services run across work rows](<https://commons.wikimedia.org/wiki/File:The_Points_Guy_Headquarters.jpg>)
- [74 · Dense small stock rises behind the counter](<https://commons.wikimedia.org/wiki/File:Boutique_du_quartier.jpg>)
- [75 · Hanging packets fill the space above stocked shelves](<https://commons.wikimedia.org/wiki/File:Boutiquier_du_quartier.jpg>)
