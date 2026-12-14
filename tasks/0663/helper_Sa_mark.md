## Report: user test, persona Mark (sales, brochure / fair film / customer file), Fresing Render 0.2.523

- **Restart:** the test PC was restarted between 13 Dec 23:07 and 14 Dec 08:02. Work before and after the restart is counted together.
- **Job 1 (brochure picture):** 22:56–23:07 and 08:02–08:10, about 19 min wall time. About 70 `do` calls and 72 shots (this includes setup and import).
- **Job 2 (fair film):** 08:10–08:43, 33 min, of which about 10 min was waiting for the render lock. About 80 calls and 82 shots.
- **Job 3 (customer file and lock):** 08:24–08:27 and 08:42–08:45, about 8 min of real work (20 min counting the time it was interleaved with job 2). About 21 calls, 21 app shots and 6 browser shots. This is under the 30-shot target: the job went smoothly and quickly.
- **Waits shown by the app:**
  - Import of `Mill.step` (51 parts): about 20 s.
  - "Draft first look" picture (960×540): the app said "About 2 min left", it took 2 min 28 s.
  - Quick look MP4: a few seconds.
  - Animation piece at HD/Preview: "259 s per frame, about 4.5 h left" – stopped.
  - Small/Draft: "60 s per frame, 35 min left" – stopped.
  - EEVEE (Fast preview) 37 frames: "35 s per frame, 20 min" – stopped.
  - EEVEE 5 frames: done in about 3 min.
  - 3D page export: 9.8 s (0.7 MB model, 1.85 MB page).

## 2. Rows

| # | job | what the persona did → what happened | what should happen | how often | smallest repeat case | kind | hurts | proof |
|---|---|---|---|---|---|---|---|---|
| 1 | 2 | Wanted "doors open, table moves". Product video said "Left out: the machine's motions (no joint…)". Sales says joints "are made in a workspace with joints, e.g. Machine builder". There he had to pick parts in 2 Structure and click "a flat face that points the way it slides". | A sales user needs a "doors open / table moves" choice, or a hint that the engineer must set the motions up | 1 of 1 | Import → Make > Product video → read the status line → 4 Motion > Joints | missing feature | 3 | j2_05, j2_12, j2_22 |
| 2 | 2 | Clicked "Render animation" in the Animation window. Nothing changed in that window. The job was quietly added to the queue and started with no time warning, although the window says "Render animation says its time first". The queue then showed 4.5 h. | Show it started and how long, before it starts | 2 of 2 | Make > Animation → Render animation → look at the window | friction | 2 | j2_58, j2_67 |
| 3 | 1 | Queue job from the ready job (made before the restart) shows "Failed" with raw log text: "Renderer stopped unexpectedly: 00:00.051 color_management \| Using OCIO=/root/blender-…", plus "Project: Mill (another project – remove…)". | One plain sentence | 1 | Start the ready job, stop it, restart the app, 7 Render queue → click the row | words | 2 | j2_66 |
| 4 | 1/3 | After "Open the backup", plain Save (Ctrl+S, File > Save) gave no visible message. It quietly saved as "Recovered project 2026-12-13 23-09" in "Recovered projects". Pictures, videos and the 3D page all went there too. The 3D page says outputs go to "Mill quote – for the customer", but the file landed in the project folder. | Ask for a name on the first save; put outputs where the text says | 2 of 2 (save); 1 (3D page) | Restart → Open the backup → Ctrl+S → nothing seen; Make > 3D page > Export → see the folder | wrong / words | 2 | r_04, r_07, j3_19, j3_21 |
| 5 | 3 | Client view: anyone can do Fresing > Unlock… > "Leave it". No PIN. | A PIN or password, so the customer cannot leave it | 1 | Workspace > Client view → Fresing > Unlock… | missing feature | 2 | j3_16 |
| 6 | all | (suspected) At the end the app was no longer running ("nothing to stop"), about 1 min after the last click, with no action in between. | App stays open | 1 | Export 3D page → Show in folder → wait | crash (suspected) | 3 if real | — |
| 7 | 1 | Import settings window opened narrow: cut texts ("RAL 7040 Win…", "All pa…") and no Continue button until a scroll widened it. | Full width with Continue visible | 1 of 1 | Import first STEP → pick file → Import STEP | looks unfinished | 2 | j1_12, j1_13 |
| 8 | 2 | Queue page says "Graphics card: Full speed" on a PC with no graphics card. Changing Size in the Animation window also changed already-stopped jobs to 540p. Stopped jobs pile up. | True words; old jobs keep their settings | every job | 7 Render queue → click a job | wrong | 1 | j2_63, j2_73 |
| 9 | 1 | The logo shows as a plain grey box in the normal view; it is only visible with Live preview. A logo with a white background gets a white box until "White see-through" is ticked. | Show the logo itself; maybe tick see-through by itself | 1 | Logos & stickers → Picture → Add decal… → click | friction | 1 | j1_38_c, r_09_c |
| 10 | 2/3 | The workspace drop-down paints a full-width black band over the 3D view. | Only the list | 2 of 2 | Click the workspace drop-down | looks unfinished | 1 | j2_13, j3_02 |
| 11 | 2 | A tooltip stays painted over the Animation window and the queue until the mouse comes back. | Tooltip goes away | 2 | Hover "Only a piece of the film" → move to the view | looks unfinished | 1 | j2_48_c, j2_64_c |
| 12 | 2 | "Make" in the view header moves between workspaces (x 1262 → 1040 → 1520). In Machine builder the Make list has no Product video and no 3D page. | Fixed place | 3 | Switch workspace, look at the header | friction | 1 | j2_45, j3_05 |
| 13 | 2 | In the rendered clip at 9 s the machine's top is cut off by the frame, and the machine sits off-centre. | Whole machine in frame | 1 | Product video, 20 s, frame at 9 s | looks unfinished | 1 | ev_frame.png |
| 14 | all | Words Mark doesn't know: "Cycles" (setup), "Fast preview (EEVEE)", "decal", "Texture size". The ready-job window keeps the title "A picture in morning light" after he picked Overcast studio. The 3D page shows the file name "Mill quote web 3D" and the view name "Brochure camera" to the customer. | Plain words | — | — | words | 1 | j1_05, j2_70_c, j1_19, web1 |
| 15 | 1 | The Render queue header says "5% done" after the restart, while nothing is rendering. | "1 stopped" | 1 | Restart → Open the backup | wrong | 1 | r_02 |
| 16 | 1 | Double-click on a folder in the file window did nothing; the left "Documents" link worked. Possibly the test rig (suspected). | Opens the folder | 2 of 2 | Logo Picture folder icon → double-click Documents | friction | 1 | j1_33, j1_34 |

## 3. What worked well
- **Restart:** the start-up card "Work that was never saved, from 13 Dec 23:09 (8 h 53 min old) → Open the backup" brought back everything – logo, camera, settings. "Backup saved hh:mm" kept showing during work.
- **Picture:** the ready job made a well-framed "Brochure camera". "Draft first look (960×540)" was clear and gave a good, clean brochure-style picture on white with the logo. Overcast studio and "White, endless" were easy one-click choices.
- **Tooltips:** clear for "Move with the mouse", "White see-through", "Only a piece of the film", 3D page and Product video.
- **Film:** "Product video settings" with Length "About 20 s", Take apart "None" and a Title. The status line explained what was left out. Quick look made an MP4 in seconds.
- **3D page:** one 1.85 MB file. It turns, zooms and plays the door/table motion, works on a phone, has "Made with Fresing Render", and part names were hidden.
- **Client view:** Delete, drag and Ctrl+Z are refused with a plain status message. The right-click menu offers only Zoom to it / Hide / Show only this / Show all.

## 4. Missing features (Mark)
- "Just let me tick 'doors open' and 'table moves' – I don't build joints."
- "A PIN on the customer lock."
- "Tell me where my files went – one folder for the customer."
- "A 'film for the fair' button that warns me how long it takes before it starts."

## 5. Did they finish?
- **Job 1: yes, small size.** `/root/h_Sa/Documents/Fresing Render/Recovered projects/Renders/Mill_quote_Brochure_camera_960x540_draft.png` (304 KB). Mark: "Nice – I'd send it." A Final 1920×1080 was not tried (too slow here).
- **Job 2: partly.** Only a 5-frame EEVEE piece: `…/Renders/Mill_quote_Product_video_960x540_eevee_8a2b0fb4_9.0-9.2s.mp4` (9 KB, 0.2 s), plus a 2.5 s quick look (99 KB). The door and table do move, but the top of the machine is cut off. Realistically Mark would have phoned the office at the joints step.
- **Job 3: yes.** `/root/h_Sa/Documents/Fresing Render/Recovered projects/Mill quote web 3D.html` (1.85 MB). The Client view lock works but has no PIN. Mark would send the page.

## 6. Used
- **Job 1:** setup wizard (Sales), Import STEP, the ready job "A picture in morning light", Search ("logo"), 3 Looks > Logos & stickers (Picture, Add decal…, Move with the mouse, White see-through), 5 Scene & Render light looks, camera-view button, Live preview, Make > Picture > Draft first look, Show in folder, File > Save As.
- **Job 2:** Make > Product video, 6 Animation > Product video settings, workspace drop-down (Machine builder / Sales), 2 Structure tree search, 4 Motion > Add slide joint, Distance/Limits, Everything back to CAD position, Build & play, timeline, Make > Animation window (Only a piece, Size, Quality, Quick look, Render animation, Time test), 7 Render queue (Stop now).
- **Job 3:** Make > 3D page > Export…, Show in folder, Client view workspace, right-click menu, Fresing > Unlock…, the page in a browser.

## 7. Known problems met
- K1: 2 (ready-job window over the left panel; Animation window over the workspace switcher).
- K2: 2 (side panel jumped after picking the logo and after Add decal; no misclick).
- K3: 4.
- K4: 4 (ready job, Picture, Animation and 3D page windows).
- K5: 2 (door click; first Render animation click possibly).
- K6: 0.

## 8. Method notes
- **Restart and render lock:**
  - The PC restart was not the persona's doing. What the app said about it is in rows 3 and 15 and in "What worked well".
  - The render lock was busy for long stretches (about 12 min before the stop, about 10 min in job 2), so steps were interleaved.
  - In the first session I clicked Make on the ready job before reading that the lock was taken, then stopped it within about 30 s.
- **Slow PC:** because of it, only draft/tiny renders were made, and I switched to EEVEE.
- **Browser:** the red "drawn without the graphics card" banner on the 3D page comes from the test browser, not a finding.
- **Persona:** I continued past the joints step as a curious user; the real Mark would likely have stopped there.
- **Rules check:** only Windows keys were used (Ctrl+S, Ctrl+Z, Ctrl+A, Delete, Esc, Return). No app files or logs were read; I only listed folders the app said it saved into.
- **Shots:** kept in `/root/d_Sa`.
