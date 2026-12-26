"""Chronological evaluation on final historical outcomes by purchase day."""

from datetime import date, timedelta

import numpy as np
from sklearn.ensemble import IsolationForest
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import SimpleExpSmoothing


def arima(y, h):
    fit = ARIMA(y, order=(1, 1, 0)).fit()
    if not fit.mle_retvals["converged"]:
        raise ValueError("Unstable fit")
    return fit.forecast(h)


MODELS = {
    "Last observation": lambda y, h: np.repeat(y[-1], h),
    "Weekly seasonal": lambda y, h: np.resize(y[-7:], h),
    "28-day mean": lambda y, h: np.repeat(y[-28:].mean(), h),
    "Exponential smoothing": lambda y, h: (
        SimpleExpSmoothing(y, initialization_method="estimated").fit().forecast(h)
    ),
    "ARIMA (1,1,0)": arima,
}


def predict(model, y, h):
    result = np.maximum(0, np.asarray(model(y, h), dtype=float))
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite prediction")
    return result


def evaluate(y, h):
    # Two expanding validation windows, then a separate out-of-sample test.
    if len(y) < 56 + 3 * h or y.sum() <= 0 or np.count_nonzero(y) < len(y) * 0.75:
        return None
    scores = []
    for name, model in MODELS.items():
        try:
            actual = y[-3 * h : -h]
            predicted = np.concatenate([predict(model, y[: -i * h], h) for i in [3, 2]])
            if not actual.sum():
                return None
            scores.append({"model": name, **errors(actual, predicted)})
        except (ValueError, np.linalg.LinAlgError, OverflowError):
            continue
    scores.sort(key=lambda r: r["mae"])
    for score in scores:
        model = MODELS[score["model"]]
        try:
            test = predict(model, y[:-h], h)
            future = predict(model, y, h)
        except (ValueError, np.linalg.LinAlgError, OverflowError):
            continue
        residuals = np.concatenate(
            [abs(y[-i * h : -(i - 1) * h] - predict(model, y[: -i * h], h)) for i in [3, 2]]
        )
        radius = float(np.quantile(residuals, 0.9, method="higher")) if h >= 30 else None
        return dict(
            model=score["model"],
            validation=scores,
            test=errors(y[-h:], test),
            radius=radius,
            predictions=future.tolist(),
            holdout=test.tolist(),
        )
    return None


def errors(actual, estimate):
    diff = abs(actual - estimate)
    return dict(
        mae=float(diff.mean()),
        rmse=float(np.sqrt(np.mean(diff**2))),
        wape=float(100 * diff.sum() / actual.sum()) if actual.sum() else None,
        mape=float(100 * np.mean(diff / actual)) if actual.min() > 0 else None,
    )


def forecast(data, target, h):
    days = []
    for row in data:
        if row["complete"]:
            if days and date.fromisoformat(row["period"]) - date.fromisoformat(
                days[-1]["period"]
            ) != timedelta(days=1):
                days = []
            days.append(row)
    values = np.array([x.get(target) or 0 for x in days], dtype=float)
    metrics = evaluate(values, h)
    if not metrics:
        return {
            "message": f"Need {56 + 3 * h} consecutive covered days, activity on at least 75% "
            "and positive validation totals. Try All history or a shorter horizon."
        }
    end = date.fromisoformat(days[-1]["period"])
    series = [
        {"date": x["period"], "actual": float(v), "test": p}
        for x, v, p in zip(days[-h:], values[-h:], metrics.pop("holdout"), strict=True)
    ]
    for i, v in enumerate(metrics.pop("predictions"), 1):
        radius = metrics["radius"]
        series.append(
            {
                "date": (end + timedelta(days=i)).isoformat(),
                "forecast": v,
                "low": max(v - radius, 0) if radius is not None else None,
                "high": v + radius if radius is not None else None,
            }
        )
    return dict(
        **metrics,
        series=series,
        target=target,
        horizon=h,
        start=days[0]["period"],
        end=end.isoformat(),
        days=len(days),
    )


CHECKS = {
    "orders": "Check calendar effects and order capture.",
    "gmv": "Inspect large baskets and category mix.",
    "late_pct": "Check delivery routes and carrier handoffs.",
    "cancellation_pct": "Inspect cancellations by category and seller.",
    "freight": "Check route and parcel mix against shipment volume.",
    "rating": "Read low ratings and compare review timing.",
}


def anomalies(data):
    alerts = []
    for field, action in CHECKS.items():
        series = np.array(
            [r.get(field) if r.get(field) is not None and r["complete"] else np.nan for r in data],
            float,
        )
        # Comparisons need a complete preceding calendar window.
        points = []
        for i in range(28, len(series)):
            sample = series[i - 28 : i]
            if not np.isfinite(series[i]) or not np.isfinite(sample).all():
                continue
            q1, q3 = np.quantile(sample, [0.25, 0.75])
            spread = 1.5 * (q3 - q1)
            center, sd = sample.mean(), sample.std()
            v = series[i]
            z = abs(v - center) / sd if sd else (0 if v == center else 10)
            methods = []
            if v < q1 - spread or v > q3 + spread:
                methods.append("IQR")
            if z >= 3:
                methods.append("Z-score")
            points.append((i, z, methods, q1 - spread, q3 + spread, center, sd))
        # Forest input is standardized surprise. Fit once on an earlier prefix only.
        outliers = set()
        if len(points) > 60:
            x = np.array([[v[1]] for v in points])
            forest = IsolationForest(n_estimators=50, contamination=0.03, random_state=17).fit(
                x[:60]
            )
            outliers = set(np.flatnonzero(forest.predict(x[60:]) < 0) + 60)
        for j, (i, z, methods, low, high, center, sd) in enumerate(points):
            if j in outliers and z >= 2:
                methods.append("Isolation Forest")
            if not methods:
                continue
            if "IQR" not in methods:
                radius = 3 if "Z-score" in methods else 2
                low, high = center - radius * sd, center + radius * sd
            alerts.append(
                dict(
                    metric=field,
                    date=data[i]["period"],
                    observed=series[i].item(),
                    low=float(max(0, low)),
                    high=float(high),
                    severity="High" if z >= 4 or len(methods) > 1 else "Review",
                    method=" + ".join(methods),
                    orders=data[i]["orders"],
                    action=action,
                )
            )
    alerts.sort(key=lambda x: (x["severity"] == "High", x["date"]), reverse=True)
    return {"alerts": alerts, "evaluated_days": sum(x["complete"] for x in data)}
