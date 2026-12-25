"""hubbard_lehmann.cpp against FermiWick, where every level can be computed: a ring of eight sites at half filling with hopping to first and second neighbours, a twist, and all the momenta.

    python3 check_ring.py PROGRAM          (it writes check_ring.wl, runs it, and prints the largest difference of the spectral functions; about a minute)"""
import cmath
import json
import subprocess
import sys
from math import pi
from pathlib import Path

HERE = Path(__file__).resolve().parent
L, U, T2, TWIST, ETA = 8, 6.0, -0.3, 0.27, 0.15
OMEGA = [-9 + 0.05 * i for i in range(361)]


def program(file, conjugation=True):
    translations = [tuple((i + a) % L for i in range(L)) for a in range(L)]
    group = [(0, p) for p in translations] + ([(1, tuple((-i + a) % L for i in range(L))) for a in range(L)] if conjugation else [])
    steps = [(1, 1.0), (-1, 1.0), (2, T2), (-2, T2)]
    out = ["ring %d %r %d" % (L, U, len(group))] + ["%d %s" % (k, " ".join(map(str, p))) for k, p in group] + [str(len(steps))]
    out += ["%.17g %.17g" % ((z := -t * cmath.exp(-1j * TWIST * a)).real, z.imag) for a, t in steps]
    out += [str(L * len(steps))] + ["%d %d %d" % (i, (i + a) % L, d) for d, (a, _) in enumerate(steps) for i in range(L)]
    out.append("%d %d 1e-6 200 %d" % (L // 2, L // 2, L))
    for q in range(L):
        out.append("q%d " % q + " ".join("%.17g %.17g" % ((z := cmath.exp(-2j * pi * q * i / L) / L ** 0.5).real, z.imag) for i in range(L)))
    lines = [json.loads(x) for x in subprocess.run([file], input="\n".join(out) + "\n", capture_output=True, text=True, check=True).stdout.splitlines()]
    curves = [[sum(w * ETA / pi / ((x - p) ** 2 + ETA ** 2) for p, w in zip(r["poles"], r["weights"])) for x in OMEGA] for r in lines[1:]]
    return lines[0]["energy"], curves


WL = r'''PacletDirectoryLoad["%s"]; Needs["FermiWick`"];
L = 8; h = PlusHC[Sum[-E^(-I %r a[[1]]) a[[2]] cDag[Mod[i + a[[1]], L], s] ** c[i, s], {i, 0, L - 1}, {a, {{1, 1.}, {2, %r}}}, {s, $Spins}]] + %r/2 Sum[(nTotOp[i] - 1)^2, {i, 0, L - 1}];
sector = FockSector[FockSpace[Range[0, L - 1]], "N" -> L, "Sz" -> 0, "Symmetries" -> {(Mod[# + 1, L] &) -> 1}];
g = Table[LehmannGreen[h, sector, {Sum[E^(-2. Pi I q i/L) c[i, SpinUp], {i, 0, L - 1}]/Sqrt[1. L]}, "Steps" -> 400], {q, 0, L - 1}];
Export["%s", {g[[1]]["GroundEnergy"], Table[SpectralFunction[x, Range[-9., 9., 0.05], %r], {x, g}]}, "JSON", "Compact" -> True];
'''
if __name__ == "__main__":
    answer = Path("/tmp/check_ring.json"); script = HERE / "check_ring.wl"
    script.write_text(WL % (HERE.parents[6] / "FermiWick/FermiWick", TWIST, T2, U, answer, ETA), encoding="utf-8")
    subprocess.run(["wolfram", "-script", str(script)], check=True); script.unlink()
    e, reference = json.loads(answer.read_text()); answer.unlink()
    flat = lambda c: [x[0] if isinstance(x, list) else x for x in c]
    for conjugation in (False, True):
        energy, curves = program(sys.argv[1], conjugation)
        print("with the antiunitary symmetry:" if conjugation else "translations alone:", "E0 = %.8f (FermiWick %.8f)," % (energy, e), "largest difference of A(k, w) for each momentum:",
              " ".join("%.1e" % max(abs(x - y) for x, y in zip(flat(a), b)) for a, b in zip(reference, curves)), " maximum of A %.2f" % max(map(max, curves)))
