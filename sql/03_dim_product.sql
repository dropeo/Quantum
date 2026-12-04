CREATE OR REPLACE TABLE dim_product AS
SELECT
    sku                                                     AS product_id,
    name,
    category,
    list_price,
    unit_cost,
    round((list_price - unit_cost) / list_price, 4)         AS list_margin_pct,
    CASE
        WHEN list_price < 25 THEN 'Até 25 €'
        WHEN list_price < 75 THEN '25 a 75 €'
        WHEN list_price < 150 THEN '75 a 150 €'
        ELSE 'Mais de 150 €'
    END                                                     AS price_band
FROM stg_products
ORDER BY sku;
