// Query name: calendar
// Paste into Home > New Source > Blank Query > Advanced Editor
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\calendar.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"Date", type date},
        {"Year", Int64.Type},
        {"Quarter", type text},
        {"MonthNumber", Int64.Type},
        {"MonthName", type text},
        {"YearMonth", type text},
        {"MonthStart", type date},
        {"WeekdayNumber", Int64.Type},
        {"Weekday", type text}
    }, "en-US")
in
    Typed
