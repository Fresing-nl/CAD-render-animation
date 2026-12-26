# Study 0680 – research notes: the technical facts of the operator loop

Research helper notes, 14 Dec 2026 (all dates read = 14 Dec 2026). Findings only.
Markers: **[page]** = I read the page or file itself; **[snippet]** = only a search-result extract (the
search tool's summary of it). Anything marked **(not confirmed)** is an open question, not a fact.

**Refused by this session's proxy (HTTP 403 / no DNS):** siemens.com (cache.industry, support.industry,
automation.siemens.com, developer.siemens.com, mall.industry), manualslib.com, docs.godotengine.org,
help.visualcomponents.com, docs.iba-ag.com, epics-modules.github.io, github.com (web) / gh api.
**Worked:** raw.githubusercontent.com (READMEs and docs sources). So: every Siemens fact below is a
**[snippet]**; the Siemens manuals (PLCSIM Advanced function manual V6.0 UPD1, 03/2024) were not readable.

## 1. S7-PLCSIM Advanced

| Fact | Marker | Source |
| --- | --- | --- |
| Current major version is **V7.0** (forum Dec 2024 lists "new PLC types, new functions"; "V7.0 Update 1" download announced Jul 2025). V7.0's feature list itself not read. | [snippet] | support.industry.siemens.com/forum/cn/es/post/1231924 ; …/forum/cn/tc/post/1255259 |
| A user report says plain PLCSIM V20 fails for S7-1500 and recommends PLCSIM Advanced V7.0 with TIA Portal V20 (user opinion, not Siemens). | [snippet] | support.industry.siemens.com/forum/cn/el/post/1239493 |
| Two ways online: "PLCSIM" (softbus, local) and "PLCSIM Virtual Ethernet Adapter" (TCP/IP). | [snippet] | docs.iba-ag.com (ibaPDA, S7 Xplorer, PLCSIM Advanced) |
| TCP/IP setting "Local" = no communication with the real Ethernet network; "Ethernet" = allows it. The **PLCSIM Virtual Switch** connects the virtual adapter to a physical network card so the virtual CPU can be reached from outside the PC. | [snippet] | cache.industry.siemens.com/…/109955578 (function manual en-US) via search |
| **OPC UA server of the simulated CPU: yes, in PLCSIM Advanced** (plain PLCSIM does not simulate it). **Only over TCP/IP (Virtual Ethernet Adapter), not softbus.** No extra licence for OPC UA in simulation (Siemens answer for V5.0). | [snippet] | support.industry.siemens.com/forum/CN/en/post/1171807 ; …/forum/CN/tc/post/1208824 ; sourceforge nettoplcsim thread |
| In PLCSIM Advanced the OPC UA **security settings from STEP 7 are ignored**; only "guest"/anonymous logon. A 2025 post repeats "only without security". | [snippet] | S7-1500 OPC UA documentation via search (Siemens forum ca/en/post/1208870, kr/en/post/1261582) |
| Older manual text: the PLCSIM Advanced licence includes OPC UA authorisation for 3 instances (older version; may have changed). | [snippet] | manualslib.com S7-1500 manual p. 348 |
| A V7 user reports the simulated CPU **crashing** when its own OPC UA *client* block (OPC_UA_ReadList_C) runs – a CPU-as-client case, not the CPU-as-server case. | [snippet] | support.industry.siemens.com/forum/kr/en/post/1261582 |
| **Writing inputs (I area) by OPC UA / HMI:** several sources (Siemens forum, ABB RobotStudio forum, realvirtual forum) say writes to %I are overwritten at the next cycle by the process image; the usual advice is to write M or DB variables, or to set the inputs' process-image update to "None". A Siemens-PLCSIM forum line: "if you want to write input %I0.0 to true, then it's overwritten by the virtual process image inside Plcsim". | [snippet] | sourceforge nettoplcsim thread 7b36fba9db; tech-community.robotics.abb.com/t/14985; forum.realvirtual.io comments |
| Open Industry Project (a simulator, not Siemens) states the same as its design rule: "most PLCs will not let a client write their real inputs, which their I/O system overwrites every scan. The program needs variables for the simulator to write, or the PLC must be a simulated one that accepts them." | [page] | raw.githubusercontent.com/Open-Industry-Project/Open-Industry-Project/main/src/plc/DEVICE-IO.md (lines ~408–412) |
| **Runtime API** exists (C++ header `SimulationRuntimeApi.h`, Runtime.Api x86/x64 DLLs, .NET interface `Siemens.Simatic.Simulation.Runtime.*`); the Runtime Manager starts when an application initialises the API. | [snippet] | Siemens readme / function manual via search; developer.siemens.com header pages (titles only) |
| The API's I/O-area functions (Write/Read on input / output / marker areas, "SetIOArea"…): **names not confirmed** – no readable source. Siemens' application example "Co-Simulation via API" (C#, PLCSIM Advanced V1.0) exists. | (not confirmed) | manuals.plus "SIMATIC S7-PLCSIM Advanced: Co-Simulation via API" |
| **Remote:** an `IRemoteRuntimeManager` interface exists (IP, port, computer name of the remote PC, disconnect, connection-lost event) – so the API can reach a Runtime Manager on another PC. Since which version: not confirmed (V3.0 is likely but unread). API must not be newer than the Runtime ("an API with a higher version cannot connect with an earlier Runtime"). | [snippet] | developer.siemens.com/s7-plcsim-advanced/cpp-headers/interfaceSiemens_1_1Simatic_1_1Simulation_1_1Runtime_1_1IRemoteRuntimeManager.html ; s7plcsim_advanced_readme_en-US.pdf |
| Siemens also documents TIA Portal on one PC and PLCSIM Advanced instances on a second PC over TCP (doc 78788417, "in der virtuellen Maschine"). | [snippet] | support.industry.siemens.com/cs/attachments/78788417 |
| **Cycle:** the API can overwrite the minimum cycle time in **nanoseconds**; default **100 ms**; a change takes effect at the cycle control point. Max cycle time can be ignored/kept/set (default 1 min). Smallest accepted value and real latency numbers: **not found**. A third-party blog says virtual CPUs are much slower than hardware (unverified). | [snippet] | function manual via search; Siemens V2.0 slide deck assets.new.siemens.com/…/plcsimadvanced.pdf |
| **Licence:** floating licence, e.g. V6.0 article 6ES7823-1FE05-0YA5 "valid for 2 of max. 16 possible PLC instances", download only; Siemens mall marks that V6.0 item "phase-out since 01/01/2025". Price hidden; a UK reseller listed V5.0 floating licence £1,393.56 ex VAT and a V5.0 "programming software" item £3,630.49 – old prices. | [snippet] | mall.industry.siemens.com/…/6ES7823-1FE05-0YA5 ; uk.rs-online.com/web/p/software/2674828 and /2674826 |
| Windows only (listings say Windows 64-bit). Whether TIA Portal is needed: PLCSIM Advanced is loaded with a project from TIA Portal (STEP 7) – the usual way; a licence statement "needs STEP 7 Professional" **not found**. | [snippet] / (not confirmed) | reseller listings |
| Safety CPUs (F) in PLCSIM Advanced: one 2024 forum opinion says safety was "still not supported" – opinion only. | [snippet] | Siemens forum via the Emulate3D search |

## 2. Virtual time / freeze (instructor "freeze")

| Fact | Marker | Source |
| --- | --- | --- |
| Operating modes include **SingleStep**: `RunToNextSyncPoint()` runs the virtual controller to the next sync point, where it **stops in "Freeze"**; the call cancels the freeze. Sync points per cycle control point (start of OB1) or each cyclic OB; "run until virtual time x". | [snippet] | function manual 12/2017 via search; Siemens slides assets.new.siemens.com/…/plcsimadvanced.pdf |
| A `SOnSyncPointReachedResult` struct exists (so an OnSyncPointReached event exists); its fields not read. | [snippet] | developer.siemens.com/…/structSOnSyncPointReachedResult.html (title only) |
| **Virtual time scaling** exists (manual section; "Realtime, Slow- and Fast Mode"): factor < 1 slows the PLC's time, > 1 speeds it up; a tutorial says it costs a lot of CPU. Exact range and API name: not confirmed. | [snippet] | PLCSIM Help en-US 109814755 (ToC); solisplc.com/tutorials/plcsim-advanced |
| Consequence (my reading, not a source): freeze = SingleStep + not calling RunToNextSyncPoint; slow motion = time scaling. Both need the Runtime API on the PC that runs the instance (or the remote manager). | inference | – |

## 3. HMI options

| Fact | Marker | Source |
| --- | --- | --- |
| WinCC Unified PC Runtime can be simulated from TIA Portal against PLCSIM / PLCSIM Advanced (S7ONLINE interface PLCSIM.TCP.1 for Advanced – third-party blog). | [snippet] | industrialmonitordirect.com (blog, low trust); Siemens forum posts |
| With Unified PC Runtime installed, a browser shows the Unified page at **https://localhost** (certificate warning possible); Chrome/Edge recommended. Unified's **web client is built into the runtime** – screens are HTML5 in a browser. | [snippet] | support.industry.siemens.com forum (Unified PC RT, localhost); WinCC Unified V17 architecture slides |
| HTTPS to PLCSIM Advanced needs TIA V17+ and a TCP/IP adapter connection. | [snippet] | Siemens forum (search) |
| **Licence for simulation: sources disagree.** A Siemens answer: install Unified PC Runtime, a "Simulation & Trial" variant can be downloaded; one forum post says an RT licence is needed to simulate a Unified PC RT; a blog says Unified V17 simulation needs no runtime licence (cites FAQ 109793854). Unified Comfort Panel simulation seems possible without an RT licence. | [snippet] | Siemens forum ww/en/posts/simulation-problem/286895 ; cn/en/post/1086942 ; blog |
| Older panels: TIA Portal's integrated runtime simulation for Basic / Comfort (WinCC Advanced) panels exists; WinCC Professional/Advanced simulation reportedly capped at 128 PowerTags (blog, unverified). | [snippet] | Siemens forum ae/en/post/891512 ; industrialmonitordirect blog |
| **Unified screen in an iframe beside a 3D view:** no Siemens source found. Unified's Web Control (the reverse – a web page inside Unified) is blocked by X-Frame-Options/CSP of the embedded page; general rule: a page sending X-Frame-Options or CSP frame-ancestors cannot be framed by another origin. Whether Unified's own runtime pages send those headers: **not confirmed** – check in a browser's developer tools. | (not confirmed) | industrialmonitordirect.com (Web Control X-Frame-Options); Siemens forum cn/en/post/1244570 (CORS, null origin) |
| Third-party web HMIs: not researched in depth. Open Industry Project offers an OPC UA *server* so a SCADA/HMI can read its simulation. | [page] | Open-Industry-Project README |

## 4. OPC UA in the loop; SIMIT; NX MCD

| Fact | Marker | Source |
| --- | --- | --- |
| S7-1500 OPC UA server: the minimum publishing interval and minimum sampling interval are settings whose minimum **depends on the CPU type**; Siemens limit tables quoted for 1 s / 1 s. **A 10 ms minimum is not confirmed.** A server may revise a requested interval upward. | [snippet] | Siemens forum ca/en/post/1208870 ; assets.new.siemens.com simatic-plc-opc-ua-server-public.pdf ; reference.opcfoundation.org OPC-10000-4 5.13.1.2 |
| EPICS guidance for S7-1500 (e.g. 1516): start with **250 ms** intervals and grouping. | [snippet] | epics-modules.github.io/opcua/how-to/plc_configuration.html |
| Writes per second / write latency limits of the S7-1500 server: **no number found**. | (not found) | – |
| **OPC UA PubSub on S7-1500: not confirmed** (no source naming a firmware version). Known: OPC UA client from FW V2.6. | [snippet] | Siemens forum cn/en/post/993155 ; OPC UA client doc 109737901 |
| Measured precedent (not Siemens): Open Industry Project's EtherNet/IP link does "one write+read cycle every 20 ms"; its own PLC scans on a worker at the physics rate (60 Hz default, 60–1000 Hz), inputs latched before each fixed step. | [page] | Open-Industry-Project docs/technical-overview.md and src/plc/DEVICE-IO.md |
| **SIMIT** couples to PLCSIM Advanced through "a software interface of PLCSIM Advanced" (the PLCSIM Advanced coupling, needs PLCSIM Advanced ≥ V3.0); SIMIT also has OPC DA/UA and SHM (shared memory) couplings. | [snippet] | SCE 020-110 / 020-111 training docs; 109805252 SIMIT TCP/UDP coupling doc |
| **NX MCD** connects via "External Signal Configuration": OPC UA (from MCD V12.01), PLCSIM Advanced ("S7 communication through PLCSIM Advanced"), and SHM (same PC/VM only). Lab guides: variables mapped straight to PLC I/O modules may not exchange over OPC UA – declare them in a FB/DB. | [snippet] | SCE 150-006 MCD signal mapping (Siemens); i40.fh-aachen.de MCD courses; support.sw.siemens.com PL8735727 / Case_SHM.pdf |
| **realvirtual.io (Unity):** PLCSIM Advanced interface is Professional-only, uses a coupler exe (PLCSimAdvancedCoupler.exe ≥ 6.1.11) and a **shared-memory** bridge (added in 6.3.6); OPC UA client also Professional; Professional €1,250 net one-time per developer, no runtime fees; Unity licence extra. | [snippet] | doc.realvirtual.io/components-and-scripts/interfaces/plcsim-advanced ; Unity Asset Store listing 301340 |

## 5. Game engines: physics, ropes, OPC UA libraries

| Fact | Marker | Source |
| --- | --- | --- |
| Godot: Jolt built in since **4.4**; **4.6 made Jolt the default 3D engine for new projects** (existing projects keep their setting; "experimental" label dropped). The docs: the Jolt extension's own joint nodes (JoltHingeJoint3D …) are *not* in the module; some soft-limit joint properties of Godot's joints are unsupported; running on a separate thread is "experimental". Godot master reads version 4.9-dev today. | [page] docs source; [snippet] release | raw.githubusercontent.com/godotengine/godot-docs/master/tutorials/physics/using_jolt_physics.rst ; godotengine.org/releases/4.6 ; godot master version.py |
| Jolt (MIT) constraints: fixed, point, **distance (incl. springs)**, hinge, slider, cone, rack-and-pinion, gear, **pulley**, smooth spline **path**, swing-twist, 6-DOF, with motors; soft bodies with edge, bend, **Cosserat rod** and long-range attachment (tether) constraints; deterministic simulation. No dedicated "rope" constraint – a rope is a chain of bodies or a soft body. | [page] | raw.githubusercontent.com/jrouwe/JoltPhysics/master/README.md |
| Jolt JNI docs: rope can be a soft body (HelloSoftRope); two-body constraints do not work with soft bodies. | [snippet] | stephengold.github.io/jolt-jni-docs/…/softbody.html |
| Godot rope plugins: not researched. | – | – |
| Unity: ArticulationBody (reduced coordinates, PhysX 4.1, since 2020.1) for industrial chains; Obi Rope is particle/XPBD based (not joints); one user found ~6 Obi ropes too slow (anecdote). Unity Physics (DOTS) not researched. | [snippet] | unity.com blog "use articulation bodies…" ; Obi docs; discussions.unity.com |
| Unreal **Cable Component**: Verlet particles joined by distance constraints; collision **experimental**, sweeps per particle per substep, "greatly increases the cost"; SolverIterations / SubstepTime. Third-party "Runtime Advanced Cables" for UE 5.4–5.7. Chaos Cloth not researched. | [snippet] | dev.epicgames.com/documentation/…/cable-components-in-unreal-engine |
| OPC UA libraries: **open62541** (C) – **MPL-2.0**, can be combined with proprietary code, changes to its own files stay MPL; single-file distribution; a v1.4 server certified (Standard Server 2017 profile). | [page] | raw.githubusercontent.com/open62541/open62541/master/README.md |
| **OPC Foundation UA-.NETStandard is now MIT** (LICENSE: "MIT License, Copyright (c) 2005-2026, OPC Federation AISBL") – *not* the older GPL/RCL dual licence. | [page] | raw.githubusercontent.com/OPCFoundation/UA-.NETStandard/master/LICENSE and README |
| node-opcua (MIT) is what Open Industry Project uses in its Electron shell. | [page] | Open-Industry-Project DEVICE-IO.md |
| Godot + OPC UA: Open Industry Project once had an OIPComms GDExtension (open62541) per search; **today OIP is a browser app (three.js 0.187 + jolt-physics WASM)**, MIT, with Modbus TCP, OPC UA, EtherNet/IP, **S7 PUT/GET** (S7-1200/1500, port 102), SLMP, ADS links in its desktop app. No maintained Godot OPC UA GDExtension found. | [page] README/package.json; [snippet] GDExtension | Open-Industry-Project README, package.json, docs/technical-overview.md |
| Unreal OPC UA plugins: Titan Twin (open62541, UE 5.5–5.8, "Fab soon"), Frozen Projects UE5 OPC UA client (open62541) – status on Fab not confirmed. | [snippet] | forums.unrealengine.com t/2856590 ; frozen-projects.github.io |
| Unity OPC UA: realvirtual Professional; OPC Foundation .NET stack (MIT) usable directly. Prespective: no result found. | [snippet] / [page] | as above |

## 6. Input devices

| Fact | Marker | Source |
| --- | --- | --- |
| Browser **Gamepad API**: `gamepadconnected`/`gamepaddisconnected` events; read state by **polling `navigator.getGamepads()` each frame**; axes −1.0…1.0; only one known layout ("standard"), other devices come unmapped; `id` holds USB vendor/product in Firefox; can be blocked by a Permissions Policy. | [page] | raw.githubusercontent.com/mdn/content/main/files/en-us/web/api/gamepad_api/index.md, …/using_the_gamepad_api/index.md, …/navigator/getgamepads/index.md |
| Godot **4.5 uses SDL 3 for controllers on Windows/macOS/Linux**; its own code remains on Android, iOS and Web; wrong mappings fixed with a custom SDL mapping. | [snippet] | docs.godotengine.org/en/4.5/tutorials/inputs/controllers_gamepads_joysticks.html ; godotengine.org/article/dev-snapshot-godot-4-5-beta-2 |
| Generic USB joystick/button interface boards (e.g. APEM's, Core Electronics') are **HID-compliant, driverless** and show as game controllers. | [snippet] | rs-online.com 0126903 (APEM, "Fully USB V1.1/2.0 and HID compliant"); core-electronics.com.au |
| Spohn & Burkhardt: a potted USB module with analog + digital inputs to which "all Spohn + Burkhardt joysticks can be connected" – HID class **not confirmed**. Gessmann: **nothing found** on USB/HID. Industrial master controllers commonly have analog / CANopen / fieldbus outputs (my knowledge, not checked). | [snippet] / (not confirmed) | directindustry.com/prod/spohn-burkhardt-gmbh-co-kg/product-19819-2827149.html |
| USB HID polling: full-speed devices ask by `bInterval` (ms; 1 = 1 ms); the host may ignore it; Linux default 10 ms rounded to **8 ms (125 Hz)**; low-speed devices not below 8 ms; high-speed can poll below 1 ms. | [snippet] | wiki.archlinux.org/title/Mouse_polling_rate ; community.st.com thread 66554 |

## 7. Safety precedents (no writing to a real PLC by mistake)

| Fact | Marker | Source |
| --- | --- | --- |
| PLCSIM Advanced's TCP/IP "Local" mode keeps the virtual CPU off the real network; only the Virtual Switch bound to a physical NIC exposes it. This is the nearest thing to a built-in guard. | [snippet] | function manual via search |
| Siemens' standard cybersecurity text (PLCSIM / PLCSIM Advanced readmes): connect systems to an enterprise network or the Internet "only if and to the extent such a connection is necessary and only when appropriate security measures (e.g. firewalls and/or network segmentation) are in place". Manual V6.0 UPD1 has a section "Security for S7-PLCSIM Advanced" (2.4) – not read. **No Siemens text found that says "never connect a simulation to a real plant".** | [snippet] | s7plcsim_advanced_readme_en-US.pdf ; s7-plcsim_v5-4-sp8 readme |
| Simulated CPUs differ visibly from real ones in ways a tool can test: PLCSIM Advanced ignores OPC UA security (anonymous only). (Inference: a client could refuse a server that demands security / reports real hardware – not a documented feature.) | [snippet] + inference | see section 1 |
| Open Industry Project: the browser app cannot reach an external PLC at all – **only the desktop app connects** to real PLCs (a structural guard); S7 PUT/GET needs the CPU's PUT/GET permission (off by default); it refuses to treat an OPC UA *discovery server* as a PLC. No explicit "real PLC" warning found. | [page] | Open-Industry-Project README, DEVICE-IO.md |
| Factory I/O, Emulate3D, NX MCD, realvirtual: **no** "prevent writing to a real PLC" feature found. Emulate3D's slides: connection to a physical Logix controller *or* FactoryTalk Logix Echo (emulator); "must disconnect before downloading". Factory I/O's help only covers S7-1200/1500 protection settings needed to connect. | [snippet] | rockwellautomation.com ROKLive 2024/2025 decks; factoryio.helpscoutdocs.com article 9 |

## Open questions to settle on the owner's side (or with the Siemens manual)

1. The exact Runtime API calls for writing the input area and whether such writes survive the cycle (manual V7.0).
2. The smallest OPC UA publishing / sampling interval of the simulated S7-1500 and a measured write→react time.
3. Whether WinCC Unified's web client sends X-Frame-Options / CSP (decides "iframe beside the 3D view").
4. Licence class of WinCC Unified PC Runtime for simulation (sources disagree).
5. Whether OPC UA PubSub exists on S7-1500 (and in PLCSIM Advanced).
