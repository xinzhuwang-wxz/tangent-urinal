// Independent discrete geometry, material-label and differential checks.
#include "cap.hpp"

struct Point {
    double x,y,z;
    Point operator-(const Point &b) const { return {x-b.x,y-b.y,z-b.z}; }
    double dot(const Point &b) const { return x*b.x+y*b.y+z*b.z; }
    Point cross(const Point &b) const {
        return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};
    }
};

struct Mesh {
    double area=0, volume=0;
    void add(Point a, Point b, Point c) {
        auto n=(b-a).cross(c-a);
        area+=0.5*std::sqrt(n.dot(n));
        volume+=a.dot(n)/6;
    }
    Mesh(double h, double s, double ell, int n) {
        Shape f(h);
        auto point=[&](int row, int col) {
            double phi=pi*col/n, t=std::acos(1-h/f.r)*row/n;
            double z=h-f.r*(1-std::cos(t)), radius=f.r*std::sin(t);
            return Point{std::exp(ell)*radius*std::cos(phi)+s*(z/h-f.c),
                         std::exp(-ell)*radius*std::sin(phi),z};
        };
        for (int i=0; i<n; ++i) for (int j=0; j<2*n; ++j) {
            auto a=point(i,j), b=point(i+1,j), c=point(i+1,j+1), d=point(i,j+1);
            add(a,b,c);
            add(a,c,d);
        }
        // The closing disk lies in z=0, hence zero signed tetrahedral volume.
    }
};

void check(bool ok, const char *what) {
    if (!ok) throw std::runtime_error(what);
}

double rel(double a, double b) {
    return std::abs(a-b)/std::max({1.0,std::abs(a),std::abs(b)});
}

// Invert the cap-volume cubic without using the analytic velocity formulas.
Point marker(double h, double fraction) {
    Shape f(h);
    double lo=0, hi=h;
    for (int i=0; i<65; ++i) {
        double d=(lo+hi)/2;
        if (0.75*sq(d)*(f.r-d/3) < fraction) lo=d;
        else hi=d;
    }
    double depth=(lo+hi)/2;
    return {std::sqrt(depth*(2*f.r-depth)),0,h-depth};
}

void verify() {
    Input p{4.4,2.374,30,60,1015,.842,59,90,9.81,1,16.87,.1,96,
            1e-9,120,"impact","base"};
    Model m(p);
    std::cout << "h_R,s_R,ell,grid,area_rel_error,volume_rel_error,gradient_error,"
                 "label_error,power_error\n" << std::setprecision(10);
    for (double ell:{0.,0.65}) for (auto pair: std::vector<Node>{{1.98,.3},{1.2,.65},{.35,2},{.065,5.5}}) {
        m.in.closure=ell==0 ? "base" : "ellipse";
        double h=pair.x,s=pair.w;
        Shape f(h);
        auto a=m.quad.surface(f,s,ell);
        double eps=3e-6*h;
        auto lo=m.quad.surface(Shape(h-eps),s,ell);
        auto hi=m.quad.surface(Shape(h+eps),s,ell);
        double dh=(hi.value-lo.value)/(2*eps);
        double ste=1e-5, sts=1e-5*std::max(1.0,std::abs(s));
        double ds=(m.quad.surface(f,s+sts,ell).value-m.quad.surface(f,s-sts,ell).value)/(2*sts);
        double de=(m.quad.surface(f,s,ell+ste).value-m.quad.surface(f,s,ell-ste).value)/(2*ste);
        auto i0=m.quad.interior(f), ip=m.quad.interior(Shape(h+eps)), im=m.quad.interior(Shape(h-eps));
        double err=std::max({rel(a.dh,dh),rel(a.ds,ds),rel(a.de,de),rel(i0.dj0,2*i0.j1),
                 rel(i0.dm,(ip.m-im.m)/(2*eps)),rel(i0.dp,(ip.p-im.p)/(2*eps))});
        double labels=0;
        for (double fraction: {0.1,0.75,0.999}) {
            auto y=marker(h,fraction), ym=marker(h-eps,fraction), yp=marker(h+eps,fraction);
            double d=h-y.z;
            double wz=1+f.dr*d/(2*f.r-d), br=f.r*f.dr/sq(2*f.r-d);
            labels=std::max({labels,rel(wz,(yp.z-ym.z)/(2*eps)),
                             rel(br,(yp.x-ym.x)/(2*eps*y.x))});
        }
        State y{h,s,2.3,-0.12*h,0.07,0.3,0,0,0,ell,ell==0 ? 0. : 0.03};
        auto e=m(y);
        State minus=y, plus=y;
        double dt=1e-6;
        for (int k=0; k<DIM; ++k) {
            minus[k]-=dt*e.rate[k];
            plus[k]+=dt*e.rate[k];
        }
        double dE=(m(plus).energy-m(minus).energy)/(2*dt);
        double power=rel(-dE,e.rate[BULK]+e.rate[WALL]+e.rate[LINE]);
        check(err<1e-6,"area or mass derivative mismatch");
        check(labels<1e-6,"material velocity mismatch");
        check(power<1e-6,"power balance mismatch");
        for (int n: {16,32,64,128,256}) {
            Mesh mesh(h,s,ell,n);
            double ae=std::abs(mesh.area/(a.value*(4*pi/3))-1);
            double ve=std::abs(mesh.volume/(4*pi/3)-1);
            std::cout << h << ',' << s << ',' << ell << ',' << n << ',' << ae << ',' << ve << ','
                      << err << ',' << labels << ',' << power << '\n';
            if (n==256) check(ae<0.0002 && ve<0.0002,"surface triangulation mismatch");
        }
    }
}

int main() {
    try { verify(); }
    catch (const std::exception &e) { std::cerr << e.what() << '\n'; return 1; }
}
