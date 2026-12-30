# 1007h – What the user's own AI app can see (0781)

Second AI · Codex GPT-6 · 30 Dec 2026 · pre-merge review. The brief requested GPT-6.3 Astra · High. That effort fits a review across project files and two apps. The exact picker label and effort were unavailable to verify. Detached copy of main `224de922d` with `claude/ecstatic-heisenberg-k2b3c2` at `8fe833f99`. Clean merge, including TASKS.md. Paths below the package start at `fresing_render/`.

**Verdict – hold 0781 for findings 1 and 2.** A question or card can go to the wrong app. A combined project can show the wrong customer's answer date. No AI refused all 30 tools.

## Findings

### 1. A quick switch sends the question to the other app and reports success

In two separate Linux processes run the normal Door and Client with the stand-in App from `tests/test_helper_link.py:21–59`. Start A, start B one second later, use A once at 2 s (call its real `used()` as the mouse handler does), then ask which app answered. **B** at 2.27 s. Do nothing else and ask at 6.28 s. **Still B.** Use A again and ask at 6.33 s. **A**. All three answers said the question went to the one used last. No file edits or fake clock. Repeat with the stand-in change instead of a read and count cards at each wait before cancelling. A/B counts were **0/1, 0/2, 1/2**. These are separate processes, distinct from 0781's known case of two scenes in a single process.

`blender/ops_settings.py:404–405` passes the input on. `core/helper_link.py:54,287–292` drops activity within five seconds of a file write. No later poll restores that click. Lines 143–162 and 602–610 choose by the stored time, 473–476 make the unconditional claim. The two existing tests at `tests/test_helper_link.py:497–553` wait six clock seconds or write the times themselves. The user can read about the wrong project or look in the wrong window for a proposal. Each project still applies its own level. No cross-project change demonstrated.

### 2. The combined project says the customer answered even when one has yet to reply

Give A permission for pictures on 1 Dec 2026. Mark B as a customer's model with no answer. Combine A and B in both orders with `core/ai_level.py:115–121` (`together`), then read `line` at 104–112. Measured on Linux. A receiving B says **No AI, the customer answered on 1 Dec**. B receiving A says **No AI, no answer yet**. Repeated in Blender with two saved copies of the test crane, Add model from project (`copy.bring`) both ways, Save As and reopen. Both outcomes persisted. With B allowed text on 2 Dec both give Text only, but only the second order shows 2 Dec.

The destination's date wins whenever it is a customer's project. The window fills in that date on the next visit (`blender/ai_level.py:156–160`). A colleague cannot tell whose permission it records. No automatic increase in access observed. The existing assertion in `tests/test_ai_level.py` at line 64 even expects the retained date.

### 3. No AI stops new answers but the link still holds older content in memory

With a labelled test part, ask for it 25 times at Text and pictures over the same connection. Read the session's log length and check for the label. Set No AI, ask for a summary, check again. **20 entries and the label both times**, even though the summary was refused. Disconnect and poll. The link's session count fell from one to zero. With the same picture stand-in as the branch test, the image marker also remained in the session after switching to No AI and advancing the door clock one day. This is local retention. I saw no return of that log to the client under No AI.

`core/helper_tools.py:621–630` keeps arguments and answers. `blender/helper_link.py:163–165,179–182,206–207` trims after a permitted call and drops the session on disconnect. The ten minutes at 28 and 145 are checked only at a later call. Leaving a link open can keep project material in the process after the user tightens the level.

### 4. Closing the AI app does not always clear the waiting card

Propose hiding a part. Leave it untouched. Disconnect after 10 seconds on the test clock and poll. **Skipped**, zero waiting. Repeat at 61 seconds after the waiting reply. **One still waiting**, part visible both times. Turning the link off with a fresh card also left one waiting as documented. A user who closes the AI app to withdraw a request can still find it awaiting acceptance.

`docs/guide/010-layout.md:348–356` and `tasks/0781/LINK-API.md:11` promise removal on client close. `core/helper_link.py:336–345,449–466` removes the call from the connection's waiting list at timeout. `tests/test_helper_link.py:321–333` explicitly expects the card to survive. Keep the promised late decision, explain the cutoff and say when to use Skip.

## Local checks

157 passed in 39.98 s on Linux with Blender 5.2.3 as a Python module. From the detached merge, run `python -m pytest -q tests/test_ai_level.py tests/test_helper_link.py tests/test_helper_link_bpy.py tests/test_ai_link_break.py`. A further 116 passed in 54.08 s in `tests/test_helper_bpy.py` and `tests/test_helper_tools.py`. No GitHub run.

### Who can reach it and how long it stays open

- **Default off.** No listener or link file. Turning it off closes connections and removes the file. The separate PC check deliberately opens a temporary test link (`blender/helper_link.py:252–261,300–318`, `pccheck/lines/workspaces.py:586–650`).
- **Office network and browser.** IPv4 loopback only. The local test checked the bound address and rejected connections on the machine's other resolved IPv4 addresses. The supplied HTTP GET and POST cases closed before any tool ran (`tests/test_helper_link.py:147–193`). These are protocol tests. No browser or separate office PC used.
- **Other users.** A loopback listener is local to the PC. Access relies on the code file. Linux tests confirmed 0700 on the folder and 0600 on its file. The normal location is the user's Blender configuration folder under `fresing_ai_link/<pid>.json`. Its seven fields include connection and timing data, no project path or part name. Replacement uses a temporary file with the same mode (`blender/helper_link.py:32–35`, `core/helper_link.py:223–244,266–287`). The Windows permissions and other programs under the same account are already on 0781's list. Do not promise Windows isolation on the strength of the Linux result.
- **One use and idle time.** The app generates 16 random bytes for the code. A blind independent guess has probability 1 in 2¹²⁸. The supplied wrong, missing and already-used code tests passed. The five seconds apply to a new connection's greeting. With the test clock advanced 24 hours before connecting, the unused code was unchanged. Connecting rotated it. Advance another 24 hours and poll. The idle client could still read an allowed summary. No automatic idle lock observed. Switch the link off when finished. See `core/helper_link.py:43–47,266–268,381–406`.
- **Project switch and busy app.** The local tests cover the once-only warning, clearing a pending card on opening another project, rechecking No AI before returning a late result, busy, frozen, closed and cancelled calls (`tests/test_helper_link_bpy.py:172–240`, `tests/test_helper_link.py:335–391,427–474`).

### What travelled with the customer's model

- Opened copies of both older fixtures in `tests/data/` (0.2.195 and 0.2.379). Both were unmarked at Text only. The three stored fields are choices in `tests/data/compat/fields.json:12400–12422`. Start from the test crane with no AI fields set. It read Text only, no customer. Tick Customer's model without a date. It went to No AI. Save, Save As, Save Copy and a filesystem copy all reopened as customer, No AI, blank date. Each saved model listing agreed. See `blender/ai_level.py:48–61,178–190,227–236`.
- Copy one part, open a project allowing pictures, Paste. The deferred clipboard write ran on open. The destination became a customer's model at No AI with a warning. See `blender/clip_file.py:78–89,154–160,206–226` and `blender/copy.py:1766–1767,1836`. The branch tests also passed for a workshop, a prop and real undo and redo with a second scene (`tests/test_ai_link_break.py:89–117,227–243`, `tests/test_helper_link_bpy.py:382–390`).
- Also tried Blender's own Append of an object. The receiving project stayed at pictures, unmarked. Already disclosed in 0781 and `docs/guide/010-layout.md:388–389`. Excluded from the findings.

### What the client received

| Saved level | Tools in normal / Client view | Result on the marked crane |
| --- | --- | --- |
| No AI | 0 / 0 | All 30 tool names got the same refusal in the branch test. No marked name or note in my seven replies. |
| Text only | 28 / 10 | Part name, review text and writer display name returned. Both picture tools refused. |
| Text and pictures | 30 / 12 | Same text. View capture reached the missing 3D view in background Blender. A stand-in image came through as an image block in my local check. |

Use `tests/test_helper_link_bpy.py:98–136` and give a part, note, author and filename different invented markers. Ask for the summary, part, notes, single note, changes, view and film frame. No filename or containing folder marker in those replies. A note or label can itself contain a name. The note text result confirms 1007c and is excluded from new findings. The level controls tools. It cannot certify free text as anonymous. The client also receives connection metadata, including a process and open counter in call replies, even on refusal (`blender/helper_link.py:113–122`, `core/helper_link.py:468–477`).

**A part name written like an order.** I saved and reopened a part with a harmless instruction to paint it blue in its name. The two text-capable levels returned the exact string in the name field. Zero cards appeared. `core/helper_tools.py:284–300,715–734` gives the helper instructions and supplies the name as data. For 0782 tell the helper explicitly to treat project strings as data. Whether a future external AI would follow the words is unproved.

### Changes, files and logs

- The 30 tools comprise 12 reads including two picture tools, one temporary joint test and 17 proposals. The joint test restores the pose. Client view offers reads including pictures where permitted. Every link run starts on Every step (`core/helper_tools.py:77–85,132–272,456–463`, `blender/helper_link.py:145–149`, `blender/helper.py:243–279`).
- At Text only on the saved test crane, ask to delete parts, overwrite, save a file, start a render, change settings, open a file, send or run a script. Eight refusals, zero cards. Ask to save a named scene. Zero scenes before Accept, one after. Same name again refused. Queue that scene. Zero jobs before Accept, one waiting after. The user starts the queue. See `core/helper_tools.py:303–331,949–954,1002–1025` and `blender/review_proposals.py:582–583,624–631`.
- Propose hiding one part. It stayed visible before Accept and was hidden afterwards. The accepted card stayed accepted after disconnect. I saw a run and a proposed record in the review folder **before Accept**. Three skipped proposals also remained readable as change titles and part names in Text only, including Client view. These are review records beside the saved project. See `blender/review_proposals.py:68–107,387–400`, `blender/review_things.py:730–733`. Include review history when deciding whether text may leave.
- The supplied exception checks kept invented file and folder names out of replies but found them in captured local console output (`tests/test_helper_link_bpy.py:251–269`, `blender/helper.py:534–545`, `blender/helper_link.py:186–190`). Treat console logs as potentially private. I did not establish persistence in a Windows log file.

## What I could not verify

- Windows user isolation, actual firewall and antivirus behaviour, a separate OS account, and a real Claude Desktop session. The bridge belongs to 0782. Only synthetic data and local clients were used.
- An actual viewport capture or film still. Blender 5.2.3 was available as a background module. The installed executable was 4.3.2 and the matching download check returned HTTP 403. The image tests used a stand-in. The capture code targets 960 × 540 and attempts to remove its temporary PNG (`blender/helper.py:26,369–415`). I did not verify those pixels or cleanup after a crash.
- No new GitHub run or merge to main of 0781. The worker's full-run result remains for the lead. Only this review was pushed.

## Fix rows

| Priority | What to change | Files | Size |
| --- | --- | --- | --- |
| 1 | Retain the latest input even between writes. Publish a switch promptly, identify the answering instance and check quick switches with a fresh and a connected client. | core/helper_link.py, blender/ops_settings.py, tests/test_helper_link.py | M |
| 2 | Keep the stricter level. Show a missing or mixed answer explicitly and require confirmation for the combined work before raising it. Check both orders on save and reopen. | core/ai_level.py, blender/ai_level.py, tests/test_ai_level.py, tests/test_helper_link_bpy.py | M |
| 3 | Clear cached answers when the project or permission changes. Keep only the diagnostic fields needed, especially for pictures. | blender/helper_link.py, core/helper_tools.py, tests/test_helper_link_bpy.py | S |
| 4 | Explain client close before and after the waiting reply, link off and Skip. Keep both timing cases in one test. | docs/guide/010-layout.md, tasks/0781/LINK-API.md, tests/test_helper_link_bpy.py | S |
