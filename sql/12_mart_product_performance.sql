-- Desempenho por produto: totais, peso na categoria e tendência dos últimos 90 dias.
CREATE OR REPLACE TABLE mart_product_performance AS
WITH ref AS (
    SELECT max(order_date) AS ref_date FROM fct_sales
),
totals AS (
    SELECT
        s.product_id,
        sum(s.quantity)                                                       AS units,
        round(sum(s.net_amount), 2)                                           AS net_amount,
        round(sum(s.margin_amount), 2)                                        AS margin_amount,
        count(DISTINCT s.order_id)                                            AS orders,
        round(avg(s.discount_pct), 2)                                         AS avg_discount_pct,
        sum(s.net_amount) FILTER (WHERE s.order_date > r.ref_date - 90)       AS net_last_90,
        sum(s.net_amount) FILTER (WHERE s.order_date <= r.ref_date - 90
                                    AND s.order_date > r.ref_date - 180)      AS net_prev_90
    FROM fct_sales AS s
    CROSS JOIN ref AS r
    GROUP BY s.product_id
)
SELECT
    p.product_id,
    p.name,
    p.category,
    t.units,
    t.net_amount,
    t.margin_amount,
    round(t.margin_amount / nullif(t.net_amount, 0), 4)                       AS margin_pct,
    t.orders,
    t.avg_discount_pct,
    round(t.net_amount / sum(t.net_amount) OVER (PARTITION BY p.category), 4) AS category_share,
    rank() OVER (PARTITION BY p.category ORDER BY t.net_amount DESC)          AS category_rank,
    round(coalesce(t.net_last_90, 0), 2)                                      AS net_last_90,
    round(coalesce(t.net_prev_90, 0), 2)                                      AS net_prev_90,
    round(t.net_last_90 / nullif(t.net_prev_90, 0) - 1, 4)                    AS growth_90d
FROM totals AS t
JOIN dim_product AS p USING (product_id)
ORDER BY t.net_amount DESC;
