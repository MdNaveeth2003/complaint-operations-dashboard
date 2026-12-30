-- STAR SCHEMA: one fact table (what happened) surrounded by dimension tables
-- (who, what, when). Power BI works best with this shape.
CREATE SCHEMA IF NOT EXISTS mart;

DROP TABLE IF EXISTS mart.fact_complaint, mart.dim_company, mart.dim_product,
                     mart.dim_issue, mart.dim_date CASCADE;

-- Each distinct company, product and issue is stored once and given a short key.
CREATE TABLE mart.dim_company AS
SELECT ROW_NUMBER() OVER (ORDER BY company)::int AS company_key, company
FROM (SELECT DISTINCT UPPER(TRIM(company)) AS company FROM raw.complaints) AS c;

CREATE TABLE mart.dim_product AS
SELECT ROW_NUMBER() OVER (ORDER BY product, sub_product)::int AS product_key,
       product, sub_product,
       -- Credit reporting is about 9 in 10 complaints, so reports need to separate it.
       product LIKE 'Credit reporting%' AS is_credit_reporting
FROM (SELECT DISTINCT product, COALESCE(sub_product, 'Not given') AS sub_product
      FROM raw.complaints) AS p;

CREATE TABLE mart.dim_issue AS
SELECT ROW_NUMBER() OVER (ORDER BY issue, sub_issue)::int AS issue_key, issue, sub_issue
FROM (SELECT DISTINCT issue, COALESCE(sub_issue, 'Not given') AS sub_issue
      FROM raw.complaints) AS i;

CREATE TABLE mart.dim_date AS
SELECT d::date                         AS date,
       DATE_TRUNC('week', d)::date     AS week_start,
       DATE_TRUNC('month', d)::date    AS month_start,
       TO_CHAR(d, 'Mon YYYY')          AS month_name,
       EXTRACT(ISODOW FROM d) >= 6     AS is_weekend
FROM (SELECT GENERATE_SERIES(MIN(date_received)::timestamp, MAX(date_received)::timestamp,
                             INTERVAL '1 day') AS d FROM raw.complaints) AS days;

CREATE TABLE mart.fact_complaint AS
WITH latest AS (
    -- If a complaint is in two files, keep the copy from the later file.
    SELECT DISTINCT ON (complaint_id) *
    FROM raw.complaints
    ORDER BY complaint_id, source_file DESC
)
SELECT l.complaint_id,
       l.date_received,
       c.company_key,
       p.product_key,
       i.issue_key,
       COALESCE(l.state, 'Not given')             AS state,
       l.submitted_via,
       l.company_response,
       l.company_response <> 'In progress'        AS is_finished,
       l.timely_response = 'No'                   AS is_late,
       l.company_response IN ('Closed with monetary relief',
                              'Closed with non-monetary relief') AS got_relief,
       l.date_sent - l.date_received              AS days_to_company,
       COALESCE(l.tags LIKE '%Older American%', FALSE) AS is_older_american,
       COALESCE(l.tags LIKE '%Servicemember%', FALSE)  AS is_servicemember,
       l.narrative IS NOT NULL                    AS has_narrative
FROM latest l
JOIN mart.dim_company c ON c.company = UPPER(TRIM(l.company))
JOIN mart.dim_product p ON p.product = l.product AND p.sub_product = COALESCE(l.sub_product, 'Not given')
JOIN mart.dim_issue   i ON i.issue = l.issue AND i.sub_issue = COALESCE(l.sub_issue, 'Not given');

-- Keys stop bad links and duplicates from ever getting in.
ALTER TABLE mart.dim_company ADD PRIMARY KEY (company_key);
ALTER TABLE mart.dim_product ADD PRIMARY KEY (product_key);
ALTER TABLE mart.dim_issue   ADD PRIMARY KEY (issue_key);
ALTER TABLE mart.dim_date    ADD PRIMARY KEY (date);
ALTER TABLE mart.fact_complaint
    ADD PRIMARY KEY (complaint_id),
    ADD FOREIGN KEY (company_key)   REFERENCES mart.dim_company,
    ADD FOREIGN KEY (product_key)   REFERENCES mart.dim_product,
    ADD FOREIGN KEY (issue_key)     REFERENCES mart.dim_issue,
    ADD FOREIGN KEY (date_received) REFERENCES mart.dim_date;
CREATE INDEX ON mart.fact_complaint (company_key);
CREATE INDEX ON mart.fact_complaint (date_received);
ANALYZE mart.fact_complaint;
