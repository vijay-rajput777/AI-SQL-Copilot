"""Deterministic, rule-based chart suggestion from result column types and cardinality."""

from app.models.schemas import ChartSpec, QueryResult

MAX_PIE_SLICES = 8
MAX_BAR_CATEGORIES = 30
_TEMPORAL = {"date", "datetime"}


def recommend_chart(result: QueryResult) -> ChartSpec | None:
    cols = result.columns
    if result.row_count == 0 or not cols:
        return None
    idx = {c.name: i for i, c in enumerate(cols)}
    numeric = [c.name for c in cols if c.type == "number"]
    temporal = [c.name for c in cols if c.type in _TEMPORAL]
    categorical = [c.name for c in cols if c.type in {"string", "boolean"}]
    if not numeric:
        return None

    def distinct(name: str) -> int:
        i = idx[name]
        return len({repr(r[i]) for r in result.rows})

    if temporal and result.row_count >= 2:
        return ChartSpec(
            type="line", x=temporal[0], y=numeric, reason="Time column plus numeric measures"
        )
    if categorical:
        x = categorical[0]
        n = distinct(x)
        if n <= MAX_BAR_CATEGORIES:
            if (
                len(numeric) == 1
                and 2 <= n <= MAX_PIE_SLICES
                and _is_share(result, numeric[0], idx)
            ):
                return ChartSpec(
                    type="pie", x=x, y=numeric, reason="Few categories with non-negative values"
                )
            return ChartSpec(
                type="bar", x=x, y=numeric[:3], reason="Categorical column plus numeric measures"
            )
        return None
    if len(numeric) >= 2 and result.row_count >= 2:
        return ChartSpec(type="scatter", x=numeric[0], y=[numeric[1]], reason="Two numeric columns")
    return None


def _is_share(result: QueryResult, col: str, idx: dict[str, int]) -> bool:
    values = [r[idx[col]] for r in result.rows]
    return all(isinstance(v, int | float) and v >= 0 for v in values if v is not None)
