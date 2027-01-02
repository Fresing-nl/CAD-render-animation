# 1052f · Everything open before a model is there

Branch `task/1052f-open-before-a-model`, from `3272e3df3` on 1041f. [Pictures and steps](PROGRESS.md) · [Poll audit](POLLS.md)

The eight tabs and the scene outputs open on a blank file. Workspace and Client view choices still apply. The starting hint beside Make can be closed. Where an action needs parts, the panel offers Import and test pieces.

## Trying parts

1 Import adds editable parts. The three STEP examples are the app's own. Preparing the meshes with `tools/make_samples.py` took 7.78 s for the crane, 6.74 s for the car and 3.14 s for the truck. That work is done before shipping. The samples have their own IDs and a saved ownership mark. A real import still names the project. Removing samples drops their joints, preserves unrelated members of mixed joints and frees unused sample meshes. Collections stay.

Linux cloud, AMD EPYC 9V74, four-core CPU quota, no GPU. Final Blender 5.2.3 Python run in one empty project, first click to last, seconds per insertion.

| Box | Cylinder | Plate | Crane | Car | Truck | Person |
| --- | --- | --- | --- | --- | --- | --- |
| 1.234 | 0.007 | 0.010 | 0.106 | 0.152 | 0.144 | 0.099 |

The seven examples reopened as 89 parts and zero machines. Importing the public crane and removing all test pieces left its 20 parts.

## Scene first

- The first STEP or mesh import offers one placement question when a camera or sample is present. The last sample's actual footprint is used, including edits to the part. Replacing it leaves the other examples alone. A new camera leaves the old one available.
- A factor of ten either way triggers the size warning. With no sample, the reference is the camera's view width at the origin. Fit refreshes the surroundings, frames the view and adds a fitted camera. It never stretches a model or remodels terrain. Actual STEP blocks of 100 m and 1 m were imported into 1 m and 100 m setups respectively. Both gave the warning and fitted at the origin.
- Saved scenes already holds picture settings in a project. My set-up keeps app preferences. The new start uses the existing project template and Saved scenes settings, plus the active camera. It is local to this PC. New project offers it alongside the save prompt. The project keeps its own objects, generated landscapes and animation steps. Use a project copy for those.
- Tested on the public test machine with sea, 17:30 weather, RAL 5010, 42 mm camera, 1160 × 660, folder and Orbit. The values and camera matrix stayed identical. No customer files used.

## Checks

The new empty-project test failed before the change with only Import available. The PC check scene.before_import passed in 4.4 s. The independent tester found a blocked Parts library, a clipped shortcut, leftover joints and a missing hand-made colour on New. Fixed and retested. The desktop test uses Blender 4.3.2 with local compatibility adjustments for the older API. The official 5.2.3 executable download returned HTTP 403. The Python module is 5.2.3. No Windows or GPU claim.

Regenerated function, PC check and tour lists and recorded the sample mark as a choice. No queue, release or merge to main.

The tester opened all eight tabs, tried Live preview, ten camera presets, saving shots, six queue jobs and a built-in crane with a test load. In Blender 5.2.3 all 82 panels drew, including the panels needing an animation, sample house or milling setup. The tester caught disabled brochure buttons and a left-over milling bit row. The four brochure presets can now frame a scene. All eight brochure tests passed.

The brief specifies GPT-6.3 Astra · Medium. The running environment identifies Codex as GPT-6 and does not expose a more precise model or effort. Medium was a reasonable scope for the implementation. Independent desktop testing proved especially useful for finding actions that were still grey.

## Independent check and follow-up

The tester worked from 20:19:40 to 20:55:22 UTC including compatibility restarts. On this software-only machine Blender 4.3 EEVEE stalled during material previews after removing test pieces. With Workbench the same actions passed. The final session had no Python errors. The tester checked the seven pieces, a sample cutter and workpiece, removal, Undo, Redo, save and reopen. All eight tabs worked before, during and after using the crane. The personal start restored 25 looks, evening at 18:15, 952 × 518 and the 63 mm camera. Starting without it also worked.

[First full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53355482676) found nine failing jobs. The follow-up keeps the Toolbox notice available with no model, puts the blank-file hint in Make, hides saving the personal start in Client view, looks joints up by name after the scan, returns the seven names from the tour check, uses an integer PC check order and updates the old panel and app checks. The browser test for the guide timed out in local headless Chromium. The GitHub run did not flag this test.
