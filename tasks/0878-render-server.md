# 0878 – Render on the server (0878a – e)

**From:** study 0789, build tasks R1 – R5. **The owner picked on 23 Dec 2026:** our own way of sending renders · tests in a separate virtual machine with its own card. The card for his renders is settled after a measurement on his PC (0876a, point 7). Workers' renders: later.
**This repository is public:** nothing about the owner's home, network or customers, no address, no key.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (R1) | Send, receive, the film shared over the cards | Opus · High | 0837b and 0852g (same file `blender/queue.py`) |
| **b** (R3) | In the app: "Render on: this PC · the server", Settings, words, guide | Opus · Medium | a; brief later |
| c (R2) | The server's set-up: starts by itself, right versions, memory rules, deleting, encrypted disk | Opus · High | a, the machine; brief later |
| d (R4) | From another place: Tailscale steps, fewer megabytes after reopening | Opus · Medium | a; brief later |
| e (R5) | The virtual machine for tests, then workers' renders | Opus · High | c; brief later |

---

# 0878a – Send, receive, share

**Who:** worker · **Model:** Opus · effort High (projects leave the PC) · **Status:** open – can start: **starts from 0852g's finished branch** (green, waiting for the merge train): if `main` does not have 0852g yet, merge `claude/intelligent-johnson-esfys5` into yours first; queue only when 0852g is on `main` · **Branch:** the session's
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
