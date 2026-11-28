// Query name: orders
// Paste into Home > New Source > Blank Query > Advanced Editor
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\orders.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"OrderID", type text},
        {"CustomerID", Int64.Type},
        {"OrderDate", type date},
        {"OrderDateTime", type datetime},
        {"CustomerCity", type text},
        {"RegionName", type text},
        {"ShipToCity", type text},
        {"BillToCity", type text},
        {"Channel", type text},
        {"Status", type text},
        {"Priority", type text},
        {"LineCount", Int64.Type},
        {"Units", Int64.Type},
        {"GrossAmount", Currency.Type},
        {"DiscountAmount", Currency.Type},
        {"NetRevenue", Currency.Type},
        {"CostAmount", Currency.Type},
        {"GrossProfit", Currency.Type},
        {"ShipmentID", type text},
        {"ShipMode", type text},
        {"ShipDate", type date},
        {"DeliveryDate", type date},
        {"DaysToShip", Int64.Type},
        {"DeliveryDays", Int64.Type},
        {"OrderToDeliveryDays", Int64.Type},
        {"IsOriginalData", type logical}
    }, "en-US")
in
    Typed
