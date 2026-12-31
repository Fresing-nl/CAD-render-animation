# 0995h – Outdoor ground, light, water and props guide

Checked against the Outdoor and Scene & Render panels and actions in the app source.

- Terrain. Named **Typed**, **Make it again (replaces it)** and the **More** controls for an existing ground.
- Beach. Added the menu path, **Beach: change it…** and the height field for a typed tide.
- Beach waves. Matched **Ocean type** to the screen and gave **North Sea** as an example.
- Buildings. Added the menu path and the **More** and selection steps to see building settings.
- Light. Added its location, listed where the light picker appears and said where to change a timed sun and the visible floor colour.
- Ponds. Named the ground prerequisite and the button that opens the sea settings.
- Weather. Named the parent panel and added **Save into start scene**.
- Vessel motion. Named the panel and added the **Custom** choice and **From the wind**.
- Vessel at work. Added the panel path and matched the **Speed** label.
- Moving water. Added the select button beside the count and described pause and resume.
- Let it float. Added the panel path and the **×** for taking the picked thing out of the water.
- Props. Added the panel path, library button and confirmation for **Remove all**.

Five new search questions per file. App buttons checked in source on Linux. No interactive or Windows checks.

## Build and verification

The three parts share `task/0995-guide-fgh`. The chat's explicit request calls for one `[full run]`.
This session runs Codex (GPT-6). The model picker name and reasoning effort are unavailable here.
Code inspection suited this guide pass. The guide search tests check whether the links land in the first three results.

The HTML guide built locally. All 612 questions in the built index reached their intended sections in the first
three results, including the 150 new questions. The Python and JavaScript search checks cover the same fixture.
The local CI precheck passed on top of `5e43783c2` from main.
