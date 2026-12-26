"""Links and typed places -> read_place; the sun against an own NOAA implementation."""
import sys, math, random
from datetime import datetime, timedelta, timezone
sys.path.insert(0, __file__.split("/tasks/")[0])
from fresing_render.core import geo, sun
T = ["https://www.google.com/maps/@52.3702,4.8952,15z",
"https://www.google.com/maps/place/Dam/@52.0,4.0,15z/data=!3m1!4b1!4m6!3m5!1s0x0:0x0!8m2!3d52.3702!4d4.8952!16s",
"https://www.google.com/maps/search/?api=1&query=52.3702%2C4.8952",
"https://maps.google.com/maps?ll=52.0,4.0&z=14&t=m&hl=en&gl=NL&mapclient=embed&q=52.3702,4.8952",
"https://maps.google.com/?q=52.3702,4.8952&ll=52.0,4.0",
"https://www.google.com/maps/dir/52.3702,4.8952/51.9,4.4/@52.1,4.6,10z",
"https://www.google.com/maps/dir/Home/Work/@52.1,4.6,10z/data=!3m1!4b1!4m9!4m8!1m1!4e2!1m5!1m1!1s0!2m2!1d4.8952!2d52.3702",
"https://www.google.com/maps/@?api=1&map_action=map&center=52.3702%2C4.8952&zoom=12",
"https://www.google.com/maps/@-33.8568,151.2153,3a,75y,90h,90t/data=!3m6",
"https://www.google.com/maps/@52.3702,4.8952,1500m/data=!3m1!1e3",
"https://www.google.com/maps/place/52%C2%B022'12.7%22N+4%C2%B053'42.7%22E/@52.3,4.7,17z",
"https://www.google.com/maps?q=52%C2%B022'12.7%22N+4%C2%B053'42.7%22E&z=17",
"https://www.google.com/maps/search/52.3702,+4.8952?entry=tts",
"https://www.openstreetmap.org/#map=15/52.3702/4.8952",
"https://www.openstreetmap.org/?mlat=52.3702&mlon=4.8952#map=12/52.0/4.0",
"https://www.openstreetmap.org/?mlon=4.8952&mlat=52.3702#map=12/52.0/4.0",
"https://www.openstreetmap.org/node/123#map=15/52.3702/4.8952&layers=N",
"https://www.bing.com/maps?cp=52.3702%7E4.8952&lvl=11.0",
"https://www.bing.com/maps?cp=52.0~4.0&lvl=11&sp=point.52.3702_4.8952_Dam",
"https://maps.apple.com/?ll=52.3702,4.8952&q=Dam",
"https://maps.apple.com/?ll=52.0,4.0&q=52.3702,4.8952",
"https://maps.apple.com/place?coordinate=52.3702,4.8952&name=x","https://maps.apple.com/?sll=52.3702,4.8952&q=Cafe",
"geo:52.3702,4.8952?z=15","geo:0,0?q=52.3702,4.8952(Dam)",
"53,5373 N 9,9180 E","53,5373 N, 9,9180 E","53.5373 N, 9,9180 E","N 53,5373 E 9,9180","53°32'14,3\" N 9°55'4,8\" O","53.5 N 9.9 O","53.5 N 9.9 0","52 Z 4 W",
"33.8568 S 151.2153 E","-33.8568, 151.2153","151.2153, -33.8568","-33.8568 S 18 E","52,37 4,89","52,37, 4,89","52,37,4,89","52.37 4.89","53 32 N 9 55 E","53 32 14 9 55 5","4.8952 E 52.3702 N","lat 52,37 lon 4,89","lon: 4.89 lat: 52.37","longitude 4.89, latitude 52.37","-0.5, -0.5","52.3702/4.8952","(52.3702, 4.8952)","52.3702N4.8952E","53 5 N 9 9 E","5 3 N 9 E","52.3702° N, 4.8952° E","52° 22.212' N 4° 53.712' E","1,234 N 5 E","-73.98, 40.75","9.918E, 53.5373N"]
for t in T:
    r = geo.read_place(t); print(f"{t[:110]:112}", r.status, r.lat, r.lon, r.zoom, "" if r.status=="ok" else (r.choices or r.message[:60]))

def noaa(u, lat, lon):
    jd = u.timestamp()/86400+2440587.5; t=(jd-2451545)/36525; R=math.radians
    L=(280.46646+t*(36000.76983+.0003032*t))%360; M=357.52911+t*(35999.05029-.0001537*t); e=.016708634-t*(.000042037)
    C=math.sin(R(M))*(1.914602-t*.004817)+math.sin(R(2*M))*.019993+math.sin(R(3*M))*.000289
    lam=L+C-.00569-.00478*math.sin(R(125.04-1934.136*t)); ob=23+(26+(21.448-t*46.815)/60)/60+.00256*math.cos(R(125.04-1934.136*t))
    dec=math.asin(math.sin(R(ob))*math.sin(R(lam))); y=math.tan(R(ob/2))**2
    eq=4*math.degrees(y*math.sin(2*R(L))-2*e*math.sin(R(M))+4*e*y*math.sin(R(M))*math.cos(2*R(L))-.5*y*y*math.sin(4*R(L))-1.25*e*e*math.sin(2*R(M)))
    m=(u.hour*60+u.minute+u.second/60+eq+4*lon)%1440; ha=R(m/4-180)
    # vector: east, north, up
    f=R(lat); E=-math.cos(dec)*math.sin(ha); N=math.sin(dec)*math.cos(f)-math.cos(dec)*math.sin(f)*math.cos(ha); U=math.sin(dec)*math.sin(f)+math.cos(dec)*math.cos(f)*math.cos(ha)
    return E,N,U
random.seed(1); worst=0
for _ in range(4000):
    u=datetime(2000,1,1,tzinfo=timezone.utc)+timedelta(seconds=random.randrange(int(50*365.25*86400))); la,lo=random.uniform(-89,89),random.uniform(-180,180)
    a=sun.blender_sun(*sun.position(u,la,lo,refraction=False)); b=noaa(u,la,lo)
    worst=max(worst,math.degrees(math.dist(a,b)))
print("scene direction against NOAA, 4000 places both halves: worst deg", worst)
for c,o,s in ((datetime(2026,3,29,1,59),1,"eu"),(datetime(2026,3,29,3,0),1,"eu"),(datetime(2026,10,25,2,30),1,"eu"),(datetime(2026,3,8,3,0),-5,"us"),(datetime(2026,11,1,1,30),-5,"us"),(datetime(2026,1,1,12),10,"au"),(datetime(2026,7,1,12),10,"au"),(datetime(2026,4,5,2,30),10,"au"),(datetime(2026,10,4,3,0),10,"au"),(datetime(2026,3,29,1,0),0,"eu")):
    try: print(c,o,s,sun.to_utc(c,o,s))
    except ValueError as e: print(c,o,s,e)
L=geo.Local(52,5)
print("1 deg of lat at 52:",L.xy(53,5)," expected 111 267 m; lon 5.1:",L.xy(52,5.1),"expected 6868 m")
