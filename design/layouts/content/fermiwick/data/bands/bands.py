"""Gathers the results of spectral.py in the file that the figure reads, ../bands.json, and prints what the page says of them.

    python3 bands.py [--results FOLDER] [-o FILE]

One entry for each momentum: k in units of pi/16, the energy of the ground state for its twist, the poles (in units of t, from the Fermi energy at half filling) and their weights."""
import argparse
import json
from math import pi
from pathlib import Path

import numpy as np

import spectral

HERE = Path(__file__).resolve().parent
ETA, ENERGY = 0.15, np.linspace(-9, 9, 1801)


def curve(m):
    """A(k, w): every pole a Lorentzian."""
    return (np.array(m["weights"]) * ETA / pi / ((ENERGY[:, None] - np.array(m["poles"])) ** 2 + ETA ** 2)).sum(1)


def images(k):
    """How many momenta of the mesh are equivalent to k by the symmetries of the square."""
    x, y = k
    return len({(a % 32, b % 32) for s in (1, -1) for t in (1, -1) for a, b in ((s * x, t * y), (t * y, s * x))})


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--results", type=Path, default=HERE / "results")
    a.add_argument("-o", "--output", type=Path, default=HERE.parent / "bands.json")
    o = a.parse_args()
    entries = []
    for k in sorted(set(spectral.path + spectral.mesh)):
        d = json.loads((o.results / ("k_%02d_%02d.json" % k)).read_text(encoding="utf-8"))
        assert abs(sum(d["weights"]) - 1) < 1e-4, k                       # the sum rule: the weights of c and of its conjugate add up to one
        kept = [(round(p, 5), round(w, 7)) for p, w in zip(d["poles"], d["weights"]) if w > 5e-7]
        entries.append({"k": list(k), "twist": d["twist"], "energy": round(d["energy"], 6), "poles": [p for p, _ in kept], "weights": [w for _, w in kept]})
    o.output.write_text("[" + ",\n".join(json.dumps(e, separators=(",", ":")) for e in entries) + "]\n", encoding="utf-8")
    print("%s: %d momenta, %d kB" % (o.output.name, len(entries), o.output.stat().st_size // 1000))

    levels = {tuple(e["k"]): e for e in entries}; curves = {k: curve(e) for k, e in levels.items()}
    print("energy of the ground state for each twist:", ", ".join("%s %.5f" % (t, e) for t, e in sorted({(tuple(e["twist"]), e["energy"]) for e in entries})))
    near = np.abs(ENERGY) < 4                                             # the peaks next to the gap
    for side, name in ((-1, "highest occupied"), (1, "lowest empty")):
        part = near & (ENERGY * side > 0)
        found = {k: ENERGY[part][curves[k][part].argmax()] for k in spectral.path}
        best = max(found, key=lambda k: -side * found[k])
        print("%s peak: %.2f t at k = (%g, %g) pi; at X %.2f, at (pi/2, pi/2) %.2f" % (name, found[best], best[0] / 16, best[1] / 16, found[16, 0], found[8, 8]))
    first = lambda k, side: min((p for p, w in zip(levels[k]["poles"], levels[k]["weights"]) if p * side > 0 and w > 0.01), key=abs)
    for side, name in ((-1, "highest occupied"), (1, "lowest empty")):
        level = {k: first(k, side) for k in levels}; best = min(level, key=lambda k: abs(level[k]))
        print("%s level with a weight of more than one per cent, all the momenta: %.3f t at k = (%g, %g) pi" % (name, level[best], best[0] / 16, best[1] / 16))
    dos = sum(images(k) * curves[k] for k in spectral.mesh) / sum(map(images, spectral.mesh))
    print("density of states: total %.4f, occupied %.4f (the tails of the Lorentzians beyond 9 t are missing); weight below zero %.6f"
          % (np.trapezoid(dos, ENERGY), np.trapezoid(dos[ENERGY <= 0], ENERGY[ENERGY <= 0]),
             sum(images(k) * sum(w for p, w in zip(levels[k]["poles"], levels[k]["weights"]) if p < 0) for k in spectral.mesh) / 256))


if __name__ == "__main__":
    main()
