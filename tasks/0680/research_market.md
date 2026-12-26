# 0680 market research notes (findings only)

Read 14 Dec 2026. **Every fact below is [snippet]** (web-search extract) unless marked otherwise: no vendor page could be

Names of machine builders, their customers and training providers are replaced by neutral words ("crane maker A", "a
contractor", "a training provider") – the brief allows makers of simulators and tools only (task 0680).
read. [search] = price from a third-party site. "Not public" = no price found.
Refused / unreachable hosts for page fetch: mevea.com, marinelink.com (DNS not allowed in this session); vendor sites
(kongsberg.com, cm-labs.com, [a page of the company named here], unity.com, siemens.com, rockwellautomation.com) were not fetched – search only.
**No source found gives a lead time for adding a new machine model to any product below.** Nothing here is a guess unless marked "(inference)".

## 1. Operator / crane / deck-machinery simulators

| Vendor / product | What it does | Class / certification | Price | Time to a new model | Source |
|---|---|---|---|---|---|
| Kongsberg K-Sim Offshore (crane, winch, DP bridge) | Offshore crane operator training, individual and team with bridge/deck/platform; 2014 an offshore contractor (an offshore contractor) order: two crane domes + DNV Class A DP bridge | DNV-certified; K-Sim family stated as certified to DNV-ST-0033; Class of the crane sim not stated; brochure also cites IMCA C 014 | not public (contract value not stated) | Not stated. an offshore contractor: contract 21 May 2014, delivery planned Sep 2015 (~16 months, whole system) | https://kongsberg.com/maritime/products/simulation/k-sim-offshore ; https://www.oilfieldtechnology.com/exploration/10072014/Kongsberg_Maritime_to_supply_offshore_heavy_lift_crane_simulator [snippet] |
| OSC AS (ex Offshore Simulator Centre, Ålesund) | Rig-crane and offshore/subsea crane sims in dome visualisation; winch sims; 2022 order from a marine contractor for a high-end crane simulator "based on real physics" for two installation vessels; 2013 a wind-turbine installer wind-turbine-lift crane sim | not stated in results | not public | not stated | https://www.marinelink.com/news/jan-de-nul-group-orders-crane-simulator-497054 ; https://offshorewind.biz/2013/08/13/norway-inwind-osc-develop-3d-offshore-crane-simulator [snippet] |
| CM Labs Vortex Studio / custom simulators / OEM Partnership Program | Physics engine + training sims; OEM engineering track (virtual prototyping), custom control replication, branded cabs; crane maker A offshore boom crane simulated with crane maker A's own controls; crane maker E partnership | not stated | not public | not stated ("designed to meet your goals and budget") | https://www.cm-labs.com/en/simulation-solutions/oem-partnership-program/oem-solutions-engineering/ ; [the maker's own page] ; https://www.cm-labs.com/en/simulation-solutions/custom-training-simulation-design/ [snippet] |
| Mevea (Finland) | Physics-based digital twin + training simulators: cranes, port, construction, mining; Pro platform with 3-DOF motion platform, 3-10 displays, real seat/controls, instructor station; crane maker A ship-crane simulator (crane maker A) used in DE, AT, IN, RU, FI | not stated | not public (contact sales) | FAQ has a "delivery time" question; answer not visible in snippet | https://mevea.com/ ; https://mevea.com/solutions/hardware/mevea-pro-simulator-platform/ ; [the maker's own page] [snippet] |
| crane maker A its own simulator (crane simulators, own) | Own simulators for maritime cranes (BOS 4200 etc.), mobile/crawler cranes, harbour cranes, portable its own simulator move; mobile-crane simulator made with Tenstar Simulation; real master-switch joysticks, seat | not stated | not public (local sales) | not stated | [the maker's own page] ; [the maker's own page] [snippet] |
| crane maker B | Own offshore mast-crane simulator (Singapore, adjustable to other crane maker B crane types); simulators at crane maker B's academy (400 t offshore mast crane, drill tower); a marine contractor sim uses real crane maker B chair + control system in a dome | not stated | not public | not stated | [the maker's own page] [snippet] |
| crane maker C (crane maker C) | VR training centre, real operating chair, offshore crane sims; VR claimed to save "days, if not weeks" of training time | not stated | not public | not stated | [the maker's own page] [snippet] |
| crane maker D VR1 (with a training provider) | VR trainers for offshore wind crane/lifting courses, 2024 | not stated | not public | not stated | https://hoistmagazine.com/?p=2190 [snippet] |
| Tenstar | Builds crane maker A's crane simulator | – | not public | not stated | crane maker A page above [snippet] |
| a deck-machinery maker, Wärtsilä/Transas, GRS, Serious Labs, Simlog | **No usable result** for crane/deck-machinery simulators – not covered, do not claim anything | – | – | – | – |

Price class: no price of any crane simulator was found. Only unrelated figure: Kongsberg Singapore boat-handling simulators
$15.4 M (not a crane sim, not a price for one) [snippet]. Do not use for sizing.

## 2. Virtual commissioning / digital twin tools (PLC link)

| Tool | Does | PLC links found | Price | Operator training? | Source |
|---|---|---|---|---|---|
| Siemens NX MCD + SIMIT + PLCSIM Advanced | Physics/kinematic model (MCD) + signal/behaviour model (SIMIT) + virtual S7-1500; "digital twin" of machine | S7 comm, OPC UA, Softbus; PLCSIM Advanced runs original PLC code | MCD, SIMIT not public. PLCSIM Advanced: 2,500 EUR per instance (2016 slide, old); V5.0 floating licence 46,812 SEK ex VAT at one reseller [search]. Siemens shop lists V6.0 floating as "phase-out since 01/01/2025" in one listing, active in another – inconsistent, check | One Siemens Japan doc says it makes operator training possible (single brief source) | https://assets.new.siemens.com/siemens/assets/api/uuid:e1b64bd9-9b58-4777-b504-74ee6b287d9d/version:1568955313/virtual-commissioning.pdf ; https://mall.industry.siemens.com/mall/en/us/Catalog/Product/6ES78231FE050YA5 ; https://uk.rs-online.com/web/p/software/2674826 [snippet] |
| Siemens Process Simulate | Robot cells / lines (alternative to MCD) | via PLCSIM Advanced / OPC UA (inference from "alternative to MCD") | "X Robotics Advanced" $4,357 per month on US page | not mentioned | https://plm.sw.siemens.com/en-US/tecnomatix/products/process-simulate-x-robotics-advanced [snippet] |
| Rockwell Emulate3D + Logix Echo | Factory-scale 3D emulation; PLC-driven test scenarios, fault injection | Logix Echo emulates ControlLogix/CompactLogix 5580/5380; co-sim over CIP Class 1 (Rockwell PLCs only; no Siemens) | not public; 14 perpetual + 6 subscription licence types; $299 intro workshop (date unclear) | not mentioned | https://rockwellautomation.com/en-us/products/software/factorytalk/designsuite/emulate.html ; https://www.rockwellautomation.com/content/dam/rockwell-automation/documents/pdf/events/roklive-emea-2025/digital-engineering-summit/what-is-new-in-emulate3d-2025.pdf [snippet] |
| Visual Components | Factory/cell simulation | Native Siemens S7 incl. S7-PLCSIM, **Premium tier only**; OPC UA unconfirmed | not public (G2) | not mentioned | https://industry-asia-pacific.com/news/27756-siemens-s7-plc-connectivity-only-available-in-visual-components-premium ; https://www.g2.com/products/visual-components/pricing [snippet] |
| realvirtual.io (Unity plugin) | VC in Unity; a drives maker case, vendor-claimed 70 % less commissioning time | PLCSIM Advanced, SIMIT, TwinCAT, OPC UA, MQTT, Modbus TCP, ADS | free Starter (incl. S7 interface) on Asset Store; paid per concurrent developer, price not public; needs Unity licence | training not claimed in snippets | https://realvirtual.io/en/virtuelle-inbetriebnahme/ ; [the maker's own page] [snippet] |
| Prespective (Unity plugin; spelling per paper) | Digital twin of a tunnel in Unity with virtual PLC (TwinCAT); paper says operator training is also possible | PLC signals via plugin | not public | paper mentions it | https://arxiv.org/pdf/2107.12108v2 [snippet] |
| Unity Industry | Engine for the above | via plugins | from $4,950 / seat / year list; separate internal-deployment fee per app (e.g. $7,500 for 101-500 internal users); runtime distribution terms need sales | – | https://unity.com/products ; https://support.unity.com/hc/en-us/articles/51729229938964-Internal-deployment-add-on-fee [snippet] |
| Factory I/O (Real Games) | Educational PLC trainer scenes | S7-PLCSIM driver (user report: set-up not trivial) | $129-$329 per one third-party site [search] | training of PLC programmers, not machine operators (inference) | https://plcprogramming.io/comparisons/factory-io-vs-siemens-plcsim [search] |
| NVIDIA Omniverse / Isaac / "Mega" blueprint | OpenUSD robot-fleet digital twins, sensor sim | VDA5050 fleet interface; no PLC link or operator training in results | not public | no | https://blogs.nvidia.com/blog/mega-omniverse-blueprint [snippet] |
| machineering iPhysics, ISG virtuos, Simumatik, Mevea-as-VC, Ansys | **Nothing usable found** (search returned only Siemens). Not covered. | – | – | – | – |

## 3. Game-engine service builders ("CAD to simulator")

- No published project time or price from any service company found. Program-Ace (Unity/Unreal) and CM Labs custom design both
  "quote on request" [snippet] https://program-ace.com/?p=2200 ; https://www.cm-labs.com/en/custom-services/
- Tool speed, vendor claim: a a sensor maker CAD model became a usable Unity prefab in ~15 min; Unity Asset Transformer cut one
  model from 29 M to 2.7 M triangles. Caveat from same source: part numbers/BOM/revision often lost in conversion [snippet]
  [the maker's own page]
- Unity's own training pitch: "interactive 3D training ... without simulation teams" (no figures read)
  https://unity.com/blog/interactive-3d-training-unity-studio-without-simulation-teams [snippet]
- The one concrete figure: a lone developer report of "a little over a week" for an unspecified build – not usable as evidence.

## 4. Positioning (judgement, marked as such)

The sources show two camps: (a) certified, motion-platform, physics-deep operator simulators (Kongsberg, OSC, Mevea, CM Labs,
OEM-own crane maker A/crane maker B) sold per machine class, quote-based, built over months (only an offshore contractor's ~16 months is known); and
(b) VC tools that run the real PLC (Siemens MCD+PLCSIM Advanced, Emulate3D, Visual Components Premium, realvirtual.io) aimed
at engineers, not at operators. No source shows anyone offering "the customer's own CAD, photo-real, real PLC program, in
days, for operator familiarisation". (inference: that gap exists; absence from search snippets is not proof.)
Closest competitors: **CM Labs** (custom sim + OEM control replication + crane maker A's own precedent), **Mevea** (crane digital
twins, crane maker A), **realvirtual.io on Unity** (same PLCSIM Advanced link, cheap, but engineer-oriented and Unity-based).
What the fresing idea would not do: motion platform, DNV-ST-0033 / IMCA certification, deep rope/load/sea physics
validated per machine, instructor station and scoring, large reference base. Also note PLCSIM Advanced licence status
(phase-out flag, per-instance cost) is a dependency to check with Siemens.

## Summary (15 lines)
1. No crane/deck-machinery simulator price found anywhere; all "not public" [snippet].
2. No quote of weeks/months to add a new machine model found for any vendor [snippet].
3. Only timing datum: Kongsberg (for an offshore contractor) crane sim, contract May 2014, delivery Sep 2015 (~16 months) [snippet].
4. Kongsberg K-Sim family DNV-ST-0033 certified; crane sim's class not stated [snippet].
5. CM Labs has custom/OEM sims incl. crane maker A offshore crane with real the maker's own controls [snippet].
6. Mevea: crane digital twins, 3-DOF platforms, crane maker A ship-crane sim in 5 countries; price not public [snippet].
7. crane maker A (its own simulator, with Tenstar) and crane maker B run own simulators; crane maker C, crane maker D VR trainers [snippet].
8. OSC AS: a marine contractor 2022 "real physics" crane sim order; no price [snippet].
9. Siemens MCD+SIMIT+PLCSIM Advanced is the standard VC stack; PLCSIM Adv. 2,500 EUR/instance (2016) [snippet]; V6 phase-out flag unclear.
10. Visual Components: S7-PLCSIM link only in Premium; Emulate3D/Logix Echo only Rockwell PLCs [snippet].
11. realvirtual.io (Unity) links PLCSIM Advanced/OPC UA; free starter; Unity Industry $4,950/seat/yr [snippet].
12. Factory I/O $129-329 [search] – education, not machine operators.
13. Game-engine service firms publish no time/price; CAD import itself is minutes with tooling [snippet].
14. Gap "customer CAD + real PLC + photo-real + days" not seen in any source (inference).
15. Missing: certification, motion, validated physics, instructor tools; iPhysics/virtuos/Simumatik/Wärtsilä/GRS/Serious Labs/Simlog not covered.
