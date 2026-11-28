// Query name: customers   (includes the RFM group from the EDA notebook)
let
    Source   = Csv.Document(File.Contents(ProjectFolder & "\data\processed\customers.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Headers  = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    Blanks   = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed    = Table.TransformColumnTypes(Blanks, {
        {"CustomerID", Int64.Type},
        {"CustomerName", type text},
        {"Segment", type text},
        {"AccountManager", type text},
        {"PaymentTerms", type text},
        {"Street", type text},
        {"City", type text},
        {"RegionName", type text}
    }, "en-US"),
    // --- RFM scores produced by python/notebooks/03_eda.ipynb ---
    RfmSource = Csv.Document(File.Contents(ProjectFolder & "\data\reports\eda\rfm_customers.csv"),
                 [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    RfmHeaders = Table.PromoteHeaders(RfmSource, [PromoteAllScalars = true]),
    // empty cells (e.g. no DeliveryDate yet) become null before typing
    RfmBlanks = Table.ReplaceValue(RfmHeaders, "", null, Replacer.ReplaceValue, Table.ColumnNames(RfmHeaders)),
    RfmTyped = Table.TransformColumnTypes(RfmBlanks, {
        {"CustomerID", Int64.Type},
        {"CustomerName", type text},
        {"Segment", type text},
        {"Recency", Int64.Type},
        {"Frequency", Int64.Type},
        {"Monetary", Currency.Type},
        {"R", Int64.Type},
        {"F", Int64.Type},
        {"M", Int64.Type},
        {"RFMGroup", type text}
    }, "en-US"),
    Joined   = Table.NestedJoin(Typed, {"CustomerID"}, RfmTyped, {"CustomerID"}, "RFM", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "RFM",
                 {"Recency", "Frequency", "Monetary", "R", "F", "M", "RFMGroup"},
                 {"RFM Recency Days", "RFM Orders", "RFM Revenue", "R Score", "F Score", "M Score", "RFMGroup"})
in
    Expanded
