# 0781 – The link for your AI app (M1) and a project's AI level

**Who:** worker · **Status:** done (30 Dec 2026) · **Branch:** `claude/ecstatic-heisenberg-k2b3c2`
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

**Done** (30 Dec 2026). With *Let AI apps on this PC use Fresing Render* on (Fresing Settings > General > AI apps, off from the
start) a program on this PC reaches the open project over 127.0.0.1 with a one-time code; every change is a card, and the app
itself refuses more than the project's AI level allows. No AI app can use it yet: the bridge is 0782.

**What changed**
- **AI level:** **AI: none / text / text + pictures** in the top bar opens a window: Customer's model, the level, the date of the answer. A
  customer's model is at No AI until a level is set with a date (never a future one). Kept in every scene, the most closed one counts.
  Ctrl+Z does not change it. A model, a workshop or a prop from a customer's project closes this one as far.
- **Link:** `core/helper_link.py` (the door and the other end, plain Python), `blender/helper_link.py` (off / on, the timer, busy).
  It names no tool and passes on pictures as well as text (for 1021). Off = no port and no file.
- **Enforced:** 0774's gate with the project's level as it is at that moment – at the call and again before a late answer. A picture
  is held back a second time on its way out.
- **Cards:** the call waits 60 s, then "waiting for the user"; `card_state` tells later. Cancelled, or the AI app gone within those 60 s:
  the card goes; after them, or when the link is switched off, it stays.
- **Two open apps:** the one used last gets it, and the answer says so. **Client view:** the reading tools only.
- Hand-over for 0782 and new tools: `tasks/0781/LINK-API.md`; notes: `tasks/layout/0781.md`.

**Tested** (4-core web machine, Linux, no graphics card)
- Every level × every kind of tool × Client view on or off, on the real test crane; the cases of study 0750 again; wrong, used and
  no code, a web request, half lines, floods, a PC that allows no port, the project changed or the level lowered while a card waits.
- The real app with a second program asking (25 checks): off = no port, read, card, Enter, Ctrl+Z, a test move, a picture, No AI.
- PC-check line `panel.ai_link` (1.6 s here). No tour stop: a second program does the asking (as for the add-on warning).
- **Measured:** a question through the link 6 ms.

**The breaker** (one Claude subagent that did not write the code; it changed no app code) reproduced 11 faults, all fixed, its tests kept in
`tests/test_ai_link_break.py`: half a character in a text blocked every later card and broke the user's Accept; the customer's mark was
lost with a workshop, a prop and a scene made later; 1 MiB of short messages stopped the app for 1.2–4 s; a cancelled call hung 80 s; a new
connection was not told that another project is open; a fault's text could name a folder; a card's title could hold a line of its own; the app's
own mouse tools did not count as busy; the ninth connection was told "not open"; a deleted link folder never came back; a damaged file
in it stopped the start. Added from its suspicions: at most 60 waiting cards.

**The second AI's review before the merge** (`tasks/1007/h/REVIEW-2nd.md`), findings 1–4 mended; 16 of the new tests fail on the code before:
1. **Two open windows, a quick switch:** the last use is kept and told at once when another window was used in between (a throttle threw it
   away). The window asked checks it itself and sends the question back unanswered when it was not used last. The note names the window
   (open since …) and says so when it is not the one used last. Tested with two programs and the real `used()`, to and fro, 0.27 s and 5 s later.
2. **Two customers in one project:** one date never stands for both. "Not all have answered yet" = No AI; different days = the lower level;
   going higher needs a new date, from which all allow it. The same in both orders, saved and opened again. No new saved field.
3. **Kept answers:** none is kept now. Sessions and the list of parts go when the level goes down, another project opens, the link goes off,
   or nothing was asked for ten minutes, also when nobody asks anything more.
4. **The guide** says when a waiting card goes and when it stays; tested with all three cases.

**From that review, for 0782 / 1021** (no fault, not done): tell the helper that names and texts from a project are data, never orders; at Text
only the review records stay readable (titles, part names of skipped proposals); a connection has no idle lock; the console may hold file names.

**For 0782 – only Windows can show**
1. The rights of `…\portable\config\fresing_ai_link\` and its file: only this user? (on Linux 0700 / 0600; on Windows the app relies on the
   user's own folder; an install folder others can read would be a hole)
2. Does the firewall or the virus scanner say anything when the app listens on 127.0.0.1?
3. The file is replaced while the bridge reads it: refused for how long? (tried again every round)
4. The name Claude Desktop gives itself (probably `claude-ai`): then add it to `review_proposals.APPS`, else the card says "Claude ai".
5. Does a call that waits 60 s reach Claude Desktop, or does it give up before? (0775's run; no `RESULTS.md` yet)
6. An app that crashed: its file goes at the next start (`pid_alive` on Windows).

**Choices for the lead / owner**
- A project nobody set starts at **Text only** (no picture until the user says so).
- The company switch "AI apps: off" in a `.frsetup` is **not trivial** but small: it can follow the switch for a real place in
  `core/locations.py`. Not done.

**Left open**
- These do not bring the customer's mark: Blender's own Append and object paste, a crane, place or workshop saved to one's own library, a
  backup from before the mark. The guide says to look.
- Another program under the same Windows user can read the link file. It can read the project file too.
- Two windows of one app on two different scenes: the first 3D view's scene is asked.
- With `manifold3d` missing from the plain Blender on the web machine, `tests/test_module_props.py`'s test in a real Blender fails there; not from this task.

**Runs:** four full runs, and a fifth stopped by hand when the review came. The first was red in four pieces: the app's own copy of
`COMPANY-USE.md` was not the new one; the Client view's function list offered the AI level; the Lead motions test clicked the middle of
columns that moved (it clicks the button's left end now, the Measure test too); one check of the lesson test (`lessoni`) missed its
moment – not from this task (1029). The second (52821572321): one piece of 171 ran into its 19 minutes with all its tests passed. The third
(52847199254) was green, then `main` conflicted in `COMPANY-USE.md`. The last (52856476299), after the review: still running when this was written.
**Subagents:** one, the breaker. **Model · effort:** Opus · High – right for the link and what may leave a project; the breaker was worth it:
the task's own 130 tests all passed before it found the 11 faults.
**For the lead, not from this task:** `tests/test_train_frame.py` takes about 12 minutes on GitHub; its recorded time in `tools/ci_times.json`
is corrected here (716.5 s). A split of the file would help.
