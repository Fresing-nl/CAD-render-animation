# 1007h – What the user's own AI app can see (0781)

Second AI · 30 Dec 2026 · pre-merge review. Detached copy of main `224de922d` with `claude/ecstatic-heisenberg-k2b3c2` at `8fe833f99`. Clean merge, including TASKS.md. Paths below the package start at `fresing_render/`.

**Verdict so far – follow-up needed.** Hold 0781 for the two-app check. A reply can name the wrong window as the one used last.

## Findings

### 1. A quick switch sends the question to the other app and reports success

In two separate Linux processes run the normal Door and Client with the stand-in App from `tests/test_helper_link.py:21–59`. Start A, start B one second later, use A once at 2 s (call its real `used()` as the mouse handler does), then ask which app answered. **B** at 2.27 s. Do nothing else and ask at 6.28 s. **Still B.** Use A again and ask at 6.33 s. **A**. All three answers said the question went to the one used last. No file edits or fake clock.

`blender/ops_settings.py:404–405` passes the input on. `core/helper_link.py:54,287–292` drops activity within five seconds of a file write. No later poll restores that click. Lines 143–162 and 602–610 choose by the stored time, 473–476 make the unconditional claim. The two existing tests at `tests/test_helper_link.py:497–553` wait six clock seconds or write the times themselves. The user can read about the wrong project or look in the wrong window for a proposal. Each project still applies its own level. No cross-project change demonstrated.

### 2. The combined project says the customer answered even when one has yet to reply

Give A permission for pictures on 1 Dec 2026. Mark B as a customer's model with no answer. Combine A and B in both orders with `core/ai_level.py:115–121` (`together`), then read `line` at 104–112. Measured on Linux. A receiving B says **No AI, the customer answered on 1 Dec**. B receiving A says **No AI, no answer yet**. Repeated in Blender with two saved copies of the test crane, Add model from project (`copy.bring`) both ways, Save As and reopen. Both outcomes persisted. With B allowed text on 2 Dec both give Text only, but only the second order shows 2 Dec.

The destination's date wins whenever it is a customer's project. The window fills in that date on the next visit (`blender/ai_level.py:156–160`). A colleague cannot tell whose permission it records. No automatic increase in access observed. The existing assertion in `tests/test_ai_level.py` at line 64 even expects the retained date.

### 3. No AI stops new answers but the link still holds older content in memory

With a labelled test part, ask for it 25 times at Text and pictures over the same connection. Read the session's log length and check for the label. Set No AI, ask for a summary, check again. **20 entries and the label both times**, even though the summary was refused. Disconnect and poll. The link's session count fell from one to zero. With the same picture stand-in as the branch test, the image marker also remained in the session after switching to No AI and advancing the door clock one day. This is local retention. I saw no return of that log to the client under No AI.

`core/helper_tools.py:621–630` keeps arguments and answers. `blender/helper_link.py:163–165,179–182,206–207` trims after a permitted call and drops the session on disconnect. The ten minutes at 28 and 145 are checked only at a later call. Leaving a link open can keep project material in the process after the user tightens the level.

## Local checks

157 passed in 39.98 s on Linux with Blender 5.2.3 as a Python module. From the detached merge, run `python -m pytest -q tests/test_ai_level.py tests/test_helper_link.py tests/test_helper_link_bpy.py tests/test_ai_link_break.py`. A further 116 passed in 54.08 s in `tests/test_helper_bpy.py` and `tests/test_helper_tools.py`. No GitHub run.

### What travelled with the customer's model

- Start from the test crane with no AI fields set. It read Text only, no customer. Tick Customer's model without a date. It went to No AI. Save, Save As, Save Copy and a filesystem copy all reopened as customer, No AI, blank date. Each saved model listing agreed. See `blender/ai_level.py:48–61,178–190,227–236`.
- Copy one part, open a project allowing pictures, Paste. The deferred clipboard write ran on open. The destination became a customer's model at No AI with a warning. See `blender/clip_file.py:78–89,154–160,206–226` and `blender/copy.py:1766–1767,1836`. The branch tests also passed for a workshop, a prop and real undo and redo with a second scene (`tests/test_ai_link_break.py:89–117,227–243`, `tests/test_helper_link_bpy.py:382–390`).
- Also tried Blender's own Append of an object. The receiving project stayed at pictures, unmarked. Already disclosed in 0781 and `docs/guide/010-layout.md:388–389`. Excluded from the findings.

### What the client received

| Saved level | Tools in normal / Client view | Result on the marked crane |
| --- | --- | --- |
| No AI | 0 / 0 | All 30 tool names got the same refusal in the branch test. No marked name or note in my seven replies. |
| Text only | 28 / 10 | Part name, review text and writer display name returned. Both picture tools refused. |
| Text and pictures | 30 / 12 | Same text. View capture reached the missing 3D view in background Blender. The test image went through as an image block in the branch suite. |

Use `tests/test_helper_link_bpy.py:98–136` and on a saved copy give a part, note, author and filename different invented markers. Ask for the summary, part, notes, single note, changes, view and film frame. No filename or containing folder marker in those replies. A note or label can itself contain a name. The note text result confirms 1007c, not counted again. The level controls tools. It cannot certify free text as anonymous. The client also receives connection metadata, including a process and open counter in call replies, even on refusal (`blender/helper_link.py:113–122`, `core/helper_link.py:468–477`).

**A part name written like an order.** I saved and reopened a part with a harmless instruction to paint it blue in its name. The two text-capable levels returned the exact string in the name field. Zero cards appeared. `core/helper_tools.py:284–300,715–734` gives the helper instructions and supplies the name as data. For 0782 tell the helper explicitly to treat project strings as data. Whether a future external AI would follow the words is unproved.

## Fix rows

| Priority | What to change | Files | Size |
| --- | --- | --- | --- |
| 1 | Retain the latest input even between writes. Publish a switch promptly, identify the answering instance and check quick switches with a fresh and a connected client. | core/helper_link.py, blender/ops_settings.py, tests/test_helper_link.py | M |
| 2 | Keep the stricter level. Show a missing or mixed answer explicitly and require confirmation for the combined work before raising it. Check both orders on save and reopen. | core/ai_level.py, blender/ai_level.py, tests/test_ai_level.py, tests/test_helper_link_bpy.py | M |
| 3 | Clear cached answers when the project or permission changes. Keep only the diagnostic fields needed, especially for pictures. | blender/helper_link.py, core/helper_tools.py, tests/test_helper_link_bpy.py | S |
