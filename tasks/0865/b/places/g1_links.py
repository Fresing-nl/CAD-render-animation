"""0834g: made-up map links and typed places against what each one means (written by hand from the links' own forms)."""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)))
from fresing_render.core.geo import read_place
A = (52.3702, 4.8952)
C = [("https://www.google.com/maps/place/Dam/@52.30,4.80,14z/data=!3m1!4b1!4m6!3m5!1s0x47:0x5!8m2!3d52.3702!4d4.8952!16zL", A),
 ("https://www.google.com/maps/search/?api=1&query=52.3702%2C4.8952", A), ("https://www.google.com/maps/@?api=1&map_action=map&center=52.3702,4.8952&zoom=12", A),
 ("https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=52.3702,4.8952", A), ("https://maps.google.com/?q=52.3702,4.8952&ll=52.1,4.1&z=10", A),
 ("https://www.google.com/maps/dir/?api=1&destination=52.3702,4.8952", A), ("https://www.google.com/maps/dir/51.9,4.4/52.3702,4.8952/@52.1,4.6,10z", "route"),
 ("https://www.google.com/maps/dir//52.3702,4.8952/@52.1,4.6,10z", A), ("https://maps.google.com/?daddr=52.3702,4.8952&ll=52.1,4.6", A),
 ("https://www.google.com/maps/place/52%C2%B022'12.7%22N+4%C2%B053'42.7%22E/@52.1,4.1,17z", A), ("https://www.google.nl/maps/place/-33.8568,151.2153", (-33.8568, 151.2153)),
 ("https://maps.apple.com/?ll=52.3702,4.8952&q=Dam", A), ("https://maps.apple.com/?q=52.3702,4.8952&sll=52.1,4.1", A), ("https://maps.apple.com/place?coordinate=52.3702,4.8952&name=Dam", A),
 ("https://maps.apple.com/?daddr=52.3702,4.8952&ll=52.1,4.1", A), ("https://maps.apple.com/directions?destination=52.3702,4.8952", A),
 ("https://www.bing.com/maps?cp=52.1~4.1&lvl=15&sp=point.52.3702_4.8952_Dam_note", A), ("https://www.bing.com/maps?cp=52.3702~4.8952&lvl=11", A), ("https://www.bing.com/maps?where1=52.3702,4.8952&cp=52.1~4.1", A),
 ("https://bing.com/maps/default.aspx?rtp=pos.51.9_4.4~pos.52.3702_4.8952&cp=52.1~4.1", "route"),
 ("https://www.openstreetmap.org/?mlat=52.3702&mlon=4.8952#map=12/52.1/4.1", A), ("https://www.openstreetmap.org/?mlat=52.3702&amp;mlon=4.8952#map=12/52.1/4.1", A),
 ("https://www.openstreetmap.org/search?query=52.3702%2C4.8952#map=5/52.1/4.1", A), ("https://www.openstreetmap.org/#map=15/52.3702/4.8952", A),
 ("https://www.openstreetmap.org/directions?engine=x&route=51.9%2C4.4%3B52.3702%2C4.8952#map=10/52.1/4.6", "route"), ("geo:0,0?q=52.3702,4.8952(Dam)", A), ("geo:52.3702,4.8952;u=35", A),
 ("https://www.google.com/maps?q=N52.3702+E4.8952", A), ("https://www.google.com/maps/search/52.3702+4.8952/@52.1,4.1,10z", A), ("https://www.google.com/maps/search/4.8952+E+52.3702+N", A),
 ("52.3702N, 4.8952E", A), ("N 52° 22.212' E 4° 53.712'", A), ("52,3702 N 4,8952 O.L.", A), ("4.8952 E, 52.3702 N", A), ("52°22'12.7\"NB 4°53'42.7\"OL", A), ("lat 52,3702 lon 4,8952", A), ("lon 4.8952 lat 52.3702", A),
 ("52.3702 -4.8952", "ask"), ("121000 487000", "no"), ("121.000, 487.000", "no"), ("52 22 4 53", "no"), ("33.8568 S 151.2153 E", (-33.8568, 151.2153)), ("-33.8568, 151.2153", (-33.8568, 151.2153)), ("151.2153, -33.8568", "no")]
bad = 0
for t, want in C:
    r = read_place(t); got = (round(r.lat, 3), round(r.lon, 3)) if r.status == "ok" else r.status
    ok = got == want or (isinstance(want, tuple) and isinstance(got, tuple) and max(abs(a - b) for a, b in zip(got, want)) < 2e-3)
    kind = "ok   " if ok else ("REFUSED" if got in ("no", "ask") else "WRONG PLACE, no word" )
    print(f"{kind:9s} {str(got):18s} want {str(want):18s} {t[:110]}")
