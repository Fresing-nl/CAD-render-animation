"""Makes the zip for the owner's PC: python3 tasks/0846/wheel_test/make_kit.py -> FresingWheelTest-1.zip beside it."""
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ("Run wheel test.bat", "ways.py", "probe.py", "steps.py", "in_blender.py")
OUT = os.path.join(HERE, "FresingWheelTest-1.zip")

if __name__ == "__main__":
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for n in NAMES:
            data = open(os.path.join(HERE, n), "rb").read()
            if n.endswith(".bat"):                               # plain ASCII with CRLF, whatever git made of it
                data.decode("ascii")
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            z.writestr(zipfile.ZipInfo("FresingWheelTest/" + n, (2026, 12, 26, 12, 0, 0)), data, zipfile.ZIP_DEFLATED)
    print(OUT, os.path.getsize(OUT))
