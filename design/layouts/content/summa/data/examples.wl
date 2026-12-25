(* The numbers of three figures of the page, computed by the complete inputs of their examples, which are read from content.toml: conductivity.json, mixture.json, ising.json.
     SUMMA=folder/of/the/paclet math -script examples.wl *)
PacletDirectoryLoad[Environment["SUMMA"]]; Needs["Summa`"]
here = DirectoryName[$InputFileName]; toml = Import[FileNameJoin[{here, "..", "content.toml"}], "Text", CharacterEncoding -> "UTF-8"];
input[title_] := First[StringCases[StringDrop[toml, First[First[StringPosition[toml, "title = \"" <> title]]]], "whole = '''\n" ~~ x : Shortest[___] ~~ "'''" :> x, 1]];
write[file_, data_] := Export[FileNameJoin[{here, file}], data, "RawJSON", "Compact" -> True];
ToExpression[input["The optical conductivity of graphene"]]; write["conductivity.json", N[Round[Transpose[{\[Omega], \[Sigma]}], 0.00001]]]; Print["conductivity: ", Round[\[Sigma][[{2, 5, 8, 20, 60}]], 0.001]];
ClearAll[step, x, w, r]; ToExpression[input["Old Faithful: a mixture of two Gaussians"]]; write["mixture.json", <|"x" -> x, "r" -> N[Round[r, 0.0001]], "mean" -> \[Mu], "covariance" -> \[CapitalSigma]|>]; Print["mixture: ", \[Mu]];
ClearAll[step, cut, spin]; ToExpression[input["The Ising model by tensor renormalisation"]];
write["ising.json", <|"points" -> N[Round[heat, 0.00001]], "exact" -> Table[N[Round[{T, exact[1/T]}, 0.00001]], {T, Join[Range[1.7, 2.26, 0.01], Range[2.262, 2.268, 0.001], {2.2690, 2.2694}, Range[2.27, 2.28, 0.001], Range[2.29, 3.3, 0.01]]}]|>]; Print["ising: ", Length[heat]];
