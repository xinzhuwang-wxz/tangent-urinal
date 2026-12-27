// Original, dependency-free 2D affine particle-in-cell (APIC) experiment.
// Positions are in cell widths, speeds in U, and time in D/U.
// This is a local early-time inertia test, not a breakup or splash-rate model.
#include <algorithm>
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using Vec = std::vector<double>;
constexpr double pi = 3.14159265358979323846;
constexpr int side = 2;                       // side^2 equal-mass markers per cell
constexpr double mass = 1.0 / (side * side); // mass unit: one filled cell
constexpr std::array<double, 2> gates = {0.25, 0.50};

struct Marker {
    double x, y, u, v;
    double ux = 0, uy = 0, vx = 0, vy = 0;
    int crossed = 0;
    double moveU = 0, moveV = 0; // interpolated grid velocity used to advance positions
};

struct Face {
    double w = 0, value = 0;
};

struct Axis {
    int center;
    double offset, weight[3];
    Axis(double pos) : center(int(std::floor(pos + 0.5))), offset(center - pos) {
        weight[0] = 0.5 * (0.5 + offset) * (0.5 + offset);
        weight[1] = 0.75 - offset * offset;
        weight[2] = 0.5 * (0.5 - offset) * (0.5 - offset);
    }
};

struct Crossings {
    int count = 0, film = 0;
    double energy = 0, reverse = 0, filmEnergy = 0;
};

struct Row {
    int i, l, r, b, t;
    double wl, wr, wb, wt, diag;
};

struct Test {
    const bool pulse, flip;
    const int n, nx, ny;
    const double h, angle, cfl, vx0, vy0, duration;
    std::vector<Marker> p;
    int filmCount = 0, dropCount = 0;
    std::vector<Face> u, v;
    std::vector<int> count;
    Vec q, rhs, z, r, diagInv, d, ad, oldU, oldV;
    std::vector<Row> rows;
    std::array<Crossings, 2> cross{};
    double pxDrift = 0, maxDiv = 0, finalKE = 1, maxKE = 1;
    double maxSpeed = 1, maxCFL = 0, minSupport = 1;
    double gridMassError = 0, edgeSpeed = 0, peakHeight = 0;
    double maxStepGain = 0, maxParticleSpeed = 1, maxVelocityGap = 0;
    int steps = 0, maxIterations = 0;

    Test(int resolution, double deg, double depth, double step, bool equalNormal,
         const std::string &shape = "fixed")
        : pulse(shape=="single" || shape=="train" || shape=="slug"), flip(shape=="flip"),
          n(resolution), nx((pulse ? 40 : 20)*n), ny((pulse ? 10 : 6)*n), h(depth * n), angle(deg),
          cfl(step), vx0(deg == 90 ? 0 : std::cos(deg * pi / 180)),
          vy0(-std::sin(deg * pi / 180)), duration(pulse ? 4 : equalNormal ? -1/vy0 : 1.5),
          u(nx * ny), v(u.size()),
          count(u.size()), q(u.size()), rhs(u.size()), z(u.size()),
          r(u.size()), diagInv(u.size()), d(u.size()), ad(u.size()),
          oldU(flip ? u.size() : 0), oldV(oldU.size()) {
        if (std::abs(h * side - std::round(h * side)) > 1e-8)
            throw std::runtime_error("film depth must align with marker lattice");
        for (int j = 0; j < int(std::round(h * side)); ++j)
            for (int i = 0; i < nx * side; ++i)
                p.push_back({(i + 0.5) / side, (j + 0.5) / side, 0, 0});
        filmCount = int(p.size());
        // A finite round-ended slug of area 3*pi*D^2/4, or identical circles
        // spaced 1.25D along the incident streamline. No inflow or reseeding.
        double length = shape=="slug" ? 0.5*pi*n : 0;
        int countDrops = shape=="train" ? 3 : 1;
        for (int k=0; k<countDrops; ++k) {
            for (int j = 0; j < n*side + int(std::ceil(-vy0*length*side)); ++j)
                for (int i = -int(std::ceil(vx0*length*side)); i < n*side; ++i) {
                    double x = (i + 0.5) / side - 0.5 * n;
                    double y = (j + 0.5) / side - 0.5 * n;
                    double s = std::clamp(-x*vx0-y*vy0, 0.0, length);
                    double a = x+s*vx0, b = y+s*vy0;
                    if (a*a + b*b < 0.25*n*n) {
                        double shift = k*1.25*n;
                        p.push_back({x + 0.5*nx - shift*vx0, y + 0.5*n + h - shift*vy0, vx0, vy0});
                        if (pulse) peakHeight = std::max(peakHeight, p.back().y/n);
                    }
                }
        }
        dropCount = int(p.size()) - filmCount;
        rows.reserve(p.size());
    }

    int wrap(int i) const { return i < 0 ? i + nx : i >= nx ? i - nx : i; }

    // Quadratic B-splines on staggered faces. Reflect u evenly and v oddly
    // across y=0, so normal velocity vanishes there. Periodic in x.
    template<bool vertical, bool deposit>
    void transfer(Marker &a) {
        Axis X(a.x - (vertical ? 0.5 : 0)), Y(a.y - (vertical ? 0 : 0.5));
        auto &faces = vertical ? v : u;
        double &speed = vertical ? a.v : a.u;
        double &gx = vertical ? a.vx : a.ux;
        double &gy = vertical ? a.vy : a.uy;
        double s = 0, sx = 0, sy = 0, old = 0;
        for (int j = -1; j <= 1; ++j) {
            int y = Y.center + j;
            double sign = vertical && y < 0 ? -1 : 1;
            if (y < 0) y = vertical ? -y : -y - 1;
            double dy = Y.offset + j;
            for (int i = -1; i <= 1; ++i) {
                double dx = X.offset + i, w = X.weight[i+1]*Y.weight[j+1];
                int k = wrap(X.center + i) + nx*y;
                auto &f = faces[k];
                if constexpr (deposit) {
                    f.w += w*mass;
                    f.value += sign*w*mass*(speed + gx*dx + gy*dy);
                } else {
                    double val = sign*w*f.value;
                    s += val;
                    if (flip) {
                        if (w>0 && !(f.w>0)) throw std::runtime_error("unsupported FLIP sample");
                        old += sign*w*(vertical ? oldV[k] : oldU[k]);
                    } else {
                        sx += val*dx;
                        sy += val*dy;
                    }
                }
            }
        }
        if constexpr (!deposit) {
            (vertical ? a.moveV : a.moveU) = s;
            if (flip) {
                // 95% [v_particle + I(v_new - v_old)] + 5% I(v_new).
                // No affine momentum in either direction of the FLIP/PIC transfer.
                speed = s + 0.95*(speed-old);
                gx = gy = 0;
            } else {
                speed = s;
                gx = 4*sx; // second moment of the quadratic kernel is 1/4
                gy = 4*sy;
            }
        }
    }

    // Minimize the change in grid kinetic norm subject to D u_new = 0
    // in marker-filled cells. A = D M^-1 D^T, b = -D u. Air has q=0.
    void build() {
        // Leave untouched rows entirely above all quadratic transfer stencils.
        int top = std::min(ny, 3 + int(std::max(peakHeight*n, h+n)));
        int activeSize = top*nx;
        std::fill_n(u.begin(), activeSize, Face{});
        std::fill_n(v.begin(), activeSize, Face{});
        std::fill_n(count.begin(), activeSize, 0);
        for (auto &a : p) {
            ++count[int(a.x) + nx*int(a.y)];
            transfer<false, true>(a);
            transfer<true, true>(a);
        }
        rows.clear();
        double mu = 0, mv = 0;
        for (int k = 0; k < activeSize; ++k) {
            mu += u[k].w;
            mv += v[k].w;
            if (u[k].w > 0) u[k].value /= u[k].w;
            if (v[k].w > 0) v[k].value /= v[k].w;
            // Snapshot the freshly deposited velocities on this very stencil,
            // including newly occupied cells, before wall and pressure impulses.
            if (flip) {
                oldU[k] = u[k].value;
                oldV[k] = v[k].value;
            }
            if (k < nx) v[k].value = 0;
        }
        double total = p.size()*mass;
        gridMassError = std::max({gridMassError, std::abs(mu/total-1), std::abs(mv/total-1)});
        std::fill_n(q.begin(), activeSize, 0);
        std::fill_n(diagInv.begin(), activeSize, 0);
        std::fill_n(d.begin(), activeSize, 0);
        std::fill_n(z.begin(), activeSize, 0);
        for (int k = 0; k < activeSize; ++k) {
            if (!count[k]) continue;
            int x = k % nx;
            int l = x ? k-1 : k+nx-1, right = x+1 < nx ? k+1 : k+1-nx;
            int b = k >= nx ? k-nx : k, t = k+nx;
            // Every occupied cell must have mass on all its non-wall faces.
            double support = std::min({u[k].w, u[right].w, v[t].w, b == k ? 1.0 : v[k].w});
            minSupport = std::min(minSupport, support);
            if (support < 1e-8) throw std::runtime_error("missing face support");
            double wl = 1/u[k].w, wr = 1/u[right].w;
            double wb = b == k ? 0 : 1/v[k].w, wt = 1/v[t].w;
            double diag = wl + wr + wb + wt;
            rows.push_back({k, l, right, b, t, wl, wr, wb, wt, diag});
            rhs[k] = u[k].value - u[right].value + v[k].value - v[t].value;
            // IC(0) preconditioner omits the periodic wrap link only.
            double piv = diag - wb*wb*diagInv[b] - (l<k ? wl*wl*diagInv[l] : 0);
            if (!(piv > 0)) throw std::runtime_error("invalid pressure factor");
            diagInv[k] = 1/piv;
        }
    }

    double precondition() {
        for (auto &a : rows) {
            int k = a.i;
            z[k] = (r[k] + (a.l<k ? a.wl*z[a.l] : 0) + a.wb*z[a.b])*diagInv[k];
        }
        double dot = 0;
        for (auto it = rows.rbegin(); it != rows.rend(); ++it) {
            auto &a = *it;
            int k = a.i;
            z[k] += ((a.r>k ? a.wr*z[a.r] : 0) + a.wt*z[a.t])*diagInv[k];
            dot += z[k]*r[k];
        }
        return dot;
    }

    void project() {
        double error = 0;
        for (auto &a : rows) {
            r[a.i] = rhs[a.i];
            error = std::max(error, std::abs(r[a.i]));
        }
        double old = 1;
        int it = 0;
        while (error > 1e-9) {
            if (++it > 600) throw std::runtime_error("pressure solve did not converge");
            double dot = precondition();
            double beta = it == 1 ? 0 : dot/old;
            old = dot;
            for (auto &a : rows) d[a.i] = z[a.i] + beta*d[a.i];
            double den = 0;
            for (auto &a : rows) {
                int k = a.i;
                ad[k] = a.diag*d[k] - a.wl*d[a.l] - a.wr*d[a.r]
                      - a.wb*d[a.b] - a.wt*d[a.t];
                den += ad[k]*d[k];
            }
            double alpha = dot/den;
            error = 0;
            for (auto &a : rows) {
                int k = a.i;
                q[k] += alpha*d[k];
                r[k] -= alpha*ad[k];
                error = std::max(error, std::abs(r[k]));
            }
        }
        maxIterations = std::max(maxIterations, it);
        for (auto &a : rows) {
            double pressure = q[a.i];
            u[a.i].value -= a.wl*pressure;
            u[a.r].value += a.wr*pressure;
            v[a.i].value -= a.wb*pressure;
            v[a.t].value += a.wt*pressure;
        }
        for (auto &a : rows) {
            double residual = u[a.r].value - u[a.i].value + v[a.t].value - v[a.i].value;
            maxDiv = std::max(maxDiv, std::abs(residual));
        }
    }

    double gather() {
        double maxSpeedSq = 0, energy = 0, px = 0, gapSq = 0, carrySq = 0;
        for (auto &a : p) {
            transfer<false, false>(a);
            transfer<true, false>(a);
            double vv = a.u*a.u + a.v*a.v;
            double du=a.u-a.moveU, dv=a.v-a.moveV;
            gapSq = std::max(gapSq, du*du + dv*dv);
            carrySq = std::max(carrySq, vv);
            maxSpeedSq = std::max(maxSpeedSq, a.moveU*a.moveU + a.moveV*a.moveV);
            px += a.u;
            energy += vv + 0.25*(a.ux*a.ux + a.uy*a.uy + a.vx*a.vx + a.vy*a.vy);
        }
        if (!std::isfinite(energy)) throw std::runtime_error("nonfinite velocity");
        pxDrift = std::max(pxDrift, std::abs(px/dropCount - vx0));
        maxStepGain = std::max(maxStepGain, energy/dropCount-finalKE);
        maxVelocityGap = std::max(maxVelocityGap, std::sqrt(gapSq));
        maxParticleSpeed = std::max(maxParticleSpeed, std::sqrt(carrySq));
        finalKE = energy/dropCount;
        maxKE = std::max(maxKE, finalKE);
        maxSpeed = std::max(maxSpeed, std::sqrt(maxSpeedSq));
        return std::sqrt(maxSpeedSq);
    }

    void move(double dt) {
        for (int i = 0; i < int(p.size()); ++i) {
            auto &a = p[i];
            double y0 = a.y;
            a.x += dt*a.moveU;
            a.y += dt*a.moveV;
            if (a.x < 0) a.x += nx;
            if (a.x >= nx) a.x -= nx;
            if (a.y < 0 || a.y > ny - 3) throw std::runtime_error("marker outside domain");
            if (std::min(a.x, nx - a.x) < 0.1*n)
                edgeSpeed = std::max(edgeSpeed, std::sqrt(a.moveU*a.moveU + a.moveV*a.moveV));
            peakHeight = std::max(peakHeight, a.y/n);
            for (int g = 0; g < int(gates.size()); ++g) {
                double level = h + gates[g]*n;
                if (!(a.crossed & (1<<g)) && y0 < level && a.y >= level) {
                    a.crossed |= 1 << g;
                    auto &c = cross[g];
                    ++c.count;
                    c.film += i < filmCount;
                    c.energy += a.moveV*a.moveV;
                    if (i < filmCount) c.filmEnergy += a.moveV*a.moveV;
                    if (a.moveU < 0) c.reverse += a.moveV*a.moveV;
                }
            }
        }
    }

    // Compact, exact occupancy raster, recorded at the requested simulation
    // times. Store horizontal runs as material bits, x index, y index, length.
    void frame(std::ostream &file, int index) const {
        file << '@' << index << ',' << std::setprecision(12) << index/20.0;
        for (auto &c : cross)
            file << ',' << c.count << ',' << c.film << ',' << c.energy/dropCount
                 << ',' << c.filmEnergy/dropCount;
        file << '\n';
        int top = 1 + int(peakHeight*n);
        std::vector<unsigned char> grid((top+1)*nx);
        for (int i = 0; i < int(p.size()); ++i)
            grid[int(p[i].y)*nx + int(p[i].x)] |= i < filmCount ? 1 : 2;
        for (int j=0; j<=top; ++j)
            for (int i=0; i<nx;) {
                int start=i, tag=grid[j*nx+i];
                while (i<nx && grid[j*nx+i]==tag) ++i;
                if (tag) file << tag << ' ' << start-nx/2 << ' ' << j << ' ' << i-start << '\n';
            }
    }

    void run(std::ostream *trace = nullptr) {
        double time = 0;
        int next = 1;
        if (trace) frame(*trace, 0);
        while (time < duration*n - 1e-11) {
            build();
            project();
            double speed = gather();
            double stop = pulse ? next*n/20.0 : duration*n;
            double dt = std::min(cfl/std::max(speed, 1.0), stop-time);
            maxCFL = std::max(maxCFL, speed*dt);
            move(dt);
            time += dt;
            if (pulse && time >= stop-1e-11) {
                if (trace) frame(*trace, next);
                ++next;
            }
            if (++steps > 5000) throw std::runtime_error("excessive timesteps");
        }
        if (pulse && (next != 81 || (trace && !*trace)))
            throw std::runtime_error("incomplete pulse trace");
        if (int(p.size()) != dropCount + filmCount || pxDrift > 1e-8 ||
            maxDiv > 1e-7 || maxKE > 1.000001 || gridMassError > 1e-9)
            throw std::runtime_error("conservation check failed");
    }

    // Diagnostic image only. Bits 0 and 1 mark film and incident liquid.
    void save(const char *path) const {
        std::vector<std::string> grid(ny, std::string(nx, '0'));
        for (int i = 0; i < int(p.size()); ++i) {
            auto &c = grid[int(p[i].y)][int(p[i].x)];
            c = char('0' + ((c-'0') | (i < filmCount ? 1 : 2)));
        }
        std::ofstream file(path);
        for (const auto &line : grid) file << line << '\n';
        if (!file) throw std::runtime_error("could not write marker grid");
    }

    void output(bool extended = false, bool pair = false) const {
        std::cout << std::setprecision(10) << n << ',' << angle << ',' << h/n << ',' << cfl
                  << ',' << duration << ',' << steps << ',' << filmCount << ',' << dropCount << ',' << p.size();
        for (auto &c : cross) {
            std::cout << ',' << c.count << ',' << c.film << ',' << double(c.count)/dropCount
                      << ',' << c.energy/dropCount << ',' << c.reverse/dropCount;
        }
        std::cout << ',' << pxDrift << ',' << maxDiv << ',' << finalKE << ',' << maxKE
                  << ',' << maxSpeed << ',' << maxCFL << ',' << maxIterations << ',' << minSupport
                  << ',' << gridMassError << ',' << edgeSpeed << ',' << peakHeight;
        if (extended)
            for (auto &c : cross) std::cout << ',' << c.filmEnergy/dropCount;
        if (pair) std::cout << ',' << maxStepGain << ',' << maxParticleSpeed << ',' << maxVelocityGap;
        std::cout << '\n';
    }
};

// Two equal and opposite co-located velocities deposit zero. Add a known
// uniform grid increment. PIC would lose the relative motion, FLIP retains 95%.
void flip_test() {
    Test test(20, 30, 0.20, 0.35, false, "flip");
    test.p = {{100.25, 8.75, 1, 0}, {100.25, 8.75, -1, 0}};
    test.filmCount = 0;
    test.dropCount = 2;
    test.build();
    test.project();
    for (auto &f : test.u) if (f.w > 0) f.value += 0.125;
    test.gather();
    for (int i=0; i<2; ++i) {
        auto &a = test.p[i];
        if (std::abs(a.u - (0.125 + (i==0 ? 0.95 : -0.95))) > 1e-12 ||
            std::abs(a.moveU-0.125) > 1e-12 || a.ux != 0 || a.uy != 0)
            throw std::runtime_error("95/5 FLIP/PIC transfer test failed");
    }
}

// A translating free surface with uniform tangential flow is an exact solution.
// Check the wall reflection, periodic seam, pressure solve and particle advance.
void translation_test() {
    Test test(20, 0, 0.20, 0.35, false);
    for (auto &a : test.p) a.u = 1;
    test.dropCount = int(test.p.size()); // normalize diagnostics by all moving liquid
    test.filmCount = 0;
    auto initial = test.p;
    test.run();
    for (int i = 0; i < int(initial.size()); ++i) {
        auto &a = test.p[i];
        double dx = std::remainder(a.x - initial[i].x - test.duration*test.n, test.nx);
        if (std::abs(dx) + std::abs(a.y-initial[i].y) + std::abs(a.u-1) + std::abs(a.v) > 1e-8)
            throw std::runtime_error("uniform translation failed");
    }
}

int main(int argc, char **argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--test") {
            translation_test();
            flip_test();
            return 0;
        }
        bool pairHeader = argc == 2 && std::string(argv[1]) == "--pair";
        bool extendedHeader = pairHeader || (argc == 2 && std::string(argv[1]) == "--extended");
        if (argc == 1 || extendedHeader) {
            std::cout << "cells_D,deg,h_D,cfl,t_U_D,steps,film_N,drop_N,final_N"
                         ",N25,film_N25,M25,E25,reverse_E25,N50,film_N50,M50,E50,reverse_E50"
                         ",max_px_error,max_div_cell,end_KE_ratio,peak_KE_ratio"
                         ",max_speed,max_cfl,max_pcg_iter,min_face_mass"
                         ",max_mass_error,edge_speed,max_y_D";
            if (extendedHeader) std::cout << ",film_E25,film_E50";
            if (pairHeader) std::cout << ",max_step_gain,max_particle_speed,max_velocity_gap";
            std::cout << '\n';
            return 0;
        }
        if (argc < 6 || argc > 7)
            throw std::runtime_error("usage: impact cells_D degrees h_D cfl fixed|normal|single|train|slug|apic|flip [output]");
        int n = std::stoi(argv[1]);
        double angle = std::stod(argv[2]), depth = std::stod(argv[3]), cfl = std::stod(argv[4]);
        if (!(n >= 10 && n <= 120 && angle >= 0 && angle <= 90 && depth > 0 && depth <= 1
              && cfl > 0 && cfl <= 0.6)) throw std::runtime_error("parameter out of range");
        std::string mode = argv[5];
        bool equalNormal = mode == "normal";
        bool pulse = mode == "single" || mode == "train" || mode == "slug";
        bool pair = mode == "apic" || mode == "flip";
        if ((equalNormal && angle < 15) || (!equalNormal && mode != "fixed" && !pulse && !pair))
            throw std::runtime_error("invalid mode or normal window angle");
        if (pulse && n > 60) throw std::runtime_error("pulse grid limit is 60 cells per D");
        Test test(n, angle, depth, cfl, equalNormal, mode);
        std::ofstream trace;
        if (pulse && argc == 7) trace.open(argv[6]);
        test.run(pulse && argc == 7 ? &trace : nullptr);
        if (!pulse && argc == 7) test.save(argv[6]);
        test.output(pulse || pair, pair);
        return 0;
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
