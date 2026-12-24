(* More diagrams of the page, as in the complete inputs: the irreducible vertex of the Hubbard model in the density and in the magnetic channel, the response of a
   normal metal with fluctuating pairs. Written as TikZ in channels.json.   FUNCTIONALDIAGRAMS=/folder/of/the/repository math -script channels.wl *)
PacletDirectoryLoad[Environment["FUNCTIONALDIAGRAMS"]];
Needs["FunctionalDiagrams`"]
sums = <||>;
save[name_, expr_, points_, opts___] := sums[name] = DiagramToTikZ[expr, points, "Output" -> "List", "Scale" -> 0.34, "LineWidth" -> 0.42, "LabelFont" -> "\\tiny", opts];

(* the Hubbard model, with a propagator for each spin *)
DeclareGrassmannSource[etaUp, etabarUp, etaDn, etabarDn];
DeclareField[up, etabarUp]; DeclareField[upbar, etaUp, -1]; DeclareField[dn, etabarDn]; DeclareField[dnbar, etaDn, -1];
DeclareDirectedPropagator[Gup, Gdn, G]; DeclareCoupling[U];
Z0 = Exp[-IntegralOver[Gup[x, y] etabarUp[x] ** etaUp[y] + Gdn[x, y] etabarDn[x] ** etaDn[y], {x, y}]];
hubbard = U IntegralOver[upbar[z] ** up[z] ** dnbar[z] ** dn[z], {z}];
Phi = LuttingerWardFunctional[Z0, hubbard, 3, {Gup -> Gup, Gdn -> Gdn}];
Sigma = FunctionalDerivative[Phi, Gup[x2, x1]];
{parallel, opposite} = FunctionalDerivative[Sigma, #[x4, x3]] & /@ {Gup, Gdn} /. {Gup -> G, Gdn -> G};
{density, magnetic} = SimplifyDiagrams /@ {parallel + opposite, parallel - opposite}; points = {x1, x2, x3, x4};
Do[save["density" <> ToString[k], OrderPart[density, U, k], points, "Couplings" -> {U}, "ExternalOrder" -> "Uncrossed"];
  save["magnetic" <> ToString[k], OrderPart[magnetic, U, k], points, "Couplings" -> {U}, "ExternalOrder" -> "Uncrossed"], {k, 2}];
(* the rotation of the spin: the magnetic vertex is that of a spin flip *)
flip = AmputateExternalLegs[SkeletonDiagrams[ConnectedCorrelationFunction[Z0, {up[x1], upbar[x2], dnbar[x4], dn[x3]}, hubbard, 3], points, {Gup, Gdn}], points, {Gup, Gdn}];
transverse = IrreducibleDiagrams[flip, {{x1, x4}, {x3, x2}}, 2, {Gup, Gdn}] /. {Gup -> G, Gdn -> G};
Print["spin rotation: ", SimplifyDiagrams[magnetic + (transverse /. {x2 -> x4, x4 -> x2})]];

(* fluctuating Cooper pairs: the second derivative of Tr ln(1/g - Gup Gdn) *)
DeclareLineStyle[L, "Wavy"]; DeclareSource[Aup, Adn];
DeclareFunctionalDerivative[Gup[x_, y_], Aup[z_], Gup[x, z] Gup[z, y]]; DeclareFunctionalDerivative[Gdn[x_, y_], Adn[z_], Gdn[x, z] Gdn[z, y]];
DeclareFunctionalDerivative[L[x_, y_], Aup[z_], IntegralOver[L[x, u] Gup[u, z] Gup[z, v] Gdn[u, v] L[v, y], {u, v}]];
DeclareFunctionalDerivative[L[x_, y_], Adn[z_], IntegralOver[L[x, u] Gup[u, v] Gdn[u, z] Gdn[z, v] L[v, y], {u, v}]];
first = -IntegralOver[L[y, x] FunctionalDerivative[Gup[x, y] Gdn[x, y], Aup[a]], {x, y}];
{same, other} = FunctionalDerivative[first, #[b]] & /@ {Aup, Adn} /. {Gup -> G, Gdn -> G};
save["densityResponse", SimplifyDiagrams[same + other], {a, b}]; save["spinResponse", SimplifyDiagrams[same - other], {a, b}];

Print[Length /@ sums];
Export[FileNameJoin[{DirectoryName[$InputFileName], "channels.json"}], sums, "RawJSON", "Compact" -> True];
