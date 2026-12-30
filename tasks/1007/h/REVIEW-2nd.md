# 1007h – What the user's own AI app can see (0781)

Second AI · 30 Dec 2026 · pre-merge review. Detached copy of main `224de922d` with `claude/ecstatic-heisenberg-k2b3c2` at `8fe833f99`. Clean merge, including TASKS.md. Paths below the package start at `fresing_render/`.

**Verdict so far – follow-up needed.** Hold 0781 for the two-app check. A reply can name the wrong window as the one used last.

## Findings

### 1. A quick switch sends the question to the other app and reports success

In two separate Linux processes run the normal Door and Client with the stand-in App from `tests/test_helper_link.py:21–59`. Start A, start B one second later, use A once at 2 s (call its real `used()` as the mouse handler does), then ask which app answered. **B** at 2.27 s. Do nothing else and ask at 6.28 s. **Still B.** Use A again and ask at 6.33 s. **A**. All three answers said the question went to the one used last. No file edits or fake clock.

`blender/ops_settings.py:404–405` passes the input on. `core/helper_link.py:54,287–292` drops activity within five seconds of a file write. No later poll restores that click. Lines 143–162 and 602–610 choose by the stored time, 473–476 make the unconditional claim. The two existing tests at `tests/test_helper_link.py:497–553` wait six clock seconds or write the times themselves. The user can read about the wrong project or look in the wrong window for a proposal. Each project still applies its own level. No cross-project change demonstrated.

### 2. The combined project says the customer answered even when one has yet to reply

Give A permission for pictures on 1 Dec 2026. Mark B as a customer's model with no answer. Combine A and B in both orders with `core/ai_level.py:115–121` (`together`), then read `line` at 104–112. Measured on Linux. A receiving B says **No AI, the customer answered on 1 Dec**. B receiving A says **No AI, no answer yet**. With B allowed text on 2 Dec both give Text only, but only the second order shows 2 Dec.

The destination's date wins whenever it is a customer's project. The window fills in that date on the next visit (`blender/ai_level.py:156–160`). A colleague cannot tell whose permission it records. No automatic increase in access observed. The existing assertion in `tests/test_ai_level.py` at line 64 even expects the retained date.

## Local checks

157 passed in 39.98 s on Linux with Blender 5.2.3 as a Python module. From the detached merge, run `python -m pytest -q tests/test_ai_level.py tests/test_helper_link.py tests/test_helper_link_bpy.py tests/test_ai_link_break.py`. No GitHub run.

## Fix rows

| Priority | What to change | Files | Size |
| --- | --- | --- | --- |
| 1 | Retain the latest input even between writes. Publish a switch promptly, identify the answering instance and check quick switches with a fresh and a connected client. | core/helper_link.py, blender/ops_settings.py, tests/test_helper_link.py | M |
| 2 | Keep the stricter level. Show a missing or mixed answer explicitly and require confirmation for the combined work before raising it. Check both orders on save and reopen. | core/ai_level.py, blender/ai_level.py, tests/test_ai_level.py, tests/test_helper_link_bpy.py | M |
