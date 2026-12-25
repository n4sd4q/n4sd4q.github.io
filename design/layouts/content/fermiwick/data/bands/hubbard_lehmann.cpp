// hubbard_lehmann.cpp -- ground state of a Hubbard cluster and its one-particle spectral function, by the Lanczos recursion, with the symmetries of the lattice.
//
//   g++ -O3 -march=native -fopenmp -o hubbard_lehmann hubbard_lehmann.cpp            (single precision; -DREAL=double for double)
//   ./hubbard_lehmann < input > output                                             (input: see read(), written by spectral.py)
//
// The method is that of FermiWick (section "large sectors" of Fock.wl). A state with N_a electrons of the first spin and N_b of the second is a matrix psi[d][r]: d runs over the configurations of the
// second spin, r over those of the first, one for each orbit of the group of the symmetries. With h u = r the other components follow,
//       psi(u, d) = chi_h s_h(u) s_h(d) psi(r, h d),        chi_h the eigenvalue of h (its conjugate if h is antiunitary), s_h(u) the sign of the permutation of the electrons,
// and so does the same state with the two spins exchanged (turn). An element can also be antiunitary: a permutation followed by the complex conjugation, with psi* on the right. With a twist the inversion
// alone is not a symmetry, but the inversion with the conjugation always is: it halves the states. The hopping of a spin is a small sparse matrix on the left of one of the two matrices, the interaction a product element by element.
// What makes it fast here: the matrices are stored in blocks of a few columns that stay in the cache, the hops of a row are summed direction by direction (additions only, one product for each direction),
// and the exchange of the spins moves small square tiles, so that every line of the cache that is read is used whole.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <complex>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
#include <omp.h>
#ifndef REAL
#define REAL float
#endif
#ifndef WIDTH
#define WIDTH 16           // columns in a block
#endif
typedef REAL real;
typedef std::complex<double> complex;
using std::vector;
static const int W = WIDTH;

static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static int below(uint32_t s, int i) { return __builtin_popcount(s & ((1u << i) - 1)); }

// ---------- the cluster ----------
struct Hop { int from, to, direction; };
struct Cluster {
    int L; double U; vector<vector<int>> group;      // permutations of the sites
    vector<char> conjugated;                         // those that come with the complex conjugation
    vector<Hop> hops; vector<complex> amplitude;     // an electron goes from -> to with the amplitude of its direction
};

// The configurations of n electrons of one spin, and what the group does to them
struct Configurations {
    int L, n; vector<uint32_t> states; vector<int> place;            // place[configuration] = its number
    vector<vector<int>> move; vector<vector<int8_t>> sign;           // for every element h: the number of h u, the sign s_h(u)
    vector<int> representative; vector<double> length;               // of the orbits: the number of the smallest configuration, how many configurations they have
    vector<int> column, which;                                       // for every u: its orbit, the element that leads to the representative
    vector<vector<int>> stabiliser;                                  // for every orbit the elements that leave the representative where it is
};
static int permutationSign(uint32_t u, const vector<int>& p, uint32_t& image) {
    int inversions = 0; image = 0;
    for (uint32_t s = u; s; s &= s - 1) { int t = p[__builtin_ctz(s)]; inversions += __builtin_popcount(image >> t); image |= 1u << t; }   // images already placed beyond t
    return inversions & 1 ? -1 : 1;
}
static Configurations configurations(int L, int n, const vector<vector<int>>& group) {
    Configurations c; c.L = L; c.n = n; c.place.assign(1u << L, -1);
    for (uint32_t s = 0; s < (1u << L); s++) if (__builtin_popcount(s) == n) { c.place[s] = c.states.size(); c.states.push_back(s); }
    int m = c.states.size(), g = group.size(); c.move.assign(g, vector<int>(m)); c.sign.assign(g, vector<int8_t>(m)); c.column.assign(m, -1); c.which.assign(m, 0);
    for (int h = 0; h < g; h++) for (int u = 0; u < m; u++) { uint32_t image; c.sign[h][u] = permutationSign(c.states[u], group[h], image); c.move[h][u] = c.place[image]; }
    for (int u = 0; u < m; u++) {
        int smallest = u, by = 0; for (int h = 0; h < g; h++) if (c.move[h][u] < smallest) { smallest = c.move[h][u]; by = h; }
        if (smallest == u) { for (int h = 0; h < g; h++) if (group[h] == [&] { vector<int> e(L); std::iota(e.begin(), e.end(), 0); return e; }()) by = h; c.column[u] = c.representative.size(); c.representative.push_back(u); c.length.push_back(0); }
        else c.column[u] = c.column[smallest];
        c.which[u] = by; c.length[c.column[u]]++;
    }
    c.stabiliser.resize(c.representative.size());
    for (size_t r = 0; r < c.representative.size(); r++) for (int h = 0; h < g; h++) if (c.move[h][c.representative[r]] == c.representative[r]) c.stabiliser[r].push_back(h);
    return c;
}

// The hopping of one spin on its configurations: for every row the columns and the signs, in the order of the directions
struct Hopping { vector<int> start; vector<int> col; vector<int8_t> sgn; int rows, directions; };
static Hopping hopping(const Cluster& cl, const Configurations& c) {
    Hopping t; t.rows = c.states.size(); t.directions = cl.amplitude.size(); t.start.push_back(0);
    vector<vector<Hop>> by(t.directions); for (auto& h : cl.hops) by[h.direction].push_back(h);
    for (int v = 0; v < t.rows; v++) for (int a = 0; a < t.directions; a++) {
        uint32_t s = c.states[v];                                    // <v| c+_to c_from |u>: v has the electron on `to`
        for (auto& h : by[a]) if ((s >> h.to & 1) && !(s >> h.from & 1)) {
            uint32_t rest = s & ~(1u << h.to), u = rest | 1u << h.from; t.col.push_back(c.place[u]); t.sgn.push_back((below(rest, h.to) + below(rest, h.from)) & 1 ? -1 : 1);
        }
        t.start.push_back(t.col.size());
    }
    return t;
}

// ---------- a state: a matrix [rows][columns] in blocks of W columns, real and imaginary parts apart: block, row, (W real parts, W imaginary parts) ----------
struct State {
    int rows = 0, columns = 0, blocks = 0; real* x = nullptr;
    State() {}
    State(int r, int c) : rows(r), columns(c), blocks((c + W - 1) / W) {
        size_t bytes = (size_t)blocks * rows * 2 * W * sizeof(real); bytes = (bytes + (2u << 20) - 1) / (2u << 20) * (2u << 20);
        x = (real*)std::aligned_alloc(2u << 20, bytes); if (!x) { fprintf(stderr, "no memory\n"); exit(1); }
        #pragma omp parallel for schedule(static)
        for (int b = 0; b < blocks; b++) std::memset(block(b), 0, (size_t)rows * 2 * W * sizeof(real));
    }
    State(const State&) = delete; State& operator=(const State&) = delete;
    State(State&& o) { *this = std::move(o); }
    State& operator=(State&& o) { std::swap(x, o.x); rows = o.rows; columns = o.columns; blocks = o.blocks; return *this; }
    ~State() { std::free(x); }
    real* block(int b) const { return x + (size_t)b * rows * 2 * W; }
    real* row(int b, int r) const { return x + ((size_t)b * rows + r) * 2 * W; }
    complex get(int r, int c) const { real* p = row(c / W, r); return {p[c % W], p[c % W + W]}; }
    void set(int r, int c, complex v) { real* p = row(c / W, r); p[c % W] = v.real(); p[c % W + W] = v.imag(); }
};
// sums over a state are done block by block and added in a fixed order: the same numbers at every run
template <class F> static double summed(const State& s, F f) { vector<double> part(s.blocks);
    #pragma omp parallel for schedule(static)
    for (int b = 0; b < s.blocks; b++) part[b] = f(b); return std::accumulate(part.begin(), part.end(), 0.); }
static double norm2(const State& s) { return summed(s, [&](int b) { double t = 0; const real* p = s.block(b); for (int r = 0; r < s.rows; r++, p += 2 * W) { real u = 0; for (int j = 0; j < 2 * W; j++) u += p[j] * p[j]; t += u; } return t; }); }
static void scale(State& s, double f) {
    #pragma omp parallel for schedule(static)
    for (int b = 0; b < s.blocks; b++) { real* p = s.block(b); for (size_t i = 0; i < (size_t)s.rows * 2 * W; i++) p[i] *= (real)f; } }

// ---------- a sector with symmetries, and H on its states ----------
struct Sector {
    const Cluster& cl; vector<vector<int>> group; vector<char> conjugated; vector<complex> chi; Configurations one, two; Hopping t1, t2; double constant;
    vector<vector<int>> inverse;                                                  // [spin][h * orbits + column] = the configuration u with which(u) = h, or -1
    Sector(const Cluster& c, const vector<vector<int>>& g, const vector<char>& k, const vector<complex>& x, int na, int nb) : cl(c), group(g), conjugated(k), chi(x) {
        one = configurations(c.L, na, g); two = configurations(c.L, nb, g); t1 = hopping(c, one); t2 = hopping(c, two);
        constant = c.U / 2 * (c.L - na - nb);                                     // U/2 (n - 1)^2 = U n_up n_down - U n/2 + U/2
        inverse.resize(2);
        for (int s = 0; s < 2; s++) { const Configurations& a = s ? two : one; inverse[s].assign(g.size() * a.representative.size(), -1); for (size_t u = 0; u < a.states.size(); u++) inverse[s][a.which[u] * a.representative.size() + a.column[u]] = u; }
    }
    State state() const { return State(two.states.size(), one.representative.size()); }
    State turnedState() const { return State(one.states.size(), two.representative.size()); }
    // in[configurations of b][orbits of a] -> out[configurations of a][orbits of b] (added to it, or in its place), b and a the two spins
    void turn(const State& in, State& out, const Configurations& a, const Configurations& b, const vector<int>& uOf, bool add) const {
        int g = group.size(), na = a.representative.size(), nb = b.representative.size();
        #pragma omp parallel for schedule(static)
        for (int B = 0; B < out.blocks; B++) {
            if (!add) std::memset(out.block(B), 0, (size_t)out.rows * 2 * W * sizeof(real));
            int wb = std::min(W, nb - B * W);
            for (int h = 0; h < g; h++) {
                const real *src[W]; real gb[W], cr = chi[h].real(), ci = chi[h].imag(), c = conjugated[h] ? -1 : 1; int from[W];
                for (int j = 0; j < wb; j++) { int p = b.representative[B * W + j]; from[j] = b.move[h][p]; gb[j] = std::sqrt(b.length[B * W + j]) * b.sign[h][p]; }
                for (int A = 0; A < in.blocks; A++) {
                    int wa = std::min(W, na - A * W); const int* us = &uOf[(size_t)h * na + A * W]; for (int j = 0; j < wb; j++) src[j] = in.row(A, from[j]);
                    for (int i = 0; i < wa; i++) {
                        int u = us[i]; if (u < 0) continue;
                        real f = a.sign[h][u] / std::sqrt((real)a.length[A * W + i]); real* o = out.row(B, u);
                        for (int j = 0; j < wb; j++) { real re = src[j][i], im = c * src[j][i + W], z = f * gb[j]; o[j] += z * (cr * re - ci * im); o[j + W] += z * (cr * im + ci * re); }
                    }
                }
            }
        }
    }
    // out = t.in, block by block; `each` finishes a block while it is still in the cache
    template <class F> void hop(const Hopping& t, const State& in, State& out, F each) const {
        #pragma omp parallel for schedule(dynamic, 1)
        for (int b = 0; b < in.blocks; b++) {
            const real* q = in.block(b); real* o = out.block(b); const int* col = t.col.data(); const int8_t* sg = t.sgn.data(); const int* st = t.start.data();
            for (int r = 0; r < t.rows; r++, o += 2 * W) {
                alignas(64) real total[2 * W] = {0};
                for (int a = 0; a < t.directions; a++, st++) {
                    alignas(64) real sum[2 * W] = {0};
                    for (int e = st[0]; e < st[1]; e++) { const real* p = q + (size_t)col[e] * 2 * W;
                        if (e + 12 < (int)t.col.size()) __builtin_prefetch(q + (size_t)col[e + 12] * 2 * W);
                        if (sg[e] > 0) for (int j = 0; j < 2 * W; j++) sum[j] += p[j]; else for (int j = 0; j < 2 * W; j++) sum[j] -= p[j]; }
                    real cr = cl.amplitude[a].real(), ci = cl.amplitude[a].imag();
                    for (int j = 0; j < W; j++) { total[j] += cr * sum[j] - ci * sum[j + W]; total[j + W] += cr * sum[j + W] + ci * sum[j]; }
                }
                std::memcpy(o, total, sizeof total);
            }
            each(b);
        }
    }
    // w = H q - beta old  (t1q and t2q are work space)
    void apply(const State& q, State& w, State& a, State& b, const State* old, double beta) const {
        turn(q, a, one, two, inverse[0], false);
        hop(t1, a, b, [](int) {});
        const real u = cl.U, c = constant, be = beta;
        hop(t2, q, w, [&](int k) {
            real* o = w.block(k); const real* p = q.block(k); const real* z = old ? old->block(k) : nullptr; int columns = std::min(W, w.columns - k * W); uint32_t r[W] = {0};
            for (int j = 0; j < columns; j++) r[j] = one.states[one.representative[k * W + j]];
            for (int d = 0; d < w.rows; d++, o += 2 * W, p += 2 * W) {
                real v[W]; uint32_t s = two.states[d]; for (int j = 0; j < W; j++) v[j] = u * __builtin_popcount(s & r[j]) + c;
                for (int j = 0; j < W; j++) { o[j] += v[j] * p[j]; o[j + W] += v[j] * p[j + W]; }
                if (z) { for (int j = 0; j < 2 * W; j++) o[j] -= be * z[j]; z += 2 * W; }
            } });
        turn(b, w, two, one, inverse[1], true);
    }
    // the columns of the orbits that some element leaves where they are must have the symmetry themselves
    void symmetrise(State& s) const {
        #pragma omp parallel for schedule(dynamic, 1)
        for (int c = 0; c < s.columns; c++) { const vector<int>& st = one.stabiliser[c]; if (st.size() < 2) continue;
            int r = one.representative[c]; vector<complex> v(s.rows); for (int h : st) for (int d = 0; d < s.rows; d++) { complex y = s.get(two.move[h][d], c); v[d] += chi[h] * (double)(one.sign[h][r] * two.sign[h][d]) * (conjugated[h] ? std::conj(y) : y) / (double)st.size(); }
            for (int d = 0; d < s.rows; d++) s.set(d, c, v[d]); }        // different columns are different numbers: no conflict between the threads
    }
};

// ---------- Lanczos ----------
// eigenvalues and first components (or a whole vector) of a tridiagonal matrix, by bisection-free implicit QL
static void tridiagonal(vector<double> d, vector<double> e, vector<double>& values, vector<vector<double>>& z, bool all) {
    int n = d.size(); e.resize(n, 0.); int rows = all ? n : 1; z.assign(rows, vector<double>(n, 0.)); for (int i = 0; i < rows; i++) z[i][i] = 1;
    for (int l = 0; l < n; l++) for (int it = 0; it < 200; it++) {
        int m = l; for (; m < n - 1; m++) { double dd = std::fabs(d[m]) + std::fabs(d[m + 1]); if (std::fabs(e[m]) <= 1e-16 * dd) break; } if (m == l) break;
        double g = (d[l + 1] - d[l]) / (2 * e[l]), r = std::hypot(g, 1.); g = d[m] - d[l] + e[l] / (g + (g >= 0 ? r : -r)); double s = 1, c = 1, p = 0; int i;
        for (i = m - 1; i >= l; i--) { double f = s * e[i], b = c * e[i]; e[i + 1] = r = std::hypot(f, g); if (r == 0) { d[i + 1] -= p; e[m] = 0; break; }
            s = f / r; c = g / r; g = d[i + 1] - p; r = (d[i] - g) * s + 2 * c * b; d[i + 1] = g + (p = s * r); g = c * r - b;
            for (int k = 0; k < rows; k++) { f = z[k][i + 1]; z[k][i + 1] = s * z[k][i] + c * f; z[k][i] = c * z[k][i] - s * f; } }
        if (r == 0 && i >= l) continue;
        d[l] -= p; e[l] = g; e[m] = 0;
    }
    values = d;
}
struct Recursion { vector<double> a, b; double residual = 0; };
// from q (destroyed): the tridiagonal matrix; it stops after `steps`, or when the lowest level has a residual below the tolerance. With the components of an eigenvector it sums the state in `sum`.
static Recursion lanczos(const Sector& s, State& q, int steps, double tolerance, const vector<double>* components = nullptr, State* sum = nullptr) {
    Recursion out; State old = s.state(), w = s.state(), a = s.turnedState(), b = s.turnedState(); double beta = 0; scale(q, 1 / std::sqrt(norm2(q)));
    auto add = [&](double f) {
        #pragma omp parallel for schedule(static)
        for (int k = 0; k < q.blocks; k++) { real* o = sum->block(k); const real* p = q.block(k); for (size_t i = 0; i < (size_t)q.rows * 2 * W; i++) o[i] += (real)f * p[i]; } };
    if (sum) add((*components)[0]);
    for (int n = 1;; n++) {
        s.apply(q, w, a, b, n > 1 ? &old : nullptr, beta);
        double alpha = summed(q, [&](int k) { double t = 0; const real *x = q.block(k), *y = w.block(k); for (int r = 0; r < q.rows; r++, x += 2 * W, y += 2 * W) { real u = 0; for (int j = 0; j < 2 * W; j++) u += x[j] * y[j]; t += u; } return t; });
        #pragma omp parallel for schedule(static)
        for (int k = 0; k < q.blocks; k++) { real* y = w.block(k); const real* x = q.block(k); for (size_t i = 0; i < (size_t)q.rows * 2 * W; i++) y[i] -= (real)alpha * x[i]; }
        s.symmetrise(w); out.a.push_back(alpha); beta = std::sqrt(norm2(w)); bool done = n >= steps || beta < 1e-6;
        if (tolerance > 0 && n % 5 == 0) { vector<double> v; vector<vector<double>> z; tridiagonal(out.a, out.b, v, z, true); int low = std::min_element(v.begin(), v.end()) - v.begin(); out.residual = beta * std::fabs(z[n - 1][low]); done = done || out.residual < tolerance; }
        if (done) break;
        out.b.push_back(beta); scale(w, 1 / beta); std::swap(old, q); std::swap(q, w);
        if (sum) add((*components)[n]);
    }
    return out;
}

int main() {
    // ---------- the input ----------
    auto& in = std::cin; Cluster cl; int g, m, na, nb, steps, jobs; double tolerance; std::string label;
    in >> label >> cl.L >> cl.U >> g; cl.group.assign(g, vector<int>(cl.L)); cl.conjugated.resize(g);
    for (int h = 0, k; h < g; h++) { in >> k; cl.conjugated[h] = k; for (int& x : cl.group[h]) in >> x; }      // the group of the ground state, which is even under it: 0 or 1, the permutation
    in >> m; cl.amplitude.resize(m); for (auto& x : cl.amplitude) { double re, im; in >> re >> im; x = {re, im}; }
    in >> m; cl.hops.resize(m); for (auto& h : cl.hops) in >> h.from >> h.to >> h.direction;
    in >> na >> nb >> tolerance >> steps >> jobs;
    double start = now();
    // ---------- the ground state ----------
    double e0; State psi;
    { Sector s(cl, cl.group, cl.conjugated, vector<complex>(g, 1.), na, nb); State q = s.state(); psi = s.state();
      auto fill = [&] { uint64_t x = 88172645463325252ull; for (int b = 0; b < q.blocks; b++) for (int r = 0; r < q.rows; r++) for (int j = 0; j < 2 * W; j++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; q.row(b, r)[j] = b * W + j % W < q.columns ? (double)(x >> 11) / (1ull << 52) - 1 : 0; } s.symmetrise(q); };
      fill(); Recursion r = lanczos(s, q, 600, tolerance); vector<double> v; vector<vector<double>> z; tridiagonal(r.a, r.b, v, z, true); int low = std::min_element(v.begin(), v.end()) - v.begin(); e0 = v[low];
      vector<double> components(v.size()); for (size_t i = 0; i < v.size(); i++) components[i] = z[i][low];
      fill(); lanczos(s, q, v.size(), 0, &components, &psi); scale(psi, 1 / std::sqrt(norm2(psi)));
      printf("{\"label\": \"%s\", \"states\": %zu, \"energy\": %.12g, \"steps\": %zu, \"residual\": %.2g, \"seconds\": %.1f}\n", label.c_str(), (size_t)psi.rows * psi.columns, e0, v.size(), r.residual, now() - start); fflush(stdout); }
    Configurations from = configurations(cl.L, na, cl.group), other = configurations(cl.L, nb, cl.group);
    // ---------- the spectral functions: for each job the coefficients x_i of the mode, sum_i x_i c_i ----------
    for (int job = 0; job < jobs; job++) {
        std::string name; in >> name; vector<complex> x(cl.L); for (auto& c : x) { double re, im; in >> re >> im; c = {re, im}; } double begin = now();
        std::string poles, weights; double total = 0; size_t states = 0;
        for (int side = -1; side <= 1; side += 2) {                               // an electron taken away, c, and one added, c+
            vector<complex> y = x; if (side > 0) for (auto& c : y) c = std::conj(c);
            // the elements of the group that multiply the mode by a phase, and the phases
            vector<vector<int>> group; vector<complex> chi; vector<char> conjugated;
            for (int h = 0; h < g; h++) {
                auto image = [&](int i) { return cl.conjugated[h] ? std::conj(y[i]) : y[i]; };        // h (sum_i y_i c_i) h^-1 = sum_i image(i) c_h(i) = f sum_i y_i c_i
                complex f = image(0) / y[cl.group[h][0]]; bool same = true;
                for (int i = 0; i < cl.L; i++) same = same && std::abs(image(i) - f * y[cl.group[h][i]]) < 1e-9;
                // psi(u, d) = f s s psi(h u, h d) for a unitary element; for an antiunitary one the whole right-hand side is conjugated, and so is the phase
                if (same) { group.push_back(cl.group[h]); chi.push_back(cl.conjugated[h] ? std::conj(f) : f); conjugated.push_back(cl.conjugated[h]); }
            }
            Sector s(cl, group, conjugated, chi, na + side, nb); State q = s.state(); states = (size_t)q.rows * q.columns;
            #pragma omp parallel for schedule(dynamic, 1)
            for (int c = 0; c < q.columns; c++) { uint32_t r = s.one.states[s.one.representative[c]]; vector<complex> v(q.rows);
                for (int i = 0; i < cl.L; i++) if ((int)(r >> i & 1) == (side > 0)) { int u = from.place[r ^ 1u << i], h = from.which[u], col = from.column[u]; complex f = y[i] * (double)((below(r, i) & 1 ? -1 : 1) * from.sign[h][u]) * std::sqrt(s.one.length[c] / from.length[col]);
                    for (int d = 0; d < q.rows; d++) { complex z = psi.get(other.move[h][d], col); v[d] += f * (double)other.sign[h][d] * (cl.conjugated[h] ? std::conj(z) : z); } }
                for (int d = 0; d < q.rows; d++) q.set(d, c, v[d]); }
            s.symmetrise(q); double n = norm2(q); total += n; if (n < 1e-10) continue;
            Recursion r = lanczos(s, q, steps, 0); vector<double> v; vector<vector<double>> z; tridiagonal(r.a, r.b, v, z, false); char t[64];
            for (size_t i = 0; i < v.size(); i++) { snprintf(t, 64, "%s%.9g", poles.empty() ? "" : ", ", side * (v[i] - e0)); poles += t; snprintf(t, 64, "%s%.6g", weights.empty() ? "" : ", ", n * z[0][i] * z[0][i]); weights += t; }
        }
        printf("{\"name\": \"%s\", \"states\": %zu, \"seconds\": %.1f, \"energy\": %.12g, \"weight\": %.8g, \"poles\": [%s], \"weights\": [%s]}\n", name.c_str(), states, now() - begin, e0, total, poles.c_str(), weights.c_str()); fflush(stdout);
    }
}
