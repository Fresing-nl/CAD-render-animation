"""Round 2's second picture: the separator after four changes by hand (tools/support_sheet.py --then this file)."""
from dataclasses import replace  # noqa: F401
rows = listed()                                                      # noqa: F821 - given by support_sheet
stools = [o for t, o, q in rows if q["kind"] == "stool"]
beams = [o for t, o, q in rows if q["kind"] == "cross"]
saddle = next(o for t, o, q in rows if q["kind"] == "saddle")
pull = SU.Pull(scene, top, [beams[0]])                               # noqa: F821  moved
pull.to(-1.4, 0.0)
pull.done()
SU.set_one(scene, top, [beams[-1]], long=5.6)                        # noqa: F821  longer
SU.set_one(scene, top, [saddle], kind="cradle", colour="yellow")     # noqa: F821  a steel cradle
new = SU.add_piece(scene, top, "stool", SU.kept(top)["cog"][0] - 1.0, 0.0)   # noqa: F821  a stack of timber
SU.set_one(scene, top, new, body="blocks", wide=1.1, long=1.1)       # noqa: F821
