# Business questions

The SQL files run against the populated PostgreSQL warehouse. See the [KPI dictionary](kpi_dictionary.md) for eligibility and [execution guide](sql_analysis.md) for reproducible checks. Each query includes its method and interpretation.

## Sales and coverage

1. [What is the historical baseline?](../sql/business_queries/01_executive.sql) Compare merchandise, freight and payments separately. Rates use different eligible populations.
2. [How much of order volume reaches each status?](../sql/business_queries/02_status_mix.sql) A non-delivered status is not necessarily a cancellation.
3. [Which months support sales comparisons?](../sql/business_queries/03_coverage.sql) A missing sales day suppresses comparison. Coverage does not prove that the source is complete.
4. [Where did delivered GMV accelerate or decline?](../sql/business_queries/04_monthly_growth.sql) Read null growth as an unavailable comparison. A zero baseline also yields null.
5. [How does daily GMV compare with its trailing week?](../sql/business_queries/05_daily_momentum.sql) The running total includes known sales only. Gaps stay visible in daily GMV.
6. [Which complete purchase weeks carried the most orders?](../sql/business_queries/06_weekly_peaks.sql) High-volume weeks can guide investigation of fulfillment demand. They do not establish capacity.
7. [How does typical delivered volume vary by weekday?](../sql/business_queries/07_weekday_mix.sql) Monday is 1. Compare daily means alongside the number of observed days.
8. [Do larger baskets carry higher freight relative to item prices?](../sql/business_queries/08_basket_size.sql) The ratio is a charge share. It does not measure shipping cost.

## Payments

9. [Which methods accounted for the largest share of recorded payments?](../sql/business_queries/09_method_mix.sql) Orders with split tender appear in multiple method counts. Payment amounts are additive.
10. [How do recorded credit card payments vary with installments?](../sql/business_queries/10_installments.sql) Unknown installments stay separate. A transaction amount may cover part of an order.
11. [How often do buyers combine payment methods?](../sql/business_queries/11_tender_combinations.sql) Compare order cohorts without summing an order repeatedly across its tenders.
12. [How often do payment records differ from item prices plus freight?](../sql/business_queries/12_payment_alignment.sql) Differences warrant data review. They are not verified losses or profit.

## Customers

13. [What share of delivered GMV comes from repeat buyers?](../sql/business_queries/13_repeat_mix.sql) Repeat means at least two observed delivered orders. The observation window limits this classification.
14. [How long elapses between qualifying purchases?](../sql/business_queries/14_purchase_gaps.sql) Intervals are weighted by purchase pairs. A same-day return can have zero days.
15. [How many active buyers were first observed each month?](../sql/business_queries/15_buyer_acquisition.sql) First observed may be later than the buyer’s actual first purchase.
16. [Which acquisition cohorts returned over subsequent months?](../sql/business_queries/16_cohort_retention.sql) Month zero is the acquisition month. Null retention signals limited coverage.
17. [What proportion returned within 90 days of first purchase?](../sql/business_queries/17_first_repeat.sql) Only buyers first observed in a comparable month qualify. Earlier unseen history remains possible.
18. [How do historical customer segments differ?](../sql/business_queries/18_rfm_segments.sql) Segment labels are descriptive. They do not estimate future churn.
19. [Where are repeat buyers concentrated?](../sql/business_queries/19_buyer_regions.sql) Last observed purchase location may differ from residence.
20. [How concentrated is delivered spend across customers?](../sql/business_queries/20_buyer_concentration.sql) Ties can cross group boundaries. The first bucket contains the highest observed spend.

## Products and categories

21. [Which categories contribute most to delivered GMV?](../sql/business_queries/21_category_mix.sql) GMV shares are additive. An order can include multiple categories.
22. [How many products account for the first 80% and next 15% of GMV?](../sql/business_queries/22_abc.sql) Boundary-crossing products stay in the earlier band. This measures contribution, not inventory turnover.
23. [Which products lead each category by units sold?](../sql/business_queries/23_category_leaders.sql) Ties share a rank, so the top three ranks can include more than three products.
24. [How many products had little or no delivered demand?](../sql/business_queries/24_slow_products.sql) Low observed demand may reflect limited exposure. Stock information is unavailable.
25. [Where are product price ranges widest?](../sql/business_queries/25_price_spread.sql) A wide interquartile range can reflect differences in product mix.
26. [Which categories have the highest observed cancellation rates?](../sql/business_queries/26_category_cancellations.sql) Orders without item lines cannot be assigned to a category.
27. [Where do freight charges represent the largest share of merchandise?](../sql/business_queries/27_freight_burden.sql) Use this for pricing investigation. Freight charges cannot measure carrier expenses.
28. [How does delivery duration vary with recorded item weight?](../sql/business_queries/28_weight_delivery.sql) Weight bands describe product mix. Distance and handling can confound comparisons.

## Sellers

29. [Which sellers contribute most to delivered GMV?](../sql/business_queries/29_seller_leaders.sql) Order counts overlap for multi-seller baskets.
30. [Which sufficiently observed sellers have lower on-time rates?](../sql/business_queries/30_seller_service.sql) Shared delivery and review outcomes cannot isolate seller responsibility.
31. [Which seller-linked portfolios show high cancellations?](../sql/business_queries/31_seller_cancellations.sql) Cancellations cannot be attributed to one seller without supporting evidence.
32. [Which sellers experienced large month-to-month GMV changes?](../sql/business_queries/32_seller_trends.sql) Gaps in observed seller activity suppress the comparison.
33. [How common are multi-seller baskets?](../sql/business_queries/33_shared_orders.sql) Different product and region mixes can influence the differences.

## Geography

34. [Which customer states combine high GMV and service gaps?](../sql/business_queries/34_state_performance.sql) Regional differences need context about distance and seller mix.
35. [Which origin and destination state pairs have longer delivery tails?](../sql/business_queries/35_lanes.sql) State pairs approximate routes. A shared order can appear on multiple seller links.
36. [How reliable are ZIP-based customer coordinates?](../sql/business_queries/36_location_coverage.sql) Avoid precise mapping of ambiguous prefixes. Coordinates represent medians.

## Logistics

37. [How long do deliveries take and how far do late orders miss the estimate?](../sql/business_queries/37_delivery_profile.sql) Mean delay is conditional on being late and excludes on-time orders.
38. [Are orders early, on the estimated day or overdue?](../sql/business_queries/38_promise_bands.sql) A delivery on the promised day is on time regardless of hour.
39. [How do approval and dispatch times vary by delivery outcome?](../sql/business_queries/39_processing_times.sql) Missing and reversed timestamps lower the eligible samples for each interval.
40. [When did delivery performance deteriorate?](../sql/business_queries/40_monthly_service.sql) Do not interpret sparse months as sustained trends.

## Reviews

41. [What fraction of submitted reviews gave each score?](../sql/business_queries/41_review_distribution.sql) This distribution weights each event, while the executive average weights each rated order.
42. [How did customer satisfaction and review coverage change?](../sql/business_queries/42_monthly_satisfaction.sql) Low-score share includes order averages at or below two. Response selection can influence the trend.
43. [Which product categories have frequent low ratings?](../sql/business_queries/43_category_rating.sql) An order-level rating may reflect other items or delivery.
44. [How does low-rating prevalence differ between late and on-time deliveries?](../sql/business_queries/44_delay_reviews.sql) Differences are unadjusted associations. Use the statistics notebook for effect sizes and limitations.
45. [How often is the review creation date earlier than recorded delivery?](../sql/business_queries/45_review_timing.sql) Creation dates describe review records. They do not prove when the customer formed an opinion.
