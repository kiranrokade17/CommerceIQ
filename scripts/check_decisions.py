"""Exercise the decision APIs against the committed Olist warehouse."""

import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "backend"), str(root)]
from app.main import app
from fastapi.testclient import TestClient

from pipelines.validate import write_report


def check():
    client = TestClient(app)

    def get(path, **params):
        r = client.get("/api/v1/" + path, params=params)
        r.raise_for_status()
        return r.json()

    opts = {"start": "2018-02-01", "end": "2018-07-31"}
    impact = get("analytics/root-causes", **opts)
    assert abs(impact["volume"] + impact["basket"] - impact["change"]) < 0.01
    for items in impact["groups"].values():
        assert abs(sum(x["change"] for x in items) - impact["change"]) < 0.01
    assert len(get("insights", **opts)["cards"]) == 6
    alerts = get("anomalies", **opts)["alerts"]
    assert len(alerts) > 0
    scenario = client.post("/api/v1/simulator", params=opts, json={})
    scenario.raise_for_status()
    assert all(abs(x["change"] or 0) < 1e-6 for x in scenario.json()["results"])
    results = []
    for target in ["orders", "gmv"]:
        for horizon in [7, 30, 90]:
            result = get("forecasting", target=target, horizon=horizon)
            assert len(result["series"]) == 2 * horizon, result
            print(target, horizon, result["model"], result["test"], flush=True)
            results.append(result)
    write_report(
        {"forecasts": results, "diagnosis": impact, "alerts": len(alerts)},
        root / "reports/decisions.json",
    )


if __name__ == "__main__":
    check()
