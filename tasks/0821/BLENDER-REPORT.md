# Text for Blender's bug tracker (task 0821)

**Not sent.** The owner decides. To send it: projects.blender.org → Blender → Issues → New issue → Bug report; paste the
part under the line and attach `show_panel_crash.py` (in this folder). It names nothing of Fresing.

---

**Title:** Crash in `ui::handler_panel` when an area is closed while a sub-panel is animating

**System:** Windows 11 (NVIDIA RTX 3090) and Linux x64. **Broken:** 5.2.3 LTS (official build). **Worked:** not checked.

**Short description.** When a panel changes its height, the panels under it slide to their new place (0.3 s). The slide
is a UI handler on the *window* (`WM_event_add_ui_handler(... &win->runtime->modalhandlers, handler_panel, ..., panel)`)
that points at the panel. When the area is closed meanwhile, `ED_region_exit` stops the animation of the region's
top-level panels only. A **sub-panel** that is still sliding is freed with the region while its handler stays on the
window; the next mouse move or timer event reads the freed panel: access violation (often a read of address 0, since
`BKE_panel_free` clears `activedata` first).

**Steps.**
1. `blender --factory-startup --python show_panel_crash.py`
2. Wait about four seconds.

The script adds a "Demo" tab with a panel, its sub-panel and a panel under it, splits the 3D view, changes the
sub-panel's height and closes the area 0.1 s later. Blender 5.2.3 stopped in the first round in 6 of 6 runs. The same
script with the sub-panel made a normal panel: 25 rounds, no crash. By hand: any add-on whose sub-panel changes height,
then *Close Area* within 0.3 s.

**The two places** (5.2.3):

- `source/blender/editors/screen/screen_edit.cc`, `ED_region_exit` (lines 894–896):
  ```cpp
  for (Panel &panel : region->panels) {
    ui::panel_stop_animation(C, &panel);
  }
  ```
  `region->panels` holds the top-level panels; their `children` are not visited.
- `source/blender/editors/interface/interface_panel.cc`, `handler_panel` (lines 2807–2836): `panel->activedata` is read
  without a check (`data->state`, `data->animtimer`).

**Proposed repair.** Let `ui::panel_stop_animation` (`interface_panel.cc`, line 2933) also stop the sub-panels – the file
already has `panel_exit_state_recursive`, used when instanced panels are freed:
```cpp
void panel_stop_animation(const bContext *C, Panel *panel)
{
  panel_exit_state_recursive(C, *panel);
}
```
and, as a second line of defence, return `WM_UI_HANDLER_BREAK` from `handler_panel` when `panel->activedata` is null.
(Read in the source, not built.)

A related one, seen once: a gizmo tooltip's timer (`screen->tool_tip->region_from`) also outlives an area closed within
its delay, and `WM_tooltip_init` then reads the freed region.
