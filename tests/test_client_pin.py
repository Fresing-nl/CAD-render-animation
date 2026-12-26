"""Task 0733: a PIN on the Client view – the rules (no Blender) and the flow in Blender as a module.

The PIN keeps a visitor in the Client view; it protects no data. Kept in memory, a salted hash, never the digits."""

import json
import os

import pytest

from fresing_render.core import client_pin as C


def test_a_pin_is_exactly_four_digits():
    assert C.valid("0123") and C.valid("9999")
    for bad in ("", "123", "12345", "12a4", "١٢٣٤", " 123", "12.4", None, 1234):
        assert not C.valid(bad), bad
    assert C.entered("1234", "1234") == ""
    assert C.entered("1234", "1235") == C.DIFFERENT
    assert C.entered("123", "123") == C.NEED_FOUR


def test_the_stored_value_is_a_salted_hash_never_the_digits():
    import hashlib
    salt, digest = C.make("4821")
    # task 0791: "4821" is hex text too – 1 salt or hash in ~750 holds it by chance, so ask what it IS, not what it holds
    assert digest == hashlib.pbkdf2_hmac("sha256", b"4821", bytes.fromhex(salt), C.ROUNDS).hex() and len(salt) == 32
    fixed = C.make("4821", salt=bytes(16))
    assert "4821" not in fixed[0] and "4821" not in fixed[1]
    assert C.check("4821", salt, digest) and not C.check("4822", salt, digest) and not C.check("", salt, digest)
    assert C.make("4821")[0] != salt                       # a new salt each time
    assert C.make("4821")[1] != digest
    assert not C.check("4821", "zz", digest)               # a broken stored value is a no, not a crash
    with pytest.raises(ValueError):
        C.make("12")


def test_five_wrong_tries_in_a_row_wait_thirty_seconds():
    t = C.Tries()
    for i in range(4):
        t.failed(100.0 + i)
        assert t.left(100.0 + i) == 0
    t.failed(104.0)
    assert t.left(104.0) == C.WAIT_S and t.left(120.0) == 14.0 and t.left(135.0) == 0
    for i in range(4):                                     # a right try in between starts the count again
        t.failed(200.0)
    t.passed()
    t.failed(200.0)
    assert t.left(200.0) == 0
    assert "30 seconds" in C.wait_text(30.0) and "1 second." in C.wait_text(0.2)


bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import client_pin, lock, ops_workspace, workspaces  # noqa: E402

MACHINE = os.path.join(os.path.dirname(__file__), "data", "test_machine.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def clock():
    now = [1000.0]
    real, client_pin.CLOCK[0] = client_pin.CLOCK[0], (lambda: now[0])
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    client_pin.clear()
    yield now
    client_pin.CLOCK[0] = real
    client_pin.clear()
    workspaces.switch(scene, "All functions")


def _lock_with(pin="1234"):
    return bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", pin1=pin, pin2=pin)


def test_set_a_pin_wrong_stays_right_leaves(clock):
    sc = bpy.context.scene
    assert bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", pin1="1234", pin2="4321") == {"CANCELLED"}
    assert not lock.ON[0] and not client_pin.active()
    assert bpy.ops.fresing.client_pin_set("EXEC_DEFAULT", pin1="12", pin2="12") == {"CANCELLED"}
    assert _lock_with() == {"FINISHED"} and lock.ON[0] and client_pin.active()
    assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="9999") == {"CANCELLED"}
    assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"CANCELLED"}          # no PIN given = a wrong try
    assert lock.ON[0] and workspaces.locked(sc)
    assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="1234") == {"FINISHED"}
    assert not lock.ON[0] and not client_pin.active()


def test_the_wait_after_five_wrong_tries_never_lets_the_right_pin_through(clock):
    _lock_with()
    for _ in range(5):
        bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="0000")
    assert client_pin.waiting() == pytest.approx(30.0)
    assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="1234") == {"CANCELLED"} and lock.ON[0]
    assert "second" in client_pin.verify("1234")
    clock[0] += 12
    assert client_pin.waiting() == pytest.approx(18.0)
    clock[0] += 19
    assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="1234") == {"FINISHED"} and not lock.ON[0]


def test_without_a_pin_the_client_view_is_as_before(clock):
    sc = bpy.context.scene
    workspaces.switch(sc, "Client view")
    assert lock.ON[0] and not client_pin.active()
    assert bpy.ops.fresing.client_unlock("EXEC_DEFAULT") == {"FINISHED"} and not lock.ON[0]


def test_every_other_way_out_stays_shut_while_a_pin_is_on(clock):
    sc = bpy.context.scene
    _lock_with()
    assert ops_workspace.pick(_Op(), bpy.context, "All functions") == {"CANCELLED"}      # the click path
    assert lock.ON[0]
    from fresing_render.blender import app_layout
    assert not bpy.ops.fresing.open_app_layout.poll()
    assert bpy.ops.fresing.workspace_theirs("EXEC_DEFAULT") == {"CANCELLED"} and lock.ON[0]
    assert workspaces.locked(sc) and client_pin.active()
    # scripts, tests and the PC check keep working: pick(leave=True) is not asked, and leaving clears the PIN
    assert ops_workspace.pick(_Op(), bpy.context, "All functions", leave=True) == {"FINISHED"}
    assert not client_pin.active() and bpy.ops.fresing.open_app_layout.poll() in (True, False)


class _Op:
    def report(self, *_a):
        pass


def test_the_digits_leave_no_trace(clock, capfd):
    _lock_with("7391")
    bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="7392")
    bpy.ops.fresing.client_unlock("EXEC_DEFAULT", pin="7391")
    assert not any("739" in (getattr(o, "bl_idname", "") + str(o.properties.items() if hasattr(o, "properties") else ""))
                   for o in bpy.context.window_manager.operators)
    out = capfd.readouterr()
    assert "7391" not in out.out + out.err and "7392" not in out.out + out.err
    state = json.dumps(client_pin.STATE)
    assert "7391" not in state
    # nothing in the project: no property of the scene or of the settings holds a PIN
    sc = bpy.context.scene
    assert not [k for k in sc.keys() if "pin" in k.lower()]
    for cls in (client_pin.FRESING_OT_client_pin_set, lock.FRESING_OT_client_unlock):
        props = cls.bl_rna.properties
        for name in ("pin", "pin1", "pin2"):
            if name in props:
                assert {"SKIP_SAVE", "HIDDEN"} <= set(props[name].options) or props[name].is_skip_save
        assert "REGISTER" not in cls.bl_options if hasattr(cls, "bl_options") else True
