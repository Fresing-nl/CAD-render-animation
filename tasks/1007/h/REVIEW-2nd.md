# 1007h – What the user's own AI app can see (0781)

Second AI · 30 Dec 2026 · pre-merge review. Detached copy of main `224de922d` with `claude/ecstatic-heisenberg-k2b3c2` at `8fe833f99`. Clean merge, including TASKS.md. Paths below the package start at `fresing_render/`.

**Verdict so far – follow-up needed.** The stricter level wins when two customers' projects meet. The date shown as evidence of consent can belong to the wrong project.

## Findings

### 1. The combined project says the customer answered even when one has yet to reply

Give A permission for pictures on 1 Dec 2026. Mark B as a customer's model with no answer. Combine A and B in both orders with `core/ai_level.py:115–121` (`together`), then read `line` at 104–112. Measured on Linux. A receiving B says **No AI, the customer answered on 1 Dec**. B receiving A says **No AI, no answer yet**. With B allowed text on 2 Dec both give Text only, but only the second order shows 2 Dec.

The destination's date wins whenever it is a customer's project. The window fills in that date on the next visit (`blender/ai_level.py:156–160`). A colleague cannot tell whose permission it records. No automatic increase in access observed. The existing assertion in `tests/test_ai_level.py` under `test_a_model_of_another_project_closes_this_one_as_far` even expects the retained date.

## Fix rows

| Priority | What to change | Files | Size |
| --- | --- | --- | --- |
| 1 | Keep the stricter level. Show a missing or mixed answer explicitly and require confirmation for the combined work before raising it. Check both orders on save and reopen. | core/ai_level.py, blender/ai_level.py, tests/test_ai_level.py, tests/test_helper_link_bpy.py | M |
