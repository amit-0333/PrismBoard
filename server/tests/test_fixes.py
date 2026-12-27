import duckdb

from app.core.errors import AccessDeniedError
from app.semantic.query import SemanticQuery as Q


def run(layer, user="vikram", **kw):
    return layer.run(Q(**kw), layer.user(user))


def test_growth_does_not_change_revenue(layer):
    tr = {"start": "2026-03-15", "end": "2026-05-31"}
    plain = run(layer, metrics=["net_revenue"], grain="month", time_range=tr).rows
    grown = run(layer, metrics=["net_revenue", "revenue_growth_pct"], grain="month", time_range=tr)
    assert [r["net_revenue"] for r in plain] == [r["net_revenue"] for r in grown.rows]
    assert grown.rows[0]["revenue_growth_pct"] is None


def test_overlapping_and_incomplete_comparisons(layer):
    overlap = run(
        layer,
        metrics=["net_revenue"],
        compare="previous_year",
        time_range={"start": "2025-12-01", "end": "2026-11-30"},
    ).rows[0]
    assert overlap["net_revenue__previous"] > 0
    short = run(layer, metrics=["net_revenue"], compare="previous_year").rows[0]
    assert short["net_revenue__previous"] is None
    long = {"start": "2025-06-01", "end": "2026-11-30"}
    prior = {"start": "2024-06-01", "end": "2025-11-30"}
    assert run(layer, metrics=["orders"], compare="previous_year", time_range=long).rows
    assert run(layer, metrics=["orders"], time_range=prior).rows


def test_cut_results_keep_newest_and_say_so(layer):
    r = run(
        layer,
        metrics=["orders"],
        dimensions=["product", "city"],
        grain="day",
        time_range={"preset": "last_30_days"},
    )
    assert len(r.rows) == 500
    assert r.rows[-1]["period"] == "2026-11-30"
    assert any("cut" in n for n in r.compiled.notes)


def test_city_outside_region_is_denied(layer):
    try:
        run(
            layer,
            "anjali",
            metrics=["orders"],
            filters=[{"dimension": "city", "values": ["Delhi"]}],
        )
    except AccessDeniedError:
        return
    raise AssertionError("expected access denied")


def test_synthetic_data(warehouse):
    con = duckdb.connect(str(warehouse), read_only=True)

    def one(sql):
        return con.execute(sql).fetchone()

    assert one(
        "SELECT MIN(satisfaction_score), MAX(satisfaction_score), "
        "COUNT(DISTINCT satisfaction_score) FROM fact_order_lines"
    ) == (0, 100, 101)
    assert one("SELECT COUNT(*) FROM fact_order_lines WHERE is_outlier")[0] > 0
    assert (
        one(
            "SELECT COUNT(*) FROM dim_date WHERE date_day NOT IN "
            "(SELECT order_date FROM fact_orders)"
        )[0]
        == 0
    )
