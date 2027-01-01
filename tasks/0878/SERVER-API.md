# The render server – what parts b, c, d need (0878a)

## For the panel and Settings (b): `blender/server_link.py`

| Call | What |
| --- | --- |
| `save(address, key)` | stores both in `<config>/fresing_server.json`; `ValueError` in words for an address that is none |
| `forget()` | no server any more, the key goes |
| `set_on(True / False)` | render on the server / on this PC; the next Start uses it |
| `is_set_up()`, `is_on()` | nothing of this runs or is written while `is_set_up()` is False |
| `set_forget(True / False)`, `here()` | the tick "Delete it there at once"; `with here():` a start stays on this PC (0878b) |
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
- `"server_forget": true` in queue.json: the server also deletes the project's files when everything is back (the tick in 7 Render queue; `set_forget`).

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

### What it does when something goes wrong

| What | Then |
| --- | --- |
| a frame that ends Blender 3 times | left out; the job fails and names it, the other frames are kept |
| a card whose Blender ends 2 times on one job outside a frame (opening, a picture, the video) | leaves that job to the others and goes on with the next |
| a card that gets nowhere 3 times in a row | sits the run out |
| a Blender the graphics driver does not let go | its card waits; the others go on; only such cards left for 60 s: the run ends in words |
| the server's disk is full | the job stops with that reason; nothing is counted twice, the server goes on |
| a run whose list cannot be read now (task 0945) | it stays; tried again every 5 s (`farm.unread`), the PC gets a 500 and keeps asking |
| a run whose list is damaged | nothing is rendered, its pictures stay for `--keep-days` |
| a finished file that cannot be read | 423 for the file, its name in the answer's `held`; the PC waits 3 minutes, then the job fails and names it, the run stays |
| something that cannot be deleted | tried again every 5 s, also after a new start (`farm.trash`, `store.left`); the PC is told (`deleted: false`) |
| a version whose Blender is not where `apps.json` says | the run ends in words, the next one starts |

## Between the two

HTTP/1.1, `Authorization: Bearer <key>`, `parts.PROTOCOL` = 1 (raise it when either side changes what it says).

| Question | Answer |
| --- | --- |
| `GET /hello` | what the server is |
| `POST /may` | may this app version render here (asked before anything is sent) |
| `POST /missing` `[sha…]` · `PUT /part/<sha>` | which parts it lacks · one part, `r` + bytes or `z` + zlib |
| `POST /frames` `[job…]` | the frames an older run of these jobs has |
| `POST /runs` | starts a run (`parts.check_manifest` = what is allowed in it) |
| `GET /runs/<id>?since=N` | the jobs' states and the finished files from the Nth on, with sha256; `films` = each job's frames, `held` = files that cannot be read now |
| `GET /runs/<id>/file/<name>?from=N` | a finished file, from byte N |
| `GET /runs/<id>/log` · `POST …/stop`, `…/stop_now`, `…/stop/<job>` · `DELETE /runs/<id>[?all]` | the last one: `{"deleted": false}` = not all of it yet; `all` = this project's files too, no other's |

## What it cannot do (words for the user are there where it refuses)

- Refused, "Render it on this PC": a project with parts linked from another Blender file; an ocean, liquid or smoke baked into
  a folder with Blender's own tools (the app's liquid and finer sea are sent); a project that runs Python while it renders,
  when this user has Auto Run Python Scripts on (the server never runs any).
- A project whose texture, photo or logo went away since the job was added: its jobs fail and name the file, the others go on.
- File Output nodes a user put in the compositor are switched off on the server.
- All cards work on the oldest run first: a second user waits.
