# Task 0680 – research notes: kinds of operator training, and what standards ask of a simulator

Research helper notes, 14 Dec 2026. Findings only, and **not legal advice**. All dates read = 14 Dec 2026.

Names of machine builders, their customers and training providers are replaced by neutral words ("crane maker A", "a
contractor", "a training provider") – the brief allows makers of simulators and tools only (task 0680).
Markers: **[page]** = I read the source page itself; **[snippet]** = only a web-search result extract (the
search tool's summary of it). Most of these notes are **[snippet]**, because the publishers' sites were refused.
None of the standards' full texts was read (DNV-ST-0033, STCW Code, OPITO, NORSOK R-003, API RP 2D-2, IMCA C 014,
DGUV texts). Treat every clause wording below as "as quoted in a snippet". Check it against the text before
anyone relies on it.

**Hosts refused / not reached:** dnv.com, rules.dnv.com, kongsberg.com, imo.org, opito.com, standard.no,
offshorenorge.no, api.org, publikationen.dguv.de, eur-lex.europa.eu, legislation.gov.uk, law.cornell.edu,
law.resource.org, docplayer.net, marinelog.com, ajot.com, globalspec, wikipedia, archive.org (proxy: host not
allowed). iso.org gave HTTP 403. hse.gov.uk could be reached, but RR43 gave 404 at the URL I tried.

---

## 1. DNV-ST-0033 "Maritime simulator systems"

| Point | Finding | Source |
|---|---|---|
| Current edition | DNV published a revision in **late August 2025**. It "refines class definitions", "expands simulation requirements", "clarifies classification pathways … including Class A and D" and "introduces terminology for virtual reality (VR), synthetic environments and mixed reality". One article also says it "aligns with ISO 5476" (only one source says this). | dnv.com/news/2025/dnv-revises-maritime-simulator-standard-… ; marinelink.com/news/dnv-updates-simulator-standard-evolving-529411 ; ship.energy/information/dnv-maritime-simulator-standard-revision-training-vr-alternative-fuels/ **[snippet]** |
| Older editions in use | Certificates still cite May 2019, June 2020, June 2021 and Aug 2023 (GlobalSpec lists Aug 2023 as "most current"). | standards.globalspec.com/std/14626353/dnv-st-0033 ; Kongsberg certificate PDFs **[snippet]** |
| ISO 5476, checked | ISO 5476:2023 is "Ships and marine technology – Virtual reality and simulation training systems for **lifesaving appliances** and arrangements": VR or simulators in place of live drills with lifesaving appliances. It is **not** a general simulator standard. So the "aligns with ISO 5476" link is probably about VR terms and lifesaving training only (my reading). | iso.org/standard/81302.html ; afnor boutique **[snippet]** |
| Classes | **A** full mission (advanced manoeuvring in restricted waters, for bridge). **B** multi-task (the whole range of bridge operations except advanced manoeuvring in restricted waters). **C** limited task (e.g. instruments / blind navigation and collision avoidance). **S** special tasks, with performance "defined on a case by case basis". **D** added in 2021: used to certify **cloud-based** solutions (Force SimFlex Cloud and Kongsberg K-Sim Navigation Cloud are certified Class D). These wordings come from the 2019 edition and secondary papers. The 2025 wording was not seen. | docplayer copy of DNVGL-ST-0033 (2019), via search ; marinelog.com ; kongsberg k-sim-navigation-cloud-2025.04.01.pdf **[snippet]** |
| Function areas | Bridge operation, machinery (engine) operation, radio communication, cargo handling (liquid and dry), dynamic positioning, safety and security, VTS. Kongsberg sells a "Class A" offshore bridge set up as an aft bridge for **anchor handling** (as a bridge function). **Offshore crane, ROV and winch as their own ST-0033 function areas: not found.** Kongsberg says its crane simulator is "Certified by DNV", but no area or class was given. | papers citing the standard (PMC8182365 and others) ; k-sim-offshore brochure 2026 ; kongsberg.com k-sim-offshore **[snippet]** |
| Out of scope | Reliability of equipment / software (redundancy, environmental testing, maintenance) is not covered. The 2014 edition named crisis management, oil spill and mobile offshore unit training as outside its scope. | globalspec listing ; search summary of the 2014 edition **[snippet]** |
| What it asks of the simulated functions | The standard gives "criteria for the simulated functions, the equipment and the environment" needed for the tasks, to ensure "an appropriate level of physical and behavioural realism" (it mirrors STCW A-I/12, section 2 below). Per-class requirement tables for each function: **not read**. | dnv.com services page ; globalspec **[snippet]** |
| Instructor / assessor station (2019 text) | Simulators for mandatory training and examination "shall include instructor and assessor facilities where exercises may be controlled". It "shall be possible to replay a full exercise showing the actions performed by the learners", also "in time other than real time (slow motion and rapid speed)". The facilities "shall include possibilities to set up a scoring or grading method". They "should" allow the exercise to be set to any point of the replay and the learner to start again from there. A note says that with real equipment connected, not all data may play back in one application. **Freeze and fault injection as ST-0033 clauses: not found** (vendors and centres offer them, e.g. failures started from the instructor console). | docplayer 2019 copy via search ; star-center.com Facility.Description.pdf **[snippet]** |
| Certification route | A **manufacturer** can get a **Statement of Compliance** for a simulator model. A **training provider** that owns a compliant simulator applies for a **product certificate "Maritime simulator"**, which states the **function area and the class**. DNV says this verifies compliance with STCW 78 as amended and ST-0033. The standard is free to download from DNV Rules & Standards. | dnv.com/services/certification-of-maritime-simulator-systems ; tnlcom.gr Statement of Compliance PDF **[snippet]** |
| VR / MR / desktop | The 2025 revision adds terms for VR, synthetic environments and mixed reality, and Class D covers cloud delivery. What it allows a VR or desktop set-up to be certified for: **not found**. | as above **[snippet]** |

## 2. STCW (IMO, 1978 as amended): Regulation I/12, Section A-I/12, B-I/12

- **When the standards apply (Reg. I/12):** to (1) **mandatory simulator-based training**, (2) **assessment of
  competence** on a simulator, and (3) **demonstration of continued proficiency** on a simulator. **[snippet]**
  1library.net STCW Reg. I/12 copy ; 46 CFR §10.411 (law.cornell.edu) ; Council of the EU ST-15330-2026.
  Radar/ARPA and ECDIS simulator training are the classic mandatory cases. STCW.7/Circ.10 says ECDIS simulators must
  meet A-I/12. **[snippet]** wwwcdn.imo.org STCW7 Circulars/10.pdf ; tc.canada.ca TP 4958.
- **A-I/12 Part 1 (training simulators), quoted items:** ".2 be capable of simulating the operating capabilities of
  shipboard equipment concerned, to a level of **physical realism** appropriate to training objectives, and include
  the capabilities, **limitations and possible errors** of such equipment"; ".6 permit an instructor to **control,
  monitor and record** exercises for the effective debriefing of trainees". The other items named in snippets:
  suitable for the selected objectives and tasks, sufficient **behavioural realism**, a **controlled operating
  environment** (wording cut off), an interface through which the trainee works with the equipment. **[snippet]**
  data.consilium.europa.eu ST-15330-2026 ; pfri.uniri.hr STCW.CONF.2/DC.2 ; amsa.gov.au MT02 ; hrcak.srce.hr/file/10426.
- **Part 2 (assessment simulators):** the same items, with "assessor" in place of "instructor", plus realism enough
  for the candidate to *show* the skills. **[snippet]** same sources.
- **Procedures (A-I/12 para. 7 and on):** brief trainees on the objectives first. In assessment, take normal
  procedures and the behavioural interaction with other candidates and with staff into account. Use scoring
  methods with care until they are validated. The main test is whether the candidate does the task safely and
  effectively to the assessor's satisfaction. IMO Model Course 6.10 (train the simulator trainer and assessor):
  every exercise has a briefing and planning session before it and a debriefing after it. **[snippet]** search
  summary of A-I/12 ; maredu.hcg.gr Model course 6.09/6.10.
- **Who approves:** the Party's maritime administration, i.e. the administration that issues the certificates. For
  example, the Netherlands Shipping Inspectorate recognises simulators under Reg. I/12, and the US does it through
  46 CFR §10.411. Simulators installed before 1 Feb 2002 are exempt in the US if they meet the assessment
  objectives. **[snippet]** tenderned.nl guideline ; 46 CFR §10.411. A DNV certificate is evidence for that
  administration, not the approval itself (DNV only says it "verifies compliance"). **[snippet]**
- **Under review:** at HTW 12 (22–27 Feb 2026) the comprehensive STCW review moved to phase 2 (drafting). Simulator
  training is a core topic. A proposal would let **up to 3 months** of sea service be replaced by an approved
  simulator programme run to A-I/12. Its details (which simulators, what ratio) are expected when the review
  resumes in **spring 2027**. IMO papers say A-I/12 has no standards for some modern (immersive) simulator types and
  does not clearly cover non-mandatory training. Nothing is adopted yet. **[snippet]** dnv.com/news/2026/imo-…-htw-12 ;
  nautinst.org IMO STCW review ; data.consilium.europa.eu WK-14960-2025 ; imu.edu.in HTW 11-WP.4.
- **Offshore crane operation in STCW: not found.** STCW sets the standards for seafarers' certificates (deck,
  engine, radio and so on). No snippet showed a crane-operator competence in it. Crane operators fall under the
  schemes in section 3. This is an inference from what was not found.

## 3. Offshore crane operator schemes, and what they allow on a simulator

| Scheme | What it is | Simulator use | Source |
|---|---|---|---|
| **OPITO OCO** (UK and worldwide) | Stage 1 introductory: 40 guided learning hours, about 30 % theory / 70 % practical. Stage 2 training and assessment. Stage 3 competence assessment (fixed, floating, vessel subsea lifting): about 8 h, needs a full valid **logbook** of workplace hours (one third-party logbook says ≥ 50 h of crane operation, unverified). | A provider says Stage 2 practical work is done "in both a Simulator and a crane". Providers run the Stage 3 **re-assessment** "on a state of the art simulator" (a training provider, a training provider). Whether simulator hours count in the logbook: **not found**. | opito.com standards library pages ; edumaritime.net ; [a page of the company named here] ; [a page of the company named here] ; scribd logbook **[snippet]** |
| **Norway** (G5 offshore crane, G20 knuckle boom / hydraulic crane; NORSOK R-003; training plans under Havtil, formerly Ptil) | G5 = theory + G20 fixed crane + offshore crane theory + **simulator module P-4.1** + approved practical hours on an installation. G20 course about 16 h "according to training plan NORSOK R-003". | **Simulator counts:** P-4.1 = 40 h (5 days) on a simulated G5 crane, which "corresponds to 75 hours" of offshore crane operation in the P-4.1 plan. Re-training simulator module P-4.1.1 is 3 days. (This is the clearest case found of simulator time officially credited.) | kompetansebedriften.no G5 ; [a page of the company named here] G5 P-4.1 ; pni.no G20 ; [a page of the company named here] **[snippet]** |
| **US: API RP 2D / RP 2D-2** | RP 2D (7th ed.) says crane operators shall meet the qualified-operator requirements of its §8.2 and **API 2D-2** (training for offshore pedestal-crane riggers, operators, inspectors, 1st ed.). | A **ballot draft** of 2D-2 says that where a crane simulator is used for hands-on proficiency, it "shall be able to" do listed things, including "**crane/rigging malfunctions** to challenge operator". A provider's operator course needs "operation of an Offshore Crane and/or Simulator". The final wording of 2D-2 was not seen. | api.org/products-and-services/training/offshore-crane ; studylib RP 2D-2 ballot draft ; atcoffshore.com **[snippet]** |
| **UK law: LOLER 1998** | Reg. 8(1)(a): every lifting operation "properly planned by a competent person". 8(1)(b): appropriately supervised. LOLER applies wherever lifting takes place on an installation. The HSE KP2 page points to Step Change's lifting guidelines for competence requirements. | No simulator rule in LOLER (none seen). HSE funded a training simulator for offshore crane operators in the late 1990s (RR43), for normal and dangerous conditions, and to assess reactions to emergencies. | hse.gov.uk/offshore/kp2audit.htm **[page]** ; hse.gov.uk RR43 **[snippet]** |
| **Australia (NOPSEMA)** | The facility operator is responsible for making sure a crane operator is competent. Training certificates support that system, they do not replace it. Recognised: API RP 2D-2, the HSE-published OMHEC standard 03-2003, OPITO stages 1–3, IMCA C 014. | Through IMCA C 014 (below). | nopsema.gov.au A208207.pdf **[snippet]** |
| **IMCA C 014** "Guidance on the use of simulators" | Rev. 4.2, April 2024 (layout only, content as 4.1 of Jan 2020). **Appendix D: offshore crane simulators** (added in Rev. 2, June 2012), plus appendices on ROV, diving and DP. Covers simulators for training and **competence assessment**. Says simulators are common for equipment **familiarisation** and emergency drills, that "the level of realism … will directly impact the effectiveness", and recommends blended training. The crane appendix's fidelity levels: **not read**. | IMCA **G014** interim approval scheme (Rev. 0.1, Aug 2025): only **ROV** simulators can be approved today (R028: "Class A" ROV simulator = high-fidelity, fully immersive). DP, diving and survey are planned. **No crane approval found.** | imca-int.com technical library ; IMCA guidance register 2025 ; imca-int.com news 10 Jun 2025 ; offshore-mag.com OTC 2015 **[snippet]** |

**Onshore, briefly**
- **ISO 9926-1:1990** "Cranes – Training of drivers – Part 1: General", confirmed in 2025. It sets minimum training
  for basic skills and does **not** specify how to evaluate trainees. Simulators: none seen in its preview.
  **[snippet]** iso.org/standard/17812.html ; ansi webstore preview.
- **Germany:** **DGUV Grundsatz 309-003** (selection, instruction and proof of competence of crane operators; 2013,
  reprinted 2019, formerly BGG 921). **DGUV FBHL-019** (1 Sep 2021), "Einsatz von Simulationssystemen zur
  Qualifizierung der Bediener/innen ausgewählter mobiler Arbeitsmittel": its scope includes forklifts, MEWPs,
  telehandlers and **cranes**, and it "indicates which parts of classic training could be substituted by simulator
  training". A DGUV talk (2023) says simulators can partly cover practice, e.g. hazard recognition and getting to
  know the safety devices, with limits. **[snippet]** publikationen.dguv.de articles 3832, 45.
- **EU:** Directive 2009/104/EC (work equipment). Art. 8: information and, where needed, written instructions,
  including foreseeable abnormal situations. Art. 9: workers using the equipment get "adequate training" on its
  risks, and repairers get adequate specific training. No word on simulators. **[snippet]** osha.europa.eu ;
  lawplayer.com/eu/act/32009L0104.

## 4. Other machine operators

- **CNC machine operators:** **no standard for simulator-based training found.** What exists is vendor training
  tools: Siemens SINUMERIK "Run MyVirtual Machine" (classroom virtual machine, same interface as the control) and
  HELLER "Tokn" (a miniature 5-axis machine plus a 3D digital twin, used in apprenticeships). Whether German IHK or
  EU vocational schemes credit simulator time: **not found**. **[snippet]** siemens.com (heller-tokn, run-myvirtual-machine).
- **Winch / tensioner / cable-lay operators:** **no standard or certification found.** There are vessel-specific
  projects: Tree C is building a simulator for a marine contractor's cable-lay vessel *the contractor's cable-lay vessel*, and Makai has a
  cable-installation simulator (with a cable company) and an office cable-lay simulator course. Kongsberg's offshore simulator
  has winch controls and an anchor-handling (winch operator) set-up under DNV Class A as a bridge function.
  a winch maker's winch operator programme runs on the real winch. So this is company-internal or vendor
  familiarisation, as expected. **[snippet]** marinelink.com a marine contractor CLV ; oceannews.com Tree C ;
  marinetechnologynews.com Makai ; k-sim-offshore brochure 2026 ; [a page of the company named here] operator-training-programme.pdf.

## 5. Training kind × what it asks of a simulator

| | **Familiarisation** (learn the panel, the parts, the order of steps) | **Procedure training** (a whole job, with faults and weather) | **Assessment / certified training** (counts for a certificate, or replaces hours) |
|---|---|---|---|
| Who sets the bar | The employer, under general duties (EU 2009/104 Art. 8/9: adequate information and training) | The employer / contractor; guidance such as IMCA C 014 | A regulator or scheme: flag administration (STCW I/12), Havtil (G5 P-4.1), OPITO, API 2D-2, DNV-ST-0033 certificate as evidence |
| Motion / physics realism | Low: right parts, ranges, order of movements | Medium: loads, limits and responses must behave right ("behavioural realism") | High and **stated**: physical realism "appropriate to training objectives", including the equipment's **limitations and possible errors** (A-I/12 .2); a class (A/B/C/D/S) per function (ST-0033) |
| Real controls | Not required (a picture or a desktop is fine) | Helps; the layout should match | Usually the real or a replica console; the class decides (full mission vs limited task). The rule for VR/MR in the 2025 edition was not seen |
| Instructor station | Not needed | Useful: start, stop, set the scenario | **Required:** "control, monitor and record" (A-I/12 .6); instructor and assessor facilities (ST-0033) |
| Faults | Optional | Core: equipment faults and malfunctions | Required in practice: "possible errors" (STCW); "crane/rigging malfunctions" (API 2D-2 draft) |
| Logging / replay | Optional | Useful for the debrief | **Required:** record for debriefing (STCW); full replay, slow and fast, scoring set-up (ST-0033 2019) |
| Approval | None | None (company procedure) | Approval of the course or simulator by the administration or scheme; DNV product certificate per function area and class; the IMCA scheme today covers ROV only |

Sources: as cited in sections 1–4 (all **[snippet]** except LOLER Reg. 8 **[page]**). The "Familiarisation" and
"Procedure" columns are my summary of IMCA C 014's description and of the absence of rules. No standard defines
these three tiers in these words.

## 6. In plain words: where a "customer's CAD → familiarisation simulator in days" product fits

(Not legal advice. This is a reading of the sources above, made from snippets.)

- **It fits** at the **familiarisation** level and the lower end of **procedure training**: new crew learn which
  lever moves what, the reach and limits of a crane, winch or tensioner, the order of steps of a job, before they
  touch the real machine. No standard regulates this. The employer's general duty to inform and train
  (EU 2009/104 Art. 8/9) is what it supports. Accurate geometry and motion from the customer's own CAD is a real
  advantage here, and it is exactly the case for one-off machines (cable-lay spreads, special winches, CNC cells)
  where no vendor simulator exists.
- **It must stop** before anything that **counts towards a certificate or replaces hours or an assessment**: STCW
  mandatory training or assessment, OPITO stages, Norway's G5 P-4.1 simulator module, API 2D-2 hands-on proficiency,
  DGUV parts substituted by a simulator. Those need a simulator **approved** by the administration or scheme (often
  backed by a DNV-ST-0033 certificate for a function area and class) and, in practice, validated physics with the
  equipment's limits and errors, an instructor/assessor station that controls, monitors and records, fault
  injection, replay with scoring, and a training centre with qualified instructors (IMO Model Course 6.10).
- **The honest label** is "familiarisation / pre-training aid, not an approved or certified simulator". Never say
  it gives competence or counts towards a certificate. Watch two moving things: the STCW review (simulator credit
  for sea time, details in 2027) and IMCA's G014 approval scheme (ROV now; DP, diving and survey later).
- **Not found / open:** the ST-0033 2025 per-class tables; whether ST-0033 has a crane function area; the text of
  IMCA C 014 Appendix D; the final API 2D-2 simulator clause; DGUV FBHL-019's crane-specific conditions; any
  CNC or winch/tensioner simulator standard.
