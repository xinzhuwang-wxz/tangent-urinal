// Surface checks for geometry_audit.py and body_audit.py. Units: mm, binary input in native order.
// int32 vertex and triangle counts, float64 XYZ vertices, int32 (i,j,k,region) triangles.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <limits>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace {
using std::max;
using std::min;
constexpr double eps = 1e-9;
constexpr double inf = std::numeric_limits<double>::infinity();

struct Vec {
    double x, y, z;
    double operator[](int i) const { return i == 0 ? x : (i == 1 ? y : z); }
    Vec operator+(Vec v) const { return {x+v.x, y+v.y, z+v.z}; }
    Vec operator-(Vec v) const { return {x-v.x, y-v.y, z-v.z}; }
    Vec operator*(double t) const { return {x*t, y*t, z*t}; }
    double dot(Vec v) const { return x*v.x + y*v.y + z*v.z; }
    Vec cross(Vec v) const { return {y*v.z-z*v.y, z*v.x-x*v.z, x*v.y-y*v.x}; }
    double sq() const { return dot(*this); }
};

struct Box {
    double lo[3] = {inf, inf, inf}, hi[3] = {-inf, -inf, -inf};
    void add(Vec p) {
        for (int k=0; k<3; ++k) {
            lo[k] = min(lo[k], p[k]);
            hi[k] = max(hi[k], p[k]);
        }
    }
    double lower_bound_sq(const Box& b) const {
        double result = 0;
        for (int k=0; k<3; ++k) {
            double gap = max(0., max(lo[k]-b.hi[k], b.lo[k]-hi[k]));
            result += gap*gap;
        }
        return result;
    }
};

struct Tri {
    int32_t id[3]{}, index = 0, tag = 0;
    Vec p[3], edge[3], normal, center;
    Box bounds;

    bool init() {
        for (int k=0; k<3; ++k) {
            edge[k] = p[(k+1)%3] - p[k];
            bounds.add(p[k]);
        }
        center = (p[0]+p[1]+p[2])*(1./3.);
        Vec n = edge[0].cross(edge[1]);
        double len = std::sqrt(n.sq());
        if (!(len > 0 && std::isfinite(len))) return false;
        normal = n*(1./len);
        return true;
    }
    bool shares_vertex(const Tri& b) const {
        for (auto a_id : id)
            for (auto b_id : b.id)
                if (a_id == b_id) return true;
        return false;
    }
};

bool separated(const Tri& a, const Tri& b, Vec axis) {
    double length2 = axis.sq();
    if (length2 < 1e-24) return false;
    double a0=inf, a1=-inf, b0=inf, b1=-inf;
    for (int k=0; k<3; ++k) {
        double u = axis.dot(a.p[k]), v = axis.dot(b.p[k]);
        a0 = min(a0, u); a1 = max(a1, u);
        b0 = min(b0, v); b1 = max(b1, v);
    }
    return max(a0-b1, b0-a1) > eps * std::sqrt(length2);
}

bool intersect(const Tri& a, const Tri& b) {
    if (separated(a,b,a.normal) || separated(a,b,b.normal)) return false;
    for (Vec x : a.edge)
        for (Vec y : b.edge)
            if (separated(a,b,x.cross(y))) return false;
    // Coplanar triangles also need in-plane axes perpendicular to each edge.
    for (Vec x : a.edge) if (separated(a,b,x.cross(a.normal))) return false;
    for (Vec y : b.edge) if (separated(a,b,y.cross(b.normal))) return false;
    return true;
}

double point_triangle_sq(Vec p, const Tri& b) {
    double result = inf;
    bool inside = true;
    for (int k=0; k<3; ++k) {
        Vec delta = p-b.p[k], e = b.edge[k];
        if (e.cross(delta).dot(b.normal) < 0) inside = false;
        double t = std::clamp(delta.dot(e)/e.sq(), 0., 1.);
        result = min(result, (delta-e*t).sq());
    }
    if (inside) {
        double h = (p-b.p[0]).dot(b.normal);
        result = min(result, h*h);
    }
    return result;
}

// Disjoint triangles attain their minimum at a vertex/face or edge/edge pair.
double distance_sq(const Tri& a, const Tri& b) {
    double result = inf;
    for (Vec p : a.p) result = min(result, point_triangle_sq(p,b));
    for (Vec p : b.p) result = min(result, point_triangle_sq(p,a));
    for (int i=0; i<3; ++i) for (int j=0; j<3; ++j) {
        Vec u = a.edge[i], v = b.edge[j], w = b.p[j]-a.p[i], n = u.cross(v);
        double denom = n.sq();
        if (denom < 1e-24) continue;  // parallel edges are covered by endpoints
        double s = w.cross(v).dot(n)/denom, t = w.cross(u).dot(n)/denom;
        if (s>0 && s<1 && t>0 && t<1) result = min(result, (u*s-v*t-w).sq());
    }
    return result;
}

bool self_test() {
    auto tri = [](Vec p, Vec q, Vec r) {
        Tri t;
        t.p[0]=p; t.p[1]=q; t.p[2]=r;
        t.init();
        return t;
    };
    Tri a = tri({0,0,0}, {2,0,0}, {0,2,0});
    Tri crossing = tri({.5,.5,1}, {.5,.5,-1}, {1,.5,1});
    Tri inset = tri({.3,.3,0}, {.7,.3,0}, {.3,.7,0});
    Tri apart = tri({1.1,1.1,0}, {2,1.1,0}, {1.1,2,0});
    Tri above = tri({.3,.3,3}, {.7,.3,3}, {.3,.7,3});
    Tri skew = tri({1,-1,2}, {1,1,2}, {1,0,4});
    Tri base = tri({0,0,0}, {2,0,0}, {1,0,-2});
    return intersect(a,crossing) && intersect(a,inset) && !intersect(a,apart)
        && !intersect(a,above) && std::abs(distance_sq(a,above)-9)<1e-12
        && std::abs(distance_sq(base,skew)-4)<1e-12;
}

struct Node {
    int start=0, end=0, left=-1, right=-1;
    Box bounds;
    bool has_exterior = false;
};

std::vector<Tri> triangles;
std::vector<Node> tree;

int build(int start, int end) {
    Node root;
    root.start = start; root.end = end;
    Box centroids;
    for (int i=start; i<end; ++i) {
        const Tri& t = triangles[i];
        for (Vec p : t.p) root.bounds.add(p);
        centroids.add(t.center);
        root.has_exterior |= t.tag==6;
    }
    if (end-start > 4) {
        int axis=0, m=(start+end)/2;
        for (int k=1; k<3; ++k)
            if (centroids.hi[k]-centroids.lo[k] > centroids.hi[axis]-centroids.lo[axis]) axis=k;
        auto it = triangles.begin();
        std::nth_element(it+start,it+m,it+end,[axis](const Tri& a,const Tri& b) {
            return a.center[axis] < b.center[axis];
        });
        root.left = build(start,m);
        root.right = build(m,end);
    }
    tree.push_back(root);
    return static_cast<int>(tree.size())-1;
}

struct Closest {
    double sq = inf;
    int inner=-1, outer=-1;
};
Closest best[4];
long long tested=0, contacts=0;

void visit(const Tri& t, int index) {
    const Node& node = tree[index];
    // A positive gap may still improve the minimum separation for regions 1..3.
    double limit = eps*eps;
    if (t.tag<=3 && node.has_exterior) limit = max(limit,best[t.tag].sq);
    if (t.bounds.lower_bound_sq(node.bounds) > limit) return;
    if (node.left >= 0) {
        visit(t,node.left);
        visit(t,node.right);
        return;
    }
    for (int j=node.start; j<node.end; ++j) {
        const Tri& other = triangles[j];
        double lb = t.bounds.lower_bound_sq(other.bounds);
        if (lb<=eps*eps && t.index<other.index && !t.shares_vertex(other)) {
            ++tested;
            if (intersect(t,other)) {
                if (++contacts<=5)
                    std::fprintf(stderr,"Contact at faces %d and %d\n",t.index,other.index);
            }
        }
        if (t.tag<=3 && other.tag==6 && lb<best[t.tag].sq) {
            double d = lb<=eps*eps && intersect(t,other) ? 0 : distance_sq(t,other);
            if (d < best[t.tag].sq) best[t.tag] = {d,t.index,other.index};
        }
    }
}
// One fixed liner followed by a batch of posed targets, all in the same frame.
void nearest(const Tri& part, int index, double& best_sq) {
    const Node& node = tree[index];
    if (part.bounds.lower_bound_sq(node.bounds) >= best_sq) return;
    if (node.left >= 0) {
        int l = node.left, r = node.right;
        if (part.bounds.lower_bound_sq(tree[l].bounds) > part.bounds.lower_bound_sq(tree[r].bounds))
            std::swap(l,r);
        nearest(part,l,best_sq);
        nearest(part,r,best_sq);
        return;
    }
    for (int i=node.start; i<node.end; ++i) {
        const Tri& liner = triangles[i];
        double lb = part.bounds.lower_bound_sq(liner.bounds);
        if (lb >= best_sq) continue;
        if (lb <= eps*eps && intersect(part,liner)) {
            best_sq = 0;
            return;
        }
        best_sq = min(best_sq,distance_sq(part,liner));
    }
}

// Confirm that surfaces overlap transversely. Tangency alone cannot join a limb.
bool crossing(const Tri& a, const Tri& b) {
    Vec axis = a.normal.cross(b.normal);
    double norm = std::sqrt(axis.sq());
    if (norm < 1e-10) return false;
    axis = axis*(1./norm);
    double left = -inf, right = inf;
    auto clip = [&](const Tri& t, const Tri& plane) {
        double d[3], lo = inf, hi = -inf;
        for (int k=0; k<3; ++k) d[k] = (t.p[k]-plane.p[0]).dot(plane.normal);
        if (min({d[0],d[1],d[2]}) >= -eps || max({d[0],d[1],d[2]}) <= eps) return false;
        for (int k=0; k<3; ++k) {
            int j = (k+1)%3;
            if (d[k]*d[j] > 0 || d[k] == d[j]) continue;
            Vec hit = t.p[k] + t.edge[k]*(d[k]/(d[k]-d[j]));
            double s = hit.dot(axis);
            lo = min(lo,s);
            hi = max(hi,s);
        }
        left = max(left,lo);
        right = min(right,hi);
        return right-left > eps;
    };
    return clip(a,b) && clip(b,a);
}

constexpr int parts = 15;
int links[parts][parts] = {};

void check_links(const Tri& t, int index) {
    const Node& node = tree[index];
    if (t.bounds.lower_bound_sq(node.bounds) > eps*eps) return;
    if (node.left >= 0) {
        check_links(t,node.left);
        check_links(t,node.right);
        return;
    }
    for (int j=node.start; j<node.end; ++j) {
        const Tri& other = triangles[j];
        if (other.index <= t.index || t.shares_vertex(other)) continue;
        if (t.bounds.lower_bound_sq(other.bounds) > eps*eps) continue;
        int a = min(t.tag,other.tag), b = max(t.tag,other.tag);
        if (a==b ? intersect(t,other) : crossing(t,other)) ++links[a][b];
    }
}

int read_mesh(std::vector<Tri>& output, int lo, int hi) {
    int32_t n, m;
    if (std::fread(&n,4,1,stdin)!=1 || std::fread(&m,4,1,stdin)!=1 || n<3 || m<1) return 2;
    std::vector<Vec> vertices(n);
    if (std::fread(vertices.data(),sizeof(Vec),vertices.size(),stdin)!=vertices.size()) return 2;
    output.resize(m);
    for (int i=0; i<m; ++i) {
        Tri& t = output[i];
        t.index = i;
        if (std::fread(t.id,4,3,stdin)!=3 || std::fread(&t.tag,4,1,stdin)!=1) return 2;
        if (t.tag<lo || t.tag>hi) return 2;
        for (int k=0; k<3; ++k) {
            if (t.id[k]<0 || t.id[k]>=n) return 2;
            t.p[k] = vertices[t.id[k]];
        }
        if (!t.init()) return 3;
    }
    return 0;
}

int body_checks(int root) {
    int32_t count;
    if (std::fread(&count,4,1,stdin)!=1 || count<1) return 2;
    for (int j=0; j<count; ++j) {
        std::vector<Tri> body;
        if (int status = read_mesh(body,10,15)) return status;
        double gaps[6] = {inf,inf,inf,inf,inf,inf};
        for (const Tri& part : body) nearest(part,root,gaps[part.tag-10]);
        for (double sq : gaps) {
            if (!std::isfinite(sq)) return 4;
            std::printf("%.9f ",std::sqrt(sq));
        }
        std::puts("");
    }
    return 0;
}
// Assembly mode receives one indexed mesh per part, with the liner first.
struct PairResult {
    double sq = inf;
    int touching = 0, crossing_count = 0;
};

void compare_part(const Tri& a, int index, bool self, PairResult& result) {
    const Node& n = tree[index];
    double limit = self ? eps*eps : max(eps*eps,result.sq);
    if (a.bounds.lower_bound_sq(n.bounds)>limit) return;
    if (n.left>=0) {
        int l=n.left, r=n.right;
        if (a.bounds.lower_bound_sq(tree[l].bounds)>a.bounds.lower_bound_sq(tree[r].bounds))
            std::swap(l,r);
        compare_part(a,l,self,result);
        compare_part(a,r,self,result);
        return;
    }
    for (int i=n.start; i<n.end; ++i) {
        const Tri& b = triangles[i];
        if (self && (b.index<=a.index || a.shares_vertex(b))) continue;
        double lb = a.bounds.lower_bound_sq(b.bounds);
        if (lb<=eps*eps && intersect(a,b)) {
            ++result.touching;
            if (crossing(a,b)) ++result.crossing_count;
            result.sq=0;
        } else if (!self && lb<result.sq) {
            result.sq=min(result.sq,distance_sq(a,b));
        }
    }
}

int assembly_checks() {
    int32_t count;
    if (std::fread(&count,4,1,stdin)!=1 || count<2) return 2;
    std::vector<int> roots;
    for (int i=0; i<count; ++i) {
        std::vector<Tri> obj;
        if (int status=read_mesh(obj,1,6)) return status;
        int start=static_cast<int>(triangles.size());
        triangles.insert(triangles.end(),obj.begin(),obj.end());
        roots.push_back(build(start,static_cast<int>(triangles.size())));
    }
    for (int i=0; i<count; ++i) for (int j=i; j<count; ++j) {
        int l=roots[i], r=roots[j];
        if (tree[l].end-tree[l].start > tree[r].end-tree[r].start) std::swap(l,r);
        PairResult q;
        for (int k=tree[l].start; k<tree[l].end; ++k)
            compare_part(triangles[k],r,i==j,q);
        std::printf("%d %d %.9f %d %d\n",i,j,i==j ? 0. : std::sqrt(q.sq),q.touching,q.crossing_count);
    }
    return 0;
}

} // namespace

int main(int argc, char** argv) {
    static_assert(sizeof(Vec)==24 && sizeof(double)==8);
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
#endif
    if (!self_test()) {
        std::fprintf(stderr, "Geometry primitive self-test failed\n");
        return 1;
    }
    if (argc==2 && !std::strcmp(argv[1],"--assembly")) return assembly_checks();
    bool body = argc==2 && !std::strcmp(argv[1],"--body");
    bool joints = argc==2 && !std::strcmp(argv[1],"--joints");
    if (argc!=1 && !body && !joints) return 2;
    if (int status = read_mesh(triangles,joints?0:1,joints?parts-1:6)) return status;
    int root = build(0,static_cast<int>(triangles.size()));
    if (body) return body_checks(root);
    if (joints) {
        for (const Tri& t : triangles) check_links(t,root);
        for (const auto& row : links) {
            for (int entry : row) std::printf("%d ",entry);
            std::puts("");
        }
        return 0;
    }
    for (const Tri& t : triangles) visit(t,root);
    std::printf("%lld %lld\n",tested,contacts);
    for (int tag=1; tag<=3; ++tag) {
        const auto& c = best[tag];
        if (!std::isfinite(c.sq)) return 4;
        std::printf("%.9f %d %d\n",std::sqrt(c.sq),c.inner,c.outer);
    }
}
