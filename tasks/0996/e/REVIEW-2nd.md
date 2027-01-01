# 0996e – Machine tool salesman (second AI, GPT-6, 29 Dec 2026)

**First detour – start in All functions.** I would pick Sales for this job and be stuck before importing the mill. The workspace table in `docs/guide/010-layout.md:139` puts both Import and Structure outside Sales. I need both again to place neighbouring machines. The useful order here is import, position, then switch to Sales.

## First pass

Main `af604fcf2`, Linux, Blender 5.2.3 Python. Seconds since starting each run, including app work, excluding reading and typing. Guide choices through the app's functions. Messages below came from the app. Workspace visibility checked against the guide, no Windows mouse timings.

- 4.16 s empty project. 6.83 Draft import test_mill.step. Sales, Surroundings maker > Workshop > Simple > Generate, Machine, Medium, 217. Hold crane at 5 t.
- 8.74 “Machine shop, number 217: 36.00 m × 19.00 m, eaves 8.60 m.” One crane. Props for scale > Person twice at 8.80 and 8.84. Both stood on the right, 956 mm apart.
- 9.11 Brochure picture > Clear noon. “Brochure picture: Clear noon – the whole model in the picture. Now Make > Picture (or F12)”. Background changed from Colour to Sky. The guide says a hall becomes sky (`100-scene/020-brochure.md:17`). I would hesitate here after setting up the crane.

## Fault – Clear noon says the whole model is in the picture, then sells the building

The saved PNG shows the outside wall and roof. I cannot see the mill or either person. The generated shop stays when Sky replaces Colour. **Make > Picture is the wrong next click here.** Brochure camera at (31.15, −42.87, 23.93) m. In a repeat at 10.11 s, rays to all 147 part box centres hit the workshop first, 120 on one wall alone. A window might transmit light. The verdict comes from the actual image.

- 4.06 s empty, 5.30 cached Draft mill. Import same file at 5.37 and 5.45. Structure > Place, World, centres of model roots at (−4000, 4000, 0) and (4000, 4000, 0) mm. Original at zero.
- 5.46 Sales, generate as above. 7.42 one bridge. Looks > New scheme from RAL numbers, House, 5015 for all three #13447C groups and 3020 for Covers & panels #999EA3. Save, Use at 7.44.
- 7.51 and 7.54 Person twice, both initially at X 6.27 m. Move to X ±2, Y −0.55 m at floor height. Brochure A4 landscape 150 dpi. 7.81 Clear noon gave the same message as above. 59.09 first PNG, 877 × 620, Draft, 51.2 s CPU.
- The crane extends the fitted width to 35.61 m. Keeping the crane was intentional in 0698. The new problem here is the **Brochure** success message. `fresing_render/blender/sales.py:73–80` fits the view without the wall warning described for Fit in 0698. See `cameras.py:66–84`.

## Getting back inside

- 102.08 s second Draft. Whole model > 3/4 hero, low, 50 mm, 15% room. Another exterior with a glimpse of blue through a window. Even at 24 mm on a repeat the low camera was at Y −22.9 m.
- Diagnostic repeat, 10.02 s, `cameras.blocked_words` on that run's Clear noon position returned “The camera is inside or behind a wall of the workshop: the picture shows the wall, not the machine – lower the camera or bring it closer, inside the workshop”. Brochure never showed it. At 10.05 s select the original mill's top row, Selection > 3/4 hero, low, 35 mm. No blockage. At 18.11 s the 420 × 297 check showed a good blue mill with red inserts but people cropped at both edges.
- Where I look now, camera positions reproduced numerically in metres. Quick trial, 9.58 s inside at (1, −6, 1) looking at (0, 1.5, 2.4), 18 mm. At 16.38 s all three mills and both workers, only an end of the orange bridge on the left. At 16.44 s (2.7, −3.3, 1) towards (0, 0.3, 0.35), 32 mm. At 22.76 s the nearer worker lost his feet.
- Last run, 3.37 s empty, 4.34–4.50 import and place as above, 6.31 hall, 6.32 Use, 6.38–6.41 people, 6.66 Clear noon. Move Overhead crane bridge to half travel (15,746 mm), trolley at zero. At 6.68 s repeat the 18 mm view. At 62.77 s the wide picture showed the hook above the mill, both full figures and both neighbours. At 62.80 s (2.5, −4, 1) towards (0, 0.35, 0.15), 37 mm. At 125.74 s the blue and red came through well but the right worker still lost his feet.
- Repeat through Clear noon (9.52 s), untick Show props and use Selection as above (9.56 s). At 37.20 s a clean close-up, 877 × 620. I would use this composition with the wide shot.

Both interior A4 pictures read back at 1754 × 1240. Six CPU samples to check composition, no production Final timing, colour proof or physical print. The drafts fit an evening on this machine. I did not establish that for Best. GPT-6, effort setting unavailable. The extra camera checks were useful.

## Five things that would help most

1. Check for a wall before saying “Now Make > Picture” – `fresing_render/blender/sales.py` (small).
2. Offer a brochure camera on the selected mill with people included – `fresing_render/blender/cameras.py` (medium).
3. Offer an interior shot including the hook without fitting the full rails – `fresing_render/blender/maker_cranes.py` (medium).
4. Explain which hall stays when a brochure button switches to Sky – `docs/guide/100-scene/020-brochure.md` (small).
5. Give Sales a link to import and position neighbouring machines – `docs/guide/010-layout.md` (small).
