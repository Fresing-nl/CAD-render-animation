# 0996b – Transformer from trailer to foundation, 29 December 2026

**Stop at rigging. SAMPLE, not for real lifts.** The crane shows 58% at pick but the four-leg wire set fails at 164%. Hang warns that its master link will not fit. The drawing substitutes a longer one. I would stop here and ask for rated gear. Any further animation is only to review the software.

GPT-6, effort setting unavailable. Linux Blender 5.2.3 bpy, main 0256bb863. Guide and app controls in background, direct point coordinates. Elapsed action times exclude reading and typing.

1. Empty scene and I understand, 0.26 and 0.005 s. Made a disposable STEP in 4.8 s. Trailer bed 3.2 × 9 m, top 1.2 m, transformer 2.6 × 4.2 × 3 m, centre X 0.012 Y 0, foundation at (0,12), top 0.5 m.
2. Import and Use selected parts on Transformer, 1.88 s. Entered already had 39.312 t, Estimate. I must replace that with 90 t (simulated Weighed, contingency 1).
3. Place AT-500 at (−10,0), 8.22 s. Enter mass, Set up, Find lift points and four manual picks, 0.08 s. “No parts named like a lift point …” correctly sent me to Add lift point. Top face, ±1 and ±1.7 m from centre.
4. Wire WR-4L-52, 6 m, Above the load, 0.38 s. “crane use 57 %”. SH-55 and Above the load again, Hang on the hook, 0.51 s. 10.01 m radius, 58%, bottom 2 m above deck. “The set's own master link (inside 483 x 270 mm) does not go round this hook” and the drawing uses 630 × 353. Check result read in 0.005 s, C3 red, C4 84.7%.

## What the next engineer misses

**The PDF loses the hook-fit warning.** Repeat step 4, then 5–6. On page 1 “Shackles, gear” is green at 85%, specifically Shackle A. Search all seven pages with pdftotext for “master”, “link”, “483” and “630”. No matches. A person seeing only the sheet cannot tell the film shows a different link. This is a fit issue even if stronger slings are later specified. It is separate from master-link WLL in earlier gear-window reviews. See fresing_render/core/lifting_hook.py:507, blender/lifting_plan.py:535–559 and core/lifting_path.py:38. The sheet does show other failures clearly.

5. Set-down at (0,12,0.5), Propose and Check, 4.18 s together. “6 steps (23 joint moves), 41 s” and “worst: red (over entered limit), 258 moments worked out in 1765 ms.” Correctly caught the longer reach. At frame 703, 99.53 t / 75.50 t = 132%, radius 15.62 m. Also red for clearance to a trailer wheel, 0.51 m versus 3.05 m. Ground grey, no allowable given.
6. Plan sheet, 5.43 s. Opened A4 page 1 and read all pages as text. “7 pages (4 steps and the pick)” initially looked short. The four named ends are Hoist clear, Slew, Luff / telescope and Lower. The film also takes up slack and sets down. No 3D picture because I exported before Render image. SAMPLE warning present. Leg cross-check, 4 × 23.29 × cos(14.9°) ≈ 90 t. The sheet separates this from the planned 46.57 t per leg.
7. Build, 0.65 s. High camera and three trial renders, 2.25 s. Checked seven timeline positions in 0.02 s. Bottom at 1.200 m on frame 1, 1.201 at pick 49, 3.250 at 244, 0.550 at Lower 928 and 0.500 on the foundation at 1028, centred at (0,12). The load turned with the slew. I would want an orientation mark before agreeing the landing.
8. Rendered every tenth frame plus the last in Cycles, 26.13 s, encoded with FFmpeg in 0.30 s. Verified 104 frames at 25 fps, 4.16 s MP4. A noisy accelerated 320 × 180 overview shows the transfer, too small to verify the link visually. No live mouse checks, real-time queue render, rated replacement gear or engineering approval.

## Five things that would help most

1. Print the actual and substituted link dimensions beside Rigging — fresing_render/blender/lifting_plan.py.
2. Keep the fit warning beside Check after later messages replace it — fresing_render/blender/ui_lifting.py.
3. Label the green shackle check with exactly what it covers — fresing_render/core/lifting_path.py.
4. Distinguish the volume guess from a mass I entered myself — fresing_render/blender/lifting.py.
5. Show final load orientation at the landing marker — fresing_render/blender/lifting_zones.py.
