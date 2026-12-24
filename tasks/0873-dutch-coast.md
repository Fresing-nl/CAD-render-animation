# 0873 – A beach that runs into the sea, and the real Dutch coast (0873a, b)

**From:** the owner, 23 Dec 2026: "world generation from real world data (also generate beach / water location in the Netherlands)". Where he needs it is not known yet, so **a** gives a believable Dutch beach without a place, **b** any real stretch of the coast.
**Both:** neutral and invented in tests and pictures; the result is **exactly the Outdoor tab's own data** (terrain, paint, plants, sea level), so everything can be changed by hand afterwards. No second format.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | A typical beach from a few choices, in the app | Opus · Medium | **now** (ready by 2 Jan) |
| **b** | The real Dutch coast: land and sea bed as one ground, no Blender | Opus · High | **now**, beside a |

The button for b comes with 0863c (the page "Real place"); fetching goes through 0863b's `place_fetch.py`, never a second file that reaches the network.

---

# 0873a – A typical beach

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/coast.py`, `blender/maker_coast.py`, `ops_maker_coast.py`; one entry on the Outdoor tab; `props.py` (adds), `fields.json`; tests, tour, PC check, guide. **Not:** `blender/surroundings.py` (0838b, 0842b, 0864a), the ground's shader

Read first: `core/terrain.py`, `core/water.shore`, `tasks/0842/SHORE-API.md`, 0800's grounds, 0818's plants (region Netherlands).
1. **One button, few choices:** Dunes (none · low · high), Beach width and slope, Sand bars under water (0 – 3), How far into the sea, Water level (low tide · middle · high tide, or typed), and a number for another one of the same kind.
2. **Shaped like the real thing:** dune foot, dry beach, wet beach, a trough and bars under water, then a slowly falling bed. Every default with its source in the docstring, read at the source; a guess is called a guess.
3. Painted and planted by itself: dry sand, wet sand, shells, marram grass on the dunes; a beach entrance with a hard track so that a machine can come down.
4. The app's sea lies in it at the chosen level. The 3D view and a render show the same water line. The ground goes on under water without a seam; the detailed ocean floor (0805) joins it, or says that it does not.
5. **A machine can stand anywhere on it, also under water:** heights are asked the same way above and below the water line (0868a, 0861b, 0874 ask them).
6. **The land behind it** (owner, 23 Dec: the cables are also laid inland): behind the dunes 50 – 300 m of nearly flat ground, grass or a field, with a farm track; **a gap through the dunes** wide enough for a machine of 20 m, on by a tick, its slope gentle. One ground from the sea bed to the field, so that one line can be driven along it (0879).
7. Size up to 1 × 1 km; made within 10 s on the web machine.

**Done when:** three beaches as pictures in the report, one with a machine half in the water, one seen from inland through the gap to the sea · tour stop, guide · one green `[full run]`, report, queued.

---

# 0873b – The real Dutch coast, no Blender

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/kind-galileo-g1rgsh`
**Area:** new `core/place_nl.py`, `core/geotiff.py` (only what the Dutch files need), invented sample files in `tests/data/place/`, tests, `tasks/0873/COAST-NL.md`. **Not:** `blender/`, the network, 0863b's files

It takes the coast out of 0863f (that one keeps roofs, the photo from above and the ground inland).

**Sources, found by the lead with a search on 23 Dec – read each at its source first, licence and version included:**

| What | Source | Fineness | Licence as listed on data.overheid.nl |
| --- | --- | --- | --- |
| Land, dunes, dry beach | AHN ground heights (DTM), Rijkswaterstaat through PDOK: ATOM with GeoTIFF sheets, also WCS | 0.5 m | CC0 1.0 |
| Sea bed near the coast | "Bathymetrie Nederland – kust en vaklodingen 20 mtr", Rijkswaterstaat (dataset 61446), heights against NAP | 20 m | CC0 1.0 |
| Yearly coast profiles | JarKus, Rijkswaterstaat | lines | no limits on use (as listed) |

1. **The Dutch grid** (EPSG 28992) to and from latitude / longitude, tested against published points; the error said in centimetres.
2. **One ground from two sources:** fine on land, coarse under water, no step where they meet. The strip between them, wet at high tide, often has holes in both: filled along the slope, marked as filled, its share said in words.
3. Heights are against NAP. Mean sea level, low and high tide **as typed values with a default per stretch of coast and its source**; nothing here pretends to know today's tide.
4. The coarse sea bed gets no invented detail unless asked; then "added detail" is said in the place's facts.
5. The result goes through 0863a's `real_place.make`; each number says where it comes from, with date and credit.
6. 1 × 1 km within 10 s; how many MB to fetch is said before anything is asked for.

The Dutch servers could not be reached from the web machine so far. Try again; if they stay closed, the report gives the owner **at most five numbered steps** to fetch one sheet of each by hand and try them.
**Data of a real place never goes into the repository.**
**An independent tester** (a subagent that did not write it) makes ten nasty sheet pairs: gaps, other dates, a harbour wall, a sheet edge in the surf.
**Done when:** the invented pair gives one ground without a step · hand-over note for 0863b and c · report, queued (`--no-version`).

## Report 0873b (23 Dec 2026)

**Result:** land heights and sea bed come out as one ground without a step, on invented sheets and on three real squares of the
Dutch coast (looked at on the web machine only; nothing of them is in the repository). Nothing to see in the app yet: 0863b
fetches, 0863c draws. How to use it: `tasks/0873/COAST-NL.md`. Picture (invented; left the ground, right where each height
comes from – green land, blue sea bed, red filled in, purple gaps under houses and a pond):

![The invented coast](0873/coast-nl.png)

**What there is**
- `core/place_nl.py`: the Dutch grid, `plan` (what to fetch, the addresses, how many MB), average tides, `join`, `make`.
- `real_place.make(coast=)`: the measured sea bed and the chosen water level are kept. **Outside the brief's area:**
  `core/real_place.py`, `core/real_water.py` (0863a's), because they dug every sea to the depth of its class. Without `coast` the six
  invented places come out the same as on `main`, each with its own heights and flat (12 comparisons: heights, facts, stamps, notes).
- `core/geotiff.py`: one small addition (`Heights.known`). The real files needed nothing else.
- `tools/make_test_coast.py` and two small invented sheets; `make_test_places.py` can put its map elsewhere and draws a coast.

**The servers are open now** (the owner allowed four Dutch addresses for this environment), so no steps by hand are needed.
- Land: 0.04 to 1.9 MB for 1 km². Sea bed: about 0.15 MB out of a file of 102 MB, which gives parts.
- Licences read at the source: CC0 for both. Land measured 2020 to 2022 (AHN4), sea bed up to 2025.
- Tides: 33 gauges from the official report (averages for 2011), named with their source in the place's facts.

**Measured** (web machine, 4 cores)
- Grid: 2 to 17 cm from six published control points (recalled, then confirmed with the certified open program to 4 mm); 240 places
  along the coast against the official correction: 10 cm on average, 21 cm at most.
- 1 x 1 km: 1.9 s with a point every 1 m, 9.4 s with one every 0.5 m. **The second is close to the 10 s of the brief**: a slower PC
  takes longer than 10 s.

**Independent tester** (a subagent that did not write the code): ten nasty pairs, 46 checks, 16 failed at first, from nine
faults. The worst: a low dam or a sloping beach was taken for the water's surface and lost; a cliff where the sheets end
metres apart; a closed polder became sea. All nine are mended and all 46 pass. I loosened one line of its checks: near the
land the sea bed may count as "moved", not only as "measured". The real port showed one more: basins without
soundings are now dug by the map.

**Not done / open**
- The real squares were tried without their street map: both public map servers refused. The port basin is tested on an invented one.
- A port without soundings gets the map's typical depth; that is said as a guess, as in 0863a.
- For 0863c: water must be drawn where `coast.sea` says, or a polder behind the dunes floods.
- For 0863b: the two addresses belong in `docs/COMPANY-USE.md` with the fetching. A lake behind a dam needs a typed level.
- JarKus profiles are not used: the sea-bed file already covers the beach.

**Runs:** two `[full run]`s, no lane runs (tested locally). The first was stopped by the second: writing this report showed that a depth
dug by the map was not said as a guess; mended before the first had ended. **Model · effort:** Opus · High, right for the join; the rest was Medium work.
