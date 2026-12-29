# 0975c · Vehicles and ships · 29 Dec 2026 · main 744edcaa0 (0.2.721) · faults need follow-up
Codex (GPT-6) · assigned GPT-6.3 Astra, Medium · Medium suited the review. Paths under `fresing_render/`.
1. **Coupling loses strip keys (0938).** In Blender 5.2.3 key a float property from 1 to 5 at frames 1 and 11. Move the action to an NLA strip starting at 1, key its influence from 0 to 0.5. Run `blender/vehicle_combos.py:350–368` (`_keys_over`, used by `_swap`) onto a fresh object with the same property. At frame 11 the value changes from 2.5 to 5. Animated influence is off and the strip's one curve is gone. The muted strip test only checks name, mute, action and start.
- **Fix 1** · Keep animated strip controls through coupling · `blender/vehicle_combos.py` · M
