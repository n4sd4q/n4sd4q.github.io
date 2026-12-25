"""The spectral function of the Hubbard model on 4 x 4 sites at half filling, U = 8 t, t' = -0.3 t, with twisted boundary conditions, by hubbard_lehmann.cpp.

    python3 spectral.py [--results FOLDER] [--program FILE] [--threads 4] [--steps 120] [--twist 4,2 ...] [--only 16,8 ...]

A twist theta gives the momenta k = q + theta, q = 2 pi/4 (n1, n2). By the symmetries of the square k and the twist can be brought to 0 <= theta_y <= theta_x <= pi/4: ten twists, and as many ground states,
for the 69 momenta that serve, the path Gamma - X - M - Gamma in steps of pi/16 and a mesh of 16 x 16 momenta for the density of states (45 up to symmetry). Momenta are integers in units of pi/16.
One file for each momentum, k_NN_MM.json, written as soon as it is ready; those that exist are not computed again, so that the calculation can be stopped and resumed."""
import argparse
import cmath
import json
import os
import subprocess
import sys
from math import pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
L, U, T2 = 4, 8.0, -0.3
SITES = [(x, y) for x in range(L) for y in range(L)]
number = {r: i for i, r in enumerate(SITES)}

path = [(n, 0) for n in range(17)] + [(16, n) for n in range(1, 17)] + [(n, n) for n in range(15, 0, -1)]
mesh = [(n, m) for n in range(0, 17, 2) for m in range(0, n + 1, 2)]


def canonical(k):
    """The equivalent momentum q + theta with 0 <= theta_y <= theta_x <= 4: (q in units of pi/2, theta in units of pi/16)."""
    theta = [(x + 3) % 8 - 3 for x in k]
    turned = [x if t >= 0 else -x for x, t in zip(k, theta)]
    theta = [abs(t) for t in theta]
    if theta[1] > theta[0]:
        turned.reverse(); theta.reverse()
    return tuple((a - b) // 8 % L for a, b in zip(turned, theta)), tuple(theta)


def group(theta, conjugation=True):
    """The translations and the reflections that the twist leaves, with their products; the identity first. Each with 0, or 1 if it comes with the complex conjugation."""
    generators = [lambda x, y: (x + 1, y), lambda x, y: (x, y + 1)]
    if theta[1] == 0:
        generators.append(lambda x, y: (x, -y))
    if theta[0] == theta[1]:
        generators.append(lambda x, y: (y, x))
    generators = [tuple(number[tuple(c % L for c in g(*r))] for r in SITES) for g in generators]
    identity = tuple(range(L * L)); found = {identity}; new = [identity]
    while new:
        new = list({tuple(g[i] for i in p) for p in new for g in generators} - found); found.update(new)
    unitary = [identity] + sorted(found - {identity})
    if not conjugation:
        return [(0, p) for p in unitary]
    # the inversion with the complex conjugation is a symmetry for every twist
    inversion = tuple(number[(-x % L, -y % L)] for x, y in SITES)
    return [(0, p) for p in unitary] + [(1, tuple(inversion[i] for i in p)) for p in unitary]


def text(theta, jobs, steps, tolerance):
    """The input of the program for a twist: the cluster, the ground state, the modes."""
    angle = [pi / 16 * t for t in theta]
    directions = [((dx, dy), t) for dx, dy, t in ((1, 0, 1.0), (0, 1, 1.0), (-1, 0, 1.0), (0, -1, 1.0), (1, 1, T2), (-1, -1, T2), (1, -1, T2), (-1, 1, T2))]
    g = group(theta)
    out = ["twist_%d_%d %d %r %d" % (*theta, L * L, U, len(g))] + ["%d " % k + " ".join(map(str, p)) for k, p in g]
    out.append(str(len(directions)))
    for (dx, dy), t in directions:
        z = -t * cmath.exp(-1j * (angle[0] * dx + angle[1] * dy)); out.append("%.17g %.17g" % (z.real, z.imag))
    hops = [(number[r], number[((r[0] + dx) % L, (r[1] + dy) % L)], a) for a, ((dx, dy), _) in enumerate(directions) for r in SITES]
    out.append(str(len(hops))); out += ["%d %d %d" % h for h in hops]
    out.append("%d %d %g %d %d" % (L * L // 2, L * L // 2, tolerance, steps, len(jobs)))
    for k, q in jobs:                                               # c_q = sum_r exp(-i q.r) c_r / 4
        c = [cmath.exp(-2j * pi * (q[0] * x + q[1] * y) / L) / L for x, y in SITES]
        out.append("k_%02d_%02d " % k + " ".join("%.17g %.17g" % (z.real, z.imag) for z in c))
    return "\n".join(out) + "\n"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--results", type=Path, default=HERE / "results")
    a.add_argument("--program", default=str(HERE / "hubbard_lehmann"))
    a.add_argument("--threads", type=int, default=4)
    a.add_argument("--steps", type=int, default=120, help="of the recursion for each spectral function")
    a.add_argument("--tolerance", type=float, default=2e-5, help="residual of the ground state")
    pair = lambda s: tuple(map(int, s.split(",")))
    a.add_argument("--twist", type=pair, nargs="*"); a.add_argument("--only", type=pair, nargs="*")
    o = a.parse_args()
    o.results.mkdir(parents=True, exist_ok=True)
    tasks = {}
    for k in dict.fromkeys(path + mesh):
        q, theta = canonical(k)
        if (not o.only or k in o.only) and (not o.twist or theta in o.twist) and not (o.results / ("k_%02d_%02d.json" % k)).exists():
            tasks.setdefault(theta, []).append((k, q))
    for theta, jobs in sorted(tasks.items()):
        run = subprocess.Popen([o.program], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=dict(os.environ, OMP_NUM_THREADS=str(o.threads), OMP_PROC_BIND="true"))
        run.stdin.write(text(theta, jobs, o.steps, o.tolerance)); run.stdin.close()
        for line in run.stdout:
            r = json.loads(line)
            if "label" in r:
                print("twist %s pi/16: %d states, E0 = %.8f after %d steps (residual %.1e), %.1f s" % (theta, r["states"], r["energy"], r["steps"], r["residual"], r["seconds"]), flush=True); continue
            k = tuple(map(int, r["name"].split("_")[1:]))
            new = o.results / (r["name"] + ".json"); part = new.with_suffix(".part")
            part.write_text(json.dumps({"k": k, "twist": theta, "energy": r["energy"], "poles": r["poles"], "weights": r["weights"]}), encoding="utf-8"); part.rename(new)
            print("  k = %s: %d states, weight %.6f, %.1f s" % (k, r["states"], r["weight"], r["seconds"]), flush=True)
        if run.wait():
            sys.exit("the program stopped")


if __name__ == "__main__":
    main()
