SELECT COUNT(*) AS total_records
FROM retail_sales.global_superstore;
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT `Row ID`) AS unique_records,
    MIN(`Row ID`) AS first_id,
    MAX(`Row ID`) AS last_id
FROM retail_sales.global_superstore;
WITH row_check AS (
    SELECT
        `Row ID`,
        LEAD(`Row ID`) OVER (
            ORDER BY `Row ID`
        ) AS next_id
    FROM retail_sales.global_superstore
)
SELECT
    `Row ID` + 1 AS missing_from,
    next_id - 1 AS missing_to,
    next_id - `Row ID` - 1 AS missing_count
FROM row_check
WHERE next_id - `Row ID` > 1;
DESCRIBE retail_sales.global_superstore;
SELECT *
FROM retail_sales.global_superstore
WHERE `Row ID` BETWEEN 31325 AND 31335
ORDER BY `Row ID`;
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT `Row ID`) AS unique_records,
    COUNT(*) - COUNT(DISTINCT `Row ID`) AS duplicate_ids,
    MAX(`Row ID`) - MIN(`Row ID`) + 1
        - COUNT(DISTINCT `Row ID`) AS missing_ids
FROM retail_sales.global_superstore;
-- Missing Values Check

SELECT
    SUM(`Order ID` IS NULL OR TRIM(`Order ID`) = '') AS missing_order_id,
    SUM(`Order Date` IS NULL OR TRIM(`Order Date`) = '') AS missing_order_date,
    SUM(`Customer ID` IS NULL OR TRIM(`Customer ID`) = '') AS missing_customer_id,
    SUM(`Product ID` IS NULL OR TRIM(`Product ID`) = '') AS missing_product_id,
    SUM(`Sales` IS NULL) AS missing_sales,
    SUM(`Profit` IS NULL) AS missing_profit,
    SUM(`Quantity` IS NULL) AS missing_quantity,
    SUM(`Postal Code` IS NULL OR TRIM(`Postal Code`) = '') AS missing_postal_code
FROM retail_sales.global_superstore;
SELECT
    `Country`,
    COUNT(*) AS total_records,
    SUM(
        `Postal Code` IS NULL
        OR TRIM(`Postal Code`) = ''
    ) AS missing_postal_codes
FROM retail_sales.global_superstore
GROUP BY `Country`
ORDER BY missing_postal_codes DESC;
-- Date Format Conversion Test

SELECT
    `Order Date` AS original_order_date,
    STR_TO_DATE(`Order Date`, '%d-%m-%Y')
        AS formatted_order_date,
    `Ship Date` AS original_ship_date,
    STR_TO_DATE(`Ship Date`, '%d-%m-%Y')
        AS formatted_ship_date
FROM retail_sales.global_superstore
LIMIT 10;
-- Validate All Dates

SELECT
    COUNT(*) AS total_records,
    SUM(
        STR_TO_DATE(`Order Date`, '%d-%m-%Y') IS NULL
    ) AS invalid_order_dates,
    SUM(
        STR_TO_DATE(`Ship Date`, '%d-%m-%Y') IS NULL
    ) AS invalid_ship_dates,
    SUM(
        STR_TO_DATE(`Ship Date`, '%d-%m-%Y') <
        STR_TO_DATE(`Order Date`, '%d-%m-%Y')
    ) AS shipping_date_errors
FROM retail_sales.global_superstore;
-- Create Cleaned Table

CREATE TABLE retail_sales.global_superstore_cleaned AS
SELECT
    `Row ID` AS row_id,
    TRIM(`Order ID`) AS order_id,
    STR_TO_DATE(`Order Date`, '%d-%m-%Y') AS order_date,
    STR_TO_DATE(`Ship Date`, '%d-%m-%Y') AS ship_date,
    TRIM(`Ship Mode`) AS ship_mode,
    TRIM(`Customer ID`) AS customer_id,
    TRIM(`Customer Name`) AS customer_name,
    TRIM(`Segment`) AS segment,
    TRIM(`City`) AS city,
    TRIM(`State`) AS state,
    TRIM(`Country`) AS country,
    NULLIF(TRIM(`Postal Code`), '') AS postal_code,
    TRIM(`Market`) AS market,
    TRIM(`Region`) AS region,
    TRIM(`Product ID`) AS product_id,
    TRIM(`Category`) AS category,
    TRIM(`Sub-Category`) AS sub_category,
    TRIM(`Product Name`) AS product_name,
    CAST(`Sales` AS DECIMAL(18,6)) AS sales,
    `Quantity` AS quantity,
    CAST(`Discount` AS DECIMAL(8,6)) AS discount,
    CAST(`Profit` AS DECIMAL(18,6)) AS profit,
    CAST(`Shipping Cost` AS DECIMAL(18,6)) AS shipping_cost,
    TRIM(`Order Priority`) AS order_priority,
    DATEDIFF(
        STR_TO_DATE(`Ship Date`, '%d-%m-%Y'),
        STR_TO_DATE(`Order Date`, '%d-%m-%Y')
    ) AS shipping_days
FROM retail_sales.global_superstore;
-- Cleaned Table Validation

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT row_id) AS unique_records,
    MIN(order_date) AS first_order_date,
    MAX(order_date) AS last_order_date,
    MIN(shipping_days) AS min_shipping_days,
    MAX(shipping_days) AS max_shipping_days
FROM retail_sales.global_superstore_cleaned;
-- Overall Business KPI Analysis

SELECT
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS total_customers,
    SUM(quantity) AS total_quantity,
    ROUND(
        SUM(sales) /
        NULLIF(COUNT(DISTINCT order_id), 0), 2
    ) AS average_order_value
FROM retail_sales.global_superstore_cleaned;
-- Yearly Sales and YoY Growth Analysis

WITH yearly_sales AS (
    SELECT
        YEAR(order_date) AS sales_year,
        SUM(sales) AS total_revenue,
        SUM(profit) AS total_profit,
        COUNT(DISTINCT order_id) AS total_orders
    FROM retail_sales.global_superstore_cleaned
    GROUP BY YEAR(order_date)
),
growth_analysis AS (
    SELECT *,
        LAG(total_revenue) OVER (
            ORDER BY sales_year
        ) AS previous_year_revenue
    FROM yearly_sales
)
SELECT
    sales_year,
    ROUND(total_revenue, 2) AS revenue,
    ROUND(total_profit, 2) AS profit,
    total_orders,
    ROUND(
        (total_revenue - previous_year_revenue)
        * 100 / NULLIF(previous_year_revenue, 0),
        2
    ) AS yoy_growth_pct
FROM growth_analysis
ORDER BY sales_year;
-- Monthly Sales and Seasonality Analysis

SELECT
    MONTH(order_date) AS month_number,
    MONTHNAME(order_date) AS month_name,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct
FROM retail_sales.global_superstore_cleaned
GROUP BY
    MONTH(order_date),
    MONTHNAME(order_date)
ORDER BY month_number;
-- Category Performance Analysis

SELECT
    category,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    SUM(quantity) AS total_quantity,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct
FROM retail_sales.global_superstore_cleaned
GROUP BY category
ORDER BY total_revenue DESC;
-- Sub-Category Performance Analysis

SELECT
    category,
    sub_category,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    SUM(quantity) AS total_quantity,
    ROUND(AVG(discount) * 100, 2) AS avg_discount_pct,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    CASE
        WHEN SUM(profit) < 0 THEN 'Loss Making'
        WHEN SUM(profit) = 0 THEN 'Break Even'
        ELSE 'Profitable'
    END AS business_status
FROM retail_sales.global_superstore_cleaned
GROUP BY category, sub_category
ORDER BY total_profit ASC;
-- Top and Bottom 10 Products by Profit

WITH product_performance AS (
    SELECT
        product_id,
        product_name,
        category,
        SUM(sales) AS revenue,
        SUM(profit) AS profit,
        SUM(quantity) AS quantity_sold
    FROM retail_sales.global_superstore_cleaned
    GROUP BY product_id, product_name, category
),
ranked_products AS (
    SELECT *,
        ROW_NUMBER() OVER (
            ORDER BY profit DESC, product_id, product_name
        ) AS top_rank,
        ROW_NUMBER() OVER (
            ORDER BY profit ASC, product_id, product_name
        ) AS bottom_rank
    FROM product_performance
)
SELECT
    product_name,
    category,
    ROUND(revenue, 2) AS total_revenue,
    ROUND(profit, 2) AS total_profit,
    quantity_sold,
    CASE
        WHEN top_rank <= 10 THEN 'Top 10'
        ELSE 'Bottom 10'
    END AS performance_group
FROM ranked_products
WHERE top_rank <= 10 OR bottom_rank <= 10
ORDER BY performance_group DESC, profit DESC;
-- Regional Performance Analysis

SELECT
    region,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS total_customers,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    ROUND(
        SUM(sales) * 100 /
        NULLIF(SUM(SUM(sales)) OVER (), 0), 2
    ) AS revenue_contribution_pct,
    DENSE_RANK() OVER (
        ORDER BY SUM(sales) DESC
    ) AS revenue_rank
FROM retail_sales.global_superstore_cleaned
GROUP BY region
ORDER BY revenue_rank;
-- Country-wise Performance Analysis

SELECT
    country,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS total_customers,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    DENSE_RANK() OVER (
        ORDER BY SUM(sales) DESC
    ) AS country_rank,
    CASE
        WHEN SUM(profit) < 0 THEN 'Loss Making'
        WHEN SUM(profit) = 0 THEN 'Break Even'
        ELSE 'Profitable'
    END AS performance_status
FROM retail_sales.global_superstore_cleaned
GROUP BY country
ORDER BY country_rank;
-- Customer Segmentation Analysis

SELECT
    segment,
    COUNT(DISTINCT customer_id) AS total_customers,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    ROUND(
        SUM(sales) /
        NULLIF(COUNT(DISTINCT customer_id), 0), 2
    ) AS revenue_per_customer,
    ROUND(
        SUM(sales) /
        NULLIF(COUNT(DISTINCT order_id), 0), 2
    ) AS average_order_value
FROM retail_sales.global_superstore_cleaned
GROUP BY segment
ORDER BY total_revenue DESC;
-- RFM Customer Analysis

WITH rfm AS (
    SELECT
        customer_id,
        MAX(customer_name) AS customer_name,
        DATEDIFF(
            '2015-01-01', MAX(order_date)
        ) AS recency,
        COUNT(DISTINCT order_id) AS frequency,
        ROUND(SUM(sales), 2) AS monetary
    FROM retail_sales.global_superstore_cleaned
    GROUP BY customer_id
)
SELECT *,
    NTILE(5) OVER (
        ORDER BY recency DESC, customer_id
    ) AS r_score,
    NTILE(5) OVER (
        ORDER BY frequency ASC, customer_id
    ) AS f_score,
    NTILE(5) OVER (
        ORDER BY monetary ASC, customer_id
    ) AS m_score
FROM rfm;
-- RFM Customer Classification

WITH rfm AS (
    SELECT
        customer_id,
        DATEDIFF(
            '2015-01-01', MAX(order_date)
        ) AS recency,
        COUNT(DISTINCT order_id) AS frequency,
        SUM(sales) AS monetary
    FROM retail_sales.global_superstore_cleaned
    GROUP BY customer_id
),
rfm_scores AS (
    SELECT *,
        NTILE(5) OVER (
            ORDER BY recency DESC, customer_id
        ) AS r_score,
        NTILE(5) OVER (
            ORDER BY frequency ASC, customer_id
        ) AS f_score,
        NTILE(5) OVER (
            ORDER BY monetary ASC, customer_id
        ) AS m_score
    FROM rfm
),
customer_segments AS (
    SELECT *,
        CASE
            WHEN r_score >= 4
                AND f_score >= 4
                AND m_score >= 4
                THEN 'Champions'
            WHEN r_score <= 2
                AND f_score >= 3
                THEN 'At Risk'
            WHEN r_score <= 2
                AND f_score <= 2
                THEN 'Hibernating'
            WHEN f_score >= 4
                THEN 'Loyal Customers'
            WHEN r_score >= 4
                THEN 'Potential Loyalists'
            ELSE 'Regular Customers'
        END AS customer_segment
    FROM rfm_scores
)
SELECT
    customer_segment,
    COUNT(*) AS total_customers,
    ROUND(SUM(monetary), 2) AS total_revenue,
    ROUND(AVG(monetary), 2) AS avg_customer_value,
    ROUND(AVG(recency), 2) AS avg_recency,
    ROUND(AVG(frequency), 2) AS avg_frequency
FROM customer_segments
GROUP BY customer_segment
ORDER BY total_revenue DESC;
-- Discount Impact on Profitability

WITH discount_analysis AS (
    SELECT *,
        CASE
            WHEN discount = 0 THEN 'No Discount'
            WHEN discount <= 0.10 THEN 'Low Discount'
            WHEN discount <= 0.30 THEN 'Medium Discount'
            WHEN discount <= 0.50 THEN 'High Discount'
            ELSE 'Very High Discount'
        END AS discount_group
    FROM retail_sales.global_superstore_cleaned
)
SELECT
    discount_group,
    COUNT(*) AS total_transactions,
    ROUND(AVG(discount) * 100, 2) AS avg_discount_pct,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    SUM(CASE WHEN profit < 0 THEN 1 ELSE 0 END)
        AS loss_making_transactions
FROM discount_analysis
GROUP BY discount_group
ORDER BY avg_discount_pct;
-- Shipping and Logistics Performance

SELECT
    ship_mode,
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(AVG(shipping_days), 2)
        AS avg_shipping_days,
    MIN(shipping_days) AS min_shipping_days,
    MAX(shipping_days) AS max_shipping_days,
    ROUND(SUM(shipping_cost), 2)
        AS total_shipping_cost,
    ROUND(
        SUM(shipping_cost) /
        NULLIF(COUNT(DISTINCT order_id), 0), 2
    ) AS shipping_cost_per_order,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    ROUND(
        SUM(shipping_cost) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS shipping_cost_pct
FROM retail_sales.global_superstore_cleaned
GROUP BY ship_mode
ORDER BY avg_shipping_days;
-- Create Customer Master Table

CREATE TABLE retail_sales.customers AS
SELECT
    customer_id,
    MAX(customer_name) AS customer_name,
    MAX(segment) AS segment,
    MIN(order_date) AS first_purchase_date,
    MAX(order_date) AS last_purchase_date
FROM retail_sales.global_superstore_cleaned
GROUP BY customer_id;
-- Create Product Master Table

CREATE TABLE retail_sales.products AS
SELECT DISTINCT
    product_id,
    product_name,
    category,
    sub_category
FROM retail_sales.global_superstore_cleaned;
-- Product Key Validation

SELECT
    COUNT(*) AS total_product_records,
    COUNT(DISTINCT product_id) AS unique_product_ids,
    COUNT(*) - COUNT(DISTINCT product_id)
        AS extra_product_records
FROM retail_sales.products;
-- Composite Product Key Validation

SELECT
    COUNT(*) AS total_product_records,
    COUNT(DISTINCT product_id, product_name)
        AS unique_product_combinations,
    COUNT(*) -
        COUNT(DISTINCT product_id, product_name)
        AS duplicate_combinations
FROM retail_sales.products;
-- INNER JOIN Relationship Validation

SELECT
    COUNT(*) AS joined_records,
    COUNT(DISTINCT s.row_id) AS unique_records,
    ROUND(SUM(s.sales), 2) AS total_revenue,
    ROUND(SUM(s.profit), 2) AS total_profit
FROM retail_sales.global_superstore_cleaned s

INNER JOIN retail_sales.customers c
    ON s.customer_id = c.customer_id

INNER JOIN retail_sales.products p
    ON s.product_id = p.product_id
    AND s.product_name = p.product_name;
    -- LEFT JOIN and Referential Integrity Check

SELECT
    COUNT(*) AS total_sales_records,

    SUM(CASE
        WHEN c.customer_id IS NULL THEN 1
        ELSE 0
    END) AS missing_customers,

    SUM(CASE
        WHEN p.product_id IS NULL THEN 1
        ELSE 0
    END) AS missing_products

FROM retail_sales.global_superstore_cleaned s

LEFT JOIN retail_sales.customers c
    ON s.customer_id = c.customer_id

LEFT JOIN retail_sales.products p
    ON s.product_id = p.product_id
    AND s.product_name = p.product_name;
    -- Create Business KPI View

CREATE OR REPLACE VIEW retail_sales.vw_business_kpi AS
SELECT
    COUNT(*) AS total_records,
    ROUND(SUM(sales), 2) AS total_revenue,
    ROUND(SUM(profit), 2) AS total_profit,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT customer_id) AS total_customers,
    SUM(quantity) AS total_quantity,
    ROUND(
        SUM(profit) * 100 /
        NULLIF(SUM(sales), 0), 2
    ) AS profit_margin_pct,
    ROUND(
        SUM(sales) /
        NULLIF(COUNT(DISTINCT order_id), 0), 2
    ) AS average_order_value
FROM retail_sales.global_superstore_cleaned;
SELECT * FROM retail_sales.vw_business_kpi;
-- Key Column Length Validation

SELECT
    MAX(CHAR_LENGTH(customer_id))
        AS customer_id_length,
    MAX(CHAR_LENGTH(product_id))
        AS product_id_length,
    MAX(CHAR_LENGTH(product_name))
        AS product_name_length,
    MAX(CHAR_LENGTH(order_id))
        AS order_id_length
FROM retail_sales.global_superstore_cleaned;
-- Convert Sales Key Columns to VARCHAR

ALTER TABLE retail_sales.global_superstore_cleaned
    MODIFY customer_id VARCHAR(20),
    MODIFY product_id VARCHAR(30),
    MODIFY product_name VARCHAR(255),
    MODIFY order_id VARCHAR(30);
    ALTER TABLE retail_sales.customers
    MODIFY customer_id VARCHAR(20);
    ALTER TABLE retail_sales.products
    MODIFY product_id VARCHAR(30),
    MODIFY product_name VARCHAR(255);
    -- Sales Table Primary Key

ALTER TABLE retail_sales.global_superstore_cleaned
ADD PRIMARY KEY (row_id);
-- Customer Table Primary Key

ALTER TABLE retail_sales.customers
ADD PRIMARY KEY (customer_id);
-- Product Table Composite Primary Key

ALTER TABLE retail_sales.products
ADD PRIMARY KEY (product_id, product_name);
-- Customer Foreign Key

ALTER TABLE retail_sales.global_superstore_cleaned
ADD CONSTRAINT fk_sales_customer
FOREIGN KEY (customer_id)
REFERENCES retail_sales.customers (customer_id);
-- Product Composite Foreign Key

ALTER TABLE retail_sales.global_superstore_cleaned
ADD CONSTRAINT fk_sales_product
FOREIGN KEY (product_id, product_name)
REFERENCES retail_sales.products (product_id, product_name);
-- Check Query Performance Before Index

EXPLAIN ANALYZE
SELECT
    SUM(sales) AS total_revenue,
    SUM(profit) AS total_profit
FROM retail_sales.global_superstore_cleaned
WHERE order_date BETWEEN '2014-01-01'
                     AND '2014-03-31';
                     CREATE INDEX idx_order_date
ON retail_sales.global_superstore_cleaned (order_date);
CREATE INDEX idx_order_id
ON retail_sales.global_superstore_cleaned (order_id);
CREATE INDEX idx_country
ON retail_sales.global_superstore_cleaned (country(100));
CREATE INDEX idx_date_category
ON retail_sales.global_superstore_cleaned
(order_date, category(50));
SHOW INDEX FROM retail_sales.global_superstore_cleaned;
-- Query Performance After Indexing

EXPLAIN ANALYZE
SELECT
    SUM(sales) AS total_revenue,
    SUM(profit) AS total_profit
FROM retail_sales.global_superstore_cleaned
WHERE order_date BETWEEN '2014-01-01'
                     AND '2014-03-31';
                     /*
PROJECT 01: ENTERPRISE SALES & REVENUE ANALYTICS

Database: retail_sales
Dataset: Global Superstore
Period: 2011-2014
Total Records: 51290

TOOLS USED:
MySQL, Python, Power BI, Excel

SQL SKILLS IMPLEMENTED:
1. Database and Table Creation
2. Data Import and Recovery
3. Data Cleaning and Validation
4. Missing Value Analysis
5. Date and Data Type Conversion
6. Business KPI Analysis
7. Year-over-Year Growth
8. Product Performance Analysis
9. Regional and Country Analysis
10. Customer Segmentation
11. RFM Analysis
12. Discount and Profitability Analysis
13. Shipping Analysis
14. CTEs and Window Functions
15. INNER JOIN and LEFT JOIN
16. SQL Views
17. Primary and Composite Keys
18. Foreign Keys
19. Indexing
20. Query Execution Plan Analysis

DATA QUALITY RESULTS:
Original Records: 51290
Recovered Records: 300
Final Records: 51290
Duplicate Row IDs: 0
Missing Row IDs: 0

END OF SQL PROJECT
*/