# 0672 – How other CAD programs move the 3D view (research notes)

Read 13–14 Dec 2026. Private research notes for a findings-only study. Nothing is copied from the programs (no pictures,
icons, long quotes). Vendor help sites were blocked by the network proxy; facts come from web-search snippets of those
pages (which show the search engine's summary, not always the page itself), FreeCAD's source on raw.githubusercontent.com
and Blender's manual (docs.blender.org 5.2, fetched whole).
Source tags: **[V]** vendor page via search snippet · **[FC]** FreeCAD source, `main` branch, files in `src/Gui/Navigation/`
(no commit hash recorded) · **[BM]** Blender manual 5.2 (fetched) · **[F]** forum / blog / third-party via snippet ·
**[C]** commonly reported, not confirmed · **nf** = not found.
Many cells are therefore thin. Where a cell says nf, nothing was seen that day; it does NOT mean the program lacks it.

## 1. Main table (default settings, Windows, 3-button mouse with wheel)

| Program | Orbit (button + modifier; kind; centre) | Pan | Wheel zoom (which way = in; to pointer?); drag-zoom; reverse setting | Fit / Home |
|---|---|---|---|---|
| **Inventor** | Shift + MMB drag, or F4 then LMB drag [V Autodesk snippets: Fusion blog, Inventor keyboard reference]. Free vs constrained, centre: nf | MMB drag; or F2 then LMB [V] | Wheel zooms [V]; direction in: nf; to pointer: nf. Drag-zoom: F3 then LMB [V]. Reverse: Application Options > Display > 3D Navigation > Zoom Behavior > Reverse direction [F, Autodesk forum]. Since 2022 MMB, Ctrl+MMB, Shift+MMB can be reassigned to pan/zoom/orbit [V] | Home view via ViewCube home icon (Fusion text, see 5); Fit: nf |
| **Fusion** | Shift + MMB drag (Fusion preset) [V Autodesk blog]. Centre/free-vs-constrained: nf | MMB drag [V] | "Roll middle mouse button" or Ctrl+Shift+MMB [V]. Direction in, to pointer: nf. Autodesk blog says the direction can be changed (setting name not confirmed) [V/F]. | F6 resizes view to fit the window, with any preset [V, Fusion preferences page via snippet]; Home = ViewCube home icon [V] |
| **SolidWorks** | MMB drag (parts/assemblies) [V help]; Fusion's SolidWorks preset gives the same [V]. Rotation centre options exist under View options (names not confirmed) | Ctrl + MMB drag [V; 2010/2014 help; not in the 2019 page snippet, so verify] | Wheel zooms **to the pointer** [V "To zoom to the position of the pointer"]; a View command "Zoom About Screen Center" switches that [V]. Drag: Shift + MMB [V]. Reverse: Tools > Options > System Options > View > "Reverse mouse wheel zoom direction"; it does not change Shift+MMB zoom [V/F]. Direction in by default: nf | Fit: F key and Shift+Z / Z are commonly listed, nf in snippets. "Zoom to fit" on a standard view is an option [V, old help] |
| **NX** | MMB drag [V Siemens forum snippets; Abaqus doc table [F]]. Centre: nf | MMB + RMB drag [F, same] | Wheel zooms; **since NX 10 forward = zoom in** (Customer Defaults > Gateway > View Operations > Mouse Wheel > Direction: "Forward to Zoom In" / "Backward to Zoom In"; needs restart) [V Siemens KB via snippet]. To pointer: a forum comment says zoom centres on the cursor [F]. Drag: MMB + LMB [F] | Fit: nf in snippets (older posts say F6 zoom, F7 rotate [F, 2010–13]) |
| **Creo** | MMB drag. This is from Creo View/Illustrate docs ("PTC Creo navigation mode") – Creo Parametric itself not confirmed [V] | Shift + MMB [V, same caveat] | Ctrl + MMB drag = zoom [V, same caveat]. Wheel: direction in nf; reverse setting: config.pro `USE_INVERTED_MOUSEWHEEL_ZOOM yes` from Creo 3.0 on [V PTC article CS133100 via forum quote] | Default orientation: nf. Spin centre can be shown and set (View > Orientation > Reorient > Preferences); MMB click on a point once set a persistent spin centre [F, PTC community] |
| **CATIA V5 / 3DEXPERIENCE** | V5: MMB held + RMB (or LMB) drag rotates [F via Creo View's "CATIA V5 compatible" mode text; unclear if it is CATIA's own]. 3DEXPERIENCE: nf | MMB drag [F, same] | MMB held then LMB/RMB drag = zoom [F, same]. Wheel direction, reverse option: nf (a 3DEXPERIENCE forum question "reverse mouse wheel zoom in CATIA V6" exists, answer not seen [F]) | "Fit All In" in View menu [F]; users map Home or Space to it [F] |
| **Solid Edge** | MMB drag, about the centre of the model range; MMB click on an edge/vertex/face sets the rotation point (stays across commands); Alt+MMB click cancels it [V Siemens blog "25 uses of the scroll wheel"] | Shift + MMB drag [V] (list also gives RMB+Ctrl+Shift [V]) | Wheel zooms, direction in nf; Draft: wheel can be switched to pan. Reverse-zoom option exists (Options > General; also in Draft) [V]. Ctrl+Shift+wheel = perspective, 12 levels [V] | Double-click wheel = Zoom Fit (Ctrl + double-click in Draft = fit background sheet) [V]. Blog says no single-letter hotkeys such as F for Fit [V, old] |
| **Onshape** | RMB drag on Windows [V Onshape help; Toolpath doc says the same [F]]. Alt "animates to the nearest floor-level view" [V] | MMB drag; 2D: Ctrl+RMB or MMB [V] | Wheel zooms [V/F]; direction, pointer, drag-zoom: nf. Presets and custom mapping in My account > Preferences, "Save mouse controls" [V] | nf (help page lists them; snippet cut off) |
| **FreeCAD** (default "CAD" style) | Middle+left, Middle+right, or Shift+right drag [FC CADNavigationStyle.cpp] | MMB, or Ctrl+RMB [FC] | Wheel; or hold MMB and move up/down while LMB/RMB held [FC]. Setting `ZoomAtCursor` default true, `InvertZoom` default true, `ZoomStep` 0.2 [FC NavigationStyle.cpp] – so "invert" is a preference and the default wheel direction is not obvious from the source (not determined). | Fit all: nf here (View > Standard views > Fit all, key V,F per FreeCAD manual [C]) |
| **Blender** (baseline) | MMB drag; Turntable (default) or Trackball ("Orbit Method"); centre = view centre unless "Orbit Around Selection" on; Alt+MMB… "Emulate 3 Button Mouse" (Alt+LMB) [BM] | Shift + MMB [BM] | Wheel or Ctrl + MMB drag [BM]. Wheel forward (up) = zoom in [C]. "Zoom to Mouse Position" option (default off [C]); "Auto Depth" improves it; "Invert Zoom Direction – Wheel" and "– Mouse" [BM] | Home = Frame All; Numpad . = Frame Selected [BM / C] |

## 2. Notes per program

### Autodesk Inventor
- F-key navigation (F2 pan, F3 zoom, F4 rotate, then LMB drag) is in the 2026 keyboard reference [V]. It is the basis of
  Fusion's "Inventor" preset; Autodesk suggests it for laptops with no middle button [V].
- ViewCube option "Fit-to-View on View Change": on = a click turns about the centre of the scene and zooms to fit the scene;
  off = turns about the current pivot, no recentre, no zoom [V 2026 help via snippet, "ViewCube Options Reference"]. Older help
  said "fit to the current selection" [V 2014] – the meaning changed between versions.
- Also: Steering Wheel (View > Navigate) as alternative [V].
- Zoom direction default and zoom-to-pointer: nf. Orbit centre: nf.

### Autodesk Fusion
- Preferences > General > "Pan, Zoom, Orbit shortcuts" dropdown (profile icon > Preferences) [V Fusion preferences reference].
- Presets (Autodesk blog 2025 update): Fusion (default), SolidWorks, Inventor, Tinkercad, Alias, PowerMill [V blog]. The
  preferences page snippet lists "Fusion, Alias, Inventor, SolidWorks" [V]; the blog/page mismatch means the list may have
  changed. Alias and Tinkercad mappings differ between Autodesk pages (not recorded here).
- Preset rows [V blog]: Fusion – zoom wheel or Ctrl+Shift+MMB, pan MMB, orbit Shift+MMB. SolidWorks – zoom Shift+MMB roll,
  pan Ctrl+MMB (Cmd+MMB on Mac), orbit MMB. Inventor – F3/F2/F4 + LMB, Windows only.
- Orbit type (free/constrained) and zoom-at-cursor settings: nf for Fusion.

### SolidWorks
- Spacebar opens the View Orientation dialog; Ctrl+1…7 = Front, Back, Left, Right, Top, Bottom, Isometric; Ctrl+8 = Normal To
  [V/F: 2009 SolidWorks blog; "newer sources agree"]. Ctrl+Space = view selector popup [V, help listing].
- View selector (the cube) opens with Ctrl+Space; whether clicks fit the model: nf.
- Arrow keys rotate in steps (Shift = 90°) – commonly reported [C].

### Siemens NX
- NX 10 and later: forward = zoom in; earlier releases the opposite [V Siemens KB]. Switch in Customer Defaults.
- "Ctrl+MB3" shortcut radial menu has view commands [V blog, body not seen].
- Home/End/F8 keys blog exists (snaps to Isometric / Trimetric / orient?) – content not seen.
- View triad clicks and fit shortcut: nf.

### PTC Creo
- PTC's Creo View / Illustrate docs list three schemes: ProductView, PTC Creo, CATIA V5 Compatible [V PTC help, Illustrate "About the Mouse Navigation Modes"]; these are for viewers, not Creo Parametric.
- Creo Parametric: knowledge-base article CS355147 asks whether the mouse mode and the Ctrl/Shift+MMB settings can change; answer not seen [V]. Standard views key (Ctrl+D = Standard orientation) is commonly reported [C].
- Mouse middle-button assignments cannot be remapped natively; only external tools (AutoHotkey) are suggested [F, PTC community].

### CATIA V5 / 3DEXPERIENCE
- The mouse mappings above come from PTC's description of "CATIA V5 compatible" navigation, so they are second-hand.
- Compass: not confirmed. V5 "Fit All In" in the View menu [F]. No View cube known in V5 [C]; 3DEXPERIENCE has a compass and a view cube-like "view navigation" – nf.

### Solid Edge
- "Quick View Cube" exists [mentioned in passing, F]; behaviour nf.
- Wheel rotates the model in parts/assemblies when held and moved (SolidWorks-like) [F].

### Onshape
- View cube: click a side = plane view (Top, Bottom, Front, Back, Left, Right), click a corner = trimetric view; cube arrows rotate in fixed steps: Shift+click 90°, Ctrl+click 5° [V Onshape help, zh_CN page snippet]. Edges: nf.
- Presets: help says "keep Onshape's defaults or select another CAD system's defaults" [V]. A forum post says 5 profiles [F, old]; a user names SolidWorks and AutoCAD among them [F]; names not confirmed. Shapr3D (not Onshape) has presets named after Onshape, SolidWorks, Fusion [F].
- "?" opens the in-app shortcut map [V].

### FreeCAD – navigation styles
Mouse help texts from `mouseButtons()` in each style file [FC, `main`]:

| Style (file) | Select | Pan | Orbit | Zoom |
|---|---|---|---|---|
| Blender | LMB | Shift+MMB | MMB | wheel |
| CAD (default) | LMB | MMB or Ctrl+RMB | MMB+LMB, MMB+RMB, or Shift+RMB | wheel, or MMB held + LMB/RMB drag up/down |
| Inventor | Ctrl+LMB | MMB | LMB | wheel |
| Revit | LMB | MMB | Shift+MMB | wheel (MMB) |
| SiemensNX | LMB | MMB+RMB | MMB | wheel |
| OpenCascade | LMB | Ctrl+MMB | Ctrl+RMB | Ctrl+LMB |
| Touchpad | LMB | Shift | Alt | Ctrl+Shift |
| Gesture | tap/LMB | two fingers or RMB | one finger or LMB | pinch, wheel, PgUp/PgDn |
| Maya-Gesture | tap/LMB | two fingers or Alt+MMB | one finger or Alt+LMB | pinch, wheel, Alt+RMB, PgUp/PgDn |

- Other styles named by the wiki (via search snippet) but whose source files I did not read: OpenSCAD, TinkerCAD, SolidWorks
  (added in 1.1 per the wiki snippet) [F]. Style is chosen in Preferences > Display > Navigation > 3D Navigation, or by
  right-click in the view [F, wiki snippet].
- Rotation centre is a separate preference `RotationMode` (0 = window centre, 1 = point under cursor, 2 = point under cursor
  with bounding-box centre) [FC NavigationStyle.cpp]. Orbit styles in code: Turntable, Trackball, FreeTurntable,
  TrackballClassic, RoundedArcball (default in code) [FC].

### Blender (baseline) [BM unless marked]
- Orbit: MMB (and Numpad 2/4/6/8 in steps, "Rotation Angle" preference); orbit method Turntable / Trackball.
- Pan Shift+MMB; Ctrl+Numpad 2/4/6/8 for steps; Shift+wheel pans vertically. Zoom wheel / Ctrl+MMB / Numpad +/-.
- Zoom Region (Shift+B), Dolly (Ctrl+Shift+MMB) exist.
- Standard views: Numpad 1 Front, 3 Right, 7 Top; Ctrl+ = opposite side. Navigation Gizmo (the cube-like axis ball) does the same by click.
- Preferences > Navigation: Orbit Around Selection, Auto Perspective, Auto Depth, Smooth View (ms), Zoom Method, Zoom Axis, Zoom to Mouse Position, Invert Zoom (Mouse / Wheel).
- Input > "Emulate Numpad" and "Emulate 3 Button Mouse" (Alt+LMB) for laptops [BM].
- Touchpad: multi-touch gesture option [BM].

## 3. View cube, standard views, laptops

| Program | Cube? | Notes |
|---|---|---|
| Inventor | yes | Face/edge/corner click turns the view to look straight at it [V]; home icon; fit-to-view option (above); right-click Options |
| Fusion | yes | Faces = orthographic view; home icon returns to home view [V Fusion "ViewCube reference"]. "Set current view as Home: Fixed Distance / Fit to View" comes from SimCFD help – likely, not confirmed for Fusion [V] |
| SolidWorks | "View Selector" | Ctrl+Space; details nf |
| NX | triad, no cube known | nf |
| Creo | no cube known | nf |
| CATIA | compass (V5), nf for 3DEXPERIENCE | nf |
| Solid Edge | yes, "Quick View Cube" | nf |
| Onshape | yes | sides + corners + rotate arrows (above) |
| FreeCAD | yes (NaviCube) | corner/face/edge clicks, arrows: from memory [C]; no source read |
| Blender | Navigation Gizmo | axis balls; click = axis view; numpad keys |

- Smooth animated turn: a "Smooth View" time in Blender [BM]; Maya (Autodesk) has an "animated transition" ViewCube preference [V]. Whether other CAD cubes animate: nf.
- Laptop without numpad: Blender "Emulate Numpad" [BM]; Fusion/Inventor F-key preset [V]. Others: nf.

## 4. What they share / where they differ

- **Turn button:** plain MMB drag turns in Blender, SolidWorks, NX, Solid Edge, Creo (viewer docs), Fusion's SolidWorks preset and two FreeCAD styles; Shift+MMB turns in Inventor, Fusion (default) and FreeCAD's Revit style; Onshape turns with RMB. No single standard, but "MMB turns" is the biggest group (about 6 of 10).
- **Pan** is MMB (Fusion, Inventor, Onshape, FreeCAD Inventor/Revit), Shift+MMB (Blender, Solid Edge, Creo viewer), Ctrl+MMB (SolidWorks), MMB+RMB (NX). A program that turns with plain MMB usually pans with Shift+MMB or Ctrl+MMB.
- **Wheel zoom** exists in all; drag-zoom is a modifier on MMB (Ctrl in Blender and Creo viewer, Shift in SolidWorks, Ctrl+Shift in Fusion, MMB+LMB in NX/CATIA).
- **Wheel direction**: confirmed only for NX (forward = in since NX 10, user switch) and for the existence of a reverse switch in Inventor, SolidWorks, Creo, Solid Edge, Blender, FreeCAD. How many zoom in on wheel-forward by default: **not confirmed** (Blender and NX yes; the rest nf – needs hands-on checks).
- **Reverse-wheel switch** exists in every program checked except where nf (Fusion, Onshape, CATIA, which are nf, not "absent").
- **Zoom to pointer**: SolidWorks (default, switchable), NX (forum), FreeCAD (default `ZoomAtCursor` true), Blender (option, off by default [C]). Others nf.
- **Turn centre**: model range centre (Solid Edge), scene/pivot (Inventor), window centre / point under cursor / bounding-box centre (FreeCAD pref), view centre or selection (Blender), user-set spin centre (Creo, Solid Edge MMB click). Point-under-pointer as default: not confirmed anywhere except FreeCAD's options.
- **View cube**: Inventor, Fusion, Onshape, Solid Edge, FreeCAD have one; clicks on faces and corners are confirmed in Inventor and Onshape; edges confirmed in Inventor only (Autodesk help); 26 directions not confirmed anywhere. Home icon: Fusion/Inventor. "Fit on view change" is an option in Inventor (off or on is version-dependent) – a proof that "view change also fits" is a choice.
- **Standard view keys**: SolidWorks Ctrl+1…7 (+Ctrl+8 normal-to), Blender Numpad 1/3/7; others nf. Fit: F6 in Fusion, Home in Blender, double-click wheel in Solid Edge, a View-menu command in CATIA.
- **Presets**: Fusion (6 named), Onshape (about 5, "other CAD systems"), FreeCAD (9+ styles), Creo View (3 modes) – presets that imitate other programs are normal; SolidWorks, Inventor and Blender styles appear in several.
