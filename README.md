<img src="logos/Hub_badge.svg" align="right" width="88" alt="The mark of the packages: a plaquette of four sites, hoppings along the sides and an interaction along a diagonal">

# Packages for theoretical physics

Three packages for quantum field theory and many-body physics, in the Wolfram Language. Each one is a paclet, installed with one
line; its showcase goes through the physics, its manual describes every function, a guided tour is a notebook to run. They are
written by Nazzareno Africani (SISSA, Trieste) and are free software. The [website](https://n4sd4q.github.io/) shows a result of
each.

## FunctionalDiagrams

Feynman diagrams from functional derivatives: perturbation theory and effective actions as one does them on paper. The
Luttinger–Ward functional and its derivatives, the parquet and Hedin's equations, Matsubara sums, dimensional regularization and
one-loop QED, with every diagram drawn.

[Website](https://n4sd4q.github.io/FunctionalDiagrams/) ·
[Showcase](https://n4sd4q.github.io/FunctionalDiagrams/Showcase/FunctionalDiagrams_Showcase.pdf) ·
[Manual](https://n4sd4q.github.io/FunctionalDiagrams/Documentation/FunctionalDiagrams_Manual.pdf) ·
[Functions](https://n4sd4q.github.io/FunctionalDiagrams/functions.html) ·
[Repository](https://github.com/n4sd4q/FunctionalDiagrams)

## FermiWick

Fermion operators, as symbols and as matrices: normal order with spins and densities recognized, Wick's theorem in a Gaussian
state declared by its symmetries, the mean field of an operator of any order, Gutzwiller projectors, and the exact matrix of the
same expression, to solve a small cluster.

[Website](https://n4sd4q.github.io/FermiWick/) ·
[Showcase](https://n4sd4q.github.io/FermiWick/Showcase/FermiWick_Showcase.pdf) ·
[Manual](https://n4sd4q.github.io/FermiWick/Documentation/FermiWick_Manual.pdf) ·
[Functions](https://n4sd4q.github.io/FermiWick/functions.html) ·
[Repository](https://github.com/n4sd4q/FermiWick)

## Summa

Fast Einstein summation: tensor contractions with the syntax of `numpy.einsum`. The order of the contractions and the way of
doing each are chosen for you, an index may be shared by any number of tensors, and the tensor network is drawn.

[Website](https://n4sd4q.github.io/Summa/) ·
[Showcase](https://n4sd4q.github.io/Summa/Showcase/Summa_Showcase.pdf) ·
[Manual](https://n4sd4q.github.io/Summa/Documentation/Summa_Manual.pdf) ·
[Functions](https://n4sd4q.github.io/Summa/functions.html) ·
[Repository](https://github.com/n4sd4q/Summa)

## This repository

It holds the website, <https://n4sd4q.github.io/>, and the look that the packages share. `index.html` is written by
`design/make_hub.py` from this page and from the repositories of the packages, which it reads next to this one.

Every page and every document reads as a notebook on paper: one typeface for the text, the Palatino of the formulas, and one for
the code; one left edge, with the labels of the cells in the margin; one colour for each package, on a white page and, lighter, on a
dark one. Each package keeps a copy of the files of [`design/`](design) that it uses, so that a change here never breaks a package:

| File | |
|---|---|
| [`palette.json`](design/palette.json) | the colours of each package |
| [`family_site.py`](design/family_site.py), [`family.css`](design/family.css), [`fonts.css`](design/fonts.css) | the website of a package, written from its README |
| [`family_video.py`](design/family_video.py) | the demo video of a package: the session of its README, as a notebook that writes itself |
| [`readme_pictures.py`](design/readme_pictures.py), [`readme_pictures.wl`](design/readme_pictures.wl) | the pictures of a README, drawn by its own code |
| [`n4sd4q.sty`](design/n4sd4q.sty), [`n4sd4q-palette.tex`](design/n4sd4q-palette.tex) | the LaTeX style of the manuals and of the showcases |
| [`check_math.py`](design/check_math.py) | whether GitHub reads every formula of a README or of a page of a wiki |
| [`make_fonts.py`](design/make_fonts.py), [`copy_to_packages.sh`](design/copy_to_packages.sh) | the typefaces of the pages; the copies in the packages |

## License

The website and the design files are free software, under the [GNU General Public License, version 3 or later](LICENSE), as the
packages. To cite a package, see its `CITATION.cff`.
