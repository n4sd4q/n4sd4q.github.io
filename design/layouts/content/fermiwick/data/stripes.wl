(* The holes and the staggered magnetisation of the stripes, as in the complete input of the page, written in stripes.json.      FERMIWICK=folder/of/the/paclet math -script stripes.wl *)
PacletDirectoryLoad[Environment["FERMIWICK"]]; Needs["FermiWick`"]
Lx = 16; Ly = 4; U = 4; mu = -1.15;
at[x_, y_] := r[Mod[x, Lx, 1], Mod[y, Ly, 1]];
hubbard = Sum[-Sum[PlusHC[cDag[at[x, y], s] ** (c[at[x + 1, y], s] + c[at[x, y + 1], s])], {s, $Spins}] + U/2 (nTotOp[at[x, y]] - 1)^2 - mu nTotOp[at[x, y]], {x, Lx}, {y, Ly}];
start = Sum[(-1)^(x + y) Cos[Pi (x - 1/2)/8] SzOp[at[x, y]], {x, Lx}, {y, Ly}];
stripes = SelfConsistentState[hubbard, start];
holes = Table[WickVEV[1 - nTotOp[at[x, 1]], stripes], {x, Lx}]; magnetisation = Table[WickVEV[(-1)^(x + 1) SzOp[at[x, 1]], stripes], {x, Lx}];
Print[Total[holes], " ", Round[magnetisation, 0.001]];
Export[FileNameJoin[{DirectoryName[$InputFileName], "stripes.json"}], <|"holes" -> Re[holes], "magnetisation" -> Re[magnetisation]|>, "RawJSON"];
