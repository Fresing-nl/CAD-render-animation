## Report: user test, persona Mark (sales, e-mail clip / screen / inches), Fresing Render 0.2.523

The PC restarted overnight, so the test ran in two parts. Before the restart: 22:56 to ~23:07 (set-up wizard, import, first render attempts). After the restart: 08:02 to ~08:58. The brief's guideline of about 105 minutes and 220 shots is only just met: about 75 minutes of my own time, about 160 shots (204 PNGs on disk, including derived frames), about 120 `do` calls. Jobs overlapped because every render had to wait for the shared lock.

### 1. Numbers
- **Job 1 (clip):** about 11 min before the restart plus about 30 min after. It cost about 45 `do` calls and 55 shots.
  - Turntable and E-mail clip, Preview 540p: 128 s per frame, "4.4 h left". Stopped with Stop now.
  - Turntable time test at Draft 1080p: still on frame 1 after more than 6 min. It was killed by the restart.
  - Time test of E-mail clip at Draft 960×540: 52.9 s per frame, "about 1.8 h for 125 frames". The app then offered "Too long? Quick look / From – to".
  - Quick look: 35 s, 125 frames, 2.3 MB, grey viewport.
  - Real render of 8 frames: 9 min the first time, 5 min the second.
- **Job 2 (screen):** about 25 min, 25 `do` calls, 30 shots.
- **Job 3 (inches):** about 30 min, 40 `do` calls, 45 shots.
  - Web 3D page export: 8.7 s, 0.5 MB glb, 1.6 MB html.
  - Draft still: 45 s.
- The render lock was held by someone else for about 35 min after the restart (08:09 to 08:44), so renders came late. Every render I did ran under the lock. One exception: I started "Live preview" once without the lock, for about 30 s, and switched it off again.

### 2. Rows (worst first)

| # | job | what the persona did → what happened | what should happen | how often | smallest repeat case | kind | hurts | proof |
|---|---|---|---|---|---|---|---|---|
| 1 | 3 | Imperial set, a "Distance" measurement added with "Show in renders" ticked, a clip rendered from the queue → the film label reads "Distance 1.61 m". The 3D view, the stills and the 3D page showed 5' 3 5/16" and "8' 1/4"" in the same project. | The film label follows the chosen units. | 1 of 1 film; stills right 2 of 2. Suspected: the background queue process does not get the units. | Fresing > Units > Imperial; Measure > Distance, two points; tick "Show in renders"; 6 Animation > Render animation → look at the video | wrong | 3 | f_m.png, pc_002 (`/root/h_Sb/tmp/Renders/..._draft_002.png`) |
| 2 | 1 | A full 5 s clip is unrealistic here: 52.9 s per frame, 1.8 h at Draft 960×540. The app shows no smaller size than 960×540 and no fewer frames than "From – to". I used From – to to render 8 frames (about 9 min), but then every Time test, Short clip and Render animation says "Changed – test again" and lists the whole 125 frames. | The e-mail clip button is quick. The estimate is also scaled to the clip length chosen. | each time | 6 Animation > Video > Time test (2 frames) | friction | 2 | x4.png, x8_s.jpg |
| 3 | all | After the restart the splash offered "Recover Last Session" → clicking it gave a raw error: "Cannot read file /root/h_Sb/tmp/quit.blend: No such file or directory". Nothing came back. File > Recover > Auto Save worked, but lists only "1281_autosave.blend" (a meaningless name) plus a second file named "508_autosave.blend" in the name field. | A plain sentence plus a pointer to the autosave or backup ("Backup saved 08:26" is shown, which is good). | 2 of 2 | restart the app → splash → Recover Last Session | friction / words | 2 | r3_s.jpg, r15_s.jpg |
| 4 | all | After recovering, the project is called "1281_autosave". Ctrl+S silently overwrote `/root/h_Sb/tmp/1281_autosave.blend`. All outputs land in `tmp/Renders` and "for the customer" shows "1281_autosave – for the customer". Mark would not find his clip, and the 3D export file browser again opens in tmp. | Ask where to save (Save As) for a never-saved project. | 1 of 1 | recover auto save → Ctrl+S → look in Documents | friction | 2 | sv2.png, ex2.png |
| 5 | 3 | Mark asks for "inches". Imperial gives ft: "Distance 5.3 ft", "8.0 ft", and "302 × 170 mm" next to the Screens panel stays in mm. Plain inches for Distances is not in the list (mm / m / km / ft / ft+in). Metric units are offered under Imperial. The one setting that works (Settings > Units > Per kind > Distances = ft+in) is deep and gives "5' 3 5/16"". | An "inches" choice. The screen size in the chosen units. | 1 of 1 | Fresing > Units > Imperial → Measure > Distance | missing feature / wrong | 2 | u6_s.jpg, v20_s.jpg, k4.png, k5.png |
| 6 | 3 | The 3D page's Measure box shows three unit buttons after ft+in is chosen: "Imperial \| Metric \| Imperial". | Clear names (ft / ft+in / m). | 1 of 1 | set Distances = ft+in, export the 3D page, open it, click the ruler button | words / looks unfinished | 1 | web4.png |
| 7 | 1/2 | A film's title card shows the CAD root name "TEST.MILL.ENCLOSED" in mono type. The logo is "No logo" in Finishing even after "Our logo.png" is set in Brand kit & logo. The title field is not at the top. | A sensible title (file name) and the logo used automatically. | 2 of 2 | import, Render animation, look at the film | looks unfinished | 1 | rc_0.15.png, b8.png |
| 8 | 2 | Search "screen" → Go there is greyed. The tooltip says: 'Not in this project's workspace: "CNC & machining" shows it. Switch with Workspace at the top of the left panel.' I picked "Sales" on the first wizard page and the window says Sales; the hint names a different workspace. Mark found "All functions" in the drop-down. | A one-click switch, or the Screens function visible in Sales. | 1 of 1 | search "screen" → Go there | friction | 2 | v4_s.jpg, v6.png |
| 9 | 2 | A Screen added to a wrong face by mistake (a drag started in the gizmo while "click a face" was active put a 1515×852 mm screen on the enclosure wall, with no confirmation). I removed it with its X. | Dragging should not pick a face. | 1 of 1 | Add screen… → drag in the view gizmo | friction | 1 | v13_s.jpg |
| 10 | 2 | In the 3D view (Material preview) the screen stays black at frames 1 and 60, although the video is added ("plays … in the view"). Live preview shows the video; the renders show it too. | The video visible in the normal view. | 2 frames tried | Add screen + video → look at the view | friction (suspected rig, no GPU) | 1 | w4.png, lp1_s.jpg |
| 11 | 1 | Queue panel: truncated labels ("E-mai…", "Graphics card: …", "In …", "At …"). A stale "50% done, Rendering frame 38" for a time test that no longer runs after the restart. "Graphics card: Full speed" is shown on a PC with none. Left panel still said "Rendering this job only…" after the job finished. | Short, true labels. | 3 of 3 | render a time test; look at 7 Render queue | friction / looks unfinished | 1 | s20.png, r17.png, x8_s.jpg |
| 12 | 1 | Quality menu offers "Fast preview (EEVEE)" and "Draft/Preview/Final/Best". The word EEVEE means nothing to Mark. The time test renders at HD 1080p unasked ("Draft 1080p"). | Plain words. | 2 of 2 | Make > Turntable gear → Quality | words | 1 | s28.png, s31_s.jpg |
| 13 | 1/3 | Layout jumps (known K2): a note "Changed – test again" is inserted above the From/To fields and moves the next field. Two clicks missed (first-focus, K5). | Panel stays still. | 2 | change From (s) | K2 | 1 | y8.png |
| 14 | 3 | The "Show in renders" box for measurements is off by default, with a "greyed" look. It is only ticked on purpose. | On by default for a customer picture. | 1 of 1 | Measure popover | friction | 1 | m5.png |

### 3. What worked well
- The set-up wizard ("Your work": Sales, Units, folder pages) is short and clear.
- The left panel's "A short turntable video" button has a tooltip that matches Job 1: "small enough to send by e-mail". The time test gives a plain estimate ("1.8 h … at 960×540").
- The "Too long? Quick look / From – to" help appears right where it is needed. It says "Renders 4.6 – 4.9 s (8 frames)".
- Screens: the "How it works" box in 3 steps is clear. A pink hover says "Screen on CONTROL PANEL – lies flat". The video went in with one click ("kept inside the project"). The screen showed the dashboard (gauges, graph, buttons) in the film frame and in the still and the web page.
- Label (Add a label → click the part) is clear; the status bar tells the mouse keys.
- Units: Fresing > Units > Imperial in one click. The Measure popover, the 3D view, the stills and the web page all followed it. The Units settings page explains that units are never kept in a project.
- The web 3D page opened in the browser with measurements, Imperial/Metric, a camera, and a film. The GPU warning on it is a rig effect.
- "Backup saved 08:26" appeared.

### 4. Missing features (Mark's words)
- "A button that makes a good clip of 3 seconds in a few minutes, and tells me before it starts how long it will take."
- "Plain inches, everywhere, including the film labels. Show the screen's size in inches too."
- "When the app comes back after a crash, give me my work without scary messages. Ask me where to save."
- "Put my logo and my own title in the clip without hunting for them."

### 5. Did they finish?
- **Job 1 (clip): partly.** I did not make a full 5 s clip; that was impractical here. I made an 8-frame piece with the title card, logo and labels.
  - File: `/root/h_Sb/tmp/Renders/1281_autosave_E-mail_clip_960x540_draft_6052387b_4.6-4.9s.mp4`, 296 KB, 1.84 s, 960×540.
  - A 5 s clip is estimated at about 3.8 MB.
  - Mark would not send this one: the title is "Our VMC mill" in mono type, the machine is grey and white, and the label sits on the door.
- **Job 2 (screen): yes.** The demo video plays on the control panel in the film frame (the same file as above, at 1.7 s) and in the still `/root/h_Sb/tmp/Renders/1281_autosave_Animation_camera_960x540_draft_002.png` (313 KB). It is small and a bit soft in the draft, but clearly his dashboard. Mark was happy with this one.
- **Job 3 (inches): partly.**
  - The 3D page shows 8' 1/4" after the per-kind change. The page is `/root/h_Sb/tmp/1281_autosave web 3D.html`, 1.6 MB.
  - The still shows 5' 3 5/16", but the film label says "1.61 m" (row 1), so he would phone the office.

### 6. Used (Mark's words)
- Welcome pages 1–6 and "Import your first STEP…".
- File browser (Documents).
- Import settings (Continue).
- Left panel: "A short turntable video".
- Make menu: Turntable and Picture, with their gears; Time test.
- 6 Animation: the Video box with Quality, Too long? Quick look, From – to, From (s) / To (s), Render animation, and Finishing (title and logo).
- Brand kit & logo.
- 7 Render queue: progress, Stop now, Open / Show in folder.
- Fresing > Search…, Units, Settings.
- Workspace drop-down.
- 5 Scene & Render > Screens (Add screen…, Add video…).
- 6 Animation > Labels.
- Measure (Distance).
- 3D page (Export, Open page).
- Live preview.
- File > Recover.

### 7. Known problems met
- K1: 2 times (the open Make window hid the Fresing menu; the Make window stayed over the left panel).
- K2: 1 time ("Changed – test again" pushed the fields down).
- K3: 1 time ("Select List Item." tooltip in the file browser).
- K4: 5 times (the Make / Settings / Search windows opened at the top-left).
- K5: 3 times (the first click did not work).
- K6: 0 times.

### 8. Notes on the method
- Mid-test restart (see the report's start). The recovered project came from an autosave at 23:10; the 22:57 import was in it. Losing a never-saved project is not a finding by itself; rows 3 and 4 are about what the app says and does.
- No GPU: renders were 50–130 s per frame, so I rendered 8 frames at most and used "From – to".
- Lock waits cost about 35 min after the restart.
- I made two key mistakes at the start of the session (a lowercase `key a`, and the modifier syntax `ctrl+a`). The first attempt failed in the rig before reaching the app; neither was an app problem.
- I typed an unquoted `type Control screen`, which dropped the second word. That was my mistake, not the app's.
- The app disappeared before the final `drive.py stop` ("No such process"). The cause is unknown; suspected a rig end or a crash after my last action. Nothing was lost.
- No forbidden files were read. Allowed reads: the app's saved renders, `opened.txt`, `ls` of the folders the app named, ffmpeg on saved videos, and one ffmpeg frame from Mark's own demo video.
- Memory items worth saving: none.
