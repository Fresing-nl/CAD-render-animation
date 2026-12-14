# 0680 – Study: operator simulators – the operator's controls into a simulated PLC, the machine reacting in real time, and what training needs (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** the session's branch
**Started by:** lead, 14 Dec 2026 (owner 14 Dec 09:28: "use all the data from Fresing render, and PLC connection and
make a standardized way to export that into a game engine to make machine operator simulators"; box 10:4x: two
studies – **0679** (the export and a player) and this one) · **Model:** Opus · effort High · **Place:** Claude Code on
the web
**Area:** findings only. Pushes to `main` touch only `tasks/0680-study-operator-loop.md`, `tasks/0680/`,
`tasks/0680_page/` and this task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only
(`tasks/0680/proto/`). No version, no claim, no app code on `main`.
**Not:** building anything into the app; copying code from any project; naming or contacting any company (the owner's
employer, the automation firm – "a company" only); any real customer model; the Fresing 400. Other makers' product
names only in this report's research notes, never in the app, guide, site or pictures. **Never a connection to a real
PLC** – test servers on the web machine only.
**Running beside it:** **0679** (its twin – read its `tasks/0679/FORMAT-NOTES.md` on `main` when it appears, and its
branch for the player), findings studies 0669, 0670, 0676; app code 0579d, 0584c, 0585f, 0621f – no shared files.

## Goal

The owner gets a plain picture of what turns an exported machine (0679) into an **operator simulator**: how the
operator's buttons and joystick reach a (simulated) Siemens PLC and the PLC's outputs move the machine, what the
machine must do by itself in real time (a hanging load that swings, a winch paying out, the vessel on the sea), what
kinds of training exist and what each demands (up to certified training), where a Fresing simulator should stop, and
what it costs in worker tasks – plus a pick page. A prototype closes the loop on the test gantry: an on-screen panel →
a simulated PLC → the model, with the latency measured, and one swinging load.

## Who would use it (owner, 10 – 14 Dec; names stay with the owner)

- **An automation company** (Siemens partner) that writes the PLC software for custom machines; the CAD comes from its
  customers. A simulator = its real PLC program running in **S7-PLCSIM Advanced**, operated on a PC before the machine
  exists (study 0589's notes: PLCSIM Advanced talks OPC UA in TCP/IP mode, has its own Runtime API, Windows only).
- **Machine builders** in the owner's field (offshore cranes, winches, tensioners, carousels; CNC cells – study 0594)
  whose customers' operators must learn a new machine; **training centres**.
- Not known yet: what they would pay, which PLC types, whether they own PLCSIM Advanced. Work without these answers
  and say per proposal which answer changes it.

## Background – what exists (read only what you need)

- **Study 0589** (report + `tasks/0589/proto/` on `main`): the mapping table, the OPC UA test
  server + client in `tasks/0589/proto/` (60 updates a second, 12 ms behind), the ways into a Siemens PLC with their
  licences (OPC UA ★, PUT/GET without a password, PLCSIM Advanced's API), and **its pick 5 ★: Fresing Render itself
  is read-only to a PLC – never signals back**. Keep that: any writing to a PLC lives **only in the separate simulator
  program**, never in the render app.
- **Study 0594** (automated cell): a cell clock of signals, hand-offs, one object per workpiece – the "no PLC" logic a
  sales demo could run on. **0573's** `Sequence` / `Event` (`core/lead_motions.py`). **0592** product flow.
- Today's motion models: the lifting work (hook, slings, multi-crane – `core/lifting*.py`, 0609 – 0615), cables and the
  lay line (the Cable-lay lane, 0532a – b), drums (0489), the sea (0402 – 0405: FFT tiles, vessel response). They are
  made for "looks right" animation, not for real time – find out what of them could run at 60 Hz.
- Outside facts the lead found (14 Dec, search extracts – **check each at its source, quote the date**): DNV's
  maritime simulator standard **DNV-ST-0033** (revised 2025: classes, VR / mixed-reality terms); STCW requires an
  approved simulator when it is used for mandatory training or to show competence.

## Do

1. **Kinds of training and what each demands** (a table; sources with dates): familiarisation (learn the panel and the
   order of steps), procedure training (a whole job, faults to handle), assessment / certified training (DNV-ST-0033
   classes and what they ask of the simulated functions, the instructor station, logging; STCW approval). Where a
   Fresing simulator fits and where it must stop – in plain words. **Not legal advice.**
2. **The loop** – each step with its options and its latency budget: the operator's controls (an on-screen HMI, a
   gamepad / joystick, a USB button box, a touch screen; the machine's real HMI if the PLC company has one – e.g. a
   web-based HMI in a browser beside the 3D view: check what exists at the source) → **PLC inputs** (OPC UA writes into
   PLCSIM Advanced, PLCSIM Advanced's Runtime API, a PLC on a test bench) → the PLC program → **PLC outputs** → the
   model's joints (0589's mapping) → **sensors back** (limit switches, light barriers, encoders as values the model
   computes) → PLC inputs. Which half the player does, which the PLC.
3. **Safety, in plain words and in the design:** the simulator program writes only to PLCSIM Advanced or a test-bench
   PLC, **never to a PLC connected to a real machine**. Propose how the program makes sure (an allow-list of endpoints,
   PLCSIM's virtual adapter, a "simulation" tag the PLC program must set, a plain warning, nothing that writes by
   default) and what it says to the user. Fresing Render stays read-only (0589 pick 5).
4. **Without a PLC:** a small logic layer in the player (states and steps from the lead motions, 0573's events, 0594's
   cell clock) so a demo runs on a laptop with no Siemens software. What the PLC company would rather have (their real
   program) vs a sales team (a demo).
5. **Real time:** what the operator must feel – a hanging load swinging (a pendulum on the hook, two cranes), a winch
   paying out and the rope's tension, a cable through a tensioner, the vessel moving on the sea, collisions. For each:
   the engine's own physics (Jolt, PhysX, Chaos – via 0679's table) or a small own model; what is credible for
   familiarisation; the cost per frame. Measure in the prototype at 60 Hz.
6. **The market** (research notes only; sources with dates): existing machine / offshore-crane operator simulators and
   virtual-commissioning tools – what they do, their price class, how long a new machine takes them; where "the
   customer's own CAD → a familiarisation simulator in days" fits beside them.
7. **The prototype** (branch only, `tasks/0680/proto/`): an OPC UA test server with **writable inputs** that runs a
   tiny "PLC program" (Python, `asyncua` as 0589; Start / Stop / Jog ± / E-stop → axis outputs, a limit switch back),
   an on-screen panel (in 0679's Godot player if its branch has one when you get there – else a Python / web stand-in,
   and say so), the gantry following; one hanging load on the test crane (`tools/make_test_crane.py`)
   swinging when the trolley stops. Measure: button → PLC input → output → joint, median and 95 %; the swing's cost
   per frame.
8. **The pick page** `tasks/0680_page/index.html` (radios with ★, an explanation per choice, the prototype's pictures,
   a Copy bar with `0680 pick: 1 … · 2 … ·`). Choices at least: the first kind of simulator, the PLC side (PLCSIM
   Advanced by OPC UA / own logic only / both), the operator's controls first, the physics level, where it lives (a
   separate program ★ vs inside the app), certified training (later / never).

## Done when

- [ ] The training table, the loop with its latency budget, the safety design, the market notes – sources and dates
- [ ] The prototype: panel → simulated PLC → model with latency numbers; a swinging load with its cost per frame
      (pictures), or the reason it could not run and what ran instead
- [ ] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (files or new programs, model ·
      effort, size, after what – including which of 0679's), For the lead; the pick page on `main`; the TASKS.md row
      "done – findings"

## Not in this task

Any app code; the export format itself (0679); connecting to any real PLC or company network; contacting any company or
vendor; Fresing's licence or prices.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

### In short

### Choices for the owner

### Proposed tasks

### For the lead
