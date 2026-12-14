# Research: open file formats that could carry a machine into an operator simulator in a game engine

All sources were read on **14 Dec 2026**. Each fact is marked:
- **read**: I fetched and read the source file myself (raw GitHub file or PyPI JSON).
- **snippet**: I saw it only in a web-search result summary. The publisher sites themselves were not reachable from this machine.
- **from memory, not checked**: not confirmed by any source today.

---

## 1. OpenUSD + UsdPhysics

Source A: https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/pxr/usd/usdPhysics/schema.usda (read)
Source A2: the same file on branch `dev` (read). It has the same 17 classes. The only differences are in doc text (the MassAPI doc is longer) and includes.

**Schemas in UsdPhysics (Source A, read).** The full class list:
- PhysicsScene, which holds gravityDirection and gravityMagnitude.
- **PhysicsRigidBodyAPI**: rigidBodyEnabled, kinematicEnabled, simulationOwner, velocity, angularVelocity.
- PhysicsMassAPI.
- **PhysicsCollisionAPI**: collisionEnabled.
- PhysicsMeshCollisionAPI.
- PhysicsMaterialAPI: friction, restitution, density.
- PhysicsCollisionGroup and PhysicsFilteredPairsAPI.
- **PhysicsJoint**: body0, body1, localPos0/1, localRot0/1, jointEnabled, collisionEnabled, excludeFromArticulation, breakForce, breakTorque.
- **PhysicsRevoluteJoint**: axis X/Y/Z, `lowerLimit` / `upperLimit`. The doc says "Units: degrees. -inf means not limited".
- **PhysicsPrismaticJoint**: axis, lowerLimit, upperLimit.
- PhysicsSphericalJoint: cone limits.
- PhysicsDistanceJoint: min and max distance.
- **PhysicsFixedJoint**.
- **PhysicsLimitAPI**: multipleApply, `low` / `high` per degree of freedom.
- **PhysicsDriveAPI**: multipleApply per axis ("transX" … "rotZ", "linear", "angular"). Its attributes are `type` (force / acceleration), `maxForce`, `targetPosition`, `targetVelocity`, `damping` and `stiffness`. The doc: "Each drive is an implicit force-limited damped spring: Force or acceleration = stiffness * (targetPosition - position) + damping * (targetVelocity - velocity)". Target velocity is in "distance/second" or "degrees/second".
- **PhysicsArticulationRootAPI**: "marks the subtree rooted here for inclusion in one or more reduced coordinate articulations".

**Units and up axis.**
- `kilogramsPerUnit` is stage metadata defined in usdPhysics. The doc says "linear unit of measure as kilograms per encoded unit" (Source A, read; the wording is Pixar's).
- `metersPerUnit` ("meters per encoded unit") and `upAxis` ("Y" or "Z") are stage metadata in usdGeom. Source: https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/pxr/usd/usdGeom/schema.usda (read).

**No coupling of several joints in UsdPhysics.**
- Neither the release nor the dev schema contains "mimic", "gear" or any coupling between joints (grep of A and A2, read).
- **PhysxMimicJointAPI is NVIDIA's PhysX schema (PhysxSchema), not UsdPhysics** (snippets):
  - It is "Applied to a Physics Joint that must be part of an articulation".
  - It has a `gearing` coefficient, an `offset`, and a relationship to "The joint that shall be mimicked".
  - It is multi-apply per axis (rotX…transZ).
  - Sources: https://docs.omniverse.nvidia.com/kit/docs/omni_usd_schema_physics/106.1/class_physx_schema_physx_mimic_joint_a_p_i.html and https://nvidia.github.io/simready-foundation/latest/rules_and_reqs/physics_bodies/physics_driven_joints/requirements/mimic-api-check.html (snippet).
  - The exact formula (follower = gearing × reference + offset) is from memory, not checked.
- A machine "function" that moves several joints along one curve, with windows and easing, is not in USD. Two ways to carry it:
  - as custom attributes or customData (from memory, not checked that any engine reads them);
  - as baked time samples.

**Instancing.**
- `instanceable` is a prim metadatum: "If `instanceable = true` on a prim…". Source: https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/docs/glossary.rst (read).
- **PointInstancer** "Encodes vectorized instancing of multiple, potentially animated, prototypes … designed to scale to billions of instances". It stores position, orientation and scale per instance (usdGeom schema.usda, read).

**Licence.**
- The OpenUSD LICENSE.txt says: "The Tomorrow Open Source Technology License 1.0 differs from the original Apache License 2.0 in the following manner. Section 6 ("Trademarks") is different." Source: https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/LICENSE.txt (read).
- PyPI gives the licence as `LicenseRef-TOST-1.0` (read).

**Latest version.**
- **usd-core 26.11**, uploaded 2026-10-21. Before it: 26.8 (2026-07-20), 26.5 (2026-04-24), 26.3 (2026-02-24). Source: https://pypi.org/pypi/usd-core/json (read).
- The CHANGELOG on branch `release` shows `[26.08] - 2026-07-20` at the top (read). That branch's changelog is behind PyPI.

**AOUSD Core Specification (snippet).**
- AOUSD announced "Core Specification 1.0" on 17 Dec 2025, after two ballots.
- A March 2026 press release speaks of its "recent landmark ratification".
- The spec covers grammar and data types, composition and value resolution, and documents existing behaviour.
- A "1.1 fast follow is planned for 2026" (animation splines, path expressions).
- Physics is not part of Core 1.0. This is a reading of the snippet's scope list, not stated outright.
- Sources: https://www.linuxfoundation.org/press/alliance-for-openusd-announces-core-specification-1.0-the-universal-language-for-building-3d-worlds , https://www.linuxfoundation.org/press/aousd_prmarch2026 , https://forum.aousd.org/t/core-spec-1-0-is-here/2796 (snippet).

**Other USD facts (from memory, not checked):**
- USD stores animation as time samples on any attribute.
- UsdSkel gives skinning and blend shapes, so a baked cable shape could be stored.
- Prim paths (`/Machine/Boom/Cylinder_1`) are the stable ids.
- USD has no PLC tag schema and no video texture.

## 2. glTF 2.0

Source B: https://raw.githubusercontent.com/KhronosGroup/glTF/main/specification/2.0/Specification.adoc (read)

**What the base spec holds (B, read):**
- It has scenes, nodes (a hierarchy with TRS or matrix), meshes, skins, morph targets, animations, cameras and materials.
- Coordinates and units: "glTF uses a right-handed coordinate system." "glTF defines +Y as up; the front side of a glTF asset faces +Z". "The units for all linear distances are meters." "All angles are in radians."
- Materials: "glTF uses the metallic-roughness material model" (`pbrMetallicRoughness`).
- Cameras: "perspective" or "orthographic".
- Extra data: "Any glTF object MAY have an `extras` property to store arbitrary application-specific data."
- Ids: names "are not guaranteed to be unique … names are not suitable for deterministic referencing". The only ids are array indices, so glTF has no stable part ids by itself.
- glTF is ISO/IEC 12113:2022 (from memory, not checked).

**Extension status, from the registry** https://raw.githubusercontent.com/KhronosGroup/glTF/main/extensions/README.md (read):

| Extension | Status in the registry today |
| --- | --- |
| EXT_mesh_gpu_instancing | **Ratified** (listed under "Ratified Khronos Extensions"; its README says "Complete, Ratified by the Khronos Group", read) |
| KHR_animation_pointer | **Ratified** (README: "Complete, Ratified by the Khronos Group", read) |
| KHR_interactivity | **Ratified** (Specification.adoc: "Complete, Ratified by the Khronos Group", read) |
| KHR_node_visibility | **Ratified** (README "Complete, Ratified", read). KHR_node_hoverability and KHR_node_selectability are ratified too. |
| KHR_lights_punctual | **Ratified** (read) |
| KHR_physics_rigid_bodies | **"Review Draft"**, PR #2424 (read) |
| KHR_collision_shapes | **"Review Draft"**, PR #2370 (read). |
| KHR_implicit_shapes | Not in the registry any more. Its draft README in the working repo says "Release Candidate" (read, https://raw.githubusercontent.com/eoineoineoin/glTF_Physics/master/extensions/2.0/Khronos/KHR_implicit_shapes/README.md). |
| KHR_texture_video | **"Initial Draft"**, PR #2285 (read) |
| KHR_audio_graph | "Proposal", PR #2421 (read) |

The registry now names the collision-shape draft KHR_collision_shapes. That it replaces KHR_implicit_shapes is my inference, not checked.

**KHR_physics_rigid_bodies (draft working copy, read).**
Source: https://raw.githubusercontent.com/eoineoineoin/glTF_Physics/master/extensions/2.0/Khronos/KHR_physics_rigid_bodies/README.md
- The file says "Status: Draft". Its authors are from Microsoft, Godot, Meta and Cesium. It depends on KHR_implicit_shapes.
- **It has joints.** A joint is built from "simple primitive limits" plus "an optional set of drives":
  - Limits have linearAxes / angularAxes, `min` / `max` (metres or radians), stiffness and damping.
  - Drives have type linear/angular, mode force/acceleration, axis, `maxForce`, `positionTarget`, `velocityTarget`, stiffness and damping, with the same spring formula as USD.
- There is no gearing or mimic between joints (grep, read).
- It has an "Interaction with KHR_interactivity" section (velocity nodes, scene queries) and lists a Blender importer/exporter as an implementation.
- Its animation rule: "If a rigid body node's transform is animated … those animations should take priority over the physics simulation".

**OMI_physics_joint and OMI_physics_body (read).**
Sources: https://raw.githubusercontent.com/omigroup/gltf-extensions/main/extensions/2.0/OMI_physics_joint/README.md and …/OMI_physics_body/README.md
- Both have the status "Open Metaverse Interoperability Group Stage 1 Proposal".
- The joint is built the same way as the Khronos draft:
  - limits: linearAxes, angularAxes, min, max, stiffness, damping;
  - drives: type, mode, axis, maxForce, positionTarget, velocityTarget, stiffness, damping. "Drives include motors and springs."
- There is no gearing or mimic.
- Known implementation: a Godot add-on (omi-godot).
- OMI_physics_body gives a motion (static / kinematic / dynamic), a collider and a trigger. It depends on OMI_physics_shape.

**KHR_interactivity.**
- It is a behaviour graph: "a series of interconnected interactivity nodes that represent behaviors and interactions in a 3D asset. It can respond to events and cause changes". Its operations include `pointer/get`, `pointer/set` (read and write any Object Model property, such as a node's translation), `variable/*`, `variable/interpolate`, events and maths. Source: https://raw.githubusercontent.com/KhronosGroup/glTF/main/extensions/2.0/Khronos/KHR_interactivity/Specification.adoc (read).
- Dates (snippets):
  - Submitted for ratification on 16 Jul 2026 (https://www.khronos.org/news/press/gltf-interactivity-extension-submitted-for-ratification).
  - Ratified on **28 Aug 2026**, from a single Khronos event page (https://www.khronos.org/events/practical-introduction-to-interactivity-in-gltf).
  - The registry now lists it as ratified (read), which confirms the status but not the date.
- Support (snippet): the glTF-Sample-Viewer (UX3D) and Babylon.js play it; Android XR (Jetpack XR) plans to.

## 3. FMI / FMU (Modelica Association)

Source C: https://raw.githubusercontent.com/modelica/fmi-standard/main/README.md (read)

**What FMI is.**
- "a free standard that defines an interface to exchange dynamic models using a combination of XML files, binaries and C code". It is supported by "290+ tools".
- Overview, branch v3.0.x (read, https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.x/docs/1___overview.adoc): "An FMU is distributed as one ZIP file". FMI 3.0 has three interface types:
  - Co-Simulation (CS), "where the FMU typically contains its own solver or scheduler";
  - Model Exchange (ME), "requires the importer to perform numerical integration";
  - Scheduled Execution (SE).
- The modelDescription.xml holds the static information (snippet, from the fmi-standard GitHub docs).
- An FMU holds compiled C binaries per platform. It is a model of behaviour, not geometry (from memory, not checked).

**Licence (C, read).** "Code released under the 2-Clause BSD License. Docs released under Attribution-ShareAlike 4.0 International" (CC BY-SA 4.0).

**Latest version (snippet).**
- **FMI 3.0.2**, released 2024-11-27, together with FMI 2.0.5. They are "maintenance releases … no new features". Source: https://fmi-standard.org/news/2024-11-27-fmi-2.0.5-and-3.0.2
- No FMI 3.1 was found (snippet). The `main` branch is "development of the next release" (read).

**Layered standards (C, read):**
- FMI-LS-XCP: "released".
- FMI-LS-BUS (network communication: CAN, CAN FD, CAN XL, FlexRay, Ethernet, LIN): "released".
- FMI-LS-STRUCT (structured data and maps): its README says the latest release is v1.0.0 (read). A news snippet says a v1.0.0-beta.1 came out on 2026-04-28. These two disagree.
- FMI-LS-REF, FMI-LS-DAE, FMI-LS-WASM: under development.
- There is **no 3D or geometry layered standard** in the list (read).

**Game engines (snippet).** Plug-ins exist; neither engine loads an FMU by itself.
- Unreal: the ORNL-Modelica UnrealEngine-FMIPlugin, "tested on Windows 10 with Unreal Engine 5.1+" (https://github.com/ORNL-Modelica/UnrealEngine-FMIPlugin).
- Unity: CATIA-Systems Unity-FMI-Addon, last push 2018 (https://github.com/CATIA-Systems/Unity-FMI-Addon).
- Unity: realvirtual's commercial FMI 2.0 component, one FMU per interface (https://doc.realvirtual.io/components-and-scripts/interfaces/fmi).

## 4. AutomationML (IEC 62714), all snippets

- AutomationML uses CAEX (IEC 62424) as its top-level format for plant topology.
- Geometry and kinematics are COLLADA "1.4.1 and 1.5.0 (ISO/PAS 17506:2012)", in IEC 62714-3.
- Logic is "PLCopen XML 2.0 and 2.0.1 (IEC61131-10)", in IEC 62714-4.
- Sources for the three lines above: https://reference.opcfoundation.org/specs/OPC-30040/4.1 and …/4.1.1 (OPC 30040, AutomationML companion spec).
- Editions:
  - IEC 62714-1:2018 (2nd edition) moved to CAEX 3.0 (https://standards.iteh.ai/catalog/standards/clc/e797da52-af4d-4d8e-bc65-89586972108f/en-iec-62714-1-2018).
  - A new part, IEC 62714-6 (AutomationML Components), is a project started 2026-02-11 (https://www.din.de/en/wdc-proj:din21:400123724).
  - Current editions of parts 3 and 4 were not found.
- Access:
  - The IEC texts are sold (AFNOR store, https://www.boutique.afnor.org/en-gb/standard/iec-6271412018/…).
  - AutomationML e.V. whitepapers are "available to the general public free of charge" (https://www.automationml.org/download-archive/).
  - The AML Editor is described as MIT-licensed, with a later free / Plus / Premium tier model (https://www.automationml.org/about-automationml/aml-tools/automationml-editor/). This conflicts between pages and is not checked.
- From memory, not checked:
  - COLLADA 1.5 kinematics can describe joints, limits, speeds and kinematic chains, including formulas between joints.
  - Game engines do not import AutomationML or COLLADA kinematics directly.

## 5. Asset Administration Shell (IDTA / IEC 63278)

- IEC 63278-1:2023 is a paid IEC publication, adopted in Europe as EN IEC 63278-1:2024 (snippet, https://webstore.iec.ch/en/publication/65628).
- IDTA specifications are CC BY 4.0 (snippet):
  - Part 1 Metamodel v3.2 (July 2026) "SPDX-License-Identifier: CC-BY-4.0" (https://industrialdigitaltwin.org/wp-content/uploads/2026/07/IDTA-01001-3-2_AAS-Specification_Part1_Metamodel.pdf).
  - Part 5 AASX Package File Format v3.2, July 2026, same licence (https://industrialdigitaltwin.org/wp-content/uploads/2026/07/IDTA-01005-3-2_SpecificationAssetAdministrationShell_Part5_PackageFileFormat.pdf).
- The submodel-template repository is CC BY 4.0: its README starts with the CC BY 4.0 badge (read, https://raw.githubusercontent.com/admin-shell-io/submodel-templates/main/README.md).
- IDTA 02005 **"Provision of Simulation Models"**:
  - The repository lists versions 1.0.2 and 1.1.2 as "Published" (read).
  - The IDTA PDF "Version 1.1, March 2026" is in a snippet (https://industrialdigitaltwin.org/en/wp-content/uploads/sites/2/2026/03/IDTA-02005_Template_ProvisionOfSimulationModel.pdf).
  - The template says "a large number of simulation models are already provided as FMUs" and lists FMI among the model formats (snippet).
  - Which FMI version it names was not found.
- The same list has other templates: IDTA 02045 Asset Location and IDTA 02058 AI Dataset (read). No template for 3D geometry or kinematics showed up in the grep of that README (read, search words "kinemat", "CAD", "geometr").
- From memory, not checked:
  - AAS describes an asset (nameplate, documents, data, links to models). It is not a 3D scene.
  - AASX is an OPC-style zip package that can carry files such as FMUs and CAD files.

## 6. OPC UA companion specifications (snippets)

- **OPC 40001-1 Machinery Basic Building Blocks**: v1.01 (2021-02-17) is marked "Replaced by 1.04.0". VDMA lists VDMA 40001-1:2025-07 (https://reference.opcfoundation.org/Machinery/v101/docs , https://vdma.org/level-2-minimal/-/category/3782490).
- **OPC 40010-1 Robotics – Vertical Integration**: release 1.02, 2025-09-08/09. It uses the Machinery building blocks (https://reference.opcfoundation.org/Robotics).
- These define the machine's information model on a live server: identification, state, counters and axes. They are a live data source for a PLC-style tag map, not a file the simulator loads. (This is my reading, from memory, not checked.)

## 7. NVIDIA SimReady and PhysxSchema compared with UsdPhysics

- SimReady is NVIDIA's "open specification layer on top of OpenUSD that defines exactly what a simulation-ready asset must contain — physics colliders, materials, joint structures, semantic labels". NVIDIA says mature parts are meant to go into AOUSD's specifications (snippet: https://nvidia.github.io/simready-foundation/latest/guides/getting_started.html , https://docs.omniverse.nvidia.com/simready/latest/simready-faq.html).
- The SimReady Foundation repository (read, https://raw.githubusercontent.com/NVIDIA/simready-foundation/main/README.md):
  - Foundation 2026.10.0 needs the 10.0 generation of `simready-validate`, `simready-evaluate` and `simready-package`.
  - Its validation depends on `usd-core` and `omniverse-asset-validator`.
  - "NVIDIA-authored content is licensed under the Apache License, Version 2.0".
- SimReady checks include "physics joint has drive or mimic API" (snippet, https://nvidia.github.io/simready-foundation/latest/capabilities/physics_bodies/physics_driven_joints/requirements/physics-joint-has-drive-or-mimic-api.html).
- So the SimReady profile leans on **PhysxSchema** extras (mimic joints, PhysX tuning) on top of the vendor-neutral **UsdPhysics**. Those extras are read only by PhysX / Omniverse / Isaac Sim, not by other engines (inference from the above).
- Whether PhysxSchema's source is published separately was not established (snippet gap).

---

## Table input

Values: **holds** = in the base format; **ext** = only with an extension or add-on schema; **no** = not at all.

| | OpenUSD + UsdPhysics | glTF 2.0 base | glTF + KHR_physics / OMI | KHR_interactivity | FMI (FMU) | AutomationML | AAS |
|---|---|---|---|---|---|---|---|
| **Status** | usd-core 26.11 (21 Oct 2026); UsdPhysics in the core repo; AOUSD Core Spec 1.0 ratified Dec 2025 (without physics) | 2.0 (ISO/IEC 12113, from memory) | KHR: Review Draft; OMI: Stage 1 proposal | Ratified (registry; 28 Aug 2026 per one snippet) | FMI 3.0.2 (Nov 2024) | IEC 62714-1:2018 + parts; part 6 in work | IEC 63278-1:2023; IDTA Part 1 / 5 v3.2 (Jul 2026); IDTA 02005 v1.1 |
| **Licence** | TOST 1.0 (Apache 2.0 with a changed trademark section) | Khronos spec; registry text CC BY 4.0 (read: SPDX line in the README) | Khronos IP framework once ratified; OMI repo licence not checked | Khronos (ratified) | Code BSD-2, docs CC BY-SA 4.0 | IEC text paid; whitepapers free | IDTA specs CC BY 4.0; IEC text paid |
| **Geometry + instancing** | holds: meshes, instanceable prims, PointInstancer | holds geometry; instancing via EXT_mesh_gpu_instancing (ratified) | as glTF | n/a | no | holds: COLLADA geometry | no (can carry a CAD or glTF file as an attachment, from memory) |
| **PBR materials** | holds: UsdShade / UsdPreviewSurface (from memory) | holds: metallic-roughness | as glTF | n/a | no | COLLADA materials, old style (from memory) | no |
| **Joints + limits + speeds** | holds: revolute / prismatic / fixed, limits, drives with targetVelocity and maxForce | no (only animation) | ext: limits + drives (positionTarget, velocityTarget, maxForce) | can set joint drive targets at run time via the Object Model | in the model's behaviour, not as a scene joint | holds: COLLADA 1.5 kinematics (from memory) | no |
| **One function driving several joints** | no in UsdPhysics; ext: PhysxMimicJointAPI (gearing, offset; NVIDIA only); or baked animation | no (baked animation only) | no gearing / mimic | holds as logic: one graph can set several pointers | holds as model maths (inputs to outputs) | COLLADA formulas / PLCopen logic (from memory) | no |
| **Bendable cables** | baked shapes as time samples or UsdSkel (from memory) | baked: skin / morph targets / animated nodes | as glTF | could switch or blend, not simulate | could compute the shape as numbers, no geometry | no | no |
| **Sea / vessel motion** | baked animation of a root prim (from memory) | baked node animation | as glTF; a kinematic body can follow it | can loop or drive it | holds as a model (e.g. vessel response) | no | no |
| **PLC tag map** | no standard; custom attributes (from memory) | no; `extras` only | no | variables only, no tag binding | the variables are the interface (in / out); FMI-LS-BUS for bus traffic | holds: PLCopen XML logic and signals in CAEX (snippet) | holds as a description; live tags via OPC UA (from memory) |
| **Screens / video textures** | no (from memory) | no; KHR_texture_video is an Initial Draft | no | can switch materials and visibility, no video | no | no | no |
| **Cameras** | holds: UsdGeomCamera (from memory) | holds: perspective / ortho | holds | can move them | no | no | no |
| **Units / up axis** | holds: metersPerUnit, kilogramsPerUnit, upAxis Y/Z | fixed: metres, radians, +Y up, right-handed | fixed: SI units | n/a | units on variables (from memory) | COLLADA unit / up_axis (from memory) | n/a |
| **Stable part ids** | holds: prim paths (from memory) | no: indices only, names "not suitable for deterministic referencing" | no (as glTF) | refers by index pointers | variable names / valueReferences (from memory) | holds: CAEX IDs (from memory) | holds: global asset and submodel ids (from memory) |

## Summary

- **OpenUSD + UsdPhysics** is the only open format with rigid bodies, colliders, revolute / prismatic / fixed joints with limits, and drives (target position, target velocity, max force) in the base schema. It also has explicit units (metersPerUnit, kilogramsPerUnit, upAxis), instancing and stable prim paths. Two gaps:
  - Nothing in UsdPhysics couples several joints. Mimic and gearing exist only in NVIDIA's PhysxSchema.
  - There are no PLC tags and no video textures.
- **glTF 2.0** is metres, +Y up, PBR, cameras and animation. It has no physics and no stable ids.
  - Ratified extensions: EXT_mesh_gpu_instancing, KHR_animation_pointer, KHR_node_visibility, KHR_lights_punctual, and KHR_interactivity (a behaviour graph; ratified 28 Aug 2026 according to one Khronos page).
  - Physics is only a draft: KHR_physics_rigid_bodies is a "Review Draft" with joints, limits and drives; collision shapes are a draft too. OMI_physics_joint is a "Stage 1 Proposal" with a Godot add-on.
  - Video textures are an "Initial Draft".
- **FMI 3.0.2** (BSD-2 code, CC BY-SA docs) carries behaviour, not geometry. Unity and Unreal need third-party plug-ins. Its layered standards cover XCP, buses and structured data, not 3D.
- **AutomationML** (CAEX + COLLADA 1.4.1/1.5 kinematics + PLCopen XML) is the one format that holds topology, kinematics and logic together. Its IEC text is paid, and game engines do not read it.
- **AAS** (IDTA specs CC BY 4.0; IDTA 02005 v1.1 "Provision of Simulation Models", aimed at FMUs) is a wrapper and catalogue around models, not a scene.
- **OPC UA Machinery / Robotics** are live information models, a source for a tag map.
