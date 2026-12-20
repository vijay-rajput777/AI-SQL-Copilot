from datetime import date

from app.models.schemas import QueryResult, ResultColumn
from app.services.chart_recommender import recommend_chart


def _r(cols: list[tuple[str, str]], rows: list[list[object]]) -> QueryResult:
    return QueryResult(
        columns=[ResultColumn(name=n, type=t) for n, t in cols],
        rows=rows,
        row_count=len(rows),
        truncated=False,
        duration_ms=1,
    )


def test_empty_result_has_no_chart() -> None:
    assert recommend_chart(_r([("n", "number")], [])) is None


def test_no_numeric_has_no_chart() -> None:
    assert recommend_chart(_r([("a", "string")], [["x"], ["y"]])) is None


def test_single_number_has_no_chart() -> None:
    assert recommend_chart(_r([("n", "number")], [[1]])) is None


def test_time_series_is_line() -> None:
    d = str(date(2024, 1, 1))
    spec = recommend_chart(_r([("m", "date"), ("s", "number")], [[d, 1], [d, 2]]))
    assert spec and spec.type == "line" and spec.x == "m" and spec.y == ["s"]


def test_category_numeric_is_bar() -> None:
    rows: list[list[object]] = [[f"c{i}", i] for i in range(12)]
    spec = recommend_chart(_r([("c", "string"), ("n", "number")], rows))
    assert spec and spec.type == "bar" and spec.x == "c"


def test_few_categories_is_pie() -> None:
    spec = recommend_chart(_r([("c", "string"), ("n", "number")], [["a", 1], ["b", 2], ["c", 3]]))
    assert spec and spec.type == "pie"


def test_negative_values_are_not_pie() -> None:
    spec = recommend_chart(_r([("c", "string"), ("n", "number")], [["a", -1], ["b", 2]]))
    assert spec and spec.type == "bar"


def test_too_many_categories_has_no_chart() -> None:
    rows: list[list[object]] = [[f"c{i}", i] for i in range(100)]
    assert recommend_chart(_r([("c", "string"), ("n", "number")], rows)) is None


def test_two_numbers_is_scatter() -> None:
    spec = recommend_chart(_r([("a", "number"), ("b", "number")], [[1, 2], [3, 4]]))
    assert spec and spec.type == "scatter" and spec.y == ["b"]
