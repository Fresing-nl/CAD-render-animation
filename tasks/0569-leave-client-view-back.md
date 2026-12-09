# 0569 – Leaving the Client view goes back to the workspace you came from

**Who:** worker · **Status:** can start (7 Dec 2026) · **Branch:** your own (`task/0569-leave-client-view-back` or the
session's)
**Started by:** lead, 7 Dec 2026 19:4x (AI user tests 0550, owner's pick **P5 (a)** in the box 19:1x; "yes, push"
19:3x) · **Model:** Sonnet · effort Medium
**Area:** `blender/lock.py` (only `FRESING_OT_client_unlock`, ~l. 666–692: its dialog text and where it goes),
`blender/ops_workspace.py` (`pick` ~l. 73: remember the workspace when the Client view is entered), tests, the guide's
Client view section, the tooltip, the function list's `changed=`, the tour stop's text if it says "Full access".
**Not:** what the Client view locks (unchanged), "Workspace > Client view" itself, Full access's own behaviour.

## What the owner picked (0550 P5)

The AI user Mark: Fresing > Unlock… > Leave it ends in **Full access** (Blender's tabs, every function), not in the
workspace he came from – by design today, the dialog says so. **Pick (a): back to the workspace before.**

## The work

1. **Remember where the user came from** when a project switches to the Client view (the workspace's name – e.g.
   Sales, Lifting, an own workspace). Keep it **for this session only** (not saved in the project – a project opened on
   a client's PC that is saved in the Client view has no "before": then Unlock… goes to **the app's default workspace**
   (`W.DEFAULT`), not Full access – say in the report which one you chose and why).
2. **Unlock… > Leave it** switches to that workspace; the dialog names it ("The project goes back to Workspace Sales:
   the model can be changed again. Workspace > Client view locks it again."). A remembered workspace that no longer
   exists (an own workspace deleted meanwhile) → the default, said in the line after it.
3. A script / test that asks for Full access by name still gets Full access (`ops_workspace.pick(…, leave=True)` with
   its name – unchanged).
4. Every visible change: the dialog's words, the button's tooltip, the guide's Client view section ("Leaving it"),
   the function list (`changed=` on the Client view entry), the tour stop's words if they say Full access. Nothing
   stored in projects.

## Tests

pytest / real-app (the group that tests the Client view – `tools/ui_test_client*` or the one 0449 added): enter the
Client view from Sales and from an own workspace, Unlock… → back there; a project saved in the Client view and opened
again → the default workspace; a deleted own workspace → the default. Lane runs; **one `[full run]`** green; version
claim; merged; released.

## Done when

- [ ] Unlock… goes back to the workspace the user came from, the dialog says which
- [ ] the default when there is no "before", never a stale name
- [ ] guide, tooltip, function list; report with an **"Owner's check"** (3 steps: Workspace Sales → Workspace > Client
      view → Fresing > Unlock… > Leave it: you are in Sales again)
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 19:4x – check `git branch -r` and `tasks/MERGING.md` first):**
- `lock.py`: 0559, 0480g (`claude/zealous-mendel-b1alez`), 0563, 0551a, 0508, 0546 change other places (`ALLOWED`,
  the Client view's keys, `apply`, `render_animation`) – you change only `FRESING_OT_client_unlock`; whoever merges
  later merges `main`.
- `ops_workspace.py`: no running branch.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 7 Dec 2026.

**What changed:** `workspaces.switch` remembers the workspace a project leaves when it enters the Client view
(`CAME_FROM`, this session only, keyed by file + scene, nothing stored in the project); `workspaces.came_from` gives the
target: the remembered one, else the app's default (**All functions**, not Full access – a project opened in the Client
view has no "before", and Full access would show Blender's own tabs and every key, which a client's PC should not get by
one click); a remembered workspace that is gone or itself locks → the default, and the dialog adds "(The workspace you
came from is gone.)". `FRESING_OT_client_unlock` names the target in its dialog and goes there. `pick(…, leave=True)`
with a name (Full access) is unchanged. Tooltip, guide ("Leaving the Client view"), tour stop text, PC-check line
`panel.client_unlock` and the test updated; function list `changed=` set at the version raise.

**Tested:** `tests/test_client_view_4.py` (5 pass, incl. new test: from Sales and Animator back there; none → default;
deleted → default), `test_functions`, `test_pccheck`, `test_tour_versions`. Not run: real-app group with a window.

**Owner's check:** 1. Workspace > Sales. 2. Workspace > Client view. 3. Fresing > Unlock… > Leave it: the dialog says
"Workspace Sales", and you are in Sales again.

**Open points:** the first lane run failed only on the tour-versions record (fixed in the second push).

**Released:** 0.2.439 (merged to main as f6219962; release jobs green). **CI runs:** 2 on the branch before the claim (lane run red on the tour-versions record, then the one `[full run]`, green), 1 catch-up (green) – no clash. The claim took about 15 hours of retries (other tasks took it first each time).
