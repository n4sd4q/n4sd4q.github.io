(* The energy of the Hubbard dimer at half filling in four ways, from the same Hamiltonian: the complete input of the page, up to the last lines.
     FERMIWICK=/folder/of/the/repository math -script dimer.wl      writes dimer.json *)
PacletDirectoryLoad[FileNameJoin[{Environment["FERMIWICK"], "FermiWick"}]];
Needs["FermiWick`"]
dimer = -t Sum[PlusHC[cDag[1, s] ** c[2, s]], {s, $Spins}] + U/2 Sum[(nTotOp[i] - 1)^2, {i, 2}];

(* Hartree-Fock: a staggered magnetisation m, and the largest hopping that a pure state then allows *)
neel = GaussianState[{{cDag[i_, s_], c[j_, r_]} :> If[s === r,
      If[i === j, 1/2 + (-1)^i If[s === SpinUp, m, -m], Sqrt[1/4 - m^2]], 0]}];
hartreeFock = Simplify[WickVEV[dimer, neel]];

(* Gutzwiller: the projector weighs the doubly occupied and the empty sites with the angle \[Theta] *)
gutzwiller = Simplify[GutzwillerVEV[LocalSandwich[GutzwillerProjector, {1, 2}, dimer], SpinSingletState[]] /. {\[Chi][1, 2] -> 1/2, \[Chi][2, 1] -> 1/2}];

(* strong coupling, in the singlet, and the exact levels *)
strongCoupling = SchriefferWolff[dimer, U, 4] /. SdotS[1, 2] -> -3/4;
exact = Eigenvalues[Normal[FockMatrix[dimer, FockSector[FockSpace[{1, 2}], "N" -> 2, "Sz" -> 0]]]];

lowest[energy_, x_, {from_, to_}] := First[NMinimize[{energy /. {t -> 1, U -> u}, from <= x <= to}, x]];
curves = Table[{u, Min[exact /. {t -> 1., U -> u}], lowest[hartreeFock, m, {0, 1/2}], lowest[gutzwiller, \[Theta], {0, Pi/4}], strongCoupling /. {t -> 1., U -> u}}, {u, 0.1, 12, 0.1}];
ListLinePlot[Transpose[{curves[[All, 1]], #}] & /@ Rest[Transpose[curves]], PlotRange -> {-2.1, 0.1}]

Print["Hartree-Fock: ", InputForm[hartreeFock], "\nGutzwiller: ", InputForm[gutzwiller], "\nstrong coupling: ", InputForm[strongCoupling], "\nexact: ", InputForm[exact]];
Print["against the closed forms: ", InputForm[Max /@ Transpose[Abs[{#2 - (#1 - Sqrt[#1^2 + 16])/2, #3 - If[#1 < 2, -2 + #1/2, -2/#1], #4 - If[#1 < 8, -2 (1 - #1/8)^2, 0], #5 - (-4/#1 + 16/#1^3)}] & @@@ curves]]];
Export[FileNameJoin[{DirectoryName[$InputFileName], "dimer.json"}], <|"u" -> curves[[All, 1]], "exact" -> curves[[All, 2]], "hartree-fock" -> curves[[All, 3]], "gutzwiller" -> curves[[All, 4]], "strong coupling" -> curves[[All, 5]]|>, "RawJSON", "Compact" -> True];
