-- Retenção por coorte: dos clientes que fizeram a primeira compra num mês,
-- quantos voltaram a comprar N meses depois.
CREATE OR REPLACE TABLE mart_cohorts AS
WITH activity AS (
    SELECT DISTINCT
        s.customer_id,
        CAST(date_trunc('month', s.order_date) AS DATE) AS activity_month
    FROM fct_sales AS s
    WHERE s.customer_id IS NOT NULL
),
cohort AS (
    SELECT customer_id, cohort_month FROM dim_customer WHERE cohort_month IS NOT NULL
),
sizes AS (
    SELECT cohort_month, count(*) AS cohort_size FROM cohort GROUP BY cohort_month
)
SELECT
    c.cohort_month,
    date_diff('month', c.cohort_month, a.activity_month)    AS months_since_first,
    count(DISTINCT a.customer_id)                           AS active_customers,
    any_value(z.cohort_size)                                AS cohort_size,
    round(count(DISTINCT a.customer_id) / any_value(z.cohort_size), 4) AS retention
FROM cohort AS c
JOIN activity AS a USING (customer_id)
JOIN sizes AS z USING (cohort_month)
GROUP BY c.cohort_month, months_since_first
ORDER BY c.cohort_month, months_since_first;
