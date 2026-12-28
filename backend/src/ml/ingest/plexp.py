import re

import polars as pl


def norm_block(val: str) -> str:
    if val is None:
        return ""
    s = str(val).strip().upper()
    return re.sub(r"^0+(.+)$", r"\1", s)


def norm_block_expr(col_name: str) -> pl.Expr:
    return (
        pl.col(col_name)
        .cast(pl.String)
        .fill_null("")
        .str.strip_chars()
        .str.to_uppercase()
        .str.replace(r"^0+(.+)$", "$1")
    )


def norm_street(val: str) -> str:
    if val is None:
        return ""
    s = str(val).strip().upper()
    return re.sub(r"\s+", " ", s)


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


def parse_remaining_lease_expr(col_name: str) -> pl.Expr:
    raw = pl.col(col_name).cast(pl.String).fill_null("").str.strip_chars()
    years_part = raw.str.extract(r"(\d+)\s+year", 1).cast(pl.Float64)
    months_part = raw.str.extract(r"(\d+)\s+month", 1).cast(pl.Float64).fill_null(0.0)
    numeric_only = raw.cast(pl.Float64, strict=False)
    return (
        pl.when(years_part.is_not_null())
        .then(years_part + months_part / 12.0)
        .otherwise(numeric_only)
    )


def flat_type_to_room_count_expr(col_name: str) -> pl.Expr:
    normalized = pl.col(col_name).cast(pl.String).str.strip_chars().str.to_uppercase()
    return (
        pl.when(normalized == "1 ROOM")
        .then(1)
        .when(normalized == "2 ROOM")
        .then(2)
        .when(normalized == "3 ROOM")
        .then(3)
        .when(normalized == "4 ROOM")
        .then(4)
        .when(normalized == "5 ROOM")
        .then(5)
        .when(normalized == "EXECUTIVE")
        .then(5)
        .when(normalized == "MULTI-GENERATION")
        .then(6)
        .otherwise(4)
        .cast(pl.Int32)
    )


def station_name_to_type(col_name) -> pl.Expr:
    normalized = pl.col(col_name).cast(pl.String).str.strip_chars().str.to_uppercase()
    return (
        pl.when(normalized.str.ends_with("MRT STATION"))
        .then(pl.lit("MRT"))
        .otherwise(pl.lit("LRT"))
    )


JURONG_REGION_LINE_PREFIXES = ["JS", "JE", "JW"]
CROSS_ISLAND_LINE_PREFIXES = ["CR", "CP"]
DOWNTOWN_LINE_PREFIXES = ["DE"]


def station_code_to_line_code(col_name) -> pl.Expr:
    prefix = pl.col(col_name).str.slice(0, 2)
    return (
        pl.when(prefix.is_in(JURONG_REGION_LINE_PREFIXES))
        .then(pl.lit("JRL"))
        .when(prefix.is_in(CROSS_ISLAND_LINE_PREFIXES))
        .then(pl.lit("CRL"))
        .when(prefix.is_in(DOWNTOWN_LINE_PREFIXES))
        .then(pl.lit("DTL"))
        .otherwise(prefix + pl.lit("L"))
    )
