# 0562 – how three CAD programs look (research notes, read 7 Dec 2026)

**Research notes only – these names never go into the app, the guide, the site or a picture** (study rule). Nothing of
theirs is copied into the repository: no screenshot, logo, icon, theme or colour file.

**What could be read from here:** the vendor help hosts (help.autodesk.com, help.solidworks.com) are **not reachable from
this web machine** (the session's network allows only a few hosts; a fetch failed with "host not found"). What is below
comes from web-search result summaries of those pages (their address given), not from the pages themselves – each line
says so. **No colour value (RGB) of any program was found in any source.** So the drafts in `cad_modes.py` are
**Fresing's own values**, made to give the same *kind* of look the notes describe (light UI, a soft gradient behind the
model, a blue selection) – not a copy of any program.

Legend: **[vendor, summary]** = a vendor help page, seen only as a search summary · **[forum]** = a user forum / third
party · **[commonly reported]** = said in many places, no source found from here – treat as unconfirmed.

## Autodesk Inventor (2025–2027)

| What | Found | Source |
| --- | --- | --- |
| UI theme | Two: **Dark** (icons on dark grey) and **Light** (icons on white); "Amber" icons only with Light; set in Application Options > Colors; a restart applies it | [vendor, summary] help.autodesk.com/cloudhelp/2027/ENU/Inventor-Help/files/GUID-62188BB2-1880-4CDA-91DB-10237FC3ED99.htm (same page 2025, 2026) |
| Default theme | Light since 2019 | [commonly reported] |
| 3D view background | A **colour scheme** list with preview + "Customize Schemes"; background **1 Color**, a **gradient**, or an image | [vendor, summary] same page; Customize Color Scheme GUID-6B247687-240E-4FD7-B206-9F1D3B6BC0F3 (2026, not opened) |
| Scheme names | "Presentation" (named by a user who switches to it, with "1 Color", for screenshots); "Sky" a gradient, "Presentation" white | [forum] forums.autodesk.com …/quick-color-scheme-change/idc-p/12686211 · [commonly reported] |
| Gradient direction, default scheme | not found | – |
| Floor / grid | a ground reflection setting on the Colors tab; no grid in part / assembly by default | [vendor, summary] · [commonly reported] |
| Selection | blue | [commonly reported] |
| Preselection (hover) | "Enable Prehighlight" under Highlight on the Colors tab; colour not found | [vendor, summary] |
| Edges on shaded parts | "Shaded with Edges", dark edges | [commonly reported] |

## SOLIDWORKS (2016–2024 help)

| What | Found | Source |
| --- | --- | --- |
| Colours page | Tools > Options > System Options > Colors names **Viewport Background**, **Top Gradient Color**, **Bottom Gradient Color** – so a plain or a two-colour (top / bottom) background | [vendor, summary] help.solidworks.com/2020/English/SolidWorks/sldworks/HIDD_OPTIONS_SYSTEM_COLORS.htm |
| UI brightness | "Light (default), Medium Light, Medium, Dark" – not confirmed whether this is the interface or the view | [vendor, summary] same page |
| Default background | a light blue-grey gradient | [commonly reported] |
| Floor / grid | no grid in a part; a floor only in scenes (RealView / PhotoView) | [commonly reported] |
| Selection | **Selected Item 1** (seeds of a pattern: Selected Item 2); highlight schemes Blue / Green / Orange offered; default blue | [vendor, summary] same page · [commonly reported] |
| Preselection (hover) | **Dynamic highlight** (a setting); colour orange | [vendor, summary] help.solidworks.com/2016/English/SOLIDWORKS/sldworks/c_Highlighting.htm · [commonly reported] |
| Edges on shaded parts | "Shaded With Edges", black edges | [commonly reported] |

## Autodesk Fusion

| What | Found | Source |
| --- | --- | --- |
| UI theme | light grey UI; a **dark theme in preview** ("UI Theme Preview (dark mode)") | [forum] forums.autodesk.com/t5/fusion-support-forum/ui-theme-preview-dark-mode-feedback-amp-discussion/td-p/13284919 |
| Preferences | General, Render (Ground Plane: ground shadows / reflections), Graphics | [vendor, summary] help.autodesk.com/cloudhelp/ENU/Fusion-GetStarted/files/GUID-878489CD-3A23-4303-8450-C2F4F8E410B1.htm |
| 3D view background | an environment ("Photo Booth" named in forum posts); a light grey-blue gradient | [forum] …/pointer-highlight/m-p/11817281 · [commonly reported] |
| Floor / grid | the modelling view shows a grid and a ground plane; after Restore Defaults the grid reaches the horizon | [forum] …/ground-plane-can-t-disable-ground-plane-in-preferences-after/td-p/9580954 · [commonly reported] |
| Selection | blue (a user's report with Display Selection Style = Normal) | [forum] |
| Preselection (hover) | always on; only its style can be changed (Graphics) – staff answer | [forum] …/is-there-a-way-to-disable-preselection-highlighting/m-p/5930406 |
| Edges on shaded parts | "Shaded with Visible Edges" | [commonly reported] |

## What the three share (and what the drafts take from it)

1. **A light interface by default** (all three; dark is a choice in two, a preview in the third) → the drafts' light
   modes start from **Fresing Light** (0549 pick 3).
2. **A soft gradient behind the model** (two describe a top / bottom gradient, the third an environment that looks like
   one), not a flat mid grey as Blender Light's #646464 → Blender 5.2.3 has it: `view_3d.space.gradients`.
3. **A blue selection** (all three, commonly reported) and **a hover / preselection highlight** (all three; colour
   unconfirmed) → a selection colour; hover: see the report (Blender has none outside the app's pickers).
4. **Edges on shaded parts by default** (all three, commonly reported) → not a theme field in Blender: LATER (report).
5. **Grid:** two show none in a part by default, one shows a grid on a ground plane → the drafts keep Blender's floor
   grid, quiet (it follows the background by rule).

**Close enough to share a mode:** the notes give no difference between Inventor's and SOLIDWORKS' default looks that
this machine could confirm (both: light UI, blue-grey gradient, blue selection); Fusion's is described as lighter and
more neutral grey. Hence two light drafts ("Cool light", "Soft light") and one dark ("Cool dark") rather than one per
program.

**To confirm on a PC with the programs** (the owner, if he wants exact matches): the default scheme's background colours
and direction, the selection and preselection colours – read from each program's own colour dialog and written in this
file as numbers (rounded), never as a screenshot.
