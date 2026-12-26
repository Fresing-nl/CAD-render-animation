# 0589 – Study: animations for PLC work – every movement, live values, and a Siemens PLC driving the model (findings only)

**Who:** worker · **Status:** done – findings (10 Dec) · **Branch:** `claude/cad-render-task-0589-08zp2e` (the session's branch)
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: an automation company in custom automation is interested – "animate
every different possible movement, maybe a way to overlay the coordinates of a part / section in the PLC or
something. This company uses Siemens PLC." They write the PLC software; the CAD models come from their customers.)
· **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0589-study-plc-animations.md`, `tasks/0589/` and this
task's TASKS.md row, each `[skip ci]`. Prototypes on the branch only. No version, no claim, no app code on `main`.
**Not:** building anything into the app; copying code from any project into this repository; naming or contacting the
company; any real customer model.
**Running beside it:** 0548, 0578, 0525 (app code – no shared files with this study).

## Goal

The owner gets a plain picture of what Fresing Render could offer a PLC software company, in three steps from easy to
big, each with its value, its cost in worker tasks and what he must decide – plus a pick page. One small prototype
shows that a (simulated) Siemens PLC can move a test model in the app.

## Who the user is (owner, 10 Dec)

- A company that **writes the PLC software** for custom machines; it does not make the CAD. The STEP files come from
  **its customers** (any CAD system, any naming, often large assemblies, often only what the customer cares to send).
- Siemens PLCs. Not known yet: S7-1200 or S7-1500, which TIA Portal version, whether they own PLCSIM Advanced, and
  what the animations are for (sales, manuals / training, or testing their PLC program before the machine exists).
  The study must work without these answers and say per proposal which answer changes it.

## What the app already has (read only what you need)

- **Joints** (slide / turn, limits) – `blender/joints.py`; **lead motions** = one slider per machine function, rows of
  joint · 0 % / 100 % values · window · easing – `core/lead_motions.py`, `blender/lead_motions.py`, the top bar's
  Lead motions ▾ (also in the Client view), the Lead motion animation step.
- **Labels on parts** – `core/callouts.py`, `blender/callouts.py` (strips made in `video.py`); captions and title cards
  – `core/brand.py`.
- **Render queue** (background Blender, many jobs) – `blender/queue.py`, `queue_runner.py`.
- **3D web page** (glTF + player, the Film, lead motions as sliders on the page) – `blender/web3d*.py`,
  `core/web3d_lead.py`, `fresing_render/web/`.
- **Motion from a program**: G-code read and baked to keys – `core/gcode.py` (`Schedule` = program time → video),
  `blender/gcode.py`. A PLC trace replay would be the same idea.
- **Clash check** – `core/clash.py`, `blender/clash.py`; **Travel check** (what leaves the PC) – `blender/travel_check.py`.
- **Test models** that look like automation: `tools/make_test_gantry.py` (3 axes + carousel), `make_test_cylinder.py`
  (hydraulic arm), `make_test_linkage.py`, `make_test_sequence.py`; `make_test_stress.py` for size.
- Network rules: `docs/COMPANY-USE.md` (every network use is in its table); CLAUDE.md section 6 (licences checked at
  their source, `THIRD-PARTY-NOTICES.md`). The app is GPL-3.0-or-later and Windows-first.

## Do

1. **Step A – "every movement, one clip each".** What a "movement catalogue" needs: one clip per lead motion (and per
   joint not in one), both directions, start / end pose, the function's name as a caption, **live values in a corner**
   (joint position in mm / °, speed), optionally the moving part highlighted; made in one go by the render queue; the
   same set on the 3D web page (click a function, it plays). What exists, what is missing, how live values would be
   drawn (a text strip per frame vs. a label kind with a value vs. the web page's overlay), how it handles a customer
   model with no joints yet (how fast can a PLC programmer, not a CAD person, set up 10–30 functions?). Measure on the
   gantry test model: set-up clicks, render time per clip at draft size.
2. **Step B – positions out for the PLC programmer.** What a PLC programmer would actually use: a table per function
   (start, end, travel, the animation's speed / time, limits, maybe sensor / limit-switch points picked on the model)
   as CSV / Excel, a picture per end position with its numbers, and **ready-to-paste Siemens text**: an SCL `TYPE` /
   data block source with the positions as constants or start values (TIA Portal imports SCL / DB sources as external
   source files – check how exactly, in Siemens' own documentation). Coordinate conventions: the machine's zero vs.
   the CAD origin, units, signs, a rotary axis in ° vs. increments. Write one sample export for the gantry test model.
3. **Step C – the PLC moves the model ("virtual commissioning light").** The ways in, compared on one table (what the
   company needs to own, set-up, latency / update rate, Windows support, licence of any library, network use):
   - **OPC UA** to an S7-1500's built-in server (or PLCSIM Advanced's) – a client library (e.g. `asyncua`, `open62541`
     bindings): licence checked at its source;
   - **S7 communication** (PUT/GET) to S7-1200 / 1500 – e.g. `python-snap7`: licence, what must be switched on in the
     PLC, the security trade-off in plain words;
   - **PLCSIM Advanced**'s own API (simulated PLC on the same PC; what it costs, whether it runs beside the app);
   - **a recorded trace** from TIA Portal (Trace / measurement export – check the formats it really writes) replayed
     as an animation, like G-code: no live link, no network;
   - mapping: which PLC tag drives which joint / lead motion (scale, offset, unit, sign), a table the user fills in,
     saved in the project; what happens when the link drops; read-only always (the app never writes to a PLC – say
     why in plain words).
   How the live link would run in the app (a helper thread / process as `core/clash_pool.py`, a timer that sets joint
   values through `joints.set_value`, the update rate a big model allows – CLAUDE.md section 8's floors), and what a
   later "the PLC's sensors see the model" (light barriers, proximity switches as rays → PLC inputs) would take – the
   step towards real virtual commissioning; say where Fresing Render should stop.
4. **Prototype (branch only, Linux, no Siemens software):** an OPC UA **test server** in Python (standing in for a
   PLC: two or three tags moving like axes) and a client in the bpy module that moves the gantry test model's joints
   from those tags. Measure: updates per second the joints follow, delay, CPU, what a dropped link looks like. If the
   OPC UA library's licence does not allow shipping in a GPL app, say so and prototype anyway (it stays on the branch).
   A few pictures / one short clip of the model following the tags.
5. **The market in a few lines:** what these companies use today for the same jobs (Siemens NX MCD, Process Simulate,
   Emulate3D, Visual Components, Factory I/O, ...) – what each costs roughly and what it does that Fresing Render
   would not; where Fresing Render's look-first, STEP-first, cheap approach fits. Public sources only, dated.
6. **Questions for the company** – a short list the owner can send as it is (PLC types, TIA version, PLCSIM
   Advanced, what the clips are for, typical model size and CAD system of their customers, Windows set-up, network
   rules at their customers), and what each answer changes.
7. Proposed later tasks (file sets, model · effort, order, lanes) and **"Choices for the owner"** (≤ 5 questions, a ★
   on the recommended answer each), as a pick page (HTML in `tasks/0589_page/`, like 0580's).

## Done when

- [x] the report: In short (for the owner, plain words, no code), A / B / C each with value, missing pieces, cost in
      tasks; the ways-in table with licences checked at their source; the prototype with numbers and pictures; the
      market lines; the questions for the company; proposed tasks; Choices for the owner; "For the lead" (lanes,
      shared files, what touches `joints.py` / `lead_motions.py` / the queue)
- [x] the sample export (CSV + SCL source) for the gantry test model in `tasks/0589/`
- [x] the pick page in `tasks/0589_page/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

## Not in this task

App code on `main`; any network use from the app; writing to a PLC; Siemens software installed anywhere (none is
available on Linux – say what could only be checked on Windows with TIA Portal / PLCSIM Advanced, as an owner or
company test); the Units lane (0536*) – use SI and say where units matter.

---

## Report (filled in by the chat that did the task)

Worker, 10 Dec 2026, Claude Code on the web (4 cores, Intel Xeon 2.1 GHz, no graphics card, Blender 5.2.3 as the venv's
`bpy`). Findings only: on `main` only this file and `tasks/0589/` + `tasks/0589_page/`; the prototype scripts are in
`tasks/0589/proto/` (they never run in the app). **Measured** = on that machine, on the invented test gantry
(`tests/data/test_gantry.step`, draft, 33 mesh objects); **[S]** = a Siemens page read only as a search engine's extract
(this session's network refused every Siemens host – check those once on a PC with TIA Portal or with the hosts
allowed); **[search]** = a price or fact from search results only, not from the vendor's page; "expected" = not measured.

### In short

- **What Fresing Render can offer a PLC software company, in three steps:**
  **A – "every movement, one clip each"** (sales, manuals, the customer's sign-off): most of it exists today – lead
  motions (one slider per machine function), "Show every function", captions, the render queue, the 3D web page with
  its Motions panel. Missing: **the joint values in the picture**, **one clip per function in one click**, and a
  **quick way for a PLC person to make 10–30 functions** on a customer's STEP that has no joints yet.
  **B – "positions out for the PLC programmer"**: one export button – a table per function (start, end, travel, time,
  speed, limits) and named positions as CSV, plus a **ready-to-import Siemens SCL source** (a PLC data type + a data
  block with the positions as start values). A sample for the gantry is in `tasks/0589/export/`.
  **C – "the PLC moves the model"**: the app reads axis positions from a Siemens PLC (real, or the PLCSIM Advanced
  simulator) and the 3D model follows, read-only – "virtual commissioning light". The cheap first step of C is a
  **replay of a TIA Portal trace (CSV)**, like a G-code program today: no network, no licence.
- **The prototype works:** a simulated PLC (an OPC UA test server, 10 ms cycle, Siemens-style tag names) moved the test
  gantry in Blender at a steady **60 updates a second**, **12 ms** behind the PLC (median; 95 % within 22 ms), the tool
  exactly where the tags said (0.000 mm), **~32 % of one core** for link + model. A dropped link was seen at once (a
  frozen PLC after 1.7 s), the model held its last place and followed again ~1 s after the PLC answered.
- **Costs:** A ≈ 3 tasks (M, M, S), B = 1 task (M), C-replay = 1 task (M), C-live (OPC UA) = 2 tasks (L + S). A + B are
  ~2 weeks of worker time and need no answers from the company; C-live should wait for them (it needs their PLC type,
  an OPC UA licence on the PLC or PLCSIM Advanced, and their network rules).
- **The market:** the real virtual-commissioning tools (Siemens NX MCD, Process Simulate, Rockwell Emulate3D, Visual
  Components Premium) cost thousands to tens of thousands a seat and need simulation engineers; Factory I/O is cheap but
  cannot take the customer's own CAD. Nobody in that list is "the customer's STEP → photo-real clips of every movement in
  a day". Fresing Render should sit **beside** PLCSIM Advanced and those tools, not compete on physics, sensors or
  material flow.
- **Recommended:** build A + B now (★ pick 1), with a values box in a corner (★ pick 2); send the company the questions
  below; decide C after their answers, starting with the trace replay (★ pick 3); a live link only by OPC UA, read-only
  (★ picks 4, 5).

### Step A – every movement, one clip each

**What exists** (`core/lead_motions.py`, `blender/lead_motions.py`, `blender/queue.py`, `blender/callouts.py`,
`core/web3d_lead.py`):
- a **lead motion** = one machine function: rows of joint · value at 0 % / 100 % · window · easing · stage; the top
  bar's Lead motions ▾ plays it (also in the Client view);
- **Show every function** (`lead_motions.show_every_function`) puts every lead motion out (0 → 100 %) and back into
  **one** animation, 0.5 s apart, the way out captioned with the function's description;
- an animation's **captions**, title / end card; the **render queue** renders any number of animations, one job each
  (`queue.add_job`); a job bakes its own animation in the background Blender;
- **labels with live numbers**: a label's text may hold `{fields}` filled per frame (`core/callouts.FIELDS`, today only
  the sea cable's and the lift data box's numbers – no joint values);
- the joint value is drawn beside a joint's arrow in the **3D view only** (`joint_show.py`), never in a render;
- the **3D web page** has a Motions panel: one row per lead motion with ▶ and a 0–100 % slider, `?lead=k:%` links –
  but no values on the page.

**What is missing:**
1. **Values in the picture.** Three ways compared:
   | Way | How | For | Against |
   |---|---|---|---|
   | ★ **A values box in a corner** (a new finishing element, like the logo corner) | the joints' values at each frame drawn into a small table (name · value · unit · speed), the moving axis highlighted | always readable, one place, no line across the model; fits the PLC view of "axis X = 412.0 mm" | new drawing code in `video.py` (a picture strip per frame, or one text strip per run of equal values) |
   | A label on the part with `{x}` fields | `callouts.FIELDS` + `live_values` gain a joint field (`{joint:X}`) | **prototyped** – works with today's machinery (`proto/catalogue_bpy.py` adds the fields at run time) | text that changes every frame = one text strip per frame (`video._label_runs` merges only equal frames); the box moves with the part |
   | The web page's overlay | the page already works out every joint value (`fr_page.js` `jointValues`) – show them in a corner while a function plays | free per frame, interactive | only on the page |
   The box and the web overlay together cover video and page; the label field is a cheap extra (S) once the box exists.
2. **One clip per function in one click:** "Make a clip of every function" = one animation per lead motion (out and
   back, captioned, from the same start scene) + one queue job each. Today's Show every function makes one long film.
3. **Joints without lead motions:** a joint that is in no lead motion gets no clip – a "one function per joint" button
   (from its limits) closes that gap.
4. **Set-up by a PLC person on a customer's model.** Today: a joint = Add joint + a click on a round face or rail (the
   hover shows the axis), then limits; a function = Lead motions ▾ › Make one… › Add joint / From two poses › values.
   Estimate (not timed with a person): ~5–8 clicks + 2 typed numbers per joint, ~5–7 clicks per function – for 20
   functions **about 30–45 minutes** on a model whose moving sub-assemblies are clean. The real cost is a customer STEP
   whose moving parts are **not** separate sub-assemblies (flat part lists, welded bodies): that is the Structure
   lane's work (grouping parts by hand) and it can take longer than the joints. A "functions from joints" button (one
   lead motion per joint, ends at the limits, named after the joint) would cut the function part to one click.
5. On the web page: click a function → it plays out and back with the values box.

**Measured on the gantry** (`proto/catalogue_bpy.py`, the app's own functions): 4 joints with limits, 4 lead motions,
4 positions, a label with live values, 4 animations (out + back, captions) and 4 queue jobs – set up by script in
3.9 s. One clip = 213 frames (8.5 s at 25 fps). Rendered by the queue's own
`render_animation` on the processor: the whole clip in 510 s (2.3 s a frame, the bake and the video included) (240 × 136, Draft samples); at the real Draft size
(960 × 540, the animation's Preview size) 33.7 s a frame → **~120 min per clip on 4 CPU cores**. A 20-function catalogue at that size
would be ~40 hours on this machine's processor: **this is a graphics-card job** – on the owner's RTX 3090 a Draft frame
of a model this size should take a small part of that (expected, not measured; the PC check's render lines give his
real numbers). The small clip with the live-value label:
`tasks/0589/img/catalogue_clip.mp4` (and `.gif` for the page).

**Cost of A:** A1 "Clip of every function" + values box (M, Opus · Medium), A2 "functions from joints" + one-click set-up
helpers (M, Opus · Medium), A3 web page: values overlay + play a function on click (S, Sonnet · Medium).

### Step B – positions out for the PLC programmer

**What a PLC programmer would use** (from the brief and how Siemens projects are built; to confirm with the company):
the end positions of every function, the travel and the time the animation gives it (a first guess for speeds and
watchdog times), the software limits, named positions (home, pick, place, tool change) and – later – points picked on
the model (where a limit switch or sensor sits on an axis). In **their units and their zero**: the CAD origin is not
the machine's reference point.

**The sample** (`tasks/0589/export/`, written by `tasks/0589/export_plc.py` from the gantry project's joints and lead
motions):
- `Test_gantry_functions.csv` – one row per function and axis: start / end (CAD and machine), travel, time, mean and top
  speed (a smooth easing's top speed = 1.5 × mean), limits, "inside limits", description;
- `Test_gantry_positions.csv` – one row per named position, every axis in CAD and machine values;
- `Test_gantry_positions.scl` – a TIA Portal **external source**: two PLC data types (`"FR_Test_gantry_Axis"`: limits +
  machine zero; `"FR_Test_gantry_Move"`: start, end, duration, top speed) and one global DB `"FR_Test_gantry_Positions"`
  (optimized) holding `Axis.*`, `Pos.Home / Over_stock / …` and `Func.<function>_<axis>` as **start values** in mm / °.
  In TIA Portal: project tree › the PLC › External source files › Add new external file › pick the `.scl` › right-click
  › Generate blocks from source [S]. Accepted endings `.scl`, `.db`, `.udt` (and `.awl`) [S]; the file is UTF-8 with a
  byte-order mark (TIA accepts ANSI or UTF-8 **with** BOM [S]); blocks of the same name are overwritten [S]; SCL sources
  work for S7-1200 and S7-1500 [S].
  **To check in TIA Portal (owner or company):** that this exact file generates without an error (the DB grammar is
  the classic one TIA writes when it exports a DB source – Siemens' own grammar page could not be read here).
  `VAR CONSTANT` is **not** used: no Siemens page says a global DB may hold constants; Siemens' global constants live in
  the PLC tag table [S] – a tag-table export (`.xlsx`, TIA's own import) is the other way if they want constants
  (to check).

**Coordinates** – the export must say which zero it uses:
- the app's joint value 0 = where the part sits in the customer's CAD file, + along the joint's arrow;
- the machine's zero (reference point) is usually somewhere else: the export takes a **machine zero per axis** (typed,
  or "set from the current pose") and writes machine = CAD − zero; both are in the CSV;
- signs: a joint's arrow may point against the machine's axis – a per-axis "reverse" (the same as the mapping table of
  step C); units mm and ° (the app holds m and rad); rotary axes optionally in **increments** (encoder counts per °,
  typed) – the PLC usually counts those.
- CSV through the app's `core/csv_out.py` (Windows' list separator and decimal sign, as every CSV the app writes);
  the SCL always with a decimal point.

**Cost of B:** B1 "Export for the PLC" (M, Opus · Medium): the button in Lead motions / 4 Motion, machine zero + sign +
increments per axis (saved in the project = new choices: format list, before or after the baseline), CSV + SCL + a
picture per named position with its numbers; a PC-check line; tests that parse the SCL. The SCL's import into TIA is an
owner / company test (no TIA on Linux).

### Step C – the PLC moves the model

**Ways in** (licences read at their source on 10 Dec 2026; Siemens facts [S]):

| Way | What the company needs | Set-up on the PLC | Speed | Windows | Library (licence) | Network |
|---|---|---|---|---|---|---|
| ★ **Trace replay** (TIA Portal Trace → CSV, like G-code) | TIA Portal (they have it) | a trace of the axis tags, export the measurement as `.csv` [S] (or `.ttrecx`); S7-1500 long-term trace (TIA V20+) also → CSV [S] | as recorded: ≤16 signals per trace (64 on S7-1500 FW ≥ 3.0), sample per cycle, limited by trace memory [S] | yes | none (plain CSV) | **none** |
| ★ **OPC UA** to the CPU's own server | S7-1500 (FW ≥ 2.0) or S7-1200 (FW ≥ 4.4); a **runtime licence per CPU**: "SIMATIC OPC UA S7-1500 Small / Medium / Large" or "S7-1200 Basic" [S] | activate the server (off by default), port 4840, a security policy (Siemens recommends Basic256Sha256; "None" possible), guest or user login, tags visible to OPC UA [S] | the CPU's minimum sampling / publishing interval: 10 ms on a 1518, 250 ms on a 1515R data sheet [S] – check their CPU | yes | `asyncua` (LGPL-3.0-or-later, 2.2.0; deps MIT / BSD / Apache-2.0 / PSF) or open62541 (MPL-2.0) | yes – PC ↔ PLC, read-only |
| **OPC UA to PLCSIM Advanced** (the simulated PLC on the same PC) | **S7-PLCSIM Advanced** (V9.0; floating licence for 2 instances, 6ES7823-1FA08-0YA5 [S]; price on request, resellers list ~4,650 USD for V7 [search]); Windows Pro / Enterprise, not Home; 16 GB RAM [S] | the instance in **TCP/IP mode** (Virtual Ethernet Adapter) – OPC UA does not work over its Softbus [S]; normal S7-PLCSIM has **no** OPC UA [S] | as the CPU (simulated) | yes (Windows only) | as above | only on the PC (virtual adapter) |
| PLCSIM Advanced's own **Runtime API** | as above | none | per PLC cycle, tightest | yes | Siemens' .NET / C++ DLLs (`Siemens.Simatic.Simulation.Runtime.Api`) [S] – Siemens' licence, needs a .NET bridge from Python; can also **write** | none |
| **S7 PUT/GET** (S7 protocol) | any S7-1200 / 1500, no extra licence | tick "Permit access with PUT/GET communication from remote partner", the DBs read **not optimized**, absolute addresses; from S7-1500 FW 3.1 / S7-1200 FW 4.7 the anonymous user needs the PUT/GET right [S] | fast (a read per request) | yes | `python-snap7` 3.x (**MIT**, pure Python since 3.0) | yes – and Siemens: PUT/GET "have no security features" [S]: anyone on the network can then read **and write** those DBs |

**Recommendation:** trace replay first (no network, no licence, nothing to switch on – and useful on its own: "here is
what your PLC program did yesterday, as a film"); then **one** live way, OPC UA, because it works with a real S7-1500 /
S7-1200 and with PLCSIM Advanced alike, has logins and encryption, and its library is LGPL. PUT/GET only if the company
asks for it: it asks them to open a hole in the PLC that has no password. The PLCSIM API: no (Siemens DLLs, .NET,
and it can write).

**The mapping table** (saved in the project; the prototype's `MAPPING`): per row a tag (OPC UA node id such as
`ns=3;s="DB_Axes"."X_Act"`, or a trace column), the joint or **lead motion** it drives, scale (tag unit → mm / ° / %),
offset, sign. A tag on a lead motion moves the function's slider (0–100 %) – handy for a PLC step number or a gripper's
open / closed bit. A "Browse" list of the server's tags with a filter, and "Match by name" (`X_Act` → joint `X`) save
typing.

**When the link drops:** the model stays where it was, a red "PLC link lost – 2.3 s" line shows in the 3D view's corner
and the panel; the app retries every second and follows again when the PLC answers (measured below). A heartbeat tag
(a counter that changes every PLC cycle) shows a **frozen** PLC within ~0.3 s; without one, the OPC UA client noticed
it after 1.7 s (measured).

**Read-only, always** – in plain words: the app shows what the PLC does; it never sends anything back. A program that
can write into a PLC can move a real machine with people beside it; a render app must never be able to do that, by a
wrong click or a wrong mapping. Technically: the client has no write call at all, the OPC UA user can be a read-only
role on the PLC, and the app says so on the panel.

**How it would run in the app:** a helper **thread** with its own asyncio loop runs the OPC UA client (as the prototype:
one subscription, every change into a small dict under a lock); a `bpy.app.timers` function takes the newest values
30–60 × a second and sets the joints with `joints.set_value` (lead motions with their slider's set function) – Blender's
redraw does the rest. No helper process is needed (the link is light: ~264 notifications a second cost the thread a few
% of one core). Not while a Build stands (the keys own the joints – the link takes the Build off, as moving a slider
does) and never in a render or the queue. **Speed on big models:** each update costs one scene update – ~1 ms on the
gantry (measured), ~15 ms on the 11,228-part stress model (task 0326, CLAUDE.md section 8) → 30–60 updates a second
there; on a 100k-part model expect a few per second (not measured). A "smooth" option can interpolate between PLC values
so the picture never jumps. Recording the link to a CSV = the same file as a trace replay: watch now, render later.

**Later – sensors back to the PLC** (true virtual commissioning): light barriers and proximity switches as rays or
boxes in the model, their state written to PLC **inputs** (PLCSIM Advanced's API or OPC UA writes), physics for parts
on conveyors, cycle timing. That is MCD / Emulate3D's job and needs writing to the (simulated) PLC. **Fresing Render
should stop before that:** the PLC moves the model, the model never drives the PLC. At most, later and only towards
PLCSIM Advanced: show a sensor's beam and whether the model blocks it – as a picture, not as a PLC input.

**Cost of C:** C1 trace replay (M, Opus · Medium: read the CSV, map columns, bake to keys like `gcode.Schedule`, a
"Trace" animation step), C2 live OPC UA link (L, Opus · High: the thread, the mapping table + browse, the link panel and
its states, read-only, the timer, a PC-check line against a test server, asyncua + cryptography wheels for Windows in
the build, `docs/COMPANY-USE.md` network row, THIRD-PARTY-NOTICES), C3 recording a live session to a trace file (S).

### The prototype (branch only; `tasks/0589/proto/`)

- `plc_server.py` – an OPC UA **test server** standing in for an S7-1500: namespace
  `http://www.siemens.com/simatic-s7-opcua`, node ids like `"DB_Axes"."X_Act"`, X / Y / Z (mm) and the carousel (°)
  moving through a 6-step pick-and-place sequence with speed and acceleration limits, a step number, a cycle counter
  and a ms clock (heartbeat), worked out every 10 ms, each value with its source time stamp.
- `plc_client_bpy.py` – the app side in Blender (the venv's `bpy` + this repository's package): imports the gantry,
  makes the joints, a helper thread with an asyncua client (subscription: sampling 10 ms, publishing 20 ms), the main
  loop sets the joints by the mapping table at a fixed rate and checks the tool's place against the tags; no write call.
- `run_all.sh`, `summarize.py` – the runs below. `catalogue_bpy.py` – step A / B on the gantry.

| Run (20 s, gantry, same 4-core machine, server + client) | Updates / s | One update (set + scene update) median / 95 % | Delay PLC → joints median / 95 % / max | Tool vs tags | CPU (client, of one core) |
|---|---|---|---|---|---|
| 60 a second | 60.0 | 1.07 / 1.67 ms | 11.8 / 22.1 / 43 ms | 0.000 mm | 32 % |
| 30 a second | 30.0 | 1.24 / 1.81 ms | 14.6 / 22.4 / 37 ms | 0.000 mm | 19 % |
| 30 a second, PLC stops (closes the link) after ~8.5 s, back 8 s later | 30.0 | 1.27 / 2.07 ms | 18.1 / 25.5 / 54 ms (while live) | 0.000 mm | 20 % |
| 30 a second, PLC **frozen** 8 s (no goodbye, like a pulled cable) | 30.0 | – | the heartbeat's age passed 100 ms within ~0.1 s; the link read "lost" after **1.7 s**; live again ~1 s after the PLC answered | – | – |

The server (the "PLC") used ~7 % of one core. The delay is mostly the subscription's publishing interval (20 ms) and
the update rate; on a real PLC add its minimum publishing interval (10–250 ms by CPU [S]). After the drop the client
retried every second; it was live again within ~1 s of the server answering, and the model jumped to the PLC's new
values. **Not measured:** a real PLC, PLCSIM Advanced, Windows, a big model with a live link, security policies with
certificates (all owner / company tests).

![The gantry following the test PLC's tags](img/proto_follows_tags.png)

### The market (search results, 10 Dec 2026 – vendor pages could not be opened from this session)

- **Siemens NX Mechatronics Concept Designer** – NX add-on, physics (Bullet), sensors / actuators, couples to PLCSIM
  Advanced and SIMIT; price on request; NX data. Does physics and signal-driven virtual commissioning.
- **Siemens Process Simulate** (Tecnomatix) – robots and lines, offline programming, virtual commissioning with up to
  16 PLCSIM Advanced PLCs; price on request; JT.
- **Rockwell Emulate3D** – editions Runtime … Ultimate; software-in-the-loop with PLCSIM Advanced, hardware-in-the-loop
  with real PLCs; price on request (a forum user recalls ~80k USD, anecdotal); Omniverse rendering announced Nov 2026.
- **Visual Components** – quote-based; Professional has OPC UA, Premium the Siemens S7 / PLCSIM Advanced connector;
  STEP import; PhysX; component catalogue, robot programming.
- **Factory I/O** – Siemens edition 158 EUR a year or 435 EUR once [search]; drives S7-1200 / 1500 and PLCSIM; fixed
  library scenes – **not the customer's own CAD**; for PLC training.
- Also: SIMIT (Siemens signal / device simulation, by tag count), WinMOD, ISG-virtuos (real-time, fieldbus), Simumatik
  (cloud), realvirtual.io (Unity; ~1,250 EUR per developer + Unity; S7 / PLCSIM / OPC UA, STEP via an add-on) [search].
- **Where Fresing Render fits:** between Factory I/O (cheap, no own CAD) and MCD / Process Simulate / Emulate3D (thousands,
  engineers): the customer's STEP → photo-real clips of every movement, positions out, the PLC moving the model for a
  review – in a day, on a normal PC. **Not:** physics, material flow, sensors into the PLC, fieldbus hardware-in-the-loop,
  sub-millisecond timing, robot programming. A companion to PLCSIM Advanced, not a rival to MCD.

### Questions for the company (to send as they are)

1. Which PLCs do you use most: S7-1500, S7-1200, ET 200SP CPU, or S7-1500 software controllers? Which firmware?
   *→ whether OPC UA is in the CPU (S7-1200 from FW 4.4) and its fastest update; S7-1200 G1 is not in PLCSIM Advanced V9.*
2. Which TIA Portal version, and do you own **S7-PLCSIM Advanced** (and the OPC UA runtime licences)?
   *→ the live link to a simulated PLC needs PLCSIM Advanced; to a real one the OPC UA licence per CPU.*
3. What would the clips be for: sales / quotation, the customer's approval, operator manuals / training, or testing your
   PLC program before the machine is built? *→ A + B are enough for the first three; the fourth is where C starts.*
4. What do your customers send: which CAD systems, STEP only or also native files, how big (parts), and are the moving
   groups separate sub-assemblies? *→ the set-up time per model (step A's biggest cost).*
5. How do you name and structure axis data in your PLC programs (a DB per axis, a UDT, Technology Objects, increments or
   mm)? Could you send a small, made-up example? *→ the shape of the SCL export.*
6. Are you allowed to connect a PC to the PLC network at your customers', or only on your own test bench? OPC UA with
   user and password, certificates, or none? *→ the live link's security set-up; PUT/GET is probably not allowed.*
7. Would a recorded **trace** (TIA Portal Trace, CSV) replayed as a film already help? *→ C without any network.*
8. Windows versions on your engineering PCs (Pro / Enterprise), graphics cards? *→ PLCSIM Advanced needs Pro; renders
   need an NVIDIA card for speed.*

### Proposed tasks

| # | Task | Files | Model · effort | Size | Lane / after |
|---|---|---|---|---|---|
| A1 | **Clip of every function** + **values box** in a corner (per frame: axis · value · unit · speed, the moving one highlighted) + joint fields for labels (`{joint:X}`) | `blender/lead_motions.py`, `ops_lead_motions.py`, `ui_lead_motions.py`, `blender/video.py`, `core/brand.py` (the box's place), `core/callouts.py` + `blender/callouts.py` (fields), `blender/queue.py` (jobs, additive), tour stop, PC-check line, guide | Opus · Medium | M | Lead-motions lane + Video lane (video.py) |
| A2 | **Functions from joints** + quick set-up (one lead motion per joint from its limits, named after it; a joint's limits from two clicks on the model) | `blender/lead_motions.py`, `ops_lead_motions.py`, `blender/joints.py` (additive: limits from two points) | Opus · Medium | M | Lead-motions lane, after A1 |
| A3 | Web page: a function plays out and back on click, values overlay | `core/web3d_lead.py`, `fresing_render/web/fr_page.js`, `fr_player.js` | Sonnet · Medium | S | Web 3D lane |
| B1 | **Export for the PLC**: CSV (via `core/csv_out.py`) + SCL source + a picture per named position; machine zero / sign / increments per axis (saved choices) | new `core/plc_export.py` + test; `blender/ops_plc.py`; additive in `blender/props.py`, `ui_lead_motions.py`; `tests/data/compat/fields.json` | Opus · Medium | M | after A1 (shares the panel) |
| C1 | **Trace replay**: TIA trace CSV → a "Trace" animation step (like Run G-code), the mapping table | new `core/plc_trace.py`, `blender/plc_map.py`; additive `animation.py` step kind, `props.py` | Opus · Medium | M | needs a real TIA trace CSV from the company or the owner first (layout unverified) |
| C2 | **Live OPC UA link** (read-only): thread + timer, mapping table + browse, link states, record to trace | new `core/plc_link.py`, `blender/plc_link.py`, `ops_plc.py`, `ui_plc.py`; `tools/build_release.py` (asyncua + cryptography wheels), `docs/COMPANY-USE.md`, `THIRD-PARTY-NOTICES.md`; a test server in `tests/` | Opus · High | L | after C1, the company's answers, and a Windows / PLCSIM Advanced test by the owner |

Order: A1 → A2 and B1 → A3; C1 after the answers; C2 last. A + B ≈ 8–10 worker-days; C ≈ 6–8 more.

### Choices for the owner

1. **What to build first?** ★ **A + B now** (clips of every function with values, and the export) – they need no
   answers from the company and are useful for any customer / B only (the export) / A only / wait for the company.
2. **The values in the clips:** ★ **a values box in a corner** (all axes, the moving one highlighted) / labels on the
   parts with live numbers / both.
3. **The PLC moving the model:** ★ **after the company's answers, starting with the trace replay** (no network) / build
   the live link now / not at all.
4. **If a live link: which way in?** ★ **OPC UA only** (real S7-1500 / 1200 and PLCSIM Advanced, with login and
   encryption) / OPC UA + S7 PUT/GET (no password on the PLC) / PLCSIM Advanced's own API.
5. **Where Fresing Render stops:** ★ **the PLC moves the model, read-only – never sensors or signals back to the PLC** /
   later sensors into PLCSIM Advanced (towards real virtual commissioning).

   **Lead's note (14 Dec):** the owner's operator-simulator idea (studies 0679 / 0680) does not depend on this pick:
   pick 5 is about Fresing Render itself. A simulator that sends the operator's buttons into a simulated PLC would be
   a separate program reading the app's export – ★ here keeps the render app safe and leaves that door open.

The pick page: `tasks/0589_page/index.html` (one offline file; the bar at the bottom copies the picks).

### For the lead

- **Lanes / shared files:** A1 and A2 touch `blender/lead_motions.py` (+ ops / ui) – one lane; A1 also `video.py`
  (Video / Finishing lane) and `callouts.py` (labels lane); A1's queue change is additive (one job per animation, a
  loop over `queue.add_job`). B1 adds saved choices (machine zero, sign, increments per axis) – a format-list entry
  (`tools/compat_fields.py --record`). C1 adds an animation step kind (`animation.py` = a core shared file → full run).
  C2 adds the first live network use besides updates: `docs/COMPANY-USE.md` row, `bpy.app.online_access` check,
  manifest `network` permission already there (updates); the asyncua + cryptography wheels must be bundled for Windows
  (cryptography is a compiled wheel, ~16 MB; asyncua ~28 MB unpacked).
- **`joints.py`:** nothing of A / B / C must change it; the link uses `joints.set_value`. A2's "limits from two clicks"
  is additive. **The queue:** no change for A beyond adding jobs.
- **Facts left to check on Windows with TIA Portal** (owner or company): the SCL sample generates; the trace CSV's
  columns; PLCSIM Advanced in TCP/IP mode + OPC UA from another program on the same PC; an S7-1500's minimum
  publishing interval. Siemens pages could not be opened from a web session (host not allowed) – every [S] fact is
  from a search extract of a named Siemens page.
- **Licences:** asyncua LGPL-3.0-or-later (its deps aiosqlite / anyio / pytz MIT, cryptography Apache-2.0 OR BSD-3,
  python-dateutil BSD-3, sortedcontainers Apache-2.0) – all fine in a GPL-3.0-or-later app; python-snap7 3.x MIT;
  open62541 MPL-2.0 (fine unless a file is marked "Incompatible With Secondary Licenses").
- **Subagents:** three read-only helpers – the app's code for step A (lead motions, labels, queue, web page), Siemens
  documentation + licences, the market; their facts were used as marked ([S], [search]). The prototype, the measurements,
  the export and the page are mine. No `tests.yml` run (findings only, `[skip ci]`).
- **Branch `claude/cad-render-task-0589-08zp2e`** = the same files as `main`'s `tasks/0589*` (nothing else); the owner
  can delete it.
