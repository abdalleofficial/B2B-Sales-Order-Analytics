// Query name: invoices
// Paste into Home > New Source > Blank Query > Advanced Editor
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\invoices.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"InvoiceID", type text},
        {"OrderID", type text},
        {"InvoiceDate", type date},
        {"InvoiceAmount", Currency.Type},
        {"AmountPaid", Currency.Type},
        {"Outstanding", Currency.Type},
        {"PaymentStatus", type text},
        {"LastPayDate", type date},
        {"DaysToPay", Int64.Type}
    }, "en-US")
in
    Typed
