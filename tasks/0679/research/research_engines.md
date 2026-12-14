# Game engines as the "player" for machine-operator simulators – fact sheet

**This is not legal advice.** It is a collection of what public sources say, read on 14 Dec 2026, for a written study.
Licence terms change. Before Fresing decides anything that costs money or rests on a licence, someone should read the
vendor's current text, or ask the vendor.

How each fact is marked:
- **read**: I read the source file itself (GitHub raw files, PyPI JSON, a sparse git clone of Godot's `master`).
- **snippet**: only the text of a web-search result. The vendor page itself was refused by the proxy (unity.com,
  unrealengine.com, nvidia.com, godotengine.org and other sites give 403 here).
- **from memory, not checked**: my own knowledge, not confirmed by any source in this session.

Every source was read or searched on 14 Dec 2026.

---

## 1. Licences

### Godot (MIT)
- **Licence text** is MIT: "Copyright (c) 2014-present Godot Engine contributors … The above copyright notice and this
  permission notice shall be included in all copies or substantial portions of the Software."
  https://raw.githubusercontent.com/godotengine/godot/master/LICENSE.txt (read)
- **What a shipped product needs.** Godot's own guide says the only thing MIT requires is that the licence text is
  available to the user. A credits screen, a licences menu, a text file next to the program or the printed manual all
  work, and Godot's developers count a link to `godotengine.org/license` as enough. Your project may use any licence and
  may be sold. https://raw.githubusercontent.com/godotengine/godot-docs/master/about/complying_with_licenses.rst (read)
- **Third-party notices.** The same page says Godot contains third-party code "compatible with, but not covered by"
  MIT, and many of those licences require their copyright line and licence text in the product's documentation. Its
  advice: ship Godot's `COPYRIGHT.txt` with the product, renamed for example to `GODOT_COPYRIGHT.txt`. Godot can also
  print this information at runtime with `Engine.get_license_text()`, `Engine.get_license_info()` and
  `Engine.get_copyright_info()`. (read, same URL)
- `COPYRIGHT.txt` lists, among others: Jolt Physics under Expat (MIT), FreeType under FTL, Mbed TLS under Apache-2.0,
  ufbx under Expat, plus HarfBuzz and libpng. The file has 2,392 lines.
  https://raw.githubusercontent.com/godotengine/godot/master/COPYRIGHT.txt (read)
- Bundled Jolt is version 5.6.0, MIT. https://github.com/godotengine/godot/blob/master/thirdparty/README.md (read through
  a sparse clone of master; the last commit was 11 Dec 2026)
- **Latest stable version: Godot 4.8, dated 2026-12-10**, from the head of `CHANGELOG.md` on master ("## 4.8 -
  2026-12-10"). Earlier releases listed there: 4.7, 4.6, 4.5, 4.4 and older. Master's `version.py` now says 4.9 "dev".
  https://raw.githubusercontent.com/godotengine/godot/master/CHANGELOG.md (read). I did not open the release
  announcement on godotengine.org (blocked).
- **Own use and selling are the same.** No fee, no royalty, no seats. The product only has to carry the licence and
  third-party notices. (read, from the guide above)

### Unity (Unity 6)
- **Runtime Fee cancelled.** Unity's blog "Unity is canceling the Runtime Fee" is dated 12 Sep 2024. Personal stayed free
  and its ceiling rose from USD 100,000 to USD 200,000 of revenue and funding, starting with Unity 6. Pro rose 8% to
  USD 2,200 per seat per year from 1 Jan 2025. https://unity.com/blog/unity-is-canceling-the-runtime-fee and
  press coverage such as https://www.theregister.com/2024/09/12/unity_cancel_runtime_fees/ (snippet)
- **Tiers in 2026** (Unity's page "Changes to Unity subscription plans and pricing"):
  https://unity.com/products/pricing-updates (snippet)
  - Personal: free up to USD 200,000 revenue and funding. The cap of 3 seats becomes unlimited.
  - Pro: required above USD 200,000. USD 2,310 per seat per year, or USD 210 per seat per month. Pro and Enterprise
    prices rise 5% from 12 Jan 2026.
  - Enterprise: required above USD 25 million. Custom price, and a minimum subscription may apply.
  - From Unity 6.3, Havok Physics is no longer included in Pro, Enterprise or Industry. Localised pages differ on this
    point.
- **Unity Industry** (snippet): https://unity.com/products/unity-industry and
  https://support.unity.com/hc/en-us/articles/51729229938964-Internal-deployment-add-on-fee
  - "If you create industry applications (defined as any application outside of games or entertainment), and your
    company's total finances exceed $1,000,000 USD, you are required to use Unity Industry."
  - One Unity page lists USD 4,950 per seat per year; others say "custom pricing". It is seat-based, and floating
    licences are sold through Sales.
  - **Internal Deployment Add-On (IDAO), new on 3 Aug 2026.** Each Industry licence includes 100 internal monthly active
    users (MAUs); the Industry licence holders themselves do not count. Paid yearly tiers: USD 7,500 (101–500 MAUs),
    USD 40,000 (501–5,000), USD 75,000 (5,001–15,000), custom above that. Apps launched before 3 Aug 2026 are exempt for
    good if registered by 31 Mar 2027. The fee applies from 1 Aug 2027 to apps launched later. (snippet, not verified
    on the page itself)
- **For a small company:** below USD 1 M of "total finances" (snippet) an industrial simulator could be built on
  Personal or Pro. Above that, Industry is required, per developer seat. The IDAO counts internal users of
  an internal app. Whether a simulator sold to a customer counts as the customer's "internal deployment" is **not
  clear** from the snippets: ask Unity.
- Latest LTS: snippets say Unity 6.3 LTS (supported to Dec 2027), and one page mentions a "Unity 6.7 LTS".
  https://unity.com/releases/unity-6/support (snippet, unclear)

### Unreal Engine 5
- **Royalty for games and interactive products.** 5% of gross revenue after a product's first USD 1 million of lifetime
  gross revenue (3.5% for eligible "Launch Everywhere with Epic" releases). Epic's FAQ for the 5.9 EULA says the
  standard royalties do not change. https://www.unrealengine.com/news/whats-changing-in-the-unreal-engine-eula-with-5-9
  (snippet)
- **Non-game seat subscription (March 2024 announcement).** USD 1,850 per seat per year for non-game companies with
  more than USD 1 million annual gross revenue. Exempt: companies below USD 1 M, students, educators and hobbyists.
  **Non-game companies that license applications to third-party end users, where the app needs Unreal code at
  runtime, fall under the 5% royalty instead.**
  https://www.unrealengine.com/en-US/blog/we-are-updating-unreal-engine-twinmotion-and-realitycapture-pricing-in-late-april,
  https://www.engadget.com/epic-will-charge-non-game-developers-1850-per-seat-to-use-unreal-engine-162015997.html
  (snippet). From 27 May 2026, seats no longer include Twinmotion or RealityScan (snippet).
- **New EULA for UE 5.9, in force 10 Dec 2026** (snippet):
  - The EULA change log says Epic "raises the revenue threshold for Seat subscriptions from $1,000,000 to $10,000,000",
    renames "Non-Engine Products" to "Linear Products" and adds a seat exception for users who only make those.
    https://www.unrealengine.com/en-US/eula-change-log/unreal (snippet)
  - Gaming.net reports that companies under USD 10 M gross revenue across their corporate group, over the past 12
    months, no longer need seats.
    https://www.gaming.net/unreal-engine-5-9-eula-opens-source-sharing-and-expands-seat-free-use/ (snippet, secondary
    source)
  - The royalty terms moved from the Royalty Addendum into the EULA itself. The "Notice of Distribution" tied to the
    USD 1 M exclusion changed. Engine source may now be shared publicly, with forks labelled as modified. Seat holders
    can get refunds. (snippet)
  - A search snippet of the EULA itself: "you will only have payment obligations if (a) you, together with your
    corporate group, have annual gross revenue of at least $10 million or (b) more than $1 million in revenue is
    attributable to a Product." https://www.unrealengine.com/eula/unrealengine (snippet)
- **A simulator sold to customers.** Under the 2024 rules (snippet) a program licensed to third-party end users that
  runs Unreal code is royalty-bearing: 5% above USD 1 M per product. Below USD 1 M of that product's revenue, nothing is
  due. I could not read the 5.9 text's definitions, such as whether "interactive off-the-shelf product" is still a term.
  **Check the EULA itself.**
- **Own internal use** (snippet, 5.9): no seat needed below USD 10 M group revenue. Above that, seats. No royalty for a
  tool that is not distributed. Not verified in the EULA text.
- A custom licence is negotiable. https://www.unrealengine.com/en-us/custom-licensing (snippet)

### NVIDIA Omniverse / Isaac Sim
- **The Isaac Sim repository is Apache 2.0, but not all of it.** The `LICENSE` file says: "The Isaac Sim software in this
  repository is covered under the Apache 2.0 License terms below. Building or using the software requires additional
  components licenced under other terms. These additional components include dependencies such as the Omniverse Kit SDK,
  as well as 3D models and textures." Those terms are the "Isaac Sim Additional Software and Materials License" on
  nvidia.com. https://raw.githubusercontent.com/isaac-sim/IsaacSim/main/LICENSE (read)
- The README says the first build asks you to accept the Omniverse licensing terms, and downloading the Kit SDK needs
  internet access. https://raw.githubusercontent.com/isaac-sim/IsaacSim/main/README.md (read)
- **The pip package is proprietary.** The `isaacsim` package on PyPI is at 6.2.0.0, uploaded 13 Oct 2026, licence
  field "NVIDIA Proprietary Software", described as "A metapackage to manage the Isaac Sim installation". Earlier
  versions: 4.5, 5.0, 5.1, 6.0.x, 6.1. https://pypi.org/pypi/isaacsim/json (read)
- **Omniverse Kit SDK** (kit-app-template). The repository's LICENSE is a reference copy of the NVIDIA Software License
  Agreement; its README names that agreement plus the "Product-Specific Terms for NVIDIA Omniverse".
  https://raw.githubusercontent.com/NVIDIA-Omniverse/kit-app-template/main/LICENSE and `/README.md` (read). The
  agreement's key points:
  - "Community Products" means Free SDKs and Supported SDKs. A Free SDK is "unsupported Software generally accessible to
    the public and free of charge … that Customer may use without a paid Subscription".
  - "Once Customer transitions from a Community Product to an Enterprise Product … any Customer use of such Enterprise
    Product must be under a paid Subscription or Perpetual license."
  - "Customer may not … distribute … any portion of the Software … Except as expressly granted in the Agreement or
    Product-Specific Terms" and "may not distribute or sublicense the Software on a stand-alone basis".
  - "Customer End Users may access and use Customer Products". A Customer Product is "a service hosted by Customer or
    Customer's Compatible Applications".
  - NVIDIA may end a Community Product licence with 30 days' written notice.
  - Benchmark results may not be published without NVIDIA's permission.
- **Product-Specific Terms for Omniverse** (snippet): the Enterprise catalogue includes the Kit SDK, with "the right to
  sublicense and distribute the Software and Derivative Samples in Compatible Applications". Software obtained through
  the developer programme is "restricted to internal evaluation, development or test purposes".
  https://www.nvidia.com/en-us/agreements/enterprise-software/product-specific-terms-for-omniverse/ (snippet)
- **A redistribution list exists** ("Redistributable Omniverse Software").
  https://docs.isaacsim.omniverse.nvidia.com/6.1.0/common/redistributable-ov-software.html (snippet, not opened)
- **Free production use is unresolved.** A forum post mentions a May 2026 "free for production" announcement, with no
  official confirmation in the results. Another forum reply says an Enterprise licence is "mainly for paid support".
  https://forums.developer.nvidia.com/t/clarification-on-charging-customers-for-software-built-with-omniverse/377476
  (snippet; unofficial, do not rely on it)
- **PhysX itself is BSD-3-Clause** (NVIDIA, 2008–2025). https://raw.githubusercontent.com/NVIDIA-Omniverse/PhysX/main/LICENSE.md
  (read)
- **For Fresing:** developing and testing is free. Whether you may ship a Kit-based app to a customer for free, or need
  Enterprise per GPU or node, depends on the Product-Specific Terms and the redistributable list. **Ask NVIDIA.**

---

## 2. Formats

| | USD | glTF / glb | glTF physics | FBX |
|---|---|---|---|---|
| Godot 4.8 / master | none built in | yes, recommended (import and runtime import/export) | OMI_physics_body, OMI_physics_shape, OMI_collider (import + export) | yes, built in (ufbx) |
| Unity 6 | Unity packages: importer pre-release, exporter experimental, old one legacy | glTFast (Apache-2.0) | none in glTFast's list | built in (from memory) |
| Unreal 5 | USD Stage + USD Importer plug-ins | built-in glTF importer (Interchange) | not found | built in |
| Omniverse / Isaac Sim | native (OpenUSD) | converter (from memory, not checked) | n/a: USD Physics | converter (from memory, not checked) |

- **Godot.** The docs list glTF 2.0 (.gltf/.glb) as recommended, plus .blend (through an installed Blender), DAE, OBJ and
  FBX through the built-in ufbx library (FBX2glTF is the older route). USD is not listed.
  https://raw.githubusercontent.com/godotengine/godot-docs/master/tutorials/assets_pipeline/importing_3d_scenes/available_formats.rst
  (read)
- **Godot's glTF extensions in source** (master, 11 Dec 2026, `modules/gltf`; read): KHR_lights_punctual,
  KHR_texture_transform, KHR_materials_unlit, KHR_materials_emissive_strength, KHR_materials_pbrSpecularGlossiness,
  KHR_texture_basisu, EXT_texture_webp, KHR_animation_pointer, KHR_node_visibility, GODOT_single_root,
  GODOT_rest_transform.
  - Physics: `GLTFDocumentExtensionPhysics::get_supported_extensions()` returns **OMI_collider, OMI_physics_body and
    OMI_physics_shape**.
  - **KHR_physics_rigid_bodies and KHR_collision_shapes appear only as names in animation-pointer paths.** They are not
    parsed as node extensions.
  - **No joint extension** (OMI_physics_joint / KHR joints): there is no "joint" anywhere in the physics folder.
  - Source: `modules/gltf/extensions/physics/gltf_document_extension_physics.cpp` (read)
- **Khronos status:** KHR_collision_shapes and KHR_physics_rigid_bodies are both "Review Draft" (PRs #2370 and #2424).
  https://raw.githubusercontent.com/KhronosGroup/glTF/main/extensions/README.md (read)
- **USD Physics has machine joints.** The OpenUSD `usdPhysics` schema defines PhysicsRevoluteJoint, PhysicsPrismaticJoint,
  PhysicsSphericalJoint, PhysicsDistanceJoint, PhysicsFixedJoint and PhysicsArticulationRootAPI.
  https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/release/pxr/usd/usdPhysics/schema.usda (read)
- **USD in Godot.** No native support was found. The search found only routes through Blender or converters
  (v-sekai/godot-usd; usd2glb on top of tinyusdz).
  https://awesome.ecosyste.ms/projects/github.com%2Fv-sekai%2Fgodot-usd, and the discussion at
  https://github.com/godotengine/godot-proposals/discussions/7436 (snippet)
- **Unity glTFast** is Apache-2.0. https://raw.githubusercontent.com/Unity-Technologies/com.unity.cloud.gltfast/main/README.md
  (read)
  - Its feature table covers runtime and editor import, and export. Supported: Draco, meshopt, KHR_lights_punctual,
    clearcoat, unlit, variants, mesh_quantization, texture_basisu, texture_transform, EXT_mesh_gpu_instancing. KHR_animation_pointer is not ticked.
    **No physics extension appears.**
  - Source: `Packages/com.unity.cloud.gltfast/Documentation~/features.md` in the same repository (read)
- **Unity USD.** `com.unity.formats.usd` is "an older experimental package … only legacy support, and will soon be
  deprecated". Its replacements: `com.unity.importer.usd` (pre-release, editor-only) and `com.unity.exporter.usd`
  (experimental). A forum post says no USD runtime support is planned for Unity 6. NVIDIA's Omniverse Unity connector
  does not work with Unity 6.
  https://docs.unity3d.com/Packages/com.unity.importer.usd@1.0/manual/index.html and
  https://discussions.unity.com/t/openusd-runtime-support/1555273 (snippet)
- **Unreal.** glTF imports like FBX through Interchange. The USD Stage editor works on USD data in place and can write
  changes back; the USD Importer plug-in depends on Interchange. One Epic issue mentions problems with runtime GLB
  import through Interchange (5.7.4, macOS).
  https://dev.epicgames.com/documentation/unreal-engine/importing-gltf-files-into-unreal-engine,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/usd-stage-editor-quick-start-in-unreal-engine,
  https://issues.unrealengine.com/issue/UE-377300 (snippet)
- **Omniverse / Isaac Sim.** Kit apps are "OpenUSD-based" (kit-app-template README, read). Isaac Sim imports URDF, MJCF
  and CAD (Isaac Sim README, read). Glb/FBX/OBJ go through the asset converter, `omni.kit.asset_converter` (from
  memory, not checked).

---

## 3. Physics

- **Godot.** Jolt was added in 4.4 as an alternative to Godot Physics, and it is now built in. "By default, new projects
  will use it as the physics engine." https://raw.githubusercontent.com/godotengine/godot-docs/master/tutorials/physics/using_jolt_physics.rst
  (read). The page does not say in which version Jolt became the default; I believe that was 4.6 (from memory, not
  checked).
  - Joints are PinJoint3D, HingeJoint3D, SliderJoint3D, ConeTwistJoint3D and Generic6DOFJoint3D. With Jolt, several
    soft-limit properties are not supported (bias, softness, relaxation, limit softness, restitution, damping). The
    Godot Jolt extension's own Jolt*Joint3D nodes were not carried into the built-in module. (read, same page)
  - **No reduced-coordinate articulation.** Godot has nothing like Unity's ArticulationBody; PhysicalBone3D is for
    ragdolls and skeletons. (from memory, not checked)
- **Unity.** Built-in PhysX, plus ArticulationBody: reduced coordinates, a Featherstone solver, hierarchies up to 64
  deep, a drive per degree of freedom (targets, stiffness, damping, force limit). Unity says it is meant for robot arms
  and kinematic chains, and "locked axes cannot stretch".
  https://docs.unity.com/en-us/engine/current/manual/physics-section/physics-overview/articulations-section/physics-articulations
  and https://unity.com/blog/industry/use-articulation-bodies-to-easily-prototype-industrial-designs-with-realistic-motion-and
  (snippet). Havok is no longer in Pro/Enterprise/Industry from 6.3 (snippet, section 1).
- **Unreal.** Chaos has been the default since UE5.0 (Epic). Its Physics Constraints behave differently from the old
  PhysX ones (forum reports). Chaos is position-based (PBD), according to an Epic engineer in a 2022 Q&A. No
  reduced-coordinate articulation was found in the search results.
  https://www.unrealengine.com/en-US/tech-blog/chaos-scene-queries-and-rigid-body-engine-in-ue5 and
  https://forums.unrealengine.com/t/ask-unreal-anything-physics-september-28-2022-at-1pm-edt/654248/24 (snippet)
- **Omniverse / Isaac Sim.** PhysX (BSD-3, read) on the GPU, with articulations through USD Physics'
  ArticulationRootAPI (schema read). The Isaac Sim README speaks of "high-fidelity, GPU-accelerated physics engines"
  (read). Its pip list also names `isaacsim.pip.newton` (README, read), which suggests the Newton engine is an option
  too (not checked further).

---

## 4. Windows

- **Godot.** Forward+ and Mobile use Vulkan, Direct3D 12 or Metal; Compatibility uses OpenGL. Forward+ is the desktop
  default. Since 4.4, Vulkan falls back to Direct3D 12 and the other way round, and a project setting allows a fallback
  to OpenGL 3. https://raw.githubusercontent.com/godotengine/godot-docs/master/tutorials/rendering/renderers.rst (read)
  - Minimum editor: Windows 10, 4 GB RAM, 200 MB storage, integrated graphics with Vulkan 1.0.
  - Recommended: Windows 11, 8 GB, 2 GB storage (with export templates), dedicated graphics with Vulkan 1.2.
  - An exported game's minimum includes Direct3D 12 (feature level 12_0), or Direct3D 11 for Compatibility.
  - Source: https://raw.githubusercontent.com/godotengine/godot-docs/master/about/system_requirements.rst (read)
  - Download and export size: the editor is a single file of roughly 100–150 MB, and an exported Windows build is
    roughly 70–100 MB before your own content. (from memory, not checked; the search found only Android figures of
    114–130 MB, https://forum.godotengine.org/t/godot-4-android-build-size-difference/58593, snippet)
- **Unity / Unreal editor sizes:** Unity 6 editor installed is about 5–10 GB with Windows build support; Unreal 5 is
  about 40–60+ GB installed. A packaged UE5 Windows app is at least about 100–200 MB. (from memory, not checked)
- **Isaac Sim / Omniverse:**
  - Isaac Sim README: Windows 11 or Ubuntu 22.04/24.04. Workstation GPUs: minimum RTX 4080, recommended RTX 5080 /
    RTX 5880 Ada, best RTX PRO 6000 Blackwell. Datacenter: minimum A40, recommended L40S / L20. (read)
  - Isaac Sim 6.0.1 requirements: 16 GB VRAM minimum (48 GB best), 32 GB RAM minimum (64 GB good), 50 GB SSD. Windows 10
    support is being dropped. GPUs without RT cores (A100, H100) are not supported.
    https://docs.isaacsim.omniverse.nvidia.com/6.0.1/installation/requirements.html (snippet)
  - kit-app-template (a plain Kit app): Windows 10/11 or Ubuntu 22.04+, "NVIDIA RTX capable GPU (RTX 3070 or Better
    recommended)", Windows driver ≥ 551.78. https://raw.githubusercontent.com/NVIDIA-Omniverse/kit-app-template/main/README.md (read)
  - So a Kit-based simulator needs an NVIDIA RTX card on every customer PC. No AMD or Intel GPUs. (that conclusion is
    mine)

---

## 5. Headless / server

- **Godot.** `--headless` means "--display-driver headless --audio-driver Dummy … Useful for servers and with
  --script". It is required for exports in CI without a GPU.
  https://raw.githubusercontent.com/godotengine/godot-docs/master/tutorials/editor/command_line_tutorial.rst and
  `tutorials/export/exporting_for_dedicated_servers.rst` (read)
- **Headless mode renders nothing.** A user reports that Godot 4's `--headless` cannot render, unlike Godot 3's
  `--no-window`. Godot needs hardware acceleration and has no software renderer; Mesa llvmpipe or lavapipe under a
  virtual display (Xvfb) is the suggested route, and it is slow.
  https://ask.godotengine.org/150510/godot-headless-not-same-godot-window-cant-render-the-backend and
  https://forum.godotengine.org/t/can-godot-render-directly-to-frame-buffer-without-x-on-linux/55812 (snippet)
- **Screenshots on a test machine without a GPU** therefore mean the Compatibility (OpenGL) renderer, or Vulkan on
  lavapipe, under xvfb with Mesa, the way Fresing already runs Blender. (from memory, not checked)
- **Omniverse/Isaac Sim** runs headless with streaming, and its containers are Linux only (snippet, requirements page).
  It still needs an RTX GPU.

---

## 6. OPC UA

- **OPC Foundation UA-.NETStandard is now MIT.** Its `LICENSE` says "MIT License, Copyright (c) 2005-2026, OPC
  Federation AISBL", and the README says "The project is licensed under the MIT License". It was dual-licensed before:
  RCL for corporate members, GPL-2.0 for others, as in the 2022 announcement of the .NET User Group. The date of the
  change was not found. Older package versions, such as 1.4.371 in a Siemens notice, still carry the dual licence:
  **check the version you ship.**
  https://raw.githubusercontent.com/OPCFoundation/UA-.NETStandard/master/LICENSE and `/README.md` (read);
  https://opcfoundation.org/?p=14883 (snippet)
- **open62541 is MPL-2.0.** "This allows the open62541 library to be combined and distributed with any proprietary
  software. Only changes to the open62541 library itself need to be licensed under the MPLv2 when copied and
  distributed." https://raw.githubusercontent.com/open62541/open62541/master/LICENSE and `/README.md` (read)
- **Godot.** Nothing built in. The **Open Industry Project**, a Godot-based warehouse and factory simulator, has an OPC UA
  option built on open62541 in a separate GDExtension (OIPComms).
  https://github.com/Open-Industry-Project/Open-Industry-Project (snippet). A C# Godot project could also use the MIT
  .NET stack directly. (my inference, not checked)
- **Unity.** C# makes the OPC Foundation .NET stack the natural route (MIT, read). There are community example projects,
  such as https://github.com/rparak/Unity3D_Robotics_Sorting_Machine, and the commercial realvirtual.io digital-twin
  asset (snippet; its OPC UA support was not confirmed in the snippet).
- **Unreal.** Community and commercial plug-ins: a "UE5 OPC UA Client Plugin" (forum) and "Titan Twin" (MQTT, OPC UA and
  HTTP; free Lite version on GitHub, full version on itch.io). A Swiss thesis (OST, 2025) wired open62541 into UE5
  Blueprints.
  https://forums.unrealengine.com/t/ue5-opc-ua-client-plugin-release/1199042,
  https://forums.unrealengine.com/t/free-pro-titan-twin-live-mqtt-opc-ua-http-data-for-ue5-actors/2856590.md,
  https://eprints.ost.ch/id/eprint/1321/ (snippet)
- **Omniverse.** No NVIDIA OPC UA Kit extension was found. There is an OPC Foundation NuGet package for the draft
  "OPC UA – OpenUSD Bindings" companion model, which pushes OPC UA values into a USD stage:
  https://www.nuget.org/packages/OPCFoundation.NetStandard.Opc.Ua.OpenUsd.Client (snippet). Kit extensions are Python,
  so a Python OPC UA library would be the plain route (from memory, not checked).

---

## Table input

| | Godot 4 (4.8) | Unity 6 | Unreal Engine 5 (5.9 EULA) | Omniverse Kit / Isaac Sim |
|---|---|---|---|---|
| **Licence, own use** | MIT: free, no seats | Personal free below USD 200k; Industry required for non-games above USD 1 M ("total finances"), per seat (one page: USD 4,950/yr); internal users above 100 MAU cost extra (IDAO, from 2027) – snippet | Seats only above USD 10 M group revenue (5.9 change log, snippet; was USD 1 M); no royalty when not distributed | Free to develop and test (Community / Free SDK, read); production rights per Product-Specific Terms – unclear, ask NVIDIA |
| **Licence, selling** | MIT: ship the licence text + `COPYRIGHT.txt`; no fee | Below USD 1 M: Personal / Pro; above: Industry seats; whether IDAO applies to a customer's installs is unclear (snippet) | 5% of gross above USD 1 M per product (snippet); below that, nothing | Ship only in a "Compatible Application", never the Kit stand-alone; Enterprise grants redistribution (snippet); Isaac Sim code is Apache-2.0 but needs proprietary Kit (read) |
| **USD** | No (only via Blender / converters) | Importer pre-release, editor only; no runtime (snippet) | USD Stage + Importer plug-ins (snippet) | Native |
| **glTF** | Built in, recommended, also at runtime (read) | glTFast, Apache-2.0 (read) | Interchange importer (snippet) | Through converter (from memory) |
| **glTF physics** | OMI_physics_body / _shape / OMI_collider; no joints, no KHR physics import (read) | None (read) | Not found | n/a: USD Physics joints + articulations (read) |
| **Physics + articulations** | Jolt 5.6 default for new projects; Hinge, Slider, Generic6DOF, Pin, ConeTwist joints, some soft limits missing (read); no reduced-coordinate articulations (from memory) | PhysX + ArticulationBody (Featherstone, reduced coordinates, drives) (snippet) | Chaos (PBD) constraints; no articulation type found (snippet) | PhysX 5 GPU, USD articulations (read); Newton option (hint, read) |
| **Windows needs** | Windows 10+, Vulkan 1.0 / D3D12, or OpenGL / D3D11 via Compatibility; editor ~200 MB storage (read); export ~70–100 MB (from memory) | Editor several GB (from memory) | Editor 40–60+ GB (from memory) | NVIDIA RTX only; Isaac Sim minimum RTX 4080 / 16 GB VRAM / 32 GB RAM, Windows 11 (read / snippet); Kit app RTX 3070+ recommended (read) |
| **Headless** | `--headless` for servers and scripts, but it renders nothing; screenshots need a GPU or Mesa llvmpipe/lavapipe + xvfb (read / snippet) | Batch mode (from memory) | `-RenderOffscreen` (from memory) | Headless and streaming with an RTX GPU; containers Linux only (snippet) |
| **OPC UA route** | GDExtension on open62541 (MPL-2.0), e.g. Open Industry Project's OIPComms; or C# + the .NET stack (MIT) | OPC Foundation .NET stack, MIT (read) | Plug-ins (community, Titan Twin) or open62541 (snippet) | Python library in a Kit extension (from memory); draft OPC UA–OpenUSD .NET connector (snippet) |
| **What Fresing ships to a customer** | The exported .exe + .pck (or one .exe), `LICENSE` text, `GODOT_COPYRIGHT.txt`, notices of its own add-ons (open62541 MPL-2.0 notice + source of any changes) | The built player + Unity's notices; a Unity seat for each Fresing developer above USD 1 M; check IDAO with Unity | The packaged app + Epic's required notices; a royalty report once a product passes USD 1 M (5%) | A Kit app with NVIDIA components only as the redistributable list allows; every customer PC needs an RTX card; possibly an Enterprise licence – ask NVIDIA |

## Short summary

- **Godot is the only engine with no fee, no seats and no royalty, whether Fresing uses the simulator itself or sells
  it.** Fresing ships the MIT text and Godot's `COPYRIGHT.txt` (read). The latest stable is 4.8, dated 10 Dec 2026 (read).
- **Godot's gaps for machines:**
  - No USD.
  - Its glTF physics covers only OMI body and shape: no joints, and KHR physics is not imported (read in source).
  - Jolt joints are maximal-coordinate, with no articulation solver (from memory).
  - Headless mode does not render.
- **Unity** has the best fit for machines in ArticulationBody (snippet). But its licence for non-game companies above
  USD 1 M is Unity Industry, per seat, plus a new charge for internal users from 2027 (snippet).
- **Unreal**: the 5.9 EULA of 10 Dec 2026 appears to drop seats for groups below USD 10 M (snippet, not verified). A
  simulator sold to customers pays 5% above USD 1 M per product (snippet).
- **Omniverse / Isaac Sim** is the strongest on USD and articulations (read). But every PC needs an NVIDIA RTX card
  (minimum RTX 4080 for Isaac Sim, read), the Kit SDK is proprietary (read), and the terms for shipping it to customers
  need NVIDIA's answer.
- **OPC UA**: the OPC Foundation's .NET stack is now MIT (read; it was GPL-2.0/RCL before), and open62541 is MPL-2.0
  (read). Either can be shipped inside a closed product.
