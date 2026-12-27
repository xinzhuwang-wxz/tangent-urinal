// Analytic parabolic ray / triangle intersections, distances mm, time s.
// Binary stdin: N triangles x 10 doubles (xyz x 3, region), M rays x 6 doubles.
// stdout: M x 8 doubles: time (-1 miss), region, normal xyz, position xyz.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
struct V {
    double x,y,z;
    double operator[](int i)const{return i==0?x:i==1?y:z;}
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(double a)const{return {x*a,y*a,z*a};}
    double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
    V cross(V a)const{return {y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
};
constexpr double g=9810.;
struct Ray {V o,v;
    V at(double t)const{return o+v*t-V{0,0,0.5*g*t*t};}
};
struct Hit {double t=2,tag=0;V n{},pt{};};
struct Tri {
    V a,b,c,n,u,v,mid;
    double tag;
    Tri(V A,V B,V C,double id):a(A),b(B),c(C),mid((A+B+C)*(1./3)),tag(id){
        V e=B-A,f=C-A,h=e.cross(f);
        double d=h.dot(h);
        if(d<1.e-20)abort();
        n=h*(1./sqrt(d)); u=f.cross(h)*(1./d);v=h.cross(e)*(1./d);
    }
    void test(const Ray&r,Hit& h) const{
        // A t^2+B t+C=0. Try both roots, even on near-vertical walls.
        double A=-.5*g*n.z,B=n.dot(r.v),C=n.dot(r.o-a),disc=B*B-4*A*C;
        if(disc<0)return;
        auto tryroot=[&](double t){
            if(!(t>1.e-8&&t<h.t))return;
            V p=r.at(t),d=p-a;
            double x=d.dot(u),y=d.dot(v);
            if(x>=-1.e-8&&y>=-1.e-8&&x+y<=1+1.e-8) h={t,tag,n,p};
        };
        if(abs(A)<1.e-14){if(abs(B)>1.e-14)tryroot(-C/B);return;}
        double q=-.5*(B+copysign(sqrt(disc),B));
        tryroot(q/A); if(q!=0)tryroot(C/q);
    }
};
struct Node {
    int l=0,r=0,start,end;
    double lo[3]={1e6,1e6,1e6},hi[3]={-1e6,-1e6,-1e6};
    bool test(const Ray& ray,double limit) const{
        double t=0,b=limit;
        for(int i=0;i<2;++i){
            double o=ray.o[i],v=ray.v[i];
            if(abs(v)<1.e-12){if(o<lo[i]||o>hi[i])return false;continue;}
            double c=(lo[i]-o)/v,d=(hi[i]-o)/v;
            t=max(t,min(c,d));b=min(b,max(c,d));
            if(t>b)return false;
        }
        double m=clamp(ray.v.z/g,t,b);
        return ray.at(m).z>=lo[2]&&min(ray.at(t).z,ray.at(b).z)<=hi[2];
    }
};
vector<Node> tree;
vector<Tri> tris;
int build(int start,int end){
    int k=int(tree.size());tree.emplace_back();
    Node box;box.start=start;box.end=end;
    double cmin[3]={1.e6,1.e6,1.e6},cmax[3]={-1.e6,-1.e6,-1.e6};
    for(int i=start;i<end;++i)for(int j=0;j<3;++j){
        const Tri&t=tris[i];
        box.lo[j]=min(box.lo[j],min({t.a[j],t.b[j],t.c[j]})-1.e-6);
        box.hi[j]=max(box.hi[j],max({t.a[j],t.b[j],t.c[j]})+1.e-6);
        cmin[j]=min(cmin[j],t.mid[j]);cmax[j]=max(cmax[j],t.mid[j]);
    }
    if(end-start>6){
        int ax=0,m=(start+end)/2;
        for(int j=1;j<3;++j)if(cmax[j]-cmin[j]>cmax[ax]-cmin[ax])ax=j;
        nth_element(tris.begin()+start,tris.begin()+m,tris.begin()+end,
          [ax](const Tri&a,const Tri&b){return a.mid[ax]<b.mid[ax];});
        box.l=build(start,m);box.r=build(m,end);
    }
    tree[k]=box;return k;
}
void traverse(int i,const Ray&ray,Hit&h){
    const auto& b=tree[i];if(!b.test(ray,h.t))return;
    if(b.l){traverse(b.l,ray,h);traverse(b.r,ray,h);}
    else for(int j=b.start;j<b.end;++j)tris[j].test(ray,h);
}
// Optional diameter (mm) and timestep (s). Isolated sphere in quiescent air.
// This probe does not model the onset of breakup or between-drop shielding.
V acc(V v,double d){
    double u=sqrt(v.dot(v))/1000, re=max(1.e-9,1.2*u*d*.001/1.81e-5);
    double cd=re<1000?24/re*(1+.15*pow(re,.687)):.44;
    return V{0,0,-g}-v*(.75*1.2*cd*u/(1015*d*.001));
}
struct Probe { Hit h; V vel; double gate; };
Probe drop(Ray r,double d,double dt,bool detectDrain=true,double front=-11,double crest=450,double center=66){
    double gate=0;
    for(double elapsed=0;elapsed<2;elapsed+=dt){
        V mid=r.v+acc(r.v,d)*(.5*dt);
        V a=acc(mid,d);
        // Local parabola has the same endpoints as this constant-acceleration step.
        Ray segment{r.o,r.v+(a+V{0,0,g})*(.5*dt)};
        Hit h;h.t=dt+1.e-12;traverse(0,segment,h);
        if(segment.v.y<0&&r.o.y>=front){
            double t=(front-r.o.y)/segment.v.y;
            V pt=segment.at(t);
            if(t<h.t&&pt.z>=crest&&abs(pt.x)<226)gate=1;
        }
        if(h.tag!=0){
            V vel=r.v+a*h.t;h.t+=elapsed;
            return {h,vel,gate};
        }
        V next=segment.at(dt);
        if(detectDrain&&r.o.z>=310&&next.z<310){
            double t=dt*(r.o.z-310)/(r.o.z-next.z);
            V pt=segment.at(t);
            if(hypot(pt.x,pt.y-center)<25)
                return {{elapsed+t,5,{},pt},r.v+a*t,gate};
        }
        r={next,r.v+a*dt};
        if(r.o.z< -5&&r.v.z<0)break;
    }
    return {{-1,0,{},{}},{},gate};
}
#ifndef TRACE_LIBRARY
int main(int argc,char**argv){
    static_assert(sizeof(Ray)==48 && sizeof(Hit)==64);
    if(argc!=3&&argc!=5&&argc!=8)return 1;
    int n=atoi(argv[1]),m=atoi(argv[2]);
    if(n<1||m<0)return 1;
    tris.reserve(n);
    for(int i=0;i<n;++i){
        V p[3];double t;
        if(fread(p,sizeof(V),3,stdin)!=3||fread(&t,8,1,stdin)!=1)return 2;
        tris.emplace_back(p[0],p[1],p[2],t);
    }
    build(0,n);
    Ray r;
    for(int i=0;i<m;++i){
        if(fread(&r,48,1,stdin)!=1)return 3;
        if(argc==5||argc==8){
            static_assert(sizeof(Probe)==96);
            double d=atof(argv[3]),dt=atof(argv[4]);
            if(d<.1||dt<=0||dt>.02)return 5;
            auto result=argc==8 ? drop(r,d,dt,true,atof(argv[5]),atof(argv[6]),atof(argv[7])) : drop(r,d,dt);
            if(fwrite(&result,96,1,stdout)!=1)return 4;
            continue;
        }
        Hit h;traverse(0,r,h);
        if(!h.tag)h.t=-1;
        if(fwrite(&h,64,1,stdout)!=1)return 4;
    }
}
#endif
