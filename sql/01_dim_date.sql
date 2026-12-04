-- Dimensão de datas: um dia por linha, com os atributos do calendário comercial.
CREATE OR REPLACE TABLE dim_date AS
SELECT
    CAST(strftime(c.date, '%Y%m%d') AS INTEGER)                        AS date_key,
    CAST(c.date AS DATE)                                               AS date,
    year(c.date)                                                       AS year,
    quarter(c.date)                                                    AS quarter,
    month(c.date)                                                      AS month,
    ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto',
     'Setembro', 'Outubro', 'Novembro', 'Dezembro'][month(c.date)]     AS month_name,
    CAST(date_trunc('month', c.date) AS DATE)                          AS month_start,
    weekofyear(c.date)                                                 AS iso_week,
    isodow(c.date)                                                     AS weekday,
    ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado',
     'Domingo'][isodow(c.date)]                                        AS weekday_name,
    isodow(c.date) >= 6                                                AS is_weekend,
    c.is_holiday,
    c.holiday_name,
    c.is_sales_season,
    c.is_black_friday_week
FROM stg_calendar AS c
ORDER BY c.date;
