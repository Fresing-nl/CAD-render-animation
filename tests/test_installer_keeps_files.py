"""Tasks 0943 and 0960: uninstall, repair and a new assets pack never take the user's files - the installer's and the uninstaller's
PowerShell run here for real (PowerShell 7, on GitHub's Linux machines already there) on a made-up small install. What only
Windows PowerShell 5.1 on Windows shows is tried in the Windows job (tools/ci_windows_install.ps1)."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import zipfile

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PWSH = os.environ.get("FRESING_PWSH") or shutil.which("pwsh")
OLD_PS = os.path.basename(PWSH or "").lower().startswith("powershell")
BL = "blender-5.2.3-windows-x64"
ps = pytest.mark.skipif(not PWSH, reason="no PowerShell (pwsh) on this machine")


def _text(name):
    return open(os.path.join(ROOT, *name.split("/")), encoding="utf-8", newline="").read().replace("\r\n", "\n")


INSTALL, UNINSTALL = _text("installer/Install-FresingRender.ps1"), _text("installer/Uninstall-FresingRender.ps1")


def _shared(t):
    return t[t.index("# ==== whose file is it"):t.index("# ==== end of whose file is it")]


def _put(folder, files):
    for rel, data in files.items():
        p = os.path.join(str(folder), *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def _sums(folder):
    out = {}
    for base, _d, names in os.walk(str(folder)):
        for n in names:
            p = os.path.join(base, n)
            if os.path.islink(p):                          # (a link holds nothing itself)
                continue
            out[os.path.relpath(p, str(folder)).replace(os.sep, "/")] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


# What can go wrong at any moment, put into the scripts under test (task 0960). FR_HOOK: "stop:<n>" ends the script hard before
# its n-th step (reading a folder, a copy, a move, a deletion), "refuse:<n>" refuses that step once, "unread:<a>-<b>:<pattern>"
# makes the a-th to b-th look into a folder whose path matches fail, "lock:0:<pattern>" refuses to read a list of names
HOOK = """$global:FrStep = 0; $global:FrUnread = 0
function Hit([string]$what, [string]$path) {
    $global:FrStep++
    if ($env:FR_COUNT) { [IO.File]::WriteAllText($env:FR_COUNT, [string]$global:FrStep) }
    if (-not $env:FR_HOOK) { return }
    $kind, $n, $where = $env:FR_HOOK.Split([char[]]':', 3)
    if ($kind -eq "stop" -and $global:FrStep -eq [int]$n) { [Environment]::Exit(99) }
    if ($kind -eq "refuse" -and $global:FrStep -eq [int]$n) { throw "refused by the test: $what $path" }
    if ($kind -eq "lock" -and $what -eq "list" -and $path.Replace('\\', '/') -match $where) { throw "in use" }
    if ($kind -eq "unread" -and $what -eq "read" -and $path.Replace('\\', '/') -match $where) {
        $global:FrUnread++
        $a, $b = $n.Split([char[]]'-', 2)
        if ($global:FrUnread -ge [int]$a -and $global:FrUnread -le [int]$b) { throw "not readable now" }
    }
}
"""


def _hooked(t):
    """The script with ``HOOK`` at every step that reads a folder or changes a file."""
    at = t.index("# ==== whose file is it")
    t = t[:at] + HOOK + t[at:]
    read = "try { $items = (New-Object IO.DirectoryInfo"
    assert t.count(read) == 1
    t = t.replace(read, "try { Hit read (Full-Path $root $at); $items = (New-Object IO.DirectoryInfo")
    t = re.sub(r"in \[IO\.File\]::ReadAllLines\((\$\w+)\)", r"in $(Hit list \1; [IO.File]::ReadAllLines(\1))", t)
    return _steps(t)


def _steps(t):
    out = []
    for line in t.split("\n"):
        m = re.search(r"\[IO\.(File|Directory)\]::(Delete|Move|Copy)\((\$[\w:]+|\(Full-Path [^()]*\))", line)
        if m and "function " not in line:
            line = line[:m.start()] + f"Hit {m.group(2)} {m.group(3)}; " + line[m.start():]
        out.append(line)
    return "\n".join(out)


def _run(script, *args, env=None, code=0, stdin=""):
    e = {**os.environ, "POWERSHELL_TELEMETRY_OPTOUT": "1", **(env or {})}
    more = []
    if OLD_PS:                                       # Windows PowerShell 5.1 (the Windows job): what Install.bat starts
        more = ["-ExecutionPolicy", "Bypass"]
        e = {k: v for k, v in e.items() if k.upper() != "PSMODULEPATH"}          # (PowerShell 7's modules are not its own)
    p = subprocess.run([PWSH, "-NoProfile", *more, "-File", str(script), *map(str, args)], capture_output=True, text=True,
                       errors="replace", timeout=120, env=e, input=stdin)
    assert p.returncode == code, p.stdout[-3000:] + p.stderr[-3000:]
    return p.stdout + p.stderr


SHIPPED = {"blender.exe": "exe", "python313.dll": "dll", "5.2/scripts/startup/a.py": "py", "license/GPL.txt": "gpl",
           "5.2/datafiles/assets/brushes/b.blend": "blend", "5.2/python/lib/x.csv": "csv"}
LONG_AGO = "2026-01-02 03:04:06"                      # when Blender's files were made, as its zip says


def _list_text(files, sizes=True):
    return "".join(f"{k}\t{len(v.encode())}\t{LONG_AGO}\r\n" if sizes else k + "\r\n" for k, v in files.items())


def _aged(folder, files):
    t = time.mktime(time.strptime(LONG_AGO, "%Y-%m-%d %H:%M:%S"))
    for rel in files:
        os.utime(os.path.join(str(folder), *rel.split("/")), (t, t))


# the extension: its files and the list of them that every zip holds (tools/build_release.py write_file_list)
EXT = "extensions/user_default/fresing_render/"
EXTENSION = {"blender_manifest.toml": 'version = "1"', "data/test.blend": "shipped", "core/x.py": "py",
             "licenses/third-party/zlib.txt": "x", "app_template_files/splash.png": "splash",
             "app_template_files/__init__.py": "tpl"}


def _ext_list(files, sums=True):
    """The extension's list of its files: with checksums (0990a), or with sizes only (0960)."""
    return "".join([f"{k}\t{len(v.encode())}\n" for k, v in sorted(files.items())] +
                   [f"#sha256\t{hashlib.sha256(v.encode()).hexdigest()}\t{k}\n" for k, v in sorted(files.items()) if sums])


def _unpack_list(files):
    """The list in an unpack folder, as the app writes it (core/assets_install.stage)."""
    return "".join(f"{k}\t{len(v.encode())}\t\t{hashlib.sha256(v.encode()).hexdigest()}\n" for k, v in files.items())


SETTINGS = {"config/userpref.blend": "prefs", "config/fresing_settings.json": '{"settings": {"a": 1}}',
            "config/recent-files.txt": "a", "config/.fresing_locations-1.tmp": "{}", "cache/kernels/k.bin": "k",
            "config/fresing_pccheck/pictures/quick/p.png": "png", "config/fresing_queue/runs/1/log.txt": "log",
            **{EXT + k: v for k, v in EXTENSION.items()},
            EXT + "installer_files/fresing_render.files.txt": _ext_list(EXTENSION),
            "scripts/startup/bl_app_templates_user/fresing_render/__init__.py": "tpl",
            "scripts/startup/bl_app_templates_user/fresing_render/splash.png": "splash"}


def _install(folder, listed=True, pack=None):
    """What an install looks like, small. ``listed``: with the list of Blender's files; "names" = with names only (0943)
    and "shipped" = without, the app's own list is in the extension; False = no list anywhere."""
    _put(folder, {"installed.txt": "x", "set_prefs.py": "x", "set_shortcuts.py": "x", "selftest_launcher.py": "x",
                  "fresing-render.ico": "x", "Uninstall Fresing Render.lnk": "x", "Tools/Self test.lnk": "x",
                  "Tools/PC check (quick).lnk": "x", "Tools/Uninstall-FresingRender.ps1": "old", "licenses/LICENSE": "x",
                  "licenses/third-party/zlib.txt": "x", f"{BL}/Fresing Render.exe": "x", f"{BL}/Fresing Render console.log": "started",
                  f"{BL}/fresing-render-exe.json": "{}", f"{BL}/Uninstall Fresing Render.lnk": "x",
                  f"{BL}/5.2/scripts/startup/__pycache__/a.cpython-313.pyc": "x"})
    _put(os.path.join(str(folder), BL), SHIPPED)
    _aged(os.path.join(str(folder), BL), SHIPPED)
    _put(os.path.join(str(folder), BL, "portable"), SETTINGS)
    if listed:
        if listed != "shipped":
            _put(folder, {f"{BL}.files.txt": _list_text(SHIPPED, sizes=listed != "names")})
        if listed != True:  # noqa: E712
            _put(folder, {f"{BL}/portable/{EXT}installer_files/{BL}.files.txt": _list_text(SHIPPED)})
            with open(os.path.join(str(folder), BL, "portable", EXT, "installer_files", "fresing_render.files.txt"), "w") as fh:
                fh.write(_ext_list({**EXTENSION, f"installer_files/{BL}.files.txt": _list_text(SHIPPED)}, sums=listed == "shipped"))
    for name, files in (pack or {}).items():
        _pack(os.path.join(str(folder), name), files)
    os.remove(os.path.join(str(folder), "installed.txt"))        # (the last file of an install)
    _put(folder, {"installed.txt": "x"})


def _pack(root, files, version="1.0.0"):
    _put(root, files)
    entry = {k: {"bytes": len(v.encode()), "sha256": hashlib.sha256(v.encode()).hexdigest()} for k, v in files.items()}
    _put(root, {"pack.json": json.dumps({"version": version, "files": entry})})


# what somebody may have saved in the install folder: a project, notes, pictures - in every corner of it
MINE = {"Work/demo.blend": "a project", "notes.txt": "my notes", "Tools/my crane.blend": "p2", "licenses/offer.pdf": "p3",
        f"{BL}/Work/demo é [1].blend": "p4", f"{BL}/crane.step": "p5", f"{BL}/5.2/hal.blend1": "p6",
        f"{BL}/5.2/datafiles/mine.blend": "p7", f"{BL}/portable/hall.blend": "p8", f"{BL}/portable/config/ship.blend": "p9",
        f"{BL}/portable/config/fresing_job.blend": "p10", f"{BL}/portable/scripts/startup/mine.py": "p11",
        f"{BL}/portable/extensions/user_default/fresing_render/mine.blend": "p12", "Renders/a.png": "p13",
        # task 0960: places the app writes to itself, and the brothers of its folders' names
        f"{BL}/5.2/datafiles/assets/my.blend": "q1", f"{BL}/portable/config/fresing_demo/job.blend": "q2",
        f"{BL}/portable/config/fresing_pccheck/job.blend": "q3", f"{BL}/portable/config/fresing_queue/runs/1/a.mp4": "q4",
        f"{BL}/portable/datafiles/studiolights/job.blend": "q5", f"{BL}/portable/datafiles/studiolights/world/sky.exr": "q6",
        f"{BL}/portable/scripts/startup/bl_app_templates_user/fresing_render/job.blend": "q7", f"{BL}/portable/cache/k.blend": "q8",
        "Fresing Assets.partial.blend": "q9", "Fresing Assets.parts/job.blend": "q10", "Fresing Assets.part-2.blend": "q11",
        "licenses/third-party/my notes.txt": "q12", "_unpacked/a.txt": "q13", "installed.txt.bak": "q14",
        "blender-9.9.9-windows-x64/portable/config/userpref.blend": "somebody's own Blender"}


@pytest.fixture
def uninstall(tmp_path):
    """The uninstaller, run on a made-up install; Documents, the Desktop and the Start menu are folders of the test."""
    home = tmp_path / "home é"
    for d in ("Documents", "Desktop", "Programs"):
        (home / d).mkdir(parents=True)
    t = _hooked(UNINSTALL)
    for known, d in (("MyDocuments", "Documents"), ("Desktop", "Desktop"), ("Programs", "Programs")):
        t = t.replace(f'[Environment]::GetFolderPath("{known}")', f"'{home / d}'")
    script = tmp_path / "un.ps1"
    script.write_text(t, encoding="utf-8-sig")

    def run(folder, *args, env=None, **kw):
        return _run(script, "-InstallDir", folder, *args, env={"TOOLBOX_HOME": str(tmp_path / "none"), **(env or {})}, **kw)
    run.home, run.script = home, script
    return run


# ---- the uninstaller -----------------------------------------------------------------------------------------------

@ps
@pytest.mark.parametrize("listed", [True, "names", "shipped"])
def test_uninstall_leaves_every_file_that_is_not_the_apps(tmp_path, uninstall, listed):
    inst = tmp_path / "FresingRender"
    _install(inst, listed, {"Fresing Assets": {"a.blend": "a"}})
    _put(inst, MINE)
    want = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in MINE.items()}
    said = uninstall(inst)
    assert _sums(inst) == want
    assert f"{len(MINE)} file(s) or folder(s) that Fresing Render did not put there stay in" in said
    assert "Fresing Render removed" in said


@ps
@pytest.mark.parametrize("listed", [True, "names", "shipped"])
def test_uninstall_without_files_of_the_users_leaves_nothing(tmp_path, uninstall, listed):
    inst = tmp_path / "FresingRender"
    _install(inst, listed, {"Fresing Assets": {"a.blend": "a", "m/b.png": "b"}})
    _pack(inst / "Fresing Assets.new", {"x.blend": "x"})
    _put(inst, {"_unpack/" + BL + "/blender.exe": "exe", "desktop.ini": "x", BL + "/portable/config/desktop.ini": "x",
                "Fresing Assets.part-12/y.blend": "y", "Fresing Assets.part-12/fresing_unpacking.txt": _unpack_list({"y.blend": "y", "z.blend": "z"}),
                "_unpack2/a/b.exe": "x", "_unpack2/_.fresing-part": "x", "_unpack2/fresing_unpacking.txt": _unpack_list({"a/b.exe": "x", "a/c.exe": "cc"})})
    _aged(inst / "_unpack" / BL, ["blender.exe"])
    (inst / BL / "empty" / "er").mkdir(parents=True)
    said = uninstall(inst)
    assert not inst.exists() and "stay in" not in said


@ps
def test_uninstall_never_goes_through_a_link(tmp_path, uninstall):
    inst, outside = tmp_path / "FresingRender", tmp_path / "Projects"
    _install(inst)
    _put(outside, {"demo.blend": "p", "installed.txt": "p"})
    os.symlink(outside, inst / BL / "license" / "Projects")
    assert "stay in" in uninstall(inst)
    assert len(_sums(outside)) == 2 and os.path.islink(inst / BL / "license" / "Projects")


@ps
@pytest.mark.parametrize("broken", ["{", "", None, '{"files": 3}'])
def test_uninstall_with_an_unreadable_pack_list_keeps_every_file(tmp_path, uninstall, broken):
    inst = tmp_path / "FresingRender"
    _install(inst, True, {"Fresing Assets": {"a.blend": "a"}, "Fresing Assets.old": {"a.blend": "older"}})
    _put(inst, {"Fresing Assets/logo.png": "mine"})
    for d in ("Fresing Assets", "Fresing Assets.old"):
        os.remove(inst / d / "pack.json") if broken is None else (inst / d / "pack.json").write_text(broken)
    uninstall(inst)
    kept = _sums(uninstall.home / "Documents" / "Fresing Render" / "Own files from Fresing Assets")
    assert set(kept) == {"a.blend", "logo.png", "from the older pack/a.blend"} and not inst.exists()


@ps
def test_uninstall_asked_and_answered_yes_removes_the_packs_own_files_only(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst, True, {"Fresing Assets": {"a.blend": "a"}})
    _put(inst, {"Fresing Assets/logo.png": "mine", "Work/demo.blend": "p"})
    uninstall(inst, "-OwnFiles", "remove")
    assert list(_sums(inst)) == ["Work/demo.blend"] and not list((uninstall.home / "Documents").iterdir())


@ps
def test_uninstall_keeps_a_changed_pack_file_and_what_was_put_into_the_waiting_pack(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst, True, {"Fresing Assets": {"a.blend": "a", "b.blend": "b"}, "Fresing Assets.new": {"a.blend": "a2"}})
    _put(inst, {"Fresing Assets/a.blend": "A, but mine", "Fresing Assets.new/logo.png": "logo"})
    uninstall(inst)
    kept = _sums(uninstall.home / "Documents" / "Fresing Render" / "Own files from Fresing Assets")
    assert set(kept) == {"a.blend", "from the waiting pack/logo.png"} and not inst.exists()


@ps
def test_uninstall_leaves_empty_folders_and_explorers_files_of_the_users(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst)
    (inst / "Renders" / "2027").mkdir(parents=True)
    _put(inst, {"Work/desktop.ini": "a folder icon", "Tools/desktop.ini": "x", "desktop.ini": "x"})
    said = uninstall(inst)
    assert list(_sums(inst)) == ["Work/desktop.ini"] and (inst / "Renders" / "2027").is_dir()
    assert sorted(os.listdir(inst)) == ["Renders", "Work"] and "2 file(s) or folder(s)" in said


@ps
def test_uninstall_that_cannot_copy_the_own_files_removes_nothing_and_leaves_no_half_copy(tmp_path, uninstall):
    inst = tmp_path / "FresingRender"
    _install(inst, True, {"Fresing Assets": {"a.blend": "a"}})
    _put(inst, {"Fresing Assets/1.png": "one"})
    os.symlink(str(tmp_path / "nowhere"), str(inst / "Fresing Assets" / "2.png"))        # a file that cannot be read
    before = _sums(tmp_path / "FresingRender" / BL)
    said = uninstall(inst, code=1)
    assert "nothing was removed" in said and _sums(tmp_path / "FresingRender" / BL) == before
    assert not list((uninstall.home / "Documents" / "Fresing Render").iterdir())


def test_the_lists_go_after_what_they_list_and_installed_txt_is_the_very_last():
    text = UNINSTALL[UNINSTALL.index("$LastFiles = @("):]
    last = re.findall(r"'([^'\n]+)'", text[:text.index("\n$Mine")])
    assert last[-1] == r"^installed\.txt$" and last[-2] == r"^blender-[^/]+\.files\.txt$" and not any("installed" in x for x in last[:-1])
    assert "fresing_render\\.files" in last[1] and "blender_manifest" in last[0]


# ---- the repair ----------------------------------------------------------------------------------------------------

def _repair_script(tmp_path):
    """The installer up to the extension (its Blender part), with a small Blender zip next to it."""
    here = tmp_path / "unzipped"
    here.mkdir(exist_ok=True)
    zp = here / f"{BL}.zip"
    with zipfile.ZipFile(zp, "w") as zf:
        zf.writestr(f"{BL}/", "")
        for k, v in SHIPPED.items():
            zf.writestr(zipfile.ZipInfo(f"{BL}/{k}", (2026, 1, 2, 3, 4, 6)), v)
    sha = hashlib.sha256(zp.read_bytes()).hexdigest()
    t = INSTALL[:INSTALL.index("# ---- 2. Extension")]
    t = re.sub(r'(\$BlenderSha256\s*= )"[0-9a-f]{64}"', rf'\1"{sha}"', t)
    script = here / "in.ps1"
    script.write_text(_hooked(t), encoding="utf-8-sig")
    return script


def _settings_at(inst):
    got = _sums(inst / BL / "portable") if (inst / BL / "portable").exists() else {}
    return {k: got.get(k) for k in SETTINGS} == {k: hashlib.sha256(v.encode()).hexdigest() for k, v in SETTINGS.items()}


REPAIR_MINE = {k: v for k, v in MINE.items() if k.startswith(BL)}


def _with_list(inst):
    _put(inst, {f"{BL}.files.txt": _list_text(SHIPPED)})
    return inst / f"{BL}.files.txt"


@ps
@pytest.mark.parametrize("stops", [(), (1,), (2,), (3,), (1, 1, 1)])
def test_a_repair_stopped_after_a_move_keeps_settings_and_files(tmp_path, stops):
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    _install(inst, listed=False)
    _put(inst, REPAIR_MINE)
    os.remove(inst / BL / "blender.exe")
    for n in stops:
        _run(script, "-InstallDir", inst, env={"FRESING_INSTALL_STOP_AFTER": str(n)}, code=99)
    _run(script, "-InstallDir", inst)
    assert _settings_at(inst)
    got = _sums(inst)
    assert {k: got.get(k) for k in REPAIR_MINE} == {k: hashlib.sha256(v.encode()).hexdigest() for k, v in REPAIR_MINE.items()}
    assert (inst / BL / "blender.exe").exists() and not (inst / "_unpack").exists()
    assert [d for d in os.listdir(inst) if d.startswith("blender-") and d.endswith(".old")] == []


@ps
def test_settings_an_older_installer_left_in_the_unpack_folder_come_back(tmp_path):
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    _install(inst, listed=False)
    os.makedirs(inst / "_unpack" / BL)
    os.replace(inst / BL / "portable", inst / "_unpack" / BL / "portable")       # what 0.2.x's repair did first
    shutil.rmtree(inst / BL)
    _run(script, "-InstallDir", inst, env={"FRESING_INSTALL_STOP_AFTER": "1"}, code=99)
    _run(script, "-InstallDir", inst)
    assert _settings_at(inst)


@ps
def test_an_upgrade_of_blender_takes_the_settings_and_leaves_what_is_not_blenders(tmp_path):
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    old = "blender-5.2.1-windows-x64"
    _install(inst, listed=False)
    os.replace(inst / BL, inst / old)
    os.rename(_with_list(inst), inst / f"{old}.files.txt")
    _put(inst, {f"{old}/Work/demo.blend": "p", "blender-9.9.9-windows-x64/blender.exe": "somebody's own"})
    _run(script, "-InstallDir", inst)
    assert _settings_at(inst) and (inst / "blender-9.9.9-windows-x64" / "blender.exe").exists()
    assert list(_sums(inst / old)) == ["Work/demo.blend"]


@ps
def test_an_older_blender_without_any_list_of_its_files_stays_whole_and_is_named(tmp_path):
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    old = "blender-5.2.1-windows-x64"
    _install(inst, listed=False)
    os.replace(inst / BL, inst / old)
    was = {k: v for k, v in _sums(inst / old).items() if not k.startswith("portable/")}
    said = _run(script, "-InstallDir", inst)
    assert _settings_at(inst) and _sums(inst / old) == was and f"{old} stays whole" in said


# ---- a new pack ------------------------------------------------------------------------------------------------------

def _pack_script(tmp_path):
    here = tmp_path / "unzipped"
    here.mkdir(exist_ok=True)
    src = tmp_path / "new"
    _pack(src, {"logo.png": "the pack's", "b.blend": "new b", "same.txt": "same"}, "1.1.0")
    zp = here / "FresingAssets-1.1.0.zip"
    with zipfile.ZipFile(zp, "w") as zf:
        for rel in _sums(src):
            zf.write(src / rel, "Fresing Assets/" + rel)
    raw = zp.read_bytes()
    (here / "assets_pin.json").write_text(json.dumps({
        "version": "1.1.0", "file": zp.name, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "url": ""}))
    a, b = INSTALL.index("# ---- 1. Blender ---"), INSTALL.index("# ---- 3b. The Fresing assets pack")
    script = here / "pack.ps1"
    script.write_text(_hooked(INSTALL[:a] + INSTALL[b:INSTALL.index("# ---- 4. Self-test launcher")]), encoding="utf-8-sig")
    return script


@ps
@pytest.mark.parametrize("stops", [(), (1,), (2,)])
@pytest.mark.parametrize("readable", [True, False])
def test_a_new_pack_carries_every_file_that_is_not_the_packs(tmp_path, stops, readable):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    _pack(inst / "Fresing Assets", {"b.blend": "old b", "gone.blend": "only the old pack's", "same.txt": "same"})
    mine = {"logo.png": "mine 1", "logo (own).png": "mine 2", "sub/n.txt": "mine 3", "[a] é.txt": "mine 4"}
    _put(inst / "Fresing Assets", mine)
    if not readable:
        (inst / "Fresing Assets" / "pack.json").write_text("{")
    for n in stops:
        _run(script, "-InstallDir", inst, env={"FRESING_INSTALL_STOP_AFTER": str(n)}, code=99)
    said = _run(script, "-InstallDir", inst)
    got = _sums(inst / "Fresing Assets")
    texts = list(got.values())
    for v in mine.values():
        assert texts.count(hashlib.sha256(v.encode()).hexdigest()) == 1, (v, sorted(got), said)
    assert got["logo.png"] == hashlib.sha256(b"the pack's").hexdigest()
    assert ("gone.blend" in got) == (not readable) and "same (own).txt" not in got
    assert os.listdir(inst) == ["Fresing Assets"] and not [k for k in got if k.endswith(".fresing-part")]


@ps
def test_an_older_blender_with_only_its_uninstall_shortcut_left_is_still_the_apps(tmp_path):
    """The reviewer of 0943: no Fresing Render.exe, the settings moved on - and the installer stopped there."""
    inst, script = tmp_path / "FresingRender", _repair_script(tmp_path)
    _install(inst, False)
    os.rename(inst / BL, inst / "blender-5.1.0-windows-x64")
    os.rename(_with_list(inst), inst / "blender-5.1.0-windows-x64.files.txt")
    for n in ("Fresing Render.exe", "fresing-render-exe.json"):
        os.remove(inst / "blender-5.1.0-windows-x64" / n)
    _run(script, "-InstallDir", inst, env={"FRESING_INSTALL_STOP_AFTER": "2"}, code=99)
    assert _settings_at(inst) and (inst / "blender-5.1.0-windows-x64").exists()
    _run(script, "-InstallDir", inst)
    assert _settings_at(inst) and not (inst / "blender-5.1.0-windows-x64").exists()


@ps
def test_a_new_pack_keeps_a_changed_file_and_what_was_put_into_the_waiting_pack(tmp_path):
    inst, script = tmp_path / "FresingRender", _pack_script(tmp_path)
    _pack(inst / "Fresing Assets", {"b.blend": "old b", "same.txt": "same"})
    _put(inst / "Fresing Assets", {"b.blend": "b, but mine"})
    _pack(inst / "Fresing Assets.new", {"b.blend": "b 1.0.5", "damaged.txt": "x"}, "1.0.5")
    _put(inst / "Fresing Assets.new", {"mine.png": "mine", "damaged.txt": "y"})
    _run(script, "-InstallDir", inst)
    got = _sums(inst / "Fresing Assets")
    assert set(got) == {"b.blend", "b (own).blend", "logo.png", "same.txt", "mine.png", "damaged.txt", "pack.json"}
    assert got["b (own).blend"] == hashlib.sha256(b"b, but mine").hexdigest() and os.listdir(inst) == ["Fresing Assets"]


# ---- the files -------------------------------------------------------------------------------------------------------

def test_the_rule_is_the_same_text_in_both_scripts():
    assert _shared(INSTALL) == _shared(UNINSTALL)


def test_the_app_ships_the_list_of_the_blender_it_installs():
    """A new $BlenderVersion needs its list: python3 tools/make_blender_list.py <address of the zip>."""
    v = re.search(r'\$BlenderVersion\s*= "([\d.]+)"', INSTALL).group(1)
    rows = [r.split("\t") for r in _text(f"fresing_render/installer_files/blender-{v}-windows-x64.files.txt").splitlines() if r[0] != "#"]
    names = {r[0] for r in rows}
    assert len(rows) > 6000 and {"blender.exe", "blender-launcher.exe", "license/license.md"} <= names, len(rows)
    assert all(len(r) == 3 and r[1].isdigit() and re.fullmatch(r"\d{4}(-\d\d){2} \d\d(:\d\d){2}", r[2]) for r in rows)
    assert not [n for n in names if n.startswith("portable/")]


def test_every_build_lists_the_extensions_own_files(tmp_path):
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build_release
    _put(tmp_path, {**EXTENSION, "installer_files/Uninstall-FresingRender.ps1": "ps"})
    build_release.write_file_list(str(tmp_path))
    text = (tmp_path / build_release.FILE_LIST).read_text(encoding="utf-8")
    assert text.splitlines()[1:] == _ext_list({**EXTENSION, "installer_files/Uninstall-FresingRender.ps1": "ps"}).splitlines()
    assert f'$ExtensionList = "{build_release.FILE_LIST}"' in INSTALL
    build = _text("tools/build_release.py")
    assert build.index("write_file_list(stage)  ") < build.index("os.makedirs(DIST, exist_ok=True)")


def test_nothing_deletes_the_install_folder_or_a_blender_folder_whole():
    assert not re.search(r"Remove-Item -LiteralPath \$InstallDir\b(?!\\)[^\n]*-Recurse", UNINSTALL)
    for gone in (r"Remove-Item -LiteralPath $BlenderDir", r"Remove-Item -LiteralPath $old.FullName", r"Remove-Item -LiteralPath $LicenceDst",
                 r"Remove-Item -LiteralPath $OldPack", r'Destination (Join-Path $unpacked "portable")'):
        assert gone not in INSTALL, gone


def test_the_tool_names_are_the_apps():
    from fresing_render import appicon, winexe
    m = re.search(r"\$ToolFiles = '([^']+)'", UNINSTALL).group(1)
    for name in appicon.TOOLS.values():
        assert re.match(m, name), name
    for name in (winexe.COPY_NAME, winexe.STAMP_NAME, winexe.LOG_NAME):
        assert name in UNINSTALL or re.escape(name).replace(r"\ ", " ") in UNINSTALL, name
