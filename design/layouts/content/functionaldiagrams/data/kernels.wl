(* The diagrams and the numbers of five examples of the page, computed as in their complete inputs: the kernel of GW, the electrons and the phonons, the pairing vertex, the vertex beyond the parquet
   approximation, the disorder. The diagrams go in kernels.json, as TikZ (see diagrams.wl), the numbers in phonons.json and pairing.json.
     FUNCTIONALDIAGRAMS=/folder/of/the/repository math -script kernels.wl      Each example has a context of its own: the same letters mean different things. *)
PacletDirectoryLoad[Environment["FUNCTIONALDIAGRAMS"]];
Needs["FunctionalDiagrams`"]
here = DirectoryName[$InputFileName]; sums = <||>;
save[name_, expr_, points_, opts___] := sums[name] = DiagramToTikZ[expr, points, "Output" -> "List", "Scale" -> 0.34, "LineWidth" -> 0.42, "LabelFont" -> "\\tiny", opts];
write[file_, data_] := Export[FileNameJoin[{here, file}], data, "RawJSON", "Compact" -> True];

Begin["bethe`"];      (* the kernel of the Bethe-Salpeter equation, from Hartree and GW *)
DeclareSource[G]; DeclareDirectedPropagator[G]; DeclareSymmetric[V, W]; DeclareInteractionLine[V]; DeclareInteractionLine[W, "DoubleWavy"];
DeclareFunctionalDerivative[W[x_, y_], G[a_, b_], IntegralOver[W[x, u] FunctionalDerivative[G[u, v] G[v, u], G[a, b]] W[v, y], {u, v}]];
Sigma = DeltaFunction[x1, x2] IntegralOver[V[x1, z] G[z, z], {z}] - G[x1, x2] W[x1, x2];
save["sigmaBSE", Sigma, {x1, x2}]; save["kernelBSE", FunctionalDerivative[Sigma, G[x4, x3]], {x1, x2, x3, x4}, "ExternalOrder" -> "Uncrossed"];
End[];

Begin["phonons`"];      (* Migdal's self-energy, and the spectral function at zero temperature for a constant density of states *)
DeclareGrassmannSource[eta, etabar]; DeclareField[psi, etabar]; DeclareField[psibar, eta, -1];
DeclareSource[Jphi]; DeclareField[phi, Jphi]; DeclareSymmetric[D0, Dph]; DeclareDirectedPropagator[G0, G]; DeclareLineStyle[D0, "Dashed"]; DeclareLineStyle[Dph, "Dashed"];
Zph = Exp[-IntegralOver[G0[x, y] etabar[x] ** eta[y], {x, y}] + 1/2 IntegralOver[Jphi[x] D0[x, y] Jphi[y], {x, y}]];
Sigma = FunctionalDerivative[LuttingerWardFunctional[Zph, g IntegralOver[phi[z] psibar[z] ** psi[z], {z}], 2, {G0 -> G, D0 -> Dph}], G[y, x]];
save["migdal", Sigma, {x, y}, "Couplings" -> {g}];
DeclareMatsubaraFrequency[w, "Fermion"];
migdal = EvaluateMatsubara[Sigma, {y -> {k, I w}, x -> {-k, -I w}}, {G -> {"Fermion", xi}, Dph -> {"Boson", Function[{q, z}, 2 Om/(Om^2 - z^2)]}}, "LoopMomenta" -> {p}]; Print[InputForm[migdal]];
summand = First[Cases[migdal, MomentumSum[f_, _] :> f, {0, Infinity}]] lambda/2 /. {BoseFunction[_] -> 0, xi[p] -> e, w -> -I z, Om -> 1};
empty[e_] = Integrate[summand /. FermiFunction[_] -> 0, e]; full[e_] = Integrate[summand /. FermiFunction[_] -> 1, e];
self[z_] = empty[50] - empty[0] + full[0] - full[-50];
spectral[e_, energy_] := -Im[1/(energy + 0.02 I - e - self[energy + 0.02 I])]/Pi /. lambda -> 0.6;
write["phonons.json", <|"energy" -> {-4, 1}, "xi" -> {-4, 1.5}, "map" -> Table[Round[N[Min[spectral[e, energy], 9.]], 0.001], {energy, -3.99, 1, 0.02}, {e, -3.99, 1.5, 0.02}]|>];
End[];

Begin["pairing`"];      (* the pairing vertex for opposite spins, and the gap on the Fermi surface of the square lattice *)
DeclareGrassmannSource[eta, etabar]; DeclareField[psi, etabar]; DeclareField[psibar, eta, -1];
DeclareSymmetric[V]; DeclareInteractionLine[V]; DeclareDirectedPropagator[G0, G];
interaction = 1/2 IntegralOver[V[x, y] psibar[x] ** psibar[y] ** psi[y] ** psi[x], {x, y}];
DeclareGrassmannSource[eN]; DeclareField[Psi, eN]; DeclareAntisymmetric[G0N, GN, VN]; DeclareLocalVertex[VN];
ZN = Exp[1/2 IntegralOver[G0N[a, b] eN[a] ** eN[b], {a, b}]];
interactionN = 1/24 IntegralOver[VN[a, b, c, d] Psi[a] ** Psi[b] ** Psi[c] ** Psi[d], {a, b, c, d}];
DeclareAntisymmetric[F, Fbar]; DeclareLineStyle[F, "DivergingArrows"]; DeclareLineStyle[Fbar, "ConvergingArrows"];
Phi = SuperfieldComponents[LuttingerWardFunctional[ZN, interactionN, 2, G0N -> GN], {}, {Psi -> {psi, psibar}, GN -> {G, F, Fbar}, VN -> interaction}];
GammaPP = 2 FunctionalDerivative[-2 FunctionalDerivative[Phi, Fbar[x1, x3]], F[x2, x4]] /. {F[__] -> 0, Fbar[__] -> 0};
save["opposite", ReducibleDiagrams[GammaPP, {{x1, x2}, {x3, x4}}, 2, {V}], {x1, x2, x3, x4}, "ExternalOrder" -> {x4, x2, x1, x3}];
T = 0.03; n[e_] := 1/(Exp[e/T] + 1); energy[{kx_, ky_}] := -2 (Cos[kx] + Cos[ky]) + Cos[kx] Cos[ky];
zone = Transpose[2. Pi Tuples[Range[0, 127]/128, 2]]; e0 = energy[zone]; mu = m /. FindRoot[2 Mean[n[e0 - m]] == 0.85, {m, -0.9}];
chi0[q_] := With[{e1 = energy[zone + q] + 10.^-6}, Mean[(n[e0 - mu] - n[e1 - mu])/(e1 - e0)]];
ray[a_, r_] = {Pi, Pi} + r {Cos[a], Sin[a]}; slope[a_, r_] = D[energy[ray[a, r]], r]; angles = 2. Pi (Range[96] - 1/2)/96;
radii = Table[r /. FindRoot[energy[ray[a, r]] == mu, {r, 2}], {a, angles}]; surface = MapThread[ray, {angles, radii}]; weights = MapThread[#2/Abs[slope[##]] &, {angles, radii}]/(96. 2 Pi);
{values, vectors} = Eigensystem[-Outer[1 + chi0[#1 + #2] &, surface, surface, 1] . DiagonalMatrix[weights]]; gap = vectors[[First[Ordering[values, -1]]]];
write["pairing.json", <|"surface" -> Mod[surface, 2 Pi, -Pi]/Pi, "gap" -> gap/Max[Abs[gap]]|>];
End[];

Begin["parquet`"];      (* what the parquet approximation leaves out: the irreducible diagrams of fourth order in the Hubbard model *)
DeclareGrassmannSource[etaUp, etabarUp, etaDn, etabarDn]; DeclareField[up, etabarUp]; DeclareField[upbar, etaUp, -1]; DeclareField[dn, etabarDn]; DeclareField[dnbar, etaDn, -1];
DeclareDirectedPropagator[Gup, Gdn]; DeclareCoupling[U];
Z0 = Exp[-IntegralOver[Gup[x, y] etabarUp[x] ** etaUp[y] + Gdn[x, y] etabarDn[x] ** etaDn[y], {x, y}]];
Phi = LuttingerWardFunctional[Z0, U IntegralOver[upbar[z] ** up[z] ** dnbar[z] ** dn[z], {z}], 4, {Gup -> Gup, Gdn -> Gdn}];
channels = ParquetDecomposition[FunctionalDerivative[Phi, Gup[x2, x1], Gdn[x4, x3]], {x1, x2, x3, x4}, {Gup, Gdn}];
save["fourth", OrderPart[channels["FullyIrreducible"], U, 4], {x1, x2, x3, x4}, "Couplings" -> {U}];
End[];

Begin["disorder`"];      (* an electron and a hole in the same random potential *)
DeclareGrassmannSource[etaR, etabarR, etaA, etabarA]; DeclareField[psiR, etabarR]; DeclareField[psibarR, etaR, -1]; DeclareField[psiA, etabarA]; DeclareField[psibarA, etaA, -1];
DeclareDirectedPropagator[GR, GA]; DeclareSymmetric[W]; DeclareLineStyle[W, "Dashed"];
Z0 = Exp[-IntegralOver[GR[x, y] etabarR[x] ** etaR[y] + GA[x, y] etabarA[x] ** etaA[y], {x, y}]];
points = {x1, x2, x3, x4}; average = DropClosedLoops[ConnectedCorrelationFunction[Z0, {psiR[x1], psibarR[x2], psiA[x3], psibarA[x4]}, -IntegralOver[W[x, y] psibarR[x] ** psiR[x] ** psibarA[y] ** psiA[y], {x, y}], 3], {GR, GA}];
channels = ParquetDecomposition[AmputateExternalLegs[average, points, {GR, GA}], points, {GR, GA}];
{diffuson, cooperon} = channels /@ {"TransverseParticleHole", "ParticleParticle"}; Print["orders: ", Table[Length[DiagramTerms[OrderPart[c, W, k]]], {c, {diffuson, cooperon}}, {k, {2, 3}}]];
Do[save["diffuson" <> ToString[k], OrderPart[diffuson, W, k], points]; save["cooperon" <> ToString[k], OrderPart[cooperon, W, k], points], {k, {2, 3}}];
End[];

Print[Length /@ sums];
write["kernels.json", sums];
