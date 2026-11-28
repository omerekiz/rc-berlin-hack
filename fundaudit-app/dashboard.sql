-- ClickHouse dashboard queries for rows added by the FundAudit app.
-- Figures are in one currency (EUR for the demo). Nothing is converted.
-- 'app' = real model, 'mock' = mock mode. Change the filter to view mock rows.

-- 1) Graph: portfolio ARR as reports arrive (x = saved_at, y = total_arr).
--    A company's newer row replaces its older ARR, so the line can go down.
SELECT
    saved_at,
    company,
    change,
    sum(change) OVER (ORDER BY saved_at, company_key
                      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS total_arr
FROM
(
    SELECT
        saved_at, company, company_key,
        ifNull(arr, 0) - lagInFrame(ifNull(arr, 0), 1, toFloat64(0)) OVER (
            PARTITION BY company_key ORDER BY saved_at
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS change
    FROM fund_updates
    WHERE source = 'app'
)
ORDER BY saved_at, company_key;

-- 2) Big number: current total ARR and how many companies it covers.
SELECT
    sum(arr) AS total_arr,
    count(arr) AS companies_with_arr,
    count() AS companies_saved
FROM
(
    SELECT company_key, arr FROM fund_updates
    WHERE source = 'app'
    ORDER BY saved_at DESC
    LIMIT 1 BY company_key
);
