# Inventor 2027 + Fusion add-in research (read 10 Dec 2026)

**How this was gathered.** WebSearch only (35 searches). WebFetch could not reach help.autodesk.com or
blog.autodesk.io (DNS refused in this session) – so **every fact below comes from search-result summaries of the
named page, not from reading the page itself**. Labels:
- **[S]** = the search summary quoted/paraphrased the named page directly (fairly reliable; still re-check before a brief).
- **[U]** = unconfirmed: only one snippet, a forum anecdote, or sources disagree.
- **[B]** = background knowledge from training, not found in this session's searches – treat as unconfirmed.
No GitHub repositories were read (no licences to report). No code copied.

---
## Inventor 2027

### 1. Add-in technology
- Inventor 2025 moved add-ins from .NET Framework 4.8 to **.NET 8**; VS templates target .NET 8 from 2025. [S]
  https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-API/files/CreatingAnAddIn_Overview.htm ;
  https://forums.autodesk.com/t5/inventor-ideas/api-migrate-to-net-5/idi-p/12373472
- **Inventor 2027 uses .NET 10.** Autodesk's Japanese dev blog: 2025/2026 .NET 8 add-ins must be retargeted to .NET 10
  and rebuilt; .NET Framework 4.8 add-ins must be upgraded; .NET 10 needs Visual Studio 2026. Another Autodesk post says
  existing .NET 8 add-ins run without recompiling – **the two disagree [U]**.
  https://blog.autodesk.io/whats-new-in-the-autodesk-inventor-2027-api-feature-highlights-and-enhancements/ ;
  https://marketplace.visualstudio.com/items?itemName=Autodesk.DesignAutomation2 (template: ".NET 10 – recommended for 2027") [S]
- 2027 adds `<UseInventorAssemblyContext>` in the .addin manifest = load the add-in in an isolated AssemblyLoadContext
  (own NuGet versions); ignored by older Inventors; add-ins in Inventor's Bin folder always load in the default
  context. [S] https://blog.autodesk.io/autodesk-inventor-2027-improved-dependency-isolation-for-net-add-ins/ ,
  https://tylerwarner.dev/assemblyloadcontext-for-inventor-2027-addins
- In .NET 8, `Marshal.GetActiveObject("Inventor.Application")` is gone (matters only for an external exe). [U forum]
  https://forums.autodesk.com/t5/inventor-programming-forum/net-framework-vs-net-8-with-winform/m-p/13636749
- **.addin manifest places (registry-free):** all users, any version: `C:\ProgramData\Autodesk\Inventor Addins\`
  (loads in the versions its `SupportedSoftwareVersion…` settings allow); version-specific:
  `…\Inventor 20xx\Addins\` (version settings ignored); **per user:** `%APPDATA%\Autodesk\Inventor 20xx\Addins\` –
  per-user manifests override all-users ones. Documented in Autodesk's 2015–2022 registry-free guides; no 2026 page
  restating it was found. [S/U] https://help.autodesk.com/cloudhelp/2022/ENU/InventorETO/files/GUID-3D67A3C4-1DA0-428F-8989-DB730C167FC8.htm
  A 2025 thread had loading trouble when a copy sat in both roaming profile and ProgramData. [U]
  https://forums.autodesk.com/t5/inventor-programming-forum/add-in-missing-in-list-despite-following-all-the-instructions/m-p/13746580
- `.bundle` + `PackageContents.xml` (Autodesk Autoloader) in `%APPDATA%\Autodesk\ApplicationPlugins` (per user) or
  `C:\ProgramData\Autodesk\ApplicationPlugins` (all users): forum says it worked for Inventor 2015 add-ins; no Inventor
  page confirming current behaviour or the Inventor `AppType`/`SeriesMin` values was found. [U]
  https://forums.autodesk.com/t5/revit-api-forum/autoloader-folder-applicationplugins/td-p/5556540 ;
  autoloader white paper https://forums.autodesk.com/autodesk/attachments/autodesk/130/395092/1/Autodesk%20Autoloader%20White%20Paper.pdf
- **iLogic without an add-in:** since **Inventor 2023**, external rules and global forms can be put on the ribbon by
  the user (right-click ribbon → Customize User Commands → filter "iLogic Rules"/"Forms"); icon = PNG 16/32 px named
  after the rule; only external rules; renaming the rule removes the button. **No way found for a rule to add a
  ribbon button by itself** (an unanswered forum question). [S]
  https://help.autodesk.com/cloudhelp/2023/ENU/Inventor-WhatsNew/files/GUID-02DD6AF8-1E27-4E5D-A9E8-50F3D53F1626.htm ;
  https://forums.autodesk.com/t5/inventor-programming-forum/add-ilogic-rule-to-ribbon-panel-with-an-ilogic-rule/m-p/12327411
- Ribbon buttons from an add-in: `ControlDefinitions.AddButtonDefinition` + `UserInterfaceManager.Ribbons("Assembly")
  .RibbonTabs(...)`, own tab or panel; "ZeroDoc" ribbon exists for no-document state. [B]

### 2. In-process vs out-of-process cost
- Autodesk dev blog ("Improving Your Program's Performance", Brian Ekins): **100,000 calls of one property: 74.8 s
  out-of-process vs 0.24 s in-process (312×)** – a synthetic test of call overhead; real calls that make Inventor work
  narrow the gap. ≈ 0.75 ms vs 2.4 µs per call. [S] https://blog.autodesk.io/improving-your-programs-performance/
- Getting Started help: in-process (add-in, VBA, iLogic) is faster; suggested hybrid = add-in does the work, exe calls
  it. Inventor gives the UI priority and lets out-of-process calls "slip in". [S]
  https://help.autodesk.com/cloudhelp/2018/ENU/Inventor-API/files/GettingStarted.htm ;
  https://forums.autodesk.com/t5/inventor-programming-forum/performance-in-an-external-process/m-p/5210535
- Walking a 16,000-component assembly: **~90 s** (forum, mode not stated) [U]; Apprentice traversal "super fast"
  compared with an open document [U]. `AllLeafOccurrences` returns parts only (no sub-assemblies). [U]
  https://forums.autodesk.com/t5/inventor-programming-ilogic/efficient-way-to-loop-through-hundreds-of-occurrences-in/td-p/8104879 ;
  https://forums.autodesk.com/t5/inventor-customization/assembly-allleafoccurrences-using-apprentice/m-p/5791279
- Autodesk help: a typical 10k-component assembly needs ~3 GB fully loaded; "typical large" = 3,000–5,000 occurrences /
  1,000–2,000 parts. [S] https://help.autodesk.com/cloudhelp/2023/ENU/Inventor-Help/files/GUID-BB405F71-C26F-4FDC-A8F3-2242DB9F50B1.htm ,
  https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-Help/files/GUID-F09444D4-4C81-4289-BDEF-157A8232110A.htm
- **Express mode:** opens 3–5× faster from cached graphics; components load when accessed; "some commands not
  available" (no list). API: `AssemblyDocument.IsOpenExpress` (read/write, only True→False = load full); open Express via
  `OpenWithOptions`. **No list of API calls that fail in Express mode was found; whether constraints need a full load:
  unknown.** [S/U] https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-34C9AE4C-EDA7-4E46-AD51-3383A67FF1B9.htm ;
  https://help.autodesk.com/cloudhelp/2023/ENU/Inventor-API/files/AssemblyDocument.htm

### 3. Export / geometry
- STEP export of big assemblies: forum reports of **over an hour** for a ~373 MB STEP, freezes, crashes with hidden scan
  data; no official benchmark. [U] https://forums.autodesk.com/t5/inventor-forum/exporting-large-assembly-into-a-step-file/m-p/11896413 ;
  https://forums.autodesk.com/t5/inventor-forum/inventor-performance-translating-native-to-stp-files/m-p/11537346
- Native **glTF/.glb export since Inventor 2023**; **USDz export** listed under "Translators Enhancement for 2023" in the
  2026 What's New (the 2023 page snippet did not list it – year [U]); ASCII file names only. User: USDz export worked in
  2025 with a coordinate-system problem. [S/U]
  https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-WhatsNew/files/GUID-EF5ADBDC-BB7F-4CB2-B991-C4645F8C4A18.htm ;
  https://forums.autodesk.com/t5/inventor-forum/usdz-export-not-working/m-p/12303246 . Third party: ProtoTech glTF /
  USD exporters (Inventor 2024–2027, paid). https://prototechsolutions.com/3d-products/inventor/gltf-exporter/
- Own tessellation: `SurfaceBody.CalculateFacets` (new mesh at a tolerance, double precision, smaller tolerance = more
  time); `GetExistingFacets` (stored display facets, single precision, fails if the tolerance is not one stored – list
  them with `GetExistingFacetTolerances`); `CalculateFacetsAndTextureMap`; Proxy variants for assembly context. **No
  timings found.** [S] https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/SurfaceBody_GetExistingFacets.htm ,
  https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/SurfaceBody_CalculateFacets.htm
- Per-face colour: `Face.Appearance` (Asset, read/write, since 2014); a face with no own appearance reports the body's,
  else the component's. Setting per face is "very slow" (Ekins, quoted). Occurrence-level override reading not
  confirmed. [S/U] https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/Face_Appearance.htm ;
  https://forums.autodesk.com/t5/inventor-programming-forum/color-of-a-selected-face/m-p/12794997

### 4. Stable ids / change detection
- **Occurrences have no GUID of their own**; the document GUID/InternalName is the file's and is **copied by Save As**,
  so copies share it. [U forum] https://forums.autodesk.com/t5/inventor-programming-forum/get-the-guid-of-each-occurrence/m-p/12417835
- Reference keys: `ComponentOccurrence.GetReferenceKey` → byte array, back with `ReferenceKeyManager.BindKeyToObject`,
  `KeyToString`/`StringToKey`; B-rep keys need a key context; out-of-memory reported with many face keys (release the
  context). **Survival through rename / replace / pattern regenerate: not documented – test.** [S]
  https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/ComponentOccurrence_GetReferenceKey.htm ;
  https://forums.autodesk.com/t5/inventor-programming-forum/out-of-memory-error-while-working-with-referencekey/m-p/10626209
- `ComponentOccurrence.AttributeSets` suggested as a simpler own-id stamp. [U]
- `Document.DatabaseRevisionId` (GUID of last saved revision; tracks geometry/reference changes, not iProperties) and
  `RevisionId` (changes with iProperties too); `Dirty` flag since open. Store and compare per document. [S]
  https://help.autodesk.com/cloudhelp/2022/ENU/Inventor-API/files/Document_DatabaseRevisionId.htm ;
  https://forums.autodesk.com/t5/inventor-programming-forum/saving-metadata-in-document-file-without-changing-dbrevisionid/td-p/6302121
- Events: `AssemblyEvents.OnOccurrenceChange` (grounded, adaptive, visible, enabled, suppressed, transform – reason in
  context), `OnNewOccurrence` (before/after), `OnDelete` (occurrences and constraints), `OnAssemblyChange` (after any
  structure change, not which one); `ModelingEvents` = features/parameters. [S]
  https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/AssemblyEvents.htm

### 5. Representations, drive settings
- Model States replaced Level of Detail in **2022**: `ComponentDefinition.ModelStates`, `ComponentOccurrence.ActiveModelState`
  (string; was `ActiveLevelOfDetailRepresentation`). [S] https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/ModelStates_Overview.htm
- Positional reps: `RepresentationsManager.ActivePositionalRepresentation`, `PositionalRepresentation.Activate`. [S]
  https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/PositionalRepresentation.htm
- `AssemblyConstraint.DriveSettings` → `StartValue`/`EndValue` (expressions), `IsInitialized` (False = defaults, methods
  fail). [S] https://help.autodesk.com/cloudhelp/2025/ENU/Inventor-API/files/DriveSettings.htm

### 6. Distribution
- **Autodesk App Store Publisher Agreement:** commission currently **0.0 %** (Autodesk may change it); publisher handles
  copy protection; app must work right after install; standard EULA with Exhibit A minimum terms; Autodesk may screen,
  refuse, remove; every change re-submitted; review typically 1–3 weeks. Date of agreement not seen. [S]
  https://apps.autodesk.com/Content/pdf/Publisher.pdf ; https://apps.autodesk.com/Publisher/ProductGuidelines
  (the store is being renamed "Design and Make Marketplace", marketplace.autodesk.com).
- Inventor publisher guidelines: default store installer runs as **Windows admin**, Autodesk's installer template
  strongly recommended; no manual copying. Signing requirement for store bundles: **not found [U]**.
  https://aps.autodesk.com/marketplace/publisher-center/inventor-publisher-guidelines
- **Signing:** Add-In Manager shows Signed / Unsigned / Untrusted / Revoked / Expired / Invalid; help page "Security:
  Unsigned file"; Autodesk recommends signing since 2016; an unsigned add-in DLL gets a security warning; trusted paths via
  `AddInLoadRules.xml` (2026 place: `%ProgramFiles%\Autodesk\Inventor 20xx\Preferences\`). Self-signed works when the
  cert is in both Trusted Root and Trusted Publishers. [S/U]
  https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-23AA94F0-DA39-4D0F-B9DC-867327F58618.htm ;
  https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-6F30B3FB-D13E-4BA9-9B66-EB323DBC5F5D.htm ;
  https://forums.autodesk.com/t5/inventor-programming-forum/digitally-signing-an-inventor-addin/m-p/8608147
- Own installer, per user, no admin: the per-user `%APPDATA%` .addin folder (and per-user ApplicationPlugins) suggest
  yes; not confirmed for 2027. [U]
- `Autodesk.Inventor.Interop.dll` redistribution: **no licence statement found**; old Autodesk answer: it is in the GAC
  with Inventor, so no need to ship it. [U] https://forums.autodesk.com/t5/inventor-programming-forum/add-in-registration-question/m-p/2375459

---
## Fusion

### 7. Add-ins
- Python or C++ add-ins (desktop). Default folder set in Preferences → General → API; Fusion only scans the default
  locations at start, others added with "+" in Scripts and Add-Ins. Add-in = folder + `.py` + `.manifest` (JSON,
  e.g. `runOnStartup`, `supportedOS`), same names. [S]
  https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/WritingDebugging_UM.htm
- `runOnStartup` may only be the default for a newly found add-in; a wiki claims 2025+ scans
  `%APPDATA%\Autodesk\FusionAddins\` – conflicts with docs [U] https://wiki.adom.inc/adom/fusion-bridge/files/skills/fusion-onboarding/SKILL.md
- Bundles: `.bundle` + `PackageContents.xml` + `Contents\` in `%APPDATA%\Autodesk\ApplicationPlugins` (per user, Windows);
  Mac App Store Fusion is sandboxed, other path. [S] https://aps.autodesk.com/marketplace/publisher-center/fusion-publisher-guidelines ;
  https://blog.autodesk.io/fusion-app-paths/
- Guidelines: don't make a new toolbar panel – use an existing one or the Add-Ins panel. [S] (same guidelines page)

### 8. Export / cost
- ExportManager has STEP, OBJ (Occurrence/Component/Body, units cm default), STL, SMT, Fusion archive and
  **`createUSDExportOptions`** (no detail page found). STEP option `wantTempIds`. [S]
  https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/ExportManager.htm
- Meshes: `meshManager.displayMeshes` (bestMesh) "much faster" than `TriangleMeshCalculator` (reuses existing mesh); no
  texture coords then (old thread). No timings. [U] https://forums.autodesk.com/t5/api-and-scripts/retrieve-mesh-data-from-api/m-p/6893438
- API runs on the main thread; Python wraps the same C++ calls (little Python-vs-C++ gain); reports of ~0.3 s per
  `occurrence.transform` set and attribute creation slowing with attribute count. [U]
  https://forums.autodesk.com/t5/fusion-api-and-scripts-forum/occurence-transform-is-super-slow/m-p/8832408 ;
  https://forums.autodesk.com/t5/fusion-api-and-scripts-forum/attributes-add-takes-longer-and-longer-to-process-in-the-python/m-p/10780257
- Size: Autodesk AU handout: upper limit "above 2000 parts" depending on hardware; users report slowdowns at ~2,000.
  No STEP-export timings found. [U] https://static.au-uw2-stg.autodesk.com/handout_10167_CP10167_20Fusion_20360_20Large_20Model_20Management.pdf

### 9. Ids / changes
- `Occurrence.entityToken` (since Sept 2020): save and resolve with `Design.findEntityByToken`; **token strings can
  change over time – never compare strings, resolve and compare entities**; a defect where an occurrence token bound to
  a component (Save As copy) – fix status unknown. [S/U]
  https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/Occurrence_entityToken.htm ;
  https://forums.autodesk.com/t5/fusion-api-and-scripts-forum/entitytoken-not-unique-in-one-design/td-p/9976940
- `DataFile.versionNumber` / `latestVersionNumber`, `DataFile.id` (= APS item id); `Application.documentSaved` fires
  before the version number updates (cloud upload). [S]
  https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/DataFile.htm
- `Component.id` uniqueness/persistence: not found [U]; `fullPathName`, attributes: [B].

### 10. Licences / store
- Personal use: non-commercial only; scripts, API and App Store add-ins still allowed. Whether a hobbyist may test a
  commercial add-in: not addressed (testing ≠ commercial work is a reading, not a rule) [U].
  https://www.autodesk.com/products/fusion-360/blog/changes-to-fusion-360-for-personal-use/ ;
  https://autodesk.com/support/technical/article/Do-I-qualify-for-free-use-of-Fusion-360
- Same Autodesk App Store / Marketplace + Fusion publisher guidelines; add-ins install without the store (copy folder /
  "+" in the dialog). [S]

### 11. Existing products
- **KeyShot** LiveLinking plugins (Fusion confirmed; Inventor plugin listed among KeyShot plugins [U]): update geometry
  keeps materials/views/animations; v1.6 "update transformations via LiveLinking"; **joints not carried – animation made
  in KeyShot**; components misplaced with joints/position captures (users). [S/U]
  https://manuals.keyshot.com/plugins/Fusion_Plugin_Release_Notes.htm ; https://manuals.keyshot.com/kss2025/manual/livelinking.html
- **Unreal Datasmith** imports Inventor files directly (up to 2025); Fusion not listed; Twinmotion Direct Link plugins
  exist for Revit/Archicad/Rhino/SketchUp – none for Inventor/Fusion found. [S]
  https://dev.epicgames.com/documentation/en-us/unreal-engine/datasmith-supported-software-and-file-types
- **Omniverse:** no Inventor or Fusion connector (Fusion request OM-66200); Creo connector carries no joints and no
  live sync. [S] https://forums.developer.nvidia.com/t/looking-for-a-fusion-360-connector/230999 ;
  https://forums.developer.nvidia.com/t/exporting-ptc-creo-assemblies-with-mechanism-joints-to-omniverse/328829
- Not searched: SimLab, Blender add-ins.

## Not confirmed / open
Express-mode API limits; reference keys through rename/replace/pattern; Inventor bundle AppType; App Store signing rule;
interop DLL licence; .NET 8 add-ins on 2027 (sources disagree); Fusion USD options detail; Fusion entityToken across
versions; any measured CalculateFacets / STEP-export / Fusion-call timings.
