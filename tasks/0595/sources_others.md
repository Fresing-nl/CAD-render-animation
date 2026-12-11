# CAD add-ins beyond Inventor / Fusion – SolidWorks, Solid Edge, Creo, Onshape
Research helper, read 10 Dec 2026. Not legal advice.

**How it was read:** WebFetch was refused for every vendor host in this session (solidworks.com, onshape.com, ptc.com
did not resolve – the session's network does not allow them). Every fact below comes from **search-result snippets**
(the search tool's summary of the page), so by the brief's rule **all of it is "unconfirmed (snippet)"**. Where the
snippet came from the vendor's own page it is marked *[vendor]*; third-party pages *[3rd]*; forums *[forum]*.
To confirm: allow the hosts and fetch the URLs listed, or have a person read them. No repository code was read, so no
code licences apply.

## 1. SOLIDWORKS (Dassault Systèmes)
- **Technology:** in-process COM add-in (C#/.NET or C++) implementing SwAddin; DLL registered with regasm/regsvr32.
  [vendor] help.solidworks.com/2021/english/api/sldworksapiprogguide/OVERVIEW/Using_SwAddin_to_Create_a_SOLIDWORKS_Addin.htm
- **Mates:** `IComponent2::GetMates` returns IMate2 (or IMateInPlace) per component; `IMate2::MateEntity(i)` +
  `GetMateEntityCount`; `IMate2::Type`; `IMate2::MinimumVariation / MaximumVariation` (m or rad, distance/angle mates
  only); limit distance/angle mates via `IDistanceMateFeatureData::MinimumDistance` (valid only when
  `IsAdvancedMate` true). [vendor] help.solidworks.com/2025/English/api/sldworksapi/…IComponent2~GetMates.html;
  …/2026/english/api/sldworksapi/…IMate2~MaximumVariation.html; …/2023/…IDistanceMateFeatureData~MinimumDistance.html.
  Hinge/slot mate enums not confirmed.
- **Stable ids:** `IModelDocExtension::GetPersistReference3` → byte array, meant to "return to an item between
  sessions"; tied to one model, internal form may change between rebuilds/releases but lookup stays consistent.
  [vendor] help.solidworks.com/2022/…IModelDocExtension~IGetPersistReference3.html. Forum report: did not survive
  Save As / derived configurations [forum] 3dswym…getobjectbypersistreference3-problem. Component2.Name2 as an id: not found.
- **Mesh / STEP:** `GetTessTriangles` on IFace2 / IPartDoc / IComponent2 (9 floats per triangle, metres; "for graphics
  display"); on components "only when the component is loaded as lightweight"; `GetTessTriStrips` shares vertices.
  [vendor] help.solidworks.com/2026/English/api/sldworksapi/…IFace2~GetTessTriangles.html. STEP export speed on big
  assemblies: no source found.
- **Install:** CLSID under **HKLM\SOFTWARE\SolidWorks\AddIns** (mandatory, makes it appear in the list) + optional
  **HKCU\Software\SolidWorks\AddInsStartup** (load at start, 1/0). [vendor] Using_SwAddin page above;
  [3rd] codestack mirror jiaqiwang969.github.io/solidworks-GPT/docs/codestack/solidworks-api/deployment/manual
  ("keys added to HKEY_LOCAL_MACHINE are mandatory"; regasm "usually requires … administrator"). No source for a
  per-user, no-admin install → **assume one elevated install** (differs from Fresing Render's no-admin installer).
- **Partner programme:** Solution Partner Program – accepted applicants "receive four (4) licenses of SOLIDWORKS 3D
  CAD" [vendor] solidworks.com/sites/default/filesd10/26docs01/SPP_APPLICATION_QUESTIONNAIRE_Jan2026.pdf; older FAQ:
  "$100 processing fee for each additional license" [vendor, old] solidworks.com/sw/partners/faq.htm. Membership fee:
  not found.
- **Tester licences:**
  - Student / education EULA: "EDUCATIONAL USE ONLY and NOT FOR COMMERCIAL USE"; may not use generated files "for any
    commercial purpose" [vendor, 2012] solidworks.com/sw/docs/EDU_Student_Edition_EULA_US_May_2012.pdf; current free
    student agreement (solidworks.com/support/free-student-license-agreement) not readable here; 3rd-party summaries:
    excludes commercial, consulting, research, work for hire, internships [3rd] solidsworks.com/solidworks-for-students.
    → testing a company's add-in on it: **not allowed as far as read**.
  - 3DEXPERIENCE SOLIDWORKS for Makers: US$48/yr list (promos $24), personal/non-commercial, sales ≤ US$2,000/yr;
    **"not compatible with third-party add-ins"** [vendor] solidworks.com/solution/solidworks-makers; 3ds.com/store/faq/makers
    → **useless for add-in testing**.
  - Trials: online trial 7 days [3rd] solidsolutions.co.uk/solidworks/solidworks-trial.aspx; desktop trial up to 30
    days via reseller [3rd] same + hawkridgesys.com/solidworks-free-trial (7/15/30 days). The online trial runs hosted
    in a browser – whether an own add-in can be installed: **not found** (probably not).
  - Paid: 3DEXPERIENCE SOLIDWORKS Standard **quarterly US$846** excl. VAT [vendor] 3ds.com/store/3dexperience-solidworks-…;
    annual US$2,820 [vendor] solidworks.com/how-to-buy/3dexperience-solidworks-plans-and-pricing; EUR: 3,480 €/yr
    [vendor, es page]; quarterly ~€348/month billed quarterly (≈ €1,044) [3rd reseller] ohmycad.com/en/official-price-list-3dexperience-solidworks/.
    List prices, not quotes. Whether 3DEXPERIENCE ("Connected") SOLIDWORKS loads own COM add-ins: API help says macros
    mostly work [vendor] help.solidworks.com/2026/English/api/sldworksapiprogguide/Overview/SOLIDWORKS_Connected.htm –
    add-ins **unconfirmed**.

## 2. Solid Edge (Siemens; now "Designcenter Solid Edge")
- **Technology:** COM add-in (.NET or C++), registered on the PC; Siemens KB "How to register and unregister custom
  .Net AddIn" [vendor] support.sw.siemens.com/en-US/okba/PL8784674/… (steps not readable). HKCU vs HKLM: not found.
- **Relationships:** `Relations3d` from AssemblyDocument or Occurrence; types AxialRelation3d, PlanarRelation3d,
  GroundRelation3d (+ Angular, Point, Path, Gear, RigidSet); `Occurrence1/Occurrence2`.
  [vendor] support.industrysoftware.automation.siemens.com/trainings/se/107/api/SolidEdgeAssembly~Relations3d.html.
  Limits (ranges on offsets) and stable ids: **not found**.
- **Mesh/STEP:** not researched (budget).
- **Tester licences:**
  - Community Edition: "personal use and may not be used for commercial purposes"; files can't open in commercial
    versions; never expires [vendor] resources.sw.siemens.com/en-US/download-solid-edge-community-edition.
  - Student Edition: free, 12 months, "intended for academic course work"; Academic Supplemental Terms apply
    [vendor] resources.sw.siemens.com/en-US/download-solid-edge-student-edition.
  - Trial: "45-day access to the full version" [vendor] solidedge.siemens.com/en/?p=474 (the same figure is in a 2011
    post; current length unconfirmed); governed by the EULA + "Trial & Loan" supplemental terms [vendor]
    siemens.com/en-gb/company/customer-partner-terms/sw-terms/solid-edge-trial/ (clause text not read).
  - Paid: month-to-month, **"first month for US $1"** for new customers, cancel anytime [vendor]
    siemens.com/en-us/products/designcenter/solid-edge/pricing/; G2: X Advanced $312/mo, X Premium $413/mo (billed
    annually) [3rd] g2.com/products/designcenter-solid-edge/pricing.
  - Solid Edge for Startups: free 1 year, up to 3 Premium licences, ≤ 3 years in business, < US$1 M funding and
    revenue [vendor] solidedge.siemens.com/en/free-software/startup.

## 3. PTC Creo
- **Technology:** Creo TOOLKIT (C) and Object TOOLKIT C++ – paid extra; Object TOOLKIT Java; **J-Link = "OTK Java Free"**
  using only the license-free pfc package – no licence [vendor] ptc.com/en/support/article/CS190307 (snippet); Creo
  Web.Link / Creo.JS also exist (pfc docs on support.ptc.com).
- **Licences:** Pro/TOOLKIT "not included in the basic license … requires an additional license", extension
  SPN-3127-L [forum] community.ptc.com/t5/Customization/Pro-E-Customization-API-license-cost/…; an **unlocked** TOOLKIT
  app "does not require any of the Creo TOOLKIT license options to run"; unlocking (protk_unlock) needs a TOOLKIT
  licence on the developer's side [vendor] support.ptc.com/help/creo_toolkit/protoolkit_pma/r13/usascii/creo_toolkit/user_guide/toolkitlic.html;
  licensed OTK Java apps need a runtime licence at the client [vendor] support.ptc.com/help/creo_toolkit/otk_java_plus/…/Unlocking_Running_and_Signing_….html.
  TOOLKIT price: not published. PTC Partner Advantage terms: not found.
- **Joints:** `ComponentFeat.GetConstraints()` / `GetConstraintsWithCompPath()` (placement constraints) [vendor]
  support.ptc.com/help/creo_toolkit/otk_java_plus/…/c-pfcComponentFeat-ComponentFeat.html. Mechanism **connections**
  (pin, slider, cylinder, planar, with min/max limits in the UI) – an API that reads their type and limits: **not found**
  (only `WAssembly.GetConnectors`). Stable ids (feature ids): not researched.
- **Export:** `pfcModel.Export` with `pfcSTEPExportInstructions` (STEP3D variant deprecated since Creo 5),
  `ExportIntf3D` [vendor] support.ptc.com/…/t-pfcModel-STEPExportInstructions.html. Native glTF: none found.
- **Tester licences:** Student Edition – free, 1 year, personal use at home, cannot open commercial files [forum/vendor
  PDF] community.ptc.com … Creo Academic Edition vs Student Edition.pdf; Creo University Free Edition "not intended to
  be used for government, commercial, or other organizational use" [vendor] ptc.com/en/academic-program/academic-products/free-software/creo-college-download.
  Trial: "fully functional **14-day** trial" (older pages 30 days) [vendor] ptc.com/en/products/creo/trial.
  Paid: Creo Design Essentials ~US$3,190/user/yr [3rd] capterra (Mar 2026); no monthly route found.

## 4. Onshape (PTC, cloud)
- **Technology:** no local add-in. REST API with API keys or OAuth2; apps as HTTPS pages in an iframe (Element right
  panel / element tabs) registered in the dev portal (cad.onshape.com/appstore/dev-portal); App Store apps must use
  OAuth2 [vendor] onshape-public.github.io/docs/app-dev/extensions/, …/element-right-panel/. For Fresing Render the
  natural route is Blender itself calling the REST API (no install inside Onshape).
- **Mates:** assembly features endpoint `assemblies/d/{did}/{wvm}/{wvmid}/e/{eid}/features`, parameter `mateType`
  (REVOLUTE, SLIDER, CYLINDRICAL, PLANAR, BALL, FASTENED …) [forum] forum.onshape.com/discussion/11460/…; limits
  exist per mate (min/max) in the UI [vendor] cad.onshape.com/help/Content/Assembly/revolute_mate.htm – their JSON
  field names: **not confirmed**.
- **Ids:** Part ids "only expected to be valid during … a session", may change [vendor] onshape-public.github.io/docs/api-intro/architecture;
  an Onshape employee: fixed at a given version/microversion [forum]; `idtranslations` maps ids from an older
  microversion [vendor] onshape-public.github.io/docs/api-adv/associativity. Occurrence paths: not researched.
  → "Update" can diff document **versions/microversions** and translate ids.
- **Export:** async translations to STEP, glTF (assembly, `flattenAssemblies`), Parasolid, STL [vendor]
  onshape-public.github.io/docs/api-adv/translation.
- **API limits:** annual caps: Free / Standard 2,500 calls per user/yr, Professional 5,000, Enterprise 10,000; API-key
  and private-OAuth calls count, **publicly listed App Store apps' OAuth calls do not**; revised 10 Oct 2025 [vendor]
  onshape-public.github.io/docs/auth/limits. One Update = several calls (features, translation start, poll, download).
- **Distribution:** developer licences "available at no-cost upon request"; paying customers need none; commercial
  listing terms "provided during the onboarding process" (revenue share not published) [vendor] onshape.com/en/app-integrations/faq.
- **Tester licences:** Free plan – "non-commercial" for creating/editing IP, all documents public [forum quoting
  terms; vendor help] cad.onshape.com/help/Content/Plans/subscriptions_and_payment_faqs.htm; Education – "solely for
  classroom instruction, student learning projects … not for … commercial, or other organizational use" [vendor help].
  Paid: Standard US$1,500/user/yr, Professional US$2,500/user/yr, Professional "Try for free"; Discovery Program up to
  6 months free for qualified users [vendor] onshape.com/en/pricing. Monthly billing: not found.

## 5. For comparison – Autodesk Developer Network
ADN current page: 1,750 (1 user) / 3,000 (2–5), currency not labelled; older page US$1,400 / 2,400 / 4,000, calendar
year; free for university and startup developers (older page) [vendor] aps.autodesk.com/developer/overview/autodesk-developer-network-membership.

## 6. Table
| Program | Technology | Joints in API | Stable ids | Install route | Student/free licence allows testing a company's add-in? | Cheapest trial / paid |
|---|---|---|---|---|---|---|
| SOLIDWORKS | .NET/COM add-in (SwAddin) | Yes: IMate2 type, entities, variation; limit mates | PersistReference3 (byte array; fragile on Save As per forum) | own installer, HKLM AddIns key → admin needed (no per-user route found) | No – edu "not for commercial use"; Makers blocks third-party add-ins | Desktop trial via reseller 7–30 d (free); 3DEXPERIENCE Standard US$846/quarter list; Solution Partner = 4 licences (fee unknown) |
| Solid Edge | COM add-in (.NET/C++) | Yes: Relations3d axial/planar/ground/angular…; limits not confirmed | not found | own installer, registration (HKCU/HKLM not found) | No – Community "not for commercial purposes", Student "academic course work" | Trial 45 d (unconfirmed current); first month US$1, then ~US$312–413/mo; Startups program free if eligible |
| Creo | TOOLKIT C (paid), OTK Java, J-Link free | Placement constraints yes; mechanism connections + limits **not found** | not researched | copy + protk.dat / config; unlocked TOOLKIT app needs no user licence; J-Link free | No – Student personal at home; University edition not for commercial use | 14-day trial; ~US$3,190/yr; TOOLKIT licence price unknown |
| Onshape | REST API + OAuth; iframe apps; no local add-in | mateType per mate feature; limits exist, field names unconfirmed | part ids per version/microversion + id translation | nothing in Onshape; Blender calls the API (API key / OAuth) | Free plan non-commercial + public docs; Education not commercial; **free developer licence on request** = the clean route | free developer licence; Professional trial; Standard US$1,500/yr |
