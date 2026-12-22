import zlib,struct,numpy as np
def png(path,a):
    a=np.clip(a,0,255).astype(np.uint8)
    if a.ndim==2:a=np.repeat(a[...,None],3,2)
    h,w=a.shape[:2];raw=b''.join(b'\0'+a[i].tobytes() for i in range(h))
    c=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>2I5B',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress(raw))+c(b'IEND',b''))
def shade(s,dx,T=None,foam=None,gain=4.):
    """hill-shaded water, y up; foam white; things red"""
    gy,gx=np.gradient(s,dx); l=0.5-gain*(gx*.7+gy*.7)*.5
    c=np.stack([l*60+20,l*130+40,l*170+50],-1)
    if foam is not None:c=c*(1-foam[...,None])+245*foam[...,None]
    if T is not None:c[T>.02]=(200,60,40)
    return c[::-1]
