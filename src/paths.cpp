// For each input: first impact + k deterministic secondary paths through the scene.
// Branches are directional probes, not observed drops. A body contact ends the path.
#define TRACE_LIBRARY
#include "trace.cpp"
#ifndef MAX_CONTACTS
#define MAX_CONTACTS 6
#endif
constexpr int countMax=MAX_CONTACTS;
struct Record {double tag,t; V pt;double angle;};
using Track=array<Record,countMax>;
double fract(double a){return a-floor(a);}
V unit(V v){return v*(1/sqrt(v.dot(v)));}
V hemisphere(V n,double u,double phase){
    V b=unit(n.cross(abs(n.z)>.95?V{1,0,0}:V{0,0,1})),c=n.cross(b);
    double phi=6.283185307179586*phase;
    return n*u+(b*cos(phi)+c*sin(phi))*sqrt(1-u*u);
}
bool terminal(int tag){return !tag||tag==5||(tag>=10&&tag<=15);}
Record collision(Ray r,Hit& h,V& velocity,double diameter){
    if(diameter>0){
        Probe pr=drop(r,diameter,.004,false);h=pr.h;velocity=pr.vel;
    }else{
        traverse(0,r,h);
        velocity=r.v-V{0,0,g*h.t};
    }
    if(!h.tag)return {};
    if(h.n.dot(velocity)>0)h.n=h.n*(-1);
    double vn=abs(h.n.dot(velocity));
    return {h.tag,h.t,h.pt,asin(min(1.,vn/max(1.e-10,sqrt(velocity.dot(velocity)))))*57.29577951308232};
}
int main(int argc,char**argv){
    if(argc!=7)return 1;
    int n=atoi(argv[1]),m=atoi(argv[2]),k=atoi(argv[3]),fast=atoi(argv[4]);
    double diam=atof(argv[5]),gain=atof(argv[6]);
    if(n<1||m<1||k<1||diam<0||gain<0||gain>.8)return 1;
    tris.reserve(n);
    for(int i=0;i<n;++i){
        V p[3];double t;
        if(fread(p,sizeof(V),3,stdin)!=3||fread(&t,8,1,stdin)!=1)return 2;
        tris.emplace_back(p[0],p[1],p[2],t);
    }
    build(0,n);
    static_assert(sizeof(Track)==48*countMax);
    for(int i=0;i<m;++i){
        Ray r;
        if(fread(&r,48,1,stdin)!=1)return 3;
        Hit first;V vel;
        Record start=collision(r,first,vel,0);
        for(int j=0;j<k;++j){
            Track track{};track[0]=start;
            Hit h=first; V v=vel;
            for(int b=1;b<countMax&&!terminal(int(h.tag));++b){
                double u=(j+.5)/k,phase=(j+.5)*.61803398875+fract(i*.754877666);
                if(b>1){
                    u=fract(.5+(j+1)*.7548776662+(i+1)*.317713+(b+1)*.481213);
                    phase=fract(.65+(j+1)*.56984029+(i+1)*.122311+(b+1)*.913715);
                }
                V t=v-h.n*h.n.dot(v);
                double f=b==1?(fast?.78:.50):gain,s=b==1?(fast?0:.18):.18;
                V eject=t*s+hemisphere(h.n,u,phase)*(sqrt(v.dot(v))*f);
                if(eject.dot(eject)<2500)break;
                Ray next{h.pt+h.n*.01,eject};
                h=Hit{};
                track[b]=collision(next,h,v,diam);
            }
            if(fwrite(&track,sizeof(track),1,stdout)!=1)return 4;
        }
    }
}
