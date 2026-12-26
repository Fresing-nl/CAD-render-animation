# Your own 360° photo for "Stand on its ground" – a short how-to (for the user guide)

Draft for the guide (task 0645). The camera is the owner's Insta360 X5; the steps hold for any 360° camera. Facts
about the X5 itself (its modes, its export) are taken from what such cameras usually offer – **check them in the
camera's own manual**; nothing here was tried with an X5.

**Where to stand**
1. Stand where the machine will stand – the middle of the spot, not its edge. The photo's ground is sharp only
   close to where it was taken (a 2k photo: about 1 cm per pixel at 2 m, 19 cm at 10 m, 73 cm at 20 m).
2. Pick open, flat ground: at least as far as the machine reaches, plus a few metres, with nothing standing up in
   it (cars, crates, fences, people). Upright things near the camera are laid flat on the ground and smear when you
   look from elsewhere. Far buildings, trees and sky are fine.
3. Mind the background behind the machine: turn the photo later ("Rotate light") so the nicest side is behind it.

**The camera**
4. On a tripod or a monopod with feet, **level** (the camera's own horizon level if it has one). A tilt of 1–2°
   shows as a sloping horizon behind the machine.
5. **Measure the camera's height**: from the ground to the middle of the lens, with a tape. Write it down – this is
   "Photo taken at". 1.5–1.7 m (eye height) suits most machines; for a big machine on a big site 2–3 m is better
   (the ground stays sharp further out). Lower than 1 m only for a small machine.
6. Leave the area round the tripod free of bags and the camera case. Step away (or behind a corner) for the shot –
   the photo sees all round.

**The light**
7. Sun: morning or afternoon (sun 20–45° high) gives shadows of a good length. Midday sun: short, hard shadows; low
   sun: long shadows and dark sides. Overcast is the easiest – soft shadows, no harsh contrast – and forgives a
   small mistake in the photo's height.
8. Don't shoot with the sun right behind a building edge or a tree: half-blocked sun makes the light unsteady.

**Exposure and the file Fresing Render needs**
9. Fresing Render reads a 360° photo as **.exr or .hdr** (a photo with the real brightness of the sun and sky; a
   normal JPG is cut off at white, so the sun is far too weak and the machine gets almost no shadow). So:
   - **best:** take exposure brackets (the same shot at several exposures, e.g. 5 shots 2 stops apart, in RAW/DNG if
     the camera allows), stitch them in the camera's desktop program to an equirectangular (2:1) picture and merge
     the brackets to one .exr / .hdr in an HDR program; keep the full resolution;
   - **quick:** the camera's own "HDR photo" mode gives a JPG with more range than a plain one – today the app does
     not take JPGs (a build option, see the page).
10. Turn off any "sky" or "beauty" filters; keep white balance fixed (daylight) for all brackets.

**Straight down (the tripod)**
11. The stitched photo shows the tripod's feet and its shadow straight down. Either paint it out in the stitching
    program (many have a "nadir patch" / logo option – use a plain one or none), or leave it: it lies under the
    machine, and the build's "Hide the tripod" (page item G) fills it.

**In Fresing Render**
12. Background → 360° photo → "Add my own…" picks the file; "Stand on its ground" on; set "Photo taken at" to the
    height you measured. Place a person (1.75 m, Props for scale) next to the machine and compare with a car or a
    door in the photo: if the person looks too big, the height is set too low.
