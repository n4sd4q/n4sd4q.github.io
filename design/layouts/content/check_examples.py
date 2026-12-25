"""Runs the complete input of every example of a page, as it is written there, and checks that it gives what the page shows.

    python3 check_examples.py summa [TITLE ...]        (all the examples, or those whose title contains one of the words)

The packages are those of the repositories next to that of this file, if they are there, otherwise the installed ones.

Each example runs in a context of its own, in one kernel; its field `check` is an expression that must be True, where `result` is what the last line gives.
An example that prints a message fails. When a complete input takes hours, `until` is the beginning of the line where the check stops, and `check` goes on from what is defined
there; it finds the folder of the page in Environment["PAGE"]. The opening of FermiWick is one, and takes some minutes: name the other examples to leave it out."""
import json
import os
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACLET = {"summa": "Summa/Summa", "fermiwick": "FermiWick/FermiWick", "functionaldiagrams": "FunctionalDiagrams"}

RUN = r"""
Begin["CheckExamples`"];             (* the names of this script must not meet those of the examples *)
data = Import[Environment["EXAMPLES"], "RawJSON"];
If[data["paclet"] =!= "", PacletDirectoryLoad[data["paclet"]]];
failed = 0; modules = {};
(* the first statement loads the package: the modules that it declares are on the path only the first time, and are kept for the examples that follow *)
evaluated[line_, {1}] := With[{value = ToExpression[line, InputForm]}, modules = Union[modules, DeleteCases[$ContextPath, $Context | "System`"]]; $ContextPath = Join[{$Context}, modules, {"System`"}]; value];
evaluated[line_, _] := ToExpression[line, InputForm];
Do[Module[{context = "example" <> ToString[n] <> "`", value, ok, e = data["examples"][[n]], time},
   (* the names of an example are its own; those of the packages are found once Needs has run, line by line *)
   Block[{$Context = context, $ContextPath = {context, "System`"}},
    {time, value} = AbsoluteTiming[Check[Last[MapIndexed[evaluated, e["lines"]]], $Failed]];
    ok = value =!= $Failed && (e["check"] === "" || TrueQ[ToExpression["Function[result, " <> e["check"] <> "]", InputForm][value]])];
   If[! ok, failed++];
   Print[If[ok, "ok   ", "FAIL "], e["title"], If[e["check"] === "", " (runs; no check)", ""], If[ok, "", "   got " <> StringTake[ToString[Short[value, 6], InputForm], UpTo[900]]]]],
  {n, Length[data["examples"]]}];
Exit[Min[failed, 1]];
"""


def statements(code, until=""):
    """The complete input cut where Needs has been read: the names of a package are known only after it is loaded."""
    lines = code.strip().splitlines()
    if until:
        lines = lines[:next(k for k, line in enumerate(lines) if line.startswith(until))]
    loading = [k for k, line in enumerate(lines) if line.startswith("Needs[")]
    cut = loading[-1] + 1 if loading else 0
    return [part for part in ("\n".join(lines[:cut]), "\n".join(lines[cut:])) if part.strip()]


def main():
    name, words = sys.argv[1], sys.argv[2:]
    file = HERE / name / "content.toml"
    page = tomllib.loads(file.read_text(encoding="utf-8"))
    examples = [dict(page["opening"], title="Opening")] + page["examples"]
    examples = [e for e in examples if not words or any(w.lower() in e["title"].lower() for w in words)]
    missing = [e["title"] for e in examples if "whole" not in e]
    if missing:
        print("without a complete input:", ", ".join(missing))
    paclet = HERE.parents[3] / PACLET[name]
    data = {"paclet": str(paclet) if paclet.is_dir() else "",
            "examples": [{"title": e["title"], "lines": statements(e["whole"], e.get("until", "")), "check": e.get("check", "")} for e in examples if "whole" in e]}
    with tempfile.TemporaryDirectory() as work:
        Path(work, "examples.json").write_text(json.dumps(data), encoding="utf-8")
        Path(work, "run.wl").write_text(RUN, encoding="utf-8")
        run = subprocess.run(["wolfram", "-script", "run.wl"], cwd=work, env=dict(os.environ, EXAMPLES=str(Path(work, "examples.json")), PAGE=str(HERE / name)))
    sys.exit(run.returncode or bool(missing))


if __name__ == "__main__":
    main()
