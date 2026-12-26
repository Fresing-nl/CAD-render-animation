"""Task 0520 (owner's pick P8): "Allow online access" where Updates and Assets say it is off – the row's texts, the
button switching Blender's own setting, and a company set-up that keeps the app off line (no button, who decides)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from fresing_render.core import online as C


def test_the_row_says_what_it_means_or_who_decides():
    assert C.row(True) == {"show": False, "button": False, "lines": []}
    r = C.row(False)
    assert r["button"] and r["lines"] == [C.OFF, C.MEANS]
    assert "check for updates and fetch libraries" in C.MEANS and "Preferences > System > Network" in C.MEANS
    r = C.row(False, company=["Acme set-up [Company]"])
    assert not r["button"] and "Acme set-up [Company]" in r["lines"][0] and "decides" in r["lines"][0]
    r = C.row(False, started_offline=True)
    assert not r["button"] and "--offline-mode" in r["lines"][1]
    assert C.row(True, company=["x"])["show"] is False               # on is on: nothing to say


def test_who_decides_is_the_strictest_set_up():
    def s(name, level, online, label=""):
        return (SimpleNamespace(name=name, level=level, assets={"online": online}, badge=label or level.title()),)
    found = C.deciders([s("Mine", "mine", False), s("Team", "department", False), s("Acme", "company", False),
                        s("Open", "company", True)])
    assert found == ["Acme [Company]", "Team [Department]"]          # company first; "Mine" never decides for others
    assert C.deciders([]) == []
    assert "your organisation" in C.company_line([])


bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import libraries, online, prefs  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def offline(monkeypatch):
    monkeypatch.setenv(online.SAVE_ENV, "1")                         # never write this machine's preferences
    system = bpy.context.preferences.system
    was = system.use_online_access
    system.use_online_access = False
    yield system
    system.use_online_access = was


class _Box:
    """Stands in for a layout: records the texts and buttons drawn."""

    def __init__(self):
        self.texts, self.ops = [], []
        self.enabled = True
        self.active = True
        self.alert = False
        self.scale_y = 1.0

    def label(self, text="", **_kw):
        self.texts.append(text)

    def operator(self, idname, text="", **_kw):
        self.ops.append((idname, text))
        return SimpleNamespace()

    def row(self, **_kw):
        return self

    column = box = row

    def separator(self, **_kw):
        pass

    def prop(self, *_a, **_kw):
        pass


def test_the_button_switches_online_access_on(offline):
    assert not bpy.app.online_access
    s = online.state()
    assert s["button"] and s["lines"][0] == C.OFF
    assert bpy.ops.fresing.allow_online.poll()
    assert bpy.ops.fresing.allow_online() == {"FINISHED"}
    assert offline.use_online_access and bpy.app.online_access
    assert online.state()["show"] is False
    assert not bpy.ops.fresing.allow_online.poll()                    # nothing to do any more


def test_the_updates_box_has_the_button_while_off(offline):
    box = _Box()
    prefs.draw_updates(box, prefs.get())
    assert ("fresing.allow_online", C.BUTTON) in box.ops
    offline.use_online_access = True
    box = _Box()
    prefs.draw_updates(box, prefs.get())
    assert not [o for o in box.ops if o[0] == "fresing.allow_online"]


def test_a_company_set_up_hides_the_button_and_says_who_decides(offline, monkeypatch):
    monkeypatch.setattr(libraries, "policy", lambda: {"user_addresses": False, "sources": [], "setup_addresses": [],
                                                      "rows": []})
    s = online.state()
    assert not s["button"] and "your organisation" in s["lines"][0] and "decides" in s["lines"][0]
    assert not bpy.ops.fresing.allow_online.poll()
    box = _Box()
    prefs.draw_updates(box, prefs.get())
    assert not [o for o in box.ops if o[0] == "fresing.allow_online"]


def test_the_tooltip_says_what_it_does():
    doc = bpy.ops.fresing.allow_online.get_rna_type().description
    assert doc.startswith("Lets the app go on line") and "\n" not in doc
