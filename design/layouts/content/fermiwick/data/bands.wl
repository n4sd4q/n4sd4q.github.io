(* The numbers of the opening of the page: A(k, w) along Gamma - X - M - Gamma and the density of states of the Hubbard model on ten sites, U = 8 t, t' = -0.3 t, as in its complete input; bands.json.
     FERMIWICK=folder/of/the/paclet math -script bands.wl      (some minutes) *)
PacletDirectoryLoad[Environment["FERMIWICK"]]; Needs["FermiWick`"]
hop[steps_, {kx_, ky_}] := Sum[PlusHC[E^(I d[[2]] . {kx, ky}) cDag[i, s] ** c[Mod[i + d[[1]], 10], s]], {i, 0, 9}, {d, steps}, {s, $Spins}];
twisted[k_] := -hop[{{1, {1, 0}}, {3, {0, 1}}}, k] + 0.3 hop[{{4, {1, 1}}, {2, {-1, 1}}}, k] + 8/2 Sum[(nTotOp[i] - 1)^2, {i, 0, 9}];
half = FockSector[FockSpace[Range[0, 9]], "N" -> 10, "Sz" -> 0];
w = Range[-9, 9, 0.05];
spectrum[k_, mode_] := SpectralFunction[LehmannGreen[N[twisted[k]], half, {mode}], w, 0.15];
momentum = Sum[c[i, SpinUp], {i, 0, 9}]/Sqrt[10];
path = Join[Table[{x, 0}, {x, 0, Pi, Pi/16}], Table[{Pi, y}, {y, Pi/16, Pi, Pi/16}], Table[{x, x}, {x, 23 Pi/24, 0, -Pi/24}]];
bands = spectrum[#, momentum] & /@ path;
twists = Flatten[Table[{kx, ky}, {kx, Pi/8, Pi, Pi/4}, {ky, Pi/8, Pi, Pi/4}], 1];
dos = Mean[spectrum[#, c[0, SpinUp]] & /@ twists];
Export[FileNameJoin[{DirectoryName[$InputFileName], "bands.json"}], <|"energy" -> w, "path" -> Round[bands, 10.^-5], "dos" -> Round[dos, 10.^-5]|>, "RawJSON", "Compact" -> True];
top[a_, side_] := With[{s = Pick[Transpose[{w, a}], UnitStep[side w], 1]}, First[MaximalBy[Select[s, Abs[#[[1]]] < 4 &], Last]]];
Print["highest occupied peak at X ", top[bands[[17]], -1], ", at (Pi/2, Pi/2) ", top[bands[[33 + 12]], -1], "; lowest empty peak at X ", top[bands[[17]], 1], ", at (Pi/2, Pi/2) ", top[bands[[33 + 12]], 1]];
