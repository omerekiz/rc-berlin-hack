-- ClickHouse dashboard query for rows added by the app: total ARR in the latest
-- saved quarter and the quarter before. Chart x = quarter, y = total_arr.
-- 'app' = real model, 'mock' = mock mode. Amounts as stated (EUR in the demo).
WITH latest AS
(
    SELECT company_key, quarter, arr FROM fund_updates
    WHERE source = 'app' AND quarter != ''
    ORDER BY saved_at DESC LIMIT 1 BY company_key, quarter
)
SELECT quarter, sum(arr) AS total_arr, count(arr) AS companies_with_arr
FROM latest
GROUP BY quarter
ORDER BY quarter DESC
LIMIT 2;
