# 1007c – Customer files and disclosure (second AI)

Review in progress on main `b6e93c8eb` (0.2.730), 30 Dec 2026. Paths below start in `fresing_render/` unless stated. Only made-up data.

## Findings so far, highest impact first

**A print handover can name parts that are absent from the model.** Import the public `tests/data/test_sequence.step` with two distinct names substituted for HOUSING and PULLEY. Save it, print at 1:100 with the defaults and read the PDF and `print.json` in the print folder. Only one of 13 parts printed. Both omitted names appeared in both files in the explanation of what was too small. The plate alone did not contain either. Sending the folder gives the recipient a partial parts list. `core/print_model.py:851–915`, `core/print_files.py:142–152,198–205`.

**Renaming the Web 3D file and numbering cameras still leaves exploded-view names.** Give the take-apart of SPINDLE.UNIT a unique title, select Hide part names and View names → Numbered, export to a neutral name and search both files. The camera name disappeared. The title survived in the HTML and in the GLB under `extras.fr_xview` despite the generic animation label (`blender/web3d_xview.py:92–96`, `blender/web3d.py:2657–2673`). This is documented deep in `docs/guide/100-scene/210-web3d.md:326`. It matters when a view is named after a confidential assembly. Rename the views too.

## What the recipient can read

Measured on Linux with bpy 5.2.3 LTS, the same saved assembly, distinct synthetic directory, file, part, scene, camera, exploded-view and queue labels. Repeated with the Web 3D switch on and off. Checked bytes, embedded model, EXIF, ffprobe stream and format tags, PDF properties and extracted text, unzipped 3MF and binary STL headers. The switch is local to Web 3D (`blender/ui_web3d.py:59`).

| Handout | Hide part names on | Off |
|---|---|---|
| Web page and its GLB, 512 px, live light | 13 parts, 7,178 triangles. Neither test part name. Camera name in page by default. Exploded title as above. Fresing Render generator | Both part names in GLB, also carried inside the page. A plain text search of the page misses encoded model data |
| Draft PNG, 960 × 540 | 72 dpi, colour information, no test names, path or application version. Blender stamping off | Same |
| Four-frame H.264 MP4 from the PNG using `blender/queue.py:3548` | Date and time, encoder Lavf62.12.100. No test names, path or Fresing version | Same |
| One binary STL and plate | STL header “Fresing Render” plus piece name (here a group), triangles. Plate 3MF has project title, scale, application and named piece | Same |
| How to build it PDF | Project and scale in Title, author Fresing Render, omitted names above | Same |
| Assembly instructions, seven steps | Title has project, Subject has assembly, author Fresing Render. Source CAD filename, parts, pictures and app version on sheets. View and project in output name. Eight separate PNGs. See `blender/instructions.py:514–555`, `core/instructions_sheet.py:46,143–152` | Same |
| Uncompressed project copy for a colleague | Geometry, source path including folder, both part names, scene, camera, view, shot, project, Blender 5.2.3 and app 0.2.730 survived a neutral filename | Same |

Filenames, directories and visible pixels are separate disclosures. Read labels, logos, captions, title cards and drawings before delivery. A 3D page lets the recipient recover geometry. No claim that a neutral filename conceals it.

## Render server, measured on loopback

Used `tests/render_farm.py:120–205`, the real receiver, sender and store, one stand-in rendering worker, the saved project and a marked STEP as an explicit attachment. This tests transfer and cleanup, not GPU rendering. Fresh server root per case. Count files recursively after the sender exits.

| Action | Frames back | Default | Delete it there at once |
|---|---:|---|---|
| Finish | 12 | 0 runs, 7 files, 35,483,706 bytes | 0 runs, 1 file, 152 bytes |
| Stop after two | 3 | Same | Same |
| Stop now after two | 2 | Same | Same |
| Kill sender after two | 2 | 1 run, 19 files, 70,968,295 bytes at interruption | Same |

Default left readable markers in two files under `users/<user>/files`. The 152-byte remainder had no marker. After sender loss, both cases fell to one file and zero runs with retention shortened to two seconds. The tick travels with the final DELETE. It cannot promise immediate removal after disconnection. `server/sender.py:735–751`, `receiver.py:198–209,270`, `farm.py:624–648,762–780`, `store.py:239–263` under server. Default seven days, periodic sweep, after completion/last contact for abandoned runs and last use for idle files. Running jobs can continue. Live references can keep shared files. The PC still has its fetched frames.

## Network findings

**The PC check can contact two more sites than the summary promises.** Compare `docs/COMPANY-USE.md:167` (“apart from the one update check”) with rows 10–11. Follow the Poly Haven and ambientCG PC checks with online access and online assets allowed. `pccheck/lines/app.py:3201,3258` calls `blender/lib_polyhaven.py:406–417` and `blender/lib_ambientcg.py:451–463`. They request `/types` and `/assets?type=hdri&limit=1` respectively. Both skip when offline. An IT department working from the summary would miss two destinations. Neither query needs customer data. Code trace.

### AI levels

In the open project call `blender/helper.py:525–541` with each level. No AI refused all 30 tools. Unknown level offered zero. Text only offered 28, returned the marked part through find_parts and the camera through model_summary, refused view_picture and film_still. Text and pictures offered all 30, returned the names and reached the picture code (no 3D view in background mode). See `core/helper_tools.py:339–363,621–640`. These are local calls. No AI provider connection found. A caller supplies the level, default Text only.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Offer a separate print handout with neutral identifiers including omission notes | core/print_model.py, print_sheet.py, print_files.py | M |
| Offer numbering of exploded titles everywhere in Web 3D | blender/web3d_xview.py, web3d.py, ui_web3d.py | S |
| Say when server deletion is still pending on loss of contact | server/sender.py, blender/ops_server.py, docs/COMPANY-USE.md | M |
| Include both asset probes in the PC check summary | docs/COMPANY-USE.md and the shipped copy | S |
