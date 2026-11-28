// Query name: inventory
// Paste into Home > New Source > Blank Query > Advanced Editor
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\inventory.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"ProductCode", type text},
        {"ProductName", type text},
        {"MonthStart", type date},
        {"Month", type text},
        {"InventoryUnits", Int64.Type}
    }, "en-US")
in
    Typed
