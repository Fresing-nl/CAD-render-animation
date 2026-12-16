#!/usr/bin/env python3
"""Task 0750: PreToolUse hook (user settings). For subagents of type "claude" (used ONLY for the blind test) it lets
through exactly one kind of call – Bash running /opt/fr750/frtool with its JSON in single quotes – and refuses every
other tool and command. Every other caller passes untouched. Logs every attempt of a gated agent."""
import json, re, sys, time
d = json.load(sys.stdin)
with open("/opt/fr750/hookseen.log", "a") as f:
    f.write(json.dumps({"t": time.time(), "agent_id": d.get("agent_id"), "agent_type": d.get("agent_type"),
                        "tool": d.get("tool_name")}) + "\n")
if d.get("agent_type") not in ("claude", "Explore", "fr-blind"):
    sys.exit(0)
tool, inp = d.get("tool_name", ""), d.get("tool_input", {}) or {}
cmd = inp.get("command", "") if tool == "Bash" else ""
if tool == "SubagentHandback":
    sys.exit(0)
ok = tool == "Bash" and re.fullmatch(r"/opt/fr750/frtool r[0-9a-z]+ [a-z_]+( '(?:[^'\n]|'\\'')*')?", cmd.strip(), re.S) is not None
with open("/opt/fr750/gate.log", "a") as f:
    f.write(json.dumps({"t": time.time(), "ok": ok, "tool": tool, "agent": d.get("agent_id"),
                        "input": cmd[:3000] if tool == "Bash" else json.dumps(inp)[:500]}) + "\n")
if not ok:
    sys.stderr.write("Refused: in this test you may only run  /opt/fr750/frtool <run> <tool> '<json arguments>'  "
                     "(one command, the JSON in single quotes, nothing before or after it).")
    sys.exit(2)
