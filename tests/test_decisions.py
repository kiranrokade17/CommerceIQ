import numpy as np
import pytest
from app.analytics.models import anomalies, errors, evaluate
from app.api.decisions import Scenario, simulate
from pydantic import ValidationError


def test_chronology():
    y = np.random.default_rng(11).uniform(1, 128, 127)
    first = evaluate(y, 7)
    y[-7:] += 120
    second = evaluate(y, 7)
    assert first["validation"] == second["validation"]
    assert first["holdout"] == second["holdout"]
    assert first["test"] != second["test"]
    assert evaluate(y, 90) is None
    assert errors(np.array([0, 3]), np.array([1, 2]))["mape"] is None


def test_scenario():
    base = {
        "gmv": 900,
        "delivered": 9,
        "orders": 10,
        "customers": 8,
        "cancellation_pct": 10,
        "repeat_pct": 25,
        "freight": 45,
        "late_pct": 25,
        "late": 2,
        "timed": 8,
        "aov": 100,
    }
    assert all(x["change"] == 0 for x in simulate(base, Scenario()))
    result = {
        x["metric"]: x["scenario"]
        for x in simulate(
            base, Scenario(growth=10, cancellation_pct=0, repeat_pct=75, late_pct=100)
        )
    }
    assert result["gmv"] == pytest.approx(1100)
    assert result["delivered"] == pytest.approx(11)
    with pytest.raises(ValidationError):
        Scenario(late_pct=101)


def test_alert_requires_prior_coverage():
    days = [
        {"period": str(i), "orders": 20 if i < 28 else 300, "complete": True}
        for i in range(29)
    ]
    assert anomalies(days)["alerts"][0]["date"] == "28"
    days[3]["complete"] = False
    assert not anomalies(days)["alerts"]
