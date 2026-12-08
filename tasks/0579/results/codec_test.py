import bpy, glob, os, json
print("FFMPEG", bpy.app.ffmpeg.supported, bpy.app.ffmpeg.avcodec_version_string)
out={}
for f in sorted(glob.glob("/tmp/claude-0/s/573057916755/scratchpad/codec/*.*")):
    if f.endswith(".py"): continue
    try:
        im=bpy.data.images.load(f); im.source="MOVIE"
        sz=tuple(im.size); out[os.path.basename(f)]=dict(frames=im.frame_duration, size=sz, has=im.has_data)
        try:
            im.pack(); out[os.path.basename(f)]["pack"]="packed" if im.packed_file else "no"
        except Exception as e: out[os.path.basename(f)]["pack"]=str(e)[:80]
    except Exception as e:
        out[os.path.basename(f)]=str(e)[:80]
print("RESULT", json.dumps(out))
