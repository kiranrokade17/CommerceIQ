# Forecasting and decision methods

## Daily historical evaluation

Use **All history** to reproduce the table below. The series runs from February 1, 2017 through July 31, 2018. The latest continuous run of months with delivered purchases every day defines coverage. Apply selected filters within that range. Days with no matching activity count as zero. Order volume includes all selected statuses. Merchandise uses final delivered prices grouped by purchase date. Final delivery status may become known weeks after purchase. This evaluates a finalized historical series and cannot estimate performance at a live order desk.

For horizon H, require 56 + 3H observations, positive validation volume, and positive observations on at least 75% of days. The first expanding training period ends 3H days before the series ends. Forecast H days, extend training by H days and repeat. Rank candidates by mean absolute error across those two windows. Evaluate the selected model once on the last H days. Refit on all eligible history for the projection. Candidates that fail to fit or produce nonfinite results are excluded. No future daily values enter the model fit at a given origin. Availability screening uses the full historical selection.

Candidates repeat the last observation, repeat the previous week, hold the previous 28-day mean, fit simple exponential smoothing, or fit ARIMA(1,1,0). Forecasts have a floor of zero. Error metrics use raw precision. MAE averages absolute errors, RMSE takes the square root of mean squared error, WAPE divides summed absolute errors by summed actuals and MAPE averages absolute percentage errors. Zero total excludes WAPE and any zero actual excludes MAPE.

| Target | Days | Selected | Test MAE | Test RMSE | WAPE | MAPE |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Orders | 7 | ARIMA | 54.00 | 65.08 | 22.53% | 26.74% |
| Orders | 30 | 28-day mean | 53.87 | 62.71 | 26.36% | 31.02% |
| Orders | 90 | 28-day mean | 56.96 | 69.54 | 27.30% | 34.06% |
| GMV in BRL | 7 | ARIMA | 7,088.32 | 8,632.86 | 20.70% | 24.20% |
| GMV in BRL | 30 | Exponential smoothing | 8,272.00 | 10,059.33 | 29.40% | 30.84% |
| GMV in BRL | 90 | Last observation | 10,261.25 | 11,932.93 | 35.08% | 46.32% |

The default six-month screen uses a shorter training series. Results can differ. Dashed bands for 30 and 90 days use the 90th percentile of absolute validation errors pooled across leads, centered on the forecast with a zero floor. The same errors inform model selection, so the bands are descriptive and lack independent coverage calibration. Seven days provides only 14 validation errors and has no band. A single test window per horizon and an unusually short history limit generalization.

[Notebook 07](../notebooks/07_forecast_evaluation.ipynb) and [the independent run script](../scripts/check_decisions.py) use the production implementation. Inspect reports/decisions.json for per-model scores.

## Anomaly screening

Check daily orders, GMV, late rate, cancellation rate, freight charges and average rating. Each point needs 28 consecutive valid preceding values. The primary flags are outside Q1 − 1.5 IQR or Q3 + 1.5 IQR, or at least three population standard deviations away. A departure from a constant baseline receives the high-severity flag. After 60 eligible windows a seeded 50-tree Isolation Forest with 3% contamination evaluates standardized absolute changes against those first 60 windows. It can add flags at two deviations or above. High priority means multiple methods agree or deviation reaches four. The evidence table shows IQR fences when triggered, otherwise the applicable deviation bounds. These are investigation prompts. Holiday effects, sample sizes and order mix can drive flags.

## Decision rules

- GMV variance equals the change in priced order count times prior AOV plus the change in AOV times current priced count. Each independent category, customer state or seller breakdown allocates matching item amounts. Only the 15 largest absolute changes are shown individually. Both periods must have complete coverage. Counts can overlap across sellers and categories.
- Insights compare six KPIs to the matched prior selection. A negative direction relative to the goal receives medium priority, rising to high at 10% of baseline magnitude. Other results are monitored. Priority is a business rule with no significance test.
- The simulator uses a scale factor of (1 + growth/100) × (100 − new cancellation rate) / (100 − original cancellation rate). Multiply delivered counts, timed deliveries and buyers by that factor. Scale GMV and freight separately with their own percentage assumptions. Apply the new late and repeat rates only to their corresponding counts. Other status mix and service eligibility are held proportional. Fractional outcomes are expectations. Independent inputs can imply infeasible buyer or order combinations. No revenue gain from repeat behavior is assumed.
- Historical RFM uses the last eligible purchase plus one day. See the [dashboard guide](dashboard_guide.md) for the segment hierarchy. Customers with little follow-up time have fewer opportunities to return.
