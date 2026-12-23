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

**Who:** worker · **Model:** Opus · effort High · **Status:** open – **can start** · **Branch:** the session's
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
