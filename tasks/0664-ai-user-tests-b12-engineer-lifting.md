# 0664 – AI user tests, wave 5, block B12: CAD engineer – lifting, cranes, lead motions (findings only)

**Who:** worker · **Status:** done – findings (14 Dec, on v0.2.523) · **Branch:** `task/0664-ai-user-tests-b12-engineer-lifting`
**Started by:** lead, 13 Dec 2026 23:5x (owner 23:42: "a lot of tasks, prep tasks and studies to start now overnight … better to do more studies than too few") · **Model:** Opus · High
**Area:** findings only. Pushes to `main` touch only `tasks/0664-ai-user-tests-b12-engineer-lifting.md`, `tasks/0664/` and this task's `TASKS.md` row, each `[skip ci]`. No version, no claim, no `[full run]`; a prototype lives on the task branch only and is never merged.
**Running beside it (13 Dec 23:5x):** **0585g** (step kinds registry – `props.py` `BLOCK_KINDS`, `animation.py`, `ui_motion.py`, `ops_motion.py`, new `blender/steps/`) · **0621f** (workshop looks tab, waits for the owner's OK on pictures) · studies **0663 – 0678** (findings only, `tasks/` pushes) · prep sessions **P0579d, P0585f, P0584c, P0613, P0624, P0625, P0629, P0630, P0631, P0632, P0639, P0655, P0657** (`tasks/NNNN_prep/` on `main`, prototypes on `prep/…` branches). Many sessions push `TASKS.md` tonight: fetch, change only your own row, push at once; on a refused push fetch + rebase and push again.

## Do

Run a block the way **0550** did (read `tasks/0550-ai-user-tests-b10.md` "Do" and its report's lessons, `tasks/0436-study-ai-user-tests.md`
"How to run" / "Rules that keep findings real", the helper brief `tasks/0436/brief_template.md`, the driver
`tasks/0436/drive.py` + `fr_drive.py` copied out of the repository). **The version:** the newest `v0.2.*` tag when you
start (0.2.523 at the time of writing) – name it. **No AI tester has used the app since 0.2.389 – 134 versions.**
Write each job in the persona's own words in `tasks/0664/jobs.md` first; never tell a helper where a button is. Helpers
Sonnet · High unless a job needs judgement of looks (Opus). Each row of findings: what the persona wanted, what they did,
what happened, severity, a proof (log line / screenshot crop / a minimal repro), and **"already a row?"** (grep TASKS.md
and the open study pages first – known rows are listed, not re-found).

| helper | persona | jobs (their words) |
|---|---|---|
| 1 | CAD engineer (E), new to rendering | a machine from Inventor (an invented painted / bare STEP – `tools/` makers) set up with joints; a lead motion "Boom up" that moves three joints and one made of two others (0572a–e); the drop-down live; a lifting plan of a skid with two slings round it (0602–0604f), with their own spreader made in a few clicks (0605–0608) |
| 2 | Lifting engineer (L) | a tandem lift with two cranes (0609–0612): hook both, propose, the master slider, a plan sheet per crane (PDF + DXF); the overhead crane in a drawn workshop (0617–0623 as far as merged) lifting a part; a moving crane stays smooth (0660); importing into a crane project (0661) |

Also check every number the plan sheets print against a hand calculation (two cases) – a wrong number is severity 1.

## Report rules (every study tonight)

- **In short** first (≤ 10 lines, plain words, what the owner should know).
- Say what was measured where ("on the 4-core web machine", "in the real app on Linux") and what is an expectation.
- **Choices for the owner** (≤ 4 questions, a ★ recommendation each, one line why).
- **For the lead:** proposed tasks as rows (number left blank, title, files owned, waits for, model · effort), split by
  file set so they can run side by side (CLAUDE.md section 2, study 0585 section 3); what touches a running task's files.
- Pictures for the owner: 2560 px wide + 100 % crops, never his files, never other makers' names in anything public
  (research notes only, CLAUDE.md – 0562 rule).
- Pushes: the report + `tasks/0664/` as they grow (so a stopped session leaves its work), the row "done – findings" last.

## Done when

- [x] the report with In short, the findings, Choices for the owner, For the lead; scripts and results in
      `tasks/0664/`
- [x] TASKS.md row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus · High), 13 Dec 23:5x – 14 Dec 09:xx 2026, on the tag **`v0.2.523`**
(43e94f5), 4-core web machine (15 GB, no graphics card), the real app under xvfb (1920 × 1080, no window manager).
Two helpers (Sonnet · High), each with its own settings folder, home folder and display. Both were cut off at 00:1x by
the account's weekly usage limit and resumed at 08:01 after it reset (the apps had stopped; saved projects reopened) –
the first session of each was ~1 h 20 (E) / ~15 min (L), the second ~45 / ~37 min.

### In short (for the owner)

- **Two of the four lifting jobs cannot be done in this version, and the app's own texts say "later":** a lift with
  two cranes has no button to start it (the calculation, the slider and the plan sheets for it exist, but only tests make
  one; the window is 0611), and an **overhead crane cannot be put in your own workshop** (the tick is greyed, "comes
  with a later update"; only the Learning hub shows one – 0623). Slings round a part **from your own spreader beam** are
  refused ("come later" – 0655). Ingrid: "I cannot give this to two operators"; Ruud: "not the lift I need".
- **One real crash:** Ingrid's app died twice right after Fresing > Search… in a project with an imported model (a
  Blender segfault, crash file kept); the worker could not repeat it (0 of 1). Ruud's app hung > 12 min once after
  Lead motions > Make one… (not repeated by him or the worker). Both go to the crash hunt 0670.
- **Every number on the two plan sheets was checked by hand and is right** (crane use, line pull with reeving
  efficiency, sling ratings, pad loads and pressures, outrigger load, the sum of the pads = crane + load). One sentence
  is wrong: a sling leg is red because it hangs 66° from vertical, but the sheet says "29 % of its WLL – red, your
  limit is 90 %" and leaves the angle out.
- **What worked:** painted / bare / half-painted parts came in right from an Inventor-style STEP; Ruud built "Boom up"
  (three joints) and "Show the crane" (Boom up + the trolley back) and drove both from the top-bar menu; his own
  spreader beam became lifting gear in a few clicks (points found, mass 4.44 t, "the app never guesses the WLL"); a
  crane first and the load imported afterwards works, without a white screen.
- **Worst frictions:** making a lead motion from joints is hidden ("or a joint above" – the picker is in a fold below,
  out of sight; ~15 min stuck); the trolley "rests on BOOM but does not move with it" button did nothing for him 3 of 3;
  the workshop's Set-up window covers the left panel and the workspace switcher after a reopen.

### Findings, worst first

Who: **E** = Ruud (CAD engineer), **L** = Ingrid (lifting engineer); **W** = the worker's own repeat. "Already a row?"
from TASKS.md, the open briefs and tonight's finished reviews (0666, 0667, 0668).

| # | who · job | what they wanted → did → what happened | should | how often | kind | hurts | proof | already a row? | lane · where (code read) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | L · L1 | A tandem lift of the pipe. Placed two AT-100s, dragged a second crane hook into the Lifting gear window → "a tandem lift (shown – solved in a later version)"; the sheet: "two hoists or cranes on one load are solved in a later version". No way to start the multi-crane lift that 0.2.467 / 0.2.502's What's new announced | A visible way in (Multi-crane lift…), or What's new / guide saying it comes with the window | 2 of 2 | missing (unreachable) | 3 | L notes 08:15, plan sheet text | **yes** – 0667 cranes #4 (no button; guide), 0611 (the window); the gear window's "later version" sentence is new | Lifting · `gear_nodes.py` 803 / 2126, `core/lifting_set.py` 342 still say "later" although 0609–0612 are in; `lifting_multi.add` is called only by `pccheck/lines/lifting.py` |
| 2 | L · L2 | An overhead crane in her drawn 30 × 15 m hall: the maker's "Overhead crane" tick is greyed ("A runway crane in the hall – it comes with a later update"); Make a crane offers only mobile / crawler / knuckle-boom | The 0617 crane in a user's own hall | 3 of 3 | missing | 3 | `tasks/0664/l1_workshop_overhead_crane_greyed.png` | **yes** – 0623 (brief later); 0.2.465's What's new says "the window … comes with the workshop maker" (it did not) | Surroundings · `maker_simple.py` |
| 3 | E · E2 | Two slings round the skid hanging from his own spreader beam: "Slings round a part from a spreader's hooks come later – hang them from the hook for now" | – | 1 of 1 (a deliberate refusal) | missing | 3 | `tasks/0664/e1_spreader_wraps_refused.png` | **yes** – 0655 (P0655 draft done) | Lifting · `lifting_rig.py` 54, `core/lifting_set.py` 98 |
| 4 | L · L1/L2 | The app disappeared after Fresing > Search… in a project with an imported model (night: typed "lift"; morning: the window alone). `/tmp/blender.crash.txt` 08:02: segfault, no Python frame (`tasks/0664/l_crash_0802.txt`); a third exit at 08:22 after the DXF export + a hard wheel scroll left no crash file. **W:** import of the same pipe file, then Search… and "lift" – fine (0 of 1) | No crash | L 2 of 2, W 0 of 1 | crash | 3 | crash file, L notes 08:02–08:22 | no | Crash hunt **0670** (running) · `search_window.py` is the first suspect; the trace has addresses only |
| 5 | E · E1 | Lead motions > Make one… (first lead motion) → the app hung > 12 min at ~170 % CPU; killed | Open the editor | E 1 of 2, W 0 of 2 (empty project and a crane with three joints: 9–11 s) | crash (hang) | 3 | none (no answer to shots) | no | Crash hunt **0670** |
| 6 | E · E1 | A lead motion from three joints: the empty strip says "No rows yet: add a lead motion (Add) or a joint above"; nothing above is a joint picker – it is the fold "More ways to give it joints > Pick a joint … Add", open but below the window's visible part; the Rows list has − ▲ ▼ and no +. ~15 min stuck | A + next to Rows (pick a joint), or the picker on screen; "below", not "above" | E 2 of 2, **W 1 of 1** | words / friction | 3 | `tasks/0664/e4_lead_editor_empty_state.png` | no | Lead motions · `lead_strip.py` 293, `ui_lead_motions.py` 230–248 (rows list without add; `_more_ways` fold) |
| 7 | E · E1 | Trolley slide joint: "TROLLEY.ASM slide rests on BOOM but does not move with it" + the button "'TROLLEY.ASM slide' sits on BOOM" – clicking it did nothing (3 of 3); "Follows a joint" picked the boom's rotate joint at 5 mm / turn; the fix was Set-up > Sits on, typed. **W:** the button's operator called directly works (`fresing.joint_sits_on`, base → BOOM) – the click, or the panel moving under it | One click that makes it ride | E 3 of 3 | wrong (suspected UI) | 3 | E shots s53–s60 | 0558 made the button (0550 row 14) – **its click still fails for a user** | Motion · `ui_motion.py` 336–341 (**0585g holds `ui_motion.py`**) – repeat on the owner's PC |
| 8 | L · L1 | Sheet: "Sling leg B WLL: 29 % of its WLL – red, your limit is 90 %". Red is right (the leg hangs 66° from vertical: not rated above 60°), but the sentence drops that reason | "…red: the leg is 66° from vertical, above 60° it is not rated" | 1 of 1 (code read confirms) | wrong words on a sheet | 2 | `tasks/0664/l14_sheet_page3.png`, `l_plan_sheet_text.txt` line 29 | no (0667 gear notes the gear list's "–, not rated" as fine; the plan row's words are new) | Lifting · `core/lifting_path.py` 528–530 builds the words from `use` only; `core/lifting.py` `wll_use` puts the angle in `notes` |
| 9 | L · L1 | Load PIPE.ASM 1.72 t: the pipe alone is 1.12 t by hand (Ø610 × 12.7 × 6 m, 7,850 kg/m³); the two saddles it rests on (0.30 t each) are in the same CAD assembly and were lifted with it – no word that parts under the load stay on the ground | A line "2 parts the load rests on are counted (SADDLE ×2): leave them out?" | 1 of 1 | wrong (by the user's pick) | 2 | plan sheet text | no | Lifting · Load > Use selected parts |
| 10 | E · E2 | The sheet's gear table prints "Round sling … use 341 %", "Master link use 273 %" while the Sling legs check is grey "not checked – the load is not hung" – a 341 % overload on a sheet without red | Red in the table, or the table empty until Hang on the hook | 1 of 1 | wrong (colour / words) | 2 | E sheet text (report §7) | no | Lifting · `core/lifting_sheet.py` gear table |
| 11 | L · L2 | Reopening the workshop project: the Surroundings maker (a Set-up window) comes back over the left panel, the workspace is back on Essentials and its switcher is under the window (Esc does not close it); menus open under it | The workspace kept; the window closable / not over the switcher | 3 of 3 | friction | 2 | L shots u50, u54, u60 | partly (no window manager here: check on the owner's PC) | Surroundings / windows · `ui_maker.py`, `ops_setup.py` |
| 12 | L · L2 | With the maker window open the right panel is ~110 px ("Equi… AT-", "Hook …") | Readable | 2 of 2 | friction | 2 | L u100 | no | windows · `ops_setup.STRIP_GAP` / `ui_left.fit_width` |
| 13 | L · L2 | Doors and windows > roller door: "Click on a wall to add a roller door" – three walls clicked, nothing | A door where clicked | 3 of 3 | wrong (suspected – the click pick) | 2 | L t-shots | 0666 lists door rows – check there | Surroundings · `ui_maker.py` / `ops_maker_workshop.py` |
| 14 | L · L2 | The maker shows Depth 20.00 with "Made a workshop of 30.00 m by 15.00 m" under it | The form shows what was made | 2 of 2 | wrong | 1 | `tasks/0664/l1_workshop_overhead_crane_greyed.png` | no | Surroundings · `maker_simple.py` |
| 15 | E · E1 | Slide / rotate axes: a side face gave a slide across the boom; +30° on the boom turned it down; X / Y / Z buttons "unpredictable" for the cover's hinge | Say which way + is (an arrow and "+ = up"), an axis along an edge | 3 of 3 | friction / words | 2 | E s40–s47, s72–s77 | partly (joint arrows 0502) | Motion · `ui_motion.py` (**0585g**) |
| 16 | E · E2 / L · L1 | After closing the Lifting gear window the side panel stayed squeezed / collapsed to its tab; the next wheel scroll zoomed the view | Panel width kept | E 2 of 2, L 2 of 2 | friction | 2 | E j49–j57, L notes 08:16 | no | Lifting · `gear_window.py` close |
| 17 | E · E2 | Tab 8 Lifting plan greyed in the start workspace; Search found only guide pages for "lifting"; the way in was the workspace drop-down > Lifting plans | Tab 8 says how to get it (one click) | 1 of 1 | words | 2 | E j4–j10 | 0560 added "a line on greyed tabs" – not seen by Ruud | Workspaces |
| 18 | E · E2 / L · L2 | Save As: opened in /root (E), proposed "AT-100" (the crane's name) in Documents/Fresing Render (L); typed names lost once each | Documents, the project's name | E 1 of 2, L 2 of 2 | friction | 1–2 | E p9–p10, L u93–u94 | partly 0560 / 0522 | Projects |
| 19 | E · E1 | The first lead motion is named "Lead motion 2". **W:** 1 of 1. Cause: `lead_motions.unique_name` counts the new item itself (its default name is "Lead motion") | "Lead motion" | **W 1 of 1** | words | 1 | `tasks/0664/e4_lead_editor_empty_state.png` | no | Lead motions · `lead_motions.py` 442–457 |
| 20 | E · E2 | Picking lift points on the skid: "Not a part" or the pump instead of the frame, ~5 tries a point | – | 3 of 3 | friction | 2 | E j39–j44 | partly (0553 click pick) | Lifting · `lifting_rig` point pick |
| 21 | L · L1 | The sheet's chart line says "worst moment, frame 168", its Crane use row "frame 187" (both 14 %, a plateau) | One frame for the worst moment | 1 of 1 | words | 1 | plan sheet text | no | Lifting · `core/lifting_sheet.py` |
| 22 | L · L2 | "Hook to here" is click-to-place: the numbers change only on the click, so "smooth when I drag it" cannot be judged | A drag with live numbers (0660 made the drawing fast) | 2 of 2 | missing | 2 | L u90–u92 | no | Lifting |
| 23 | L · L2 | Place the machine places the whole imported model (27 parts), not the skid | Pick what to place | 2 of 2 | friction | 1 | L t-shots | no | Surroundings |
| 24 | E · E1 | Solid view shows bare steel nearly black; Live preview right | – | 1 of 1 | friction | 1 | E s12, s22 | known look of Solid colour (0676 looks study running) | Looks |

**Withdrawn:** E's "my own beam is not in Rigging's Spreader list" – the list shows it in its middle column "In this project:
LB-6 lifting beam"; Ruud read a crop of the right-hand column only (`tasks/0664/e2_spreader_list_has_own_beam.png`). A
method note: the menu's three columns (No spreader · In this project · Library and built-ins) are easy to miss on a
narrow look – not a row. E's "the cylinder does not follow the boom" – Ruud never made the cylinder (4 Motion >
Cylinders); a words point at most (row 15's lane).

### The plan-sheet numbers checked by hand (two cases, both single-crane – no multi-crane lift can be made in the app)

| case | printed | by hand | |
|---|---|---|---|
| E: pump skid, AT-100, 18 m row | Crane use 114 %, 8.64 t of 7.57 t | 8.64 / 7.57 = 114.1 % | ✓ |
| | Line pull 1.28 t on 8 falls, 20 % of 6.50 t | E = (1.04⁸ − 1) / (1.04⁸ · 8 · 0.04) = 0.8416 (API RP 9B, roller); 8.64 / (8 × 0.8416) = 1.283 t; / 6.50 = 19.7 % | ✓ |
| | Sling rating 2.24 t, round sling use 341 %, master link 273 % | 2 t × 0.80 (choke) × 1.4 (2 legs, 0–45°) = 2.24 t; 7.635 / 2.24 = 340.8 %; 7.635 / 2.8 = 272.7 % | ✓ (the colour: row 10) |
| | Pads FR 370 kN → 1,027 kPa; "front right carries 37.7 t"; sum 369 + 370 + 114 + 115 = 968 kN | 370 / 0.36 m² = 1,028 kPa; 370 / 9.81 = 37.7 t; crane 33 + 10 + 30 + 17 = 90 t (AT-100.json) + 8.64 t gross = 98.64 t × 9.81 = 968 kN | ✓ |
| L: pipe, AT-100, 12 m row | Crane use 14 % (2.74 of 19.20 t), 6 % (2.74 of 43.90 t) | 14.3 %, 6.2 % | ✓ |
| | Line pull 0.41 t, 6 % | 2.74 / (8 × 0.8416) = 0.407 t; 6.3 % | ✓ |
| | Pads 265 + 286 + 169 + 189 = 909 kN; FR 286 kN → 794 kPa | (90 + 2.74) × 9.81 = 910 kN; 286 / 0.36 = 794 kPa | ✓ |
| | Legs A 1.59 t at 32°, B 0.92 t at 66° (on screen) | vertical 1.59 cos 32° + 0.92 cos 66° = 1.348 + 0.374 = 1.722 t = the load; horizontal 0.843 vs 0.840 t | ✓ |
| | Load PIPE.ASM 1.72 t | pipe 1.12 t + two saddles 0.30 t each = 1.72 t | ✓ – but see row 9 |

No number was wrong (no severity-1 row). The multi-crane shares were hand-checked by 0667 (2- and 3-crane, agree; its
cranes #1 contingency / rigging finding stands).

### What worked well

- **E, import:** Import settings listed the six colours "with bare steel: 3 parts and 1 face"; Live preview then showed
  orange paint, bare steel and the half-painted bracket's bare boss as in CAD.
- **E, lead motions:** "Boom up" (boom 0 → −45°, trolley 0 → 1,800 mm, cover 0 → 90°) and "Show the crane" (Boom up
  0–50 %, trolley back 50–100 %) worked as sliders in the top bar's Lead motions menu; the editor warned in red when
  two bars moved one joint at once and cleared when fixed (**W** saw both play in the reopened project).
- **E, own gear:** Make lifting gear > A STEP file read the beam in 8 s, proposed 1 top and 2 bottom padeyes, own mass
  4.44 t, kind "Spreader / lifting beam", and refused to guess the WLL – "a few clicks" as he asked.
- **L:** Import 8 s; the crane library's numbers ("Radius 4.27 m … Capacity 72.40 t · gross load 8.64 t · Crane use
  12 %" – checked); Load > Use selected parts with the contingency hint; **crane first, load imported afterwards works**
  (0661); Set-down point… → four proposed steps; 253 moments checked in 0.84 s; a 7-page A4 sheet with "SAMPLE DATA –
  NOT FOR REAL LIFTS", pad loads, reach rings, sign-off; DXF R12 with layers CRANE, PATH, LOAD, OBSTACLES, ZONE, PADS,
  DIMENSIONS, NOTES and "1:500 on paper, lengths in mm"; greyed features say "later" in their tooltip.

### Missing features (the personas' words)

- L: "Two cranes on one load, each with its own share, radius and outrigger loads, one slider for the whole lift." (→ 0611)
- L: "An overhead crane on the hall's runway, so I can run the skid along the hall." (→ 0623)
- E: "My own beam on the hook with two slings hanging from it, round the skid." (→ 0655)
- L: "Sling forces and angles on the plan sheet, so I can check them by hand." (the sheet has leg use %, not the leg
  forces and angles the screen shows)
- L: "A hook I can drag, the numbers changing as I drag."
- L: "A roller door on the short end." · "Place only the skid in the hall, not the whole model."
- E: "Tell me which way an angle goes." · "One button to say the trolley rides on the boom."

### Did they finish?

| job | result | files (test machine) | verdict |
|---|---|---|---|
| E1 brackets | yes | `Brackets.blend` 278 KB | "painted and bare as in Inventor" |
| E1 crane + lead motions | partly – boom, trolley, both sliders yes; the cover's hinge not shown opening | `Service crane.blend` 446 KB | "good once you know the hidden places" |
| E2 skid + own beam | partly – a 2-page sheet with two slings on the hook (beam refused under wraps; not hung, so legs not checked) | `Yard loads – lift plan.pdf` 16 KB | "a readable sheet, but not the lift I need" |
| L1 tandem pipe | no as a tandem – one AT-100 lifted it in 4 steps; 7-page PDF + 10 DXF | `Pipe lift – lift plan.pdf` 70 KB | "looks nice, but not the lift I asked for" |
| L2 hall + overhead crane | no – the hall drawn (30 × 15 m, pitched roof), no overhead crane; the skid on a mobile crane instead | `Workshop lift.blend`, `At-100.blend` | "I cannot plan a hall lift with this version" |

### Coverage reached

Used: Inventor-style painted / bare import (0340), joints and Sits on, lead motions L1–L4 (0572a–d: composite rows, the
bar window, the menu; **L5 the 3D page not reached**), the Lifting gear window, Round a part cards (0604b; the spots
not picked), Make lifting gear from a STEP (0606) and Use once (0607 – in the Spreader list, see "Withdrawn"), the plan
sheet and DXF (single crane), the workshop maker Simple (0620), crane-first import (0661). **Not reachable:** the
multi-crane lift and its sheets (0610 / 0612), the overhead crane in a user's hall (0617 / 0623), slings from a
spreader (0655), 0608's own-Ø readout (not looked at). **0660's smooth moving** could not be judged (row 22).

### Method notes

1. **Usage limit:** both helpers stopped at 00:1x (weekly limit, reset 08:00 UTC) and were resumed with SendMessage;
   the apps had died or been stopped meanwhile – the first part of L's session (Search crash) and E's "Make one…" hang
   fell before the stop. Both helpers went over the shot budget (E ~360, L ~280 shots in all) to finish a sheet.
2. **Driver additions** (outside the repository, as in 0485 / 0550): `--home` (own HOME with Documents …) and
   `--display` (xvfb-run -n) for `tasks/0436/drive.py`. A copy started while the third settings folder was still
   installing opened plain Blender – install all folders first.
3. **No window manager** under xvfb: Set-up windows lie over the main window without a title bar – rows 11–12 are
   likely worse here than on Windows; repeat them on the owner's PC.
4. **Keys not read on screen:** E: Ctrl+S (shown in File), Ctrl+A in text fields, one stray A in the view; L: Esc,
   Home, Ctrl+S / O / N (blind while the Set-up window covered the menus), Ctrl+A in fields. Times on this machine are
   not findings.
5. **Screen size:** the block ran at 1920 × 1080, not 2560 × 1440; the crops in `tasks/0664/` are 100 %.
6. **Rule check:** neither helper read app code, settings or `app.log`; the worker read code only after both reports.
7. **Numbers:** E 22:55–00:1x + 08:01–08:45, ~200 `do` calls, 256,000 tokens, 375 tool calls; L 22:55–23:1x +
   08:01–08:38, ~145 `do` calls, 226,000 tokens, 451 tool calls. App waits: imports 8 s, Make lifting gear read 8 s,
   gear window 6–8 s, sheet + DXF < 2 s, workshop ~5 s.

### Choices for the owner

1. **The texts that say "later" for things already in the app** (the gear window's "tandem … solved in a later version",
   0.2.467's What's new "a multi-crane lift in your project") – until 0611's window comes, say plainly "Multi-crane
   lifts: the window to set one up comes next" everywhere? ★ **Yes** – Ingrid looked for 10 minutes for a feature that
   What's new says is there.
2. **Order of the three missing lifting pieces** – 0611 (multi-crane window), 0623 (overhead crane in your hall), 0655
   (slings from a spreader)? ★ **0611 first** – the calculation, slider and sheets are done and waiting; it makes three
   finished tasks usable.
3. **Lead motions from joints** – a + next to the Rows list that picks a joint (as Add does for a lead motion), instead of
   the fold below? ★ **Yes** – the CAD engineer's first move; the fold stays for poses and recording.
4. **Plan sheet: show each sling leg's force and angle** (today only its % of WLL)? ★ **Yes** – a lifting engineer checks
   the legs by hand; the screen already has the numbers.

### For the lead – proposed tasks

Running now: **0585g** holds `props.py`, `animation.py`, `ui_motion.py`, `ops_motion.py`, `blender/steps/`; **0621f**
(workshop looks); **0670** crash hunt (rows 4–5 go to it as information, no task here); 0667's fix rows A / B
(`lifting_multi*.py`, gear) when the lead starts them.

| # | title | files owned | rows | waits for | model · effort |
|---|---|---|---|---|---|
| – | **Lead motions from joints, in sight** – a + by the Rows list (pick a joint), "below" not "above", the first one called "Lead motion" | `ui_lead_motions.py`, `lead_strip.py`, `lead_motions.py` (`unique_name` / `add`), guide 090-motion/110 | 6, 19 | – | Sonnet · Medium |
| – | **Lifting words on the sheet** – a red sling leg says why (the angle), the gear table red when over 100 % or empty until hung, one worst-moment frame, leg forces + angles (owner's choice 4), "parts the load rests on" line on Use selected parts | `core/lifting_path.py` (`_rigging` words), `core/lifting_sheet.py`, `blender/ui_lifting.py` (Load line) | 8, 9, 10, 21 | 0667 row A if it owns `core/lifting_sheet.py` – then merge into it | Opus · Medium |
| – | **"Later" texts that are no longer true** – the gear window and `lifting_set`'s tandem sentences point at the coming window; 0.2.465 / 0.2.467 What's new lines (CHANGELOG can't change; the guide's lifting chapter can) | `gear_nodes.py` (two sentences), `core/lifting_set.py` (one), guide 130-lifting | 1 | into 0611's brief if it starts soon | Sonnet · Low |
| – | **Workshop maker small** – Depth shows what was made, roller-door click on a wall, Place a part of the model, the Set-up window not over the workspace switcher after a reopen and the side panel's width beside it | `maker_simple.py`, `ui_maker.py`, `ops_maker_workshop.py`; `ops_setup.py` window place | 11–14, 23 | 0621f (same tab's files – after it); compare 0666's door rows | Opus · Medium |
| – | **Gear window close keeps the side panel** | `gear_window.py` | 16 | – | Sonnet · Medium |
| – | **Sits on in one click + which way + goes** – the rest hint's button on the owner's PC first (it works called directly), "+ = up" next to a rotate joint's value | `ui_motion.py`, `ops_motion.py` | 7, 15 | **0585g** (holds both files) | Opus · Medium |

Rows 17, 18, 20, 22, 24 are for the lanes' next tasks (workspaces, projects, click pick, lifting, looks), not tasks of
their own.

**Subagents:** two persona helpers (general-purpose, Sonnet · High), each with only its brief (`tasks/0664/brief_e.md`,
`brief_l.md`); no code read, nothing written to the repository. Re-done after them by the worker: rows 4, 5, 6, 19
repeated in the real app (own settings folder `p_w`), row 7's operator and the withdrawn row checked in code / the full
screenshot, every sheet number by hand. **Runs:** none – every push `tasks/` + `TASKS.md`, `[skip ci]`.
