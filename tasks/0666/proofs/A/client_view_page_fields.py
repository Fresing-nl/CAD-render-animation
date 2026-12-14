"""Finding: with the Client view's lock on, the workshop page's get / set fields still change the project (the 0551
pattern). Nothing closes the Surroundings maker window when the Client view turns on (reading: no caller of
maker_window.close; FRESING_PT_maker_window.poll only asks window_of), so its page stays usable there."""
from _common import MW, W, bpy, example, say
from fresing_render.blender import lock, workspaces

sc = example()
mk = sc.fresing.maker
mk.pick = "room hall"
before = MW.get(sc).room("hall").eaves
text0 = mk.workshop
workspaces.switch(sc, "Client view")
say("info", f"lock on: {lock.ON[0]}, scene locked: {workspaces.locked(sc)}")
mk.room_eaves = before + 3.0                 # what a drag on the page's Eaves field does
after = MW.get(sc).room("hall").eaves
say("FOUND" if after != before else "fine", f"room eaves with the lock on: {before} -> {after} m")
mk.pick = "corner A"
mk.corner_x = -5.0
say("FOUND" if MW.get(sc).nodes["A"][0] == -5.0 else "fine",
    f"corner A typed x with the lock on: now {MW.get(sc).nodes['A']}")
mk.detail = "SHELL"
say("FOUND" if mk.detail == "SHELL" else "fine", f"Detail with the lock on: {mk.detail} ({len(MW.objects(sc))} parts)")
say("FOUND" if mk.workshop != text0 else "fine", "the stored workshop text changed while locked")
# the plan's fields (0619) too?
p = mk.plan
try:
    p.opacity = 0.2
    say("info", f"plan opacity set to {p.opacity:.2f} while locked (plan fields: update= callbacks)")
except Exception as e:  # noqa: BLE001
    say("info", f"plan opacity refused: {e}")
# an operator of the page, for comparison: refused?
print("operator ws_rebuild poll with lock:", bpy.ops.fresing.ws_rebuild.poll())
workspaces.switch(sc, "All functions")
