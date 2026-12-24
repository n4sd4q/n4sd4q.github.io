"""The functions of a Mathematica package, from its sources: the messages that ? prints (Name::usage = "..."), in the groups that the comments of the kernel
make, a line (* ------------ title of the group *) before the first message of each. The words of a message are told from its code by the brackets, the rules
and the names of the package that they contain."""
import html
import re

NAME = r"\$?[A-Za-z][A-Za-z0-9]*"
USAGE = re.compile(r'^(?:\w+`)*(%s)::usage\s*=\s*"((?:[^"\\]|\\.)*)"|^\(\* -{10,} (.+?) \*\)$' % NAME, re.M | re.S)

# the characters that a .wl file writes as \[Name]
GREEK = dict(zip("Alpha Beta Gamma Delta Epsilon Zeta Eta Theta Kappa Lambda Mu Nu Xi Pi Rho Sigma Tau Phi CurlyPhi Chi Psi Omega".split(), "αβγδϵζηθκλμνξπρστϕφχψω"))
CHARACTERS = dict(GREEK, CapitalGamma="Γ", CapitalDelta="Δ", CapitalTheta="Θ", CapitalLambda="Λ", CapitalSigma="Σ", CapitalPhi="Φ", CapitalPsi="Ψ", CapitalOmega="Ω",
                  ADoubleDot="ä", EAcute="é", CenterDot="·", Conjugate="*", Dagger="†", Dash="–", DownArrow="↓", UpArrow="↑", Ellipsis="…", Integral="∫", PartialD="∂",
                  PlusMinus="±", HBar="ħ", Rule="->", Times="×", SmallCircle="∘", ScriptCapitalF="ℱ", ScriptCapitalG="𝒢", ScriptL="ℓ")
ATOM = re.compile(r"\$?[^\W\d_][^\W_]*(?:`[^\W\d_][^\W_]*)*`?|\d+(?:\.\d+)?")          # a name, perhaps with its context, or a number
JOINED = re.compile(r"\s*(?:->|:>|/\.|\*\*|==|<>)\s*")                                    # what holds two pieces of code together


def characters(source):
    """The text of a string of a .wl file, from its source."""
    def one(m):
        t = m.group(0)
        if t.startswith("\\["):
            if t[2:-1] not in CHARACTERS:
                raise SystemExit("usage.py: the character %s has no entry in CHARACTERS" % t)
            return CHARACTERS[t[2:-1]]
        return {"\\n": "\n", "\\t": " ", "\\\n": ""}.get(t, t[1])
    return re.sub(r"\\\[\w+\]|\\.", one, source, flags=re.S)


def groups_of(sources):
    """{title of the group: [(name, message), ...]}; what comes before the first group is about the package itself and goes last."""
    package, groups = "The package", {}
    for text in sources:
        group = package
        for m in USAGE.finditer(text):
            if m.group(3):
                group = m.group(3)[0].upper() + m.group(3)[1:]
            else:
                groups.setdefault(group, []).append((m.group(1), characters(m.group(2))))
    return {g: groups[g] for g in sorted((g for g in groups if groups[g]), key=lambda g: g == package)}


def closing(text, k):
    """The end of the bracket (or of the string) that opens at text[k], or None."""
    pairs, stack = {"[": "]", "{": "}", "(": ")"}, []
    while k < len(text):
        if text[k] == '"':
            k = text.find('"', k + 1)
            if k < 0:
                return None
        elif text.startswith("<|", k) or text.startswith("|>", k):
            if text[k] == "<":
                stack.append("|>")
            elif stack:
                stack.pop()
            k += 1
        elif text[k] in pairs:
            stack.append(pairs[text[k]])
        elif text[k] in "])}":
            if not stack or stack.pop() != text[k]:
                return None
        k += 1
        if not stack:
            return k
    return None


def code_at(text, k, names, inside=False):
    """The end of the code that begins at text[k], or None if a word of the sentence begins there. Code is a call, a name of the package, a string, a list,
    an association, and what a rule or a product joins to them (`inside`: after a rule, where any name is code)."""
    if text[k] in '"{' or text.startswith("<|", k):
        end = closing(text, k)
        if end is None:
            return None
    else:
        m = ATOM.match(text, k)
        if not m:
            return None
        end = m.end()
        if end < len(text) and text[end] in "_^":                  # c_a, c^dagger: a formula in a sentence
            return None
        called = end < len(text) and text[end] == "["
        while end < len(text) and text[end] == "[":
            end = closing(text, end)
            if end is None:
                return None
        rule = re.match(r"\s*(?:->|:>)\s*\S", text[end:])
        if not (inside or called or rule or m.group(0) in names or m.group(0)[0] == "$" or m.group(0)[-1] == "`"):
            return None
    more = JOINED.match(text, end)
    after = more and more.end() < len(text) and code_at(text, more.end(), names, True)
    return after or end


def sentence(text):
    """The words between two pieces of code: x_a and x^b as indices and exponents, a dagger as its sign."""
    text = html.escape(text, quote=False)
    text = re.sub(r"\bSum_", "Σ_", text)
    text = re.sub(r"(?<=[\w)&;])_(?:\{([^{}]*)\}|([^\W_]+))", lambda m: "<sub>%s</sub>" % (m.group(1) or m.group(2)), text)
    return re.sub(r"\^(?:\{([^{}]*)\}|dagger\b|(-?\w+)|\(((?:[^()]|\([^()]*\))*)\))", lambda m: "<sup>%s</sup>" % (m.group(1) or m.group(2) or m.group(3) or "†").replace("-", "−"), text)


def described(text, names, own):
    """A message as HTML: its code in the typeface of the code, and the names of the other functions as links."""
    link = lambda m: '<a href="#%s">%s</a>' % (m.group(0), m.group(0)) if m.group(0) in names and m.group(0) != own else m.group(0)
    paragraphs = []
    for paragraph in filter(str.strip, text.split("\n")):
        out, k, begin = [], 0, 0
        while k < len(paragraph):
            starts = k == 0 or not (paragraph[k - 1].isalnum() or paragraph[k - 1] in "$_")
            end = code_at(paragraph, k, names) if starts else None
            if end:
                code = re.sub(NAME, link, html.escape(paragraph[k:end], quote=False))
                out += [sentence(paragraph[begin:k]), "<code>%s</code>" % code]
                k = begin = end
            else:
                k += 1
        paragraphs.append("<p>%s</p>" % "".join(out + [sentence(paragraph[begin:])]))
    return "".join(paragraphs)
