-- Facto de vendas ao nível da linha de encomenda.
-- Valores sem IVA. gross = preço de tabela, net = preço pago.
CREATE OR REPLACE TABLE fct_sales AS
SELECT
    row_number() OVER (ORDER BY o.order_date, i.order_id, i.line)  AS sale_id,
    i.order_id,
    i.line,
    CAST(strftime(o.order_date, '%Y%m%d') AS INTEGER)              AS date_key,
    CAST(o.order_date AS DATE)                                     AS order_date,
    o.store_id,
    o.customer_id,
    o.payment_method,
    i.sku                                                          AS product_id,
    i.quantity,
    p.list_price,
    i.unit_price,
    i.discount_pct,
    round(i.quantity * p.list_price, 2)                            AS gross_amount,
    round(i.quantity * i.unit_price, 2)                            AS net_amount,
    round(i.quantity * (p.list_price - i.unit_price), 2)           AS discount_amount,
    round(i.quantity * p.unit_cost, 2)                             AS cost_amount,
    round(i.quantity * (i.unit_price - p.unit_cost), 2)            AS margin_amount
FROM stg_order_items AS i
JOIN stg_orders      AS o ON o.order_id = i.order_id
JOIN stg_products    AS p ON p.sku = i.sku;
