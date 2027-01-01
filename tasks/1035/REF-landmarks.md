# 1035p · Famous buildings in a sold picture

**First findings, 1 January 2027.** Start with a daylight street view. Keep the Eiffel Tower's four open legs, the missing top of Khufu's pyramid and the sweep of the Golden Gate cables. A rectangular building with a good texture loses all three. Keep the names in the selector. Leave signs, logos and display lighting off the picture by default.

## Three small descriptions for 1035n

Use metres with up positive. Take position, scale and bearing from the site when verified. The figures below describe the subjects, without any site coordinates. Keep a source with each measurement and mark the other choices as guesses. Give each support, floor and repeat a stable name. Keep a user's move, deletion or different finish when rebuilding. Draw each landmark only once, replacing only the matched parts.

**01 · Eiffel Tower, Paris.** [Operator's dimensions](https://www.toureiffel.paris/themes/custom/tour_eiffel/assets/Fiches/EN/en_10_la_tour_en_chiffres.pdf) give the 125 m enclosing square and floors at 57, 115 and 276 m. Use [330 m to the tip since March 2022](https://www.toureiffel.paris/en/news/events/eiffel-tower-grows-330-meters-tall), replacing the old sheet’s 324 m. Four separate foundation shoes at the corners, four inward-curving lattice legs. Join at the floor girders. Hang a decorative arch under each side of the first girders. Keep the voids clear. Above the second deck merge into one tapered open shaft. Cap the third floor with a short lantern and the mast. As a first guess use outside widths 71, 41 and 18 m at the decks. Fit smooth chords through those stations, add diagonal bracing between successive joints on all faces, then inner railings and the inclined lift tracks. At distance keep the big diagonals, then just the battered outline, arch holes and floor bands. [SETE](https://www.toureiffel.paris/en/business/use-image-of-eiffel-tower) releases day views and requires prior approval for professional use of its golden illumination, sparkle, beacon and event displays. Use independent neutral scene light. Ask before a featured night view.

**02 · Great Pyramid of Khufu, Giza.** [Giza governorate](http://www.giza.gov.eg/English/Tourism/Monument/Giza.Plateau/Cheops.aspx) gives a rounded 230 m side and 137 m remaining height. [Ministry](https://egymonuments.gov.eg/en/monuments/the-great-pyramid) gives 146.5 m originally, local limestone under fine Tura casing. Draw successive level square courses centred on a common axis. Each side narrows by 230 / 146.5 m per metre climbed. This gives an ideal face of about 51.9°. For the present shape use [Goyon's course survey](https://gizamedia.rc.fas.harvard.edu/documents/goyon_bifao_78_1978.pdf) in preference to the rounded tourist height. His 138.745 m includes a broken 201st course up to 1.12 m high. Take the 200th platform at about 137.625 m by subtraction. Leave about 10 × 10 m of usable summit, with rubble and losses at the rim. Use the measured course heights where available, otherwise vary them around 0.69 m and rescale to the platform. Show exposed courses with recessed, staggered joints, lost corners and scattered smooth casing at the foot. Vary damage by course and stone with a fixed seed. Do not copy the great cap of surviving casing on neighbouring Khafre. Merge stones to ledges, then four sloping faces with a clipped crown. Check heritage use before sale.

**03 · Golden Gate, San Francisco.** [Bridge district](https://www.goldengate.org/bridge/history-research/statistics-data/design-construction-stats/) gives 343 + 1,280 + 343 m suspended, 2,737 m with approaches, 27 m overall width, 19 m roadway, towers 227 m above water and 67 m clearance above mean higher high water. Set that water datum first. Clearance is to the underside at the navigation opening. Add the truss depth before placing the road. Set stepped portal towers on piers at the two main-span ends, saddles on top, anchor blocks beyond the side spans. Cross-check 152 m from roadway to tower top. As a visual guess start the main sag at 143 m below the saddle and set the side anchor elevation from land. For each of two 0.92 m cables solve a loaded curve between saddles and separately down to each anchorage. Use the same horizontal pull through a saddle. Drop paired vertical ropes from bands on a 50 ft (15.24 m) pitch to the stiffening trusses. Use 2 11/16 in (about 68 mm) rope diameter. Start each run clear of the tower, trim the end bays and check for non-positive drops. Keep crossbeams under the deck and expansion gaps at supports. Carry the remaining approach length to land by the road profile. Keep the two cable curves and tower openings even at long range. This is a visual plan only. No strength or ship clearance certification.

## What the two open sources actually gave

Read 1 January 2027. Purposive sample in the 15 countries below. The worship group uses local churches and mosques, including town cathedrals and several unusually well documented sites. It favours places with a named Wikidata item. Do not extrapolate these rates to an arbitrary village.

| Group | Sites with parts | Parts | Height | Roof | Colour | Levels | WD height | Year¹ | Architect | Material | Style |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Famous | 19/20 | 759 | 745 | 230 | 598 | 17 | 18 | 19 | 17 | 15 | 15 |
| Worship | 10/20 | 632 | 624 | 594 | 507 | 9 | 5 | 17 | 7 | 5 | 15 |
| Other | 9/20 | 150 | 101 | 64 | 50 | 22 | 5 | 20 | 14 | 6 | 7 |
| All | 38/60 | 1541 | 1470 | 888 | 1155 | 48 | 28 | 56 | 38 | 26 | 37 |

¹ Inception or official opening. The five map totals count parts. The five Wikidata totals count sites. Two exceptional sites, the Atomium and St Mary in Lübeck, supply 791 parts between them. A site with one tagged roof does not necessarily have a usable roof model.

**How to repeat.** The site label links to the sampled OpenStreetMap boundary. The number beside it links to the Wikidata item. In [Overpass](https://overpass.openstreetmap.fr/) use the closed way as an area (map_to_area) or the relation area (3,600,000,000 plus its number). Count distinct ways and relations returned by that area filter with `building:part` present except `no`. Then count those with `height`, `roof:shape`, any of `building:colour`, `roof:colour`, `colour` (once), and `building:levels`. Count keys without interpreting their values. All closed ways and relation areas checked for existence. Area indexes can lag the map by a day. No geometry, tag values or extracts stored here.

These are **spatial matches**, including intersecting features, occasionally a part that is also the envelope. They can pick up unrelated structures under a bridge and miss adjoining pieces, enclosed courtyards, overhangs or members outside that boundary. A station means the indicated building, a bridge the mapped deck area, a castle sometimes its entire enclosure. Zero means no matching parts there. Tokyo Tower has many separately tagged buildings. A zero for a pyramid does not mean an empty map. A cable, a truss and a spire cannot reliably be recovered by counting tags. Check members, overlaps and ground heights before using k.

The six digits under **WD** are individual presence flags from [Wikidata Query Service](https://query.wikidata.org/) on those items. In order they are height P2048, inception P571, opening P1619, architect P84, material P186 and style P149. One means a direct truthy statement, zero none returned. No inherited claims. Neither date necessarily means completion. A height can include a mast or describe a previous state. Verify units, part, date and source before overriding any dimension. [Wikidata structured data](https://www.wikidata.org/wiki/Wikidata:Licensing) is CC0. [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

### Famous

| Sample and map | Parts | Height | Roof | Colour | Levels | WD |
|---|---:|---:|---:|---:|---:|---|
| 1 [FR Eiffel Tower](https://www.openstreetmap.org/way/5013364) | 26 | 26 | 23 | 23 | 3 | [`111110`](https://www.wikidata.org/wiki/Q243) |
| 2 [EG Great Pyramid of Khufu](https://www.openstreetmap.org/way/4420397) | 0 | 0 | 0 | 0 | 0 | [`110111`](https://www.wikidata.org/wiki/Q37200) |
| 3 [US Golden Gate Bridge](https://www.openstreetmap.org/relation/21407754) | 46 | 46 | 0 | 42 | 0 | [`111110`](https://www.wikidata.org/wiki/Q44440) |
| 4 [NL Dom Tower, Utrecht](https://www.openstreetmap.org/way/262779230) | 17 | 17 | 1 | 16 | 0 | [`000001`](https://www.wikidata.org/wiki/Q3368242) |
| 5 [BE Atomium](https://www.openstreetmap.org/relation/19189218) | 318 | 318 | 1 | 315 | 0 | [`111101`](https://www.wikidata.org/wiki/Q180901) |
| 6 [DE Brandenburg Gate, centre](https://www.openstreetmap.org/way/518071791) | 24 | 24 | 20 | 24 | 0 | [`111111`](https://www.wikidata.org/wiki/Q82425) |
| 7 [IT Colosseum](https://www.openstreetmap.org/relation/1834818) | 11 | 11 | 0 | 0 | 0 | [`111011`](https://www.wikidata.org/wiki/Q10285) |
| 8 [ES Sagrada Família](https://www.openstreetmap.org/relation/9194723) | 26 | 26 | 17 | 0 | 0 | [`110111`](https://www.wikidata.org/wiki/Q48435) |
| 9 [GB Elizabeth Tower](https://www.openstreetmap.org/way/123557148) | 84 | 84 | 84 | 84 | 0 | [`110111`](https://www.wikidata.org/wiki/Q41225) |
| 10 [NO Oslo Opera House](https://www.openstreetmap.org/way/810259696) | 12 | 11 | 5 | 0 | 1 | [`011101`](https://www.wikidata.org/wiki/Q43280) |
| 11 [DK Rundetårn, Copenhagen](https://www.openstreetmap.org/way/1011492033) | 6 | 6 | 4 | 6 | 0 | [`111101`](https://www.wikidata.org/wiki/Q1140534) |
| 12 [AE Burj Khalifa](https://www.openstreetmap.org/way/446646206) | 35 | 35 | 35 | 0 | 6 | [`111111`](https://www.wikidata.org/wiki/Q12495) |
| 13 [JP Tokyo Tower](https://www.openstreetmap.org/relation/4247312) | 1 | 1 | 0 | 0 | 0 | [`111100`](https://www.wikidata.org/wiki/Q183536) |
| 14 [CN Oriental Pearl Tower](https://www.openstreetmap.org/way/40778038) | 56 | 56 | 0 | 14 | 1 | [`110110`](https://www.wikidata.org/wiki/Q223207) |
| 15 [AU Sydney Opera House](https://www.openstreetmap.org/relation/9596872) | 13 | 0 | 10 | 7 | 0 | [`111111`](https://www.wikidata.org/wiki/Q45178) |
| 16 [US Empire State Building](https://www.openstreetmap.org/way/34633854) | 11 | 11 | 11 | 11 | 6 | [`111111`](https://www.wikidata.org/wiki/Q9188) |
| 17 [FR Arc de Triomphe](https://www.openstreetmap.org/way/226413508) | 15 | 15 | 1 | 8 | 0 | [`111111`](https://www.wikidata.org/wiki/Q64436) |
| 18 [IT Leaning Tower of Pisa](https://www.openstreetmap.org/relation/12982355) | 27 | 27 | 0 | 27 | 0 | [`111111`](https://www.wikidata.org/wiki/Q39054) |
| 19 [GB Tower Bridge](https://www.openstreetmap.org/way/378541210) | 28 | 28 | 18 | 21 | 0 | [`111111`](https://www.wikidata.org/wiki/Q83125) |
| 20 [AU Sydney Harbour Bridge](https://www.openstreetmap.org/relation/3178788) | 3 | 3 | 0 | 0 | 0 | [`111010`](https://www.wikidata.org/wiki/Q54495) |

### Town churches and mosques

| Sample and map | Parts | Height | Roof | Colour | Levels | WD |
|---|---:|---:|---:|---:|---:|---|
| 21 [NL Nieuwe Kerk, Delft](https://www.openstreetmap.org/way/227924236) | 23 | 23 | 18 | 13 | 0 | [`110001`](https://www.wikidata.org/wiki/Q678611) |
| 22 [NL Oude Kerk, Delft](https://www.openstreetmap.org/way/239895200) | 24 | 24 | 22 | 16 | 0 | [`110011`](https://www.wikidata.org/wiki/Q612065) |
| 23 [BE St Rumbold, Mechelen](https://www.openstreetmap.org/way/28809723) | 1 | 1 | 0 | 0 | 0 | [`010101`](https://www.wikidata.org/wiki/Q1086358) |
| 24 [BE St Peter, Leuven](https://www.openstreetmap.org/way/37427236) | 7 | 7 | 7 | 7 | 6 | [`010101`](https://www.wikidata.org/wiki/Q17722) |
| 25 [DE St James, Rothenburg](https://www.openstreetmap.org/way/1313873376) | 14 | 11 | 9 | 0 | 0 | [`110101`](https://www.wikidata.org/wiki/Q880354) |
| 26 [DE St Mary, Lübeck](https://www.openstreetmap.org/way/24275959) | 473 | 473 | 457 | 459 | 0 | [`010111`](https://www.wikidata.org/wiki/Q695065) |
| 27 [FR St Maclou, Rouen](https://www.openstreetmap.org/way/64201546) | 24 | 24 | 21 | 0 | 0 | [`110101`](https://www.wikidata.org/wiki/Q2640697) |
| 28 [IT Santa Maria della Pieve, Arezzo](https://www.openstreetmap.org/way/234822745) | 0 | 0 | 0 | 0 | 0 | [`000001`](https://www.wikidata.org/wiki/Q1475948) |
| 29 [GB Al-Rahma, Liverpool](https://www.openstreetmap.org/way/271731091) | 0 | 0 | 0 | 0 | 0 | [`010000`](https://www.wikidata.org/wiki/Q311444) |
| 30 [GB St Mary, Whitby](https://www.openstreetmap.org/way/158276579) | 0 | 0 | 0 | 0 | 0 | [`010001`](https://www.wikidata.org/wiki/Q2324024) |
| 31 [GB St Peter, Barton-upon-Humber](https://www.openstreetmap.org/way/233528736) | 0 | 0 | 0 | 0 | 0 | [`010001`](https://www.wikidata.org/wiki/Q7595214) |
| 32 [NO Lom stave church](https://www.openstreetmap.org/way/199728286) | 0 | 0 | 0 | 0 | 0 | [`010000`](https://www.wikidata.org/wiki/Q2007206) |
| 33 [NO Vangskyrkja, Voss](https://www.openstreetmap.org/way/177527231) | 14 | 12 | 11 | 0 | 0 | [`010000`](https://www.wikidata.org/wiki/Q12719476) |
| 34 [DK Skagen church](https://www.openstreetmap.org/way/211929376) | 0 | 0 | 0 | 0 | 0 | [`010100`](https://www.wikidata.org/wiki/Q3428109) |
| 35 [DK Ribe cathedral](https://www.openstreetmap.org/way/243818466) | 49 | 49 | 49 | 12 | 0 | [`010011`](https://www.wikidata.org/wiki/Q700070) |
| 36 [NO Borgund stave church](https://www.openstreetmap.org/way/557505485) | 0 | 0 | 0 | 0 | 0 | [`010011`](https://www.wikidata.org/wiki/Q755010) |
| 37 [AE Al Bidya mosque](https://www.openstreetmap.org/way/191101231) | 0 | 0 | 0 | 0 | 0 | [`100000`](https://www.wikidata.org/wiki/Q4115363) |
| 38 [JP Kobe mosque](https://www.openstreetmap.org/way/214017646) | 0 | 0 | 0 | 0 | 0 | [`011101`](https://www.wikidata.org/wiki/Q1334137) |
| 39 [CN Great Mosque, Xi’an precinct](https://www.openstreetmap.org/way/445010012) | 0 | 0 | 0 | 0 | 0 | [`000011`](https://www.wikidata.org/wiki/Q820842) |
| 40 [AU Auburn Gallipoli mosque](https://www.openstreetmap.org/way/156808623) | 3 | 0 | 0 | 0 | 3 | [`010001`](https://www.wikidata.org/wiki/Q1492495) |

### Stations, castles, stadiums and bridges

| Sample and map | Parts | Height | Roof | Colour | Levels | WD |
|---|---:|---:|---:|---:|---:|---|
| 41 [NL Rotterdam Centraal](https://www.openstreetmap.org/way/255337442) | 1 | 1 | 1 | 0 | 0 | [`011100`](https://www.wikidata.org/wiki/Q801388) |
| 42 [BE Antwerpen-Centraal](https://www.openstreetmap.org/way/24029676) | 9 | 8 | 7 | 8 | 0 | [`011101`](https://www.wikidata.org/wiki/Q800398) |
| 43 [DE Berlin Hauptbahnhof](https://www.openstreetmap.org/relation/3600565) | 47 | 2 | 0 | 2 | 0 | [`011100`](https://www.wikidata.org/wiki/Q1097) |
| 44 [FR Gare du Nord, Paris](https://www.openstreetmap.org/way/63195471) | 0 | 0 | 0 | 0 | 0 | [`011100`](https://www.wikidata.org/wiki/Q745942) |
| 45 [JP Tokyo Station, Marunouchi](https://www.openstreetmap.org/relation/4856156) | 8 | 8 | 7 | 6 | 0 | [`011101`](https://www.wikidata.org/wiki/Q283196) |
| 46 [JP Matsumoto Castle](https://www.openstreetmap.org/way/300077872) | 0 | 0 | 0 | 0 | 0 | [`010000`](https://www.wikidata.org/wiki/Q739612) |
| 47 [GB Windsor Castle grounds](https://www.openstreetmap.org/way/23580556) | 14 | 13 | 1 | 3 | 2 | [`010101`](https://www.wikidata.org/wiki/Q42646) |
| 48 [DE Neuschwanstein precinct](https://www.openstreetmap.org/way/221601969) | 33 | 32 | 30 | 28 | 15 | [`110111`](https://www.wikidata.org/wiki/Q4152) |
| 49 [DK Kronborg](https://www.openstreetmap.org/relation/1588209) | 0 | 0 | 0 | 0 | 0 | [`010000`](https://www.wikidata.org/wiki/Q189358) |
| 50 [NO Akershus castle](https://www.openstreetmap.org/relation/13931023) | 19 | 19 | 18 | 3 | 4 | [`010000`](https://www.wikidata.org/wiki/Q644464) |
| 51 [GB Wembley Stadium site](https://www.openstreetmap.org/relation/12942436) | 0 | 0 | 0 | 0 | 0 | [`011100`](https://www.wikidata.org/wiki/Q128468) |
| 52 [CN Beijing National Stadium](https://www.openstreetmap.org/way/152301551) | 18 | 18 | 0 | 0 | 0 | [`001101`](https://www.wikidata.org/wiki/Q133525) |
| 53 [AU Melbourne Cricket Ground](https://www.openstreetmap.org/way/210337258) | 0 | 0 | 0 | 0 | 0 | [`011000`](https://www.wikidata.org/wiki/Q330136) |
| 54 [ES Bernabéu](https://www.openstreetmap.org/way/1507411898) | 0 | 0 | 0 | 0 | 0 | [`001000`](https://www.wikidata.org/wiki/Q164027) |
| 55 [US Yankee Stadium](https://www.openstreetmap.org/relation/2435389) | 0 | 0 | 0 | 0 | 0 | [`001100`](https://www.wikidata.org/wiki/Q753529) |
| 56 [NL Erasmusbrug](https://www.openstreetmap.org/way/315069701) | 0 | 0 | 0 | 0 | 0 | [`111110`](https://www.wikidata.org/wiki/Q1348188) |
| 57 [US Brooklyn Bridge](https://www.openstreetmap.org/way/375157262) | 1 | 0 | 0 | 0 | 1 | [`101111`](https://www.wikidata.org/wiki/Q125006) |
| 58 [IT Ponte Vecchio](https://www.openstreetmap.org/way/1570365121) | 0 | 0 | 0 | 0 | 0 | [`011110`](https://www.wikidata.org/wiki/Q208633) |
| 59 [FR Millau Viaduct](https://www.openstreetmap.org/way/440836275) | 0 | 0 | 0 | 0 | 0 | [`111111`](https://www.wikidata.org/wiki/Q99236) |
| 60 [GB Forth Bridge](https://www.openstreetmap.org/relation/10070597) | 0 | 0 | 0 | 0 | 0 | [`111010`](https://www.wikidata.org/wiki/Q275) |


