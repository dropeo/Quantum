-- Vendas diárias por loja e categoria. Alimenta o dashboard e o modelo de previsão.
CREATE OR REPLACE TABLE mart_daily_sales AS
SELECT
    s.order_date                     AS date,
    s.store_id,
    p.category,
    count(DISTINCT s.order_id)       AS orders,
    sum(s.quantity)                  AS units,
    round(sum(s.net_amount), 2)      AS net_amount,
    round(sum(s.gross_amount), 2)    AS gross_amount,
    round(sum(s.margin_amount), 2)   AS margin_amount
FROM fct_sales AS s
JOIN dim_product AS p USING (product_id)
GROUP BY ALL
ORDER BY date, store_id, category;
