import json, sys
from PIL import Image, ImageDraw, ImageFont
S="/tmp/claude-0/s/794540335775/scratchpad/line"
f=lambda n,b=False: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"%("-Bold" if b else ""),n)
W,H=1000,560
out=Image.new("RGB",(2*W+60,6*H+40),(246,246,244)); d=ImageDraw.Draw(out)
for n in range(12):
    q=json.load(open(f"{S}/{n:02d}.json")); x=20+(n%2)*(W+20); y=20+(n//2)*H
    a=Image.open(f"{S}/{n:02d}_front.jpg"); a=a.resize((W,420),Image.LANCZOS); out.paste(a,(x,y))
    b=Image.open(f"{S}/{n:02d}_side.jpg"); b=b.crop((b.width-1960,0,b.width,b.height)).resize((W,round(b.height*W/1960)),Image.LANCZOS); out.paste(b,(x,y+424))
    d.text((x,y+452),f"{n+1}  {q['name']}",font=f(25,True),fill=(20,20,20)); d.text((x,y+487),q["said"],font=f(17),fill=(70,70,70))
    d.text((x,y+511),f"{q['n']} vehicles",font=f(17),fill=(70,70,70))
out.save(S+"/lineup.jpg",quality=88); print(out.size)
