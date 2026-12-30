"""Puts the three files the owner needs into tasks/0855/GreyCheck.zip (run after changing one of them)."""
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FILES = {"Grey check.bat": os.path.join(HERE, "Grey check.bat"),
         "grey_check.ps1": os.path.join(HERE, "grey_check.ps1"),
         "grey_check.py": os.path.join(ROOT, "tools", "grey_check.py")}


def crlf(path):
    with open(path, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    return data if path.endswith(".py") else data.replace(b"\n", b"\r\n")


if __name__ == "__main__":
    with zipfile.ZipFile(os.path.join(os.path.dirname(HERE), "GreyCheck.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in FILES.items():
            z.writestr(zipfile.ZipInfo(name, (2026, 12, 30, 0, 0, 0)), crlf(path), zipfile.ZIP_DEFLATED)
    print("written")
