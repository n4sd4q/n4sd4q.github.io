(* The diagrams of the page, computed with the package as in the complete inputs, and written as TikZ in diagrams.json: for each sum the list of its terms,
   {weight, picture}.      FUNCTIONALDIAGRAMS=/folder/of/the/repository math -script diagrams.wl *)
PacletDirectoryLoad[Environment["FUNCTIONALDIAGRAMS"]];
Needs["FunctionalDiagrams`"]
sums = <||>;
save[name_, expr_, points_, opts___] := sums[name] = DiagramToTikZ[expr, points, "Output" -> "List", "Scale" -> 0.34, "LineWidth" -> 0.42, "LabelFont" -> "\\tiny", opts];
(* a sum order by order: name1, name2, ... *)
byOrder[name_, expr_, coupling_, orders_, points_, opts___] := MapIndexed[save[name <> ToString[First[#2]], OrderPart[expr, coupling, #1], points, opts] &, orders];

(* the theory: fermions with a two-body interaction V between their densities *)
DeclareGrassmannSource[eta, etabar]; DeclareField[psi, etabar]; DeclareField[psibar, eta, -1];
DeclareSymmetric[V]; DeclareInteractionLine[V]; DeclareDirectedPropagator[G0, G];
Z0 = Exp[-IntegralOver[G0[x, y] etabar[x] ** eta[y], {x, y}]];
interaction = 1/2 IntegralOver[V[x, y] psibar[x] ** psibar[y] ** psi[y] ** psi[x], {x, y}];
byOrder["green", -PerturbativeCorrelationFunction[Z0, {psi[x], psibar[y]}, interaction, 2], V, {0, 1, 2}, {x, y}];

Phi = LuttingerWardFunctional[Z0, interaction, 2, G0 -> G];
Sigma = FunctionalDerivative[Phi, G[y, x]];
Gamma0 = FunctionalDerivative[Sigma, G[x4, x3]] /. {x -> x1, y -> x2}; points = {x1, x2, x3, x4};
byOrder["phi", Phi, V, {1, 2}, {}]; byOrder["sigma", Sigma, V, {1, 2}, {x, y}]; byOrder["gamma", Gamma0, V, {1, 2}, points];
(* the third order, all of it, for the opening: without labels, and the vertex a little smaller *)
Phi3 = LuttingerWardFunctional[Z0, interaction, 3, G0 -> G]; Sigma3 = FunctionalDerivative[Phi3, G[y, x]];
save["phi3", OrderPart[Phi3, V, 3], {}]; save["sigma3", OrderPart[Sigma3, V, 3], {x, y}, "VertexLabels" -> None];
sums["gamma3"] = DiagramToTikZ[OrderPart[FunctionalDerivative[Sigma3, G[x4, x3]] /. {x -> x1, y -> x2}, V, 3], points,
   "Output" -> "List", "Scale" -> 0.27, "LineWidth" -> 0.42, "VertexLabels" -> None];

(* the full vertex: the Bethe-Salpeter equation with a wrong sign, and the channels *)
F = PerturbativeFullVertex[Z0, interaction, 2, {psi, psibar}, points, G0 -> G];
ladder = BetheSalpeterLadder[Gamma0, F, points, "ParticleHole", G, "MaximumOrder" -> {V, 2}];
Print["Bethe-Salpeter: ", SimplifyDiagrams[F - Gamma0 - ladder]];
save["wrong", SimplifyDiagrams[F - Gamma0 + ladder], points];
channels = ParquetDecomposition[F, points, {G}];
save["irreducible", channels["FullyIrreducible"], points]; save["ph", channels["ParticleHole"], points];
save["phbar", channels["TransverseParticleHole"], points]; save["pp", channels["ParticleParticle"], points];

(* the functional of G and of the screened interaction *)
DeclareSymmetric[W0, W];
hs = HubbardStratonovich[{Z0, interaction}, psibar[#] ** psi[#] &, {h, Jh}, W0];
PhiGW = LuttingerWardFunctional[hs["FreeGeneratingFunctional"], hs["Interaction"], 6, {G0 -> G, W0 -> W}];
byOrder["phiGW", PhiGW, W, {1, 2, 3}, {}, "Interactions" -> {W}]; byOrder["sigmaGW", FunctionalDerivative[PhiGW, G[y, x]], W, {1, 2, 3}, {x, y}, "Interactions" -> {W}];
byOrder["pGW", -2 FunctionalDerivative[PhiGW, W[a, b]], W, {0, 1, 2}, {a, b}, "Interactions" -> {W}, "VertexLabels" -> None];

(* electrons and phonons *)
DeclareSource[Jphi]; DeclareField[phi, Jphi]; DeclareSymmetric[D0, Dph]; DeclareLineStyle[D0, "Dashed"]; DeclareLineStyle[Dph, "Dashed"];
Zph = Z0 Exp[1/2 IntegralOver[Jphi[x] D0[x, y] Jphi[y], {x, y}]];
PhiGD = LuttingerWardFunctional[Zph, g IntegralOver[phi[z] psibar[z] ** psi[z], {z}], 4, {G0 -> G, D0 -> Dph}];
byOrder["phiGD", PhiGD, g, {2, 4}, {}, "Couplings" -> {g}]; byOrder["sigmaGD", FunctionalDerivative[PhiGD, G[y, x]], g, {2, 4}, {x, y}, "Couplings" -> {g}];

(* superconductivity: the functional of the normal and of the anomalous propagators *)
DeclareGrassmannSource[eN]; DeclareField[Psi, eN]; DeclareAntisymmetric[G0N, GN, VN]; DeclareLocalVertex[VN];
ZN = Exp[1/2 IntegralOver[G0N[a, b] eN[a] ** eN[b], {a, b}]];
interactionN = 1/24 IntegralOver[VN[a, b, c, d] Psi[a] ** Psi[b] ** Psi[c] ** Psi[d], {a, b, c, d}];
DeclareAntisymmetric[Fan, Fbar]; DeclareLineStyle[Fan, "DivergingArrows"]; DeclareLineStyle[Fbar, "ConvergingArrows"];
PhiN = SuperfieldComponents[LuttingerWardFunctional[ZN, interactionN, 2, G0N -> GN], {}, {Psi -> {psi, psibar}, GN -> {G, Fan, Fbar}, VN -> interaction}];
gap = -2 FunctionalDerivative[PhiN, Fbar[x1, x3]];
pairing = 2 FunctionalDerivative[gap, Fan[x2, x4]] /. {Fan[__] -> 0, Fbar[__] -> 0};
byOrder["phiN", PhiN, V, {1, 2}, {}]; byOrder["gap", gap, V, {1, 2}, {x1, x3}]; byOrder["pairing", pairing, V, {1, 2}, points];

Print[Length /@ sums];
Export[FileNameJoin[{DirectoryName[$InputFileName], "diagrams.json"}], sums, "RawJSON", "Compact" -> True];
(* the second-order self-energy for a local repulsion, and its imaginary part *)
DeclareMatsubaraFrequency[omega, "Fermion"];
Sigma2 = EvaluateMatsubara[OrderPart[Sigma, V, 2], {y -> {k, I omega}, x -> {-k, -I omega}}, {G -> {"Fermion", xi}, V -> {"Instantaneous", U &}}, "SpinDegeneracy" -> 2, "LoopMomenta" -> {p, q}];
Print[InputForm[Sigma2]]; Print[InputForm[RetardedImaginaryPart[AnalyticContinuation[Sigma2, omega -> w], w]]];
