// Query name: sales_targets
// Paste into Home > New Source > Blank Query > Advanced Editor
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\sales_targets.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"MonthStart", type date},
        {"Month", type text},
        {"TargetRevenue", Currency.Type}
    }, "en-US")
in
    Typed
