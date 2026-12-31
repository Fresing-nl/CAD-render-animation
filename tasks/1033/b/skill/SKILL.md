---
name: look-real
description: Use when making or reviewing a close-up prop for Fresing Render, from first reference photos to a matched comparison and a lighter model.
---

# Will it pass at the distance in the brief?

Work on one difficult example first. Keep the approved model, its footprint, attachment points, choices and moving parts available for comparison. Follow the task's file and publication rules. This skill grants no permission to share a file.

## Start with evidence

- [ ] Write the shot down. Give the shortest distance, focal length or field width, output pixels and what moves. Pick a second, less flattering angle. Save the original from both.
- [ ] Find a dimensioned drawing or measure the real thing. Gather a front, side, three-quarter, underside or attachment detail and a view in use. Use one variant for proportions. Keep a source link and mark guesses. If all you have is one picture, say which dimensions it cannot show.
- [ ] Work locally. Never send owner or client material to a service. Only publish original or explicitly cleared work. Keep unlicensed photos, their overlays and comparisons off Git. Check the right to redistribute source files separately from the right to sell a picture.
- [ ] Before drawing, name five differences you can point at. Include one that changes the silhouette, one joint and one material. Say what would count as fixed. For a hand mic, follow the cord from the socket to the boot and check where a thumb can press.

## Get the view and shape right first

1. Set real units. Match a perspective camera to the reference, with its crop, horizon and object orientation. Use known dimensions and widely spaced landmarks on different planes. Reserve a feature for checking. Record the pixel errors and any estimated lens. A good fit to one view cannot establish depth.
2. Build the large masses in grey. Overlay a thin, contrasting line from the render's alpha on the photo without stretching either. Check negative spaces too. If all corners drift together, revisit the camera. If only one shoulder misses, change that section of the shape. Recheck the second angle.
3. Build as it is made. Fold sheet around a return. Give a casting draft, blends and a split line. Cut holes that show through. Join a grip from changing cross-sections. For cloth, cut panels, join edges, fill or drape, then let contact flatten the bottom. Keep the fast simple shape for distant shots if it holds up there.
4. Spend geometry on contours, gaps, contact, moving controls and shadows. Vary radii by process. In a raking light, look for a narrow highlight, a break at the joint and no black shading streaks. Bake small relief to a tangent normal map where it leaves the outline alone. Check the low mesh under a moving light.
5. Give adjoining materials different reflections. Check texture scale in millimetres. Use readable, original legends where controls need them. Put wear where a hand, tool or floor could cause it. Leave protected edges clean.

## Check the result

- [ ] Compare outline, thickness and edge radius, missing parts, joins, surface, writing, wear, light and camera. Mark each **seen**, **wrong** or **hidden** with one observation. Never score a hidden detail as a pass.
- [ ] Inspect a full-size crop and the intended frame. Keep lens, distance, pose, exposure, light and crop fixed for the before and after. Disclose unavoidable changes. Check for floating feet, intersecting cables, blocked controls, mirrored text and gaps when parts move.
- [ ] Make an unlabelled pair beside the reference locally. Keep the key separately. Ask an independent viewer which gives itself away and where. Fix the biggest visible miss first. Record unresolved differences before scaling to a family.
- [ ] Report model and variant, dimensions, distance, triangles after modifiers, texture sizes, elapsed time and machine. Name the expensive detail. Compare the lighter version in the same shot before recommending it.

## Optional local helpers

Both assistants can follow this page alone. The three helpers live only on the [1033b study branch](https://github.com/Fresing-nl/CAD-render-animation/tree/task/1033b-look-real/tasks/1033/b/skill). Read them before use. They require no service. Work in a disposable scene and a fresh output directory.

- **camera.py** exposes `match(scene, (width, height), points, pixels, start, lens=42., solve_lens=False)` in Blender 5.2 Python with NumPy. Give at least six non-coplanar XYZ points in metres and the same points in pixels from top left. Start near the answer with camera XYZ and Blender XYZ Euler angles in radians. Lens is mm on a 36 mm horizontal gate. Use a fixed known lens when possible. The function adds a camera, sets square pixels and returns the camera and point errors. Assumes centred, undistorted perspective. For a worked example see [radio.py](https://github.com/Fresing-nl/CAD-render-animation/blob/task/1033b-look-real/tasks/1033/b/radio.py).
- **outline.py** takes `photo.jpg render.png outline.png` in that order. Render RGBA with transparent film and hide the floor. Match the oriented photo's exact pixel dimensions. Only the alpha boundary is traced.
- **pair.py** takes `photo.jpg render.png pair.jpg shuffle`. The last argument is optional. It randomises the order and prints the key to the terminal. Use two opaque pictures with similar backgrounds for a blind choice. Both picture helpers use Python with Pillow and require a new output name.
