# What explains the GMV increase?

A manager comparing the six months ending July 2018 with the preceding six months needs to know whether larger baskets or more orders explain growth. A second question is whether delivery performance warrants intervention.

## Findings

Delivered GMV rose from BRL 4,448,790.58 to BRL 5,454,903.48. Priced orders increased from 32,692 to 39,363. Holding prior AOV fixed attributes BRL 907,802.58 of the BRL 1,006,112.90 increase to volume. Revaluing current baskets accounts for BRL 98,310.32. These periods span different shopping seasons and differ in calendar length.

Health and Beauty contributed BRL 214,180.76 of the increase. São Paulo contributed BRL 545,503.71 on the geographic breakdown. An order can contribute to both figures. Use the state filter before examining categories to measure their intersection.

![GMV change and contributors](diagnosis.png)

## Management response

1. Inspect São Paulo’s order counts and category mix. Test a limited fulfillment capacity adjustment against comparable routes and track dispatch time, on-time rate and freight per order. Cost data is required to estimate savings.
2. Examine delivery promises where late volume is high. Across the full history, the gap in low-rating rates between late and on-time orders was 53.13 percentage points. Restricting responses to known times at or after delivery reduced it to 10.20 points. Track response timing alongside ratings before interpreting a change as a service effect.
3. Use short forecast horizons for a trial. Seven-day GMV WAPE was 20.70% versus 35.08% at 90 days on different holdouts. Re-evaluate on successive periods before committing resources.

## Reproduction

Start with the six-month overview, open Root causes, alternate category and state, then select São Paulo. Clear filters before opening Forecasting and selecting All history. The [analysis](sql_analysis.md) documents timing sensitivity. The [sample report](sample-executive.pdf) shows the São Paulo selection. All recommendations are proposals for evaluation.
