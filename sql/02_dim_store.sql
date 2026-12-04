CREATE OR REPLACE TABLE dim_store AS
SELECT
    store_id,
    name,
    city,
    region,
    channel,
    latitude,
    longitude,
    CAST(opened_on AS DATE) AS opened_on
FROM stg_stores
ORDER BY store_id;
