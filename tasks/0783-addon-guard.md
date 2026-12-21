# 0783 – Code add-ons: a warning at start, and the Client view refuses while one is on (M3)

**Who:** worker · **Status:** running · **Branch:** `claude/youthful-brahmagupta-8l1v8m`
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

- [ ] the warning and the refusal shown in the real app (picture); tests green
- [ ] merged after a green run; report filled in (model and effort, right or not)

## Not in this task

Uninstalling or blocking add-ons; a company allow list.

---

## Report (filled in by the chat that did the task)
