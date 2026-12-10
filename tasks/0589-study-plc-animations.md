# 0589 – Study: animations for PLC work – every movement, live values, and a Siemens PLC driving the model (findings only)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** `claude/cad-render-task-0589-08zp2e` (the session's branch)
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

- [ ] the report: In short (for the owner, plain words, no code), A / B / C each with value, missing pieces, cost in
      tasks; the ways-in table with licences checked at their source; the prototype with numbers and pictures; the
      market lines; the questions for the company; proposed tasks; Choices for the owner; "For the lead" (lanes,
      shared files, what touches `joints.py` / `lead_motions.py` / the queue)
- [ ] the sample export (CSV + SCL source) for the gantry test model in `tasks/0589/`
- [ ] the pick page in `tasks/0589_page/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`)

## Not in this task

App code on `main`; any network use from the app; writing to a PLC; Siemens software installed anywhere (none is
available on Linux – say what could only be checked on Windows with TIA Portal / PLCSIM Advanced, as an owner or
company test); the Units lane (0536*) – use SI and say where units matter.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
