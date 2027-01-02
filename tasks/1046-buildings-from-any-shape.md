# 1046 – Buildings from any shape, and things that grow and hang on them (lead, 2 Jan 2027)

**His question:** "Auto-Building 2.0 – Procedural Buildings for Blender, could you look into this, could this be some tech to fit Fresing Render world generation? Would that make for improvements. Or any other ways."

**What the lead found** (the maker's shop page, superhivemarket.com/products/auto-building, read 2 January; not bought, not opened): an add-on by Julien Gauthier for Blender 5.2. One models a plain block, gives its sides a wall, edges a trim, drops in windows and doors; the building follows when the block changes. Fourteen tools work on any shape: roof, wall, trim, platform, fence, pipe, cable, net, cloth, ivy, leaks, scatter, damage. Ready buildings in 14 styles; interiors; coarser levels for far away. GPL; 25 to 55 dollars.

**Not built into the app, for three reasons:** it knows nothing of a map, a country, a year or a neighbour, which our houses do (1018, 1020d, 1036g: no two fronts alike in 200 houses) · the GPL is what he wants to get away from later, and the page does not say what one may do with its ready buildings · two systems for one wall. **Three ideas are worth having, made by ourselves:** a building from any block one draws (a) · things that grow, hang and run down on any wall (b) · one's own window or door in a style (c).
**No code, node set, model, picture or text of that add-on is opened or copied.** Whoever works here has not read it either: ideas only, from what is written above.

| Part | What | Starts from | Branch |
| --- | --- | --- | --- |
| **a** | A block becomes a building | `main` with 1036g, else `origin/task/1036g-houses-in-one` | `task/1046a-block-to-building` |
| **b** | Ivy, pipes, cables, cloth, nets, stains, scaffolding on any wall | the same | `task/1046b-what-hangs-on-a-wall` |
| **c** | My own window, door or balcony in a style | waits for a | – |
| **d** | Study: what does the real house look like | `main` | `task/1046d-the-real-front` |

**Who:** second AI, one new chat a part, side by side · **Model:** a, b GPT-6.3 Astra · High; d GPT-6.3 Astra · Medium · do not queue: the lead does · `[skip ci]` in every push, **no `[full run]` before his answer** · report in `tasks/1046/<part>/REPORT.md` · page `tasks/1046_page/<part>/` after `tasks/OWNER-PAGES.md` · "READY FOR THE LEAD: 1046<part>"

## a – A block becomes a building

For somebody who wants *this* office, hall or harbour building in his film and has no model of it.
1. **Read:** `tasks/1018/BUILDING-API.md` (parts, walls, roofs, styles), `core/building*.py`, the Workshop tab's drawing of walls. The building core already takes an outline; new is **any body made of several blocks**.
2. **Three ways in:** draw boxes on the ground in the view and pull them up, push one against or on another · pick a mesh that is there (a plain block model, also from his STEP) · pick a house of the map and change its body. A tower, an L, a stepped block, a round corner, a passage through it, a slanted roof.
3. **At once a building:** kind and style chosen, or guessed from size and place; the core puts storeys, bays, doors, corners and roof on it. Where two blocks meet there is no window, no gutter in a wall, no roof through a storey. What does not fit is said in a sentence.
4. **Pull a side and it follows,** in under a second for a house: windows come and go, hand changes stay where they are (1018q's rule).
5. **By hand per side and storey:** another style, blank, glass, a shop, a gate. One click picks, one list changes.
6. Fits the ground: a slope gets a plinth and steps; streets and neighbours as for the map's houses.
7. **Simple first:** one row "Building from a shape" in the Outdoor tab; draw, kind, style. All else under "More".
**Pictures:** twelve shapes, each as block, building, and changed once; an office with a low hall beside it, a harbour building with a tower, a corner house, a school, a hall with offices on its front; eye height and from above, 5 m close by. Time to make and to change, triangles at each level.

## b – What grows, hangs and runs down on a wall

Houses of 1036g and his own machines both look too clean and too bare close by.
1. **Look first at what is there** (`python3 tools/notes.py`): 1018i and w1 – w5 (pipes, lamps, awnings, aerials), 1037i2's wear (branch `task/1037i2-wear-that-shows`), hoses and cables, scaffolding. Nothing twice.
2. **Eight things, on any wall, also on a STEP part:** ivy and climbers that start in the ground and grow round windows, thin to thick, green to bare by month · rain pipes, gas and water pipes with clamps that go round what is in the way · cables that sag from house to house, to a mast, along a wall with clips · cloth: awning, banner, tarpaulin over a load, washing on a line · nets and hoarding on a building site · scaffolding that follows the front, with boards, ladders, ties and toe boards, by the sizes of a real system · stains that run down from sills, pipes and bolts · posters, notices, letter plates without a real name.
3. **Placed by itself and by hand:** an amount for the whole street; one piece drawn with a click at each end. It knows doors, windows and the pavement and keeps clear.
4. **Cloth, cables and leaves move in the app's wind** (1047a; until then its interface with a stand-in).
5. Real photos first: `tasks/1046/b/REF.md`, at least 30 from eight countries.
6. Far off it costs nearly nothing: 200 houses with the usual amount at most 1.15 x the time of a picture and memory of today.
**Pictures:** each thing at 1 m and 10 m beside a photo link; a Dutch, Italian and British street before and after; a building under scaffolding; a machine with a tarpaulin.

## d – Study: what does the real house look like

Findings only, no app code. Today the map gives outline, height and often the roof; what the front looks like is our guess by country and year. **Could the true front be known, freely and lawfully?**
1. **Sources, each read at its own licence page:** open street photos (Mapillary, KartaView, Wikimedia Commons), open air and laser surveys with roof shapes, registers with year, use and number of homes, cadastre data of ten countries beginning with the Netherlands, Belgium, Germany, Denmark, Norway, the UK. Country by country: what there is, how dense, what may be done with it in a film that is sold. **Commercial maps and their pictures (Google and the like) are out.**
2. **What one needs from a photo:** storeys, bays, kind of window, door, colour and material of wall, frame and roof, balcony, shop. Numbers and words that our building core takes. The photo itself is never stored, shown or used as a picture on the wall; no person, no number plate, no name.
3. **Try it on 30 houses in three streets that are public anyway** (a town centre, a row of homes, a harbour street): what is read from the photos, what the building core makes of it, how many of ten things are right, against our guess of today. Reading by an AI that the user links himself (1021d's way, permission level and all) and by simple picture sums: which is enough?
4. **What it would cost and need:** time a street, size, network rows for `docs/COMPANY-USE.md`, and what happens without a connection.
5. **Advice in half a page** and a brief draft. A picture page for him: map only · our guess · with the reading · the link to the photo.
