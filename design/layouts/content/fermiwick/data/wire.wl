(* The spectrum of a superconducting wire with spin-orbit coupling in a magnetic field, for the figure of the page:  FERMIWICK=/folder/of/the/repository math -script wire.wl *)
PacletDirectoryLoad[FileNameJoin[{Environment["FERMIWICK"], "FermiWick"}]];
Needs["FermiWick`"]
wire = Sum[PlusHC[-cDag[i, s] ** c[i + 1, s]], {i, 59}, {s, $Spins}] + Sum[PlusHC[α (cDag[i, SpinUp] ** c[i + 1, SpinDown] - cDag[i, SpinDown] ** c[i + 1, SpinUp])/2], {i, 59}] +
   Sum[(2 - μ) nTotOp[i] + 2 B SzOp[i] + Δ PlusHC[Bdag[i]], {i, 60}];
matrix = BdGMatrix[wire] /. {μ -> 0.3, Δ -> 0.4, α -> 1.};
levels = Table[Take[Sort[Abs[Eigenvalues[matrix /. B -> b]]][[;; ;; 2]], 14], {b, 0, 1.2, 0.02}];
Export[FileNameJoin[{DirectoryName[$InputFileName], "wire.json"}], Round[levels, 0.0001], "RawJSON", "Compact" -> True];
Print[levels[[{1, 16, 26, 41, 61}, ;; 3]]];
