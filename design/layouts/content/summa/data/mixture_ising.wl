(* The numbers of two figures of the page, computed with the lines of their complete inputs:  SUMMA=/folder/of/the/repository math -script mixture_ising.wl *)
PacletDirectoryLoad[FileNameJoin[{Environment["SUMMA"], "Summa"}]];
Needs["Summa`"]
here = DirectoryName[$InputFileName];
(* the covariances of a Gaussian mixture *)
SeedRandom[3];
μ = {{0., 0.}, {3.2, 1.2}, {0.8, 3.4}}; Σ0 = {{{1., .5}, {.5, .6}}, {{.5, -.3}, {-.3, .8}}, {{.9, 0.}, {0., .2}}};
gauss = MapThread[MultinormalDistribution, {μ, Σ0}];
x = Join @@ (RandomVariate[#, 900] & /@ gauss);
r = Table[PDF[g, p], {p, x}, {g, gauss}]; r = r/Total[r, {2}];
d = Table[p - m, {p, x}, {m, μ}];
Σ = Einsum["nk,nki,nkj->kij", r, d, d]/Total[r];
Export[FileNameJoin[{here, "mixture.json"}], <|"x" -> Round[x, 0.001], "r" -> Round[r, 0.001], "mean" -> μ, "covariance" -> Σ|>, "RawJSON", "Compact" -> True];
(* the specific heat of the Ising model on tori of 3 x 3 to 6 x 6 spins *)
βs = Range[0.2, 0.8, 0.005];
bond = Table[Exp[β {{1, -1}, {-1, 1}}], {β, βs}];
torus[L_] := Flatten[Table[{{β, s[a, b], s[Mod[a + 1, L], b]}, {β, s[a, b], s[a, Mod[b + 1, L]]}}, {a, 0, L - 1}, {b, 0, L - 1}], 2];
Z[L_] := Einsum[torus[L] -> {β}, Sequence @@ ConstantArray[bond, 2 L^2]];
heat[L_] := Transpose[{1/βs[[2 ;; -2]], βs[[2 ;; -2]]^2 Differences[Log[Z[L]], 2]/(0.005 L)^2}];
Export[FileNameJoin[{here, "ising.json"}], Association[ToString[#] -> Round[heat[#], 0.0001] & /@ {3, 4, 5, 6}], "RawJSON", "Compact" -> True];
Print["done"];
