"""Task 0960: 300 made-up installs, each with files of the user's in random places of every folder, a refusal, an unreadable
folder, a list in use or a hard stop at a random step - and then the same action once more. 100 for the uninstaller, 100 for
the installer (repair, layout, a new assets pack), 100 for the app's own swap. Afterwards every file of the user's is there
or in Documents, whole, and what stays outside its place is named.
Task 0990a: some files of the app's are saved over with as many bytes, and links lead back into the install or out of it; the
folder outside is as it was afterwards."""
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys

import pytest
from test_installer_keeps_files import (BL, EXT, INSTALL, LONG_AGO, MINE, PWSH, SHIPPED, UNINSTALL, _aged, _hooked, _install, _pack, _pack_script,
                                        _put, _repair_script, _sums, _unpack_list, ps)

from fresing_render.core import assets_install as ai

SPLIT_FROM = "test_installer_keeps_files"
FA, NEW, OLD = "Fresing Assets", "Fresing Assets.new", "Fresing Assets.old"
P = f"{BL}/portable/"
FOLDERS = sorted({"", "Tools", "licenses", "licenses/third-party", "Work", "Renders/2027", BL, f"{BL}/5.2", f"{BL}/license",
                  f"{BL}/5.2/python/lib", f"{BL}/5.2/datafiles/assets/brushes", f"{BL}/5.2/scripts/startup", f"{BL}/5.2/datafiles/colormanagement",
                  P + "config", P + "config/fresing_render", P + "config/fresing_queue", P + "config/fresing_queue/runs/1",
                  P + "config/fresing_pccheck", P + "config/fresing_update", P + "config/fresing_assets_update", P + "config/fresing_demo_kits/k",
                  P + "datafiles", P + "datafiles/fresing_render/cache", P + "scripts/startup", P + "scripts/presets/render",
                  P + "scripts/startup/bl_app_templates_user/fresing_render", P + "extensions", P + "extensions/user_default",
                  P + EXT + "data", P + EXT + "core/deep/er", P + "cache/kernels", "_unpack", f"_unpack/{BL}", f"_unpack/{BL}/5.2", "_unpack2",
                  f"{FA}.part-7", f"{FA}.part", f"{FA}.parts", f"{BL}.old", f"{BL}.old/5.2/datafiles", FA, f"{FA}/looks", NEW, f"{NEW}/looks",
                  OLD, f"{OLD}/Work", *(k.rpartition("/")[0] for k in MINE)})
EDITED = [*(f"{BL}/{k}" for k in SHIPPED), P + EXT + "data/test.blend", P + EXT + "core/x.py", P + EXT + "app_template_files/splash.png",
          P + "scripts/startup/bl_app_templates_user/fresing_render/splash.png", f"{FA}/b.blend", f"{FA}/looks/c.blend", f"{OLD}/b.blend",
          f"{OLD}/gone.blend", f"{NEW}/b.blend", f"{FA}.part-7/b.blend", f"_unpack/{BL}/python313.dll"]
NAMES = ["job.blend", "job é [1].blend", "my part.step", "job.blend1", "b.blend", "draft.blend"]


def _made(inst, rng):
    """A random install; returns {path: content} of the user's files in it."""
    listed = rng.choice([True, True, "names", "shipped", False])
    _install(inst, listed)
    texts = {"b.blend": "b", "looks/c.blend": "c", "d.png": "d"}
    if rng.random() < 0.8:
        _pack(inst / FA, texts)
    if rng.random() < 0.4:
        _pack(inst / OLD, {**texts, "gone.blend": "older"}, "0.9.0")
    if rng.random() < 0.4:
        _pack(inst / NEW, {**texts, "b.blend": "b 1.0.5"}, "1.0.5")
        if rng.random() < 0.6:
            (inst / NEW / ai.READY).write_text(json.dumps({"version": "1.0.5", "files": json.loads((inst / NEW / "pack.json").read_text())["files"]}))
    if rng.random() < 0.4:
        there = {k: v for k, v in SHIPPED.items() if rng.random() < 0.6}
        _put(inst / "_unpack" / BL, there)
        _aged(inst / "_unpack" / BL, there)
        if rng.random() < 0.6:
            _put(inst, {"_unpack/fresing_unpacking.txt": "".join(f"{BL}/{k}\t{len(v)}\t{LONG_AGO}\n" for k, v in SHIPPED.items())})
    if rng.random() < 0.3:
        had = {"b.blend": "b 1.0.5", "looks/c.blend": "c"}
        _put(inst, {f"{FA}.part-7/b.blend": "b 1.0.5", f"{FA}.part-7/fresing_unpacking.txt":
                    _unpack_list(had) if rng.random() < 0.7 else "".join(f"{k}\t{len(v)}\n" for k, v in had.items())})
    if rng.random() < 0.3:
        os.rename(inst / BL, inst / f"{BL}.old")                        # a repair that was stopped after its first move
    mine = {}
    for folder in rng.sample(FOLDERS, 14):
        rel = f"{folder}/{rng.choice(NAMES)}".lstrip("/")
        if not os.path.lexists(inst / rel) or rng.random() < 0.5:      # (also saved over a file of the app's or the pack's)
            mine[rel] = f"mine {len(mine)} {rng.random()}"
    _put(inst, mine)
    there = [k for k in EDITED if (inst / k).is_file() and k not in mine]
    for rel in rng.sample(there, min(len(there), 3)):                   # (saved over, as many bytes, an hour after the install)
        was = (inst / rel).read_text()
        mine[rel] = "".join(rng.choice("ABCDEFGH") for _ in was)
        (inst / rel).write_text(mine[rel])
        later = os.stat(inst).st_mtime + 3600
        os.utime(inst / rel, (later, later))
    if sys.platform != "win32":
        _put(inst.parent / "outside", {"b.blend": "outside b", "looks/c.blend": "c", "job.blend": "outside job", "installed.txt": "x"})
        for _ in range(rng.choice([0, 1, 1, 3])):
            at = inst / rng.choice([f"{FA}/Work", f"{FA}/looks", f"{NEW}/Work", f"{OLD}/Work", f"{BL}/5.2/Work", P + "config/Work",
                                    P + EXT + "data", f"_unpack/{BL}", "Renders", f"{FA}/draft.blend"])
            to = inst.parent / "outside" if rng.random() < 0.4 else inst / rng.choice([f"{OLD}/Work", OLD, f"{OLD}/looks", FA, P + "config", "Renders"])
            if at.parent.is_dir() and not os.path.lexists(at) and to.exists():
                if at.suffix:
                    to = next((f for f in sorted(to.iterdir()) if f.is_file()), to)
                os.symlink(to, at, target_is_directory=to.is_dir())
    for d in (FA, OLD, NEW):
        if (inst / d / "pack.json").exists() and rng.random() < 0.2:
            rng.choice([lambda p: p.unlink(), lambda p: p.write_text("{"), lambda p: p.write_text('{"files": 3}')])(inst / d / "pack.json")
    return mine


def _hook(rng):
    kind = rng.choice(["stop", "stop", "refuse", "refuse", "unread", "lock", "stop"])
    if kind == "unread":
        a = rng.randint(1, 3)
        return f"unread:{a}-{a + rng.choice([0, 0, 1, 9])}:{rng.choice(['Work', 'looks', 'Fresing Assets', '_unpack', 'portable', 'config', '5.2', 'data', 'old'])}$"
    if kind == "lock":
        return "lock:0:" + rng.choice([r"files\.txt$", r"unpacking\.txt$", BL])
    return f"{kind}:{rng.choice([rng.randint(1, 40), rng.randint(1, 150)])}"


def _check(seed, mine, inst, home, said):
    """Every text of the user's is in the install or in Documents; what is left of the app's working folders is named."""
    have = set(_sums(inst).values()) | set(_sums(home / "Documents").values())
    for rel, text in mine.items():
        assert hashlib.sha256(text.encode()).hexdigest() in have, f"seed {seed}: {rel} is lost\n{said[-3000:]}"
    if (inst.parent / "outside").exists():
        out = inst.parent / "outside"
        assert {p.relative_to(out).as_posix(): p.read_text() for p in out.rglob("*") if p.is_file()} == {
            "b.blend": "outside b", "looks/c.blend": "c", "job.blend": "outside job", "installed.txt": "x"}, f"seed {seed}: behind a link"


# runs many jobs in one PowerShell (a start of its own costs more than the run); a "stop" ends it, the next one goes on behind
RUNNER = """param([string]$Jobs)
foreach ($j in (Get-Content -LiteralPath $Jobs -Raw | ConvertFrom-Json)) {
    if (Test-Path -LiteralPath $j.done) { continue }
    [IO.File]::WriteAllText($j.done, "stopped")
    $env:FR_HOOK = $j.hook; $env:FR_HOME = $j.home
    $code = 0; $global:LASTEXITCODE = 0
    try { & $j.script -InstallDir $j.inst *> $j.log; $code = $LASTEXITCODE } catch { $code = 1; Add-Content -LiteralPath $j.log -Value "$_" }
    [IO.File]::WriteAllText($j.done, [string]$code)
}
"""


def _run_all(tmp_path, jobs, name):
    runner, todo = tmp_path / "runner.ps1", tmp_path / f"{name}.json"
    runner.write_text(RUNNER, encoding="utf-8")
    todo.write_text(json.dumps(jobs), encoding="utf-8")
    env = {**os.environ, "POWERSHELL_TELEMETRY_OPTOUT": "1", "TOOLBOX_HOME": str(tmp_path / "none")}
    for _ in range(len(jobs) + 1):
        p = subprocess.run([PWSH, "-NoProfile", "-File", str(runner), str(todo)], capture_output=True, text=True, env=env, timeout=300, input="")
        if p.returncode == 0:
            break
        assert p.returncode == 99, p.stdout[-2000:] + p.stderr[-2000:]
    return [(open(j["done"]).read(), open(j["log"], encoding="utf-8").read() if os.path.exists(j["log"]) else "") for j in jobs]


def _script(tmp_path, path):
    if path == "uninstall":
        t = UNINSTALL
        for known, d in (("MyDocuments", "Documents"), ("Desktop", "Desktop"), ("Programs", "Programs")):
            t = t.replace(f'[Environment]::GetFolderPath("{known}")', f'(Join-Path $env:FR_HOME "{d}")')
        script = tmp_path / "un.ps1"
        script.write_text(_hooked(t).replace("Start-Sleep -Seconds 1", "Start-Sleep -Milliseconds 5"), encoding="utf-8")
        return script
    blender = _repair_script(tmp_path).read_text(encoding="utf-8-sig")
    pack = _pack_script(tmp_path).read_text(encoding="utf-8-sig")
    _put(tmp_path / "unzipped", {"app_template/fresing_render/__init__.py": "tpl", "app_template/fresing_render/splash.png": "s"})
    layout = _hooked(INSTALL)
    layout = layout[layout.index("# ---- 3. App template"):layout.index("# Update address for the app")]
    script = tmp_path / "unzipped" / "all.ps1"
    script.write_text((blender + layout + pack[pack.index("# ---- 3b. The Fresing assets pack"):]).replace("Start-Sleep -Seconds 1", "Start-Sleep -Milliseconds 5"),
                      encoding="utf-8")
    return script


@ps
@pytest.mark.parametrize("path", ["uninstall", "repair"])
@pytest.mark.parametrize("part", range(4))
def test_25_installs(tmp_path, path, part):
    script, jobs, mine = _script(tmp_path, path), [], {}
    for seed in range(part * 25, part * 25 + 25):
        rng = random.Random(f"{path} {seed}")
        d = tmp_path / str(seed)
        for h in ("Documents", "Desktop", "Programs"):
            (d / "home" / h).mkdir(parents=True)
        mine[seed] = _made(d / "inst", rng)
        if path == "repair" and rng.random() < 0.6 and (d / "inst" / BL / "blender.exe").exists():
            os.remove(d / "inst" / BL / "blender.exe")
            mine[seed].pop(f"{BL}/blender.exe", None)
        jobs.append({"seed": seed, "script": str(script), "inst": str(d / "inst"), "home": str(d / "home"), "hook": _hook(rng),
                     "log": str(d / "log1.txt"), "done": str(d / "done1.txt")})
    first = _run_all(tmp_path, jobs, "first")
    for j, (code, said) in zip(jobs, first):
        _check((j["seed"], j["hook"], code), mine[j["seed"]], tmp_path / str(j["seed"]) / "inst", tmp_path / str(j["seed"]) / "home", said)
    again = [{**j, "hook": "", "log": j["log"].replace("log1", "log2"), "done": j["done"].replace("done1", "done2")} for j in jobs]
    ended = 0
    for j, (code, said), (_c, before) in zip(again, _run_all(tmp_path, again, "again"), first):
        seed, inst = j["seed"], tmp_path / str(j["seed"]) / "inst"
        _check((seed, "again", code), mine[seed], inst, tmp_path / str(seed) / "home", said)
        done = [t for t in (before, said) if "Fresing Render removed" in t]
        ended += bool(done) if path == "uninstall" else code == "0"
        if done:
            left = list(_sums(inst))
            names = [t.strip() for t in re.split(r"\n|for example |\)\.", done[-1])]
            assert " more" in done[-1] or all(any(k == n or k.startswith(n + "/") for n in names if n) for k in left), (seed, left, done)
        if code == "0" and path == "repair":
            for f in os.listdir(inst):                                 # a folder that had to stay is named (a pack that waits: the app's start looks at it)
                if f in (OLD, "_unpack") or f.endswith(".old"):
                    assert f in said, (seed, f, said)
    assert ended >= 20, ended                                          # (most of them are finished by the second run)


def test_100_starts_of_the_app(tmp_path, monkeypatch):
    def bad(root, app="", *a, **k):
        listed, have = ai.listed_files(str(root)) or {}, {k.lower(): v for k, v in _sums(root).items()}
        return "" if listed and all(have.get(k) == v.get("sha256") for k, v in listed.items()) else "damaged"
    monkeypatch.setattr(ai, "damage", bad)
    monkeypatch.setattr("time.sleep", lambda s: None)

    class Off(BaseException):
        pass

    for seed in range(100):
        rng = random.Random(f"app {seed}")
        inst, home = tmp_path / str(seed) / "inst", tmp_path / str(seed) / "home"
        (home / "Documents").mkdir(parents=True)
        mine = _made(inst, rng)
        kind, at, step = rng.choice(["stop", "refuse", "refuse many"]), rng.choice([rng.randint(1, 15), rng.randint(1, 90)]), [0]
        with monkeypatch.context() as m:
            for mod, name in ((os, "scandir"), (os, "rename"), (os, "replace"), (os, "remove"), (os, "rmdir"), (shutil, "copy2"), (os, "makedirs")):
                def call(*a, _real=getattr(mod, name), _name=name, **k):
                    step[0] += 1
                    if kind == "stop" and step[0] >= at:
                        raise Off()
                    if step[0] == at or kind == "refuse many" and at <= step[0] < at + 12:
                        raise PermissionError(13, f"refused by the test: {_name}")
                    return _real(*a, **k)
                m.setattr(mod, name, call)
            try:
                res = ai.swap(str(inst), "0.2.300")
            except Off:
                res = {"line": "stopped"}
        _check((seed, kind, at), mine, inst, home, str(res))
        res = ai.swap(str(inst), "0.2.300")
        _check((seed, "again"), mine, inst, home, str(res))
        for f in (OLD, NEW):
            if (inst / f).exists():
                assert f in res["line"], (seed, f, res, sorted(_sums(inst / f)))
