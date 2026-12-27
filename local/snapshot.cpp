// Export particle positions from the APIC calculation at the first step
// reaching each requested nondimensional time. The integrator is unchanged.
#define main impact_program
#include "impact.cpp"
#undef main
#include <cstdint>
#include <string>
int main(int argc,char**argv){
    if(argc!=3)return 1;
    int deg=std::stoi(argv[1]);
    Test sim(60,deg,0.20,0.35,false);
    std::ofstream out(argv[2],std::ios::binary);
    if(!out)return 2;
    double time=0;
    int target=0;
    auto dump=[&](){
        std::vector<float> buf;
        for(const auto&a:sim.p){
            double x=(a.x-.5*sim.nx)/sim.n;
            double z=a.y/sim.n;
            if(x< -1.25||x>2.75||z>1.85)continue;
            buf.push_back(x);buf.push_back(z);buf.push_back(std::hypot(a.u,a.v));
        }
        int32_t count=buf.size()/3;
        double tu=time/sim.n;
        out.write((char*)&tu,8);out.write((char*)&count,4);
        out.write((char*)buf.data(),buf.size()*4);
        ++target;
    };
    dump();
    while(time<sim.duration*sim.n-1.e-11){
        sim.build();sim.project();double speed=sim.gather();
        double dt=std::min(sim.cfl/std::max(1.,speed),sim.duration*sim.n-time);
        sim.maxCFL=std::max(sim.maxCFL,speed*dt);
        sim.move(dt);time+=dt;
        if(time/sim.n+1.e-10>=target*.025)dump();
        ++sim.steps;
    }
    if(target!=61||!out||sim.pxDrift>1e-8||sim.maxDiv>1e-7)return 3;
    sim.output();
}
