// Small software preview for the two fixed-camera studies. The scene and animated
// instances are Blender's. Resolve depth and lighting on the actual triangles.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;

struct V {float x, y, z, r, g, b, alpha;};
static int w, h;
static vector<float> depth;
static vector<unsigned char> img;

extern "C" void start(int width, int height, unsigned char *plate, float *z){
    w=width; h=height;
    depth.assign(z,z+w*h);
    img.assign(plate,plate+w*h*3);
}

extern "C" void draw(int count, float *data, int faces, int *tri, float *m,
                     float *cam, float lens, int kind) {
    vector<V> verts(count);
    for(int i=0;i<count;i++){
        auto &v=verts[i];
        float *a=data+10*i;
        auto at=[&](int row,int pos) {
            float *p=m+row*4;
            return p[0]*a[pos]+p[1]*a[pos+1]+p[2]*a[pos+2]+(pos?0:p[3]);
        };
        float x=at(0,0), y=at(1,0), z=at(2,0);
        if(kind==2){ // contact shadow
            x-=z*.4f; y+=z*.6f; z=.0002f;
        }
        auto view=[&](int row) {
            float *p=cam+row*4;
            return p[0]*x+p[1]*y+p[2]*z+p[3];
        };
        v.z=-view(2);
        v.x=w*.5f+lens*view(0)/v.z;
        v.y=h*.5f-lens*view(1)/v.z;
        float nx=at(0,3), ny=at(1,3), nz=at(2,3);
        float inv=1/sqrtf(1e-8f+nx*nx+ny*ny+nz*nz);
        nx*=inv; ny*=inv; nz*=inv;
        float sun=max(0.f,.31f*nx-.43f*ny+.84f*nz);
        float spec=max(0.f,.16f*nx-.79f*ny+.59f*nz);
        float light=.29f+.64f*sun+.16f*nz;
        float flash=kind==0 ? 1.14f*powf(spec,14) : .025f;
        if(kind==1)light=.64f+.37f*abs(nz);
        float fog=expf(-.137f*max(0.f,v.z-1.6f));
        auto channel=[&](float base, float tint, float water){
            float c=min(1.f,sqrtf(max(0.f,base*light+flash))*tint);
            return water+fog*(255*c-water);
        };
        v.r=channel(a[6],.79f,13);
        v.g=channel(a[7],.97f,79);
        v.b=channel(a[8],.99f,84);
        v.alpha=a[9];
    }
    for(int j=0;j<faces*3;j+=3){
        V a=verts[tri[j]], b=verts[tri[j+1]], c=verts[tri[j+2]];
        int x0=max(0,int(ceilf(min({a.x,b.x,c.x}))));
        int x1=min(w-1,int(floorf(max({a.x,b.x,c.x}))));
        int y0=max(0,int(ceilf(min({a.y,b.y,c.y}))));
        int y1=min(h-1,int(floorf(max({a.y,b.y,c.y}))));
        if(a.z<=0 || b.z<=0 || c.z<=0 || x0>x1 || y0>y1)continue;
        float bx=b.x-a.x,by=b.y-a.y,cx=c.x-a.x,cy=c.y-a.y;
        float det=bx*cy-cx*by;
        if(abs(det)<1e-7f)continue;
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
            float s=((x-a.x)*cy-(y-a.y)*cx)/det;
            float t=((y-a.y)*bx-(x-a.x)*by)/det;
            float r=1-s-t;
            if(min({r,s,t})<0)continue;
            int k=y*w+x;
            float z=a.z*r+b.z*s+c.z*t;
            if(z>=depth[k])continue;
            auto p=&img[k*3];
            if(kind==2){
                float shadow=.16f*expf(-m[11]*34.f);
                for(int l=0;l<3;l++)p[l]*=1.f-shadow;
                depth[k]=z-.0001f;
                continue;
            }
            if(kind!=3)depth[k]=z;
            float al=a.alpha;
            p[0]=p[0]*(1-al)+al*(a.r*r+b.r*s+c.r*t);
            p[1]=p[1]*(1-al)+al*(a.g*r+b.g*s+c.g*t);
            p[2]=p[2]*(1-al)+al*(a.b*r+b.b*s+c.b*t);
        }
    }
}

extern "C" void resolve(unsigned char *out){
    for(int y=0;y<h;y+=2)for(int x=0;x<w;x+=2)for(int c=0;c<3;c++){
        int i=(y*w+x)*3+c;
        *out++=(img[i]+img[i+3]+img[i+w*3]+img[i+w*3+3]+2)/4;
    }
}
