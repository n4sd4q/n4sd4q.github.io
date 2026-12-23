(* Runs the code blocks of README.md, the opening and "A first example", in order and in one kernel with the paclet of this
   repository, and exports the result of every block followed by a picture <img src="Documentation/readme_NAME.svg" ...> as
   NAME.pdf in the folder OUT; readme_pictures.py calls it and makes the SVGs. The plots take the type and the colour of the
   pages from the options set here, so that the code of the README stays as short as one writes it. *)
{root, package, out, accent} = Environment /@ {"ROOT", "PACKAGE", "OUT", "ACCENT"};
PacletDirectoryLoad[FileNameJoin[{root, package}]]; Get[package <> "`"];

(* the look of a plot: the type of the page, thin axes with their labels at the ends, curves in the accent of the package, a
   sequence of curves from light to full; black is the colour of the text (family_site.py gives it to the page) *)
familyText = {FontFamily -> "TeX Gyre Pagella", FontSize -> 12, FontColor -> Black, FontWeight -> "Plain"};
familyStyle = Sequence[LabelStyle -> familyText, TicksStyle -> Directive[Black, AbsoluteThickness[0.6]],
   AxesStyle -> Directive[Black, AbsoluteThickness[0.6]], FrameStyle -> Directive[Black, AbsoluteThickness[0.6]], GridLinesStyle -> Directive[Black, Opacity[1], AbsoluteThickness[0.6]],
   PlotStyle -> (Directive[AbsoluteThickness[1.6], RGBColor[accent], Opacity[#]] & /@ {1, 0.62, 0.42, 0.3}),
   AspectRatio -> 0.46, ImageSize -> 560, Background -> None];
Scan[Function[f, SetOptions[f, familyStyle]], {ListLinePlot, ListPlot, Plot, ListLogLogPlot, ListLogPlot, ListLogLinearPlot}];

readme = Import[FileNameJoin[{root, "README.md"}], "Text", CharacterEncoding -> "UTF8"];
opening = First[StringSplit[readme, "\n## ", 2]];
example = First[StringCases[readme, "\n## A first example\n" ~~ x : Shortest[___] ~~ "\n## " :> x], ""];
(* {code, the picture that follows it or None} for every block *)
blocks = Function[piece, With[{parts = StringSplit[piece, "```", 2]},
     {First[parts], First[StringCases[Last[parts], StartOfString ~~ Whitespace ~~ ("" | ("<p" ~~ Shortest[___] ~~ ">")) ~~ "<img" ~~ Shortest[___] ~~
          "src=\"Documentation/readme_" ~~ name : Shortest[___] ~~ ".svg\"" :> name], None]}]] /@
    Join[Rest[StringSplit[opening, "```mathematica\n"]], Rest[StringSplit[example, "```mathematica\n"]]];
only = Environment["ONLY"];
(* a pure function, so that the names of the README's code meet no variable of this script *)
Scan[Function[{block$}, With[{result$ = ToExpression[First[block$]], name$ = Last[block$]},
    If[StringQ[name$] && (only === $Failed || StringContainsQ[only, name$]),
      Export[FileNameJoin[{out, name$ <> ".pdf"}], result$ /. g_Graphics :> Show[g, BaseStyle -> {FontFamily -> "TeX Gyre Pagella"}], Background -> None]; Print[name$]]]], blocks];
