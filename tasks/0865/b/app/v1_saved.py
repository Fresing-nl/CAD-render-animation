"""0865b: pictures and videos put in place: odd targets; films of several lengths, sizes and music."""
from common import *
import wave
from fresing_render.core import picture_file as PF, video_file as VF, callouts as C, brand
from fresing_render.blender import queue as Q
W = tempfile.mkdtemp(); PF.TRIES = 2
def pic(p, w=64, h=36, v=0.5):
    im = bpy.data.images.new("x", w, h); im.pixels.foreach_set(np.full(w * h * 4, v, np.float32)); im.filepath_raw = p; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); return p
made = pic(W + "/made.png"); d = W + "/Prüfstand é – №1"; os.makedirs(d)
os.makedirs(d + "/Front.png"); print("target is a folder ->", os.path.relpath(PF.put(made, d + "/Front.png", True), d), sorted(os.listdir(d)))
for move in (False, True):
    m = pic(W + f"/film{move}.png")
    try: print("name of 300 letters ->", PF.put(m, d + "/" + "n" * 300 + ".png", True, move=move))
    except OSError as e: print(f"name of 300 letters, move={move}: {PF.words(e)} | the made file still there: {os.path.exists(m)} | left behind: {[f for f in os.listdir(d) if f.startswith('.')]}")
def wav(p, s):
    with wave.open(p, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.sin(np.arange(int(48000 * s)) * 0.05) * 8000).astype("<i2").tobytes())
    return p
snd = wav(W + "/müsic.wav", 1.0)
for n, fps, size, music in [(1, 24, (64, 36), None), (2, 60, (128, 72), None), (50, 25, (128, 72), dict(start=0)), (50, 25, (128, 72), dict(start=5.0)), (7, 30, (130, 74), dict(start=0.9, fade_in=5, fade_out=5))]:
    fr = tempfile.mkdtemp(); [pic(f"{fr}/frame_{i:04d}.png", *size, v=i / n) for i in range(1, n + 1)]
    out = d + f"/fïlm {n}.mp4"; open(out, "wb").write(b"old film"); fin = None
    if music is not None: fin = brand.Finishing(music=C.MusicSpec(file=snd, volume=1.0, **music))
    try: got = Q.encode_mp4(fr, out, *size, fps, finishing=fin); print(n, "pictures", fps, "fps", size, "music", music, "->", os.path.basename(got), VF.check(got))
    except Exception as e: print(n, fps, size, music, "REFUSED:", repr(e), "| old film kept:", open(out, "rb").read() == b"old film", "| frames left", len(os.listdir(fr)))
