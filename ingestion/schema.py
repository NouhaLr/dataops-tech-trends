import pandera.pandas as pa

# The entry contract: what one batch from the HN API must look like before we load it.
hn_batch_schema = pa.DataFrameSchema(
    {
        "objectID": pa.Column(str, unique=True),
        "title": pa.Column(str, nullable=True),
        "url": pa.Column(str, nullable=True),
        "author": pa.Column(str, nullable=True),
        "points": pa.Column("Int64", pa.Check.ge(0), nullable=True),
        "num_comments": pa.Column("Int64", pa.Check.ge(0), nullable=True),
        "created_at_i": pa.Column("Int64", pa.Check.gt(1_100_000_000)),
    },
    strict=True,
    coerce=True,
)
# Entry contract for one batch of Wikipedia pageviews.
wiki_batch_schema = pa.DataFrameSchema(
    {
        "article": pa.Column(str),
        "day": pa.Column(str, pa.Check.str_matches(r"^\d{8}$")),  # YYYYMMDD
        "views": pa.Column("Int64", pa.Check.ge(0)),
    },
    strict=True,
    coerce=True,
    unique=["article", "day"],  # one row per article and day
)
