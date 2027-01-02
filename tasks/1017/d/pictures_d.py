"""1017d. Use tasks/1019/a/paint.cpp compiled as paint.so in REVIEW_DIR.
PYTHONPATH=.:tasks/1019/a ~/venv/bin/python tasks/1017/d/pictures_d.py
"""
from pathlib import Path
from pictures import F, V, Image, ImageDraw, font, INK

DEST = Path(__file__).parent
CASES = dict(long_round={}, site=dict(axles="8x4", body="tipper"),
             electric=dict(engine="electric_axle", axles="4x2"),
             town=dict(body="box", rear=["tail_lift", "lamps"]),
             long_square=dict(left=["gas"], right=["gas"]), old_bonnet={},
             loader=dict(axles="6x4", body="flat", crane="loader", crane_size="m", crane_tool="winch"))


def example(name):
    sp = V.new("truck", design="truck_"+("site" if name == "loader" else name), seed=3, quality="full")
    return F.FRAME.layout(V.change(sp, **CASES[name]) if CASES[name] else sp)


def diagram():
    from fresing_render.core.vehicles.frame_room import clips
    im = Image.new("RGB", (1480, 900), "#f4f6f7")
    d = ImageDraw.Draw(im)
    d.rectangle((0,0,1480,88), fill=INK)
    d.text((40,21), "Inside the left rail     /     Front axle at zero", font=font(34, True), fill="white")
    for j,(name, label) in enumerate([("long_round","Road tractor   4 × 2"), ("loader","Loader crane   6 × 4"),
                                       ("site","Site tipper   8 × 4")]):
        lay = example(name)
        r = next(p.v for p in lay.full_pieces() if p.kind=="rails")
        info = r.installation
        run = info["runs"][0]
        def x(a):
            return round(115-a*158)
        y = 172+240*j
        d.text((40,y-63), label, font=font(28,True), fill=INK)
        d.rectangle((x(.37),y,x(-r.length),y+105),fill="#dbe4e9")
        for part,lo,hi in info["boxes"]:
            a,b = x(hi[0]),x(lo[0])
            if part.startswith("axle"):
                d.ellipse(((a+b)//2-17,y+113,(a+b)//2+17,y+147),fill=INK)
                d.text(((a+b)//2,y+130),part[-1],anchor="mm",font=font(20,True),fill="white")
            elif lo[1]<=.38<=hi[1] and lo[2]<0 and hi[2]>-.22 and lo[2]>=-.23:
                d.rectangle((a,y,b,y-lo[2]*380),fill="#d79145" if part=="leg foot" else "#8296a3")
            elif lo[1]==.425 and b-a>35 and part not in ("skirts","side_guard"):
                d.text(((a+b)//2,y-14),part.upper(),anchor="ms",font=font(17,True),fill=INK)
        d.line([(x(a),y-h*380) for a,h in run],fill="#007976",width=6)
        for a,h in clips(run):
            d.rectangle((x(a)-3,y-h*380-7,x(a)+3,y-h*380+7),fill=INK)
    d.text((40,841),"Teal   service route       Grey   fixings and crossmembers       Amber   crane legs       Numbers   axles",
           font=font(23),fill=INK)
    im.save(DEST/"map.jpg", quality=89)


if __name__ == "__main__":
    diagram()


def draw(name, parts, eye, title, caption, target=None, span=None, height=800):
    from pictures import mesh, render
    w = 1560
    im, _ = render({"frame":mesh(parts)}, eye, (w*2,height*2), target, span)
    page = Image.new("RGB",(w,height+92),INK)
    page.paste(im.resize((w,height), Image.Resampling.LANCZOS),(0,92))
    d = ImageDraw.Draw(page)
    d.text((40,26),title,font=font(34,True),fill="white")
    d.text((w-42,31),caption,anchor="ra",font=font(26),fill="#a5d7db")
    for quality in range(92,59,-4):
        path = DEST/(name+".jpg")
        page.save(path, quality=quality, optimize=True)
        if path.stat().st_size < 295000:
            break


def service():
    from pictures import M
    lay = example("long_round")
    frame = [p for p in lay.full_pieces() if p.kind in ("engine","gearbox","cooling","shafts","rails","body")]
    model = M.joined(frame, [], "full", True, F.BUDGET)
    draw("motor",model.parts,(.57,-1,.49),"Road tractor   /   Diesel","Fan, turbo, exhaust and clutch housing",(-.48,0,.98),3.12,1020)
    draw("air",model.parts,(-.57,.79,-.56),"Air and wiring","Reservoirs, cartridges and rail clips",(-2.20,0,.70),1.85,940)
    draw("route", model.parts,(-.55,-.9,.8),"Open frame   /   4 × 2","Side equipment removed",height=860)
