"""The examples of a manual written in LaTeX, for the list of the functions of the site: which one belongs to which function, its code and what it gave.

The manual is that of the packages by the same author: an entry is \\fnentry{Name, Name}{...} or \\begin{function}{Name}, and under it \\example{x} (or \\excode{x}) shows
examples/x.wl, the code, with its output beside it: x.tex a formula, x.txt a text, x.pdf a picture, x_pictures.tex some diagrams in TikZ. The examples of a manual run one
after the other; here an example stands alone, so what it needs from the earlier ones is written before it."""
import re
from pathlib import Path

ENTRY = re.compile(r"\\fnentry\{((?:[^{}]|\{[^{}]*\})*)\}|\\begin\{function\}\{([^}]*)\}|\\(?:sub)*section\{|\\(?:example|excode)\{(\w+)\}")
NAME = r"\$?[^\W\d_][^\W_]*"


def statements(code):
    """A piece of code cut into its expressions: a line ends one when its brackets are closed and no operator is left waiting."""
    out, lines = [], []
    for line in code.strip("\n").split("\n"):
        lines.append(line)
        text = re.sub(r'"[^"]*"|\(\*.*?\*\)', "", "\n".join(lines), flags=re.S)
        closed = all(text.count(a) <= text.count(b) for a, b in ("[]", "{}", "()"))
        if closed and not re.search(r"(?:[-+*/^=,~|<>:@&.]|&&)$", text.rstrip()):
            out.append("\n".join(lines))
            lines = []
    return out + (["\n".join(lines)] if lines else [])


def assigned(statement):
    """The names that an expression defines: x = ..., f[...] := ..., {a, b} = ..."""
    text = re.sub(r'"[^"]*"|\(\*.*?\*\)', "", statement, flags=re.S)
    names = set(re.findall(r"(?:^|;)\s*(%s)(?:\[[^\[\]]*\])?\s*(?::=|=(?![=!]))" % NAME, text, flags=re.M))
    for group in re.findall(r"(?:^|;)\s*\{([^{}]*)\}\s*=(?![=!])", text, flags=re.M):
        names |= set(re.findall(NAME, group))
    return names


def used(statement):
    return set(re.findall(NAME, re.sub(r'"[^"]*"|\(\*.*?\*\)', "", statement, flags=re.S)))


def declares(statement):
    """Declarations (DeclareField[psi, ...]) have no name on the left: they belong to the symbols that they mention."""
    return set(re.findall(r"\b([a-z]\w*)\b", statement)) if re.match(r"\s*Declare\w+\[", statement) else set()


class Manual:
    def __init__(self, file):
        self.folder = Path(file).parent / "examples"
        text = re.sub(r"(?<!\\)%.*", "", Path(file).read_text(encoding="utf-8")).split(r"\begin{document}", 1)[-1]
        self.of, self.order, current = {}, [], []                 # {function: [example, ...]}, and all the examples in their order
        for m in ENTRY.finditer(text):
            if m.group(3):
                self.order.append(m.group(3))
                for name in current:
                    self.of.setdefault(name, []).append(m.group(3))
            else:
                entry = m.group(1) or m.group(2) or ""
                current = [n.strip().replace("\\$", "$") for n in entry.split(",") if n.strip()]
        self.code = {x: (self.folder / (x + ".wl")).read_text(encoding="utf-8").strip("\n") for x in self.order if (self.folder / (x + ".wl")).exists()}

    def first(self, name):
        """The example of a function: the first of its entry that uses it, otherwise the shortest of the manual that does; None if there is none."""
        uses = lambda x: name in used(self.code.get(x, ""))
        own = [x for x in self.of.get(name, []) if uses(x)]
        return own[0] if own else min(filter(uses, self.order), key=lambda x: len(self.code[x]), default=None)

    def alone(self, example):
        """The code of an example with what it needs from those before it, each definition once and in its order."""
        before = [s for x in self.order[:self.order.index(example)] for s in statements(self.code.get(x, ""))]
        own = self.code[example]
        needed, chosen = used(own) - set().union(*[assigned(s) for s in statements(own)] or [set()]), []
        for k in range(len(before) - 1, -1, -1):                  # backwards: the last definition is the one that holds
            names = assigned(before[k])
            if names & needed or declares(before[k]) & needed:
                chosen.append(k)
                needed = (needed - names) | (used(before[k]) - names)
        lines = []
        for k in sorted(chosen):
            text = before[k].rstrip()
            if text not in lines:
                lines.append(text if text.endswith(";") else text + ";")
        return "\n".join(lines + [own])

    def output(self, example):
        """(kind, file) of the output: formula, text, picture, diagrams; None if it has none."""
        for kind, name in (("diagrams", example + "_pictures.tex"), ("formula", example + ".tex"), ("text", example + ".txt"), ("picture", example + ".pdf")):
            if (self.folder / name).exists():
                return kind, self.folder / name
        return None
