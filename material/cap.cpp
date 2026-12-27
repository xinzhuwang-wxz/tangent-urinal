#include "cap.hpp"

void header() {
    std::cout << "D_mm,U_m_s,angle_deg,theta_deg,rho,mu_mPa_s,sigma_mN_m,tilt_deg,g,drag,line_mu,"
                 "a0_R,order,tolerance,window_ms,init,We_D,Re_D,Oh,delta_um,theta_eq_deg,"
                 "time_ms,patch_limit,steps,rejected,projection_ratio,max_spread_D,t_spread_ms,"
                 "rise_mm,vn_peak_m_s,t_peak_ms,K_up,K_early,max_abs_shear,delta_hmin,"
                 "loss_bulk,loss_wall,loss_line,balance_error,volume_error,kinematic_error,"
                 "final_h_R,final_s_R,final_vh,shape_change,final_theta_base_deg,"
                 "closure,max_abs_s_over_a,max_base_shift_mm,spread_early_D,K_60ms,"
                 "K_first,first_recoil_complete,max_span_x_D,max_span_y_D,max_axis_ratio,final_ell,"
                 "x_y_at_spread,x_y_at_vpeak\n";
}

void write(const Model &m, const Metrics &a) {
    auto &p=m.in; auto &ph=m.phy;
    Shape f(a.last[H]), eq(ph.heq);
    double Re=ph.visc>0 ? 2/ph.visc : std::numeric_limits<double>::infinity();
    double Oh=ph.visc/std::sqrt(2*ph.cap);
    std::cout << std::setprecision(12)
              << p.mm << ',' << p.u << ',' << p.alpha << ',' << p.theta << ',' << p.rho << ','
              << p.mus << ',' << p.sigma << ',' << p.tilt << ',' << p.g << ',' << p.drag << ','
              << p.zeta << ',' << p.seed << ',' << p.n << ',' << p.tol << ',' << p.ms << ','
              << p.init << ',' << 2/ph.cap << ',' << Re << ',' << Oh << ',' << ph.delta*1e6 << ','
              << std::acos(1-eq.h/eq.r)/rad << ',' << a.endTime << ',' << a.limit << ','
              << a.accepted << ',' << a.rejected << ',' << a.initialProjection << ','
              << a.beta << ',' << a.tSpread << ',' << a.rise << ',' << a.vs << ',' << a.tVs << ','
              << a.kup << ',' << a.early << ',' << a.shear << ',' << ph.delta/(a.hMin*ph.L) << ','
              << 2*a.last[BULK] << ',' << 2*a.last[WALL] << ',' << 2*a.last[LINE] << ','
              << a.maxBalance << ',' << a.maxVolumeError << ',' << a.maxKinematicError << ','
              << f.h << ',' << a.last[S] << ',' << a.last[VH] << ',' << a.peakShapeChange << ','
              << std::acos(1-f.h/f.r)/rad << ',' << p.closure << ',' << a.maxLean << ','
              << a.maxBaselineDrift*ph.L*1000 << ',' << a.earlySpread << ',' << a.k60 << ','
              << a.firstRecoil << ',' << (a.firstEnded || a.limit) << ','
              << (p.closure=="ellipse" ? a.maxX : a.beta) << ','
              << (p.closure=="ellipse" ? a.maxY : a.beta) << ','
              << a.axisRatio << ',' << a.last[ELL] << ',' << a.x_y_at_spread << ','
              << a.x_y_at_vpeak << '\n';
}

int main(int argc, char **argv) {
    try {
        if (argc==1) { header(); return 0; }
        if (argc!=18 && argc!=19)
            throw std::runtime_error("usage: cap Dmm U incidence theta rho mu_mPa_s sigma_mN_m tilt g drag line_mu seed quadrature tolerance ms impact|equilibrium|perturb base|film|axis|ellipse [history.csv]");
        auto num=[&](int i) { return std::stod(argv[i]); };
        Input p{num(1),num(2),num(3),num(4),num(5),num(6),num(7),num(8),num(9),
                num(10),num(11),num(12),std::stoi(argv[13]),num(14),num(15),argv[16],argv[17]};
        if (!(p.mm>0 && p.u>0 && p.alpha>=0 && p.alpha<=90 && p.theta>0 && p.theta<175 &&
              p.rho>0 && p.mus>=0 && p.sigma>0 && p.g>=0 && p.drag>=0 && p.zeta>=0 &&
              p.seed>0 && p.seed<1 && p.n>=8 && p.n<=192 && p.tol>0 && p.ms>0 &&
              (p.closure=="base" || p.closure=="film" || p.closure=="axis" || p.closure=="ellipse") &&
              !(p.closure=="axis" && p.init=="perturb")))
            throw std::runtime_error("invalid parameters");
        Model m(p);
        std::ofstream trace;
        if (argc==19) trace.open(argv[18]);
        auto stats=simulate(m,argc==19 ? &trace : nullptr);
        if (argc==19 && !trace) throw std::runtime_error("could not write trace");
        write(m,stats);
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
