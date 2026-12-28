# Review of 0942b – Installer, updates and render server (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – follow-up needed. In progress on main `a54485115`. Windows findings are from reading. Linux checks used disposable files.

## Faults

1. **Uninstall can remove projects it promises to keep.** Windows, `installer/Uninstall-FresingRender.ps1:70,78,163,174–193,239–242,258`. Trace a dummy `Work/demo.blend` under the install folder. Only extra pack files get copied out before the entire tree goes, including Work. The last line says projects were untouched. This also matters for an existing folder chosen with `-InstallDir`.
2. **Stopping a repair can cost all portable settings.** Windows, `installer/Install-FresingRender.ps1:119,154–168`. With blender.exe missing but portable still present, pause after line 164. The only portable folder is now under _unpack. If the move at 168 fails or the PC stops, the next repair deletes _unpack at 155 before looking for settings.
3. **A damaged pack list costs the user's additions.** Linux, `core/assets_install.py:323–346,368–374,430`. Put an extra logo in the current folder and make pack.json unreadable or leave just an opening brace. Call swap with a newer marked folder. Both times it said swapped, zero failures, and deleted the old folder including the logo. Windows has the same empty-list rule in `Install-FresingRender.ps1:325–335,441–459` and `Uninstall-FresingRender.ps1:103–115,174–176`.
4. **Two files counted as saved, only one survived.** Linux, `core/assets_install.py:350–374`. Put different contents in logo.png and logo (own).png. Swap to a pack that supplies logo.png. Both names appeared in carried, failed was empty, but the original logo (own).png was overwritten and the old folder gone. The installer also tries just one spare name (447–453).
