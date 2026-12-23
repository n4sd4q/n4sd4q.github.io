(* The cloud of points of "A quadratic form for each row", from the complete input of the page: on a light page the centre is dark, on a dark page it is
   bright.   SUMMA=/path/of/the/repository wolfram -script cloud.wl      (without SUMMA the installed paclet is used) *)
figures = FileNameJoin[{DirectoryName[$InputFileName], "..", "figures"}];
If[StringQ[Environment["SUMMA"]], PacletDirectoryLoad[FileNameJoin[{Environment["SUMMA"], "Summa"}]]];
Needs["Summa`"]
SeedRandom[4];
x = RandomVariate[MultinormalDistribution[{0, 0}, {{2.2, 1.5}, {1.5, 1.6}}], 6000];
x = (# - Mean[x]) & /@ x; M = Inverse[Covariance[x]];
d2 = Einsum["ni,ij,nj->n", x, M, x];
colour = <|"light" -> (0.15 + 0.15 Sqrt[d2]), "dark" -> (0.95 - 0.17 Sqrt[d2])|>;
Do[If[! DirectoryQ[FileNameJoin[{figures, tone}]], CreateDirectory[FileNameJoin[{figures, tone}]]];
  Export[FileNameJoin[{figures, tone, "rows.png"}],
   Rasterize[Graphics[{PointSize[0.006], Transpose[{ColorData["SunsetColors"] /@ colour[tone], Point /@ x}]}, ImageSize -> 520, Background -> None], ImageResolution -> 144, Background -> None]],
  {tone, {"light", "dark"}}];
