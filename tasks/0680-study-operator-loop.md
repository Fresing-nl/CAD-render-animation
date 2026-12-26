# 0680 – Study: operator simulators – the operator's controls into a simulated PLC, the machine reacting in real time, and what training needs (findings only)

**Who:** worker · **Status:** done – findings (14 Dec 2026) · **Branch:** `claude/zen-darwin-0qwlqr` (prototype)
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

- [x] The training table, the loop with its latency budget, the safety design, the market notes – sources and dates
- [x] The prototype: panel → simulated PLC → model with latency numbers; a swinging load with its cost per frame
      (pictures), or the reason it could not run and what ran instead
- [x] Report below: In short, Choices for the owner (★ per choice), Proposed tasks (files or new programs, model ·
      effort, size, after what – including which of 0679's), For the lead; the pick page on `main`; the TASKS.md row
      "done – findings"

## Not in this task

Any app code; the export format itself (0679); connecting to any real PLC or company network; contacting any company or
vendor; Fresing's licence or prices.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, 14 Dec 2026, Claude Code on the web (4 cores, Intel Xeon 2.1 GHz, no graphics card, no
screen). Findings only: on `main` only this file, `tasks/0680/` (notes, numbers, pictures) and `tasks/0680_page/`; the
prototype is on the branch `claude/zen-darwin-0qwlqr` in `tasks/0680/proto/` and never runs in the app.
**Measured** = on that machine, on the invented test gantry and test crane; **[page]** = a source page read;
**[snippet]** = a search engine's extract only (this session's proxy refused dnv.com, imo.org, opito.com, every
siemens.com host, docs.godotengine.org and most vendors – the hosts are listed in the notes); "expected" = not measured.
No company, customer or real model is named or used; machine builders in the notes are "crane maker A, B …".
**Not legal advice.** The notes: `tasks/0680/research_training.md`, `research_loop_tech.md`, `research_market.md`.

### In short

- **What turns 0679's export into an operator simulator:** a separate program (★ not the app) that runs a loop 60
  times a second – the operator's controls → the PLC's **inputs** → the PLC program → its **outputs** (speeds, brakes,
  lamps) → **drive models** that move the joints → **sensors** worked out from the model (encoders, limit switches)
  → back to the PLC's inputs. The PLC is either the company's **real program in PLCSIM Advanced** (by OPC UA) or a
  small **own logic** inside the simulator (a laptop demo, no Siemens software). Both ran in the prototype.
- **The loop works and is fast enough** (measured, test gantry, OPC UA test server with a 10 ms scan, 98 clicks of a
  scripted operator): click → the PLC has it **6 ms** (median; 95 % 11 ms) → its answer back **14 ms** (19) → the
  joints set in the next frame **22 ms** (32) → the panel's lamp shows the answer **15 ms** (20). Own logic: joints
  set at **15 ms** (24). The simulator's whole frame costs **0.8 ms** of 16.7 (one core: 28 %). Expected on a PC
  with a screen: + 1–2 frames to the picture, so **~50–70 ms from click to picture** – within the ~100 ms a person
  takes as "at once" (a human-factors rule of thumb, not measured here). The open risk is PLCSIM Advanced itself: its
  default cycle is 100 ms and an S7-1500's OPC UA publishing interval may not go down to 10 ms **[snippet]** – the
  company's set-up decides the real number.
- **Sensors back:** a limit switch the model hit reached the PLC and came back as speed 0 in **11 ms**; at 400 mm/s the
  loop's own share of the overrun is **≤ 11 mm** (the rest of the 55 mm was the modelled brake). A switch is seen once
  a frame (6.7 mm of travel at 400 mm/s): short cams and light barriers need a check between frames.
- **Safety, built and tested:** the simulator writes **only to a simulated PLC** – four locks (an allow-list of
  addresses, loopback only out of the box; the server's own name; a "simulation" flag the PLC program sets; nothing
  writes until the user ticks it, then a red bar). Against a server that looked like a machine's PLC the panel stayed
  **read only: 6 clicks, 0 writes**, with a plain message. The PLC program reads the simulator's signals from its own
  data block only while it runs simulated – PLCSIM overwrites written inputs every cycle anyway **[snippet]**, so this
  is the usual way. **Fresing Render stays read-only (0589 pick 5).**
- **Real time:** a load swinging on the hook is a **small own model** (a rope as one distance constraint, 8 steps a
  frame): **4 µs** a frame alone, **16 µs** in the running simulator; its period within 0.3 % of theory; the rope's
  pull m(g ± a) exact while the winch speeds up and stops. An E-stop during trolley travel swung a 1.5 t crate **15.8°**
  (pictures). Godot 4.5's own **Jolt** physics swung a crate on a pin joint just as right (period 2.517 s vs 2.515 s)
  for ~nothing, and 1,000 loose boxes in 4 ms (95 %) – but a **rope built from linked bodies tore or stretched** under a
  heavy load (30 links: tore at every mass tried; 10 links of 150 kg: 11 % longer). So: own small models for rope,
  winch, drives and the vessel; the engine's physics for touching and loose things. Of the app's own models, the sea
  (0.3 ms for 64 hull points), the vessel's heave / roll / pitch (0.14 ms), a hanging cable (0.26 ms) and a wire over
  sheaves (0.49 ms) fit a 60 Hz frame as they are; a hose (3.7 ms each) does not.
- **Training:** the product fits **familiarisation** and the lower end of **procedure training** – nothing regulates
  those. It must **stop before anything that counts for a certificate or replaces hours or an assessment** (STCW
  I/12, DNV-ST-0033 classes, Norway's G5 simulator module, OPITO, API 2D-2): those need an approved simulator with an
  instructor station that controls, monitors and records, faults, replay and scoring **[snippet]**. Honest label:
  "familiarisation aid – not an approved simulator".
- **Market:** two camps – certified, physics-deep crane simulators with motion platforms, quote-based and built over
  months (one known delivery: ~16 months), and virtual-commissioning tools for engineers (NX MCD + PLCSIM Advanced,
  Visual Components Premium, realvirtual.io on Unity). Nobody seen offers "the customer's own CAD, photo-real, the real
  PLC program, in days, for operators" (an inference from search extracts, not proof).
- **Cost:** 6 worker tasks after 0679's player (machine-file additions S, loop + guard L, own logic + panel M,
  real-time models M, a PLCSIM Advanced check on a Windows PC S, packaging M) ≈ 4–5 weeks of worker time; the
  instructor station (faults, freeze, replay) L later. Recommended start: own logic + an on-screen panel on the 0679
  player (no company answers needed), PLCSIM Advanced by OPC UA as soon as the company answers.

### 1 · Kinds of training and what each demands

| | **Familiarisation** – learn the panel, the machine's reach and limits, the order of steps | **Procedure training** – a whole job, with faults and weather | **Assessment / certified training** – counts for a certificate or replaces hours |
|---|---|---|---|
| Who sets the bar | the employer (EU 2009/104 art. 8 / 9: "adequate" information and training) **[snippet]** | the employer; guidance such as IMCA C 014 (simulators for familiarisation, drills, competence) **[snippet]** | a regulator or scheme: the flag state (STCW I/12), Norway's G5 (simulator module P-4.1: 40 h count as 75 h of crane work), OPITO, API RP 2D-2; DNV-ST-0033 certificate as evidence **[snippet]** |
| Motion / physics | the right parts, ranges, order | loads, limits and responses behave right | stated "physical realism … including limitations and possible errors" (STCW A-I/12); a class per function area (DNV) |
| Controls | on screen is fine | a matching layout helps | usually the real or replica console |
| Instructor station | none | start / stop / scenario | **required:** "control, monitor and record" (STCW); instructor + assessor facilities, full replay also slow / fast, scoring (DNV-ST-0033, 2019 text) |
| Faults | optional | the core | required in practice ("possible errors"; API 2D-2 draft: crane and rigging malfunctions) |
| Approval | none | none | the administration or scheme; DNV: a Statement of Compliance (maker) or a product certificate per function area and class (training centre) |

DNV-ST-0033 was revised in August 2025 (class definitions refined, terms for VR / synthetic environments / mixed
reality added); classes A full mission, B multi-task, C limited task, S special, D (2021) cloud **[snippet]**. Its
function areas found: bridge, engine, radio, cargo, DP, safety, VTS – **an offshore crane area was not found**. IMCA's
new approval scheme covers ROV simulators only (Aug 2025) **[snippet]**. No standard was found for CNC, winch,
tensioner or cable-lay operator simulators: those are company or vendor familiarisation.
**Where a Fresing simulator stops:** familiarisation ★, simple procedures with a few faults later; never "approved",
never a certificate's hours – unless a training centre takes it through approval as its own product (report choice 6).

### 2 · The loop and its latency budget

```
 operator ──► controls ──► PLC inputs ──► PLC program ──► PLC outputs ──► drive models ──► joints / load ──► picture
   (panel, gamepad,      (OPC UA write to   (PLCSIM Adv. or   (speeds, brakes,    (lag, brake,     (0679 player)
    button box, HMI)      the sim data block)  own logic)        lamps)              end stops)
                              ▲                                                          │
                              └──────────── sensors: encoders, limit switches ◄──────────┘
```

**Which half does what:** the PLC decides (speeds, interlocks, sequence, lamps) – as on the real machine; the player
does the machine (drives, mechanics, the load, sensors, the picture). The PLC never gets a position it did not get
from a sensor, so the company's program runs unchanged – the virtual-commissioning split.

| Step | Options | Measured here (median / 95 %) | Budget / note |
|---|---|---|---|
| Controls | on-screen panel (★ first), gamepad / joystick (USB HID game controller: the engine reads it; polling 1–8 ms **[snippet]**), USB button box (HID too), touch screen; **the machine's real HMI**: WinCC Unified serves its screens to a browser and can run against PLCSIM Advanced **[snippet]** – beside the 3D view, if its pages may sit in a frame (not confirmed) | page → simulator 0.4 / 1.0 ms (local web socket) | ≤ 10 ms; an in-engine panel: 0 |
| PLC inputs | ★ OPC UA write into a data block (`"DB_SimIn".*`) – one request for all signals of a click; PLCSIM Advanced's Runtime API (C++ / .NET, Windows; writes the I/O areas, sync points) – faster, Siemens-only, needs a native coupling **[snippet]**; a test-bench PLC by OPC UA | the write call 0.8 / 1.7 ms | the scan picks it up at the next cycle |
| PLC program | the company's in PLCSIM Advanced (cycle set by them; default minimum 100 ms, settable **[snippet]**); own logic in the simulator | click → the PLC's scan has it 6.2 / 10.8 ms (10 ms scan); own logic 4.7 / 9.7 | ≤ one scan |
| PLC outputs | OPC UA subscription (changes only) | click → answer back 13.9 / 18.7 ms (publishing 10 ms) | the publishing interval: an S7-1500's minimum depends on the CPU – one guide says start at 250 ms **[snippet]**: **the biggest unknown** |
| Model | drive models → joints (0679's motion nodes) | click → joints set 22.5 / 32.2 ms; own logic 15.2 / 24.1 | ≤ 1 frame (16.7 ms) |
| Picture | the engine draws and the screen shows it | not measurable here (no screen) | expected 1–2 frames: ~50–70 ms click → picture in all |
| Sensors back | encoders every frame, switches on change, one write | switch → the PLC's speed 0 back 11.1 ms (own 6.7) | a switch is seen once a frame: check between frames for short cams / fast parts |

The panel's own lamp (the PLC's answer shown on the HMI) came back at 14.8 / 19.5 ms (own logic 5.3 / 11.0). The
OPC UA test server's scan took 0.16 ms. Frame pacing held: frames 16.7 ms apart (95 %: 17.2; worst 28).

### 3 · Safety – the simulator writes only to a simulated PLC

**In plain words:** the simulator may press buttons only on a PLC that is a simulation on this PC. Fresing Render
itself never writes to a PLC (0589 pick 5). In the simulator four locks must all be open before the first write; any
one shut = it only reads and says why (built in `proto/safety.py`, tested):

1. **The address** is on the user's own list of simulated PLCs – out of the box only this PC (127.0.0.1). PLCSIM
   Advanced's TCP/IP mode "Local" keeps the simulated CPU off the real network; only its Virtual Switch bound to a
   network card exposes it **[snippet]** – the guide tells the user to keep it local. An address is added one by one,
   never a range.
2. **The server's own name** (its OPC UA application URI) is the one the user approved for that address.
3. **The PLC program says it is simulated:** `"DB_Sim"."Simulation"` = TRUE, read at connect and watched; FALSE or
   missing stops every write at once. The company's program sets it only when it runs on a simulated CPU (e.g. when it
   finds none of its real I/O stations – their choice; to ask), and reads the simulator's signals from
   `"DB_SimIn"` only then. On a real machine the same program reads its real inputs and ignores the data block – so
   even a write that got through would change nothing.
4. **Nothing writes by default:** the user ticks "This is a simulated PLC"; while it writes, a red bar says
   **WRITING TO A SIMULATED PLC**.

What the user sees when a lock is shut (the prototype's words): "Read only: the PLC at 127.0.0.1 calls itself
'urn:machine:plc:line3', which is not the simulated PLC you approved. Check that this is PLCSIM Advanced, not a
machine." **Tested:** a test server that looked like a machine's PLC (another name, no simulation flag): 6 clicks,
**0 writes**, the panel read-only with that line (picture). Safety programs (F-CPUs) are not simulated (one forum
opinion says PLCSIM Advanced does not support them **[snippet]**). No tool seen has a guard like this – Siemens only
advises network segmentation **[snippet]**.

### 4 · Without a PLC – own logic

The prototype's `plc_logic.Program` (Start / Stop / Reset, E-stop, jog ± and a joystick per axis, ramps, soft
limits, limit switches, lamps, a message) runs **unchanged** in the test server (as "the PLC") and inside the simulator
(`--logic own`): the same click → joints in 15 ms instead of 22. For the player this becomes a small, **described**
logic in the machine file, not code: states (Ready / Running / Fault), interlocks (E-stop, limits, "both directions"),
per control the function it drives (a held button runs a lead motion's % at its speed; a joystick by deflection), and
for a cell 0573's events / 0594's cell clock as the sequence. **Who wants what:** the PLC company wants its real
program (that is their product and their test); a sales team or a training demo wants a laptop with no Siemens
licence – the own logic. Both use the same panel, the same sensors and the same machine file.

### 5 · Real time – what the operator must feel

| Item | How | Credible for familiarisation | Cost per frame (measured) |
|---|---|---|---|
| A load swinging on the hook | own model: a point mass on a rope = one distance constraint, 8 steps a frame, slack allowed (`proto/swing.py`) | yes – period 4.500 s vs theory 4.486 s (5 m rope); swings on after a stop, more after an E-stop (15.8°, 1.5 t, test crane) | 4 µs alone (32 steps: 15 µs); 16 µs median in the running simulator |
| … in the engine | Godot 4.5 + Jolt: a rigid crate on a pin joint under a moving trolley | yes – period 2.517 s vs 2.515 s for that crate as a physical pendulum | ~0 above the engine's own 0.29 ms tick |
| A rope of linked bodies | Jolt / Godot physics: capsules pinned in a chain, 1.5 t at the end | **no** – 30 links tore (load fell away) at 2, 150 and 500 kg a link; 10 × 50 kg stretched 36 %, 10 × 150 kg 11 % | 0.2–0.4 ms |
| Winch paying out, the rope's pull | own model: the rope's length moves through the frame | yes – pull 13.81 / 15.61 kN while it speeds up / stops at 0.6 m/s² (exact: 13.815 / 15.615) | in the 16 µs |
| Two cranes, one beam | a rigid body on two distance constraints (own) or two pin joints (engine) | expected yes; not built | expected < 0.1 ms |
| Rope stretch, snatch loads, slack-rope faults | an elastic rope model | needed for procedure training, not for familiarisation | not built |
| Cable through a tensioner / over sheaves | the app's `core/paths.solve` (tight string) | yes | 0.49 / 0.89 ms (3 sheaves) |
| Cable from the vessel to the seabed | the app's `core/catenary.hang` | yes | 0.26 / 0.33 ms |
| The vessel on the sea | the app's `core/vessel_motion` rows: heave / roll / pitch at one moment | yes | 0.14 / 0.23 ms |
| The sea's height (floating things) | the app's `core/sea.Drawn.height` | yes | 1 point 0.16 ms; 64 hull points 0.30 ms (the drawn surface: the engine's own, 0679) |
| A hose between moving ends | the app's `core/flex.solve_hose` | yes, but | **3.7 / 5.0 ms each** – too slow for many; bake or simplify |
| Collisions (a crate touching the deck) | the engine's colliders (convex hulls) | yes | Jolt: 1,000 loose boxes 0.28 ms median, 4.0 ms 95 %; Godot's own physics 14.5 ms |

(Timed one moment at a time in CPython, `tasks/0680/measure_cores.json`; Godot 4.5.1 headless, every tick's wall
time, `tasks/0680/godot_physics.jsonl`. The app's clash check is offline – not for real time.)
**The physics level:** ★ small own models for what the machine itself does (drives with lag and brakes, rope +
winch + load, the vessel) – they are exact, cheap and the same in every engine – and the engine's physics only for
things that touch or lie loose.

### 6 · The market (research notes; all **[snippet]**)

| Camp | Who | What | Price / time |
|---|---|---|---|
| Certified operator simulators (offshore cranes, winches, decks) | Kongsberg K-Sim Offshore (DNV-ST-0033; crane class not stated), OSC (Ålesund), CM Labs Vortex (custom and OEM: a crane maker's own controls), Mevea (crane twins, 3-DOF motion seat), crane makers' own simulators (with Tenstar) and VR trainers | domes, real chairs, instructor stations, physics per machine | no price public anywhere; one known delivery ~16 months from contract |
| Virtual commissioning (the PLC program tested on a model) | Siemens NX MCD + SIMIT + PLCSIM Advanced; Process Simulate; Visual Components (S7 link only in Premium); Rockwell Emulate3D (Rockwell PLCs only); realvirtual.io on Unity (PLCSIM Advanced, OPC UA; free starter, Unity Industry from $4,950 a seat a year); Factory I/O ($129–329, education) | for engineers, not operators | PLCSIM Advanced: €2,500 an instance in a 2016 slide; a V6.0 article marked phase-out since 1 Jan 2025 |
| Game-engine service firms | CAD → Unity / Unreal trainers | quote on request | none published |

**Where "the customer's CAD → a familiarisation simulator in days" fits:** between the two camps – the real machine
(its own CAD, photo-real looks, its functions from the app) and the real PLC program, for the operators who will run a
new one-off machine, before it exists, without a dome or a certificate. Closest: CM Labs (custom, controls), Mevea,
realvirtual.io (same PLCSIM link, for engineers). What it would not have: a motion platform, certification, validated
deep physics, an instructor station, a reference list.

### 7 · The prototype (branch only, `tasks/0680/proto/`)

| File | What |
|---|---|
| `plc_logic.py` | the tiny "PLC program": inputs (buttons, E-stop NC contact, joystick, encoders, limit switches, a probe number) → outputs (speeds, brakes, lamps, message) |
| `plc_server.py` | an OPC UA test server (asyncua, 127.0.0.1 only) holding it with Siemens-style tags: `"DB_SimIn".*` writable, `"DB_SimOut".*`, `"DB_Sim"."Simulation"`; `--real` plays a machine's PLC |
| `sim_bpy.py` + `panel.html` | the simulator: Blender as a module holds the model (**a stand-in for 0679's Godot player – 0679 had no player branch yet**); a web page is the operator's panel (Start / Stop / Reset, E-stop, jog ± and a joystick slider per axis, lamps, positions, the "simulated PLC" tick; the Gamepad API is read too but no device was there to try) |
| `safety.py` | the four locks |
| `swing.py` | the hanging load |
| `drive_panel.py` | the "operator": headless Chromium clicks the panel (gantry: 30 jogs, a run into the switch, the E-stop; crane: trolley, hoist, boom, the joystick, an E-stop during travel) |
| `measure_cores.py`, `godot_physics/` | the 60 Hz cost of the app's models; the engine's physics (Godot 4.5.1, Jolt and Godot Physics) |
| `run_all.sh`, `summarize.py`, `plots.py` | the runs, `tasks/0680/summary.json`, the charts |

Runs: gantry with the test PLC (75 s, 98 clicks), gantry with own logic (75 s, 98 clicks), crane with the test PLC
(62 s, 18 clicks, pictures), guard against a "real" PLC (30 s). Pictures: `tasks/0680/img/latency.png`,
`crane_swing.png` (trolley speed, rope angle, pull), `crane_swing_pictures.jpg` (Cycles, 12 samples: before the
E-stop, stopped, the first swing out, the swing back), `panel_gantry_plc.png` (at the limit switch, writing),
`panel_guard_real.png` (read only), `panel_crane_plc.png`.

### 0679's machine file – what the simulator needs added (only additions, so a 0.1 reader still works)

`signals.map[]` entries with `access: "write"` (buttons, joystick axes, encoders, switches → their tags);
`drives[]` per joint (`max_speed`, `max_accel` – 0679 left them open –, `lag`, brake time); `sensors[]` (limit
switches and light barriers as a joint value or a box on a part, encoders with scale / offset); `controls[]` (panel
buttons and joystick axes: what each is called, its tag or its own-logic function); `logic` (own logic: states,
interlocks, function per control, sequence = 0573's events / 0594's cell clock); `loads[]` (hook point, rope from a
drum, mass). The safety list never goes in the file – it lives on the user's PC.

### Choices for the owner

(The pick page `tasks/0680_page/index.html` has each with its explanation and the pictures; the Copy bar gives
`0680 pick: 1 … · 2 … ·`.)

1. **The first kind of simulator:** ★ **familiarisation on a PC** (the machine, its panel, its functions, its PLC; on a
   screen) · procedure trainer with faults and an instructor · a certified simulator.
2. **The PLC side:** ★ **both – own logic first, PLCSIM Advanced by OPC UA next** · PLCSIM Advanced only · own logic
   only.
3. **The operator's controls first:** ★ **on-screen panel + a gamepad / joystick** · the machine's real HMI (WinCC
   Unified in a browser) beside the 3D view · a USB button box.
4. **How the signals enter the PLC:** ★ **OPC UA writes into a simulation data block the program reads only when
   simulated** · PLCSIM Advanced's Runtime API straight into the inputs (Windows, a native coupling).
5. **The physics level:** ★ **own small models for drives, rope, winch, load and vessel; the engine's physics for
   touching** · the engine's physics for everything · no physics (the joints only).
6. **Where it lives:** ★ **a separate program beside the app** (the app stays read-only) · inside Fresing Render.
7. **Certified training:** ★ **later – only with a training centre that takes it through approval** · never.

### Proposed tasks

All in the separate simulator program unless said; **after 0679's picks and its player task** (0679 proposes the
export and a Godot reference player – these build on that player and its machine file).

| # | Task | Files / program | Model · effort | Size | After |
|---|---|---|---|---|---|
| S1 | Machine file additions (write signals, drives, sensors, controls, logic, loads) – the app writes them; schema + samples | 0679's machine-file repository + its Simulator package export | Opus · Medium | S | 0679's "machine file 0.1" and "Simulator package (export)" tasks (its "Machine-file extensions" row names 0680) |
| S2 | The loop in 0679's reference player: drive models, sensors (with between-frame checks), the link thread (OPC UA client – open62541, MPL-2.0, or the OPC Foundation's .NET stack, now MIT **[page]**), the four locks, read-only by default; tests against this study's test server | the player | Opus · High | L | S1, 0679's "Reference player (Godot 4.8)" task |
| S3 | Own logic + the operator panel in the player (on-screen, gamepad / joystick through the engine's input) | the player | Opus · Medium | M | S2 |
| S4 | Real-time models: rope + winch + load, two cranes on one beam, the vessel from the app's sea rows, engine colliders | the player (+ a plain-Python reference for the tests) | Opus · High | M | S2 |
| S5 | PLCSIM Advanced on a Windows PC: the company's (or a test) program with `DB_SimIn` / `DB_Sim`; measure cycle and publishing; the owner's / company's click-by-click sheet | a check list + a small test program | Opus · Medium (Windows – independent review) | S | S2 + the company's answers |
| S6 | Packaging: a Windows installer of the simulator, the safety list editor, the guide page | installer | Sonnet · Medium | M | S3 |
| S7 (later) | Instructor basics: start / freeze / reset, faults (a drive fails, a switch sticks, wind), recording + replay | the player | Opus · High | L | S4, the owner's pick 1 |

### For the lead

- **Questions for the company** (they change S2 / S5): do they own PLCSIM Advanced (which version, how many
  instances)? which cycle and OPC UA publishing interval do they get from it? would they add a simulation data block
  and a "Simulation" flag the program sets itself – and how should the program know it runs simulated? which HMI do
  they build (WinCC Unified, Comfort panels)? do they want their own HMI beside the 3D view? what would a customer's
  operator training be worth to them?
- **Where the simulator program lives** (a new repository, public or private?) is the owner's call before S2; it must
  never be inside Fresing Render (0589 pick 5).
- 0679's `FORMAT-NOTES.md` was read; its player did not exist yet, so the prototype's "player" is Blender as a
  module + a web panel. 0679 (done the same day) proposes a Godot 4.8 reference player and notes Godot could not be
  downloaded there: in this session Godot 4.5.1 downloaded from GitHub in this environment (69 MB) and runs headless – S2 can test
  there; no picture is possible without a screen.
- Research: almost every standard and vendor fact is **[snippet]** (hosts refused, listed in the notes) – check DNV-ST-0033
  (2025), STCW A-I/12 and the PLCSIM Advanced V7 manual at the source before a claim goes to a customer. Machine
  builders, their customers and training providers are written as "crane maker A …" / "a contractor" in the notes.
- Helper agents: three research helpers (training rules, loop technology, market) wrote the notes; the prototype, the
  measurements and this report were done by the worker, and the notes' names were neutralised afterwards.
- Runs: no GitHub runs (`[skip ci]` only); no app code changed; nothing installed outside the session's scratch folder.
