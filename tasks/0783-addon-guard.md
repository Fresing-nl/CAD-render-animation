# 0783 – Code add-ons: a warning at start, and the Client view refuses while one is on (M3)

**Who:** worker · **Status:** done · **Branch:** `claude/youthful-brahmagupta-8l1v8m`
**Started by:** lead, 21 Dec 2026 (study 0750's M3; owner's pick 6 – without a company list)
· **Model:** Sonnet · effort Medium (one check along an existing pattern)
**Area:** new `blender/addon_guard.py`, its test; edits `core/locations.py`, `lock.py` (the Client view's refusal),
`docs/COMPANY-USE.md` one row, the guide.
**Not:** the AI link (0781), a company list of allowed add-ons (not picked), `.frsetup` switches.
**Independent check:** the second AI's review after merge.

## Goal

When an add-on that opens a port or runs outside code is on (Blender Lab's server by name, or any that listens on a
port), the app says so in one line at start, and the Client view will not open while one is on – so a customer's model is
never open to any program on the PC.

## Background (read only these)

- `tasks/0750-study-real-model-mcp.md` section 8 (the Blender Lab row) and the prototype
  `tasks/0750/proto/mcp/lab_lock_check.py` on the branch `claude/cool-babbage-gdty3m`.
- `lock.py` (how the Client view refuses), `core/locations.py`.

## Do

1. Find enabled add-ons that are not the app's own; name Blender Lab's server; check for a listening port opened by
   Blender's process after start (cheap, once).
2. The start-up line (plain words, what it means, how to turn it off); the Client view refuses with the add-on's name.
3. Fresing Render's own link (0781) is not a "code add-on" – leave a hook it can call.
4. Tests with a stand-in add-on that opens a port; `COMPANY-USE.md` row; guide line; `changes/0783.md`.

## Done when

- [x] the warning and the refusal shown in the real app (picture); tests green
- [x] merged after a green run; report filled in (model and effort, right or not)

## Not in this task

Uninstalling or blocking add-ons; a company allow list.

---

## Report (filled in by the chat that did the task)

**Done 21 Dec 2026** (Sonnet · Medium – right: one small check along an existing pattern; no going in circles).

**What changed.** `core/addon_guard.py` (rules; listening ports of this program: Windows' `iphlpapi` table, Linux
`/proc`), `blender/addon_guard.py` (start-up, project load, Client view), the left panel's message row, the Workspace
list's Client view pick (`ops_workspace.pick`). Hook for 0781: `addon_guard.own_port(port)`.

**Flagged:** an add-on called "Blender MCP" (Blender Lab's), or any TCP port that Blender itself listens on. Other
add-ons (BlenderKit, Blender's own) are not flagged.

**Tested** (web machine, Linux): `tests/test_addon_guard.py` (stand-in add-on that opens a port), real app
`ui_test_addon_guard.py` 10/10 (no port and no line on a plain start), PC-check line `panel.addon_guard` (runs on
GitHub's Windows). Pictures: `tasks/img/0783_line.png`, `tasks/img/0783_refused.png` (stand-in add-on).

**Open / limits.**
- A project saved in the Client view, or a new project whose default is Client view, still opens locked (unlocking it
  would be worse); the line shows.
- An add-on that starts its server after the Client view is on is not seen until the next project load or the next
  pick of the Client view. UDP ports are not looked at.
- Not measured on the owner's PC: whether something there (a graphics driver) listens inside Blender. The PC-check
  line fails with the port number if so.
- `core/locations.py` not edited (its only M3 part, the `.frsetup` switches, is out of scope). No tour stop (as 0733).
- The second AI's review is still to do (`tasks/0783/REVIEW-2nd.md`).

**Released:** 0.2.613 (main ef5e9f49e; published, the old-version update check green, offered to the apps).

**Runs:** one lane run red (the guide's search-word list is capped at 110 rows); a full run with one flaky 3D-web
check (that job re-run); the catch-up after the claim red (the job plan was 153, the cap 152 – times re-recorded);
then a full run red because the new packing put a test that leaves a 1.0 item in `ui_test_own_gear.py`'s job (the check
read the first file in the library folder; it now reads the one its own Save wrote); then green. **For the lead:** the
job plan sits exactly at the cap of 152 – the next new test file will trip it.
