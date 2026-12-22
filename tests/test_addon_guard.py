"""Task 0783: a code add-on is on - the line at start and the Client view that stays off."""
from __future__ import annotations

import socket
import sys

import pytest

from fresing_render.core import addon_guard as C

PROC = """  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode
   0: 0100007F:2474 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 111 1
   1: 0100007F:1F90 00000000:0000 01 00000000:00000000 00:00000000 00000000  1000        0 222 1
   2: 00000000:0050 00000000:0000 0A 00000000:00000000 00:00000000 00000000  1000        0 333 1
"""


def test_proc_table_takes_listening_sockets_of_this_program_only():
    assert C.parse_proc(PROC, {"111", "222"}) == {9332}          # 222 is connected, 333 someone else's


def test_windows_table_takes_rows_of_this_program_only():
    def row(port, pid):                                          # MIB_TCPROW_OWNER_PID
        return (2).to_bytes(4, "little") + b"\x7f\0\0\x01" + port.to_bytes(2, "big") + bytes(10) + pid.to_bytes(4, "little")
    data = (2).to_bytes(4, "little") + row(9876, 42) + row(80, 7)
    assert C.parse_table(data, 42, 24, 8, 20) == {9876}


def test_a_real_port_is_seen_and_gone_again():
    if sys.platform not in ("linux", "win32"):
        pytest.skip("no port table on this system")
    with C.open_port() as s:
        port = s.getsockname()[1]
        assert port in C.listening_ports()
    assert port not in C.listening_ports()


def test_lab_by_name_and_the_words():
    assert C.is_lab("bl_ext.user_default.blender_mcp", "")
    assert C.is_lab("addon", "Blender MCP")
    assert not C.is_lab("io_scene_gltf2", "glTF 2.0 format")
    assert not C.is_lab("blenderkit", "BlenderKit")
    assert C.what([], set(), ["BlenderKit"]) == ""               # an add-on that opens nothing is no finding
    assert "'Blender MCP'" in C.what(["Blender MCP"], set(), ["Blender MCP"])
    assert C.what([], {9999}, ["Server"]) == "Add-on 'Server' listens on port 9999"
    assert C.what([], {9999}, []) == "Something in this app listens on port 9999"
    why = C.refusal("Add-on 'x' is on")
    assert why.startswith("Client view stays off.") and "Add-on 'x' is on" in why


STANDIN = '''bl_info = {"name": "Stand-in server", "blender": (5, 0, 0), "category": "System"}
import socket
SOCK = []
def register():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(1); SOCK.append(s)
def unregister():
    while SOCK:
        SOCK.pop().close()
'''


@pytest.fixture
def app(tmp_path):
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    from fresing_render.blender import addon_guard, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    (tmp_path / "standin_server_addon.py").write_text(STANDIN, encoding="utf-8")
    sys.path.insert(0, str(tmp_path))
    yield bpy, addon_utils, addon_guard, workspaces
    addon_utils.disable("standin_server_addon", default_set=True)
    sys.path.remove(str(tmp_path))
    sys.modules.pop("standin_server_addon", None)
    fresing_render.unregister()


def test_a_stand_in_add_on_stops_the_client_view(app):
    bpy, addon_utils, guard, workspaces = app
    scene = bpy.context.scene
    workspaces.use_all(scene)
    assert guard.check() == "" and guard.line() == ""
    addon_utils.enable("standin_server_addon", default_set=True)
    assert "Stand-in server" in guard.check()
    assert "reach your project!" in guard.line()
    assert bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", name="Client view") == {"CANCELLED"}
    assert not workspaces.locked(scene)
    from fresing_render.blender import ui_left
    assert any("Stand-in server" in text for _icon, text in ui_left.messages(bpy.context))
    addon_utils.disable("standin_server_addon", default_set=True)
    assert guard.line() == ""                                    # the line goes with the add-on
    assert bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", name="Client view") == {"FINISHED"}
    assert workspaces.locked(scene)
    workspaces.use_all(scene)


def test_the_apps_own_port_is_no_finding(app):
    _bpy, _addon_utils, guard, _workspaces = app
    with C.open_port() as s:
        port = s.getsockname()[1]
        assert str(port) in guard.check()
        guard.own_port(port)
        try:
            assert guard.check() == ""
        finally:
            guard.own_port(port, False)
