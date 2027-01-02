# 1017r · Whole interiors

[Owner’s pictures](../../1017_page/r/README.md) · [Progress](PROGRESS.md) · [Design references](../full/REF-k1.md#ten-whole-interiors)

## Scope and handoff

Started on `task/1017r-whole-interiors` from `origin/task/1041d-one-truck` at `5a00a9ea6`. Merged the second round through `70dcd99e6` in `5e9504200`. No 1017r changes to frame, suspension or crane files. The lead owns the review, queue and merge. All pushes use `[skip ci]`. No full run requested before the owner answers.

The brief requests GPT-6.3 Astra · High. The runtime identifies itself as Codex based on GPT-6. The picker variant and exact effort are unavailable here. High was appropriate given the number of conflicting combinations and saved choices.

## What changed

- In **Full detail** on a truck, **Inside the cab** opens with the five-step slider, ten pictured interiors and three colours. **More** includes a compatible material or seam across the interior, thread colour, individual parts and their colours, personal things, wear, dirt, random, reset and reuse. The earlier **Whole cab** choices remain available.
- Each interior expands into the existing cab choices. The room survey and the existing front and rear clearance rules decide which family member fits. The page lists substitutions or omissions. One Back action restores the previous order. Changing a subchoice by hand holds its parent fitting too, so another seat cannot silently replace a chosen armrest.
- A hand-selected colour or thread can follow one piece. The separate Full mesh keys carry the selected palette, grain coordinates and contact masks through the piece cache and split doors. The lower drawing levels use their old paths. No new geometry family or saved-project format.
- **Save as mine…** reuses the vehicle library. **Use saved interior** takes the inside and kit into another Full truck while preserving its cab and steering side. The existing personal-name filter also runs when transferring or varying the interior. Random varies covers and arrangement within the chosen style and step. Accessory quantity, wear and dirt stay independent.
- Added the guide entry and search question, a Learn step, a tour stop on the single truck with hazard lamps, a PC check, the function entry and the change note. Each of the ten page pictures comes from the fitted truck meshes.

## Local checks

Used the project Python with Blender 5.2.3 as a module. The first test failed on the missing cab sets module. The independent tester and later colour checks also reproduced failures before their fixes.

- All 380 default orders passed the cab layout and write/read checks across 19 sizes, both steering sides and ten interiors. All ten styles also passed all five steps on the high square sleeper. Switching to Automatic and back restored the interior. A coupled truck kept its trailer.
- The 21 focused checks on the merged branch passed. These include the new page, actual Blender operators and slider properties, split and joined mesh caches, old defaults, guide search aliases, lesson links and the function list. The broader vehicle and joined cab run had 41 passes and one failure because the tour title was two characters too long. Shortened it and reran the stop and four related checks, all green.
- The lesson placed the fitted truck. The tour kept a queue of four with one changed by hand, a single hazard truck and no vehicle faults. The new PC check ran its save and transfer to a right-hand drive electric day cab. The typed test name stayed out of the saved text.
- The guide built. After moving the upholstery words into the heading, the search aliases and the guide question passed. The pinned MiniSearch comparison passed with a warning on an existing camera question.
- The 1023g checker on the high square sleeper, seed 3, found no added rows by type, names and multiplicity for the ten interiors against the same truck as supplied. The reference already has eight distinct rows. Rechecked Curved saloon separately after removing the drawer that competed with its table.
- `check.py --inside` measured a maximum of **257,674** interior triangles in the 380 orders. For the ten interiors on the high square sleeper the maxima were **230,142** inside, **110,048** behind the panels and **773,335** on the whole truck. Limits are 350,000, 250,000 and 1,500,000 respectively. Geometry counts reuse identical meshes across colours.
- Loaded motion checks passed for all 38 size and hand pairs. Each shell was posed shut, halfway and open with doors, hatch and tilt. Each style used the Full personal load. The check compared distances between fitting origins under tilt, tested available mounts for each catalogue item and checked the loaded accessory envelopes against each other. The site cab’s page option `sleeper` maps to the `sleeper_low` shell. Corrected that comparison in the test and reran site and town.
- Chromium's direct file launch timed out. Playwright identified the cloud policy blocking file URLs. The same browser test passed against the built guide HTML loaded in memory in headless Chromium at 1920 × 1080. It exercised the search keys, results, table of contents and section navigation.

## Independent comparison and corrections

The independent tester made no edits. The wheel angle and room beside the bunk matched the cues in c35. They picked out the cups and drapes at step two, the pale wheel like c56 at three, and the bolsters and armrests at four. Step five was close to four from this angle, so the page also looks back at the bed and lights. Town rounds now uses a day cab. Night trunk has a clear view past the upper bunk. The stock wheel and dash still look lighter than c32, c55 and c77.

Their tests caught hand-picked armrests and consoles giving way to a lever or bench. The new cases keep those picks. A book placed on an unavailable bunk could reset the cab. The page now refuses that change and keeps the previous order. Independent retests covered the hand picks and removal of names.

## What remains for review

- These are the ten combinations built with the joined shelf of available fittings. The names describe a style. They do not switch the truck to a particular shell, promise every reference accessory, or add a new travel seat. Some shells need the standard tunnel, a smaller locker or no bunk. Personal things come from the separate 1017m controls.
- The owner pictures are inspection renders from the parts with glass left clear, studio lights and reduced night fill. The hatch and stripped-panel views link to the unchanged assemblies in 1017o and 1017q. The hand-picked seat picture shows the result after returning from step five to two.
- The machine's standalone Blender is 4.3.2 and the matching 5.2.3 desktop download was unavailable. The UI checks used registered 5.2.3 operators, properties, and a simulated layout. No live window screenshot or Windows GPU check. The owner should judge the trim, readability of the pictures and distance between steps four and five.
- The geometry checker compares one cab at rest. The motion and accessory checks cover shell motion, fitting locations and mounting rules. They cannot rule out every mesh intersection or light leak in every hand-built combination. The full CI run, owner approval and merge to main remain with the lead.

## Repeating the measurements

Run the scripts under `tasks/1017_page/r/` with the project’s bpy Python. `render.py` accepts view names or renders the page, then `render.py --icons` makes the ten previews. `check.py --inside` measures every interior, `check.py --compare` compares checker rows, and `motion.py` checks the loaded cabs. The latter also accepts individual cab family names.
