// CPU preview for the two motion studies. Project real triangles and their shadows.
// Fixed camera looking down +Y, 2x supersampling. Colours in linear light.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct Vec {
    float x,y,z;
    Vec operator*(float f) const {return {x*f,y*f,z*f};}
    Vec operator+(Vec v) const {return {x+v.x,y+v.y,z+v.z};}
    Vec operator-(Vec v) const {return {x-v.x,y-v.y,z-v.z};}
};
struct Vertex { Vec p,c; };
struct Pixel {float depth; Vec col;};
constexpr int W=1600,H=900;
Pixel bg[W*H], out[W*H];
bool shadow[W*H];
float eye,lens,eyeY,slope,mid;
Vec project(Vec p) {
    float k=lens/(p.y-eyeY);
    return {W*.5f+p.x*k,mid-(p.z-eye)*k,k};
}
float ground(float y){return slope*y;}
unsigned seed=193;
float random01(){ seed=seed*1664525u+1013904223u; return (seed>>8)/16777216.f; }
float sq(float x){return x*x;}
float hashxy(int i,int j){
    unsigned h=i*398117u+j*8298471u;
    h=(h^(h>>13))*290401421u;
    return (h>>8)/16777216.f;
}
float noise(float x,float y){
    int i=floor(x),j=floor(y);
    float u=x-i,v=y-j; u=u*u*(3-2*u);v=v*v*(3-2*v);
    return (1-v)*((1-u)*hashxy(i,j)+u*hashxy(i+1,j))+v*((1-u)*hashxy(i,j+1)+u*hashxy(i+1,j+1));
}
void triangle(Vertex a,Vertex b,Vertex c,bool shade){
    Vec u=b.p-a.p,v=c.p-a.p;
    float det=u.x*v.y-v.x*u.y;
    if(abs(det)<.01f)return;
    int x0=max(0,int(min({a.p.x,b.p.x,c.p.x}))),x1=min(W-1,int(max({a.p.x,b.p.x,c.p.x})));
    int j0=max(0,int(min({a.p.y,b.p.y,c.p.y}))),j1=min(H-1,int(max({a.p.y,b.p.y,c.p.y})));
    for(int j=j0;j<=j1;j++)for(int x=x0;x<=x1;x++){
        float dx=x-a.p.x,dy=j-a.p.y;
        float f=(dx*v.y-dy*v.x)/det,g=(dy*u.x-dx*u.y)/det;
        if(f<0||g<0||f+g>1)continue;
        int n=j*W+x;
        float z=a.p.z+f*u.z+g*v.z;
        if(shade){if(z>bg[n].depth-.2f)shadow[n]=true;}
        else if(z>out[n].depth)out[n]={z,a.c*(1-f-g)+b.c*f+c.c*g};
    }
}
extern "C" void draw(Vertex *v,int n,int* tri,int count,int cast){
    vector<Vertex> t(n);
    for(int s=0;s<=cast;s++){
        for(int i=0;i<n;i++){
            Vec p=v[i].p;
            if(s){
                float h=(p.z-ground(p.y))/(1+.47f*slope);
                p=p+Vec{.64f,.47f,-1}*h;
            }
            t[i]={project(p),v[i].c};
        }
        for(int i=0;i<3*count;i+=3)triangle(t[tri[i]],t[tri[i+1]],t[tri[i+2]],s);
    }
}
extern "C" void start(float e,float f,float y,float a,float m){
    eye=e;lens=f;eyeY=y;slope=a;mid=m;
    for(int j=0;j<H;j++)for(int i=0;i<W;i++){
        float k=(j-mid+lens*slope)/(eye-slope*eyeY);
        float yy=k>0?eyeY+lens/k:10000, x=(i-W*.5f)/max(.1f,k);
        float cloud=noise(i*.002f,j*.006f)+.36f*noise(i*.006f,j*.014f)+.09f*noise(i*.015f,j*.03f);
        float sky=clamp(cloud*.98f-.25f+j*.001f,0.f,1.f);
        Vec c=Vec{.27,.48,.74}*(1-sky)+Vec{.94,.885,.766}*sky;
        if(yy<(slope ? 8 : 160)){
            float light=.6f+.44f*noise(x*.37f,yy*.4f)+.23f*noise(x*5,yy*6)+.19f*random01();
            c=Vec{.206,.287,.056}*light+Vec{.081,.061,.008}*noise(x*1.6f,yy*.28f);
            if(!slope && yy<3.1 && yy>-3.1){
                c=Vec{.15,.152,.154}*(.72f+.27f*random01()+.06f*noise(x*.8f,yy*.8f));
                if(abs(abs(yy)-2.89)<.057 || (abs(yy)<.053 && fmod(x+200.,5.)<2.1))c={.73,.69,.56};
            }
            float haze=min(.7f,max(0.f,(yy-12)*.005f));
            c=c*(1-haze)+Vec{.73,.77,.71}*haze;
        }else k=0;
        out[j*W+i]={k,c};
    }
    // Long grass in the foreground, drawn back to front and kept in the depth buffer.
    for(float y=slope?8:19;y>eyeY+1;y-=.044f){
        if(!slope && abs(y)<3.15f)continue;
        float k=lens/(y-eyeY);
        for(int i=0;i<W;i+=2){
            float x=(i-W*.5f)/k;
            int base=project({x,y,ground(y)}).y;
            if(base>=H+60||base<0)break;
            float h=(.014f+sq(random01())*.087f)*k;
            Vec c=Vec{.278,.347,.071}*(.25f+random01()*.87f+.22f*noise(x,y));
            float bend=random01()*.6f-.18f;
            for(int j=0;j<h;j++){
                int xx=i+int(j*bend), yy=base-j;
                if(xx>=0&&xx<W&&yy>=0&&yy<H)out[yy*W+xx]={k,c*(.78f+.37f*j/h)};
            }
        }
    }
}
extern "C" void freeze(){copy(out,out+W*H,bg);}
extern "C" void reset(){copy(bg,bg+W*H,out);fill(shadow,shadow+W*H,false);}
extern "C" void finish(unsigned char* rgb){
    static unsigned char gamma[4096];
    for(int i=0;i<4096;i++)gamma[i]=255*pow(i/4095.,.46);
    for(int j=0;j<H;j+=2)for(int i=0;i<W;i+=2){
        Vec c={};
        for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){
            int n=(j+dy)*W+i+dx;
            c=c+out[n].col*((shadow[n]&&out[n].depth==bg[n].depth)?.079f:.25f);
        }
        for(float channel:{c.x,c.y,c.z})*rgb++=gamma[clamp(int(4095*channel),0,4095)];
    }
}
