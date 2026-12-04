-- O email fica fora do warehouse: não é preciso para análise.
CREATE OR REPLACE TABLE dim_customer AS
WITH first_purchase AS (
    SELECT customer_id, min(order_date) AS first_order_date
    FROM fct_sales
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),
ages AS (
    SELECT
        customer_id,
        date_diff('year', CAST(birth_date AS DATE),
                  (SELECT max(order_date) FROM fct_sales)) AS age
    FROM stg_customers
)
SELECT
    c.customer_id,
    c.name,
    c.city,
    CAST(c.signup_date AS DATE)                                     AS signup_date,
    f.first_order_date,
    CAST(date_trunc('month', f.first_order_date) AS DATE)           AS cohort_month,
    CASE
        WHEN a.age IS NULL THEN 'Desconhecida'
        WHEN a.age < 25 THEN 'Até 24'
        WHEN a.age < 35 THEN '25-34'
        WHEN a.age < 45 THEN '35-44'
        WHEN a.age < 55 THEN '45-54'
        WHEN a.age < 65 THEN '55-64'
        ELSE '65+'
    END                                                             AS age_band
FROM stg_customers AS c
LEFT JOIN first_purchase AS f USING (customer_id)
LEFT JOIN ages AS a USING (customer_id)
ORDER BY c.customer_id;
