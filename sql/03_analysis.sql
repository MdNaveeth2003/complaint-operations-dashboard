-- Questions behind the dashboard. Run one at a time in the "complaints" database.

-- 1. How many complaints arrived each month, and what share were answered late?
SELECT d.month_start,
       COUNT(*)                                                       AS complaints,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_late) / COUNT(*), 2) AS late_pct
FROM mart.fact_complaint f
JOIN mart.dim_date d ON d.date = f.date_received
GROUP BY d.month_start
ORDER BY d.month_start;

-- 2. Outside credit reporting, which companies answer late?
--    Sort by late_replies for who causes the most, or late_pct for who is worst.
--    HAVING drops small companies, so one late reply does not show as 100%.
SELECT c.company,
       COUNT(*)                                                       AS complaints,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_late) / COUNT(*), 1) AS late_pct,
       COUNT(*) FILTER (WHERE f.is_late)                              AS late_replies
FROM mart.fact_complaint f
JOIN mart.dim_company c ON c.company_key = f.company_key
JOIN mart.dim_product p ON p.product_key = f.product_key
WHERE NOT p.is_credit_reporting
GROUP BY c.company
HAVING COUNT(*) >= 200
ORDER BY late_replies DESC
LIMIT 10;

-- 3. How did each product change from one month to the next?
WITH monthly AS (
    SELECT p.product, d.month_start, COUNT(*) AS complaints
    FROM mart.fact_complaint f
    JOIN mart.dim_product p USING (product_key)
    JOIN mart.dim_date d ON d.date = f.date_received
    GROUP BY p.product, d.month_start
)
SELECT product, month_start, complaints,
       complaints - LAG(complaints) OVER (PARTITION BY product ORDER BY month_start) AS change
FROM monthly
ORDER BY product, month_start;

-- 4. How are late replies split between credit reporting and everything else?
SELECT p.is_credit_reporting,
       COUNT(*)                            AS complaints,
       COUNT(*) FILTER (WHERE f.is_late)   AS late_replies
FROM mart.fact_complaint f
JOIN mart.dim_product p USING (product_key)
GROUP BY p.is_credit_reporting;


-- 5. Which companies explain the rise in relief between April and June?
SELECT c.company,
       COUNT(*) AS complaints,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.got_relief AND d.month_start = '2026-04-01')
             / NULLIF(COUNT(*) FILTER (WHERE d.month_start = '2026-04-01'), 0), 1) AS april_relief_pct,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.got_relief AND d.month_start = '2026-06-01')
             / NULLIF(COUNT(*) FILTER (WHERE d.month_start = '2026-06-01'), 0), 1) AS june_relief_pct
FROM mart.fact_complaint f
JOIN mart.dim_company c USING (company_key)
JOIN mart.dim_date d ON d.date = f.date_received
GROUP BY c.company
ORDER BY complaints DESC
LIMIT 8;
