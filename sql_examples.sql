-- 1. Overdue purchase orders
SELECT p.po_id, s.supplier_name, pt.part_name, p.promised_date,
       p.ordered_qty - p.received_qty AS open_qty
FROM purchase_orders p
JOIN suppliers s ON p.supplier_id = s.supplier_id
JOIN parts pt ON p.part_id = pt.part_id
WHERE p.received_qty < p.ordered_qty
  AND date(p.promised_date) < date('now')
ORDER BY p.promised_date;

-- 2. Supplier on-time delivery rate (completed orders only)
SELECT s.supplier_name,
       COUNT(*) AS completed_orders,
       ROUND(100.0 * SUM(
         CASE WHEN date(sh.actual_delivery) <= date(p.promised_date) THEN 1 ELSE 0 END
       ) / COUNT(*), 1) AS on_time_delivery_pct
FROM suppliers s
JOIN purchase_orders p ON s.supplier_id = p.supplier_id
JOIN shipments sh ON p.po_id = sh.po_id
WHERE p.received_qty >= p.ordered_qty
  AND sh.actual_delivery IS NOT NULL
GROUP BY s.supplier_id, s.supplier_name
ORDER BY on_time_delivery_pct;

-- 3. Open PO quantity by part
SELECT pt.part_id, pt.part_name,
       SUM(p.ordered_qty - p.received_qty) AS open_po_qty
FROM parts pt
JOIN purchase_orders p ON pt.part_id = p.part_id
WHERE p.received_qty < p.ordered_qty
GROUP BY pt.part_id, pt.part_name
ORDER BY open_po_qty DESC;

-- 4. Monthly purchasing value
SELECT strftime('%Y-%m', order_date) AS order_month,
       ROUND(SUM(ordered_qty * unit_price), 2) AS po_value
FROM purchase_orders
GROUP BY order_month
ORDER BY order_month;

-- 5. Rank suppliers using window functions
WITH supplier_metrics AS (
  SELECT s.supplier_id, s.supplier_name,
         AVG(s.historical_otd) AS historical_otd
  FROM suppliers s
  GROUP BY s.supplier_id, s.supplier_name
)
SELECT supplier_name, historical_otd,
       DENSE_RANK() OVER (ORDER BY historical_otd DESC) AS supplier_rank
FROM supplier_metrics;
