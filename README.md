# Packages for theoretical physics

Three packages for theoretical physics, in the Wolfram Language. Each one is a paclet, installed with one line. Its site opens with a list
of what one gets, with an example for each entry, and has guides that take one task at a time; the showcase goes through the physics, the
manual describes every function, a guided tour is a notebook to run. They are written by Nazzareno Africani (SISSA, Trieste) and are free
software. The [website](https://n4sd4q.github.io/) shows a result of each. They work together too: [a guide](https://n4sd4q.github.io/FunctionalDiagrams/guides/from-diagrams-to-numbers.html) derives the self-energy of a
conserving approximation with FunctionalDiagrams, sums its diagrams with Summa, and compares the result with the exact one of FermiWick.

## FunctionalDiagrams

Feynman diagrams for condensed-matter theory, from functional derivatives, to the order one asks for: the self-energy, the irreducible vertex
and the response functions of a model, *GW* and the kernel of the Bethe–Salpeter equation, the channels of the vertex, phonons, pairing,
disorder; the sums over the Matsubara frequencies, and the pictures for a paper. φ⁴ theory and QED at one loop are treated too.

[Website](https://n4sd4q.github.io/FunctionalDiagrams/) ·
[Showcase](https://n4sd4q.github.io/FunctionalDiagrams/Showcase/FunctionalDiagrams_Showcase.pdf) ·
[Manual](https://n4sd4q.github.io/FunctionalDiagrams/manual/) ·
[Functions](https://n4sd4q.github.io/FunctionalDiagrams/guides/functions.html) ·
[Repository](https://github.com/n4sd4q/FunctionalDiagrams)

## FermiWick

Mean field, effective Hamiltonians and spectra of fermion models: Wick's theorem in a Gaussian state declared by its symmetries, the
Hartree–Fock–Bogoliubov mean field, the Schrieffer–Wolff transformation, with its result written with spin operators, Gutzwiller projectors,
and the exact diagonalisation of a cluster in its symmetry sectors.

[Website](https://n4sd4q.github.io/FermiWick/) ·
[Showcase](https://n4sd4q.github.io/FermiWick/Showcase/FermiWick_Showcase.pdf) ·
[Manual](https://n4sd4q.github.io/FermiWick/manual/) ·
[Functions](https://n4sd4q.github.io/FermiWick/guides/functions.html) ·
[Repository](https://github.com/n4sd4q/FermiWick)

## Summa

Einstein summation: a sum over indices as it stands in a formula, typed as a string in the syntax of `numpy.einsum`. An index may be
shared by any number of tensors, the entries can be symbols, the order of the contractions is chosen from the dimensions, and the network can be drawn.

[Website](https://n4sd4q.github.io/Summa/) ·
[Showcase](https://n4sd4q.github.io/Summa/Showcase/Summa_Showcase.pdf) ·
[Manual](https://n4sd4q.github.io/Summa/manual/) ·
[Functions](https://n4sd4q.github.io/Summa/guides/functions.html) ·
[Repository](https://github.com/n4sd4q/Summa)

## This repository

It holds the website, <https://n4sd4q.github.io/>, and the look that the packages share.

The sites are made in [`design/layouts/`](design/layouts): the words and the examples of each front page, six layouts in which they can be set, the pages of the
documentation. `python3 design/layouts/publish.py --publish` writes `index.html` and `404.html` here, and `index.html`, `404.html`, `guides/` and `manual/` in the repositories of the packages, which it looks
for next to this one. The same layouts serve for other projects: see their [README](design/layouts/README.md).

The other files of [`design/`](design) are for the documents and the pictures; each package keeps a copy of those that it uses, so that a change here never breaks a package:

| File | |
|---|---|
| [`n4sd4q.sty`](design/n4sd4q.sty), [`n4sd4q-palette.tex`](design/n4sd4q-palette.tex) | the LaTeX style of the manuals and of the showcases |
| [`palette.json`](design/palette.json) | the colours of each package, for the documents and the pictures |
| [`readme_pictures.py`](design/readme_pictures.py), [`readme_pictures.wl`](design/readme_pictures.wl) | the pictures of a README, drawn by its own code |
| [`family_video.py`](design/family_video.py) | the demo video of a package: the session of its README, as a notebook that writes itself, set by [`family_site.py`](design/family_site.py), [`family.css`](design/family.css) and [`fonts.css`](design/fonts.css) |
| [`check_math.py`](design/check_math.py) | whether GitHub reads every formula of a README or of a guide |
| [`check_consistency.py`](design/check_consistency.py), [`pdf_sources.sh`](design/pdf_sources.sh) | copied in the packages: one version everywhere, links that lead somewhere, PDFs made from the sources that are there |
| [`make_fonts.py`](design/make_fonts.py), [`copy_to_packages.sh`](design/copy_to_packages.sh) | the typefaces of the video; the copies in the packages |

## License

The website and the design files are free software, under the [GNU General Public License, version 3 or later](LICENSE), like the
packages. To cite a package, see its `CITATION.cff`.
