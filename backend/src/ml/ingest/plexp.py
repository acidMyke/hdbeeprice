import polars as pl


def norm_block_expr(col_name: str) -> pl.Expr:
    return (
        pl.col(col_name)
        .cast(pl.String)
        .fill_null("")
        .str.strip_chars()
        .str.to_uppercase()
        .str.replace(r"^0+(.+)$", "$1")
    )


def norm_street_expr(col_name: str) -> pl.Expr:
    return (
        pl.col(col_name)
        .cast(pl.String)
        .fill_null("")
        .str.strip_chars()
        .str.to_uppercase()
        .str.replace_all(r"\s+", " ")
    )


def norm_postal_expr(col_name: str) -> pl.Expr:
    cleaned = pl.col(col_name).cast(pl.String).fill_null("").str.strip_chars()
    return (
        pl.when(cleaned.str.contains(r"^\d{5,6}$"))
        .then(cleaned.str.zfill(6))
        .otherwise(pl.lit(None, dtype=pl.String))
    )
