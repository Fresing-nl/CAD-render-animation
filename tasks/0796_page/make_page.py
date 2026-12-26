"""python make_page.py – index.html from body.html, choices.json and the files in ../0796/img (clips inside the page)."""
import base64, json, os, re
H = os.path.dirname(os.path.abspath(__file__)); I = os.path.join(H, "..", "0796", "img")
T = {".jpg": "image/jpeg", ".png": "image/png", ".mp4": "video/mp4"}


def data(name):
    b = open(os.path.join(I, name), "rb").read()
    return f"data:{T[os.path.splitext(name)[1]]};base64,{base64.b64encode(b).decode()}"


h = open(os.path.join(H, "body.html"), encoding="utf-8").read()
h = h.replace("/*CHOICES*/", json.dumps(json.load(open(os.path.join(H, "choices.json"), encoding="utf-8")), ensure_ascii=False))
h = re.sub(r"\{\{([\w.-]+)\}\}", lambda m: data(m.group(1)), h)
open(os.path.join(H, "index.html"), "w", encoding="utf-8").write(h)
print(len(h) / 1e6, "MB")
