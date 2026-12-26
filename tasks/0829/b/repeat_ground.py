"""The lead reviewer's own short repeats of the ground helper's worst findings (1, 2, 4)."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "site"))
from common import *
from fresing_render.core import geo
print("4 links with the pin at 52.3702, 4.8952:")
for u in ("https://www.google.com/maps?ll=52.0,4.0&z=12&q=52.3702,4.8952", "https://maps.apple.com/?ll=52.0,4.0&q=52.3702,4.8952",
          "https://maps.apple.com/?q=52.3702,4.8952&ll=52.0,4.0"):
    p = geo.read_place(u); print("  ", u, "->", p)
print("1 an older project (Sky, no look stored) through the Client view:")
sc = scene(); machine(sc); r = sc.fresing.render if hasattr(sc.fresing, "render") else sc.fresing
props, lock, ws = mod("props"), mod("lock"), mod("workspaces")
own = next(o for o in (sc.fresing, r) if "env_look" in o.bl_rna.properties)
bg = next(o for o in (sc.fresing, r) if "background" in o.bl_rna.properties)
props.KEEP_LOOK[0] = True; bg.background = "SKY"; props.KEEP_LOOK[0] = False
own.property_unset("env_look")
def say(w): print("  ", w, "| background", bg.background, "| look", own.env_look, "| stored", own.is_property_set("env_look"), "| ground objects", sum(o.type == "MESH" and "round" in o.name for o in sc.objects))
say("before"); was = ws.name_of(sc); ws.switch(sc, "Client view"); say("in the Client view")
bpy.ops.fresing.light_look(look="PRODUCT"); say("tried the light look Product")
ws.switch(sc, was); say("left the Client view")
print("2 heights in feet by the vertical system only (file of the helper, written by rasterio): see ground/s2_geotiff.txt")
