# Layouts

Six layouts for the front page of a package, a project or a paper, and one for its documentation. The content is written once, in a text file with the formulas
in LaTeX; one command sets it in any of them. Every page is a single HTML file that loads nothing from elsewhere: it opens with a double click and can be put on
any server (GitHub Pages, a university page).

They were made in December 2026 for the sites of three Mathematica packages, Summa, FermiWick and FunctionalDiagrams, whose contents are here as examples.

| Layout | Character | Good for |
|---|---|---|
| `exhibition` (mostra) | the name very large on a dark opening, then a room across the window for every example, with the line that one types on a slab | few strong examples, a page that is remembered |
| `magazine` (rivista) | white pages with blocks of colour, serif titles, examples in pairs, a table of contents in the opening | many examples of different kinds, a page to read |
| `magazine_stage` (rivista con palco) | the look of `magazine`, with one example at a time beside a list of what one gets and of the examples that show it; what the package does and the installation follow at once. The published pages | many examples, when the reader must find soon what the package is for |
| `night` (notturno) | black opening, the examples on a bench with a tab for each, light sections below | many short examples of the same kind |
| `bench` (banco) | the night layout in daylight | the same, when black is too heavy |
| `notebook` (bianco) | a notebook on paper: one column, almost no colour | a plain page, notes, something to print |
| `docs` | white pages for reading, with an index on the side and a search | guides, manual and reference, next to any front page |

`python3 build.py all` writes the pages of the three examples in every layout, `pages/LAYOUT/NAME.html`: open them to choose.

## Making a page

```sh
python3 build.py                                    # the list of the layouts
python3 build.py exhibition content/summa           # pages/exhibition/summa.html
python3 build.py magazine my_folder -o index.html   # a page of your own
```

`my_folder` has `content.toml`, `logo.svg` and `figures/`. Start from a copy of `content/summa/`. It needs Python 3.11 or later, and for the formulas a TeX Live with
`pdflatex` and `pdftocairo`; a formula is typeset the first time and kept in `figures/formulas/`.

### What a content says

- `name`, `title` (the claim), `lead` (two sentences), `about` (the author), `url`, `repository`.
- `[colours]`: `main` is the colour of the page, `tint` its light companion; `deep` and `night` are dark grounds, `bright` and `slab` stand on them, `paper`, `ink` and `line`
  are for the light sections.
- `[opening]` and `[[examples]]`: `formula` (LaTeX), `code` (the line that one types), `result` (the name of a figure, or LaTeX between dollars), `title` and `text`; if wanted a
  `number` with its `unit`, a `label` for the result when it is not simply "Result", the same result arranged for a phone (`narrow`), the complete input in `whole` (it opens with a click, with a button to copy it) and a
  `check` for it.
- For `magazine_stage`: in the opening and in every example `task` (what one gets from the package in a case like this, at most 34 characters) and `short` (the name of the example, at most 30), the two columns of
  the list on the cover; `contents = ["What you get", "An example"]` are the words above them.
- `[[sections]]`: `kind` is `terms` (names and explanations), `table` (expressions and meanings), `columns` (a piece of code, a picture, a sentence) or `prose`.
- `[[documents]]`, `[install]`, `[[family]]` (the related sites, each with its colour and logo), `[alt]` (what a figure shows, for those who do not see it).
- `[sources]`, for a package whose documentation is made here too: its repository, the folder of its guides, its kernel, its manual; `[manual]`: what its first page says (`lead`), whether it
  is a single page (`whole`), the sections that serve only on paper (`leave`). In `[[documents]]`, `{pages}` is the number of pages of the PDF.
- A file `macros.tex` beside `content.toml` can define commands for the formulas: a cluster of sites, a Feynman diagram inside a line.
- The texts have *italic*, **bold**, `code`, ^superscript^, ~subscript~ and [links](address).

The compositions and the sizes follow from the content. When one example needs something else, `fit` says it for one layout only, for instance `fit.night.most = 1.8`; what can be
asked is written at the top of each layout.

### Figures

`figures/NAME.svg` is a drawing in one ink, which takes the colour of the text (Feynman diagrams, schemes); `figures/dark/` and `figures/light/` have the two versions of a picture
with colours of its own; `.png`, `.jpg` and `.webp` work too. `typeset.py` makes them from LaTeX or TikZ in the letters of the page: see `content/*/make_figures.py`.

## Checking the examples

`content/check_examples.py NAME` runs in Mathematica the complete input of every example, exactly as the page shows it, and its `check`, with
the packages of the repositories next to this one, or the installed ones.

## Whole sites

```sh
python3 publish.py                    # everything in site/, to be looked at: the page that gathers the packages, and for each one its front page, guides, manual, functions
python3 publish.py --publish          # the same in the repositories of the packages (index.html, 404.html, guides/ and manual/), which are folders next to that of this one
python3 publish.py --check            # are the published pages what their sources give?
```

`--layout magazine` uses another layout; the one that is published is `LAYOUT`, at the top of `publish.py`. For the documentation alone:

```sh
python3 docs.py content/fermiwick REPOSITORY -o OUT
```

It writes three things, each from a source that has another use too, so that nothing is written twice:

- the guides, `OUT/guides/`, from a folder of Markdown pages that can also be read on GitHub; its `README.md` lists them in groups;
- the manual, `OUT/manual/`, from the LaTeX source of its PDF and the examples computed for it: one page for each section, or a single page. `latex.py` reads the commands that the manuals
  use, listed at its beginning, and stops at one that it does not know;
- the functions, `OUT/guides/functions.html`, from the usage messages of a Mathematica package, each with its first example in the manual and the way to its entry there.

A search covers all of them. The formulas and the diagrams are set by LaTeX in the letters of the text (`formulas.py`) and kept with the content, so that only the new ones are typeset; a page
draws each letter once. A package with a long showcase in PDF can have a page with its chapters (`[showcase]` in `content.toml`).

## Files

| | |
|---|---|
| `build.py` | the command, and the list of the layouts |
| `kit.py` | what the layouts share: content, figures, typefaces, the sections that every page has |
| `night.py`, `night.css`, ... | one module and one stylesheet for each layout; `bench.py` is the night one with other colours |
| `docs.py`, `docs.css`, `markdown.py`, `latex.py`, `formulas.py`, `usage.py`, `manual.py` | the documentation pages: the guides, the manual, their formulas, the usage messages, the examples of the manual |
| `hub.py`, `hub.css`, `content/hub.toml` | the page that gathers several packages: a band for each, in its colours, with its first example |
| `social.py` | the picture shown for a link to a package, made from its content |
| `publish.py`, `check_links.py` | the whole sites, and whether every link leads somewhere |
| `typeset.py` | LaTeX to SVG |
| `content/` | the three examples, and `check_examples.py` |
| `fonts/` | the typefaces (free licenses, see `LICENSES.md`), and the script that prepares them |

A new layout is a module with a function `build(page)` that returns the HTML, a stylesheet, and a line in `build.py`. It composes the opening and the examples; the other sections come
from `kit` and only need their style.
