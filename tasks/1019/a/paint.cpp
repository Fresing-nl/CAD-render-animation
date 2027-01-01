// Orthographic depth buffer for the 1019a service sheet. Inputs in camera pixels.
#include <cmath>
#include <algorithm>
#include <array>
using namespace std;
struct Vec {
    float x,y,z;
    Vec operator-(Vec b)const{return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(float t)const{return {x*t,y*t,z*t};}
    Vec operator+(Vec b)const{return {x+b.x,y+b.y,z+b.z};}
    float dot(Vec b) const {return x*b.x+y*b.y+z*b.z;}
};
extern "C" void draw(int w,int h, unsigned char* pixels,float* depth, int n,
                     Vec* points, Vec* normals, int* faces, Vec* colours, int finish) {
    for(int k=0;k<n;k++){
        int i=faces[k*3],j=faces[k*3+1],l=faces[k*3+2];
        Vec a=points[i], b=points[j], c=points[l],u=b-a,v=c-a;
        float area=u.x*v.y-u.y*v.x;
        if(abs(area)<.00001f)continue;
        int left=max(0,int(ceil(min({a.x,b.x,c.x})))),right=min(w-1,int(max({a.x,b.x,c.x})));
        int top=max(0,int(ceil(min({a.y,b.y,c.y})))),bottom=min(h-1,int(max({a.y,b.y,c.y})));
        for(int y=top;y<=bottom;y++)for(int x=left;x<=right;x++){
            float s=((x-a.x)*v.y-(y-a.y)*v.x)/area,t=((y-a.y)*u.x-(x-a.x)*u.y)/area;
            if(s<0||t<0||s+t>1)continue;
            int id=y*w+x;
            float z=a.z+s*u.z+t*v.z;
            if(z<depth[id])continue;
            depth[id]=z;
            Vec N=normals[i]*(1-s-t)+normals[j]*s+normals[l]*t;
            N=N*((N.z<0?-1:1)/sqrtf(max(.00001f,N.dot(N))));
            float d=N.dot({-.48f,-.72f,.50f}), s1=N.dot({-.28f,-.42f,.862f});
            float light=.55f+.49f*max(0.f,d)+.20f*max(0.f,N.x);
            float spec=72*powf(max(0.f,s1),32)+32*powf(1-N.z,4);
            Vec rgb=colours[k]*light;
            int q=3*id;
            for(float value:{rgb.x,rgb.y,rgb.z})pixels[q++]=min(255.f,value+spec);
        }
    }
    if (!finish) return;
    // Short-range contact shadows. Screen-space sampling is for the review only.
    int offsets[32];
    for(int i=0;i<32;i++){
        float r=2+.039*i*i;
        offsets[i]=int(round(r*cos(2.4*i)))+w*int(round(r*sin(2.4*i)));
    }
    for(int y=42;y<h-42;y++)for(int x=42;x<w-42;x++){
        int id=y*w+x;
        if(depth[id]<-1e5)continue;
        float occlusion=0;
        for(int i=0;i<32;i++){
            float dz=depth[id+offsets[i]]-depth[id];
            if(dz>1+.02*i*i && dz<125)occlusion+=1-dz/125;
        }
        for(int q=id*3;q<id*3+3;q++)pixels[q]*=1-.022*occlusion;
    }
}
