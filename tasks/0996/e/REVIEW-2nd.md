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
