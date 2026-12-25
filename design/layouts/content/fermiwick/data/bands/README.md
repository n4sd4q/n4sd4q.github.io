# The spectral function of the opening

The numbers of the figure at the opening of the page of FermiWick: the half-filled Hubbard model on 4 × 4 sites, U = 8t, t′ = −0.3t, with twisted boundary conditions, at 69 momenta.

The page shows how one gets them with the package: `LehmannGreen` in a `FockSector` with the translations, one momentum after the other. The largest states have ten million components, and on
a desktop the whole loop takes several hours. The program here does the same recursion for this model only, in half an hour, and is checked against the package.

| File | |
|---|---|
| `hubbard_lehmann.cpp` | ground state and one-particle spectral function of a Hubbard cluster, by the Lanczos recursion with the symmetries; the comments at its head explain the method |
| `spectral.py` | runs it for the ten twists that serve, and writes one file for each momentum in `results/`; it can be stopped and resumed |
| `bands.py` | gathers the results in `../bands.json`, the file that `../../make_figures.py` reads, and prints what the page says of them |
| `check_ring.py` | the program against FermiWick on a ring of eight sites, with a twist |

```sh
g++ -O3 -march=native -ffast-math -fopenmp -o hubbard_lehmann hubbard_lehmann.cpp
python3 spectral.py --threads 4 --steps 160          # half an hour on four cores, one GB of memory
python3 bands.py && python3 ../../make_figures.py
```

## What makes it fast

- One symmetry more. A twist breaks the inversion, but the inversion followed by the complex conjugation is always a symmetry: with it a state of 10 353 252 components has half of them.
- The state is a matrix, the configurations of one spin along the rows and those of the other along the columns. It is stored in blocks of 16 columns, which stay in the cache while the electrons of
  one spin hop; those of the other spin hop in the same way after the two spins have been exchanged, small squares at a time.
- The hops of a row are summed direction by direction: a product with the amplitude for each direction, additions for the rest.
- Single precision. The energy of the ground state changes in the seventh digit, the spectral function by less than the lines of the figure.

## Checks

- On the ring of eight sites all the momenta agree with FermiWick to 10⁻⁶, with and without the symmetry that has the conjugation (`check_ring.py`).
- On 4 × 4 sites the complete input of the page, with FermiWick, gives the same curve (`python3 ../../../check_examples.py fermiwick opening`).
- 160 steps of the recursion: with a broadening of 0.15t the curves differ from those of 320 steps by less than one per cent of their maximum.
