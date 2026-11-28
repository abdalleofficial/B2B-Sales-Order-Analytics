// Query name: _Measures   (an empty table that only holds the DAX measures)
let
    Source = #table(type table [Placeholder = text], {})
in
    Source
