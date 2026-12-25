# The render server – what parts b, c, d need (0878a)

## For the panel and Settings (b): `blender/server_link.py`

| Call | What |
| --- | --- |
| `save(address, key)` | stores both in `<config>/fresing_server.json`; `ValueError` in words for an address that is none |
| `forget()` | no server any more, the key goes |
| `set_on(True / False)` | render on the server / on this PC; the next Start uses it |
| `is_set_up()`, `is_on()` | nothing of this runs or is written while `is_set_up()` is False |
| `hello()` | asks the server, up to ~10 s (**call it in a thread**): `{"cards", "apps": {version: Blender}, "user", "free_gb"}` or `{"error": words}` |
| `goes_there(qdir)` | this run went to the server |

- `queue.start(context)` raises `RuntimeError` with the reason (Blender offline). All else comes back as a job's message:
  status, percent, "Frame 12 of 250", "The server does not answer since 14:05 – trying again", a refusal in words.
- Stop, Stop now (`queue.kill`), Remove, Render again, "goes on when the app is closed", the customer's folder: as on this PC.
  The first Stop now stops the server; pressed again it ends the PC's program too.
- `status.json` has `"server": true`; `server_run.json` in the queue folder has `files`, `bytes`, `new_bytes` (sent), `seconds`.
- A copy of a project made **before** a server was set up has no list of its outside files: such a waiting job is refused with
  "open the project and add the job again".
- Not used on the server: this PC's graphics limits (`pace`). Sleep / shut down when done: the PC stays on, `ending.why` says so.
- `"server_forget": true` in queue.json: the server also deletes the project's files when everything is back (no button yet).

## For the set-up (c): `server/receiver.py`

    python receiver.py --root <folder> --new-key <user>        prints the key once; a new key ends the old one
    python receiver.py --root <folder> --apps apps.json --cards 2 --address <private address> [--port 8789]
                       [--threads N] [--quiet 1800] [--keep-days 7] [--keep-free 5] [--wrap "prefix"]

- `apps.json`: `{"<app version>": {"blender": "<bpy.app.version_string>", "package": "bl_ext.user_default.fresing_render",
  "command": ["<blender>", "--background", "--disable-autoexec", "--python", "<app>/server/card.py", "--"], "env": {…}}}`. One
  entry per app version; read at the start of the program: restart it after adding one.
- One Blender per card, each sees its own card only (`CUDA_VISIBLE_DEVICES`); a card more = `--cards` one higher, the app needs
  nothing. `--threads` = processor threads per card. `--wrap` goes in front of each Blender (a memory limit).
- A Blender that shows no sign of life for `--quiet` seconds is ended and started again (a third of it once frames come).
- `<root>/users/<user>/`: `files/`, `parts/` (projects, once each), `runs/<id>/`. Only the program's own user may read them.
- The program ends its Blenders when it ends, however it ends; it goes on with every run at its next start.
- The line is **not encrypted** by the program: bind it to the Tailscale address (d).

## Between the two

HTTP/1.1, `Authorization: Bearer <key>`, `parts.PROTOCOL` = 1 (raise it when either side changes what it says).

| Question | Answer |
| --- | --- |
| `GET /hello` | what the server is |
| `POST /may` | may this app version render here (asked before anything is sent) |
| `POST /missing` `[sha…]` · `PUT /part/<sha>` | which parts it lacks · one part, `r` + bytes or `z` + zlib |
| `POST /frames` `[job…]` | the frames an older run of these jobs has |
| `POST /runs` | starts a run (`parts.check_manifest` = what is allowed in it) |
| `GET /runs/<id>?since=N` | the jobs' states and the finished files from the Nth on, with sha256 |
| `GET /runs/<id>/file/<name>?from=N` | a finished file, from byte N |
| `GET /runs/<id>/log` · `POST …/stop`, `…/stop_now`, `…/stop/<job>` · `DELETE /runs/<id>[?all]` | |

## What it cannot do (words for the user are there where it refuses)

- A project with parts linked from another Blender file is refused.
- Plain Blender simulation caches (cloth, fluid) are not sent; the app has none of its own there (liquid and sea are sent).
- File Output nodes a user put in the compositor are switched off on the server.
- All cards work on the oldest run first: a second user waits.
