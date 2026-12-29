"""The shortest repeat of f1's #42: doors open, table forward, doors shut again. And back again: when does the table start back?"""
from common import *
from fresing_render.blender import lead_motions as LM
from fresing_render.blender.tour_sets import film_shots as F
sc=fresh("test_mill_cabinet.step"); F.set_up(sc); s=sc.fresing; a=s.animations[0]; s.animations_index=0
D,T_=s.lead_motions["Doors open"],s.lead_motions["Table forward"]
def show(): 
    for b in a.blocks: print(f"   {b.start:4.1f} - {animation.block_end(b):4.1f} s  {animation.block_label(b)}")
def film(rows):
    animation.clear_keys(sc); a.blocks.clear()
    for lm,p,q,t in rows: LM.add_step(sc,a,lm,p,q,start=t,seconds=2.0)
film([(D,0,100,0),(T_,0,100,2),(D,100,0,4)]); print("doors open, table forward, doors shut:",bpy.ops.fresing.lead_and_back()); show()
r=animation.bake(sc,a); print("   Build says:",r["warnings"])
film([(D,0,40,0),(T_,0,100,2),(D,40,100,4),(D,100,40,6)]); print("doors 40 %, table, doors 100 %, doors 40 %:",bpy.ops.fresing.lead_and_back()); show()
r=animation.bake(sc,a); print("   Build says:",r["warnings"][:2])
j=joints.find(sc,"Door left"); q=[]
for f in (1,r["frames"]): sc.frame_set(f); q.append(joints.get_value(j)*1000)
print("   Door left at the first and last frame: %.0f and %.0f mm"%tuple(q))
