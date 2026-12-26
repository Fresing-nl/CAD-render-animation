"""problems() says nothing about a kind that load() then changes: a 520 m cable layer, saved, comes back shorter."""
from _here import say
import os, tempfile
from fresing_render.core import vessel_kinds as vk
for key, s in (("CLV", 4.0), ("BARGE", 4.0)):
    k = vk.scaled([q for q in vk.KINDS if q.key == key][0], [q for q in vk.KINDS if q.key == key][0].length * s)
    say(key, "problems():", vk.problems(k)); g, notes = vk.load(vk.save(tempfile.mkdtemp(), k))
    say("  saved L x B x weight", k.length, k.beam, k.weight, "-> loaded", g.length, g.beam, g.weight, notes, "problems():", vk.problems(g))
for key, Ls in (("RIB", (4.5, 5.5, 6.5, 7.5, 8.5)), ("CTV", (14.0, 18.0, 20.0, 24.0))):
    base = [q for q in vk.KINDS if q.key == key][0]
    for L in Ls: say(key, L, "m by scaled(): problems()", vk.problems(vk.scaled(base, L)))
