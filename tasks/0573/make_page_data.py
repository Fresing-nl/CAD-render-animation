"""Task 0573: puts the prototype's frames (``frames.json``) and curves (``data.json``) into the pick page as one line
``var DATA = /*DATA*/{…}/*END*/;``. Run after ``experiments.py --clip``: ``python3 tasks/0573/make_page_data.py``."""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(HERE), "0573_page", "index.html")


def r(x, n=3):
    return round(float(x), n)


def main():
    fr = json.load(open(os.path.join(HERE, "frames.json"), encoding="utf-8"))
    data = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
    plan = {round(c["p"], 2): c["plan"] for c in data["curves"]}
    frames = []
    for f in fr["frames"]:
        one = {"p": r(f["p"], 2), "tilt": r(f["tilt"], 2), "side": [[r(x), r(z)] for x, z in f["side"]],
               "clear": r(f["clear"], 2), "cr": []}
        pl = plan.get(round(f["p"], 2))
        for i, k in enumerate(("Crane 1", "Crane 2")):
            c = f[k]
            one["cr"].append({"foot": [r(c["foot"][0]), r(c["foot"][2])], "head": [r(c["head"][0]), r(c["head"][2])],
                              "hook": [r(c["hook"][0]), r(c["hook"][2])],
                              "lugs": [[r(l[0]), r(l[2])] for l in c["lugs"]],
                              "share": r(c["share"]), "plan": r(pl[i]) if pl else None,
                              "angle": r(c["angle"], 2), "use": r(c["use"], 4)})
        frames.append(one)
    out = {"frames": frames, "events": fr["events"], "sequence": data["sequence"], "cranes": data["cranes"],
           "load": data["load"], "worst": {k: {c: {"t": w["t"], "use": w["use"], "words": w["words"]}
                                              for c, w in v["worst"].items() if w["use"] is not None} for k, v in data["worst"].items() if isinstance(v, dict)}}
    text = open(PAGE, encoding="utf-8").read()
    line = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
    text, n = re.subn(r"/\*DATA\*/.*?/\*END\*/", lambda m: "/*DATA*/" + line + "/*END*/", text, flags=re.S)
    assert n == 1, n
    open(PAGE, "w", encoding="utf-8").write(text)
    print(len(line), "characters of data in", PAGE)


if __name__ == "__main__":
    main()
