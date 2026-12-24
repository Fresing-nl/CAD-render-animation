# 0789 – Study: a render server – send renders from the work PC, also from another place

**Who:** worker · **Model:** Opus · effort High (jobs and projects leave the PC) · **Status:** done – findings (22 Dec 2026; prototype on claude/friendly-euler-1lknrc, never merged)
**Area:** findings only: `tasks/0789-*.md`, `tasks/0789/`; prototype on its own branch only. No app code on `main`, no workflow changed, nothing bought.

**This repository is public:** nothing in it about the owner's home, network or customers. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The user presses Render on his work PC and keeps working; a server renders on its graphics cards and the frames come back by themselves. The same from another place.

## Background (read in the code)

- The queue (`blender/queue.py`) already makes a self-contained folder per run: a copy of the project, `queue.json`, a separate background Blender, `status.json`, a `stop` file. A server could take that folder.
- Today everything stays on one PC. Which outside files a project needs (textures, assets pack, linked files) must be found and sent along.
- Blender's own free render manager Flamenco expects a shared folder with the same path on every machine.
- Memory counts per graphics card: two 24 GB cards do not make 48 GB for one picture. Several cards help most when each renders its own frame.

## Do

1. **Own route against Flamenco:** our queue folder sent to a small receiver on the server, or Flamenco underneath. Compare set-up for the user, use from another place, stop / restart, progress in the app, one lost machine, licence.
2. **Prototype:** "Render on: this PC / the server" in the queue; two Blenders on one machine stand in for two cards, one frame each; frames return while it renders; stop, resume, server switched off half-way.
3. **Same picture:** server and work PC give the same frame (Blender and app version, colour, denoiser, seed). What if versions differ?
4. **Tests and renders on one server:** renders own the graphics cards and always go first; tests use the processor; memory limits so a big render never ends in a crash because of tests.
5. **From another place:** a private network (Tailscale first), no port open to the internet; which plan and rules fit a company with private models; what a 5 GB project costs in upload time; sending only what changed.
6. **Private models:** where they are stored on the server, who can read them, when they are deleted, encryption of the disk. Test jobs must never be able to read them: separate users or containers, and say whether one machine is good enough for that.
7. **The hardware:** one card first with room for three. Power supply, slots, cooling, noise, electricity per hour. RTX 3090 against today's cards per euro and per GB, prices dated. Compare with renting graphics cards by the hour for the few big renders.

## Report

In short · the route recommended · the machine in three steps (start, second card, third card) with rough prices · proposed build tasks · at most 5 choices for the owner.

## Done when

- [x] prototype renders a short animation of a public test model on "the server" and brings the frames back, also after a stop
- [x] private models and test jobs shown to be separated, or a plain "not on one machine"
- [x] hardware page with dated prices
- [x] report below, this row "done – findings", pushed to `main` `[skip ci]`

## Lead's addition (22 Dec) – budget, prices in the Netherlands, free time for the workers

- **Point 7 becomes:** three complete part lists at about €3,500, €5,500 and €8,000, **in euro without VAT, from sellers that deliver in the Netherlands**, used and new, each price dated and linked. DDR4 generation (AMD EPYC 7002 / 7003, a board with two processor places). For each list the price of every later step: memory, 2nd and 3rd card, 2nd processor.
- **All at once or in steps?** Work out whether two processors and more memory bought together are cheaper than one now and one later (sets, quantity discount, **a complete refurbished two-processor server** against loose parts, and what a used part may cost in a year). Say from which point the bigger first purchase wins.
- Name what is dead until the second processor is in (part of the slots, half the memory places), what processors locked to one brand of server mean (Dell, Lenovo, HPE), whether an RTX 3090 with its own fans fits and stays cool, and noise and power supply for the full set-up. Fill enough memory places: the processor reads eight at once.
- **Prices the lead saw on 22 Dec (without VAT unless said):** EPYC 7763 (64 cores) refurbished €1,519 (renewtech.nl), used from China ~€1,120 – 1,150 (ebay.nl) · 64 GB DDR4-3200 used €539.95, 32 GB €329.95 (serverzaak.nl) · RTX 3090 used €1,350 – 1,600 (Marktplaats, private sellers) · board Supermicro H12DSi-N6 $1,103 (eBay, from China; no Dutch price found).
- **New point 8 – the machine in its free time** (owner, 22 Dec: "AI workers could also render on the local test machine to make their tasks even faster, when the machine is free for it"):
  - Compare (a) a render job through GitHub to the machine's own runner, pictures back as the job's result, with (b) sessions that run on the machine itself. GitHub advises own runners only for private repositories.
  - Order: the owner's renders, the merge train's tests, other tests, then workers' renders. A worker's job stops at once when something above it comes and starts again later. Limits per job: minutes, memory, one card.
  - Such jobs only see public test models, never a private one (point 6).
  - Measure: the pictures of three finished tasks made again on a graphics card against the web machine – minutes saved per task.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 21 – 22 Dec 2026 · Opus · High (right: the design and the breaking-off cases needed
it; the price search alone could have been Medium).

### In short

- **It works, tried with the real Blender.** Press Start queue with "Render on: The server", keep working, the frames come
  back one by one into the same folder, with the same lines in the queue panel. Stop, start again, server killed half-way,
  one card's Blender killed, work PC off: every time the film was finished and no finished frame was made twice.
- **The picture is the same:** 16 frames and a still from "the server" equal those of "the PC" in every pixel.
- **Our own route, not Flamenco.** Flamenco wants one shared folder for all computers and has no login.
- **From another place: Tailscale**, Standard plan, $8 a month per user. No port open to the internet.
- **Private models and test jobs: not side by side in one system.** One machine is good enough only when the tests run in a
  **virtual machine** with a disk and a graphics card of their own. That is my judgement; the virtual machine was not tried.
- **The machine:** about €3,460, €5,620 or €7,940 without VAT ([HARDWARE.md](0789/HARDWARE.md), dated prices). A used RTX 3090
  is no longer the good buy: a new RTX 5070 Ti costs a company about the same and is ~1.5 x as fast, a used RTX 3080
  from a dealer costs €378. **First measure how much card memory the heaviest project needs.**
- **Workers' pictures on the machine: small gain.** At most 0.2, 2.5 and 4 minutes for the three tasks measured.

### Not measured – no graphics card here

The "cards" were two Blenders with two processor cores each on one web machine; "the server" was the same machine under
another user. So nothing here says how fast a real card or a real network is, nor whether two **different** cards, or card and
processor, give the same picture (expected: tiny differences in the noise). Windows as the sending PC and the
new row in the real panel were not tried either.

### 1. The route: our own

| | Our own (prototype) | Flamenco 3.9.3 (its own documents, and tried for a minute) |
| --- | --- | --- |
| Set-up on the work PC | address + key once | add-on, a shared network folder as a **drive letter** |
| From another place | sends the files itself, only what is missing | no: "sharing files using Syncthing, Dropbox … : No" |
| Files elsewhere on the PC (sky photo, logo, music) | found and sent | files on another drive or with a full path are not copied |
| One Blender per card | yes | "In short: not really" |
| Our build, milling, labels, video | the app's own queue code runs | runs plain Blender per group of frames; needs a job type of our own |
| Progress | in the queue panel, as today | a web page of its own |
| Stop, start again, one machine lost | keeps every finished frame | gives the task to another worker |
| Login | a key per user | none: another user on the machine read its settings without any key |
| Licence | ours (GPL) | GPL-3.0-or-later: allowed |

Flamenco stays the better choice for a studio with many machines on one network. We have one machine and private models.

### 2. The prototype (branch `claude/friendly-euler-1lknrc`)

`fresing_render/server/`: `receiver.py` on the server (gives each card its own Blender, all cards work on one film, one frame
each), `sender.py` on the PC (takes the place of today's background Blender, so queue, stop and progress stay as they are).
Test crane with a sky photo, logo and music from another folder; small pictures (240 x 136).

| Tried | Result |
| --- | --- |
| Film of 16 frames + a still | 41.8 s on "the server" (2 x 2 cores), 36.1 s on "the PC" (4 cores); first frames back after ~8 s |
| Stop with 4 of 8 frames here, start again | only the other 4 rendered |
| Server killed with 3 here | panel: "The server does not answer since 23:38 – trying again; what is here stays"; goes on by itself when it is back |
| One card's Blender killed | restarted, 8 of 8 frames |
| Work PC off during the render | server finishes alone; the PC fetches the rest when it is on again |
| Stopped on the server, finished on the PC | 9 frames kept, 7 rendered here, all 16 equal to the PC's own film |

20 tests of its own pass (stop, resume, wrong key, damaged file, bad file names, one user cannot see another's); 132 existing
queue tests still pass with the changed queue.

**Known gaps for the real build:** a Blender that hangs (not dies) is not noticed · files are kept twice on the server ·
nothing is deleted by age yet · image sequences are not sent · no words, guide or PC-check line.

### 3. The same picture

Same Blender, same app: largest difference 0. Blender 5.2.0 and 5.2.6 against 5.2.3: also 0 in this simple scene – no promise
for others. **Rule for the build:** the server renders with exactly the PC's Blender and app version, and refuses in words when it
does not have it (the prototype does). Fetching the missing version by itself fits 0790.

### 4. Tests and renders on one server

| Measured (one run each) | Without rules | With rules |
| --- | --- | --- |
| Memory runs out while tests run beside a render | **the render is killed** | the render goes on, tests are killed |
| Render on the processor with 8 busy tests (alone: 3.0 s) | 6.3 s | 3.3 s |

Rules: the tests get a fixed share of the memory and a low weight for the processor; the render never shares its card.

### 5. From another place

- **Tailscale** joins the work PC and the server in a private network; the server listens only there (the prototype
  refuses any public address). The free plan is for non-commercial use, so a company takes **Standard, $8 per user per month**
  ([price page](https://tailscale.com/pricing), read 22 Dec). Rule in it: only the work PC may reach the server, on one port;
  two-step login; the test machine is not in this network.
- **Upload of 5 GB:** 20 Mbit/s 37 min · 50 Mbit/s 15 min · 100 Mbit/s 7.5 min · 1 Gbit/s under a minute.
- **Usually less.** The stress model (11,228 parts, project file 138 MB) went over the line as **19 MB**. Shapes pack ~7 x; photos do not.
- **Only what changed:** after a colour and a new camera 1.0 – 5.4 MB. But after closing and opening the project almost
  everything went again (18 MB): Blender writes the file in another order. On a slow line that is worth solving in the build.

### 6. Private models

- **Where:** one folder on the server, owned by a user that only renders. **Who:** the owner's key reads only his own runs; keys
  are stored scrambled. **When deleted:** a run as soon as everything is back (works); its files after 7 days without use
  (proposal). **Disk:** encrypted whole; after a power cut somebody types the password, or a chip in the board does it – then a
  stolen disk is safe, a stolen machine is not.
- **Tried as the test user:** folder, keys, memory, open files and environment of the render program: all refused; the port without a key:
  refused. One leak: any user can read command lines, and those can hold a project's name.
- **Why that is not enough:** tests run whatever code a branch holds. One fault in Linux or in the graphics driver, which
  both users share, and the wall is gone. GitHub says self-hosted runners
  [should almost never be used for public repositories](https://docs.github.com/en/actions/reference/security/secure-use), and
  this one is public.
- **So:** renders on the machine itself; tests and workers in a virtual machine with its own disk, its own cheap card, a fixed part of the
  memory, no shared folder and no way to the render program. Not acceptable for a client's rules? Then two machines.

### 7. The machine in three steps

| | Price without VAT | Gives |
| --- | --- | --- |
| **Start** – list A | ~€3,460 | 24 cores, 128 GB, one used RTX 3080 (10 GB): ~0.8 x the speed of an RTX 3090 |
| **Second card** (+ second processor and memory: €1,275) | €378 (3080) or ~€1,350 (5070 Ti) | one card for tests, one for private renders |
| **Third card** | the same again | only when each card is at most two slots thick |

Bought at once: B ~€5,620 (64 cores, 256 GB, two 3080s), C ~€7,940 (the same with one 3080 and two 5070 Ti). There is no set discount;
from 64 cores and 256 GB on, two processors at the start are ~€480 cheaper than one big one. Complete refurbished servers cost more and do not
take these cards. Everything else – locked processors, slots, power, noise, renting – is in [HARDWARE.md](0789/HARDWARE.md).

### 8. The machine in its free time

| Picture scripts of finished tasks, web machine | Whole script | Of it rendering – what a card takes over |
| --- | --- | --- |
| 0759, 5 pictures | 33 s | 13 s |
| 0725, 3 pictures | 158 s | 149 s |
| 0621, 6 pictures | 240 s | 231 s |

The card side could not be measured here; the last column is the **most** a card can save per round. Sending the job and waiting eats part of it. Films
gain more. Not worth a build now.

- **(a) A job through GitHub:** only through a small **private** mailbox repository, not this public one. Web sessions cannot download
  a job's files, so the pictures must come back on a branch.
- **(b) Sessions on the machine itself:** exists as
  ["self-hosted environments"](https://code.claude.com/docs/en/self-hosted-environments), a test version on the Team and Enterprise plans. Its
  documents warn that such a session runs any code the model writes.
- Better: (a), later, inside the test machine. Order: owner's renders, merge train, other tests, workers. A worker's film can stop at
  once and loses only the frame it is on (section 2). Limits per job (proposal): 15 minutes, 16 GB of memory, one card. Public test models only.

### Proposed build tasks

| | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| R1 | Sender, receiver and the shared film from the prototype, with the gaps above closed | Opus · High | choice 1 |
| R2 | The server's set-up: starts by itself, right Blender and app version, memory rules, deleting, encryption | Opus · High | R1, 0790 |
| R3 | In the app: the row, Settings page, words, guide, PC-check line, tour stop | Opus · Medium | R1 |
| R4 | From another place: Tailscale steps for the owner, fewer megabytes after reopening | Opus · Medium | R1 |
| R5 | The virtual machine for tests, then workers' renders | Opus · High | 0788, choices 4 and 5 |

### Choices for the owner

**Picked 23 Dec 2026: 1 ★, 2 list B, 4 ★.** 3 (the card) after the measurement on the work PC (0876a). 5: later ★ until he says otherwise. Build: 0878.

1. **Route:** our own ★ · Flamenco.
2. **Start with:** A ~€3,460 · **B ~€5,620 ★** · C ~€7,940 – after 0788 says how many cores the tests really use.
3. **Card for the private renders:** used 3080, 10 GB (as in list B) · new 5070 Ti, 16 GB ★ (B becomes ~€6,590) · used 3090, 24 GB (B becomes ~€6,690) – after the measurement on
   the work PC (HARDWARE.md, "Measure before buying").
4. **Tests on the same machine:** in a virtual machine with its own card ★ · a separate machine · no tests on it.
5. **Workers' renders on it:** later ★ · from the start.

**What changed:** only this file, `tasks/0789/HARDWARE.md` and the task's row. The prototype and the measuring scripts are on the branch
(`fresing_render/server/`, `tasks/0789/`, `tests/test_server_0789.py`). Not merged, no `[full run]`, nothing bought. The owner
allowed eleven shop and price sites for this environment on 22 Dec; they can be taken off again.

**Tested and measured:** 4-core web machine (Xeon 2.1 GHz, 15 GB, no graphics card), Blender 5.2.3, app 0.2.614; public test crane and
the stress model.

**Skipped:** an independent subagent to break the prototype (the brief does not ask for one; R1 needs it) · a whole film through Flamenco ·
Blender 5.3 · the board's slot diagram · the virtual machine.
