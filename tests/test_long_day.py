"""1055b. The order can be replayed and the comparison must catch a plausible wrong result."""
import pytest

from fresing_render.pccheck.long_day import compare, plan


def test_replay():
    orders = set()
    for seed in range(50):
        steps = plan(seed)
        assert steps == plan(seed)
        assert steps.index("joint") < steps.index("steps") < steps.index("update")
        assert steps.index("camera") < steps.index("make")
        assert steps[-4:] == ["save", "other", "back", "small"]
        pos = steps.index("undo")
        n = steps.count("undo")
        assert 2 <= n <= 4 and steps[pos:pos + 2*n] == ["undo"] * n + ["redo"] * n
        assert steps.count("redo") == n
        assert {"ground", "looks", "truck", "copies", "sea", "click"} <= set(steps)
        for a, b in [("window", "close"), ("live", "solid"), ("client", "leave"), ("make", "cancel")]:
            assert steps[steps.index(a)+1] == b
        orders.add(tuple(steps))
    assert len(orders) > 40
    assert "ground" not in plan(1, "place")


@pytest.mark.parametrize("change", [{"objects": {"wrong": 1}}, {"objects": {"part": 2}},
                                    {"steps": []}, {"joints": ["different"]}, {"looks": ["blue"]}])
def test_equal_counts_are_not_enough(change):
    original = dict(objects={"part": 1}, steps=["lift"], joints=["boom"], looks=["red"])
    compare(original, dict(original))
    with pytest.raises(RuntimeError):
        compare(original, {**original, **change})


def test_pc_line(tmp_path, monkeypatch):
    bpy = pytest.importorskip("bpy")
    import addon_utils
    import fresing_render
    from fresing_render.pccheck import runner
    monkeypatch.setenv("FRESING_PCCHECK_DIR", str(tmp_path / "history"))
    monkeypatch.setenv("FRESING_SELFTEST_NO_GPU", "1")
    monkeypatch.setenv("FRESING_PCCHECK_ONLY", "project.long_day")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        run = runner.run("full", str(tmp_path), open_report=False)
        assert len(run.results) == 1
        result = run.results[0]
        assert result.status == "OK", result.reason
        assert "19 actions" in result.note and "memory change" in result.metrics
    finally:
        fresing_render.unregister()


def test_console_crash_and_memory():
    from tools.long_day import report
    config = dict(seed=7, model="stress", minutes=60)
    lines = ['LONG_DAY {"begin":"import","before":465,"seed":7}',
             'LONG_DAY {"end":"import","gap":2.1,"after":500,"error":""}',
             'LONG_DAY {"begin":"small","before":1400,"seed":7}',
             'LONG_DAY {"end":"small","gap":0.1,"after":805,"error":""}',
             'Traceback (most recent call last):',
             'LONG_DAY {"begin":"undo","before":805,"seed":8}']
    result = report(lines, -11, config)
    assert not result["complete"] and result["errors"] == 1
    assert result["examples"][0]["begin"] == "undo"
    assert result["console_count"] == 1 and result["freezes"] == 1 and result["growth_mb"] == 305
    assert not report(lines[:4], 0, config)["complete"]
    assert report(lines[:4] + ['LONG_DAY {"done":true,"elapsed":3600}'], 0, config)["complete"]


def test_modal_reader_does_not_finish_before_the_event_loop():
    from types import SimpleNamespace
    from fresing_render.pccheck.long_day import wait_import
    job = SimpleNamespace(done=False, error="")
    wait = wait_import(job)
    next(wait)
    next(wait)
    job.done = True
    assert list(wait) == [None]
    job.error = "read failed"
    with pytest.raises(RuntimeError, match="read failed"):
        list(wait_import(job))
    job.done = False
    with pytest.raises(RuntimeError, match="did not finish"):
        list(wait_import(job, timeout=0))


def test_action_trace_survives_summary_and_fits_results_branch():
    import json
    from tools.long_day import report
    config = dict(seed=1055, model="small", minutes=60)
    action = ['LONG_DAY {"begin":"truck","before":1000,"seed":1055}',
              'LONG_DAY {"end":"truck","seconds":3.2,"gap":2.1,"after":1100,"objects":54,"error":""}']
    result = report(action * 5000, 0, config)
    trace = result["trace"].splitlines()
    assert trace[0] == "seed action seconds gap before_MiB after_MiB objects failed"
    assert trace[1] == "1055 truck 3.2 2.1 1000 1100 54 0"
    assert 0 < result["omitted"] == 5000 - len(trace) + 1
    assert result["counts"]["truck"] == result["freezes"] == 5000
    assert len(json.dumps(result)) < 110000
    crash = report(action[:1], -11, config)
    assert crash["trace"].endswith("1055 truck - - 1000 - - 1")
    assert crash["omitted"] == 0
