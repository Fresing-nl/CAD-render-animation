# 0891b – The real 17 m telehandlers we looked at

Links and numbers only; no picture or drawing of a maker is in this repository. Read on 26 Dec 2026.

| What | Link | What was taken |
| --- | --- | --- |
| Brochure and data sheet JCB 540-170 | <https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/Q00534-jcb-540-170-4x4-telehandler-brochure.pdf> | the sizes below, the side and front view |
| Data sheet Manitou MT 1840 | <https://l-lynch.com/uploads/Product%20Specification%20Sheets/Lynch_Telehandlers-Manitou-MT1840.pdf> | a photo of the other well-known 4 t / 18 m machine, to compare details with |

Sizes, m (540-170): height 2.69 · width over the tyres 2.44 · wheelbase 2.75 · front wheel's middle to the carriage 1.94 · rear wheel's middle to the rear face 1.67 · ground clearance 0.40 · track 1.90 ·
width with the stabilisers down 3.55 · boom from −4° to 73° · lift 16.7 · furthest reach 12.5, 2.05 at full height · carriage turns 39° back, 8.8° down · weight 12,060 kg · tyres 15.5/80-24.

**Where ours differs on purpose:** colour, name, badge, the clean engine cover, the lamps, the wheels' eight nuts, the plain lower pane in the door (the real one's front edge is S-shaped); no maker's lettering anywhere.
**Where ours differs and it is known:** the wheels stand 2.03 m apart, not 1.90: over the tyres it is as wide as the sheet says, and our tyre is 0.41 m wide. The boom starts at −5.7°: that is how the maker's own side view shows it. Our reach is
the sheet's 12.5 m measured to the middle of a load 0.6 m out on the forks; the sheet does not say to where it measures.
**Where the pins of the lifting cylinder are** the sheet does not show. Ours are placed so that one cylinder can do it: 1.69 m long when in, 3.10 m when out, clear of the boom at every height (`tests/test_telehandler_site.py`).

The outlines the tables compare with were read from the sheet's side and front view, scaled with its own wheelbase, overhangs, height and width: about ± 5 mm.

# 0891d – the 12 m and 14 m ones, and those whose upper part turns

Read on 30 Dec 2026. **O** = read in the maker's own sheet; **Q** = the maker's or a hirer's sheet as a web search quoted it (the page itself could not be opened from here).

| Machine | Link | What was taken |
| --- | --- | --- |
| Site, 3.5 t, 12 m | <https://l-lynch.com/uploads/Product%20Specification%20Sheets/Lynch_Telehandlers-JCB-535-125.pdf> O | height 2.59 · width 2.35 · track 1.90 · wheelbase 2.75 · front wheel to carriage 1.62 · rear wheel to rear face 1.47 · stabilisers 2.56 wide · lift 12.3 · 9,410 kg |
| Site, 4 t, 14 m | <https://www.hirepool.co.nz/media/3eqph4zf/1-20160426164350_pts_318.pdf> Q | height 2.59 · width 2.35 · rear to carriage 6.25 · lift 13.8 · 11,090 kg; the wheelbase is 2.75 in one listing and 2.90 in another: ours is 2.75 |
| Turning, 4.5 t, 16 m | <https://www.manitou.com/en-DK/our-machines/rotating-telehandlers/mrt-1645-115> Q | wheelbase 2.43 · width 2.42 · height 3.04 · length to the forks 6.38 · turning middle to the weight 2.50 · over the legs 4.01 wide, 4.41 long |
| Turning, 5 t, 21 and 25 m | <https://www.colle.eu/media/8161/manitou-mrt2150-en.pdf> O | the table and three views: wheelbase 3.05 · width 2.49 · height 3.05 · rear to carriage 6.49 / 7.45, the forks' face 0.39 further · turning middle to the weight 2.68 / 3.18 · legs' feet 5.14 apart, 5.56 over them, wheels 0.23 off the ground · lift 20.9 / 24.7 · reach 17.9 / 21.4 · 17.9 / 18.9 t · tyres 445/65 R22.5 |
| Turning, 6 t, 30 m | <https://www.colle.eu/media/11661/rth-630_en.pdf> O | three views: wheelbase 3.30 · width 2.53 · height 3.12 · length to the forks 7.80, 3.05 of it ahead of the front axle · turning middle to the weight 3.10 · feet 5.50 apart, 6.00 over them · lift 29.8 · reach 26 · 21.8 t |

**Where ours differs on purpose (turning ones):** one cab, one wheel and one hood for all four sizes; the engine lies on the right beside the boom, as on the photo of the 5 t one; the grille, the lamps, colour, name and badge are our own.
**Where ours differs and it is known:** the legs' box holds two sliding parts of one length each; the sheets do not say how long theirs are. The 12 m machine's weight ends 10 cm further back than on its sheet (the chassis is the 17 m one's).

# 0891d, round 2 – what was looked at again

**O** = read in the maker's own sheet; **Q** = only as a web search quoted it (the page itself could not be opened from here).

## Inside the boom

| What | Link | What was taken |
| --- | --- | --- |
| Site, 17 m, the maker's sheet | <https://d1d8ii8cvb88ki.cloudfront.net/pktrucks/product-specsheets/Q00534-jcb-540-170-4x4-telehandler-brochure.pdf> O | the side and front views (scaled with its own wheelbase), four sections, one slide cylinder on top, the hoses' block behind the pin |
| Manual of a 10 m one with three sections | <https://www.manualsdir.com/manuals/545354/jlg-534d-10-544d-534d-9.html?page=60> Q | an extension and a retract chain, both to be kept tight; the sections come out together |
| Service manual of an 8 m one | <https://manualsdir.com/manuals/546131/skytrak-8042-service-manual-10054-service-manual-10042-service-manual.html?page=207> Q | the extension chain runs over a wheel at the front of the second section, the retract chain round one at its back |

**How ours works** (`machine_parts/telehandler_inside.py`): the cylinder pushes section 2; a pair of extension chains per further section goes from the section before last over two wheels in the nose of the last one and back
to the next; a return chain goes round a wheel at the heel. Each chain is as long at every reach (tested to 0.1 mm at nine places of the travel).
**Where ours differs and it is known:** the extension chains are anchored on the roof at the front of the section, not at studs far back; the wheels are 106 and 128 mm to the chain's middle (between the boxes there is no more room);
the pads have 1 mm of play on each side; the hoses lie folded inside as far as the last section and go on to the head as pipes.

## The rest

- The stabiliser's ears stand between the leg's two plates, not outside them: outside, a sole that reaches under both is 65 mm longer to the rear than the maker's side view shows.
- The crossed legs keep back 35 to 48 mm of their slide until the foot is on the ground; from there on they grow as the machine rises and the sole stays where it is.
- Steering: the inner wheel 41°, the outer 30 to 33°, 1.9 to 4.3° off its true way (rolling without rubbing). The sheets give no wheel angle; their turning circles were not compared.
