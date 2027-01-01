"""The page with the pictures of task 0888e: ``python3 make.py`` writes index.html; ``--one <file>`` the same with the pictures in it."""
import base64
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURES = (
    ("City bus", (("city", "City bus, half full, seen from the back row. Thin seat shells with a blue inlay, yellow poles and rails, straps."), ("city_full", "City bus, full. People stand and hold the rail; the screens for the next stop hang at the front."),
                  ("cab", "The driver's place in the city bus: seat, steering wheel, instruments, ticket machine, cab door with glass."), ("wheelchair", "City bus, opposite the second door: the place for a wheelchair or a pram, with back rest, folding seat and blue call button."))),
    ("Regional bus", (("regional", "Regional bus, some seats taken. Thicker seats with armrests, open luggage racks, a step up in the floor."),)),
    ("Coach", (("coach", "Coach, looking back from the front. High seats with belts (red buckles) and head covers, closed luggage racks with reading lamps, curtains."),
               ("coach_back", "Coach, at the second door: toilet cabin and small kitchen with sink and coffee machine."), ("table", "Coach: a table with four seats."))),
    ("Old bus and double-decker", (("old", "Old city bus: brown benches, chrome rails."), ("stairs", "Double-decker, lower deck: the stairs up on the left, the rear stairs further ahead."))),
    ("Empty and full", (("cut_empty", "City bus with the roof and door side taken off, empty."), ("cut_full", "The same bus, full. It is one choice: nobody, driver alone, some, half, full."))),
    ("At dusk", (("dusk", "City bus at dusk, its ceiling lights on, seen from the road."), ("dusk_coach", "Coach at dusk, from the side."))),
    ("Close, further away, in traffic", (("through", "Through the windows by day, close-up."), ("through_normal", "The same at Normal: simpler seats and people."), ("through_traffic", "The same in Traffic: rows and people are dark blocks. Meant for a bus far away."))),
    ("Shape only, in grey", (("grey", "Driver, seats and people of the city bus in grey."), ("grey_coach", "The coach in grey, roof and door side taken off."))))
HEAD = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Inside a bus - 0888e</title>
<style>body{font:17px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#222;background:#fafafa}img{width:100%;display:block;border-radius:6px}figure{margin:0 0 2rem}figcaption{margin-top:.4rem}h2{margin-top:2.5rem}</style>
<h1>Inside a bus</h1>
<p>Look at the seats, the driver's place, what hangs and stands inside, and the people. <b>The outside is still the plain one</b>: the real body of the city bus is task 0888b, waiting for your OK on its own page.
By day the pictures from inside have the ceiling lights on. All shapes are invented; no maker's name or badge.</p>
"""


def main():
    one = sys.argv[2] if "--one" in sys.argv else ""
    out = [HEAD]
    for title, rows in PICTURES:
        out.append(f"<h2>{title}</h2>")
        for n, line in rows:
            f = os.path.join(HERE, "img", n + ".jpg")
            src = "data:image/jpeg;base64," + base64.b64encode(open(f, "rb").read()).decode() if one else f"img/{n}.jpg"
            out.append(f'<figure><img src="{src}" alt="{line}"><figcaption>{line}</figcaption></figure>')
    with open(one or os.path.join(HERE, "index.html"), "w", encoding="utf-8") as q:
        q.write("\n".join(out) + "\n</html>\n")


main()
