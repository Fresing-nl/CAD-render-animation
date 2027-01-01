# Inside the assembled truck cab

All views use the same high-roof, rounded cab, seed 3. The first seven show **Comfort**. The two doors, service flap and tilt use their actual hinges. These are inspection renders from the vehicle meshes. The interior cameras omit glass, use the colour swatches in simple Cycles materials and have fill lights. The night picture shows the illuminated instruments. It is not a brightness measurement.

[Driver's eye](eye.jpg) · [Left door](left.jpg) · [Right door](right.jpg) · [From the bunk](bunk.jpg) · [Night](night.jpg) · [Service hatch](hatch.jpg) · [Tilt](tilt.jpg)

![Driver's eye](eye.jpg)
![Left door](left.jpg)
![Right door](right.jpg)
![Bunk](bunk.jpg)
![Night](night.jpg)
![Hatch](hatch.jpg)
![Tilt](tilt.jpg)

## Three whole cabs from the same camera

| Work truck | Comfort | Show truck |
| --- | --- | --- |
| ![Work](work.jpg) | ![Comfort](comfort.jpg) | ![Show](show.jpg) |

## Eight details in Show truck

Each camera is 50 cm from its target. The instrument close-up leaves the steering wheel off to show both dials. The other views have the wheel fitted.

| | |
| --- | --- |
| ![Wheel](wheel.jpg) | ![Instruments](instruments.jpg) |
| ![Second screen](screen.jpg) | ![Pedals](pedals.jpg) |
| ![Levers](levers.jpg) | ![Seat and belts](seat.jpg) |
| ![Lower bunk](bed.jpg) | ![Door lining](door.jpg) |

## What the independent reader saw

The [Actros side view](https://commons.wikimedia.org/wiki/File:Driving_cab_of_Mercedes-Benz_Actros_C_2658_%2820240923122853%29.jpg) shows a similar gap between the cushion and wheel and a berth close behind the seat. The [passenger view](https://commons.wikimedia.org/wiki/File:Driving_cab_pax_seat_of_Mercedes-Benz_Actros_C_2658_%2820240923122814%29.jpg) and [Scania sleeper](https://commons.wikimedia.org/wiki/File:Trans_Web_Scania_R450_TOPLINE_Sleeper_area.jpg) show the pull, mattress edge, curtains and lockers. The [Volvo FH](https://commons.wikimedia.org/wiki/File:Volvo_FH,_front_view,_open_doors.jpg) has a similar central core behind the flap. Its opening is taller with more pipes and ribs. The [MAN TGX](https://commons.wikimedia.org/wiki/File:MAN_TGX_V8_%2814254550455%29.jpg) shows the cab tipping forward with the engine left on the frame.

The main visible difference is the dashboard. The [Iveco S-Way](https://commons.wikimedia.org/wiki/File:Iveco_S-Way_Interior.jpg) and DAF XF have deeper consoles curving towards the driver. This one has a straight shelf with exposed supports that stand out at night. The reader saw no definite collision in the pictures. They recommended wider framing for the tilt and clearer views of the gauges, levers, bed and door. After the camera changes the reader could see the pull, mattress edge, both grips and bases, and both dials. The centre display has less contrast than the photograph.

Run `~/venv/bin/python tasks/1017_page/j/render.py` from the repository root with the project's Blender Python. Append individual picture names without the suffix for a selection. See [measurements and checker findings](../../1017/j/CHECK.md).
