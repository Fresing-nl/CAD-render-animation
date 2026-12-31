"""The list of the files in Blender's Windows zip, shipped with the app (task 0960).

    python3 tools/make_blender_list.py <blender-<version>-windows-x64.zip, or its address>

Writes ``fresing_render/installer_files/blender-<version>-windows-x64.files.txt``: a line per file – its path in Blender's
folder, its size and its time in the zip, a tab between them – and in the first line the zip's name. The installer and the
uninstaller tell Blender's files from the user's by it; an install from before the installer wrote such a list (task 0943) has
only this one. Run it when ``$BlenderVersion`` in installer/Install-FresingRender.ps1 changes, and keep the older lists: a PC
may still have that Blender. An address (https://download.blender.org/release/…) is read in parts: only the zip's own
directory, about 1 MB."""
import io
import os
import sys
import urllib.request
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "fresing_render", "installer_files")


class Far(io.RawIOBase):
    """A file at an address, read in parts (HTTP Range)."""

    def __init__(self, url):
        self.url, self.at = url, 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD")) as r:
            self.size = int(r.headers["Content-Length"])

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, offset, whence=0):
        self.at = (0, self.at, self.size)[whence] + offset
        return self.at

    def readinto(self, b):
        end = min(self.size, self.at + len(b))
        if end <= self.at:
            return 0
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.at}-{end - 1}"})
        with urllib.request.urlopen(req) as r:
            data = r.read()
        b[:len(data)] = data
        self.at += len(data)
        return len(data)


def lines(zf, name):
    top = name + "/"
    for i in zf.infolist():
        if not i.is_dir():
            if not i.filename.startswith(top):
                raise SystemExit(f"{i.filename} is not in {top}")
            yield "%s\t%d\t%04d-%02d-%02d %02d:%02d:%02d" % (i.filename[len(top):], i.file_size, *i.date_time)


def main(src):
    name = os.path.splitext(src.rstrip("/").replace("\\", "/").rsplit("/", 1)[-1])[0]
    far = src.startswith("https://")
    with zipfile.ZipFile(io.BufferedReader(Far(src), 1 << 20) if far else src) as zf:
        rows = sorted(lines(zf, name))
    path = os.path.join(OUT, name + ".files.txt")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {name}.zip: path, size, time in the zip (tools/make_blender_list.py)\n" + "\n".join(rows) + "\n")
    print(f"{path}: {len(rows)} files")


if __name__ == "__main__":
    main(sys.argv[1])
