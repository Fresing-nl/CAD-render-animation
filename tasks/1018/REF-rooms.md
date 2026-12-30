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
