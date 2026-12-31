# The link – hand-over for the bridge (task 0782) and for new tools (1021 …)

**The bridge** (Claude Desktop's extension, a program of its own) uses `core/helper_link.Client`; the module is plain Python and
imports only the standard library (and `update_helper.pid_alive` when no `alive` is given).

```python
c = Client(folder, "claude-desktop")        # the client's name as MCP's initialize gives it (clientInfo.name)
c.tools()                                   # {"tools": [MCP tool entries], "instructions": str, "why": "" | why none}
c.call(name, args, on_wait=lambda card: …)  # {"content": [MCP blocks], "error": bool, "card"?: id, "note"?: str}
c.cancel(c.n)                               # from another thread: the user stopped the call that runs now
c.close()                                   # the card of a call that still waits goes; one answered "waiting for the user" stays
```

- `folder` = `<Blender's CONFIG folder>/fresing_ai_link` (Windows: `…\portable\config\fresing_ai_link`; tests:
  `FRESING_AI_LINK_DIR`). One file per open app, `<pid>.json`: `{"v", "pid", "port", "code", "answer", "used", "version"}`.
  `Client` takes the one used last, reads the file again for every connection (the code changes each time) and checks `answer`,
  so a stranger on the port of an app that crashed is passed over.
- `content` and `error` go into MCP's result as they are (`isError` = `error`). Pictures are blocks
  `{"type": "image", "data", "mimeType"}`: a tool returns `{"picture": <base64>, "type": "image/png"}` anywhere in its answer.
- `NoApp` = a sentence for the user: not open / closed / does not answer.
- `tools()` changes with the project's level and the Client view: ask it at every `tools/list`, never keep it.
- `on_wait` is called when a change waits on its card: the moment for an MCP progress message. The answer comes after Accept or Skip,
  or after 60 s as "waiting for the user" – then `card_state` tells later.

**On the wire** (one JSON object per line, UTF-8):

| To the app | From the app |
| --- | --- |
| `{"hello": code, "client": name, "knows": "<project of the last answer>"}` first, within 5 s | `{"ok": true, "answer": …, "v": 1}`; `{"ok": false, "full": true}`; or the connection closes |
| `{"id": 7, "tools": true}` | `{"id": 7, "tools": […], "instructions": …, "why": …}` |
| any message with an `id` | `{"id": 7, "elsewhere": true}`: the user went on in another window; nothing was asked or done. `Client` reads the files again and asks there. `"anyway": true` in the message asks this window all the same (the one used last cannot be reached; the note then says so) |
| `{"id": 8, "call": "add_joint", "args": {…}}` | maybe `{"id": 8, "waiting": card, "up_to_s": 60}`, then one `{"id": 8, "content": […], "error": …, "project": …}` |
| `{"cancel": 8}` | nothing; a card that waits goes |

Limits: 8 connections, 32 calls at once, 256 messages in one round (50 ms), 1 MiB per message in, 64 MiB of answers nobody reads. Anything that is no message ends the
connection.

**A new tool** needs nothing here: an entry in `core/helper_tools.TOOLS` with its `kind` and `level` is offered, gated and passed on.
A tool that is not `READ`, or sends a picture, is refused while the app is busy (`blender/helper_link.busy`).

- `project` = a word for the project that is open there now. `Client` says it at the next hello (`knows`): opened another project, or
  went to another window, and the first call is refused once with "Another project is open …".
- `c.cancel(…)` ends the waiting call at once, in the thread that waits.

**A new way to bring something of another project in** calls `ai_level.bring_along(path)` when it is in, and shows the line it returns.
