-- How do recorded credit card payments vary with installments?
-- Groups delivered credit card transactions by installment count.
-- Unknown installments stay separate. A transaction amount may cover part of an order.
SELECT installments, count(*) AS transactions, round(avg(amount),2) AS mean_payment_brl,
       sum(amount) AS total_payment_brl
FROM warehouse.fact_payments JOIN warehouse.delivered USING (order_id)
WHERE method='credit_card' GROUP BY installments ORDER BY installments NULLS LAST;
