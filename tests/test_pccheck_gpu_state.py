"""Task 0659a: "built-in graphics only" in the PC check and the self-test.

One decision (``pccheck.runner.decide_gpu``) from made-up adapter lists and Cycles device answers: a PC with only the
processor's built-in graphics skips the GPU lines with a plain text; a PC whose card Cycles cannot find fails with that
maker's driver hint; ``FRESING_SELFTEST_NO_GPU=1`` behaves as before; nothing known keeps the old text.
"""

import pytest

from fresing_render.core.gpu_choice import Adapter
from fresing_render.pccheck import runner
from fresing_render.pccheck.core import Skipped

UHD = Adapter("Intel(R) UHD Graphics 750", 0x8086, 0x4C8A, dedicated_mb=128)
IRIS = Adapter("Intel(R) Iris(R) Xe Graphics", 0x8086, 0x9A49, dedicated_mb=128)
RYZEN = Adapter("AMD Radeon(TM) Graphics", 0x1002, 0x1638, dedicated_mb=512)
BASIC = Adapter("Microsoft Basic Render Driver", 0x1414, 0x8C, software=True)
RTX = Adapter("NVIDIA GeForce RTX 2070 SUPER", 0x10DE, 0x1E84, dedicated_mb=8192)
RX = Adapter("AMD Radeon RX 6700 XT", 0x1002, 0x73DF, dedicated_mb=12288)
ARC = Adapter("Intel(R) Arc(TM) A750 Graphics", 0x8086, 0x56A1, dedicated_mb=8192)
ODD = Adapter("Some Graphics Adapter", 0x1234, 0x1, dedicated_mb=0)


def test_built_in_only_is_skipped_with_the_plain_text():
    for found in ([UHD], [UHD, BASIC], [IRIS], [RYZEN]):
        st = runner.decide_gpu(False, found)
        assert st.state == runner.BUILT_IN_ONLY, found
        assert st.skipped == "skipped: built-in graphics only – Cycles renders on the processor here (a supported " \
                             "graphics card: NVIDIA, AMD Radeon RX 5000 or newer, Intel Arc)"


def test_a_card_cycles_cannot_find_fails_with_its_makers_hint():
    st = runner.decide_gpu(False, [UHD, RTX])
    assert st.state == runner.CARD_NOT_FOUND and not st.skipped
    assert "NVIDIA GeForce RTX 2070 SUPER" in st.problem() and "NVIDIA driver (535 or newer)" in st.problem()
    st = runner.decide_gpu(False, [RYZEN, RX])
    assert st.state == runner.CARD_NOT_FOUND and st.maker == "AMD"
    text = st.problem()
    assert "AMD Radeon RX 6700 XT" in text and "24.9.1" in text and "NVIDIA" not in text
    st = runner.decide_gpu(False, [ARC])
    assert st.state == runner.CARD_NOT_FOUND and "Intel Arc" in st.problem() and "NVIDIA" not in st.problem()
    assert st.problem("the self-test").endswith("then run the self-test again")


def test_a_device_runs_the_lines():
    for found in ([ARC], [UHD], [], [UHD, RTX]):     # an Arc or a built-in chip Cycles does find: the lines run
        st = runner.decide_gpu(True, found)
        assert st.state == runner.DEVICE and not st.skipped
    assert runner.decide_gpu(True, [], none_expected=True).state == runner.DEVICE


def test_nothing_known_keeps_the_old_text():
    for found in ([], [BASIC], [UHD, ODD]):
        st = runner.decide_gpu(False, found)
        assert st.state == runner.UNKNOWN and not st.skipped
        assert st.problem() == ("no supported graphics card found: renders use the processor (slow). Update the "
                                "NVIDIA driver (535 or newer), then run the PC check again")


def test_no_gpu_variable_unchanged():
    for found in ([], [UHD], [RTX]):
        st = runner.decide_gpu(False, found, none_expected=True)
        assert st.state == runner.NONE_EXPECTED and st.skipped == "skipped: no graphics card"


def _ctx(monkeypatch, found, device="CPU", env=False):
    from fresing_render.blender import gpu_choice
    monkeypatch.setattr(gpu_choice, "adapters", lambda: list(found))
    if env:
        monkeypatch.setenv(runner.NO_GPU_ENV, "1")
    else:
        monkeypatch.delenv(runner.NO_GPU_ENV, raising=False)
    return runner.Context("w", "h", None, gpu=device)


@pytest.fixture
def no_bpy_gpu_choice(monkeypatch):
    """``blender.gpu_choice`` imports bpy; tests without it get a stand-in module."""
    import sys
    import types
    try:
        import fresing_render.blender.gpu_choice  # noqa: F401
    except ImportError:
        mod = types.ModuleType("fresing_render.blender.gpu_choice")
        mod.adapters = lambda: []
        monkeypatch.setitem(sys.modules, "fresing_render.blender.gpu_choice", mod)
        import fresing_render.blender as blender_pkg
        monkeypatch.setattr(blender_pkg, "gpu_choice", mod, raising=False)


def test_need_gpu_and_eevee(monkeypatch, no_bpy_gpu_choice):
    ctx = _ctx(monkeypatch, [UHD])
    with pytest.raises(Skipped, match="built-in graphics only"):
        ctx.need_gpu()
    with pytest.raises(Skipped, match=r"built-in graphics only .*\(EEVEE could not start here\)$"):
        ctx.gpu_optional(RuntimeError("x"))
    ctx = _ctx(monkeypatch, [UHD, RX])
    with pytest.raises(RuntimeError, match="AMD Software"):
        ctx.need_gpu()
    ctx.gpu_optional(RuntimeError("x"))             # a card that EEVEE could not start on: the caller raises (FAILED)
    ctx = _ctx(monkeypatch, [])
    with pytest.raises(RuntimeError, match="NVIDIA driver"):
        ctx.need_gpu()
    ctx = _ctx(monkeypatch, [], env=True)
    with pytest.raises(Skipped, match="^skipped: no graphics card$"):
        ctx.need_gpu()
    with pytest.raises(Skipped, match=r"^skipped: no graphics card \(EEVEE could not start here\)$"):
        ctx.gpu_optional(RuntimeError("x"))
    ctx = _ctx(monkeypatch, [UHD], device="GPU (ONEAPI): Intel Arc A750")
    ctx.need_gpu()
    ctx.gpu_optional(RuntimeError("x"))


def test_selftest_gpu_lines(monkeypatch, no_bpy_gpu_choice):
    from fresing_render import selftest
    from fresing_render.blender import gpu_choice
    monkeypatch.delenv(runner.NO_GPU_ENV, raising=False)
    monkeypatch.setattr(gpu_choice, "adapters", lambda: [UHD])
    with pytest.raises(selftest.Skipped, match="built-in graphics only"):
        selftest.gpu_line("CPU")
    with pytest.raises(selftest.Skipped, match="built-in graphics only"):
        selftest.need_render_gpu("CPU")
    assert selftest.gpu_line("CPU (Cycles add-on not loaded)") == "CPU (Cycles add-on not loaded)"
    with pytest.raises(RuntimeError, match="NVIDIA driver"):
        selftest.need_render_gpu("CPU (Cycles add-on not loaded)")
    monkeypatch.setattr(gpu_choice, "adapters", lambda: [UHD, RTX])
    with pytest.raises(RuntimeError, match=r"RTX 2070 SUPER.*535 or newer.*self-test again"):
        selftest.gpu_line("CPU")
    monkeypatch.setattr(gpu_choice, "adapters", lambda: [RX])
    with pytest.raises(RuntimeError, match="AMD Software"):
        selftest.need_render_gpu("CPU")
    monkeypatch.setattr(gpu_choice, "adapters", lambda: [])
    assert selftest.gpu_line("CPU") == "CPU"                       # nothing known: as before
    with pytest.raises(RuntimeError, match="NVIDIA driver"):
        selftest.need_render_gpu("CPU")
    assert selftest.gpu_line("GPU (OPTIX): RTX") == "GPU (OPTIX): RTX"
    monkeypatch.setenv(runner.NO_GPU_ENV, "1")
    with pytest.raises(selftest.Skipped, match="^skipped: no graphics card$"):
        selftest.gpu_line("CPU")
    with pytest.raises(selftest.Skipped, match="^skipped: no graphics card$"):
        selftest.need_render_gpu("CPU")


def test_built_in_chips_cycles_can_use_ask_for_a_driver():
    for name in ("Intel(R) Arc(TM) Graphics", "AMD Radeon 780M Graphics", "AMD Radeon(TM) 680M"):
        st = runner.decide_gpu(False, [Adapter(name, 0x8086 if "Intel" in name else 0x1002, 1, dedicated_mb=128)])
        assert st.state == runner.CARD_NOT_FOUND, name
    assert not runner.cycles_built_in("Intel(R) UHD Graphics 750")
    assert not runner.cycles_built_in("AMD Radeon(TM) Graphics")


def test_cycles_add_on_not_loaded_is_never_skipped(monkeypatch, no_bpy_gpu_choice):
    from fresing_render.blender import gpu_choice
    monkeypatch.setattr(gpu_choice, "adapters", lambda: [UHD])
    monkeypatch.delenv(runner.NO_GPU_ENV, raising=False)
    assert runner.gpu_state("CPU (Cycles add-on not loaded)").state == runner.UNKNOWN
    monkeypatch.setattr(gpu_choice, "adapters", lambda: [RTX])
    assert runner.gpu_state("CPU (Cycles add-on not loaded)").state == runner.UNKNOWN
    monkeypatch.setenv(runner.NO_GPU_ENV, "1")
    assert runner.gpu_state("CPU (Cycles add-on not loaded)").state == runner.NONE_EXPECTED   # PC check: as before
    assert runner.gpu_state("CPU (Cycles add-on not loaded)", strict=True).state == runner.UNKNOWN
