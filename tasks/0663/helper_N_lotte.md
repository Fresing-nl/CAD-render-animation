## Report: Lotte (newcomer), user test of Fresing Render 0.2.523. Shots are in /root/d_N. Reading the guide pages was not possible in this rig (they open in a browser).

## 1. Numbers
- **Session 1:** 22:56–23:07 UTC (13 Dec). 30 `do` calls, 74 shots.
- **Restart:** the coordinator restarted the PC. I started the app again 08:02 (14 Dec); session 2 ran to ~08:20. Another ~25 `do` calls, ~58 shots (132 PNGs in all, some are crops).
- **The app died once mid-session 2** (see row 1) and I restarted it at 08:15.
- Per job, wall time and shots:
  - **Job 1** (set-up and light look): ~4 min, 19 shots.
  - **Job 2** (lessons): ~10 min, 30 shots.
  - **Job 3** (help): ~8 min, 17 shots.
  - **Job 4** (crane): ~10 min, 45 shots.
  - **Budget:** all jobs fell short of 20 min / 30 shots each. The rig is fast and Lotte never got stuck. About 130 of 240 shots used.
- The app's own waits:
  - The Learning hub background build said "about 3 min left" for its whole run (project 1 to ~28 of 71 in ~4 min).
  - The PC check took ~20 s.
  - The STEP import took ~16 s.
  - **No render** was done. A render lock held by someone else existed (`/root/render_lock`), so I made none.

## 2. Rows, worst first

| # | job | what Lotte did → what happened | should happen | how often | smallest repeat | kind | hurts | proof |
|---|---|---|---|---|---|---|---|---|
| 1 | 3 | Fresing menu > Search..., typed "turntable video", Return, in a project with a red-coloured crane. The app stopped answering for 7+ minutes, then was gone. Restarted: no "never saved" offer this time, no word about the closing. | No crash. If it closes, say so and offer the lost work. | 1 of 2 (not repeated: the same steps after a restart worked) | Import Crane A.step, change a colour group, Fresing > Search..., type, Return | crash (suspected) | 3 | c01 |
| 2 | 4 | "Get all of it back": right-click empty space > "Zoom to all", and View > Frame All (both 2 of 2). Crane became a speck inside a huge dark rectangle. Home key framed it well. | Every "show everything" way gives the same good view. | 2 of 2 | Import Crane A.step, zoom in, pan away. Right-click empty space > Zoom to all (or View > Frame All) | wrong | 3 | r43, r46, r48 |
| 3 | 4 | Wanted a colour on the selected crane/part. Typed a colour in "Material groups" > Colour. The whole colour group turned red (base + trolley box), not what she had selected. | A "colour what I selected" route, or a clear hint that a colour belongs to a group. | 1 of 1 | Import Crane A.step, pick Top, click base, 3 Looks > Colour field > type D01010 | friction | 2 | r38 |
| 4 | 4 | Pick "Top" (whole crane) and click it: the breadcrumb says TEST.CRANE but no orange outline shows, and the Looks panel still says "TROLLEY". | Outline on the whole selection; the panel names what is selected. | 1 of 1 | Pick Top, click the base | wrong | 2 | r32, r34, r36 |
| 5 | 4 | The default Pick "1" gives different results by where she clicks: the trolley selects the whole trolley assembly (3 parts), the base selects one part. Hide then hid only the box. The tooltip (Part / Sub / 1 2 3 / Top) explains it, but a first click does not match what she expected. | One-line hint at first selection, or a default that fits the lesson text. | 3 of 3 | Click the trolley, then the base | words | 2 | r18, r26 |
| 6 | 2 | Lesson "Select parts", step 2 says "click the trolley". Selecting more than the trolley (3 parts) still counted. The next step also jumped to "The trolley is selected" after I clicked the BOOM.ASM row. The view jumped each step. | The step checks what the text asks for. | 1 of 1 | "Select parts" Build it yourself | wrong | 2 | s50, s54 |
| 7 | 2 | In the Lay vessel lesson, Show me ends with a red warning in the cable panel ("bends tighter than its smallest bend at 'CABLE ROLLER': 0.16 m, MBR 1.2 m"). The camera sits inside the machine, dark, so the cable cannot be followed. The final picture is dark. The text is full of jargon (carousel, sheave, tensioner). | A finished, readable demo with no red error. | 1 of 1 | Learn > Lay vessel > Show me, Next ×8 | looks unfinished | 2 | s40, s44, s45 |
| 8 | 2 | Lesson steps open the Workspace panel in the left column, which pushes the lesson's Back / Next out of sight; Lotte must scroll to find them. | Lesson buttons stay put. | 1 of 1 | "How the app works" Show me, Next ×3 | friction | 2 | s31, s33 |
| 9 | 2 | "Open the Learning hub" did nothing while the hub was still being built, with no message. Layout text jumped (known K2), so clicks missed. Fresing > Learn... worked. | A message such as "still being made", or a button that works. | 3 of 3 | Set-up > Make it now, then click Open the Learning hub | friction | 2 | s20–s24 |
| 10 | 1 | The set-up wizard has no light/dark question. The light look is hidden at Fresing > Look: Dark > Fresing Light. After switching, the 3D view stays mid-grey and the top bar buttons, search field and workspace box stay dark. | Ask during set-up; a fully light look. | 1 of 1 | Fresing > Look | friction / looks unfinished | 2 | s14, s16 |
| 11 | 2 | Lesson "Move the view" asks for "Press 1 on the number pad" and "Press . on the number pad". A laptop may have none. (View > Frame Selected is named as a second way for the last step.) | A way without a number pad. | 1 of 1 | "Move the view" Build it yourself, step 5 | words | 1 | s60 |
| 12 | 3 | Search for "how do I make a part move" gives 20 results. The top guide answer is right. But the function list starts with "Move joint step", "Exploded views", then unrelated hits (Colours, 5th axis, Logos). | Joints (Add joint) near the top. | 1 of 1 | Search: how do I make a part move | friction | 1 | s69, s72 |
| 13 | 3 | A search guide hit opens in a web browser (a redirect page). I could not see the guide text. An extra click on the ▶ opened the whole guide. | n/a (method limit) | – | – | note | 1 | s68 |
| 14 | 2 | "Show me" on search result Turntable video jumped into the last step (7 of 7) of the "Animate a camera" lesson. It left the crane tiny in a big rectangle, and did not show the turntable steps. | It starts at the step for that function. | 1 of 1 | Search "turntable video" > Show me | wrong | 1 | c06 |
| 15 | 1 | Wording: tooltip "You do just pictures of my models"; set-up step 3 says "Cycles" and "Live preview". "About 3 min left" never changed. The Learn window's grey description text is low contrast on grey. | Plain, true words. | 1 of 1 | Set-up steps 2 and 3 | words | 1 | s03, s05, s26 |

## 3. What worked well
- **Set-up wizard:** 6 steps, a "Skip set-up" link, the work picks ("Sales / presentations", "Just pictures of my models") shown as "New projects start in: Sales + Quick render".
- **After the restart:** the app kept her light look and her workspace, and showed no set-up again.
- **Restart recovery:** the first time, a card said "Work that was never saved, from 13 Dec 23:10 (8 h 52 min old)" with "Open the backup" / "Cancel". The backup opened as a new file.
- **Lessons:**
  - Show me and Build it yourself work; "Do it for me" is on the card.
  - The "Lesson finished: everything you made stays in the project. Save it to keep it." card.
  - A warning before a lesson replaces an unsaved project.
- **Search:** the left "Search the app..." field and Fresing > Search.... Each result has Go there / Show me / Guide.
- **Quote question:** "How do I make a good picture for a quote?" is answered by a top guide hit.
- **What's next card:** "A picture in morning light / A short turntable video / Make a part move".
- **Pick bar tooltip** on Part / Sub / 1 2 3 / Top, and the breadcrumb TEST.CRANE > TROLLEY.ASM > TROLLEY.
- **Right-click on a part:** Find in / Zoom to it / Hide / Show only this.
- **Right-click on empty space:** Zoom to all / Show all.
- **Home key** frames the crane well.
- **Fresing > Settings > Keys** lists "Home: show the whole model" and "Double-click middle mouse: show the whole model".
- **STEP import:** the file browser can go to Documents, and the import window offers sensible defaults.

## 4. Missing features (Lotte's words)
- "Ask me in the set-up whether I want it light."
- "Give this selected piece a colour" (not "the colour group").
- "One button that always shows my whole crane nicely."
- "Tell me when the program closed by itself and what happened to my work."
- "Open my colleague's file from Documents" (the browser starts in an empty STEP models folder).

## 5. Did they finish?
- **Job 1:** yes. Set-up done, Light look found by menu hunting. Verdict: she would use it, but would have wanted a question in set-up.
- **Job 2:** yes. Done: "How the app works" (Show me), "Select parts" and "Move the view" (Build it yourself), "Lay vessel" (Show me, 9 of 9). Verdict: Lotte would ask a colleague about the boat lesson; the jargon and the dark view lose her.
- **Job 3:** partly. Search answers both questions with a guide link, but I could not read the guide pages here. Verdict: the search is good.
- **Job 4:**
  - **Done:** one part, the trolley assembly and the whole crane selected; the trolley's box hidden; a colour changed.
  - **Not done:** a clean "get it all back" (only Home works well), and colouring just the selection.
  - **Verdict:** partly.
- **Files saved:** none. I did not save a project; the crane colour was lost with the crash.

## 6. Used
- **Job 1:** set-up wizard (Next, tick work kinds, Make it now, Close); Fresing menu > Look > Fresing Light; Fresing Settings > Look.
- **Job 2:** Fresing > Learn... window (View / Show me / Build it yourself); the left Lesson panel (Next, Stop the lesson, Close the lesson); the viewport middle-mouse turn, shift-pan and wheel zoom; View menu > Frame Selected.
- **Job 3:** "Search the app..." (left panel and Fresing > Search...); result buttons Guide / Go there / Show me; Help menu; Settings > Keys.
- **Job 4:** Import STEP... and the file browser; the Pick bar (Part / Sub / Top); right-click menus; 2 Structure; 3 Looks > Colour; Home; View > Frame All.

## 7. Known problems met
- **K2** (panel jumps): about 4 times, in the Learning hub card and when lessons opened the Workspace panel.
- **K3** ("Select List Item." tooltip): 2 times.
- **K4** (windows at top-left): every window (Settings, Learn, Search, Import settings).
- **K5** (first click only focuses): about 3 times, in the view after the side panel and on Open the Learning hub.
- **K1:** once, the Search window hid the left panel.
- **K6:** not met.

## 8. Notes on the method
- The PC was restarted overnight, after the first session ended at "Search results, Go there".
- The restart itself lost the session's crane. The app offered the backup. I took it and then did File > New (Don't save) to start clean.
- A second app stop happened at 08:08. This was possibly the Search step, or something else; it looks like a crash (the process was gone). It was not repeated.
- `type` cannot send "#", so I typed the colour as D01010.
- No GPU, so everything was slow in places. Shots over 960 px were shrunk.
- Opened files: the guide opens through a redirect page in `/root/h_N/tmp/`; I did not read the guide HTML.
- I did not read any app or settings files and used only drive.py. Keys used were read on screen (Numpad 1, Home) or are Windows keys (Return, Ctrl+A in a text field, Esc).
