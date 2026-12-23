"""0778: Dutch / German names, words in a name that promise nothing, a clash in a pose the film never has."""
from _env import *
from fresing_render.blender import states
for n in ("Boom omhoog", "Ausleger hoch", "Pick up arm", "Set up slide", "Shut down lever", "Boom up"): print("  name", repr(n), "is read as", repr(C.way_in_words(n)))
def one(old, new):
    sc = make("crane"); s = sc.fresing
    while len(s.animations): s.animations.remove(0)
    while len(s.lead_motions): s.lead_motions.remove(0)
    j = s.joints[old]; j.name = new
    # turned round, so that + lowers the boom: a real wrong way round
    try: joints.flip(sc, j)
    except Exception as e: print("flip", e)
    bpy.context.view_layer.update()
    print(" ", new, "with + turned round ->", *[x for x in says(RM.checks(sc, {"kind":"joint","name":j.name})) if "way_round" in x])
head("N1 + turned round (it lowers): English says so, Dutch does not"); one("Boom", "Boom up"); one("Boom", "Giek omhoog")
head("N2 a lever that has 'down' in its name but goes up"); 
sc = make("crane"); s = sc.fresing
while len(s.animations): s.animations.remove(0)
while len(s.lead_motions): s.lead_motions.remove(0)
s.joints["Boom"].name = "Hold down lever"; print(" ", *[x for x in says(RM.checks(sc, {"kind":"joint","name":"Hold down lever"})) if "way_round" in x])
