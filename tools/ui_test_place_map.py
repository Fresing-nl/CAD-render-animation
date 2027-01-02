"""1052a. A local harbour, input through the real maker window, including the two separate questions."""
META = {"secs": 72, "key": "place_map", "checks": 18, "run": "app",
        "about": "Real app: search a town, draw four areas, edit and get one, then paste or type coordinates."}

import json
import math
import os
import struct
import sys
import zlib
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


def tile_png(pixels):
    """Loopback fixture, RGB from the test harbour. No app exporter involved."""
    def block(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))

    h, w, channels = pixels.shape
    header = struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[channels], 0, 0, 0)
    rows = b"".join(b"\0" + row.tobytes() for row in pixels)
    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", header) +
            block(b"IDAT", zlib.compress(rows)) + block(b"IEND", b""))


def server():
    from dataclasses import replace
    srv = t.S["srv"]
    store = t.mod("core.place_store")
    for k in store.VIEW:
        store.BY_KEY[k] = replace(store.BY_KEY[k], base=f"{srv.url}/{k}/")
    image = t.mod("core.geotiff")._png((Path(__file__).resolve().parents[1] / "tests/data/place/harbour.png").read_bytes(),
                                       indexed=True)
    tiles = {(i, j): tile_png(image[j*256:(j+1)*256, i*256:(i+1)*256]) for i in range(4) for j in range(4)}
    handler = srv.http.RequestHandlerClass
    original = handler.do_GET

    # Same shoreline, piers and street grid as harbour.png. Pixel (768, 832) is the search hit.
    elements = []
    geo = t.mod("core.geo")

    def way(points, tags, closed=False):
        nodes = []
        for x, y in points:
            lat, lon = geo.tile_pixel_ll(13653, 11915, 15, x-768+85, y-832+23)
            nodes.append(len(elements)+1)
            elements.append(dict(type="node", id=nodes[-1], lat=float(lat), lon=float(lon)))
        elements.append(dict(type="way", id=len(elements)+1, nodes=nodes+nodes[:int(closed)], tags=tags))

    way([(520, 1536), (520, 995), (676, 995), (676, 904), (709, 904), (709, 1100), (737, 1100),
         (737, 904), (800, 904), (800, 1100), (828, 1100), (828, 904), (891, 904), (891, 1100),
         (919, 1100), (919, 904), (1020, 904), (1118, 808), (1536, 808), (1536, 1536)],
        dict(natural="water", name="Alder Harbour"), True)
    for x in range(256, 1400, 128):
        end = 1400 if x <= 512 else 960 if x < 676 else 864 if x < 1100 else 768
        way([(x, 250), (x, end)], dict(highway="residential"))
        for y in range(384, end+1, 96):
            for a in range(x-112, x-18, 35):
                way([(a, y-80), (a+24, y-80), (a+24, y-50), (a, y-50)], dict(building="yes"), True)
    for y in range(288, 1200, 96):
        end = 1400 if y <= 768 else 1024 if y == 864 else 640 if y == 960 else 512
        way([(256, y), (end, y)], dict(highway="residential"))
    data = json.dumps(dict(version=.6, elements=elements)).encode()

    def post(h):
        h.rfile.read(int(h.headers.get("Content-Length", 0)))
        srv.seen.append(h.path)
        h.send(200, data, "application/json")

    handler.do_POST = post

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
    for xy in [(-170, 45), (50, 55), (160, 95), (220, -298), (-100, -310)]:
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
    return .4


@t.step
def preview():
    if t.OP().state(scene())["drawing"]:
        return "again"
    frame = t.OP().state(scene())["frame"]
    t.check("drawn outline on fetched picture", t.OP().shown(scene()) and
            len(t.OP().check_outline(scene().fresing.maker.place_shape, frame)) == 5)
    t.shot("map_check")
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


@t.step
def stop_server():
    # Finish the loopback thread before Blender shuts down Python.
    if srv := t.S.get("srv"):
        srv.http.shutdown()
        srv.http.server_close()
    return .2


t.STEPS.append(t.s_finish)
