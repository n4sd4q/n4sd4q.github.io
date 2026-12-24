(* The loss function of the electron gas in the random-phase approximation, from the diagrams: the complete input of the page, which reads this
   file up to the last lines.    math -script plasmon.wl   writes plasmon.json, with FUNCTIONALDIAGRAMS the folder of the package *)
PacletDirectoryLoad[Environment["FUNCTIONALDIAGRAMS"]];
Needs["FunctionalDiagrams`"]
(* fermions with a two-body interaction V between their densities *)
DeclareGrassmannSource[eta, etabar]; DeclareField[psi, etabar]; DeclareField[psibar, eta, -1];
DeclareSymmetric[V]; DeclareInteractionLine[V]; DeclareDirectedPropagator[G0, G];
Z0 = Exp[-IntegralOver[G0[x, y] etabar[x] ** eta[y], {x, y}]];
interaction = 1/2 IntegralOver[V[x, y] psibar[x] ** psibar[y] ** psi[y] ** psi[x], {x, y}];
(* the correlation of the densities at a and at b: a bubble; at first order, the diagram that falls apart when V is cut *)
correlation[n_] := ConnectedCorrelationFunction[Z0, {psibar[a], psi[a], psibar[b], psi[b]}, interaction, {n}];
bubble = correlation[0];
twoBubbles = SimplifyDiagrams[correlation[1] - IrreducibleDiagrams[correlation[1], {{a}, {b}}, 1, {V}]];
(* the bubble with its weight is chi0, minus the Lindhard function; two bubbles are -v chi0^2: the chain is a geometric series *)
DeclareMatsubaraFrequency[nu, "Boson"];
{chi0, chi1} = EvaluateMatsubara[#, {b -> {q, I nu}, a -> {-q, -I nu}},
    {G0 -> {"Fermion", xi}, V -> {"Instantaneous", v}}, "SpinDegeneracy" -> 2] & /@ {bubble, twoBubbles};

(* Numbers, in three dimensions at zero temperature: momenta in units of kF, energies in units of the Fermi energy, chi0 in units
   of the density of states. With p + q renamed p in the second term, what is left is an integral over the component k of p along
   q; z is the frequency, slightly above the real axis; v = kTF^2/q^2, and kTF^2 = 4 rs/(Pi (9 Pi/4)^(1/3)) *)
F[k_] = Integrate[(1 - k^2) (1/(z - q^2 - 2 q k) - 1/(z + q^2 - 2 q k)), k];
lindhard[q_, z_] = -(F[1] - F[-1])/2;
loss[q_, w_, rs_] := -Im[1/(1 + 4 rs/(Pi (9 Pi/4)^(1/3))/q^2 lindhard[q, w + 0.03 I])];
map = Table[loss[q, w, 3.], {w, 0.0125, 3, 0.0125}, {q, 0.0125, 3, 0.0125}];
ArrayPlot[Reverse[map], ColorFunction -> "DeepSeaColors", FrameLabel -> {"w", "q"}]

Print["chi0 = ", InputForm[chi0], "\nchi1 = ", InputForm[chi1]];
Export[FileNameJoin[{DirectoryName[$InputFileName], "plasmon.json"}], <|"q" -> N[Range[0.0125, 3, 0.0125]], "w" -> N[Range[0.0125, 3, 0.0125]], "loss" -> Round[map, 0.0001]|>, "RawJSON", "Compact" -> True];
