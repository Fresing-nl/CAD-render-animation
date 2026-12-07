# 0553 – how other tools pick a level / the part behind (sources, checked 6 Dec 2026)

Only `docs.blender.org` and GitHub opened from the web machine; the vendor help sites (help.autodesk.com,
help.solidworks.com, support.ptc.com, siemens.com) were outside the session's network. Their quotes are the search
engine's excerpt of the page named ("excerpt"): wording may differ slightly from the page. No page showed a date; the
version is the one in the address.

## Autodesk Inventor
- **Selection priority** (Quick Access toolbar > Select): Component Priority · Part Priority (2021 help: "Leaf Part
  Priority") · Feature Priority · Faces and Edges · Sketch. Component Priority = first-level components only; Part
  Priority = the leaf part at any depth.
- **Select Other**: pause over geometry → a drop-down with arrows to step through what is under the cursor; also
  right-click > Select Other, and Ctrl+A. Delay: Application Options > General > "Select Other delay (sec)" (can be Off).
- "Sets the command to select complete components. A component can be a part or subassembly. You cannot select a child
  part or component of a subassembly." (excerpt) – Select Command Reference, Inventor 2026,
  https://help.autodesk.com/cloudhelp/2026/ENU/Inventor-Help/files/GUID-3E3537A9-565E-4F2E-B69D-069EDCDF1AE1.htm
- "To change the selection, right-click, choose Select Other, and use the arrows to switch selections." (excerpt) –
  Inventor 2015, https://help.autodesk.com/cloudhelp/2015/ENU/Inventor-Fundamentals/files/GUID-00C5081E-296B-4CC5-8CC5-CE615C72519D.htm
- "Ctrl + A … Select Other … In model views, when selecting a component or subassembly, accesses the Select Other
  drop-down menu." (excerpt) – Inventor 2021 keyboard reference,
  https://help.autodesk.com/cloudhelp/2021/ENU/Inventor-Help/files/GUID-DEEB0723-DFC7-4B28-95F4-099CC1E1EBF8.htm
- Not verified in Autodesk's own help: a "Select Parents" mini-toolbar in Part Priority (a reseller blog says so).

## SolidWorks
- **Select Other** (right-click): "a list of entities that lie beneath the pointer, in the order in which they are
  encountered" (excerpt) – SW 2024, https://help.solidworks.com/2024/English/SolidWorks/sldworks/HIDD_SelectOther_dlg.htm .
  Hovering a row highlights it; right-click on the model hides the face in front while the list is open.
- **Select Subassembly** (right-click a component): its parent; with nested levels a list of the levels –
  https://help.solidworks.com/2024/English/SWConnected/swdotworks/HIDD_SELECT_SUBASSEM_DLG.htm
- **Breadcrumbs** (since 2016): the chain from the selected item up to the top assembly; "To move breadcrumbs to the
  pointer location, press D." (excerpt) – SW 2019, https://help.solidworks.com/2019/english/solidworks/sldworks/c_selection_breadcrumbs.htm

## Autodesk Fusion
- **Selection Priority**: Select Body Priority / Select Component Priority (one at a time). "Select Component Priority
  checks the Components selection filter and prevents selection of other object types." (excerpt) –
  https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-SELECTION-PRIORITY-FILTERS.htm
- **Select Other**: press and hold the left button ~0.5 s: a list with two tabs. "The Depth tab lists objects in the
  order they appear in the canvas … The Parents tab lists objects based on the hierarchy of the design." (excerpt) –
  https://help.autodesk.com/cloudhelp/ENU/Fusion-Model/files/SLD-SELECT-OBJECTS.htm . "Select Through" (filters) lets a
  window selection take what is behind.

## Autodesk Navisworks
- **Selection Resolution**: File · Layer · First Object · Last Object (default) · Last Unique · Geometry – which tree
  level a click picks (Home > Select & Search, Options > Selection, the tree's right-click menu).
- "you can interactively cycle through the selection resolution … by holding down the SHIFT key when clicking an item.
  This selects an item one level more specific each time you click the item until the resolution gets to 'geometry',
  at which point it reverts back to 'model'." (excerpt) – Navisworks 2025,
  https://help.autodesk.com/cloudhelp/2025/ENU/Navisworks/files/GUID-1DE849F0-7C50-46E9-AD70-6659D3E522FE.htm
- Quick Properties: a hover tooltip (name, type) –
  https://help.autodesk.com/cloudhelp/2025/ENU/Navisworks/files/GUID-1555C5C2-923B-4342-8120-6BB0EADF45E1.htm

## Solid Edge (QuickPick) and Creo
- Solid Edge: stop the mouse over overlapping elements, a QuickPick prompt appears; a click opens the list of what
  is under the cursor; hover highlights a row. "When several elements overlap, move the cursor over the elements and
  stop moving the mouse. When the software displays the QuickPick prompt … adjacent to the cursor arrow, click to
  display the QuickPick list." (excerpt) – ST5 help mirror, https://soliddna.com/SEHelp/ST5/EN/i_v/selectb2a.htm
- Creo 9: right-click steps through stacked items; Query > "Pick From List", ordered from closest to the pointer –
  https://support.ptc.com/help/creo/creo_pma/r9.0/usascii/fundamentals/fundamentals/About_Query_and_Preselection_Highlighting.html

## Blender 5.x (read in the manual and the source)
- **A plain click again at the same spot picks the next object behind.** In `view3d_select.cc`
  (`mouse_select_eval_buffer`): when the mouse has not moved since the last click and X-ray is off, the hits are
  ordered by depth and the one after the active object is taken; the comment: "Needed so we can step to the next,
  non-active object when it's already selected, see: #76445." The current manual does not describe it.
- **Alt+click**: `view3d.select(enumerate=True)` – "List objects under the mouse (object mode only)": a Select Menu of
  up to ~22 objects – https://docs.blender.org/api/current/bpy.ops.view3d.html ,
  keymap `scripts/presets/keyconfig/keymap_data/blender_default.py` (main, 6 Dec 2026).
- Outliner: "Select all children of an item by double clicking the item's icon"; Left arrow "Close the data-block or
  select the parent" – https://docs.blender.org/manual/en/latest/editors/outliner/selecting.html
- 3D view: Select > Select More/Less > Parent / Child (Ctrl+Numpad + / −); Select Grouped (Shift+G) > Children /
  Parent – https://docs.blender.org/manual/en/latest/scene_layout/object/selecting.html

## Onshape
Not verified (site not reachable): no documented click-level switch found.

## The common patterns
1. **A level switch** – Inventor Component / Part priority, Fusion Body / Component priority, Navisworks Selection
   Resolution (six levels).
2. **Again = one level deeper** – Navisworks Shift+click (wraps from geometry back to the top). Blender's again =
   one object deeper *in depth* (the part behind) is the odd one out.
3. **A "select other" list under the cursor**, front to back, hover highlights – Inventor (pause / Ctrl+A),
   SolidWorks (right-click), Fusion (press and hold; Depth + Parents tabs), Solid Edge QuickPick, Creo, Blender Alt+click.
4. **Up the tree** – SolidWorks breadcrumbs (D) and Select Subassembly, Fusion's Parents tab, Blender Select Parent.
5. A delay or a switch so none of this surprises: Inventor's Select Other delay can be Off.
