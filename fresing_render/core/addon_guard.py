"""Task 0783 (study 0750, M3): code add-ons – the rules, without Blender.

An add-on inside Blender can open a network port and run what another program sends it (Blender Lab's MCP server does:
``localhost:9876``, no password), and that goes round the app's checks, the Client view's lock included. So the app
looks for two things: that add-on by name, and a TCP port that this program (Blender itself) listens on.

The port lookup is Linux ``/proc`` and Windows' own table (``iphlpapi``); any failure answers "no port" – the app is never
stopped by this check.
"""

from __future__ import annotations

import os
import re
import socket
import sys

LAB_NAMES = ("blendermcp",)                  # the module or add-on name, letters only


def is_lab(module: str, name: str = "") -> bool:
    """Is this add-on Blender Lab's AI server (or another "Blender MCP" add-on of that name)?"""
    return any(want in re.sub(r"[^a-z]", "", text.lower()) for text in (module, name) for want in LAB_NAMES)


# ---------------------------------------------------------------------------
# listening ports of this program
# ---------------------------------------------------------------------------

def parse_proc(text: str, inodes: set) -> set:
    """``/proc/net/tcp``(6): the local ports in LISTEN state whose socket inode is in ``inodes``."""
    out = set()
    for line in text.splitlines()[1:]:
        parts = line.split()
        if len(parts) > 9 and parts[3] == "0A" and parts[9] in inodes:
            out.add(int(parts[1].rsplit(":", 1)[1], 16))
    return out


def _linux_ports() -> set:
    inodes = set()
    for fd in os.listdir("/proc/self/fd"):
        try:
            link = os.readlink("/proc/self/fd/" + fd)
        except OSError:
            continue
        if link.startswith("socket:["):
            inodes.add(link[8:-1])
    out = set()
    for name in ("tcp", "tcp6"):
        try:
            with open("/proc/self/net/" + name, encoding="ascii") as f:
                out |= parse_proc(f.read(), inodes)
        except OSError:
            continue
    return out


def parse_table(data: bytes, pid: int, row: int, port_at: int, pid_at: int) -> set:
    """Windows' listener table: a DWORD count, then rows of ``row`` bytes; the port is network byte order."""
    out = set()
    count = int.from_bytes(data[:4], "little")
    for i in range(count):
        at = 4 + i * row
        if at + row > len(data):
            break
        if int.from_bytes(data[at + pid_at:at + pid_at + 4], "little") != pid:
            continue
        out.add(int.from_bytes(data[at + port_at:at + port_at + 2], "big"))
    return out


def _windows_ports() -> set:
    import ctypes
    from ctypes import wintypes
    get = ctypes.WinDLL("iphlpapi").GetExtendedTcpTable
    get.restype = wintypes.DWORD
    get.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.BOOL, wintypes.ULONG, ctypes.c_int,
                    wintypes.ULONG]
    out = set()
    # family, row bytes, offset of the local port, offset of the owning process (MIB_TCP(6)ROW_OWNER_PID)
    for family, row, port_at, pid_at in ((2, 24, 8, 20), (23, 56, 20, 52)):
        size = wintypes.DWORD(0)
        get(None, ctypes.byref(size), False, family, 3, 0)          # 3 = TCP_TABLE_OWNER_PID_LISTENER
        for _try in range(3):
            buf = ctypes.create_string_buffer(size.value + 1024)
            size = wintypes.DWORD(len(buf))
            code = get(buf, ctypes.byref(size), False, family, 3, 0)
            if code == 0:
                out |= parse_table(buf.raw, os.getpid(), row, port_at, pid_at)
            if code != 122:                                         # 122 = the table grew: once more
                break
    return out


def listening_ports() -> set:
    """The TCP ports this program listens on. Empty when it cannot be read."""
    try:
        if sys.platform == "win32":
            return _windows_ports()
        if sys.platform.startswith("linux"):
            return _linux_ports()
    except Exception as exc:  # noqa: BLE001 - a check that must never stop the app
        print("Fresing Render (add-ons): ports not read:", exc)
    return set()


def open_port(port: int = 0) -> socket.socket:
    """A listening socket on this computer only – the stand-in of the tests and the PC check."""
    s = socket.socket()
    s.bind(("127.0.0.1", port))
    s.listen(1)
    return s


# ---------------------------------------------------------------------------
# the words
# ---------------------------------------------------------------------------

def _names(names: list) -> str:
    return ", ".join(f"'{n}'" for n in names[:3]) + (" …" if len(names) > 3 else "")


def what(lab: list, ports: set, others: list) -> str:
    """One short line of what is on, "" when nothing is. ``lab``: names of Lab add-ons; ``ports``: listening ports;
    ``others``: names of the other add-ons that are on (who may have opened a port)."""
    if lab:
        return f"Add-on {_names(lab)} is on"
    if ports:
        port = f"port {min(ports)}"
        if others:
            return f"Add-on {_names(others)} listens on {port}" if len(others) == 1 else \
                f"An add-on listens on {port} ({_names(others)})"
        return f"Something in this app listens on {port}"
    return ""


HOW_OFF = "Turn it off: Fresing > Show > Show all of Blender, then Edit > Preferences > Add-ons, and start the app again."


def warning(found: str) -> str:
    """The line at start: what it means first (the left panel's message row is two short lines), then what and how."""
    return f"Others can reach your project! {found}: any program on this PC could get in. {HOW_OFF}"


def refusal(found: str) -> str:
    return f"Client view stays off. {warning(found)}"
