# 0878 – Render on the server (0878a – e)

**From:** study 0789, build tasks R1 – R5. **The owner picked on 23 Dec 2026:** our own way of sending renders · tests in a separate virtual machine with its own card. The card for his renders is settled after a measurement on his PC (0876a, point 7). Workers' renders: later.
**This repository is public:** nothing about the owner's home, network or customers, no address, no key.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (R1) | Send, receive, the film shared over the cards | Opus · High | 0837b and 0852g (same file `blender/queue.py`) |
| **b** (R3) | In the app: "Render on: this PC · the server", Settings, words, guide | Opus · Medium | a (on `main`): **can start** |
| c (R2) | The server's set-up: starts by itself, right versions, memory rules, deleting, encrypted disk | Opus · High | a, the machine; brief later |
| d (R4) | From another place: Tailscale steps, fewer megabytes after reopening | Opus · Medium | a; brief later |
| e (R5) | The virtual machine for tests, then workers' renders | Opus · High | c; brief later |

---

# 0878a – Send, receive, share

**Who:** worker · **Model:** Opus · effort High (projects leave the PC) · **Status:** done: **starts from 0852g's finished branch** (green, waiting for the merge train): if `main` does not have 0852g yet, merge `claude/intelligent-johnson-esfys5` into yours first; queue only when 0852g is on `main` · **Branch:** the session's
**Area:** new `fresing_render/server/`, small hook in `blender/queue.py`, tests, `docs/COMPANY-USE.md`, `tasks/0878/SERVER-API.md`. **Not:** the panel (b). The prototype on `claude/friendly-euler-1lknrc` is the start: take what is good, write it clean, never merge it

1. **Sender on the PC, receiver on the server, one Blender per card, any number of cards:** they work on one film, one frame each. A faster card simply does more frames. A card added later needs no change in the app.
2. Everything 0789 tried works again: stop and go on, a killed Blender, a server that goes away, a PC that goes off, finishing on the PC what the server began.
3. **The gaps 0789 left:** a Blender that hangs is noticed and restarted; files once on the server, not twice; deleted when everything is back, the rest after 7 days; image sequences sent along.
4. **Exactly the PC's Blender and app version,** else refused in words.
5. **Only on a private network address;** a public one is refused. A key per user, stored scrambled; one user cannot see another's runs. A project's name never stands in a command line.
6. **Off from the start.** Without a server set up nothing of this runs and nothing reaches the network. `docs/COMPANY-USE.md` says what goes where.
7. Tried between two Linux processes and from Windows as far as GitHub's Windows machines allow; what only two real machines can show is listed for the owner.

**An independent breaker** (a subagent that did not write it): wrong key, half files, evil file names, a full disk, two PCs at once, a frame that comes back damaged.
**Done when:** a film with textures, logo, music and a sky photo comes back frame by frame, every pixel the same as on the PC · all tries as tests · hand-over note for b and c · one green `[full run]`, report, queued.

## Design (0878a)

| File | What |
| --- | --- |
| `server/sender.py` | on the PC, in place of `queue_runner.py`: queue folder in, `status.json` / `done_<job>.json` / PC queue out; `server_run.json` = where it was |
| `server/client.py` | the PC's one connection: private addresses only, waits for a server that is away, files resumed and compared |
| `server/receiver.py` | the server program: who may ask, what is asked; `--new-key` |
| `server/farm.py` | the runs, one Blender per card, which hangs or died, taking over frames, deleting |
| `server/store.py` | a user's files once on the disk, found again by their parts, linked into the runs |
| `server/share.py` | one film over the cards: claim files; `queue._film` uses it |
| `server/card.py` | in Blender on the server: a card's worker |
| `server/parts.py` | what both sides agree on: parts, names, addresses, the run's list and its check |
| `blender/server_link.py` | the app's side: settings, outside files, `put_paths`, `pick_up` |

What the parts say to each other: `tasks/0878/SERVER-API.md`.

## Report (0878a)

**Chat / date:** worker, Claude Code on the web, Opus · High, 25 Dec 2026. The effort was right: the independent test found 26
faults behind green tests. 

**What changed:** the render queue can hand its projects to a render server of the owner's own. Nothing of it can be seen or
switched on in the app yet (part b); without a server set up nothing runs, nothing is written, nothing is sent.
- PC: `server/sender.py` + `client.py` in place of the renderer; `blender/server_link.py`; hooks in `blender/queue.py`.
- Server: `receiver.py`, `farm.py`, `store.py`, `share.py`, `card.py`. Any number of cards on one film, one frame each.
- `docs/COMPANY-USE.md` row 13 and "A render server of your own"; hand-over note for b, c, d: `tasks/0878/SERVER-API.md`.
- Written anew from the prototype's ideas; `claude/friendly-euler-1lknrc` is not merged.

**Tested and measured**
- A film of the test crane (6 small frames; a texture, a row of pictures, a logo, music, a sky photo, all outside the project)
  rendered by this PC's queue and by the server with two Blenders: every pixel the same, the picture too
  (4-core web machine, processor only). The PC finishes a film the server began: only the missing frame is rendered.
- The installed app on GitHub's Windows machine, server and PC on that one machine: there and back, stop and go on, a killed
  and a hanging Blender, the server away, the PC's program ended, a wrong key, and a real film with the same pixels: all OK, 65 s.
- Everything 0789 tried and every gap: `tests/test_render_server.py` (90), `test_render_server_app.py` (9).
- **The independent breaker** (a subagent that did not write the code): 56 tests, 31 failed at first = 26 faults, all fixed;
  its tests stay as `tests/test_render_server_break.py`. The worst: letters in the user's own font, a saved scene's brand kit and
  a row of pictures could look different on the server without a word; frames lost after a server restart or on a full disk;
  one project that could not start held up every user.
- **A fault of the PC check found on the way:** `heavy.import_into_project` (0.2.507) opened a project of its own and did not say
  so: its crane stayed in the scene for every Heavy line after it (76 materials instead of 15), and the EEVEE line took anything
  from 57 to 402 s on GitHub. My tests' recorded times packed that line behind it: over 9 minutes, stopped 3 times. The same without my
  change (272 and 271 s for the first tiny picture). Fixed in `pccheck/heavy.py`, one line and a test: 142 s on the 4-core web
  machine. The owner's Heavy numbers for the lines after it drop once.
- Runs: 2 lane runs (the first red: one of my tests expected frame 1 to come back first, and GitHub's own checkout of one job
  hung), 3 `[full run]`s (the first red by the fault above; its failed piece was re-run twice before I looked for the cause –
  I should have looked after the first; the second red because I had not written the PC check's recorded copy again).

**What only two real machines can show (for the owner, once the server stands – part c)**
1. A project from the Windows PC rendered on the Linux server: here both sides ran the same system. Colours and noise can differ a
   little between a graphics card and a processor, or between two kinds of card; a film finished on another machine can show it.
2. The film's stamp worked out the same on Windows and Linux. If not, the frames are rendered again when the PC finishes a film
   the server began: slower, never wrong.
3. Two graphics cards at once: each Blender sees its own card, the faster one makes more frames.
4. A graphics driver that hangs: the card waits, the other goes on.
5. The time to send a real project, and the PC asleep or switched off for a night.

**Open points / follow-up tasks**
- **For the lead (c, d): the line is not encrypted by the program.** It only listens on and sends to private addresses;
  Tailscale does the encrypting. In a plain office network someone who can listen can read a project.
- All cards work on the oldest run first: a second user waits.
- Refused with "Render it on this PC": linked Blender files, simulations baked with Blender's own tools, projects that run their own
  Python (only with Auto Run on). This PC's graphics limits are not used on the server; the PC does not sleep or shut down by
  itself after a render on the server.
- A setting that names a file in a way of its own must be added to `server_link._walk`, or the server renders without it.

---

# 0878b – In the app: "Render on" (brief 26 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, in the merge train (26 Dec) · **Branch:** the session's
**Area:** new `blender/ops_server.py`, `ui_server.py` (a section of Fresing Settings, found by name); one row in the render queue's panel; words, tests, a real-app test, tour, PC check, guide, `docs/COMPANY-USE.md` if a word changes. **Not:** `server/`, `queue.py`'s way of sending, the server's set-up (c)

Every call is in `tasks/0878/SERVER-API.md`, "For the panel and Settings (b)". There is no server yet: everything is tried against the receiver started on the same machine, as 0878a's tests do.

1. **Settings > Render server:** address, key, **Test the connection** (in a thread; the window never waits): cards, free space, the app versions it has, or the reason in words. Remove. The key is never shown again after saving, not in a report, a log or a picture.
2. **Render queue: "Render on: This PC · The server"**, one row, there **only when a server is set up**. Without one nothing in the app looks different.
3. **While it renders:** the same rows, bar and buttons as on this PC, plus which card makes how many frames, what is being sent (MB of MB), and "The server does not answer since 14:05 – trying again". Stop and Stop now say what each ends.
4. **Before sending,** one line: how much goes to the server, and that it is deleted there when everything is back, the rest after 7 days. A tick "Delete it there at once when it is done" (`server_forget`).
5. **Refusals** (`SERVER-API.md`, last section) stand at the job with the button "Render it on this PC".
6. A waiting job made before the server was set up says "open the project and add the job again", with a button that opens it.
7. **"This PC does not sleep or shut down by itself after a render on the server"** is said where that is set.
8. Guide: one page, no address or name of a real machine in it (this repository is public).

**Done when:** real-app test: set up, test the connection, send a two-frame film to a receiver on the same machine, Stop now, go on, all frames back, Remove, the row is gone · a server that goes away and a wrong key in words · one green `[full run]`, `changes/0878b.md`, report with the steps for the owner's first try once the server stands, queued.

## Report (0878b)

**Chat / date:** worker, Claude Code on the web, Opus · Medium, 26 Dec 2026. The effort was right: a feature along known patterns.

**What changed:** the render server can now be set up and used in the app. Without a server set up only the
section in Settings is new; everything else looks as before.
- **Fresing > Settings > General > Render server:** address, key, Test the connection (the window does not wait), Remove.
- **7 Render queue:** the row Render on: This PC · The server; how much goes there and when it is deleted; the tick "Delete it there at
  once when it is done"; while it renders the MB sent, the frames per card and since when the server is away; at a refused job
  "Render it on this PC"; at a job from before the set-up "Open its project".
- New: `blender/ops_server.py`, `ui_server.py`, `core/server_words.py`. `server/` and the queue's way of sending are untouched.
- Guide: "Render on a server of your own" under 7 Render queue. PC check line, test tour stop, function entry, `docs/COMPANY-USE.md`.

**Tested and measured** (4-core web machine, processor only; server and PC on that one machine)
- Real app, 25 checks, 81 s: a wrong key and a server that is off in words, set up, a two-frame film sent, Stop now after one frame,
  Render again, the server ended while it renders and started again, both frames and the video back, Remove, the row gone.
- The key typed by hand into the field in the real app: stars only, and Blender's own Info log does not hold it. The test also looks for
  it in the panel's texts and the queue's log. It lies in plain text in the user's settings folder (0878a, `docs/COMPANY-USE.md`).
- PC check line in the real Blender: a picture went to a server and came back in 7.5 s (whole line 15 s).
- Runs: 3 `[full run]`s. The first two were red through my own misses, which local runs could have shown: the app's copy of
  `COMPANY-USE.md` not renewed, the count of buttons allowed in the Client view, and the function list naming a button that is locked there. The third
  was green after one "re-run failed jobs": one piece had hung fetching the code, the other is the first open point below.

**The owner's first try, once the server stands** (part c; whoever sets it up has the address and the key)
1. Update the app. Open **Fresing > Settings > General** and go down to **Render server**.
2. Type the **Address**, paste the **Key**, click **Save and test the connection**. You should see the number of graphics cards, the free space
   and "It has your version of the app".
3. Open a small project. In **6 Animation** pick a short film, then in **7 Render queue** click **Animation '…'**.
4. Click **Render on: The server**. A line says how many MB go there.
5. Click **Start queue**. You should see the MB being sent, then the frames per card. The frames appear in the usual folder one by one.
6. Click **Stop now**, then **Render again** on the job's row. It should go on, not start at the first frame.
7. Close the app for a few minutes and open it again. The frames made meanwhile should come in.
8. Compare a frame with the same one rendered with **Render on: This PC**.

**What only the owner's PC and a real server can show:** all of the above between Windows and Linux, two real graphics cards, the time
to send a big project.

**Open points**
- **For the lead, not from this task:** `test_chips.py::test_queue_render_shows_chips` goes over its 300 s limit when it shares a machine with
  `test_tour_go_2.py` (red in two of these runs; also in 0906a and 0807e). `test_tour_go_2.py`'s real time wants recording.
- "Frames per card" is read from the end of the server's log, which the app asks for every 10 s. On a long film opened again later the
  beginning is missing; the line then says "Of N frames seen – …".
- Expected times before the start are this PC's, so on the server the queue says "shown once the server has made a few frames"; with several
  jobs "when the server is at its last job".
- Removing the server on this PC is refused while it renders there.
- The section in Settings stands for everybody, also without a server.
