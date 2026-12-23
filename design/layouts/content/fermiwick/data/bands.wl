(* The numbers of the opening figure: A(k, w) along Gamma - X - M - Gamma and the density of states of the half-filled Hubbard model on the
   square lattice, U = 8t, from ten sites, with the functions of FermiWick alone. It is the "complete input" of the page, in parts that can be
   run one at a time (each takes a minute or two):

     PART=1 wolfram -script bands.wl     ... PART=4     the path, in four parts
     PART=dos wolfram -script bands.wl                  the density of states
     PART=join wolfram -script bands.wl                 bands.json, from the parts

   FERMIWICK is the folder of the repository of the package (by default the installed paclet is used). *)
here = DirectoryName[$InputFileName];
If[StringQ[Environment["FERMIWICK"]], PacletDirectoryLoad[FileNameJoin[{Environment["FERMIWICK"], "FermiWick"}]]];
Needs["FermiWick`"]; Needs["FermiWick`Fock`"];

(* ten sites on a square tilted with respect to the lattice: the neighbours of i are i + 1 on its right and i + 3 above it, modulo 10.
   With the phases kx and ky on the two steps (twisted boundary conditions) the mode of zero momentum has momentum k *)
H[{kx_, ky_}] := -Sum[PlusHC[E^(I kx) cDag[i, s] ** c[Mod[i + 1, 10], s] + E^(I ky) cDag[i, s] ** c[Mod[i + 3, 10], s]], {i, 0, 9}, {s, $Spins}] +
   8/2 Sum[(nTotOp[i] - 1)^2, {i, 0, 9}];
half = FockSector[FockSpace[Range[0, 9]], "N" -> 10, "Sz" -> 0];
\[Omega] = Range[-9, 9, 0.05];
spectrum[k_, mode_] := SpectralFunction[LehmannGreen[N[H[k]], half, {mode}], \[Omega], 0.15];
momentum = Sum[c[i, SpinUp], {i, 0, 9}]/Sqrt[10];

path = Join[Table[{x, 0}, {x, 0, Pi, Pi/16}], Table[{Pi, y}, {y, Pi/16, Pi, Pi/16}], Table[{x, x}, {x, 23 Pi/24, 0, -Pi/24}]];
(* the local spectrum averaged over the twists; a quarter turn maps the cluster on itself, so that a quadrant is enough *)
twists = Flatten[Table[{kx, ky}, {kx, Pi/8, Pi, Pi/4}, {ky, Pi/8, Pi, Pi/4}], 1];

parts = Partition[path, UpTo[15]]; file[p_] := FileNameJoin[{here, "bands_" <> p <> ".json"}]; part = Environment["PART"];
Which[
  part === "dos", Export[file["dos"], Mean[spectrum[#, c[0, SpinUp]] & /@ twists], "RawJSON", "Compact" -> True],
  part === "join",
  all = <|"energy" -> \[Omega], "path" -> Join @@ Table[Import[file[ToString[n]], "RawJSON"], {n, Length[parts]}], "dos" -> Import[file["dos"], "RawJSON"]|>;
  Print["momenta ", Dimensions[all["path"]], "; integrals of A(k, w): ", MinMax[0.05 Total[all["path"], {2}]], "; of the density of states ", 0.05 Total[all["dos"]],
   "; particle-hole symmetry of the density of states ", Max[Abs[all["dos"] - Reverse[all["dos"]]]]];
  Export[file["all"], all, "RawJSON", "Compact" -> True]; DeleteFile /@ Append[file /@ Table[ToString[n], {n, Length[parts]}], file["dos"]]; RenameFile[file["all"], FileNameJoin[{here, "bands.json"}], OverwriteTarget -> True],
  True, Export[file[part], spectrum[#, momentum] & /@ parts[[ToExpression[part]]], "RawJSON", "Compact" -> True]];
