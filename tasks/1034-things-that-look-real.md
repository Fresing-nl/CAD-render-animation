# 1034 – Things that hold up at 30 cm: six of them, built twice, to find the way

**Started by:** owner, 31 Dec 2026. On the things and name plates in the cab (1017m): "Not yet happy with all the personal things and nameplates. These should be more realistic not just plain simple models." On the things for gardens (1015c): "Still a bit plain, there should be very realistic parts that can fit into the scene of close up shots. Look at real pictures and 2d drawings to make more accurate. And think of how these objects are actually built."
**The lead on 1017s** (his answer was already being built when he wrote this): the letters on the plates are right now, the coffee maker and the fan are better; keys, gloves, bag, phone, notebook and helmet still look like toys. A third round over fifty things in the same way would end the same: they are put together from boxes and tubes. So first the way, on six things, then all the others by it.

## 1034a and 1034b – the same six things, by two makers who do not see each other's work

| | a | b |
| --- | --- | --- |
| **Who** | worker, Claude Code on the web | second AI |
| **Model** | Opus · effort High | GPT-6.3 Astra · High |
| **Branch** | the session's (merged by nobody) | `task/1034b-six-things` (merged by nobody) |
| **Page** | `tasks/1034_page/a/` on the branch | `tasks/1034_page/b/` on the branch |

Every push `[skip ci]`, no full run, no version, nothing queued. Do not open the other's branch.
**The six:** from the cab a **CB radio with hand microphone and coiled cord**, a pair of **leather work gloves**, a **soft travel bag**; from the garden a **Dutch city bike**, a **kettle barbecue**, a **folding wooden chair**.

1. **Read the real thing first.** For each at least eight photos from different sides and close by, one drawing with sizes (manual, spare parts list, exploded view, patent, standard), and how it is made. In `REF.md`: links, a table of sizes with their source, which are measured and which are guessed. **No photo that is not free goes into the repository.** For pictures side by side: photos with a free licence (Wikimedia Commons and the like), with the maker's name and licence under them. No brand, no logo; the shape of no single maker copied whole.
2. **The build list, before anything is drawn:** every real part with its material, wall thickness, how it is formed (bent tube, pressed sheet, cast, moulded, turned, sawn, sewn) and what holds it to the next one (weld, screw, rivet, pin, hinge, seam, clip). What a mechanic, joiner or saddler would ask about is answered: how does the chair fold and where does it stop, what holds the lid of the barbecue, where does the bike's brake cable or rod go, which way is the glove sewn.
3. **Built with all that Blender can do,** not with the boxes and tubes of `cab_things_list/_draw.py` or `garden_things/base.py`: subdivision with creases, bevels by weight, tubes along curves with true bends, cloth that is simulated and sewn, fine relief baked onto a lighter shape, letters from the fonts the app has. Everything by a script that makes it again the same; every size at the top of the file.
4. **Materials with a true scale:** leather, enamel, powder coat, chrome, rubber, oiled wood, canvas: grain, sheen and wear where hands and ground touch it. Slightly uneven, as made. 1017l's finishes may be used where they hold.
5. **Checked against the photo:** the camera set as in three of the photos, the outline laid over, the largest difference in mm and %, main sizes within 2 %. The microphone hangs in its clip, the bike stands on its stand, the chair folds without anything going through anything.
6. **Judged by one that did not build it:** a fresh subagent gets render and photo without being told which is which and names the first thing that gives the render away. That is mended; three rounds at most; its last answers stand on the page, also the bad ones.
7. **What it costs:** triangles and MB at 30 cm, seconds to make, and a lighter one for 3 m and for 15 m made from the same script; hours, and tokens when the session shows them. A target, not a wall: 60,000 triangles a thing at 30 cm.
8. **The page** (`tasks/OWNER-PAGES.md`): each thing at 1600 wide: whole, two places at 30 cm, one at 10 cm, beside a photo with the same view; then the three garden things on a terrace and the three cab things on a dashboard; a grey picture of each. "WAITING FOR YOU:" (a) / "READY FOR THE LEAD: 1034b".

**He then says which of the two looks real, thing by thing.** The way that wins becomes the rule (with 1033b's checklist) for 1034c and on: the 53 cab things in lots, the garden things of 1015c, those of 1015d and 1028. Until then what 1015g and 1017j hold keeps its names, places and sizes; only the drawing is replaced.
