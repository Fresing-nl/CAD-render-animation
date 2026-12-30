# 0781 – The link for your AI app (M1) and a project's AI level

**Who:** worker · **Status:** open – can start (lead, 30 Dec 2026) · **Branch:** `task/0781-ai-link-and-ai-level`
**Started by:** lead, 21 Dec 2026 (study 0750's M1; owner's picks 1, 2, 5)
· **Model:** Opus · effort High (a new saved field in the project; a port on the user's PC)
**Area:** new `core/helper_link.py`, `blender/helper_link.py`, `tests/test_helper_link*.py`; the AI level: one saved
project field (`fields.json` kind), the title bar, Settings section by `SETTINGS_SECTIONS`.
**Not:** the bridge and Claude Desktop extension (0782), add-on warnings (0783), an API key.
**Lead, 30 Dec 2026: it starts without 0775.** 0780 is on `main`. The owner's run on Windows (0775) has not been done since 21 December; what only Windows can show (rights of the link file, firewall, Claude Desktop's extension) goes in a list "for 0782" in the report, and 0782 still waits for the owner's run. When `tasks/0775/RESULTS.md` is there before you end, read it. New reason: 1021, an AI that looks at a generated world and improves it (`tasks/1021-an-ai-that-looks-at-the-world-and-improves-it.md`): its tools come later through the same link, so the link knows no tool by name and passes on pictures as well as text.
**Independent check:** a **Claude breaker subagent** (project format + something that listens on a port) and the second
AI's review after merge.

## Goal

With "Let AI apps on this PC use Fresing Render" on (off from the start), the user's own AI app reaches the open project
through 127.0.0.1 with a one-time code; every change it asks for is a card; and each project holds what its customer
allowed – the app refuses anything more.

## Background (read only these)

- `tasks/0750-study-real-model-mcp.md` sections 4, 5, 7 (M1) and 8; the prototype `tasks/0750/proto/mcp/app_link.py`,
  `test_mcp.py` on the branch `claude/cool-babbage-gdty3m`; `tasks/0775/RESULTS.md` when it is there.
- The owner's picks (`tasks/ai_review_picks/PICKS.md`) 1, 2, 5.

## Do

1. **The AI level** – a project field with three values: No AI · Text only · Text and pictures, plus the date of the
   customer's answer and a "Customer's model" tick. A project marked "Customer's model" starts at **No AI**; the user
   sets the level from the customer's written answer (the date is asked when he raises it). Shown in the title bar
   ("AI: none" / "AI: text" / "AI: text + pictures"). Old projects open as not a customer's model.
2. **The link:** 127.0.0.1 only, a one-time code, the link file in the user's settings folder (rights: this user only),
   busy / frozen / closed / cancelled answers as tested in 0750; the Settings row; with "off" no port opens at all.
3. **Enforced by the app**, not by the AI app: every call goes through 0774's gate with the project's level; No AI
   refuses every call with one sentence that names the project setting; Text only refuses picture tools.
4. **A change waits up to ~60 s** for Accept on its card, then answers "waiting for the user"; `card_state` lets the AI
   app ask later (pick 5). Two open apps: the card goes to the one used last and the answer says so.
5. Client view: reading tools only. Tests for each level × each tool kind, and the breaker's attempts (wrong code, other
   user, port taken, project switched mid-call).

## Done when

- [ ] a Customer's model project refuses every call; Text only refuses pictures; tests for every level
- [ ] the link: off by default, no port when off; tests from 0750
- [ ] old projects open the same; `fields.json` kind; breaker findings fixed or listed
- [ ] guide section; merged after a green full run; report filled in (model and effort, right or not)

## Not in this task

The bridge program and its install (0782); `.frsetup` company switches beyond "AI apps: off" (not needed while Fresing
is the only user – say if one is trivial to add).

---

## Report (filled in by the chat that did the task)
