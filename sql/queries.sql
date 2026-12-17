SELECT
  sku,
  category,
  COUNT(*) AS orders,
  SUM(CASE WHEN status = 'выкуп' THEN 1 ELSE 0 END) AS purchased,
  ROUND(
    1.0 * SUM(CASE WHEN status = 'выкуп' THEN 1 ELSE 0 END) / COUNT(*),
    3
  ) AS conversion,
  SUM(CASE WHEN status = 'выкуп' THEN price * qty ELSE 0 END) AS revenue
FROM orders
GROUP BY sku, category
ORDER BY revenue DESC;

WITH ads_sum AS (
  SELECT sku, SUM(ad_spend) AS ad_spend
  FROM ads
  GROUP BY sku
),
base AS (
  SELECT
    sku,
    category,
    SUM(CASE WHEN status = 'выкуп' THEN price * qty ELSE 0 END) AS revenue,
    SUM(cost * qty) AS cost,
    SUM(CASE WHEN status = 'выкуп' THEN price * qty * commission_rate ELSE 0 END) AS commission,
    SUM(logistics_cost) AS logistics,
    SUM(packaging_cost) AS packaging
  FROM orders
  GROUP BY sku, category
)
SELECT
  b.sku,
  b.category,
  b.revenue,
  b.cost,
  b.commission,
  b.logistics,
  b.packaging,
  COALESCE(a.ad_spend, 0) AS ad_spend,
  b.revenue - b.cost - b.commission - b.logistics - b.packaging
    - COALESCE(a.ad_spend, 0) AS profit
FROM base b
LEFT JOIN ads_sum a ON a.sku = b.sku
ORDER BY profit ASC;

SELECT
  strftime('%Y-%W', order_date) AS week,
  COUNT(*) AS orders,
  SUM(CASE WHEN status = 'выкуп' THEN 1 ELSE 0 END) AS purchased,
  SUM(CASE WHEN status = 'выкуп' THEN price * qty ELSE 0 END) AS revenue
FROM orders
GROUP BY week
ORDER BY week;

SELECT
  category,
  COUNT(*) AS orders,
  SUM(CASE WHEN status = 'выкуп' THEN 1 ELSE 0 END) AS purchased,
  SUM(CASE WHEN status = 'выкуп' THEN price * qty ELSE 0 END) AS revenue
FROM orders
GROUP BY category
ORDER BY revenue DESC;