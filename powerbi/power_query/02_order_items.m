// Query name: order_items
// Paste into Home > New Source > Blank Query > Advanced Editor
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\order_items.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"LineID", type text},
        {"OrderID", type text},
        {"ProductCode", type text},
        {"ProductName", type text},
        {"Quantity", Int64.Type},
        {"UnitPrice", Currency.Type},
        {"UnitCost", Currency.Type},
        {"DiscountPct", Percentage.Type},
        {"GrossAmount", Currency.Type},
        {"DiscountAmount", Currency.Type},
        {"NetAmount", Currency.Type},
        {"CostAmount", Currency.Type},
        {"GrossProfit", Currency.Type},
        {"IsOffCatalogPrice", type logical},
        {"IsRetiredSKU", type logical}
    }, "en-US")
in
    Typed
