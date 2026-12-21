# 0775 – Prove the link early: Claude Desktop on the owner's Windows PC talks to Fresing Render (M0)

**Who:** worker + owner · **Status:** running – waiting for the owner's run (21 Dec) · **Branch:** `task/0775-mcp-proof-on-windows`
**Started by:** lead, 21 Dec 2026 (owner's pick 1: his own AI app through MCP first; 0750 never ran it on Windows or in
Claude Desktop – "prove it early" before 0781 / 0782 fix the design)
· **Model:** Opus · effort Medium (a throw-away kit from 0750's prototype, no app code; the shipped Windows code is 0782
at High)
**Area:** `tasks/0775/` only (the kit, the owner's steps, the results). **No app code on `main`, no version, no claim.**
**Not:** the real link (0781), the bridge and extension that ship (0782), the tool layer (0774).
**Independent check:** none needed (nothing ships); the findings feed 0781 / 0782's briefs.

## Goal

Before we build the link, the owner sees on his own PC that Claude Desktop (Windows) can start a small bridge, reach a
running Fresing Render on 127.0.0.1 with a one-time code, read a project and put one change on a card he accepts in
the app. We learn what Windows does to it (firewall, `%APPDATA%`, virus scanner, the `.mcpb` install) now, not in 0782.

## Background (read only these)

- `tasks/0750-study-real-model-mcp.md` sections 4–6 and 8 (what was tested, "Not tested: Windows …").
- The prototype on the branch `claude/cool-babbage-gdty3m`: `tasks/0750/proto/mcp/` (`app_link.py`, `app_run.py`,
  `bridge.py`, `test_mcp.py`), `tasks/0750/kit/` (how a kit for the owner was made last time, with `Run AI test.bat`).
- Only the public test models (the crane, the gantry). **No customer model, nothing of the owner's employer.**

## Do

1. A kit `tasks/0775/kit/` (zip + `OWNER-STEPS.md`): an add-on file he installs into his Fresing Render (newest
   release) that opens the link only while a menu item "M0 test link" is on, and the bridge packed as a Claude Desktop
   extension (`.mcpb`) – or, if `.mcpb` cannot be made here, the plain `claude_desktop_config.json` lines.
   Tools: 3 reading (`list_parts`, `list_joints`, `describe_project`) and 1 changing (`set_joint_limit`, shown as a
   card in a small test window with Accept / Skip; nothing changes before Accept).
2. Test the kit on Linux first with 0750's test client. Then stop: push, and write **"WAITING FOR YOU:"** with the
   steps (about 15 minutes for him): install, open the crane, ask Claude Desktop three given questions and one change,
   copy back the self-test lines.
3. **After his run:** `tasks/0775/RESULTS.md` – what worked, every Windows surprise (firewall prompt, scanner, paths,
   the extension's install, his plan's extension setting), answer times, and what 0781 / 0782 must change. Lead reads it
   before 0781 starts.

## Done when

- [x] kit tested on Linux; owner's steps in plain words; "WAITING FOR YOU" pushed
- [ ] his results in `tasks/0775/RESULTS.md`, with the changes for 0781 / 0782
- [ ] pushes to `main` only `tasks/0775/` and this task's row, `[skip ci]`; report below filled in (model and effort
      used and whether that was right)

## Not in this task

App code on `main`; an API key; anything that leaves the PC except what Claude Desktop itself sends to his Claude plan
(test models only).

---

## Report (filled in by the chat that did the task)

**Part 1 done 21 Dec 2026 – the kit; waiting for the owner's run.** (Opus · Medium; right so far – a port of 0750's
prototype, no new design.)

**The kit** `tasks/0775/kit/FresingM0Kit-1.zip` (26 kB; made by `tasks/0775/kit_src/make_kit.py`), his steps
`tasks/0775/kit/OWNER-STEPS.md` (6 steps, ~15 min):
- `m0_link.py` – the app side, loaded by **"Start Fresing Render with the M0 test link.bat"** (`blender.exe
  --app-template fresing_render --python m0_link.py`), not installed: CLAUDE.md §8 says an add-on's enabled state and
  preferences do not survive a restart with the app template on. Off until **Fresing > M0 test link: off – switch on**
  (also a small **M0** menu in the top bar). 0750's `app_link.Link` cut down: 127.0.0.1 only, one-time code, link file
  in `%APPDATA%\Fresing Render\m0_link\<pid>.json`, web requests and wrong codes closed. Tools: `describe_project`,
  `list_parts`, `list_joints`, `card_state` (reading) and `set_joint_limit` (a card; checked before the card – an unknown
  joint or lower ≥ upper is an error, no card). The card is Blender's own dialog (`invoke_props_dialog`, Accept /
  Skip / Cancel = answer later from the Fresing menu), opened from a timer. **M0: copy the report** = both sides' logs
  with times (the app's in memory, the bridge's `bridge-log.txt`) to the clipboard.
- `fresing-render-m0.mcpb` – the bridge as a Claude Desktop extension, **type node** (Claude Desktop ships Node; no
  Python needed on his PC), Node standard library only, 0750's messages (2026-07-28 and the older handshake).
  Validated with Anthropic's `@anthropic-ai/mcpb` 2.1.2 (`mcpb validate`: passes; not signed). The pick-3 mix is in:
  a call waits **50 s** on the card, then answers "waiting for the user" with the card id; the card stays up
  (`detach`) and `card_state` reads it later.
- `fallback/` – the Python bridge with Fresing Render's own Python and the `claude_desktop_config.json` lines, only if
  extensions are off.

**Tested on Linux** (`tasks/0775/kit_src/test_m0.py`, **18 passed**, 15–45 s; the app side in Blender 5.2.3 as a module
on the Learning hub's crane, both bridges): tools listed, reading answered, **the project unchanged before Accept**,
Accept / Skip, refused before a card, the 50 s wait → "waiting for the user" → `card_state` accepted, the AI app's
cancel takes the card down, Client view = 4 reading tools and a change refused, web request / wrong code closed, link
file 0600, link off → a plain sentence, the report holds both logs. Paths with a space and an accent. **Real app**
(Blender 5.2.3 with the template and the installed extension 0.2.604, under xvfb, `--python m0_link.py`): the menu entry
is there, the link opens, the card window comes up over the 3D view, Accept set Boom to −2 … 37°, the Node bridge's
client got the answer 3.5 s after the call.

**Found for 0781 / 0782 already:** 0750's `bridge.py` checks the app with `os.kill(pid, 0)` – on Windows Python's
`os.kill` calls TerminateProcess: **it would have closed Fresing Render.** The kit's Python bridge uses OpenProcess /
GetExitCodeProcess; Node's `process.kill(pid, 0)` is a real test on Windows. The real bridge must never use `os.kill`.

**Not tested (needs his PC):** Windows itself, Claude Desktop, the `.mcpb` install, SmartScreen / firewall / scanner,
his plan's extension setting, Claude Desktop's own time limit on a tool call.

**Next:** his run → `tasks/0775/RESULTS.md`.
