#pragma once
// A three-coordinate constant-volume cap on a dry plane, plus an optional
// area-preserving ellipsoidal stretch for a test of the footprint constraint.
// Length unit D/2, velocity unit U. No external libraries or fitted splash law.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <initializer_list>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

constexpr double pi = 3.14159265358979323846;
constexpr double rad = pi/180;
constexpr int H=0, S=1, X=2, VH=3, VS=4, VX=5, BULK=6, WALL=7, LINE=8, ELL=9, VELL=10;
constexpr int DIM=11;
using State = std::array<double,DIM>;

double sq(double x) { return x*x; }
double cube(double x) { return x*x*x; }

struct Node { double x, w; };

// Gauss-Legendre abscissas and weights on [0,1].
std::vector<Node> gauss(int n) {
    std::vector<Node> points;
    for (int k=0; k<n; ++k) {
        double x=std::cos(pi*(k+0.75)/(n+0.5)), dp=0;
        for (int j=0; j<24; ++j) {
            double p=1, prev=0;
            for (int i=1; i<=n; ++i) {
                double next=((2*i-1)*x*p-(i-1)*prev)/i;
                prev=p;
                p=next;
            }
            dp=n*(prev-x*p)/(1-x*x);
            double inc=p/dp;
            if (std::abs(inc)<3e-16) break;
            x-=inc;
        }
        points.push_back({(1+x)/2,1/((1-x*x)*dp*dp)});
    }
    return points;
}

// r is the radius of curvature. a is the contact radius. c is COM height/h.
// Volume pi*h*(h*h+3*a*a)/6 = 4*pi/3 identically, before and after shear.
struct Shape {
    double h, r, dr, a2, a, da, c, dc, z, dz, var, dv, ddv;
    explicit Shape(double height) : h(height) {
        if (!(h>0 && h<2)) throw std::domain_error("outside the attached-cap family");
        r=(h+4/sq(h))/3;
        dr=(1-8/cube(h))/3;
        a2=h*(2*r-h);
        a=std::sqrt(a2);
        da=-r/a;
        c=1.0/3+cube(h)/48;
        dc=sq(h)/16;
        z=h*c;
        dz=c+h*dc;
        var=1.0/18+cube(h)/360-sq(cube(h))/2304;
        dv=sq(h)/120-sq(h)*cube(h)/384;
        ddv=h/60-5*sq(sq(h))/384;
    }
};

double height_from_a(double a) {
    double lo=0, hi=2;
    for (int i=0; i<65; ++i) {
        double h=(lo+hi)/2;
        if (cube(h)+3*sq(a)*h < 8) lo=h;
        else hi=h;
    }
    return (lo+hi)/2;
}

struct Integral {
    double m=0, dm=0, p=0, dp=0, wz=0;
    double b00=0, b01=0, b11=0;
    double volume=0, dz=0, meanP=0, etaP=0;
    double j0=0, j1=0, j2=0, dj0=0, dj1=0, dj2=0, shearB=0;
};

struct Area {
    double value=0, dh=0, ds=0, de=0;
};

struct Quad {
    std::vector<Node> layers, lat, az;
    explicit Quad(int n) {
        for (auto v: gauss(n)) {
            // Cluster near the small initial contact patch, and at both poles.
            layers.push_back({1-sq(sq(v.x)),4*cube(v.x)*v.w});
            lat.push_back({0.5*(1-std::cos(pi*v.x)),0.5*pi*std::sin(pi*v.x)*v.w});
            az.push_back({std::cos(0.5*pi*v.x),0.5*v.w});
        }
    }

    Integral interior(const Shape &f) const {
        Integral out;
        double h=f.h, q=2*f.r/h, dq=-8/sq(sq(h));
        for (auto node: layers) {
            double t=node.x, l=q-t, r2=sq(h)*t*l;
            double dr2=r2*(2/h+dq/l);
            double w=0.75*h*r2*node.w;
            double dw=w*(3/h+dq/l);
            // W=dz/dh at fixed volume above a layer. b=-0.5*dW/dz.
            double W=q*(1-t)/l, dW=-t*(1-t)*dq/sq(l);
            double b=q*(1-q)/(2*h*sq(l));
            double db=(dq*(1-2*q)-q*(1-q)*(1/h+2*dq/l))/(2*h*sq(l));
            double bz=-2*b/(h*l);
            // P=d(z/h-c)/dh along a material trajectory.
            double P=t*(1-t)/(h*l)-f.dc;
            double dP=-(P+f.dc)*(1/h+dq/l)-h/8;
            double m=sq(W)+0.5*sq(b)*r2;
            double dm=2*W*dW+b*db*r2+0.5*sq(b)*dr2;
            out.m+=w*m;
            out.dm+=dw*m+w*dm;
            out.p+=w*sq(P);
            out.dp+=dw*sq(P)+2*w*P*dP;
            out.wz+=w*sq(W);
            // Volume integral of 2 D:D, with D the symmetric velocity gradient.
            double g=-3*b/h-1/sq(h);
            out.b00+=w*(12*sq(b)+0.5*sq(bz)*r2);
            out.b01+=w*g/h;
            out.b11+=w*sq(g);
            out.volume+=w;
            out.dz+=w*W;
            out.meanP+=w*P;
            out.etaP+=w*(1-t-f.c)*P;
            double radial=0.5*w*r2, radialH=0.5*(dw*r2+w*dr2);
            out.j0+=radial;
            out.j1+=radial*b;
            out.j2+=radial*sq(b);
            out.dj0+=radialH;
            out.dj1+=radialH*b+radial*db;
            out.dj2+=radialH*sq(b)+2*radial*b*db;
            out.shearB+=radial*sq(bz);
        }
        return out;
    }

    // Free-surface area / (4*pi/3) and its derivatives. For the simple shear
    // x -> x + s*(z/h-c), area is multiplied by the norm of F^(-T) n.
    Area surface(const Shape &f, double s, double ell=0) const {
        double scale=1.5*f.r*f.h, scaleH=1.5*(f.r+f.h*f.dr);
        if (s==0 && ell==0) return {scale, scaleH, 0, 0};
        double l=f.h/f.r, dl=(f.r-f.h*f.dr)/sq(f.r), k=s/f.h;
        double ex=std::exp(-ell), ey=1/ex;
        Area avg;
        for (auto v: lat) {
            double nz=1-l*v.x, dnz=-dl*v.x;
            double nh=std::sqrt(l*v.x*(2-l*v.x)), dnh=-nz*dnz/nh;
            for (auto a: az) {
                double weight=a.w*v.w;
                double xx=sq(ex*a.x), yy=sq(ey)*(1-sq(a.x));
                double hor=ell==0 ? 1 : xx+yy;
                for (double c: {a.x,-a.x}) {
                    double ce=c*ex;
                    double z=nz-k*nh*ce;
                    double root=std::sqrt(sq(nh)*hor+sq(z));
                    double zh=dnz+k*(nh/f.h-dnh)*ce;
                    avg.value+=weight*root;
                    avg.dh+=weight*(nh*dnh*hor+z*zh)/root;
                    avg.ds-=weight*z*nh*ce/(f.h*root);
                    avg.de+=weight*(sq(nh)*(yy-xx)+z*k*nh*ce)/root;
                }
            }
        }
        return {scale*avg.value,scaleH*avg.value+scale*avg.dh,scale*avg.ds,scale*avg.de};
    }

    // Integrate the squared normal speed along an elliptical contact line.
    // The four components multiply base^2, aDot^2, 2*aDot*a*ellDot, (a*ellDot)^2.
    std::array<double,4> contact(double ell) const {
        if (ell==0) return {0.5,1,0,0.5};
        double ex=std::exp(-2*ell), ey=1/ex;
        std::array<double,4> sums{};
        for (auto node:az) {
            double c2=sq(node.x), diff=2*c2-1;
            double weight=2*node.w/std::sqrt(ex*c2+ey*(1-c2));
            sums[0]+=weight*ex*c2;
            sums[1]+=weight;
            sums[2]+=weight*diff;
            sums[3]+=weight*sq(diff);
        }
        return sums;
    }
};

struct Input {
    // CLI dimensions: mm, m/s, degrees, degrees, kg/m^3, mPa s, mN/m,
    // wall tilt from horizontal, m/s^2, drag multiplier, line friction/mu,
    // patch radius / (D/2), quadrature order, tolerance, ms, initialization.
    double mm, u, alpha, theta, rho, mus, sigma, tilt, g, drag, zeta, seed;
    int n;
    double tol, ms;
    std::string init, closure;
};

struct Physics {
    double L,T,nu,delta,cap,visc,wall,line,gn,gt,young,heq,h0,end;
    explicit Physics(const Input &p) {
        L=p.mm*0.0005;
        T=L/p.u;
        nu=0.001*p.mus/p.rho;
        delta=std::sqrt(pi*nu*2*T);
        cap=0.001*p.sigma/(p.rho*L*sq(p.u));
        visc=nu/(L*p.u);
        wall=nu>0 ? p.drag*nu/(p.u*delta) : 0;
        line=p.zeta*visc;
        gn=p.g*std::cos(p.tilt*rad)*L/sq(p.u);
        gt=p.g*std::sin(p.tilt*rad)*L/sq(p.u);
        young=std::cos(p.theta*rad);
        heq=std::cbrt(4*(1-young)/(2+young));
        h0=height_from_a(p.seed);
        end=p.ms*0.001/T;
    }
};

struct Eval {
    State rate{};
    double energy=0, kinetic=0, kup=0, potential=0;
};

struct Model {
    Input in;
    Physics phy;
    Quad quad;
    explicit Model(const Input &p):in(p),phy(p),quad(p.n) {}

    State initial() const {
        State y{};
        if (in.init=="impact") {
            Shape f(phy.h0);
            y[H]=f.h;
            // Orthogonal projection of uniform incoming velocity onto allowed modes.
            y[VH]=-std::sin(in.alpha*rad)*f.dz/quad.interior(f).m;
            y[VX]=in.alpha==90 ? 0 : std::cos(in.alpha*rad);
        } else if (in.init=="equilibrium") {
            y[H]=phy.heq;
        } else if (in.init=="perturb") {
            y[H]=0.85*phy.heq;
            y[S]=0.12;
            if (in.closure=="ellipse") y[ELL]=0.1;
        } else {
            throw std::runtime_error("unknown initial condition");
        }
        return y;
    }

    Eval operator()(const State &y) const {
        double h=y[H], s=y[S], x=y[X], dh=y[VH], ds=y[VS], dx=y[VX];
        bool ellipse=in.closure=="ellipse";
        double l=y[ELL], dl=y[VELL];
        if (std::abs(l)>8) throw std::domain_error("excessive footprint stretch");
        double ch=std::cosh(2*l), sh=std::sinh(2*l);
        Shape f(h);
        auto I=quad.interior(f);
        auto area=quad.surface(f,s,l);
        double A=I.m+sq(s)*I.p+(ch-1)*I.j2, B=0.5*s*f.dv, C=f.var;
        double E=sh*I.j1, L=ch*I.j0;
        double det=A*C-B*B;
        if (!(det>0 && A-sq(B)/C-sq(E)/L>0)) throw std::runtime_error("invalid kinetic metric");
        double Ah=I.dm+sq(s)*I.dp+(ch-1)*I.dj2, As=2*s*I.p, Bh=0.5*s*f.ddv;
        double gh=0.5*Ah*sq(dh)+As*dh*ds + 2*I.j2*sh*dh*dl + I.j1*ch*sq(dl);
        double gs=(Bh-0.5*As)*sq(dh)+f.dv*dh*ds;
        double gl=(I.dj1-I.j2)*sh*sq(dh)+2*I.j1*ch*dh*dl+I.j0*sh*sq(dl);

        double potential=phy.cap*(area.value-0.75*f.a2*phy.young)+phy.gn*f.z-phy.gt*x;
        double potH=phy.cap*(area.dh+1.5*f.r*phy.young)+phy.gn*f.dz;
        double potS=phy.cap*area.ds;

        double dsEff=ds-s*dl;
        double viscH=phy.visc*((I.b00+sq(s)*I.b11+(ch-1)*I.shearB)*dh+s*I.b01*dsEff);
        double viscS=phy.visc*(s*I.b01*dh+dsEff/sq(h));
        double viscL=4*phy.visc*dl-s*viscS;
        double base=dx-f.c*ds-s*f.dc*dh;
        double spread=f.da*dh;
        // Two approximations to unresolved basal friction. A fully developed
        // shear-free film of mean depth hbar = 4/(3*a^2) has drag 3 mu/hbar.
        double layer=phy.delta/phy.L;
        double corr=in.closure=="film" ? std::max(1.0,2.25*f.a2*layer) : 1;
        double cw=0.75*phy.wall*corr*f.a2, cl=1.5*phy.line*f.a;
        auto z=quad.contact(l);
        double stretch=f.a*dl;
        double drag=(cw+z[0]*cl)*base;
        double radial=(0.5*cw*ch+cl*z[1])*spread+(0.5*cw*sh+cl*z[2])*stretch;
        double radialL=(0.5*cw*ch+cl*z[3])*stretch+(0.5*cw*sh+cl*z[2])*spread;
        double fh=-gh-potH-viscH+s*f.dc*drag-f.da*radial;
        double fs=-gs-potS-viscS+f.c*drag;
        double fl=-gl-phy.cap*area.de-viscL-f.a*radialL;

        Eval e;
        e.rate[H]=dh;
        e.rate[S]=ds;
        e.rate[X]=dx;
        e.rate[VH]=in.closure=="axis" ? fh/A : (C*fh-B*fs)/det;
        e.rate[VS]=in.closure=="axis" ? 0 : (A*fs-B*fh)/det;
        if (ellipse) {
            e.rate[ELL]=dl;
            e.rate[VH]=(fh-B*fs/C-E*fl/L)/(A-sq(B)/C-sq(E)/L);
            e.rate[VS]=(fs-B*e.rate[VH])/C;
            e.rate[VELL]=(fl-E*e.rate[VH])/L;
        }
        e.rate[VX]=phy.gt-drag;
        e.rate[BULK]=viscH*dh+viscS*ds+viscL*dl;
        e.rate[WALL]=cw*(sq(base)+0.5*ch*(sq(spread)+sq(stretch))+sh*spread*stretch);
        e.rate[LINE]=cl*(z[1]*sq(spread)+z[0]*sq(base)+2*z[2]*stretch*spread+z[3]*sq(stretch));
        e.kinetic=0.5*(sq(dx)+A*sq(dh)+2*B*dh*ds+C*sq(ds)+2*E*dh*dl+L*sq(dl));
        e.kup=dh>0 ? I.wz*sq(dh) : 0;
        e.potential=potential;
        e.energy=e.kinetic+potential;
        if (!std::isfinite(e.energy) || std::min({e.rate[BULK],e.rate[WALL],e.rate[LINE]})<-1e-12)
            throw std::runtime_error("invalid energy or negative dissipation");
        return e;
    }
};

struct Step { State y; double err; };

// Dormand-Prince 5(4), with errors scaled in the dimensionless variables.
Step advance(const Model &m, const State &y, double dt, const State &k1) {
    using Term=std::pair<double,const State*>;
    auto combination=[&](std::initializer_list<Term> terms) {
        State state=y;
        for (auto &term: terms)
            for (int i=0; i<DIM; ++i)
                state[i]+=dt*term.first*(*term.second)[i];
        return state;
    };
    auto k2=m(combination({{1./5,&k1}})).rate;
    auto k3=m(combination({{3./40,&k1},{9./40,&k2}})).rate;
    auto k4=m(combination({{44./45,&k1},{-56./15,&k2},{32./9,&k3}})).rate;
    auto k5=m(combination({{19372./6561,&k1},{-25360./2187,&k2},{64448./6561,&k3},
                            {-212./729,&k4}})).rate;
    auto k6=m(combination({{9017./3168,&k1},{-355./33,&k2},{46732./5247,&k3},
                            {49./176,&k4},{-5103./18656,&k5}})).rate;
    State high=combination({{35./384,&k1},{500./1113,&k3},{125./192,&k4},
                            {-2187./6784,&k5},{11./84,&k6}});
    auto k7=m(high).rate;
    State low=combination({{5179./57600,&k1},{7571./16695,&k3},{393./640,&k4},
                           {-92097./339200,&k5},{187./2100,&k6},{1./40,&k7}});
    double err=0;
    for (int i=0; i<DIM; ++i)
        err=std::max(err,std::abs(high[i]-low[i])/(1+std::max(std::abs(y[i]),std::abs(high[i]))));
    return {high,err};
}

struct Metrics {
    double beta=0, minZ=1e9, rise=0, vs=0, kup=0, early=0, shear=0;
    double tSpread=0, tVs=0, hMin=2, maxBalance=0, maxVolumeError=0, maxKinematicError=0;
    double endTime=0, balance=0, initialProjection=0, initEnergy=0, minRadius=1e30;
    double peakShapeChange=0, maxLean=0, maxBaselineDrift=0;
    double earlySpread=0, firstRecoil=0, k60=0;
    double maxX=0, maxY=0, axisRatio=1, x_y_at_spread=1, x_y_at_vpeak=1;
    bool rising=false, firstEnded=false;
    bool limit=false;
    int accepted=0, rejected=0;
    State last{};

    void record(const Model &m, const State &y, const Eval &e, double t, std::ostream *stream) {
        Shape f(y[H]);
        double ms=t*m.phy.T*1000, zmm=f.z*m.phy.L*1000, vn=f.dz*y[VH]*m.in.u;
        if (f.a>beta) { beta=f.a; tSpread=ms; x_y_at_spread=std::exp(2*y[ELL]); }
        minZ=std::min(minZ,zmm);
        minRadius=std::min(minRadius,f.a);
        hMin=std::min(hMin,f.h);
        rise=std::max(rise,zmm-minZ);
        if (vn>vs) { vs=vn; tVs=ms; x_y_at_vpeak=std::exp(2*y[ELL]); }
        kup=std::max(kup,e.kup);
        if (t<=3+1e-11) {
            early=std::max(early,e.kup);
            earlySpread=std::max(earlySpread,f.a);
        }
        if (ms<=60+1e-10) k60=std::max(k60,e.kup);
        if (y[VH]>1e-9) rising=true;
        if (rising && y[VH]<-1e-9) firstEnded=true;
        if (!firstEnded) firstRecoil=std::max(firstRecoil,e.kup);
        shear=std::max(shear,std::abs(y[S]/y[H]));
        maxX=std::max(maxX,f.a*std::exp(y[ELL]));
        maxY=std::max(maxY,f.a*std::exp(-y[ELL]));
        axisRatio=std::max(axisRatio,std::exp(2*std::abs(y[ELL])));
        maxLean=std::max(maxLean,std::abs(y[S])/f.a);
        maxBaselineDrift=std::max(maxBaselineDrift,std::abs(y[X]-y[S]*f.c));
        auto integral=m.quad.interior(f);
        maxVolumeError=std::max({maxVolumeError,std::abs(integral.volume-1),
                                 std::abs(f.h*(sq(f.h)+3*f.a2)/8-1)});
        maxKinematicError=std::max({maxKinematicError,std::abs(integral.dz-f.dz),
                                   std::abs(integral.meanP),std::abs(integral.etaP-0.5*f.dv)});
        balance=2*(e.energy+y[BULK]+y[WALL]+y[LINE]-initEnergy);
        maxBalance=std::max(maxBalance,std::abs(balance));
        peakShapeChange=std::max(peakShapeChange,std::abs(f.h-m.phy.heq));
        last=y;
        endTime=ms;
        if (stream) {
            *stream << ms << ',' << f.a << ',' << f.h << ',' << y[S] << ',' << y[X]
                    << ',' << zmm << ',' << vn << ',' << e.kup << ',' << 2*e.kinetic
                    << ',' << 2*e.potential << ',' << 2*y[BULK] << ',' << 2*y[WALL]
                    << ',' << 2*y[LINE] << ',' << balance << ',' << y[ELL] << '\n';
        }
    }
};

Metrics simulate(const Model &m, std::ostream *trace) {
    if (trace)
        *trace << std::setprecision(12)
               << "ms,spread_D,h_R,s_R,x_R,z_mm,vn_m_s,K_up,kin,potential,bulk,wall,line,residual,ell\n";
    State y=m.initial();
    auto e=m(y);
    Metrics stats;
    stats.initEnergy=e.energy;
    stats.initialProjection=2*e.kinetic;
    stats.record(m,y,e,0,trace);
    double t=0;
    double dtMax=std::clamp(0.2*std::pow(m.in.tol/1e-7,0.2),0.015,0.4);
    double dt=std::min(dtMax,0.002);
    while (t<m.phy.end-1e-11) {
        dt=std::min({dt,dtMax,m.phy.end-t});
        if (t<3-1e-11) dt=std::min(dt,3-t);
        if (t<0.060/m.phy.T-1e-11) dt=std::min(dt,0.060/m.phy.T-t);
        if (!(dt>1e-14) || stats.accepted+stats.rejected>200000)
            throw std::runtime_error("integrator stalled");
        Step step;
        try {
            step=advance(m,y,dt,e.rate);
        } catch (const std::domain_error &) {
            dt*=0.25;
            ++stats.rejected;
            continue;
        }
        double factor=std::clamp(0.9*std::pow(m.in.tol/std::max(step.err,1e-24),0.2),0.2,4.0);
        if (step.err>m.in.tol) {
            ++stats.rejected;
            dt*=factor;
            continue;
        }
        // Return to the initial small contact radius ends validity, not a
        // declaration of lift-off. No bouncing, pinning or breakup switch.
        if (m.in.init=="impact" && step.y[H]>=m.phy.h0 && step.y[VH]>0) {
            double lo=0, hi=dt;
            for (int j=0; j<40; ++j) {
                double mid=(lo+hi)/2;
                if (advance(m,y,mid,e.rate).y[H] < m.phy.h0) lo=mid;
                else hi=mid;
            }
            dt=(lo+hi)/2;
            step=advance(m,y,dt,e.rate);
            stats.limit=true;
        }
        ++stats.accepted;
        // Subsample the cubic Hermite trajectory for peak shape and speed;
        // no extra dynamics or changes to the accepted solution.
        auto next=m(step.y);
        for (int k=1; k<5; ++k) {
            double u=k/5., h=0, dh=0;
            h=(1-3*sq(u)+2*cube(u))*y[H]+(3*sq(u)-2*cube(u))*step.y[H]
               +dt*(u*sq(1-u)*y[VH]+sq(u)*(u-1)*step.y[VH]);
            dh=6*u*(1-u)*(step.y[H]-y[H])/dt
               +(1-u)*(1-3*u)*y[VH]+u*(3*u-2)*step.y[VH];
            if (h<stats.hMin || dh>0 || m.in.closure=="ellipse") {
                Shape f(h);
                double vn=f.dz*dh*m.in.u;
                double zmm=f.z*m.phy.L*1000;
                double ms=(t+dt*u)*m.phy.T*1000;
                double ell=(1-3*sq(u)+2*cube(u))*y[ELL]+(3*sq(u)-2*cube(u))*step.y[ELL]
                       +dt*(u*sq(1-u)*y[VELL]+sq(u)*(u-1)*step.y[VELL]);
                stats.maxX=std::max(stats.maxX,f.a*std::exp(ell));
                stats.maxY=std::max(stats.maxY,f.a*std::exp(-ell));
                if (f.a>stats.beta) {
                    stats.beta=f.a; stats.tSpread=ms;
                    stats.x_y_at_spread=std::exp(2*ell);
                }
                stats.hMin=std::min(stats.hMin,h);
                stats.minZ=std::min(stats.minZ,zmm);
                stats.rise=std::max(stats.rise,zmm-stats.minZ);
                if (vn>stats.vs) {
                    stats.vs=vn; stats.tVs=ms;
                    stats.x_y_at_vpeak=std::exp(2*ell);
                }
                if (dh>0) {
                    double up=sq(dh)*m.quad.interior(f).wz;
                    stats.kup=std::max(stats.kup,up);
                    if (t+dt*u<=3+1e-11) stats.early=std::max(stats.early,up);
                    if (ms<=60+1e-10) stats.k60=std::max(stats.k60,up);
                    if (!stats.firstEnded) stats.firstRecoil=std::max(stats.firstRecoil,up);
                }
            }
        }
        t+=dt;
        y=step.y;
        e=next;
        stats.record(m,y,e,t,trace);
        if (stats.limit) break;
        dt*=factor;
    }
    return stats;
}
