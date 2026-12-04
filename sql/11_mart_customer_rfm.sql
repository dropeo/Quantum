-- Recência, frequência e valor por cliente, à data da última venda registada.
CREATE OR REPLACE TABLE mart_customer_rfm AS
WITH ref AS (
    SELECT max(order_date) AS ref_date FROM fct_sales
),
orders AS (
    SELECT
        customer_id,
        order_id,
        any_value(order_date)   AS order_date,
        any_value(store_id)     AS store_id,
        sum(net_amount)         AS order_value
    FROM fct_sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id, order_id
),
store_rank AS (
    SELECT
        customer_id,
        store_id,
        row_number() OVER (PARTITION BY customer_id ORDER BY count(*) DESC, store_id) AS rn
    FROM orders
    GROUP BY customer_id, store_id
)
SELECT
    o.customer_id,
    min(o.order_date)                                           AS first_order_date,
    max(o.order_date)                                           AS last_order_date,
    date_diff('day', max(o.order_date), any_value(r.ref_date))  AS recency_days,
    count(*)                                                    AS frequency,
    round(sum(o.order_value), 2)                                AS monetary,
    round(avg(o.order_value), 2)                                AS avg_order_value,
    round(avg(CASE WHEN o.store_id = 'S07' THEN 1 ELSE 0 END), 3) AS online_share,
    any_value(sr.store_id)                                      AS main_store_id
FROM orders AS o
CROSS JOIN ref AS r
LEFT JOIN store_rank AS sr ON sr.customer_id = o.customer_id AND sr.rn = 1
GROUP BY o.customer_id
ORDER BY o.customer_id;
