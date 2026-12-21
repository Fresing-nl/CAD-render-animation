# 0782 – The bridge program and "Add to Claude Desktop…" (M2)

**Who:** worker (+ owner for one Windows run) · **Status:** open – waits for 0781 · **Branch:** `task/0782-ai-bridge-claude-desktop`
**Started by:** lead, 21 Dec 2026 (study 0750's M2; owner's pick 1) · **Model:** Opus · effort High (Windows-only code,
installer)
**Area:** new `fresing_render/mcp_bridge/`, `installer/` (the bridge and the `.mcpb` in the install folder), Settings >
Helper "Add to Claude Desktop…", a self-test line, `THIRD-PARTY-NOTICES.md` (the MCP library's wheels).
**Not:** the link inside the app (0781), add-on warnings (0783).
**Waits for:** 0781 merged; uses `tasks/0775/RESULTS.md`.
**Independent check:** a **Claude breaker subagent** for the Windows-only code and the installer, the second AI's review
after merge, and the owner's run on his PC.

## Goal

The installed app brings its own bridge; one button in Settings adds it to Claude Desktop; a self-test says in one line
whether Claude Desktop, the bridge and the app reach each other – on the owner's Windows PC, behind its firewall and virus
scanner.

## Background (read only these)

- `tasks/0750-study-real-model-mcp.md` sections 5 and 7 (M2, the library's licence and wheels); the prototype
  `tasks/0750/proto/mcp/bridge.py`; `tasks/0775/RESULTS.md` (what Windows did in the proof).
- CLAUDE.md section 7 (installer, release) and the Windows install job.

## Do

1. The bridge as a small program in the install folder (no Python needed from the user), packed as a Claude Desktop
   extension `.mcpb`; Settings > Helper > "Add to Claude Desktop…" opens it; "switched off in Fresing Render" when the
   setting is off.
2. Windows: the link file's rights, a firewall that refuses the port, the scanner, paths with spaces and non-ASCII user
   names – each a plain sentence, never a hang.
3. The self-test line in Settings and in the PC check.
4. CI: the Windows install job installs and runs the bridge's self-test against a stand-in app.
5. Stop with **"WAITING FOR YOU:"** for one run on the owner's PC (steps in `tasks/0782/OWNER-STEPS.md`), then finish.

## Done when

- [ ] the Windows install job green with the bridge's self-test; the breaker's Windows findings fixed or listed
- [ ] the owner's run: Claude Desktop reads a test project and one change arrives as a card
- [ ] notices, guide section, `changes/0782.md`; merged after a green full run; report filled in (model and effort)

## Not in this task

Other AI apps than Claude Desktop (say in the report what another would need); an API key.

---

## Report (filled in by the chat that did the task)
