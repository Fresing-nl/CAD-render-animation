"""1052a. A local harbour, input through the real maker window, including the two separate questions."""
META = {"key": "place_map", "checks": 17, "run": "app",
        "about": "Real app: search a town, draw four areas, edit and get one, then paste or type coordinates."}

import json
import math
import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_test_real_place as t  # noqa: E402

t.STEPS[:] = [t.s_start, t.s_open]


def scene():
    return bpy.context.scene


def view():
    return t.OP().state(scene()).get("map_view")


def region():
    return t.region(t.MW().area_of(t.mwin()))


def at(x=0, y=0):
    r = region()
    return int(r.x+r.width/2+x), int(r.y+r.height/2+y)


def button(key):
    x, y, w, h = view().buttons[key]
    r = region()
    t.click(r.x+x+w/2, r.y+y+h/2)


def text(value):
    bpy.context.window_manager.clipboard = value
    t.key("V", at(), ctrl=True)


def stroke(points):
    t.move(*at(*points[0]))
    t.ev("LEFTMOUSE", "PRESS", *at(*points[0]))
    for xy in points[1:]:
        t.move(*at(*xy))
    t.ev("LEFTMOUSE", "RELEASE", *at(*points[-1]))


def server():
    from dataclasses import replace
    srv = t.S["srv"]
    store = t.mod("core.place_store")
    for k in store.VIEW:
        store.BY_KEY[k] = replace(store.BY_KEY[k], base=f"{srv.url}/{k}/")
    image = t.mod("core.geotiff")._png((Path(__file__).resolve().parents[1] / "tests/data/place/harbour.png").read_bytes(),
                                       indexed=True)
    png = t.mod("core.web3d").png
    tiles = {(i, j): png(image[j*256:(j+1)*256, i*256:(i+1)*256]) for i in range(4) for j in range(4)}
    handler = srv.http.RequestHandlerClass
    original = handler.do_GET

    def get(h):
        if h.path.startswith("/tiles/"):
            _, _, z, x, y = h.path[:-4].split("/")
            srv.seen.append(h.path)
            i, j = int(x)-13651, int(y)-11913
            h.send(200, tiles.get((i, j), tiles[0, 0]), "image/png")
        elif h.path.startswith("/search/"):
            srv.seen.append(h.path)
            answer = dict(properties=dict(name="Port Alder", country="Norway", osm_value="town"),
                          geometry=dict(coordinates=[-30, 44]))
            h.send(200, json.dumps(dict(features=[answer])).encode(), "application/json")
        else:
            original(h)

    handler.do_GET = get


@t.step
def open_map():
    if not t.mwin() or not t.MW().W.get("laid"):
        return "again"
    server()
    scene().fresing.maker.place_far = False
    t.fres("place_page")
    return .6


@t.step
def consent():
    t.check("map opens without sending", view() and not t.S["srv"].seen)
    t.shot("map_consent")
    button("yes")
    return .6


@t.step
def words():
    if "search" not in view().buttons:
        return "again"
    button("search")
    text("Port Alder")
    return .4


@t.step
def submit():
    t.check("typing does not search", view().text == "Port Alder" and not any(
        p.startswith("/search") for p in t.S["srv"].seen))
    t.key("RET", at())
    return .6


@t.step
def answer():
    if not view().results or 0 not in view().buttons:
        return "again"
    t.check("Enter asks once", sum(p.startswith("/search/") for p in t.S["srv"].seen) == 1
            and view().results[0][0] == "Port Alder · Norway · town")
    t.shot("map_search")
    button(0)
    return .5


@t.step
def square():
    v = view()
    if not v.visible or any(k[0] != 15 or k not in v.pictures for k, _ in v.visible):
        return "again"
    t.check("all visible pictures arrived", all(v.pictures.values()))
    button("SQUARE")
    stroke([(-160, 130), (130, -160)])
    return .6


@t.step
def typed():
    t.check("drag square", view().editor.area[1].kind == "SQUARE")
    t.shot("map_square")
    button("Width")
    text("750")
    t.key("RET", at())
    return .5


@t.step
def circle():
    t.check("typed width", view().selection()[0].width == 750)
    t.shot("map_size")
    button("CIRCLE")
    stroke([(36, -105), (188, -105)])
    return .5


@t.step
def corners():
    t.check("circle", view().editor.area[1].kind == "CIRCLE")
    t.shot("map_circle")
    button("LINES")
    for xy in [(-120, 10), (42, 17), (160, 90), (212, -160), (-80, -190)]:
        t.click(*at(*xy))
    t.key("RET", at())
    return .6


@t.step
def hand():
    t.check("close five corners", len(view().editor.area[1].points) == 5)
    t.shot("map_corners")
    button("HAND")
    stroke([(45+180*math.cos(i*.07), -85+115*math.sin(i*.07)) for i in range(89)])
    return .6


@t.step
def undo():
    s = view().editor.area[1]
    t.check("draw by hand", s.kind == "LINES" and 5 < len(s.points) <= 60 and not s.fault(), str(len(s.points)))
    t.shot("map_hand")
    t.key("Z", at(), ctrl=True)
    return .4


@t.step
def accept():
    t.check("undo to five corners", len(view().editor.area[1].points) == 5)
    button("get")
    return .6


@t.step
def get_map():
    t.check("shape kept, step 2 asks separately", json.loads(scene().fresing.maker.place_shape)["kind"] == "LINES"
            and not view() and not any(p.startswith("/api") for p in t.S["srv"].seen))
    t.fres("place_get", agree=True)
    return .5


@t.step
def fetched():
    if t.F().busy():
        return "again"
    t.check("got map", t.OP().kept(scene()) is not None, t.F().job().error)
    t.OP().hide_picture(scene())
    bpy.context.window_manager.clipboard = "https://www.openstreetmap.org/#map=16/44.0000/-30.0000"
    t.fres("place_paste")
    t.check("paste", t.OP().at(scene()) == (44., -30.) and not scene().fresing.maker.place_shape)
    t.shot("map_link")
    scene().fresing.maker.place_text = "53.5373 N 9.918 E"
    t.check("coordinates", t.OP().at(scene()) == (53.5373, 9.918))
    t.shot("map_coordinates")
    t.check("page drew", not t.S["faults"], repr(t.S["faults"][:2]))
    return .3


t.STEPS.append(t.s_finish)
