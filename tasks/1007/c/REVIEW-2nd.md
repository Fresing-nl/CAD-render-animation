# 1007c – Customer files and disclosure (second AI)

Review in progress on main `b6e93c8eb` (0.2.730), 30 Dec 2026. Paths below start in `fresing_render/` unless stated. Only made-up data.

## Findings so far, highest impact first

**An unrelated customer's path travels in a saved project.** In A queue a still with distinctive shot and camera names. Leave it waiting. Open a blank B on the same PC and save it, then inspect B without loading the PC queue. In bpy I enabled desktop queue mode with `queue.use_store()` and called `queue.on_load`. Blank B went from zero rows to one. Reopening B with mirroring off returned **A's absolute .blend path, shot and camera** in `scene.fresing.queue[0]`. Both Hide settings, normal Save, Save Copy and the renderer's copy all carried these strings. A's test part name was absent. The recipient may never see A's row in the panel because loading replaces it. This also makes B a place to look when erasing A.

`blender/queue.py:314–359,634–652` copies all rows into a saved collection (`blender/props.py:3048–3050,10141`). `blender/queue.py:1614–1635` saves it again for rendering. This contradicts the separation expected in task 0515, line 19. Until fixed, keep a separate app profile per customer and check outgoing copies made with an empty queue. Do not clear live work to prepare a handover.

I also sent the blank scene's 428,790-byte render copy through the local server test below. A's absolute path was in the file on the server.

**Even a disabled printing option can send another customer's picture.** On an empty scene set printing.logo to a distinctive PNG and printing.base to false. Save a queue copy, write its normal `.outside.json` from `server_link.outside` and send a still to the loopback farm. The server kept all 233,060 bytes of the PNG, identical to the input. The logo is only used for a printed base (`blender/print_model.py:478–485`). `blender/server_link.py:248–285,468–525` collects file fields regardless of use. `server/sender.py:274–338` transfers them. Row 13 of the company guide says files the projects use. Even a still can disclose an unrelated source image. Check external references before sending.

**The design is recoverable after deleting its project and STEP.** Use the PC check's own-file import at draft and normal quality. After deletion both cache entries said “moved”. Import again by cache entry (`fresing.import_step(again=…, quality=…)`). Both finished, adding 13 parts each. On a private duplicate of that cache with film file marks, Clear import cache reported “Removed 3 stored imports”. It removed two directories. The third item, `film_files.json`, stayed with the full paths. `blender/ops_import.py:896–915` counts every item even when removal fails. A count cannot certify cleanup.

**A support log can identify other projects.** Follow `docs/guide/190-troubleshooting.md:267–268` after rendering to a customer-named folder. The guide asks for the whole picture log. The success path appends the full destination (`blender/ops_main.py:1326–1327`). Calling the same logger with the marked success line left the path readable in config (`blender/last_picture.py:148–165`). Earlier customers and user profile names can go along. Send only a reviewed, redacted excerpt.

**A material preview retained the project path.** Save a project, build a swatch scene and use `blender/material_pictures.py:185–226` in that session. Read the resulting 64 × 64 picture.png with a PNG metadata reader. The File field held the full .blend path after deletion. A shared materials folder could expose that path. This tests the renderer in the open project. A fresh worker with an empty file path may differ.

**A print handover can name parts that are absent from the model.** Import the public `tests/data/test_sequence.step` with two distinct names substituted for HOUSING and PULLEY. Save it, print at 1:100 with the defaults and read the PDF and `print.json` in the print folder. Only one of 13 parts printed. Both omitted names appeared in both files in the explanation of what was too small. The plate alone did not contain either. Sending the folder gives the recipient a partial parts list. `core/print_model.py:851–915`, `core/print_files.py:142–152,198–205`.

**Renaming the Web 3D file and numbering cameras still leaves exploded-view names.** Give the take-apart of SPINDLE.UNIT a unique title, select Hide part names and View names → Numbered, export to a neutral name and search both files. The camera name disappeared. The title survived in the HTML and in the GLB under `extras.fr_xview` despite the generic animation label (`blender/web3d_xview.py:92–96`, `blender/web3d.py:2657–2673`). This is documented deep in `docs/guide/100-scene/210-web3d.md:326`. It matters when a view is named after a confidential assembly. Rename the views too.

## What survived deleting the project folder

Made a fresh profile and temp folder, saved the renamed 13-part STEP and project together, used separate destinations for handovers and queue output. Gave the names one unique common suffix. Exercised the functions below via operators and their underlying writers in bpy, including a recovery copy, a Save As and a forced process exit after Copy. Deleted the synthetic source directory including its local backups. Before the follow-up imports, walked `/` and `/dev/shm`, including the workspace and temp, skipping other device and kernel trees and symlinks. Compared full paths and file bytes (ASCII, UTF-16 LE and BE, overlapping blocks to first hit). **245,545 regular files opened, 23,791,227,135 bytes read, 101 access denials. 81 matching files.** 58 in the deliberately separate export tree including controls, **23 elsewhere**, all in the test area. A match can be just the directory name. A miss can still contain the whole picture.

Numbers below count those 23. “Trace” means additional locations from code. C is Blender's user config (portable/config on the installed PC), D is Documents/Fresing Render, T the configured or system temp folder. Manual means the owner or administrator must check it, with no expiry on project deletion found.

| Place and repeat step | What was there | Who clears it and when |
|---|---|---|
| 5 · Import twice and stamp external files. Extension user cache, here DATAFILES/fresing_render/cache | Two CAD-name/hash folders each with tree.json and meshes.npz, names, source and shape. film_files.json has absolute paths, file information and hashes. I passed a marked image and STEP directly to Stamp.file as controls | Remove each import in the app. A later import can prune old formats. File marks roll at 20,000 entries, no age limit. Clear also walks unrelated cache directories. `blender/ops_import.py:30–38,917–951`, `importer/runner.py:410–434`, `blender/film_stamp.py:224–244`, `core/file_marks.py:15–16,100–138` |
| 3 · Back up an unsaved project, recover it, record a session | D/Backups/Unsaved projects and D/Recovered projects held full projects, one with a generic date name. C/fresing_backups.json held paths. Saved backups normally in adjacent Backups, also check custom base/name + hash and D/Backups/Projects fallback | On later successful backups for that project and folder, default newest five plus newest per day over seven calendar days. The 24-hour offer for an unsaved project is no deletion deadline. Recovered files and abandoned locations need manual checks. `core/backups.py:35–51,321–364,554–620`, `blender/backups.py:389–451,789–803` |
| 2 · Save and back up, inspect PNG text under user cache/thumbnails/large | Two hash-named 128 px PNGs with full Thumb::URI and Description, one for a temporary .part.blend in Backups. Other thumbnails had no marker | Blender or OS cache, manual verification. Measured on Linux |
| 3 · Add a job, update queue, leave it waiting | C/fresing_queue/queue.json and .bak contain names and paths. Render folder/_queue/copies/<id>/ held the project. Check .outside.json and damaged files too. Trace C/fresing_queue/runs/<time>/ for job lists, log, status and host | Remove finished rows, check the previous JSON too. Copy cleanup protects waiting, stopped, failed or active work. Later starts trim older finished run folders beyond 20. `blender/queue.py:584–598,703–729,764–786,1803–1816,2398–2415`, `core/queue_store.py:5–24,541–553` |
| 2 · Set backup directory, default template and a Location | C/fresing_settings.json and fresing_locations.json. Check broken copies, linked .frsetup and C/fresing_setups too. Settings written as v2, company guide line 45 shows v1 | Reset matching values and remove own setups manually. IT controls shared originals. `core/settings_file.py:7–31`, `core/locations.py:14–24,49–52` |
| 5 · Save own part, material, profile and surroundings to chosen folders under D | Parts/*.frpart parameters, Materials/<name>/material.json and picture.png, Library/Workspaces/*.json, Surroundings/*.frsurr with surroundings.json, picture.png and plan.png. Other materials can hold maps and material.blend | Manual in each configured library, including shared Locations, templates and presets. `blender/ops_parts_own.py:245–280`, `core/material_files.py:10–30`, `core/workshop_presets.py:500–526`, `blender/ops_usage.py:277–297` |
| 2 · Copy one part, flush and exit without quit handlers | T/fresing_clipboard/clipboard.json and clip-*.blend, 34,811,696 bytes with even an unselected part's name | Next Copy or writer's normal quit. Check after interruption. Known residue in task 0668, included for cleanup. `blender/clip_file.py:36–86,227–234`, `core/clip_file.py:117–149` |
| 1 · Log a picture save | C/fresing_pictures.log, destination and time | About 300 lines on later writes. See support finding |

### Other copies, including those a name search misses

- **PC check.** Ran own-file import. No marked name found in C/fresing_pccheck/{last_run.txt,history.json} or Desktop/Fresing Render PC check.html. Versions, computer specifications, timings and a derived model tag can remain. Separately fed the draft through the check's picture writer as own_gpu. It left a 240 × 135, 19,262-byte PNG under pictures/quick+own-<tag>/ with no matching name. The HTML contained the picture, the short text did not. Adding 41 other tags to the in-memory history evicted the row, leaving the picture. Manual check of both. `pccheck/runner.py:427–448,510–526,632–639`, `pccheck/core.py:190–215`. This was a CPU image, no GPU test.
- **Usage and remembered words.** Counted import.step once with the test override. C/fresing_usage.json held activity, no marker. Clear my usage retains pins, switches and hidden items, optionally the learning list. After the scan I called keep_words with a marked phrase then empty text. last_words returned the old phrase from C/fresing_look_words.json. Replace it with nonblank text or clear that store manually. `blender/usage.py:54–79,126–154`, `core/usage.py:219–231`, `blender/ops_looks_words.py:32–60`.
- **Handovers and working files.** The 58 include alternate saves and .blend1. Check every old and custom location, adjacent Renders (frames, tests, drafts, GLB), “<project> – for the customer”, Pictures/Fresing Render when unsaved, numbered “for 3D printing” folders, trials, plates, PDFs, print.json and instruction images. Manual. A separate 2,157-character v2 film fingerprint had no literal marker. It includes compressed numerical data as well as hashes. Keep it with its frames for cleanup. `docs/guide/190-troubleshooting.md:255–268`, `blender/print_model.py:488–525,589–618`, `blender/film_stamp.py:608–633`. Review notes in <project>_review are append-only and need manual removal from **each** saved location. C/fresing_review.json is the reusable writer identity.
- **Blender and crash traces.** C/recent-files.txt lists paths. Missing entries can disappear from the picker without erasing the list. Check file browser bookmarks too. T/quit.blend can be replaced at clean quit, [name_]PID_autosave.blend can survive interruption, *.crash.txt can identify a path. C/fresing_crash_start.json remembers crash name and time. Check manually. The exercised .blend.inuse lock had computer, login, PID and times, released normally. A 15-minute stale threshold is no promise of removal. `blender/ops_from_project.py:49–61`, `core/backups.py:428–478`, `blender/app_layout.py:15–22`, `blender/project_lock.py:1–27,114–155`.
- **Logs and temporary work, traced.** Console output beside the Windows executable starts afresh on the next windowed start. Inspect update and self-test logs manually for host, paths and errors. Check interrupted .fr_saving_ and .part files, T/fresing_helper_*, fresing_print_*, fresing_ws_*.png, _liquid or T/fresing_liquid and simulation caches for pictures or shapes. Temporary work can outlive normal cleanup after an interruption. Check cache/gear_pictures for custom previews, only old versions unused for 30 days are pruned. `winexe.py:231–250`, `selftest.py:88–114`, `blender/helper.py:383–414`, `render.py:545–570`, `ops_from_project.py:168–192`, `liquid.py:201–214`, `gear_pictures.py:21–27,84–111` under blender.
- **Other tools, traced.** Home/Toolbox or TOOLBOX_HOME can contain input and result files, job and status records. Inbox cleanup skips held jobs, normally after one day final or 30 days from creation. Check the other tool and D/House bakes including Waiting to be sent manually. `core/toolbox.py:4–7,788,819,1340–1355`.

## What the recipient can read

Measured on Linux with bpy 5.2.3 LTS, the same saved assembly, distinct synthetic directory, file, part, scene, camera, exploded-view and queue labels. Repeated with the Web 3D switch on and off. Checked bytes, embedded model, EXIF, ffprobe stream and format tags, PDF properties and extracted text, unzipped 3MF and binary STL headers. The switch is local to Web 3D (`blender/ui_web3d.py:59`).

| Handout | Hide part names on | Off |
|---|---|---|
| Web page and its GLB, 512 px, live light | 13 parts, 7,178 triangles. Neither test part name. Camera name in page by default. Exploded title as above. Fresing Render generator | Both part names in GLB, also carried inside the page. A plain text search of the page misses encoded model data |
| Draft PNG, 960 × 540 | 72 dpi, colour information, no test names, path or application version. Blender stamping off | Same |
| Four-frame H.264 MP4 from the PNG using `blender/queue.py:3548` | Date and time, encoder Lavf62.12.100. No test names, path or Fresing version | Same |
| Ordinary mesh export, whole and per part (`blender/ops_export_mesh.py:343–352,396–398`) | One whole and 13 individual STLs. All 80 header bytes zero, no marker in bodies. Individual filenames include CAD names | Same |
| Print set, one binary STL and plate | STL header “Fresing Render” plus piece name (here a group), triangles. Plate 3MF has project title, scale, application and named piece | Same |
| How to build it PDF | Project and scale in Title, author Fresing Render, omitted names above | Same |
| Assembly instructions, seven steps | Title has project, Subject has assembly, author Fresing Render. Source CAD filename, parts, pictures and app version on sheets. View and project in output name. Eight separate PNGs. See `blender/instructions.py:514–555`, `core/instructions_sheet.py:46,143–152` | Same |
| Uncompressed project copy for a colleague | Geometry, source path including folder, both part names, scene, camera, view, shot, project, a string matching the login, Blender 5.2.3 and app 0.2.730 survived a neutral filename | Same |

No PC name found in these handouts. No distinct login found outside the project copies in this table. The synthetic source directory did not include a login. A path under a real user profile can add one. The browser library's colour names gave a spurious substring match.

**Stamp control.** Repeat with Blender output stamps enabled for file, camera, scene and a note. At 360 × 204 the app's finished PNG showed directory text and the marked note in the pixels in both modes. A byte search for the text was negative. Used `blender/render.py:391,431,650–666` with reduced resolution and samples. Turn stamps off and inspect the image itself. The three HTML models extracted by `core/web3d_env.py:935–941` matched their GLBs byte for byte.

Filenames, directories and visible pixels are separate disclosures. Read labels, logos, captions, title cards and drawings before delivery. A 3D page lets the recipient recover geometry. No claim that a neutral filename conceals it.

### Send a report and review notes

**Send a report is a study on this revision** (`tasks/0673-first-test-users-and-send-a-report.md:99–122`). No such operator or report module in the shipped tree. I fetched the study at `e35458f3b` and exercised its report writer in memory, without opening mail. With each Hide setting the default ZIP held only report.txt. Current part, project, folder, login and PC were replaced. App and Blender versions stayed. An exploded title typed in the message and a bare earlier project's STEP filename in the supplied log both survived. The prototype's own leaks check returned an empty list. Repeat with a name outside the current objects and collections. See that revision's `blender/ops_report.py:126–146,241–280`, `core/report.py:188–230,420–509`. A promise that no names survive would be wrong. With explicit extras the bundler copies the supplied PNG and project intact. The UI would save a compressed project to temp and a separate screenshot beside the ZIP in Documents/Fresing Render/Reports. Only the temporary project is removed on success. No actual screenshot or email sent.

**Save As carries the note writer's login.** Append a marked film note via `review_things.store(scene).append`, then Save As under a neutral name in another folder. Both review directories held the writer file. `blender/review_things.py:700–727,942–1017` takes the initial name from the OS login. `core/review_store.py:3–24,159–185,582–607` writes names, IDs, times and text beside the project. Sending the enclosing folder includes this history. A lone project file and a folder are different handovers.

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

**Text only is a tool filter.** In the same local test a stored note's separate picture field was absent from list_notes, but the writer's login and words were present. Store a 678-byte thumbnail of the test render as literal text in a note (926 characters including the data URL prefix). Call note by ID. No AI refused. Both other levels returned text that decoded back to a 26 × 15 PNG. A larger control was truncated at 2,000 characters. `blender/helper.py:351–366`, `core/helper_tools.py:753–773`. This was supplied note content through the store interface, not a way to trigger screenshot capture. No network transmission observed or implied. Review free text before giving it to a helper.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Keep foreign PC queue rows out of all saved scenes, backups and render copies, test A then B | blender/queue.py, props.py, handlers.py | L |
| Send only render inputs and show the actual upload list | blender/server_link.py, server/sender.py | M |
| Count only verified removals and offer matching film path cleanup | blender/ops_import.py, core/file_marks.py | S |
| Omit path stamps on library previews | blender/material_pictures.py | S |
| Give support a redacted excerpt and preview, warn on full logs and attachments | blender/last_picture.py, docs/guide/190-troubleshooting.md, study 0673 | M |
| Show stamps, note authors and outgoing text before sharing | blender/render.py, review_things.py, helper.py | M |
| Offer a separate print handout with neutral identifiers including omission notes | core/print_model.py, print_sheet.py, print_files.py | M |
| Offer numbering of exploded titles everywhere in Web 3D | blender/web3d_xview.py, web3d.py, ui_web3d.py | S |
| Say when server deletion is still pending on loss of contact | server/sender.py, blender/ops_server.py, docs/COMPANY-USE.md | M |
| Include both asset probes in the PC check summary | docs/COMPANY-USE.md and the shipped copy | S |
